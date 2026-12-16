#!/usr/bin/env python3
"""
Master Blender Builder for 张北县第一中学 (新校区) — Summer High-Detail 3D Model.
Generates full architectural geometry, summer terrain, Siyuan Lake, hills, sports complex,
lush vegetation, 12 showcase cameras, Nishita Summer Sky + real-time EEVEE/Cycles rig,
packs all textures, and exports .blend, .glb, and .fbx into ../output/.

Usage:
  blender --background --python blender/build_campus.py
"""
import math
import os
import sys
import time
import bpy
from mathutils import Vector

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from build_academic_buildings import build_academic_buildings
from build_gates_clock import build_gates_and_clock
from build_lake_hill_sports import build_lake_hill_sports
from build_living_nw_east import build_living_nw_east
from build_terrain_roads import build_terrain_roads
from build_vegetation_props import build_vegetation_props
from geo_utils import ensure_collection, link_object
from materials import build_material_library

ROOT_DIR = os.path.dirname(THIS_DIR)
OUT_DIR = os.path.join(ROOT_DIR, 'output')
os.makedirs(OUT_DIR, exist_ok=True)


def _setup_lighting_and_render(col):
    scene = bpy.context.scene

    # World Sky Dome (Nishita physical summer daylight without duplicate disc; SUN lamp casts shadows)
    world = bpy.data.worlds.new('Summer_World')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(55.0)
    sky.sun_rotation = math.radians(142.0)
    sky.air_density = 1.0
    sky.dust_density = 0.8
    sky.ozone_density = 1.2
    bg.inputs['Strength'].default_value = 0.55
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Primary Summer Sun Light (works in Cycles, real-time EEVEE, glTF & FBX!)
    sun_data = bpy.data.lights.new('Summer_Sun', type='SUN')
    sun_data.energy = 4.6
    sun_data.color = (1.0, 0.96, 0.90)
    sun_data.angle = math.radians(1.15)
    sun_obj = bpy.data.objects.new('Summer_Sun', sun_data)
    sun_pos = Vector((-165.0, -210.0, 385.0))
    sun_dir = (Vector((0.0, 0.0, 0.0)) - sun_pos).normalized()
    sun_obj.location = (0.0, 0.0, 80.0)
    sun_obj.rotation_euler = sun_dir.to_track_quat('-Z', 'Y').to_euler()
    link_object(sun_obj, col)

    # Subtle North-sky fill sun (zero shadow) so shaded North slopes & lake mural glow naturally like Bashang noon bounce
    fill_data = bpy.data.lights.new('Sky_Bounce_Fill', type='SUN')
    fill_data.energy = 0.65
    fill_data.color = (0.82, 0.90, 1.0)
    if hasattr(fill_data, 'use_shadow'):
        fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new('Sky_Bounce_Fill', fill_data)
    fill_dir = Vector((-0.2, -0.6, -0.78)).normalized()
    fill_obj.location = (0.0, 0.0, 85.0)
    fill_obj.rotation_euler = fill_dir.to_track_quat('-Z', 'Y').to_euler()
    link_object(fill_obj, col)

    # Render Engine: Cycles CPU + OIDN Denoiser
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 24
    enum_items = [it.identifier for it in scene.cycles.bl_rna.properties['denoiser'].enum_items]
    if 'OPENIMAGEDENOISE' in enum_items:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    elif enum_items:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = enum_items[0]
    else:
        scene.cycles.use_denoising = False

    # Configure Real-Time EEVEE properties as well so PC users switching to EEVEE get instant crisp visuals
    if hasattr(scene, 'eevee'):
        scene.eevee.use_gtao = True
        scene.eevee.use_bloom = False
        scene.eevee.shadow_cascade_size = '2048'
        scene.eevee.shadow_cube_size = '1024'

    # Color management (AgX)
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = -0.25

    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'


def _add_camera(col, name, pos, target, lens=30.0):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_start = 0.5
    cam_data.clip_end = 2500.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(pos)
    direction = (Vector(target) - Vector(pos)).normalized()
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_object(cam_obj, col)
    return cam_obj


