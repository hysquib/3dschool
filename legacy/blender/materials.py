"""
Shared PBR material library for 张北县第一中学 Summer 3D Model.
Uses Image Textures + Principled BSDF with explicit UVs so .blend, .glb, and .fbx export cleanly.
"""
import os
import bpy

from config import CLOCK_TOWER_INSCRIPTIONS

TEX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures')
_IMAGE_CACHE = {}


def load_image(filename, colorspace='sRGB'):
    key = (filename, colorspace)
    if key in _IMAGE_CACHE:
        return _IMAGE_CACHE[key]
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    _IMAGE_CACHE[key] = img
    return img


def _set_input(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def make_pbr_mat(
    name,
    base_color=(0.8, 0.8, 0.8, 1.0),
    roughness=0.75,
    metallic=0.0,
    alpha=1.0,
    ior=1.45,
    albedo_img=None,
    bump_img=None,
    bump_distance=0.03,
    normal_img=None,
    normal_strength=0.6,
    metal_img=None,
    uv_scale=(1.0, 1.0),
    emission_color=None,
    emission_strength=0.0,
    use_backface_culling=False,
    alpha_clip=False,
    alpha_threshold=0.42,
    specular_ior_level=None,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False if alpha_clip else use_backface_culling
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    _set_input(bsdf, 'Base Color', base_color)
    _set_input(bsdf, 'Roughness', roughness)
    _set_input(bsdf, 'Metallic', metallic)
    _set_input(bsdf, 'IOR', ior)
    _set_input(bsdf, 'Alpha', alpha)
    if specular_ior_level is not None:
        _set_input(bsdf, 'Specular IOR Level', specular_ior_level)
    if emission_color is not None and emission_strength > 0.0:
        _set_input(bsdf, 'Emission Color', emission_color)
        _set_input(bsdf, 'Emission Strength', emission_strength)

    if alpha_clip and albedo_img:
        mat.blend_method = 'CLIP'
        mat.shadow_method = 'CLIP'
        mat.alpha_threshold = alpha_threshold
    elif alpha < 0.999:
        mat.blend_method = 'BLEND'
        mat.shadow_method = 'NONE' if alpha < 0.45 else 'HASHED'

    need_uv = any([albedo_img, bump_img, normal_img, metal_img])
    vec_socket = None
    if need_uv:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        tc.location = (-680, 0)
        vec_socket = tc.outputs['UV']
        if uv_scale != (1.0, 1.0):
            mp = nt.nodes.new('ShaderNodeMapping')
            mp.location = (-480, 0)
            mp.inputs['Scale'].default_value = (uv_scale[0], uv_scale[1], 1.0)
            nt.links.new(vec_socket, mp.inputs['Vector'])
            vec_socket = mp.outputs['Vector']

    if albedo_img:
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.location = (-180, 240)
        tex.image = load_image(albedo_img, 'sRGB')
        nt.links.new(vec_socket, tex.inputs['Vector'])
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        if alpha_clip:
            nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])

    if metal_img:
        mtex = nt.nodes.new('ShaderNodeTexImage')
        mtex.location = (-180, 0)
        mtex.image = load_image(metal_img, 'Non-Color')
        nt.links.new(vec_socket, mtex.inputs['Vector'])
        nt.links.new(mtex.outputs['Color'], bsdf.inputs['Metallic'])

    if normal_img:
        ntex = nt.nodes.new('ShaderNodeTexImage')
        ntex.location = (-240, -240)
        ntex.image = load_image(normal_img, 'Non-Color')
        nt.links.new(vec_socket, ntex.inputs['Vector'])
        nmap = nt.nodes.new('ShaderNodeNormalMap')
        nmap.location = (20, -240)
        nmap.inputs['Strength'].default_value = normal_strength
        nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    elif bump_img:
        btex = nt.nodes.new('ShaderNodeTexImage')
        btex.location = (-240, -240)
        btex.image = load_image(bump_img, 'Non-Color')
        nt.links.new(vec_socket, btex.inputs['Vector'])
        bmp = nt.nodes.new('ShaderNodeBump')
        bmp.location = (20, -240)
        bmp.inputs['Strength'].default_value = 0.55
        bmp.inputs['Distance'].default_value = bump_distance
        nt.links.new(btex.outputs['Color'], bmp.inputs['Height'])
        nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])

    return mat


