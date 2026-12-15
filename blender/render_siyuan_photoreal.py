#!/usr/bin/env python3
"""
Non-destructive Cycles Photorealistic Look-Dev & Rendering Script for Siyuan Lake (思源湖).
Loads output/zhangbei_yizhong_summer.blend in memory and upgrades lighting, sky/clouds,
lake water, backlit foliage translucency, weathered stone/wood/mural/terrain materials,
island cosmos flowers, shoreline reeds, craggy boulders, and photographic compositing.

Does NOT overwrite output/zhangbei_yizhong_summer.{blend,glb,fbx} or baseline Cam_06 render.

Usage:
  blender --background --python blender/render_siyuan_photoreal.py -- --qa
  blender --background --python blender/render_siyuan_photoreal.py -- --final --cams Cam_06
  blender --background --python blender/render_siyuan_photoreal.py -- --final --cams Waterfront
"""
import argparse
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(THIS_DIR)
DEFAULT_BLEND = os.path.join(ROOT_DIR, 'output', 'zhangbei_yizhong_summer.blend')


def parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser(description='Photorealistic Siyuan Lake Cycles renderer')
    parser.add_argument('--blend', default=DEFAULT_BLEND, help='Path to packed campus .blend')
    parser.add_argument('--qa', action='store_true', help='Fast 800x450 24-sample QA look-dev pass')
    parser.add_argument('--final', action='store_true', help='High-res 1600x900 72-sample final pass')
    parser.add_argument('--cams', nargs='*', default=None, help='Camera filters: Cam_06, Waterfront')
    parser.add_argument('--sun-rot', type=float, default=62.0, help='Nishita sun rotation (deg)')
    parser.add_argument('--sun-elev', type=float, default=24.5, help='Nishita sun elevation (deg)')
    parser.add_argument('--exposure', type=float, default=-0.22, help='Color management exposure')
    return parser.parse_args(argv)


def _set_input(node, name, val):
    if name in node.inputs:
        node.inputs[name].default_value = val


def _find_tex_node(nt, img_substring):
    for node in nt.nodes:
        if node.type == 'TEX_IMAGE' and node.image is not None:
            if img_substring.lower() in node.image.name.lower():
                return node
    return None


def _find_first_tex_node(nt):
    for node in nt.nodes:
        if node.type == 'TEX_IMAGE' and node.image is not None:
            return node
    return None


def _add_ao_multiply(nt, color_socket, distance=1.0, strength=0.35, loc=(0, 0)):
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.location = (loc[0] - 200, loc[1] - 180)
    ao.inputs['Distance'].default_value = distance

    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.location = (loc[0], loc[1])
    mix.inputs['Fac'].default_value = strength
    nt.links.new(color_socket, mix.inputs['Color1'])
    nt.links.new(ao.outputs['AO'], mix.inputs['Color2'])
    return mix.outputs['Color']