def _build_cameras(col):
    cams = [
        # 1. Full Summer Aerial Overview
        ('Cam_01_Overview', (-230.0, -295.0, 210.0), (55.0, 25.0, 0.0), 28.0),
        # 2. West Gate Entrance Axis looking East down canal to Clock Tower ("开拓的一中") & Observatory
        ('Cam_02_WestGate_Axis', (-256.0, 2.0, 11.5), (-45.0, 2.0, 8.0), 30.0),
        # 3. Drone shot matching IMG_5974: 5 White E-Bike Sheds, NW curving garden, ┌-shaped Glass Corridor, West Gate & Dorms
        ('Cam_03_NW_Garden_Corridor_Sheds', (-242.0, 22.0, 96.0), (-125.0, 48.0, 4.0), 26.0),
        # 4. South Ceremonial Axis matching 万图图09: Clock Tower ("腾飞的一中"), Report Hall & TWO southern teaching south 2nd-floor stairs!
        ('Cam_04_ClockTower_SouthStairs', (-7.5, -60.0, 11.5), (0.0, 2.0, 12.0), 26.0),
        # 5. Monumental Curved-Colonnade South Gate Front View + "张北一中" wall + Medallion + Clock Tower
        ('Cam_05_SouthGate_Plaza', (-14.0, -196.0, 12.5), (0.0, -132.0, 4.0), 28.0),
        # 6. Siyuan Lake NW Shore looking SE matching IMG_20250822_143250: Island Pavilion + North-Slope Mural + SE Hilltop Pavilion!
        ('Cam_06_SiyuanLake_Mural_HillPavilion', (126.0, 48.0, 9.0), (170.0, -22.0, 4.5), 22.0),
        # 7. Dormitories & 1-Story Outer-Side Connecting Corridors (NW & NE) + Zhuoxing Complex
        ('Cam_07_Dorms_OuterCorridor', (-154.0, 92.0, 14.5), (-105.0, 132.0, 7.5), 26.0),
        # 8. 400m Track, 10-Bay Tensile Grandstand, 3-Flagpole Dais & Yuanzhongdu Museum
        ('Cam_08_Stadium_Museum', (232.0, -88.0, 58.0), (355.0, 42.0, 5.0), 28.0),
        # 9. Report Hall ("报告厅" double V-stairs) & North Complex ("卓行楼" + "校园风采" boards)
        ('Cam_09_ReportHall_Zhuoxing', (-15.0, -4.0, 15.8), (2.0, 68.0, 7.8), 24.0),
        # 10. NE Canteen South Portico ("文明用餐...") + Roof Solar Array matching IMG_5970
        ('Cam_10_Canteen_Portrait', (168.0, 112.5, 3.2), (185.0, 134.0, 6.5), 20.0),
        # 11. Observatory Lab North Portal & Geodesic Silver Dome matching 万图图07
        ('Cam_11_Observatory_Portrait', (-186.0, 18.0, 12.5), (-151.0, -32.0, 14.5), 26.0),
        # 12. Clock Tower East Face ("卓越的一中") & Teaching East Wings / Siyuan Lake backdrop
        ('Cam_12_East_ClockTower', (48.0, -14.0, 13.5), (0.0, 0.0, 17.5), 26.0),
    ]
    created = []
    for name, pos, target, lens in cams:
        created.append(_add_camera(col, name, pos, target, lens))
    bpy.context.scene.camera = created[0]
    return created


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    M = build_material_library()
    print(f'[1/7] Built {len(M)} PBR materials.')

    build_terrain_roads(M)
    print('[2/7] Built terrain, Siyuan Hill, roads, NW curving garden, and perimeter fence.')

    build_gates_and_clock(M)
    print('[3/7] Built West Gate, Rebuilt South Gate, and 3-Face Clock Tower.')

    build_academic_buildings(M)
    print('[4/7] Built Teaching Wings (with south stairs), Observatory, Report Hall, and Zhuoxing Complex.')

    build_living_nw_east(M)
    print('[5/7] Built Dorms + outer corridors, Canteen, Gym, Logistics, Glass Corridor, and 5 E-Bike Sheds.')

    build_lake_hill_sports(M)
    print('[6/7] Built Siyuan Lake, Island Pavilion, North-Slope Mural, SE Hilltop Pavilion, Stadium, and Museum.')

    build_vegetation_props(M)
    print('[7/7] Built lush summer trees, shrubs, double-flag streetlamps, cars, and e-bikes.')

    col_cam = ensure_collection('12_Cameras_SummerLighting')
    _setup_lighting_and_render(col_cam)
    cams = _build_cameras(col_cam)
    print(f'Configured Nishita Summer Daylight + {len(cams)} cameras.')

    # Pack all 51 PNG textures directly inside .blend so PC users can move .blend freely!
    bpy.ops.file.pack_all()

    blend_path = os.path.join(OUT_DIR, 'zhangbei_yizhong_summer.blend')
    glb_path = os.path.join(OUT_DIR, 'zhangbei_yizhong_summer.glb')
    fbx_path = os.path.join(OUT_DIR, 'zhangbei_yizhong_summer.fbx')

    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
    print(f'Saved packed Blender file: {blend_path}')

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format='GLB',
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_lights=True,
        export_cameras=True,
        export_yup=True,
    )
    print(f'Exported GLB file: {glb_path}')

    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        path_mode='COPY',
        embed_textures=True,
        apply_scale_options='FBX_SCALE_ALL',
        use_mesh_modifiers=True,
    )
    print(f'Exported FBX file: {fbx_path}')
    print(f'Total build + export elapsed: {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