def build_material_library():
    """Creates and returns a dictionary of all shared campus PBR materials."""
    M = {}

    # Architectural Wall & Trim Materials
    M['stucco_cream'] = make_pbr_mat(
        'Mat_StuccoCream', base_color=(0.89, 0.87, 0.82, 1.0),
        roughness=0.84, bump_img='stucco_bump.png', bump_distance=0.015, uv_scale=(0.4, 0.4)
    )
    M['stucco_white'] = make_pbr_mat(
        'Mat_StuccoWhite', base_color=(0.94, 0.93, 0.90, 1.0),
        roughness=0.80, bump_img='stucco_bump.png', bump_distance=0.012, uv_scale=(0.4, 0.4)
    )
    M['orange_band'] = make_pbr_mat(
        'Mat_OrangeBand', base_color=(0.80, 0.52, 0.28, 1.0),
        roughness=0.78, bump_img='stucco_bump.png', bump_distance=0.015, uv_scale=(0.4, 0.4)
    )
    M['charcoal_pilaster'] = make_pbr_mat(
        'Mat_CharcoalPilaster', base_color=(0.14, 0.16, 0.19, 1.0),
        roughness=0.72, bump_img='stucco_bump.png', bump_distance=0.012, uv_scale=(0.5, 0.5)
    )
    M['stone_plinth'] = make_pbr_mat(
        'Mat_StonePlinth', base_color=(0.24, 0.26, 0.30, 1.0),
        roughness=0.84, bump_img='stucco_bump.png', bump_distance=0.025, uv_scale=(0.5, 0.5)
    )
    M['sandstone_gate'] = make_pbr_mat(
        'Mat_SandstoneGate', base_color=(0.83, 0.76, 0.61, 1.0),
        roughness=0.78, bump_img='stucco_bump.png', bump_distance=0.018, uv_scale=(0.35, 0.35)
    )
    M['granite_light'] = make_pbr_mat(
        'Mat_GraniteLight', base_color=(0.76, 0.75, 0.72, 1.0),
        roughness=0.76, bump_img='plaza_granite_bump.png', bump_distance=0.02, uv_scale=(0.25, 0.25)
    )
    M['granite_curb'] = make_pbr_mat(
        'Mat_GraniteCurb', base_color=(0.70, 0.70, 0.68, 1.0),
        roughness=0.80
    )

    # Glass & Window Metals
    M['window_mullion_white'] = make_pbr_mat(
        'Mat_MullionWhite', base_color=(0.90, 0.91, 0.93, 1.0),
        roughness=0.36, metallic=0.25
    )
    M['window_mullion_dark'] = make_pbr_mat(
        'Mat_MullionDark', base_color=(0.16, 0.18, 0.21, 1.0),
        roughness=0.38, metallic=0.45
    )
    M['window_interior_dark'] = make_pbr_mat(
        'Mat_WindowInterior', base_color=(0.04, 0.05, 0.07, 1.0),
        roughness=0.92
    )
    M['glass_arch'] = make_pbr_mat(
        'Mat_GlassArch', base_color=(0.22, 0.34, 0.44, 1.0),
        roughness=0.05, metallic=0.32, alpha=0.68, ior=1.52
    )
    M['glass_clear'] = make_pbr_mat(
        'Mat_GlassClear', base_color=(0.78, 0.88, 0.90, 1.0),
        roughness=0.04, metallic=0.12, alpha=0.26, ior=1.52
    )
    M['glass_blue_trim'] = make_pbr_mat(
        'Mat_GlassBlueTrim', base_color=(0.18, 0.48, 0.78, 1.0),
        roughness=0.12, metallic=0.45, ior=1.52
    )

    # Roofs & Canopies
    M['roof_dark_tile'] = make_pbr_mat(
        'Mat_RoofDarkTile', base_color=(0.16, 0.18, 0.22, 1.0),
        albedo_img='roof_slate_albedo.png', bump_img='roof_slate_bump.png',
        bump_distance=0.04, roughness=0.64, uv_scale=(0.22, 0.22)
    )
    M['roof_blue_metal'] = make_pbr_mat(
        'Mat_RoofBlueMetal', base_color=(0.18, 0.50, 0.82, 1.0),
        albedo_img='roof_blue_albedo.png', bump_img='roof_blue_bump.png',
        bump_distance=0.035, roughness=0.50, metallic=0.15, uv_scale=(0.22, 0.22)
    )
    M['roof_pavilion_tile'] = make_pbr_mat(
        'Mat_RoofPavilionTile', base_color=(0.18, 0.21, 0.27, 1.0),
        albedo_img='roof_slate_albedo.png', bump_img='roof_slate_bump.png',
        bump_distance=0.045, roughness=0.58, uv_scale=(0.55, 0.55)
    )
    M['roof_corridor_mint'] = make_pbr_mat(
        'Mat_RoofCorridorMint', base_color=(0.82, 0.92, 0.91, 1.0),
        roughness=0.48, metallic=0.08
    )
    M['shed_membrane_white'] = make_pbr_mat(
        'Mat_ShedMembraneWhite', base_color=(0.94, 0.96, 0.97, 1.0),
        roughness=0.38, alpha=0.90
    )
    M['tensile_membrane_white'] = make_pbr_mat(
        'Mat_TensileMembrane', base_color=(0.96, 0.97, 0.98, 1.0),
        roughness=0.42
    )

    # Metals, Stone, Timber & Architectural Accents
    M['louver_red'] = make_pbr_mat('Mat_LouverRed', base_color=(0.45, 0.11, 0.10, 1.0), roughness=0.62)
    M['bronze_bell'] = make_pbr_mat('Mat_BronzeBell', base_color=(0.14, 0.11, 0.08, 1.0), roughness=0.34, metallic=0.82)
    M['brass_gold'] = make_pbr_mat('Mat_BrassGold', base_color=(0.86, 0.67, 0.24, 1.0), roughness=0.25, metallic=0.88)
    M['stainless_steel'] = make_pbr_mat('Mat_StainlessSteel', base_color=(0.82, 0.85, 0.88, 1.0), roughness=0.22, metallic=0.88)
    M['light_steel_frame'] = make_pbr_mat('Mat_LightSteelFrame', base_color=(0.74, 0.77, 0.80, 1.0), roughness=0.35, metallic=0.55)
    M['iron_dark'] = make_pbr_mat('Mat_IronDark', base_color=(0.10, 0.11, 0.13, 1.0), roughness=0.45, metallic=0.65)
    M['silver_dome'] = make_pbr_mat('Mat_SilverDome', base_color=(0.84, 0.87, 0.90, 1.0), roughness=0.28, metallic=0.72)
    M['solar_panel'] = make_pbr_mat('Mat_SolarPanel', base_color=(0.82, 0.88, 0.94, 1.0), roughness=0.20, metallic=0.55)
    M['wood_warm'] = make_pbr_mat('Mat_WoodWarm', base_color=(0.45, 0.26, 0.14, 1.0), roughness=0.68)
    M['wood_dark'] = make_pbr_mat('Mat_WoodDark', base_color=(0.24, 0.14, 0.09, 1.0), roughness=0.72)
    M['pavilion_pillar_tan'] = make_pbr_mat('Mat_PavilionPillarTan', base_color=(0.70, 0.56, 0.42, 1.0), roughness=0.78)
    M['pavilion_pillar_redwood'] = make_pbr_mat('Mat_PavilionPillarRedwood', base_color=(0.48, 0.18, 0.13, 1.0), roughness=0.70)
    M['terracotta_pot'] = make_pbr_mat('Mat_TerracottaPot', base_color=(0.56, 0.34, 0.24, 1.0), roughness=0.75)
    M['red_sculpture'] = make_pbr_mat('Mat_RedSculpture', base_color=(0.76, 0.14, 0.12, 1.0), roughness=0.38, metallic=0.15)
    M['bulletin_blue'] = make_pbr_mat('Mat_BulletinBlue', base_color=(0.14, 0.45, 0.78, 1.0), roughness=0.42, metallic=0.35)
    M['seat_blue'] = make_pbr_mat('Mat_SeatBlue', base_color=(0.12, 0.38, 0.72, 1.0), roughness=0.58)
    M['seat_red'] = make_pbr_mat('Mat_SeatRed', base_color=(0.74, 0.16, 0.15, 1.0), roughness=0.58)
    M['fence_green'] = make_pbr_mat('Mat_FenceGreen', base_color=(0.10, 0.28, 0.18, 1.0), roughness=0.55, alpha=0.55)
    M['hoop_orange'] = make_pbr_mat('Mat_HoopOrange', base_color=(0.88, 0.32, 0.12, 1.0), roughness=0.38)
    M['flag_red'] = make_pbr_mat('Mat_FlagRed', base_color=(0.82, 0.08, 0.08, 1.0), roughness=0.62)
    M['pole_green'] = make_pbr_mat('Mat_PoleGreen', base_color=(0.12, 0.48, 0.28, 1.0), roughness=0.45)

    # Textured Ground, Lake, Sports & Surrounding Context Materials
    M['grass_summer'] = make_pbr_mat(
        'Mat_GrassSummer', base_color=(0.24, 0.48, 0.16, 1.0),
        albedo_img='grass_summer_albedo.png', bump_img='grass_summer_bump.png',
        bump_distance=0.04, roughness=0.92, uv_scale=(0.04, 0.04)
    )
    M['grass_outer'] = make_pbr_mat(
        'Mat_GrassOuter', base_color=(0.30, 0.46, 0.22, 1.0),
        albedo_img='grass_summer_albedo.png', roughness=0.95, uv_scale=(0.015, 0.015)
    )
    M['asphalt_road'] = make_pbr_mat(
        'Mat_AsphaltRoad', base_color=(0.22, 0.23, 0.24, 1.0),
        albedo_img='asphalt_albedo.png', bump_img='asphalt_bump.png',
        bump_distance=0.025, roughness=0.88, uv_scale=(0.12, 0.12)
    )
    M['road_line_white'] = make_pbr_mat('Mat_RoadLineWhite', base_color=(0.94, 0.94, 0.92, 1.0), roughness=0.70)
    M['plaza_granite'] = make_pbr_mat(
        'Mat_PlazaGranite', base_color=(0.78, 0.76, 0.72, 1.0),
        albedo_img='plaza_granite_albedo.png', bump_img='plaza_granite_bump.png',
        bump_distance=0.02, roughness=0.82, uv_scale=(0.12, 0.12)
    )
    M['brick_walkway'] = make_pbr_mat(
        'Mat_BrickWalkway', base_color=(0.64, 0.38, 0.30, 1.0),
        albedo_img='brick_walkway_albedo.png', bump_img='brick_walkway_bump.png',
        bump_distance=0.025, roughness=0.84, uv_scale=(0.25, 0.25)
    )
    M['checker_curb'] = make_pbr_mat(
        'Mat_CheckerCurb', base_color=(0.65, 0.35, 0.25, 1.0),
        albedo_img='checker_curb.png', bump_img='brick_walkway_bump.png',
        bump_distance=0.025, roughness=0.82, uv_scale=(0.10, 1.0)
    )
    M['parking_lot'] = make_pbr_mat(
        'Mat_ParkingLot', base_color=(0.24, 0.25, 0.26, 1.0),
        albedo_img='parking_lot_albedo.png', bump_img='asphalt_bump.png',
        bump_distance=0.02, roughness=0.86
    )
    M['south_medallion'] = make_pbr_mat(
        'Mat_SouthMedallion', base_color=(0.78, 0.76, 0.72, 1.0),
        albedo_img='south_medallion.png', bump_img='plaza_granite_bump.png',
        bump_distance=0.02, roughness=0.80
    )
    M['track_pitch'] = make_pbr_mat(
        'Mat_TrackPitch', base_color=(0.6, 0.3, 0.2, 1.0),
        albedo_img='track_pitch_albedo.png', roughness=0.84
    )
    M['bball_courts_6'] = make_pbr_mat(
        'Mat_BasketballCourts6', base_color=(0.2, 0.5, 0.4, 1.0),
        albedo_img='basketball_courts_6.png', roughness=0.80
    )
    M['se_courts_2'] = make_pbr_mat(
        'Mat_SECourts2', base_color=(0.2, 0.5, 0.4, 1.0),
        albedo_img='se_courts_2.png', roughness=0.80
    )
    M['water_siyuan'] = make_pbr_mat(
        'Mat_WaterSiyuan', base_color=(0.10, 0.22, 0.14, 1.0),
        normal_img='water_normal.png', normal_strength=0.06,
        roughness=0.05, metallic=0.14, alpha=0.86, ior=1.333, uv_scale=(0.03, 0.03)
    )
    M['water_canal'] = make_pbr_mat(
        'Mat_WaterCanal', base_color=(0.10, 0.28, 0.34, 1.0),
        normal_img='water_normal.png', normal_strength=0.16,
        roughness=0.04, metallic=0.22, ior=1.333, uv_scale=(0.15, 0.15)
    )
    M['lakebed_dark'] = make_pbr_mat('Mat_LakebedDark', base_color=(0.07, 0.16, 0.12, 1.0), roughness=0.94)
    M['mural_hill'] = make_pbr_mat(
        'Mat_HillMural', base_color=(0.8, 0.6, 0.3, 1.0),
        albedo_img='hill_mural_albedo.png', bump_img='hill_mural_bump.png',
        bump_distance=0.06, metal_img='hill_mural_metal.png', roughness=0.52
    )
    M['mural_crenellation'] = make_pbr_mat(
        'Mat_MuralCrenellation', base_color=(0.30, 0.22, 0.20, 1.0), roughness=0.86
    )
    M['rock_granite'] = make_pbr_mat(
        'Mat_RockGranite', base_color=(0.56, 0.54, 0.50, 1.0),
        bump_img='plaza_granite_bump.png', bump_distance=0.06, roughness=0.90, uv_scale=(0.5, 0.5)
    )
    M['museum_stone'] = make_pbr_mat(
        'Mat_MuseumStone', base_color=(0.80, 0.70, 0.54, 1.0),
        albedo_img='museum_stone_albedo.png', bump_img='museum_stone_bump.png',
        bump_distance=0.03, roughness=0.84, uv_scale=(0.14, 0.14)
    )
    M['apt_wall'] = make_pbr_mat('Mat_AptWall', base_color=(0.76, 0.73, 0.69, 1.0), roughness=0.90)
    M['apt_roof'] = make_pbr_mat('Mat_AptRoof', base_color=(0.52, 0.32, 0.28, 1.0), roughness=0.86)

    # Signage & Plaques
    for key, fname, rough in [
        ('sign_west_front', 'sign_west_gate_front.png', 0.68),
        ('sign_west_back', 'sign_west_gate_back.png', 0.68),
        ('sign_south_wall', 'sign_south_gate_wall.png', 0.70),
        ('sign_motto', 'sign_motto.png', 0.68),
        ('sign_chonghui', 'sign_chonghui.png', 0.62),
        ('sign_baogaoting', 'sign_baogaoting.png', 0.45),
        ('sign_zhuoxing', 'sign_zhuoxing.png', 0.58),
        ('sign_canteen_banner', 'sign_canteen_banner.png', 0.45),
        ('sign_bulletin_1', 'sign_bulletin_1.png', 0.32),
        ('sign_bulletin_2', 'sign_bulletin_2.png', 0.32),
        ('street_zhongdu', 'street_zhongdu.png', 0.45),
        ('street_xingshi', 'street_xingshi.png', 0.45),
        ('street_chahar', 'street_chahar.png', 0.45),
        ('street_nanshan', 'street_nanshan.png', 0.45),
        ('lamppost_flag', 'lamppost_flag_red.png', 0.55),
    ]:
        M[key] = make_pbr_mat(f'Mat_{key}', albedo_img=fname, roughness=rough)

    for face_chars in CLOCK_TOWER_INSCRIPTIONS.values():
        for ch in face_chars:
            mkey = f'tower_char_{ch}'
            if mkey not in M:
                M[mkey] = make_pbr_mat(f'Mat_TowerChar_{ch}', albedo_img=f'tower_char_{ch}.png', roughness=0.72)

    # Summer Vegetation & Flowers
    M['bark_plain'] = make_pbr_mat(
        'Mat_BarkPlain', albedo_img='bark_albedo.png', bump_img='bark_bump.png',
        bump_distance=0.035, roughness=0.92,
    )
    M['bark_whitewash'] = make_pbr_mat(
        'Mat_BarkWhitewash', albedo_img='bark_whitewash_albedo.png', bump_img='bark_bump.png',
        bump_distance=0.03, roughness=0.88,
    )
    M['bark_pine'] = make_pbr_mat(
        'Mat_BarkPine', albedo_img='bark_pine_albedo.png', bump_img='bark_bump.png',
        bump_distance=0.04, roughness=0.92,
    )
    M['foliage_poplar_card'] = make_pbr_mat(
        'Mat_FoliagePoplarCard', albedo_img='leaf_poplar_atlas.png', normal_img='leaf_poplar_normal.png',
        normal_strength=0.65, roughness=0.58, specular_ior_level=0.35, alpha_clip=True, alpha_threshold=0.42,
    )
    M['foliage_willow_card'] = make_pbr_mat(
        'Mat_FoliageWillowCard', albedo_img='leaf_willow_atlas.png', normal_img='leaf_willow_normal.png',
        normal_strength=0.60, roughness=0.56, specular_ior_level=0.35, alpha_clip=True, alpha_threshold=0.42,
    )
    M['foliage_pine_card'] = make_pbr_mat(
        'Mat_FoliagePineCard', albedo_img='leaf_pine_atlas.png', normal_img='leaf_pine_normal.png',
        normal_strength=0.70, roughness=0.64, specular_ior_level=0.30, alpha_clip=True, alpha_threshold=0.42,
    )
    M['foliage_shrub_card'] = make_pbr_mat(
        'Mat_FoliageShrubCard', albedo_img='leaf_shrub_atlas.png', normal_img='leaf_shrub_normal.png',
        normal_strength=0.60, roughness=0.52, specular_ior_level=0.40, alpha_clip=True, alpha_threshold=0.42,
    )
    M['foliage_yshrub_card'] = make_pbr_mat(
        'Mat_FoliageYShrubCard', albedo_img='leaf_yshrub_atlas.png', normal_img='leaf_shrub_normal.png',
        normal_strength=0.60, roughness=0.54, specular_ior_level=0.38, alpha_clip=True, alpha_threshold=0.42,
    )
    # Opaque textured hedge material (used by solid manicured hedges in build_terrain_roads.py)
    M['foliage_shrub'] = make_pbr_mat(
        'Mat_FoliageShrub', base_color=(0.14, 0.34, 0.11, 1.0),
        albedo_img='hedge_foliage_albedo.png', bump_img='hedge_foliage_bump.png',
        bump_distance=0.03, roughness=0.72, uv_scale=(0.35, 0.35),
    )
    # Grounded legacy fallback keys
    M['foliage_poplar'] = make_pbr_mat('Mat_FoliagePoplar', base_color=(0.11, 0.28, 0.09, 1.0), roughness=0.80)
    M['foliage_willow'] = make_pbr_mat('Mat_FoliageWillow', base_color=(0.14, 0.33, 0.10, 1.0), roughness=0.78)
    M['foliage_pine'] = make_pbr_mat('Mat_FoliagePine', base_color=(0.06, 0.18, 0.08, 1.0), roughness=0.84)
    M['foliage_shrub_yellow'] = make_pbr_mat('Mat_FoliageShrubYellow', base_color=(0.48, 0.41, 0.09, 1.0), roughness=0.76)
    M['cosmos_pink'] = make_pbr_mat('Mat_CosmosPink', base_color=(0.82, 0.34, 0.52, 1.0), roughness=0.72)
    M['cosmos_white'] = make_pbr_mat('Mat_CosmosWhite', base_color=(0.94, 0.92, 0.90, 1.0), roughness=0.72)
    M['flower_red'] = make_pbr_mat('Mat_FlowerRed', base_color=(0.82, 0.18, 0.16, 1.0), roughness=0.75)
    M['flower_gold'] = make_pbr_mat('Mat_FlowerGold', base_color=(0.90, 0.62, 0.14, 1.0), roughness=0.75)

    # Cars & E-Bikes
    M['car_white'] = make_pbr_mat('Mat_CarWhite', base_color=(0.86, 0.87, 0.89, 1.0), roughness=0.25, metallic=0.35)
    M['car_silver'] = make_pbr_mat('Mat_CarSilver', base_color=(0.60, 0.63, 0.67, 1.0), roughness=0.24, metallic=0.55)
    M['car_dark'] = make_pbr_mat('Mat_CarDark', base_color=(0.14, 0.17, 0.21, 1.0), roughness=0.24, metallic=0.45)
    M['car_red'] = make_pbr_mat('Mat_CarRed', base_color=(0.58, 0.12, 0.12, 1.0), roughness=0.26, metallic=0.35)
    M['car_blue'] = make_pbr_mat('Mat_CarBlue', base_color=(0.16, 0.30, 0.48, 1.0), roughness=0.26, metallic=0.40)
    M['tire_black'] = make_pbr_mat('Mat_TireBlack', base_color=(0.06, 0.06, 0.07, 1.0), roughness=0.85)
    M['ebike_teal'] = make_pbr_mat('Mat_EbikeTeal', base_color=(0.24, 0.56, 0.66, 1.0), roughness=0.32, metallic=0.25)
    M['ebike_cream'] = make_pbr_mat('Mat_EbikeCream', base_color=(0.88, 0.85, 0.78, 1.0), roughness=0.32, metallic=0.15)
    M['ebike_red'] = make_pbr_mat('Mat_EbikeRed', base_color=(0.74, 0.16, 0.16, 1.0), roughness=0.32, metallic=0.25)

    return M