def setup_photoreal_world_and_lighting(scene, sun_rot_deg=62.0, sun_elev_deg=24.5):
    """Uses crisp NEE analytic SUN + diffuse Nishita sky (zero fireflies) + perspective clouds on Camera/Glossy rays."""
    for obj in list(bpy.data.objects):
        if obj.type == 'LIGHT':
            obj.hide_render = True
            obj.hide_viewport = True
            if obj.data is not None:
                obj.data.energy = 0.0

    # Create or update physical morning SUN lamp aligned identically to Nishita sun_rot / sun_elev
    elev_r = math.radians(sun_elev_deg)
    rot_r = math.radians(sun_rot_deg)
    toward_sun = Vector((
        math.cos(elev_r) * math.sin(rot_r),
        math.cos(elev_r) * math.cos(rot_r),
        math.sin(elev_r),
    )).normalized()
    sun_ray_dir = -toward_sun

    sun_obj = bpy.data.objects.get('Photoreal_Morning_Sun')
    if sun_obj is None:
        sun_data = bpy.data.lights.new('Photoreal_Morning_Sun', type='SUN')
        sun_obj = bpy.data.objects.new('Photoreal_Morning_Sun', sun_data)
        col = bpy.data.collections.get('12_Cameras_SummerLighting') or scene.collection
        col.objects.link(sun_obj)
    sun_obj.hide_render = False
    sun_obj.hide_viewport = False
    sun_obj.location = (160.0, 10.0, 90.0)
    sun_obj.rotation_euler = sun_ray_dir.to_track_quat('-Z', 'Y').to_euler()
    sun_obj.data.energy = 5.4
    sun_obj.data.color = (1.0, 0.89, 0.74)
    sun_obj.data.angle = math.radians(1.05)

    world = scene.world or bpy.data.worlds.new('Summer_World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputWorld')
    out.location = (1150, 0)

    # Visible Nishita Sky (Camera + Glossy rays see sun disc & sunlit clouds)
    sky_vis = nt.nodes.new('ShaderNodeTexSky')
    sky_vis.location = (-200, 320)
    sky_vis.sky_type = 'NISHITA'
    sky_vis.sun_disc = True
    sky_vis.sun_elevation = elev_r
    sky_vis.sun_rotation = rot_r
    sky_vis.altitude = 1400.0
    sky_vis.air_density = 1.05
    sky_vis.dust_density = 1.10
    sky_vis.ozone_density = 1.95
    sky_vis.sun_size = math.radians(1.05)
    sky_vis.sun_intensity = 0.85

    # Clean Diffuse/Sky-Dome Nishita (sun_disc=False avoids sky MIS fireflies on grass/water/foliage!)
    sky_gi = nt.nodes.new('ShaderNodeTexSky')
    sky_gi.location = (-200, 560)
    sky_gi.sky_type = 'NISHITA'
    sky_gi.sun_disc = False
    sky_gi.sun_elevation = elev_r
    sky_gi.sun_rotation = rot_r
    sky_gi.altitude = 1400.0
    sky_gi.air_density = 1.05
    sky_gi.dust_density = 1.10
    sky_gi.ozone_density = 1.95

    # Planar perspective projection of sky ray direction D = (dx, dy, dz) -> P_cloud = (dx, dy) / (max(dz, 0) + 0.085)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-1350, -120)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-1160, -120)
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])

    dz_pos = nt.nodes.new('ShaderNodeMath')
    dz_pos.operation = 'MAXIMUM'
    dz_pos.inputs[1].default_value = 0.0
    dz_pos.location = (-980, -240)
    nt.links.new(sep.outputs['Z'], dz_pos.inputs[0])

    denom = nt.nodes.new('ShaderNodeMath')
    denom.operation = 'ADD'
    denom.inputs[1].default_value = 0.085
    denom.location = (-810, -240)
    nt.links.new(dz_pos.outputs['Value'], denom.inputs[0])

    px = nt.nodes.new('ShaderNodeMath')
    px.operation = 'DIVIDE'
    px.location = (-640, -60)
    nt.links.new(sep.outputs['X'], px.inputs[0])
    nt.links.new(denom.outputs['Value'], px.inputs[1])

    py = nt.nodes.new('ShaderNodeMath')
    py.operation = 'DIVIDE'
    py.location = (-640, -200)
    nt.links.new(sep.outputs['Y'], py.inputs[0])
    nt.links.new(denom.outputs['Value'], py.inputs[1])

    p_cloud = nt.nodes.new('ShaderNodeCombineXYZ')
    p_cloud.location = (-460, -130)
    nt.links.new(px.outputs['Value'], p_cloud.inputs['X'])
    nt.links.new(py.outputs['Value'], p_cloud.inputs['Y'])
    p_cloud.inputs['Z'].default_value = 0.0

    # Organic zero-mean domain warp
    warp_noise = nt.nodes.new('ShaderNodeTexNoise')
    warp_noise.location = (-460, -350)
    warp_noise.inputs['Scale'].default_value = 0.35
    warp_noise.inputs['Detail'].default_value = 3.0
    warp_noise.inputs['Roughness'].default_value = 0.50
    nt.links.new(p_cloud.outputs['Vector'], warp_noise.inputs['Vector'])

    warp_center = nt.nodes.new('ShaderNodeVectorMath')
    warp_center.operation = 'SUBTRACT'
    warp_center.inputs[1].default_value = (0.5, 0.5, 0.5)
    warp_center.location = (-280, -350)
    nt.links.new(warp_noise.outputs['Color'], warp_center.inputs[0])

    warp_scale = nt.nodes.new('ShaderNodeVectorMath')
    warp_scale.operation = 'SCALE'
    warp_scale.inputs['Scale'].default_value = 0.42
    warp_scale.location = (-120, -350)
    nt.links.new(warp_center.outputs['Vector'], warp_scale.inputs[0])

    p_warped = nt.nodes.new('ShaderNodeVectorMath')
    p_warped.operation = 'ADD'
    p_warped.location = (50, -180)
    nt.links.new(p_cloud.outputs['Vector'], p_warped.inputs[0])
    nt.links.new(warp_scale.outputs['Vector'], p_warped.inputs[1])

    # Layer A: Sunlit Summer Cumulus
    cum_noise = nt.nodes.new('ShaderNodeTexNoise')
    cum_noise.location = (230, -80)
    cum_noise.inputs['Scale'].default_value = 0.42
    cum_noise.inputs['Detail'].default_value = 10.0
    cum_noise.inputs['Roughness'].default_value = 0.62
    nt.links.new(p_warped.outputs['Vector'], cum_noise.inputs['Vector'])

    cum_ramp = nt.nodes.new('ShaderNodeValToRGB')
    cum_ramp.location = (410, -80)
    cum_ramp.color_ramp.elements[0].position = 0.47
    cum_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cum_ramp.color_ramp.elements[1].position = 0.74
    cum_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(cum_noise.outputs['Fac'], cum_ramp.inputs['Fac'])

    # Layer B: High Cirrus Wisps
    cir_map = nt.nodes.new('ShaderNodeMapping')
    cir_map.location = (60, -520)
    cir_map.inputs['Scale'].default_value = (0.28, 1.15, 1.0)
    nt.links.new(p_warped.outputs['Vector'], cir_map.inputs['Vector'])

    cir_noise = nt.nodes.new('ShaderNodeTexNoise')
    cir_noise.location = (250, -520)
    cir_noise.inputs['Scale'].default_value = 0.65
    cir_noise.inputs['Detail'].default_value = 7.0
    cir_noise.inputs['Roughness'].default_value = 0.55
    nt.links.new(cir_map.outputs['Vector'], cir_noise.inputs['Vector'])

    cir_ramp = nt.nodes.new('ShaderNodeValToRGB')
    cir_ramp.location = (430, -520)
    cir_ramp.color_ramp.elements[0].position = 0.54
    cir_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cir_ramp.color_ramp.elements[1].position = 0.80
    cir_ramp.color_ramp.elements[1].color = (0.40, 0.40, 0.40, 1.0)
    nt.links.new(cir_noise.outputs['Fac'], cir_ramp.inputs['Fac'])

    cir_mul = nt.nodes.new('ShaderNodeMath')
    cir_mul.operation = 'MULTIPLY'
    cir_mul.inputs[1].default_value = 0.42
    cir_mul.location = (630, -450)
    nt.links.new(cir_ramp.outputs['Color'], cir_mul.inputs[0])

    cloud_sum = nt.nodes.new('ShaderNodeMath')
    cloud_sum.operation = 'ADD'
    cloud_sum.use_clamp = True
    cloud_sum.location = (650, -240)
    nt.links.new(cum_ramp.outputs['Color'], cloud_sum.inputs[0])
    nt.links.new(cir_mul.outputs['Value'], cloud_sum.inputs[1])

    # Horizon fade mask (smooth dissipation near horizon & strict 0 below horizon)
    hor_fade = nt.nodes.new('ShaderNodeMapRange')
    hor_fade.clamp = True
    hor_fade.location = (460, -290)
    hor_fade.inputs['From Min'].default_value = 0.015
    hor_fade.inputs['From Max'].default_value = 0.16
    hor_fade.inputs['To Min'].default_value = 0.0
    hor_fade.inputs['To Max'].default_value = 1.0
    nt.links.new(sep.outputs['Z'], hor_fade.inputs['Value'])

    cloud_masked = nt.nodes.new('ShaderNodeMath')
    cloud_masked.operation = 'MULTIPLY'
    cloud_masked.use_clamp = True
    cloud_masked.location = (800, -250)
    nt.links.new(cloud_sum.outputs['Value'], cloud_masked.inputs[0])
    nt.links.new(hor_fade.outputs['Result'], cloud_masked.inputs[1])

    cloud_dens = nt.nodes.new('ShaderNodeMath')
    cloud_dens.operation = 'MINIMUM'
    cloud_dens.inputs[1].default_value = 0.86
    cloud_dens.location = (940, -250)
    nt.links.new(cloud_masked.outputs['Value'], cloud_dens.inputs[0])

    # Directional cloud self-shadowing: offset sample toward sun XY
    sun_dx = math.sin(rot_r)
    sun_dy = math.cos(rot_r)
    p_sun_off = nt.nodes.new('ShaderNodeVectorMath')
    p_sun_off.operation = 'ADD'
    p_sun_off.inputs[1].default_value = (sun_dx * 0.09, sun_dy * 0.09, 0.0)
    p_sun_off.location = (230, 120)
    nt.links.new(p_warped.outputs['Vector'], p_sun_off.inputs[0])

    sun_off_noise = nt.nodes.new('ShaderNodeTexNoise')
    sun_off_noise.location = (410, 120)
    sun_off_noise.inputs['Scale'].default_value = 0.42
    sun_off_noise.inputs['Detail'].default_value = 5.0
    sun_off_noise.inputs['Roughness'].default_value = 0.55
    nt.links.new(p_sun_off.outputs['Vector'], sun_off_noise.inputs['Vector'])

    cloud_grad = nt.nodes.new('ShaderNodeMath')
    cloud_grad.operation = 'SUBTRACT'
    cloud_grad.location = (590, 120)
    nt.links.new(cum_noise.outputs['Fac'], cloud_grad.inputs[0])
    nt.links.new(sun_off_noise.outputs['Fac'], cloud_grad.inputs[1])

    light_map = nt.nodes.new('ShaderNodeMapRange')
    light_map.clamp = True
    light_map.location = (740, 120)
    light_map.inputs['From Min'].default_value = -0.06
    light_map.inputs['From Max'].default_value = 0.06
    light_map.inputs['To Min'].default_value = 0.0
    light_map.inputs['To Max'].default_value = 1.0
    nt.links.new(cloud_grad.outputs['Value'], light_map.inputs['Value'])

    cloud_tint = nt.nodes.new('ShaderNodeMixRGB')
    cloud_tint.location = (900, 120)
    cloud_tint.inputs['Color1'].default_value = (0.46 * 7.6, 0.54 * 7.6, 0.68 * 7.6, 1.0)
    cloud_tint.inputs['Color2'].default_value = (1.06 * 9.4, 0.98 * 9.4, 0.88 * 9.4, 1.0)
    nt.links.new(light_map.outputs['Result'], cloud_tint.inputs['Fac'])

    # Blend clouds over visible sky
    sky_plus_clouds = nt.nodes.new('ShaderNodeMixRGB')
    sky_plus_clouds.location = (1060, 180)
    nt.links.new(cloud_dens.outputs['Value'], sky_plus_clouds.inputs['Fac'])
    nt.links.new(sky_vis.outputs['Color'], sky_plus_clouds.inputs['Color1'])
    nt.links.new(cloud_tint.outputs['Color'], sky_plus_clouds.inputs['Color2'])

    # Light Path split: Camera + Glossy see Nishita+Clouds; Diffuse/Transmission GI sees clean sunless sky
    bg_vis = nt.nodes.new('ShaderNodeBackground')
    bg_vis.location = (800, 320)
    bg_vis.inputs['Strength'].default_value = 0.16
    nt.links.new(sky_plus_clouds.outputs['Color'], bg_vis.inputs['Color'])

    bg_gi = nt.nodes.new('ShaderNodeBackground')
    bg_gi.location = (800, 460)
    bg_gi.inputs['Strength'].default_value = 0.27
    nt.links.new(sky_gi.outputs['Color'], bg_gi.inputs['Color'])

    lp = nt.nodes.new('ShaderNodeLightPath')
    lp.location = (560, 560)
    vis_mask = nt.nodes.new('ShaderNodeMath')
    vis_mask.operation = 'MAXIMUM'
    vis_mask.location = (760, 560)
    nt.links.new(lp.outputs['Is Camera Ray'], vis_mask.inputs[0])
    nt.links.new(lp.outputs['Is Glossy Ray'], vis_mask.inputs[1])

    mix_world = nt.nodes.new('ShaderNodeMixShader')
    mix_world.location = (990, 340)
    nt.links.new(vis_mask.outputs['Value'], mix_world.inputs['Fac'])
    nt.links.new(bg_gi.outputs['Background'], mix_world.inputs[1])
    nt.links.new(bg_vis.outputs['Background'], mix_world.inputs[2])
    nt.links.new(mix_world.outputs['Shader'], out.inputs['Surface'])


def _build_fresnel_water(mat, broad_scale=(0.35, 0.90, 0.5), cap_scale=(2.0, 5.2, 1.0),
                         broad_strength=0.11, cap_min=0.025, cap_max=0.11, gloss_rough=0.016):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (700, 0)

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    geom.location = (-950, -100)

    # Broad anisotropic breeze swells
    m_broad = nt.nodes.new('ShaderNodeMapping')
    m_broad.location = (-720, 80)
    m_broad.inputs['Scale'].default_value = broad_scale
    nt.links.new(geom.outputs['Position'], m_broad.inputs['Vector'])

    n_broad = nt.nodes.new('ShaderNodeTexNoise')
    n_broad.location = (-520, 80)
    n_broad.inputs['Scale'].default_value = 1.0
    n_broad.inputs['Detail'].default_value = 5.0
    n_broad.inputs['Roughness'].default_value = 0.55
    nt.links.new(m_broad.outputs['Vector'], n_broad.inputs['Vector'])

    bump_broad = nt.nodes.new('ShaderNodeBump')
    bump_broad.location = (-300, 20)
    bump_broad.inputs['Strength'].default_value = broad_strength
    bump_broad.inputs['Distance'].default_value = 0.022
    nt.links.new(n_broad.outputs['Fac'], bump_broad.inputs['Height'])

    # Calm-patch breeze mask across lake
    n_patch = nt.nodes.new('ShaderNodeTexNoise')
    n_patch.location = (-720, -340)
    n_patch.inputs['Scale'].default_value = 0.055
    n_patch.inputs['Detail'].default_value = 3.0
    nt.links.new(geom.outputs['Position'], n_patch.inputs['Vector'])

    patch_map = nt.nodes.new('ShaderNodeMapRange')
    patch_map.clamp = True
    patch_map.location = (-480, -340)
    patch_map.inputs['From Min'].default_value = 0.32
    patch_map.inputs['From Max'].default_value = 0.72
    patch_map.inputs['To Min'].default_value = cap_min
    patch_map.inputs['To Max'].default_value = cap_max
    nt.links.new(n_patch.outputs['Fac'], patch_map.inputs['Value'])

    # Fine capillary wind ripples
    m_cap = nt.nodes.new('ShaderNodeMapping')
    m_cap.location = (-720, -140)
    m_cap.inputs['Scale'].default_value = cap_scale
    nt.links.new(geom.outputs['Position'], m_cap.inputs['Vector'])

    n_cap = nt.nodes.new('ShaderNodeTexNoise')
    n_cap.location = (-520, -140)
    n_cap.inputs['Scale'].default_value = 1.0
    n_cap.inputs['Detail'].default_value = 6.0
    n_cap.inputs['Roughness'].default_value = 0.58
    nt.links.new(m_cap.outputs['Vector'], n_cap.inputs['Vector'])

    bump_cap = nt.nodes.new('ShaderNodeBump')
    bump_cap.location = (-100, -80)
    bump_cap.inputs['Distance'].default_value = 0.008
    nt.links.new(patch_map.outputs['Result'], bump_cap.inputs['Strength'])
    nt.links.new(n_cap.outputs['Fac'], bump_cap.inputs['Height'])
    nt.links.new(bump_broad.outputs['Normal'], bump_cap.inputs['Normal'])

    # Dielectric Fresnel IOR = 1.333
    fresnel = nt.nodes.new('ShaderNodeFresnel')
    fresnel.location = (160, 220)
    fresnel.inputs['IOR'].default_value = 1.333
    nt.links.new(bump_cap.outputs['Normal'], fresnel.inputs['Normal'])

    # Steep-angle water depth body (no caustic fireflies)
    body_bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    body_bsdf.location = (-60, 220)
    _set_input(body_bsdf, 'Base Color', (0.012, 0.042, 0.032, 1.0))
    _set_input(body_bsdf, 'Roughness', 0.45)
    _set_input(body_bsdf, 'Specular IOR Level', 0.0)

    body_trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    body_trans.location = (-60, 40)
    body_trans.inputs['Color'].default_value = (0.32, 0.50, 0.42, 1.0)

    body_mix = nt.nodes.new('ShaderNodeMixShader')
    body_mix.location = (220, 40)
    body_mix.inputs['Fac'].default_value = 0.38
    nt.links.new(body_bsdf.outputs['BSDF'], body_mix.inputs[1])
    nt.links.new(body_trans.outputs['BSDF'], body_mix.inputs[2])

    # Grazing-angle mirror glossy reflection
    glossy = nt.nodes.new('ShaderNodeBsdfGlossy')
    glossy.location = (220, -140)
    glossy.inputs['Color'].default_value = (0.98, 0.99, 1.0, 1.0)
    glossy.inputs['Roughness'].default_value = gloss_rough
    nt.links.new(bump_cap.outputs['Normal'], glossy.inputs['Normal'])

    surf_mix = nt.nodes.new('ShaderNodeMixShader')
    surf_mix.location = (440, 40)
    nt.links.new(fresnel.outputs['Fac'], surf_mix.inputs['Fac'])
    nt.links.new(body_mix.outputs['Shader'], surf_mix.inputs[1])
    nt.links.new(glossy.outputs['BSDF'], surf_mix.inputs[2])

    # Let sunlight penetrate shallow water for realistic underwater stones & bridge shadow
    lp = nt.nodes.new('ShaderNodeLightPath')
    lp.location = (220, 320)
    sh_trans = nt.nodes.new('ShaderNodeBsdfTransparent')
    sh_trans.location = (440, 260)
    sh_trans.inputs['Color'].default_value = (0.72, 0.85, 0.78, 1.0)

    final_mix = nt.nodes.new('ShaderNodeMixShader')
    final_mix.location = (600, 100)
    nt.links.new(lp.outputs['Is Shadow Ray'], final_mix.inputs['Fac'])
    nt.links.new(surf_mix.outputs['Shader'], final_mix.inputs[1])
    nt.links.new(sh_trans.outputs['BSDF'], final_mix.inputs[2])
    nt.links.new(final_mix.outputs['Shader'], out.inputs['Surface'])


def upgrade_water_materials():
    lakebed = bpy.data.materials.get('Mat_LakebedDark')
    if lakebed:
        nt = lakebed.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Roughness', 0.96)
        _set_input(bsdf, 'Specular IOR Level', 0.15)
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        n1 = nt.nodes.new('ShaderNodeTexNoise')
        n1.inputs['Scale'].default_value = 0.45
        n1.inputs['Detail'].default_value = 6.0
        nt.links.new(geom.outputs['Position'], n1.inputs['Vector'])
        n2 = nt.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = 3.2
        n2.inputs['Detail'].default_value = 5.0
        nt.links.new(geom.outputs['Position'], n2.inputs['Vector'])
        mix_fac = nt.nodes.new('ShaderNodeMath')
        mix_fac.operation = 'MULTIPLY'
        nt.links.new(n1.outputs['Fac'], mix_fac.inputs[0])
        nt.links.new(n2.outputs['Fac'], mix_fac.inputs[1])
        mix_col = nt.nodes.new('ShaderNodeMixRGB')
        mix_col.inputs['Color1'].default_value = (0.014, 0.032, 0.020, 1.0)
        mix_col.inputs['Color2'].default_value = (0.034, 0.052, 0.034, 1.0)
        nt.links.new(mix_fac.outputs['Value'], mix_col.inputs['Fac'])
        nt.links.new(mix_col.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    water_siyuan = bpy.data.materials.get('Mat_WaterSiyuan')
    if water_siyuan:
        water_siyuan.blend_method = 'OPAQUE'
        water_siyuan.shadow_method = 'NONE'
        _build_fresnel_water(
            water_siyuan,
            broad_scale=(0.35, 0.90, 0.5),
            cap_scale=(2.0, 5.2, 1.0),
            broad_strength=0.11,
            cap_min=0.025,
            cap_max=0.11,
            gloss_rough=0.016,
        )

    water_canal = bpy.data.materials.get('Mat_WaterCanal')
    if water_canal:
        _build_fresnel_water(
            water_canal,
            broad_scale=(0.8, 1.8, 0.8),
            cap_scale=(3.5, 7.5, 1.0),
            broad_strength=0.08,
            cap_min=0.03,
            cap_max=0.09,
            gloss_rough=0.02,
        )


def upgrade_foliage_materials():
    """Adds subtle per-tree color variation + sunlit leaf translucency with clean alpha cutout."""
    specs = {
        'Mat_FoliageWillowCard': (0.28, 0.42),
        'Mat_FoliagePoplarCard': (0.24, 0.44),
        'Mat_FoliageShrubCard': (0.22, 0.42),
        'Mat_FoliageYShrubCard': (0.22, 0.44),
        'Mat_FoliagePineCard': (0.10, 0.50),
    }
    for mname, (trans_fac, rough) in specs.items():
        mat = bpy.data.materials.get(mname)
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        albedo = _find_tex_node(nt, 'atlas') or _find_first_tex_node(nt)
        nmap = next((n for n in nt.nodes if n.type == 'NORMAL_MAP'), None)
        if not (bsdf and out and albedo):
            continue

        # Remove existing Alpha link into Principled BSDF so cutout stays crisp at final MixShader
        for lk in list(nt.links):
            if lk.to_node == bsdf and lk.to_socket.name in ('Base Color', 'Alpha'):
                nt.links.remove(lk)
            elif lk.to_node == out and lk.to_socket.name == 'Surface':
                nt.links.remove(lk)

        _set_input(bsdf, 'Alpha', 1.0)
        _set_input(bsdf, 'Roughness', rough)
        _set_input(bsdf, 'Specular IOR Level', 0.42)

        # Per-instance subtle botanical hue/brightness randomization
        obj_info = nt.nodes.new('ShaderNodeObjectInfo')
        obj_info.location = (-580, 420)

        hue_map = nt.nodes.new('ShaderNodeMapRange')
        hue_map.location = (-380, 460)
        hue_map.inputs['From Min'].default_value = 0.0
        hue_map.inputs['From Max'].default_value = 1.0
        hue_map.inputs['To Min'].default_value = 0.488
        hue_map.inputs['To Max'].default_value = 0.512
        nt.links.new(obj_info.outputs['Random'], hue_map.inputs['Value'])

        val_map = nt.nodes.new('ShaderNodeMapRange')
        val_map.location = (-380, 320)
        val_map.inputs['From Min'].default_value = 0.0
        val_map.inputs['From Max'].default_value = 1.0
        val_map.inputs['To Min'].default_value = 0.86
        val_map.inputs['To Max'].default_value = 1.12
        nt.links.new(obj_info.outputs['Random'], val_map.inputs['Value'])

        hsv_var = nt.nodes.new('ShaderNodeHueSaturation')
        hsv_var.location = (-80, 260)
        hsv_var.inputs['Saturation'].default_value = 1.02
        nt.links.new(hue_map.outputs['Result'], hsv_var.inputs['Hue'])
        nt.links.new(val_map.outputs['Result'], hsv_var.inputs['Value'])
        nt.links.new(albedo.outputs['Color'], hsv_var.inputs['Color'])
        nt.links.new(hsv_var.outputs['Color'], bsdf.inputs['Base Color'])

        # Translucent backlit warm chlorophyll transmission
        hsv_trans = nt.nodes.new('ShaderNodeHueSaturation')
        hsv_trans.location = (80, 40)
        hsv_trans.inputs['Hue'].default_value = 0.478
        hsv_trans.inputs['Saturation'].default_value = 1.18
        hsv_trans.inputs['Value'].default_value = 1.22
        nt.links.new(hsv_var.outputs['Color'], hsv_trans.inputs['Color'])

        translucent = nt.nodes.new('ShaderNodeBsdfTranslucent')
        translucent.location = (280, -40)
        nt.links.new(hsv_trans.outputs['Color'], translucent.inputs['Color'])
        if nmap is not None:
            nt.links.new(nmap.outputs['Normal'], translucent.inputs['Normal'])

        leaf_mix = nt.nodes.new('ShaderNodeMixShader')
        leaf_mix.location = (520, 120)
        leaf_mix.inputs['Fac'].default_value = trans_fac
        nt.links.new(bsdf.outputs['BSDF'], leaf_mix.inputs[1])
        nt.links.new(translucent.outputs['BSDF'], leaf_mix.inputs[2])

        # Binary alpha cutout (zero semi-transparent card rectangle ghosts!)
        alpha_gt = nt.nodes.new('ShaderNodeMath')
        alpha_gt.operation = 'GREATER_THAN'
        alpha_gt.inputs[1].default_value = 0.42
        alpha_gt.location = (420, 320)
        nt.links.new(albedo.outputs['Alpha'], alpha_gt.inputs[0])

        trans_clip = nt.nodes.new('ShaderNodeBsdfTransparent')
        trans_clip.location = (520, -80)
        trans_clip.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)

        clip_mix = nt.nodes.new('ShaderNodeMixShader')
        clip_mix.location = (740, 120)
        nt.links.new(alpha_gt.outputs['Value'], clip_mix.inputs['Fac'])
        nt.links.new(trans_clip.outputs['BSDF'], clip_mix.inputs[1])
        nt.links.new(leaf_mix.outputs['Shader'], clip_mix.inputs[2])
        nt.links.new(clip_mix.outputs['Shader'], out.inputs['Surface'])


def upgrade_scene_materials():
    """Adds macro/micro breakup, AO grounding, shoreline wetness, timber grain, and relief highlights."""
    # 1. Summer Grass & Outer Grass (Rich saturated meadow greens, low specular to eliminate fireflies, zero chalky white sheen)
    for mname, macro_dark, macro_warm in [
        ('Mat_GrassSummer', (0.036, 0.095, 0.022, 1.0), (0.092, 0.160, 0.032, 1.0)),
        ('Mat_GrassOuter', (0.044, 0.102, 0.028, 1.0), (0.105, 0.165, 0.042, 1.0)),
    ]:
        mat = bpy.data.materials.get(mname)
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        albedo = _find_tex_node(nt, 'grass_summer_albedo')
        bump_prev = next((n for n in nt.nodes if n.type == 'BUMP'), None)
        if not (bsdf and albedo):
            continue

        geom = nt.nodes.new('ShaderNodeNewGeometry')
        geom.location = (-860, -280)

        hsv = nt.nodes.new('ShaderNodeHueSaturation')
        hsv.location = (-60, 260)
        hsv.inputs['Hue'].default_value = 0.490
        hsv.inputs['Saturation'].default_value = 1.06
        hsv.inputs['Value'].default_value = 0.44
        nt.links.new(albedo.outputs['Color'], hsv.inputs['Color'])

        n_macro = nt.nodes.new('ShaderNodeTexNoise')
        n_macro.location = (-640, -160)
        n_macro.inputs['Scale'].default_value = 0.055
        n_macro.inputs['Detail'].default_value = 4.0
        nt.links.new(geom.outputs['Position'], n_macro.inputs['Vector'])

        n_clump = nt.nodes.new('ShaderNodeTexNoise')
        n_clump.location = (-640, -340)
        n_clump.inputs['Scale'].default_value = 0.38
        n_clump.inputs['Detail'].default_value = 5.0
        nt.links.new(geom.outputs['Position'], n_clump.inputs['Vector'])

        sep_norm = nt.nodes.new('ShaderNodeSeparateXYZ')
        sep_norm.location = (-640, -500)
        nt.links.new(geom.outputs['Normal'], sep_norm.inputs['Vector'])

        patch_col = nt.nodes.new('ShaderNodeMixRGB')
        patch_col.location = (-360, -180)
        patch_col.inputs['Color1'].default_value = macro_dark
        patch_col.inputs['Color2'].default_value = macro_warm
        nt.links.new(n_macro.outputs['Fac'], patch_col.inputs['Fac'])

        blend_patch = nt.nodes.new('ShaderNodeMixRGB')
        blend_patch.blend_type = 'MIX'
        blend_patch.location = (-60, 80)
        blend_patch.inputs['Fac'].default_value = 0.42
        nt.links.new(hsv.outputs['Color'], blend_patch.inputs['Color1'])
        nt.links.new(patch_col.outputs['Color'], blend_patch.inputs['Color2'])

        clump_hsv = nt.nodes.new('ShaderNodeMapRange')
        clump_hsv.clamp = True
        clump_hsv.location = (-360, -380)
        clump_hsv.inputs['To Min'].default_value = 0.80
        clump_hsv.inputs['To Max'].default_value = 1.15
        nt.links.new(n_clump.outputs['Fac'], clump_hsv.inputs['Value'])

        slope_map = nt.nodes.new('ShaderNodeMapRange')
        slope_map.clamp = True
        slope_map.location = (-360, -540)
        slope_map.inputs['From Min'].default_value = 0.72
        slope_map.inputs['From Max'].default_value = 0.99
        slope_map.inputs['To Min'].default_value = 0.84
        slope_map.inputs['To Max'].default_value = 1.04
        nt.links.new(sep_norm.outputs['Z'], slope_map.inputs['Value'])

        val_mul = nt.nodes.new('ShaderNodeMath')
        val_mul.operation = 'MULTIPLY'
        val_mul.location = (-160, -440)
        nt.links.new(clump_hsv.outputs['Result'], val_mul.inputs[0])
        nt.links.new(slope_map.outputs['Result'], val_mul.inputs[1])

        hsv2 = nt.nodes.new('ShaderNodeHueSaturation')
        hsv2.location = (80, 120)
        nt.links.new(val_mul.outputs['Value'], hsv2.inputs['Value'])
        nt.links.new(blend_patch.outputs['Color'], hsv2.inputs['Color'])

        ao_col = _add_ao_multiply(nt, hsv2.outputs['Color'], distance=1.8, strength=0.38, loc=(220, 120))
        nt.links.new(ao_col, bsdf.inputs['Base Color'])

        # Fine grass blade micro-bump
        n_blade = nt.nodes.new('ShaderNodeTexNoise')
        n_blade.location = (-280, -680)
        n_blade.inputs['Scale'].default_value = 14.0
        n_blade.inputs['Detail'].default_value = 6.0
        n_blade.inputs['Roughness'].default_value = 0.60
        nt.links.new(geom.outputs['Position'], n_blade.inputs['Vector'])

        b_micro = nt.nodes.new('ShaderNodeBump')
        b_micro.location = (80, -300)
        b_micro.inputs['Strength'].default_value = 0.36
        b_micro.inputs['Distance'].default_value = 0.035
        nt.links.new(n_blade.outputs['Fac'], b_micro.inputs['Height'])
        if bump_prev is not None:
            nt.links.new(bump_prev.outputs['Normal'], b_micro.inputs['Normal'])
        nt.links.new(b_micro.outputs['Normal'], bsdf.inputs['Normal'])

        r_map = nt.nodes.new('ShaderNodeMapRange')
        r_map.clamp = True
        r_map.location = (80, -100)
        r_map.inputs['To Min'].default_value = 0.84
        r_map.inputs['To Max'].default_value = 0.96
        nt.links.new(n_clump.outputs['Fac'], r_map.inputs['Value'])
        nt.links.new(r_map.outputs['Result'], bsdf.inputs['Roughness'])
        _set_input(bsdf, 'Specular IOR Level', 0.06)
        _set_input(bsdf, 'Sheen Weight', 0.0)

    # 2. Granite Curb & Granite Light (Grounded weathered stone + masonry seams + Waterline Wetness Band)
    for mname, c_low, c_high in [
        ('Mat_GraniteCurb', (0.14, 0.138, 0.130, 1.0), (0.24, 0.235, 0.220, 1.0)),
        ('Mat_GraniteLight', (0.24, 0.235, 0.220, 1.0), (0.37, 0.360, 0.338, 1.0)),
    ]:
        mat = bpy.data.materials.get(mname)
        if not mat:
            continue
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Specular IOR Level', 0.35)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

        geom = nt.nodes.new('ShaderNodeNewGeometry')
        n_coarse = nt.nodes.new('ShaderNodeTexNoise')
        n_coarse.inputs['Scale'].default_value = 1.4
        n_coarse.inputs['Detail'].default_value = 6.0
        nt.links.new(geom.outputs['Position'], n_coarse.inputs['Vector'])

        n_grain = nt.nodes.new('ShaderNodeTexNoise')
        n_grain.inputs['Scale'].default_value = 18.0
        n_grain.inputs['Detail'].default_value = 8.0
        nt.links.new(geom.outputs['Position'], n_grain.inputs['Vector'])

        vor_joint = nt.nodes.new('ShaderNodeTexVoronoi')
        vor_joint.feature = 'DISTANCE_TO_EDGE'
        vor_joint.inputs['Scale'].default_value = 0.95
        nt.links.new(geom.outputs['Position'], vor_joint.inputs['Vector'])

        joint_edge = nt.nodes.new('ShaderNodeMapRange')
        joint_edge.clamp = True
        joint_edge.inputs['From Min'].default_value = 0.0
        joint_edge.inputs['From Max'].default_value = 0.045
        joint_edge.inputs['To Min'].default_value = 0.0
        joint_edge.inputs['To Max'].default_value = 1.0
        nt.links.new(vor_joint.outputs['Distance'], joint_edge.inputs['Value'])

        col_mix = nt.nodes.new('ShaderNodeMixRGB')
        col_mix.inputs['Color1'].default_value = c_low
        col_mix.inputs['Color2'].default_value = c_high
        nt.links.new(n_coarse.outputs['Fac'], col_mix.inputs['Fac'])

        grain_mul = nt.nodes.new('ShaderNodeMixRGB')
        grain_mul.blend_type = 'MULTIPLY'
        grain_mul.inputs['Fac'].default_value = 0.22
        nt.links.new(col_mix.outputs['Color'], grain_mul.inputs['Color1'])
        nt.links.new(n_grain.outputs['Color'], grain_mul.inputs['Color2'])

        joint_col = nt.nodes.new('ShaderNodeMixRGB')
        joint_col.inputs['Color1'].default_value = (0.09, 0.09, 0.085, 1.0)
        nt.links.new(joint_edge.outputs['Result'], joint_col.inputs['Fac'])
        nt.links.new(grain_mul.outputs['Color'], joint_col.inputs['Color2'])

        # Shoreline wetness band: damp dark mossy stone up to z=0.64 with wavy boundary
        sep_pos = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geom.outputs['Position'], sep_pos.inputs['Vector'])

        wave_off = nt.nodes.new('ShaderNodeMapRange')
        wave_off.inputs['To Min'].default_value = -0.05
        wave_off.inputs['To Max'].default_value = 0.05
        nt.links.new(n_coarse.outputs['Fac'], wave_off.inputs['Value'])

        z_pert = nt.nodes.new('ShaderNodeMath')
        z_pert.operation = 'ADD'
        nt.links.new(sep_pos.outputs['Z'], z_pert.inputs[0])
        nt.links.new(wave_off.outputs['Result'], z_pert.inputs[1])

        dry_mask = nt.nodes.new('ShaderNodeMapRange')
        dry_mask.clamp = True
        dry_mask.inputs['From Min'].default_value = 0.22
        dry_mask.inputs['From Max'].default_value = 0.64 if mname == 'Mat_GraniteCurb' else 0.44
        dry_mask.inputs['To Min'].default_value = 0.0
        dry_mask.inputs['To Max'].default_value = 1.0
        nt.links.new(z_pert.outputs['Value'], dry_mask.inputs['Value'])

        wet_tint = nt.nodes.new('ShaderNodeMixRGB')
        wet_tint.blend_type = 'MULTIPLY'
        wet_tint.inputs['Fac'].default_value = 1.0
        wet_tint.inputs['Color2'].default_value = (0.30, 0.34, 0.28, 1.0)
        nt.links.new(joint_col.outputs['Color'], wet_tint.inputs['Color1'])

        wet_dry_col = nt.nodes.new('ShaderNodeMixRGB')
        nt.links.new(dry_mask.outputs['Result'], wet_dry_col.inputs['Fac'])
        nt.links.new(wet_tint.outputs['Color'], wet_dry_col.inputs['Color1'])
        nt.links.new(joint_col.outputs['Color'], wet_dry_col.inputs['Color2'])

        ao_col = _add_ao_multiply(nt, wet_dry_col.outputs['Color'], distance=0.9, strength=0.40)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])

        r_wet_dry = nt.nodes.new('ShaderNodeMapRange')
        r_wet_dry.clamp = True
        r_wet_dry.inputs['To Min'].default_value = 0.16
        r_wet_dry.inputs['To Max'].default_value = 0.80
        nt.links.new(dry_mask.outputs['Result'], r_wet_dry.inputs['Value'])
        nt.links.new(r_wet_dry.outputs['Result'], bsdf.inputs['Roughness'])

        h_comb = nt.nodes.new('ShaderNodeMath')
        h_comb.operation = 'MULTIPLY'
        nt.links.new(joint_edge.outputs['Result'], h_comb.inputs[0])
        nt.links.new(n_grain.outputs['Fac'], h_comb.inputs[1])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.35
        bump.inputs['Distance'].default_value = 0.02
        nt.links.new(h_comb.outputs['Value'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    # 3. Wood Warm & Wood Dark (Stretched timber grain + AO + satin roughness)
    for mname, c1, c2 in [
        ('Mat_WoodWarm', (0.25, 0.135, 0.068, 1.0), (0.42, 0.24, 0.12, 1.0)),
        ('Mat_WoodDark', (0.095, 0.052, 0.030, 1.0), (0.18, 0.10, 0.058, 1.0)),
    ]:
        mat = bpy.data.materials.get(mname)
        if not mat:
            continue
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (0.7, 7.5, 2.0)
        nt.links.new(geom.outputs['Position'], mp.inputs['Vector'])
        ng = nt.nodes.new('ShaderNodeTexNoise')
        ng.inputs['Scale'].default_value = 2.4
        ng.inputs['Detail'].default_value = 8.0
        ng.inputs['Roughness'].default_value = 0.62
        nt.links.new(mp.outputs['Vector'], ng.inputs['Vector'])
        col = nt.nodes.new('ShaderNodeMixRGB')
        col.inputs['Color1'].default_value = c1
        col.inputs['Color2'].default_value = c2
        nt.links.new(ng.outputs['Fac'], col.inputs['Fac'])
        ao_col = _add_ao_multiply(nt, col.outputs['Color'], distance=0.55, strength=0.45)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])
        rmap = nt.nodes.new('ShaderNodeMapRange')
        rmap.clamp = True
        rmap.inputs['To Min'].default_value = 0.42
        rmap.inputs['To Max'].default_value = 0.68
        nt.links.new(ng.outputs['Fac'], rmap.inputs['Value'])
        nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.32
        bmp.inputs['Distance'].default_value = 0.012
        nt.links.new(ng.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    # 4. Crimson Lacquered Bridge Railing (Mat_FlagRed)
    flag_red = bpy.data.materials.get('Mat_FlagRed')
    if flag_red:
        nt = flag_red.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Coat Weight', 0.18)
        _set_input(bsdf, 'Coat Roughness', 0.25)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        nw = nt.nodes.new('ShaderNodeTexNoise')
        nw.inputs['Scale'].default_value = 2.2
        nw.inputs['Detail'].default_value = 5.0
        nt.links.new(geom.outputs['Position'], nw.inputs['Vector'])
        col = nt.nodes.new('ShaderNodeMixRGB')
        col.inputs['Color1'].default_value = (0.36, 0.036, 0.028, 1.0)
        col.inputs['Color2'].default_value = (0.48, 0.054, 0.040, 1.0)
        nt.links.new(nw.outputs['Fac'], col.inputs['Fac'])
        ao_col = _add_ao_multiply(nt, col.outputs['Color'], distance=0.45, strength=0.42)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])
        rmap = nt.nodes.new('ShaderNodeMapRange')
        rmap.clamp = True
        rmap.inputs['To Min'].default_value = 0.28
        rmap.inputs['To Max'].default_value = 0.46
        nt.links.new(nw.outputs['Fac'], rmap.inputs['Value'])
        nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.16
        bmp.inputs['Distance'].default_value = 0.008
        nt.links.new(nw.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    # 5. Pavilion Pillars (Dressed warm fine sandstone grain)
    p_tan = bpy.data.materials.get('Mat_PavilionPillarTan')
    if p_tan:
        nt = p_tan.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Roughness', 0.78)
        _set_input(bsdf, 'Specular IOR Level', 0.30)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = 14.0
        ns.inputs['Detail'].default_value = 6.0
        nt.links.new(geom.outputs['Position'], ns.inputs['Vector'])
        col = nt.nodes.new('ShaderNodeMixRGB')
        col.inputs['Color1'].default_value = (0.42, 0.34, 0.26, 1.0)
        col.inputs['Color2'].default_value = (0.51, 0.43, 0.34, 1.0)
        nt.links.new(ns.outputs['Fac'], col.inputs['Fac'])
        ao_col = _add_ao_multiply(nt, col.outputs['Color'], distance=1.2, strength=0.40)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.18
        bmp.inputs['Distance'].default_value = 0.008
        nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    p_red = bpy.data.materials.get('Mat_PavilionPillarRedwood')
    if p_red:
        nt = p_red.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Roughness', 0.48)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (5.0, 5.0, 0.6)
        nt.links.new(geom.outputs['Position'], mp.inputs['Vector'])
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = 3.2
        ns.inputs['Detail'].default_value = 6.0
        nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
        col = nt.nodes.new('ShaderNodeMixRGB')
        col.inputs['Color1'].default_value = (0.28, 0.085, 0.055, 1.0)
        col.inputs['Color2'].default_value = (0.42, 0.145, 0.095, 1.0)
        nt.links.new(ns.outputs['Fac'], col.inputs['Fac'])
        ao_col = _add_ao_multiply(nt, col.outputs['Color'], distance=1.0, strength=0.40)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.25
        bmp.inputs['Distance'].default_value = 0.01
        nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    # 6. Pavilion Slate Roof Tile (Mat_RoofPavilionTile)
    roof_pav = bpy.data.materials.get('Mat_RoofPavilionTile')
    if roof_pav and roof_pav.use_nodes:
        nt = roof_pav.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        albedo = _find_tex_node(nt, 'roof_slate_albedo')
        bmp = next((n for n in nt.nodes if n.type == 'BUMP'), None)
        if bsdf and albedo:
            for lk in list(nt.links):
                if lk.to_node == bsdf and lk.to_socket.name == 'Base Color':
                    nt.links.remove(lk)
            hsv = nt.nodes.new('ShaderNodeHueSaturation')
            hsv.inputs['Saturation'].default_value = 0.95
            hsv.inputs['Value'].default_value = 0.64
            nt.links.new(albedo.outputs['Color'], hsv.inputs['Color'])
            ao_col = _add_ao_multiply(nt, hsv.outputs['Color'], distance=0.8, strength=0.35)
            nt.links.new(ao_col, bsdf.inputs['Base Color'])
            rmap = nt.nodes.new('ShaderNodeMapRange')
            rmap.clamp = True
            rmap.inputs['To Min'].default_value = 0.30
            rmap.inputs['To Max'].default_value = 0.54
            nt.links.new(albedo.outputs['Color'], rmap.inputs['Value'])
            nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
            if bmp:
                bmp.inputs['Strength'].default_value = 0.75

    # 7. Brick Walkway & Checker Curb
    for mname, img_key in [('Mat_BrickWalkway', 'brick_walkway_albedo'), ('Mat_CheckerCurb', 'checker_curb')]:
        mat = bpy.data.materials.get(mname)
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        albedo = _find_tex_node(nt, img_key)
        bmp = next((n for n in nt.nodes if n.type == 'BUMP'), None)
        if not (bsdf and albedo):
            continue
        for lk in list(nt.links):
            if lk.to_node == bsdf and lk.to_socket.name == 'Base Color':
                nt.links.remove(lk)
        hsv = nt.nodes.new('ShaderNodeHueSaturation')
        hsv.inputs['Saturation'].default_value = 0.82
        hsv.inputs['Value'].default_value = 0.72
        nt.links.new(albedo.outputs['Color'], hsv.inputs['Color'])
        ao_col = _add_ao_multiply(nt, hsv.outputs['Color'], distance=0.7, strength=0.35)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        nr = nt.nodes.new('ShaderNodeTexNoise')
        nr.inputs['Scale'].default_value = 0.45
        nt.links.new(geom.outputs['Position'], nr.inputs['Vector'])
        rmap = nt.nodes.new('ShaderNodeMapRange')
        rmap.clamp = True
        rmap.inputs['To Min'].default_value = 0.62
        rmap.inputs['To Max'].default_value = 0.86
        nt.links.new(nr.outputs['Fac'], rmap.inputs['Value'])
        nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])
        if bmp:
            bmp.inputs['Strength'].default_value = 0.62

    # 8. Hill Mural & Crenellation (Metallic gold sheen contrast + deep relief bump)
    mural = bpy.data.materials.get('Mat_HillMural')
    if mural and mural.use_nodes:
        nt = mural.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        albedo = _find_tex_node(nt, 'hill_mural_albedo')
        metal_tex = _find_tex_node(nt, 'hill_mural_metal')
        bmp = next((n for n in nt.nodes if n.type == 'BUMP'), None)
        if bsdf and albedo:
            for lk in list(nt.links):
                if lk.to_node == bsdf and lk.to_socket.name == 'Base Color':
                    nt.links.remove(lk)
            hsv = nt.nodes.new('ShaderNodeHueSaturation')
            hsv.inputs['Saturation'].default_value = 1.05
            hsv.inputs['Value'].default_value = 0.80
            nt.links.new(albedo.outputs['Color'], hsv.inputs['Color'])
            ao_col = _add_ao_multiply(nt, hsv.outputs['Color'], distance=1.4, strength=0.32)
            nt.links.new(ao_col, bsdf.inputs['Base Color'])
            if bmp:
                bmp.inputs['Strength'].default_value = 0.88
                bmp.inputs['Distance'].default_value = 0.075
            if metal_tex:
                rmap = nt.nodes.new('ShaderNodeMapRange')
                rmap.clamp = True
                rmap.inputs['To Min'].default_value = 0.78
                rmap.inputs['To Max'].default_value = 0.22
                nt.links.new(metal_tex.outputs['Color'], rmap.inputs['Value'])
                nt.links.new(rmap.outputs['Result'], bsdf.inputs['Roughness'])

    cren = bpy.data.materials.get('Mat_MuralCrenellation')
    if cren:
        nt = cren.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Roughness', 0.84)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        nm = nt.nodes.new('ShaderNodeTexNoise')
        nm.inputs['Scale'].default_value = 3.5
        nm.inputs['Detail'].default_value = 7.0
        nt.links.new(geom.outputs['Position'], nm.inputs['Vector'])
        col = nt.nodes.new('ShaderNodeMixRGB')
        col.inputs['Color1'].default_value = (0.18, 0.135, 0.125, 1.0)
        col.inputs['Color2'].default_value = (0.28, 0.215, 0.195, 1.0)
        nt.links.new(nm.outputs['Fac'], col.inputs['Fac'])
        ao_col = _add_ao_multiply(nt, col.outputs['Color'], distance=0.8, strength=0.42)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.55
        bmp.inputs['Distance'].default_value = 0.03
        nt.links.new(nm.outputs['Fac'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    # 9. Landscape Rock Granite Boulders (Voronoi fracture + upward moss tint + AO)
    rock = bpy.data.materials.get('Mat_RockGranite')
    if rock:
        nt = rock.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        _set_input(bsdf, 'Roughness', 0.86)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
        geom = nt.nodes.new('ShaderNodeNewGeometry')
        nr = nt.nodes.new('ShaderNodeTexNoise')
        nr.inputs['Scale'].default_value = 2.8
        nr.inputs['Detail'].default_value = 8.0
        nr.inputs['Roughness'].default_value = 0.68
        nt.links.new(geom.outputs['Position'], nr.inputs['Vector'])
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 1.6
        nt.links.new(geom.outputs['Position'], vor.inputs['Vector'])

        col_rock = nt.nodes.new('ShaderNodeMixRGB')
        col_rock.inputs['Color1'].default_value = (0.24, 0.23, 0.21, 1.0)
        col_rock.inputs['Color2'].default_value = (0.44, 0.42, 0.38, 1.0)
        nt.links.new(nr.outputs['Fac'], col_rock.inputs['Fac'])

        sep_n = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])
        moss_mask = nt.nodes.new('ShaderNodeMapRange')
        moss_mask.clamp = True
        moss_mask.inputs['From Min'].default_value = 0.62
        moss_mask.inputs['From Max'].default_value = 0.90
        moss_mask.inputs['To Min'].default_value = 0.0
        moss_mask.inputs['To Max'].default_value = 0.38
        nt.links.new(sep_n.outputs['Z'], moss_mask.inputs['Value'])

        col_moss = nt.nodes.new('ShaderNodeMixRGB')
        col_moss.inputs['Color2'].default_value = (0.14, 0.19, 0.08, 1.0)
        nt.links.new(moss_mask.outputs['Result'], col_moss.inputs['Fac'])
        nt.links.new(col_rock.outputs['Color'], col_moss.inputs['Color1'])

        ao_col = _add_ao_multiply(nt, col_moss.outputs['Color'], distance=1.5, strength=0.48)
        nt.links.new(ao_col, bsdf.inputs['Base Color'])

        h_mix = nt.nodes.new('ShaderNodeMath')
        h_mix.operation = 'MULTIPLY'
        nt.links.new(vor.outputs['Distance'], h_mix.inputs[0])
        nt.links.new(nr.outputs['Fac'], h_mix.inputs[1])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.inputs['Strength'].default_value = 0.88
        bmp.inputs['Distance'].default_value = 0.14
        nt.links.new(h_mix.outputs['Value'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])


def _make_petal_mat(name, c1, c2, roughness=0.55):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    _set_input(bsdf, 'Roughness', roughness)
    _set_input(bsdf, 'Specular IOR Level', 0.32)
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 12.0
    nt.links.new(geom.outputs['Position'], ns.inputs['Vector'])
    col = nt.nodes.new('ShaderNodeMixRGB')
    col.inputs['Color1'].default_value = c1
    col.inputs['Color2'].default_value = c2
    nt.links.new(ns.outputs['Fac'], col.inputs['Fac'])
    nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])

    trans = nt.nodes.new('ShaderNodeBsdfTranslucent')
    nt.links.new(col.outputs['Color'], trans.inputs['Color'])
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = 0.35
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[1])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return mat


def _make_reed_mat():
    mat = bpy.data.materials.get('Mat_ReedBlade') or bpy.data.materials.new('Mat_ReedBlade')
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    _set_input(bsdf, 'Roughness', 0.48)
    _set_input(bsdf, 'Specular IOR Level', 0.42)

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geom.outputs['Position'], sep.inputs['Vector'])
    z_map = nt.nodes.new('ShaderNodeMapRange')
    z_map.clamp = True
    z_map.inputs['From Min'].default_value = 0.20
    z_map.inputs['From Max'].default_value = 1.25
    nt.links.new(sep.outputs['Z'], z_map.inputs['Value'])

    col = nt.nodes.new('ShaderNodeMixRGB')
    col.inputs['Color1'].default_value = (0.045, 0.115, 0.032, 1.0)
    col.inputs['Color2'].default_value = (0.145, 0.245, 0.055, 1.0)
    nt.links.new(z_map.outputs['Result'], col.inputs['Fac'])
    nt.links.new(col.outputs['Color'], bsdf.inputs['Base Color'])

    trans = nt.nodes.new('ShaderNodeBsdfTranslucent')
    trans.inputs['Color'].default_value = (0.19, 0.31, 0.06, 1.0)
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs['Fac'].default_value = 0.34
    nt.links.new(bsdf.outputs['BSDF'], mix.inputs[1])
    nt.links.new(trans.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    return mat


def _add_card_quad_to_bm(bm, uv_layer, mid, origin, right, up, uv_rect, bend=0.05):
    u0, v0, u1, v1 = uv_rect
    w = right.length
    h = up.length
    r_dir = right.normalized()
    u_dir = up.normalized()
    n_dir = r_dir.cross(u_dir).normalized()

    p00 = origin - right * 0.5
    p10 = origin + right * 0.5
    p0m = origin - right * 0.46 + up * 0.55 + n_dir * (bend * h)
    p1m = origin + right * 0.46 + up * 0.55 + n_dir * (bend * h)
    p01 = origin - right * 0.42 + up + n_dir * (bend * h * 1.4)
    p11 = origin + right * 0.42 + up + n_dir * (bend * h * 1.4)

    v00 = bm.verts.new(p00)
    v10 = bm.verts.new(p10)
    v0m = bm.verts.new(p0m)
    v1m = bm.verts.new(p1m)
    v01 = bm.verts.new(p01)
    v11 = bm.verts.new(p11)

    vm = 0.5 * (v0 + v1)
    for verts, uvs in [
        ([v00, v10, v1m, v0m], [(u0, v0), (u1, v0), (u1, vm), (u0, vm)]),
        ([v0m, v1m, v11, v01], [(u0, vm), (u1, vm), (u1, v1), (u0, v1)]),
    ]:
        f = bm.faces.new(verts)
        f.material_index = mid
        f.smooth = True
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv


def polish_siyuan_foreground_geometry():
    """
    1) Removes blocky pink/white marshmallow flower cylinders from the lake island.
    2) Subdivides & naturally crags granite hill boulders.
    3) Builds organic island cosmos flowerbeds & natural shoreline reed clusters.
    """
    lake_obj = bpy.data.objects.get('SiyuanLake_Hills_Mural_Pavilions')
    if lake_obj is not None and lake_obj.type == 'MESH':
        mesh = lake_obj.data
        mats = list(mesh.materials)
        cosmos_mids = {i for i, m in enumerate(mats) if m and m.name in ('Mat_CosmosPink', 'Mat_CosmosWhite')}
        rock_mids = {i for i, m in enumerate(mats) if m and m.name == 'Mat_RockGranite'}

        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()

        del_faces = [f for f in bm.faces if f.material_index in cosmos_mids]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context='FACES')
            bm.faces.ensure_lookup_table()

        rock_faces = [f for f in bm.faces if f.material_index in rock_mids]
        if rock_faces:
            rock_edges = list({e for f in rock_faces for e in f.edges})
            bmesh.ops.subdivide_edges(bm, edges=rock_edges, cuts=2, use_grid_fill=True)
            bm.normal_update()
            bm.faces.ensure_lookup_table()
            rock_verts = [
                v for v in bm.verts
                if v.link_faces and all(lf.material_index in rock_mids for lf in v.link_faces)
            ]
            for v in rock_verts:
                x, y, z = v.co.x, v.co.y, v.co.z
                disp = (
                    0.18 * math.sin(x * 1.9 + y * 1.3) * math.cos(z * 2.1)
                    + 0.09 * math.sin(x * 4.3 - z * 3.7 + y * 2.8)
                    + 0.05 * math.cos(y * 7.1 + x * 5.2)
                )
                v.co += v.normal * disp
            for f in bm.faces:
                if f.material_index in rock_mids:
                    f.smooth = True

        bm.to_mesh(mesh)
        bm.free()
        mesh.update()

    # Build new Siyuan_Island_Cosmos_And_Reeds object
    existing = bpy.data.objects.get('Siyuan_Island_Cosmos_And_Reeds')
    if existing:
        bpy.data.objects.remove(existing, do_unlink=True)

    col = bpy.data.collections.get('09_SiyuanLake_Hills_Pavilions') or bpy.context.scene.collection
    m_shrub = bpy.data.materials.get('Mat_FoliageShrubCard')
    m_stem = bpy.data.materials.get('Mat_ReedBlade') or _make_reed_mat()
    m_pink = _make_petal_mat('Mat_CosmosPetalPink', (0.72, 0.22, 0.42, 1.0), (0.90, 0.42, 0.62, 1.0))
    m_white = _make_petal_mat('Mat_CosmosPetalWhite', (0.86, 0.84, 0.80, 1.0), (0.96, 0.94, 0.90, 1.0))
    m_gold = _make_petal_mat('Mat_CosmosCenterGold', (0.78, 0.56, 0.06, 1.0), (0.94, 0.72, 0.12, 1.0), roughness=0.72)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new('UVMap')
    slot_map = {}

    def slot(mat):
        if mat.name not in slot_map:
            slot_map[mat.name] = (len(slot_map), mat)
        return slot_map[mat.name][0]

    rng = random.Random(202608)
    ix, iy = 158.0, 25.0
    shrub_quads = [
        (0.03, 0.53, 0.47, 0.97),
        (0.53, 0.53, 0.97, 0.97),
        (0.03, 0.03, 0.47, 0.47),
        (0.53, 0.03, 0.97, 0.47),
    ]

    # Island cosmos flowerbeds along oval rim, skipping bridge landing [122..166 deg]
    tuft_count = 28
    for ti in range(tuft_count):
        ang_deg = (ti / tuft_count) * 360.0 + rng.uniform(-4.0, 4.0)
        if 122.0 <= (ang_deg % 360.0) <= 166.0:
            continue
        ang = math.radians(ang_deg)
        rad = rng.uniform(5.75, 6.25)
        tx = ix + math.cos(ang) * rad * 1.18
        ty = iy + math.sin(ang) * rad * 0.92
        tz = 0.96

        if m_shrub is not None:
            mid_s = slot(m_shrub)
            for ci in range(3):
                ca = ang + ci * (math.tau / 3.0) + rng.uniform(-0.3, 0.3)
                cw = rng.uniform(0.38, 0.54)
                ch = rng.uniform(0.36, 0.52)
                right = Vector((math.cos(ca) * cw, math.sin(ca) * cw, 0.0))
                up = Vector((math.sin(ca) * 0.08, -math.cos(ca) * 0.08, ch))
                _add_card_quad_to_bm(bm, uv_layer, mid_s, Vector((tx, ty, tz)), right, up, rng.choice(shrub_quads), bend=0.14)

        # Delicate stems & 5-petal cosmos blossoms
        mid_st = slot(m_stem)
        mid_gl = slot(m_gold)
        for bi in range(5):
            bx = tx + rng.uniform(-0.42, 0.42)
            by = ty + rng.uniform(-0.42, 0.42)
            bh = rng.uniform(0.28, 0.58)
            lean_ang = rng.uniform(0.0, math.tau)
            lx = math.cos(lean_ang) * rng.uniform(0.04, 0.14)
            ly = math.sin(lean_ang) * rng.uniform(0.04, 0.14)

            p0 = Vector((bx, by, tz))
            p1 = Vector((bx + lx * 0.5, by + ly * 0.5, tz + bh * 0.55))
            p2 = Vector((bx + lx, by + ly, tz + bh))
            perp = Vector((-math.sin(lean_ang), math.cos(lean_ang), 0.0)) * 0.008
            v0a = bm.verts.new(p0 - perp)
            v0b = bm.verts.new(p0 + perp)
            v1a = bm.verts.new(p1 - perp * 0.8)
            v1b = bm.verts.new(p1 + perp * 0.8)
            v2a = bm.verts.new(p2 - perp * 0.5)
            v2b = bm.verts.new(p2 + perp * 0.5)
            for vs in ([v0a, v0b, v1b, v1a], [v1a, v1b, v2b, v2a]):
                f = bm.faces.new(vs)
                f.material_index = mid_st

            # 5-petal cosmos head tilted upward/outward
            mid_pet = slot(m_pink if (ti + bi) % 3 != 0 else m_white)
            tilt = Euler((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, math.tau)), 'XYZ').to_matrix()
            prad = rng.uniform(0.068, 0.098)
            vc_top = bm.verts.new(p2 + tilt @ Vector((0, 0, 0.006)))
            for pi in range(5):
                pa = pi * (math.tau / 5.0)
                a_l = pa - 0.36
                a_r = pa + 0.36
                dir_c = Vector((math.cos(pa), math.sin(pa), 0.16)) * prad
                dir_l = Vector((math.cos(a_l), math.sin(a_l), 0.12)) * (prad * 0.82)
                dir_r = Vector((math.cos(a_r), math.sin(a_r), 0.12)) * (prad * 0.82)
                vp_l = bm.verts.new(p2 + tilt @ dir_l)
                vp_c = bm.verts.new(p2 + tilt @ dir_c)
                vp_r = bm.verts.new(p2 + tilt @ dir_r)
                fp = bm.faces.new([vc_top, vp_l, vp_c, vp_r])
                fp.material_index = mid_pet
                fp.smooth = True

            # Tiny golden flower disc
            d_verts = []
            for di in range(5):
                da = di * (math.tau / 5.0)
                d_verts.append(bm.verts.new(p2 + tilt @ Vector((math.cos(da) * 0.018, math.sin(da) * 0.018, 0.009))))
            fd = bm.faces.new(d_verts)
            fd.material_index = mid_gl

    # Shoreline shallow-water reed clusters (away from Waterfront lens line-of-sight & pavilion front)
    reed_pockets = [
        (124.8, 13.5), (126.2, 3.5), (131.5, -13.5),
        (136.8, 36.2), (192.5, 26.5), (194.2, 8.0),
        (149.2, 18.2), (168.4, 21.8), (166.8, 32.0),
    ]
    mid_reed = slot(m_stem)
    for rx_c, ry_c in reed_pockets:
        for _ in range(18):
            bx = rx_c + rng.uniform(-0.85, 0.85)
            by = ry_c + rng.uniform(-0.85, 0.85)
            bh = rng.uniform(0.72, 1.42)
            bw = rng.uniform(0.024, 0.038)
            az = rng.uniform(0.0, math.tau)
            arch = rng.uniform(0.18, 0.42)
            dx, dy = math.cos(az), math.sin(az)
            px, py = -dy, dx

            pts_center = [
                Vector((bx, by, 0.14)),
                Vector((bx + dx * arch * 0.25, by + dy * arch * 0.25, 0.14 + bh * 0.36)),
                Vector((bx + dx * arch * 0.65, by + dy * arch * 0.65, 0.14 + bh * 0.74)),
                Vector((bx + dx * arch, by + dy * arch, 0.14 + bh)),
            ]
            widths = [bw, bw * 0.78, bw * 0.42, bw * 0.08]
            rings = []
            for pc, ww in zip(pts_center, widths):
                rings.append((
                    bm.verts.new(pc - Vector((px * ww, py * ww, 0.0))),
                    bm.verts.new(pc + Vector((px * ww, py * ww, 0.0))),
                ))
            for ri in range(len(rings) - 1):
                f = bm.faces.new([rings[ri][0], rings[ri][1], rings[ri + 1][1], rings[ri + 1][0]])
                f.material_index = mid_reed
                f.smooth = True

    mesh_new = bpy.data.meshes.new('Siyuan_Island_Cosmos_And_Reeds')
    bm.to_mesh(mesh_new)
    bm.free()
    for _, mat in sorted(slot_map.values(), key=lambda x: x[0]):
        mesh_new.materials.append(mat)
    mesh_new.update()

    obj_new = bpy.data.objects.new('Siyuan_Island_Cosmos_And_Reeds', mesh_new)
    col.objects.link(obj_new)


def setup_cameras_and_compositor(scene, cam_filters, is_qa, exposure=-0.22):
    """Sets up Cam_06 + new Hero Waterfront camera, Cycles settings, and photographic compositor."""
    # Ensure Waterfront camera exists and frames island pavilion, bridge, mural, and hilltop pavilion cleanly
    wf_cam = bpy.data.objects.get('Cam_06_Hero_Waterfront')
    if wf_cam is None:
        cam_data = bpy.data.cameras.new('Cam_06_Hero_Waterfront')
        cam_data.lens = 19.5
        cam_data.clip_start = 0.2
        cam_data.clip_end = 2500.0
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = 45.0
        cam_data.dof.aperture_fstop = 8.0
        wf_cam = bpy.data.objects.new('Cam_06_Hero_Waterfront', cam_data)
        pos = Vector((120.5, 29.0, 2.90))
        target = Vector((166.0, -7.0, 3.55))
        wf_cam.location = pos
        wf_cam.rotation_euler = (target - pos).normalized().to_track_quat('-Z', 'Y').to_euler()
        col_cam = bpy.data.collections.get('12_Cameras_SummerLighting') or scene.collection
        col_cam.objects.link(wf_cam)

    cam06 = bpy.data.objects.get('Cam_06_SiyuanLake_Mural_HillPavilion')
    all_targets = [
        ('Cam_06', cam06, 'SiyuanLake_Photoreal_Cam06.png'),
        ('Waterfront', wf_cam, 'SiyuanLake_Photoreal_Waterfront.png'),
    ]
    if cam_filters:
        selected = [
            t for t in all_targets
            if any(
                flt.lower() == t[0].lower()
                or (t[1] is not None and flt.lower() == t[1].name.lower())
                for flt in cam_filters
            )
        ]
    else:
        selected = all_targets

    # Cycles settings (Blender 4.0.2 without OIDN - tuned for silky low-noise convergence)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 20
    scene.cycles.blur_glossy = 1.0
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 3.0
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.samples = 20 if is_qa else 56
    scene.cycles.adaptive_threshold = 0.04 if is_qa else 0.025

    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = exposure

    scene.render.resolution_x = 800 if is_qa else 1600
    scene.render.resolution_y = 450 if is_qa else 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'

    # Mist pass & photographic compositor
    vl = scene.view_layers[0]
    vl.use_pass_mist = True
    if scene.world:
        scene.world.mist_settings.use_mist = True
        scene.world.mist_settings.start = 32.0
        scene.world.mist_settings.depth = 240.0
        scene.world.mist_settings.falloff = 'QUADRATIC'

    scene.use_nodes = True
    cnt = scene.node_tree
    cnt.nodes.clear()

    rl = cnt.nodes.new('CompositorNodeRLayers')
    rl.location = (-700, 0)

    # Sky-safe aerial perspective mist (excluded where Mist >= 0.995 sky background)
    sky_mask = cnt.nodes.new('CompositorNodeMath')
    sky_mask.operation = 'LESS_THAN'
    sky_mask.inputs[1].default_value = 0.995
    sky_mask.location = (-440, -180)
    cnt.links.new(rl.outputs['Mist'], sky_mask.inputs[0])

    mist_masked = cnt.nodes.new('CompositorNodeMath')
    mist_masked.operation = 'MULTIPLY'
    mist_masked.location = (-260, -180)
    cnt.links.new(rl.outputs['Mist'], mist_masked.inputs[0])
    cnt.links.new(sky_mask.outputs['Value'], mist_masked.inputs[1])

    mist_fac = cnt.nodes.new('CompositorNodeMath')
    mist_fac.operation = 'MULTIPLY'
    mist_fac.inputs[1].default_value = 0.12
    mist_fac.location = (-80, -180)
    cnt.links.new(mist_masked.outputs['Value'], mist_fac.inputs[0])

    mist_mix = cnt.nodes.new('CompositorNodeMixRGB')
    mist_mix.blend_type = 'MIX'
    mist_mix.location = (110, 0)
    mist_mix.inputs[2].default_value = (0.56, 0.70, 0.88, 1.0)
    cnt.links.new(mist_fac.outputs['Value'], mist_mix.inputs['Fac'])
    cnt.links.new(rl.outputs['Image'], mist_mix.inputs[1])

    # Optical soft fog glare on bright sun speculars
    glare = cnt.nodes.new('CompositorNodeGlare')
    glare.location = (320, 0)
    glare.glare_type = 'FOG_GLOW'
    glare.quality = 'HIGH'
    glare.threshold = 1.6
    glare.size = 7
    glare.mix = -0.86
    cnt.links.new(mist_mix.outputs['Image'], glare.inputs['Image'])

    # Subtle photographic film color balance
    cb = cnt.nodes.new('CompositorNodeColorBalance')
    cb.location = (530, 0)
    cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.985, 0.995, 1.012)
    cb.gamma = (1.0, 1.0, 1.0)
    cb.gain = (1.022, 1.005, 0.980)
    cnt.links.new(glare.outputs['Image'], cb.inputs['Image'])

    # Whisper optical lens vignette
    emask = cnt.nodes.new('CompositorNodeEllipseMask')
    emask.location = (320, -260)
    emask.x = 0.5
    emask.y = 0.5
    emask.width = 0.92
    emask.height = 0.92

    eblur = cnt.nodes.new('CompositorNodeBlur')
    eblur.location = (530, -260)
    eblur.filter_type = 'GAUSS'
    eblur.use_relative = True
    eblur.factor_x = 22.0
    eblur.factor_y = 22.0
    cnt.links.new(emask.outputs['Mask'], eblur.inputs['Image'])

    vig_mix = cnt.nodes.new('CompositorNodeMixRGB')
    vig_mix.blend_type = 'MULTIPLY'
    vig_mix.location = (760, 0)
    vig_mix.inputs['Fac'].default_value = 0.10
    cnt.links.new(cb.outputs['Image'], vig_mix.inputs[1])
    cnt.links.new(eblur.outputs['Image'], vig_mix.inputs[2])

    comp = cnt.nodes.new('CompositorNodeComposite')
    comp.location = (980, 0)
    cnt.links.new(vig_mix.outputs['Image'], comp.inputs['Image'])

    return selected


def main():
    args = parse_args()
    is_qa = args.qa or (not args.final)
    t_start = time.time()

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    scene = bpy.context.scene

    setup_photoreal_world_and_lighting(scene, sun_rot_deg=args.sun_rot, sun_elev_deg=args.sun_elev)
    upgrade_water_materials()
    upgrade_foliage_materials()
    upgrade_scene_materials()
    polish_siyuan_foreground_geometry()
    targets = setup_cameras_and_compositor(scene, args.cams, is_qa=is_qa, exposure=args.exposure)

    out_dir = os.path.join(ROOT_DIR, 'renders', 'qa') if is_qa else os.path.join(ROOT_DIR, 'renders')
    os.makedirs(out_dir, exist_ok=True)

    print(
        f'Photoreal look-dev setup done in {time.time() - t_start:.1f}s. '
        f'Rendering {len(targets)} view(s) [{"QA" if is_qa else "FINAL"} '
        f'{scene.render.resolution_x}x{scene.render.resolution_y} @ {scene.cycles.samples} spp, '
        f'sun_elev={args.sun_elev}°, sun_rot={args.sun_rot}°, exp={args.exposure}]...'
    )

    for key, cam_obj, fname in targets:
        if cam_obj is None:
            print(f'Warning: camera {key} not found, skipping.')
            continue
        t0 = time.time()
        scene.camera = cam_obj
        out_path = os.path.join(out_dir, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f'  Rendered {out_path} in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
