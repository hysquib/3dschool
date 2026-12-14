"""
Builder 6: Lush Summer Vegetation (Poplars with whitewashed lower trunks, Lake Willows,
Hillside Pines, Golden & Green Summer Shrubs, Cosmos Flowerbeds), Double-Flag Streetlamps,
Solar Park Bollards, SW Parked Cars, and ~110 Parked E-Bikes under the 5 NW White Sheds.
Uses linked shared Mesh datablocks for minimal memory and tiny .blend/.glb size.
"""
import math
import random
import bpy

from config import (
    BUILDING_EXCLUSION_RECTS,
    ROAD_EXCLUSION_RECTS,
    SE_PAVILION_POS,
    SIYUAN_LAKE_CENTER,
    get_terrain_height,
    point_in_campus,
    point_in_rect_list,
)
from geo_utils import BMeshBuilder, ensure_collection, link_object


def _make_poplar_mesh(M):
    b = BMeshBuilder()
    # Tapered trunk with whitewashed lime lower section
    b.add_cylinder(0.0, 0.0, 3.1, 0.24, 0.11, 6.2, 8, M['bark_whitewash'])
    # Side branches
    for ang_d, bz, bl in [(30, 5.2, 1.8), (150, 5.8, 1.7), (260, 6.4, 1.6)]:
        a = math.radians(ang_d)
        b.add_cylinder(math.cos(a) * 0.45, math.sin(a) * 0.45, bz, 0.08, 0.04, bl, 6,
                       M['bark_plain'], rot_y=0.55, rot_z=a)
    # 7 overlapping lush organic summer poplar leaf clusters forming columnar canopy
    clusters = [
        (0.0, 0.0, 6.6, 1.85, 1.45),
        (0.55, 0.35, 7.6, 1.65, 1.30),
        (-0.52, -0.32, 7.9, 1.60, 1.25),
        (-0.35, 0.55, 8.8, 1.50, 1.20),
        (0.45, -0.45, 9.2, 1.45, 1.15),
        (0.0, 0.10, 10.2, 1.25, 1.10),
        (0.05, -0.05, 11.2, 0.92, 0.90),
    ]
    for ci, (cx, cy, cz, rx, rz) in enumerate(clusters):
        b.add_foliage_cluster(cx, cy, cz, rx, rx * 0.92, rz, M['foliage_poplar'], subdivisions=2, jitter=0.14, seed=10 + ci)
    obj = b.to_object('Proto_Poplar_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_willow_mesh(M):
    b = BMeshBuilder()
    b.add_cylinder(0.0, 0.0, 2.2, 0.28, 0.14, 4.4, 8, M['bark_plain'])
    for ang_d in (0, 110, 230):
        a = math.radians(ang_d)
        b.add_cylinder(math.cos(a) * 0.65, math.sin(a) * 0.65, 4.0, 0.11, 0.05, 2.1, 6,
                       M['bark_plain'], rot_y=0.65, rot_z=a)
    clusters = [
        (0.0, 0.0, 5.2, 2.35, 1.35),
        (1.3, 0.8, 4.5, 1.70, 1.45),
        (-1.2, 1.0, 4.7, 1.70, 1.40),
        (-0.8, -1.4, 4.4, 1.75, 1.45),
        (1.0, -1.2, 4.6, 1.65, 1.35),
        (0.2, 0.1, 6.4, 1.90, 1.20),
    ]
    for ci, (cx, cy, cz, rx, rz) in enumerate(clusters):
        b.add_foliage_cluster(cx, cy, cz, rx, rx * 0.92, rz, M['foliage_willow'], subdivisions=2, jitter=0.16, seed=30 + ci)
    obj = b.to_object('Proto_Willow_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_pine_mesh(M):
    b = BMeshBuilder()
    b.add_cylinder(0.0, 0.0, 2.5, 0.22, 0.10, 5.0, 7, M['bark_plain'])
    # Tiered ruffled evergreen bough clusters
    tiers = [
        (0.0, 0.0, 3.3, 2.05, 1.10),
        (0.45, 0.35, 4.2, 1.60, 0.95),
        (-0.42, -0.30, 4.7, 1.60, 0.95),
        (0.0, 0.0, 5.5, 1.50, 1.05),
        (-0.25, 0.30, 6.3, 1.20, 0.88),
        (0.0, 0.0, 7.1, 0.88, 0.95),
    ]
    for ci, (cx, cy, cz, rx, rz) in enumerate(tiers):
        b.add_foliage_cluster(cx, cy, cz, rx, rx * 0.95, rz, M['foliage_pine'], subdivisions=2, jitter=0.15, seed=60 + ci)
    obj = b.to_object('Proto_Pine_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_shrub_mesh(M, mat_key='foliage_shrub'):
    b = BMeshBuilder()
    for ci, (cx, cy, cz, r, h) in enumerate([
        (0.0, 0.0, 0.52, 0.90, 0.62),
        (0.45, 0.25, 0.44, 0.70, 0.50),
        (-0.42, -0.22, 0.46, 0.68, 0.52),
        (-0.20, 0.42, 0.40, 0.62, 0.46),
    ]):
        b.add_foliage_cluster(cx, cy, cz, r, r * 0.90, h, M[mat_key], subdivisions=2, jitter=0.14, seed=90 + ci)
    obj = b.to_object(f'Proto_{mat_key}_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_streetlamp_mesh(M):
    b = BMeshBuilder()
    # Green lower sleeve + white pole mast + curved lamp arm + solar panel + double red flags (video_20250822_140935)
    b.add_cylinder(0.0, 0.0, 1.1, 0.11, 0.10, 2.2, 8, M['pole_green'])
    b.add_cylinder(0.0, 0.0, 4.3, 0.09, 0.07, 4.4, 8, M['stucco_white'])
    b.add_box(0.55, 0.0, 6.2, 1.1, 0.14, 0.14, M['stucco_white'], rot_y=-0.22)
    b.add_box(0.0, 0.0, 6.75, 0.75, 0.55, 0.06, M['solar_panel'], rot_y=0.28)
    # Twin crimson cultural banners
    for sy in (-0.44, 0.44):
        b.add_box(0.0, sy, 3.9, 0.06, 0.84, 0.05, M['charcoal_pilaster'])
        b.add_box(0.0, sy, 3.05, 0.06, 0.84, 0.05, M['charcoal_pilaster'])
        b.add_facing_sign(0.04, sy, 3.48, 0.62, 1.45, 'E', M['lamppost_flag'])
        b.add_facing_sign(-0.04, sy, 3.48, 0.62, 1.45, 'W', M['lamppost_flag'])
    obj = b.to_object('Proto_Streetlamp_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_bollard_mesh(M):
    b = BMeshBuilder()
    b.add_box(0.0, 0.0, 1.15, 0.24, 0.24, 2.3, M['charcoal_pilaster'])
    b.add_box(0.0, 0.0, 1.25, 0.26, 0.16, 1.5, M['stucco_white'])
    b.add_box(0.0, 0.0, 2.42, 0.32, 0.32, 0.10, M['solar_panel'], rot_x=0.25)
    obj = b.to_object('Proto_Bollard_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_car_mesh(M, color_key):
    b = BMeshBuilder()
    b.add_box(0.0, 0.0, 0.48, 1.88, 4.2, 0.68, M[color_key])
    b.add_box(0.0, -0.15, 1.02, 1.56, 2.15, 0.54, M['glass_arch'])
    for wx in (-0.90, 0.90):
        for wy in (-1.35, 1.35):
            b.add_cylinder(wx, wy, 0.30, 0.30, 0.30, 0.22, 10, M['tire_black'], rot_y=math.pi * 0.5)
    obj = b.to_object(f'Proto_Car_{color_key}_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _make_ebike_mesh(M, color_key):
    b = BMeshBuilder()
    # Two-wheel student electric scooter (length ~1.65m along Y, width ~0.58m)
    b.add_cylinder(0.0, -0.56, 0.22, 0.22, 0.22, 0.10, 10, M['tire_black'], rot_y=math.pi * 0.5)
    b.add_cylinder(0.0, 0.56, 0.22, 0.22, 0.22, 0.10, 10, M['tire_black'], rot_y=math.pi * 0.5)
    b.add_box(0.0, -0.05, 0.42, 0.34, 0.95, 0.26, M[color_key])
    b.add_box(0.0, -0.25, 0.72, 0.28, 0.52, 0.16, M['tire_black'])
    b.add_box(0.0, 0.42, 0.72, 0.26, 0.24, 0.58, M[color_key], rot_x=0.22)
    b.add_box(0.0, 0.48, 0.98, 0.62, 0.08, 0.08, M['charcoal_pilaster'])
    obj = b.to_object(f'Proto_EBike_{color_key}_Temp', ensure_collection('11_Summer_Vegetation_Props'))
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    return mesh


def _instance(name, mesh, x, y, z, rot_z=0.0, scale=(1.0, 1.0, 1.0), col=None):
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (x, y, z)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.scale = scale
    link_object(obj, col)
    return obj


def build_vegetation_props(M):
    col = ensure_collection('11_Summer_Vegetation_Props')
    rng = random.Random(2026)

    poplar_mesh = _make_poplar_mesh(M)
    willow_mesh = _make_willow_mesh(M)
    pine_mesh = _make_pine_mesh(M)
    shrub_mesh = _make_shrub_mesh(M, 'foliage_shrub')
    yshrub_mesh = _make_shrub_mesh(M, 'foliage_shrub_yellow')
    lamp_mesh = _make_streetlamp_mesh(M)
    bollard_mesh = _make_bollard_mesh(M)

    car_meshes = [_make_car_mesh(M, k) for k in ('car_white', 'car_silver', 'car_dark', 'car_blue', 'car_red')]
    ebike_meshes = [_make_ebike_mesh(M, k) for k in ('ebike_teal', 'ebike_cream', 'car_white', 'ebike_red')]

    placed_xy = []

    def can_place(x, y, min_sep=4.2, allow_hill=False):
        if not point_in_campus(x, y, inset=3.2):
            return False
        if point_in_rect_list(x, y, ROAD_EXCLUSION_RECTS, pad=1.0):
            return False
        if not allow_hill and point_in_rect_list(x, y, BUILDING_EXCLUSION_RECTS, pad=1.6):
            return False
        if -166.0 <= x <= -140.0 and -26.0 <= y <= -4.0:
            return False  # keep Observatory North entrance stairs & plaza clear
        if allow_hill:
            # Keep mural slope, water, SE Pavilion plateau, and stair corridor strictly clear
            if 126.0 <= x <= 202.0 and -48.0 <= y <= 46.0:
                return False
            if math.hypot(x - SE_PAVILION_POS[0], y - SE_PAVILION_POS[1]) < 9.5:
                return False
            if 186.0 <= x <= 212.0 and -45.0 <= y <= -10.0:
                return False  # clear of stone step path
            if point_in_rect_list(x, y, BUILDING_EXCLUSION_RECTS, pad=1.0):
                # Allow outside water/mural on hill box
                if not (198.0 <= x <= 242.0 or -84.0 <= y <= -47.0):
                    return False
        for px, py in placed_xy:
            if (x - px) ** 2 + (y - py) ** 2 < min_sep * min_sep:
                return False
        return True

    def place_tree(kind, x, y, allow_hill=False, force=False):
        if not force and not can_place(x, y, min_sep=3.8, allow_hill=allow_hill):
            return
        z = get_terrain_height(x, y)
        mesh = {'poplar': poplar_mesh, 'willow': willow_mesh, 'pine': pine_mesh,
                'shrub': shrub_mesh, 'yshrub': yshrub_mesh}[kind]
        sc = rng.uniform(0.84, 1.16)
        _instance(f'Tree_{kind}_{len(placed_xy):04d}', mesh, x, y, z,
                  rot_z=rng.uniform(0, math.tau), scale=(sc, sc, sc * rng.uniform(0.92, 1.10)), col=col)
        placed_xy.append((x, y))

    # 1. Formal Ceremonial Avenues: West-East Reflecting Canal Promenade & South-North Axis
    for x in range(-166, -42, 9):
        place_tree('poplar', x, 2.0 + 7.2, force=True)
        if not (-160 <= x <= -146):
            place_tree('poplar', x, 2.0 - 7.2, force=True)
    for y in range(-136, -54, 11):
        place_tree('poplar', -12.5, y, force=True)
        place_tree('poplar', 12.5, y, force=True)

    # Central teaching courtyard rows & Dormitory tree lines
    for y in range(-44, 58, 12):
        place_tree('poplar', -97.0, y, force=True)
        place_tree('poplar', 97.5, y, force=True)
    for x in range(-124, -48, 10):
        place_tree('poplar', x, 75.5, force=True)
        place_tree('poplar', x, 170.5, force=True)
    for x in range(52, 128, 10):
        place_tree('poplar', x, 75.5, force=True)
        place_tree('poplar', x, 170.5, force=True)

    # 2. Lakeside Willows & Island Trees around Siyuan Lake (IMG_20250822_143250)
    lake_willows = [
        (114, 16), (118, -6), (126, -24), (120, 35), (148, 50), (168, 52), (188, 46),
        (202, 26), (199, -2), (150.5, 28.5), (165.0, 27.5),
    ]
    for wx, wy in lake_willows:
        on_island = 148 <= wx <= 168 and 18 <= wy <= 32
        z_w = 0.96 if on_island else get_terrain_height(wx, wy)
        sc = 0.75 if on_island else rng.uniform(0.88, 1.12)
        _instance(f'Willow_{wx}_{wy}', willow_mesh, wx, wy, z_w,
                  rot_z=rng.uniform(0, math.tau), scale=(sc, sc, sc), col=col)
        placed_xy.append((wx, wy))

    # 3. Lush Wooded Summer Hillsides (Southern & Eastern Ridges of 展望山)
    # Southern hill crest behind mural (Y in [-82..-47], X in [118..226]) & Eastern hill (X in [198..240], Y in [-46..+44])
    for _ in range(950):
        rx = rng.uniform(116.0, 240.0)
        ry = rng.uniform(-84.0, 44.0)
        h = get_terrain_height(rx, ry)
        if h < 0.35:
            continue
        if can_place(rx, ry, min_sep=3.4, allow_hill=True):
            pick = rng.random()
            if pick < 0.45:
                place_tree('pine', rx, ry, allow_hill=True, force=True)
            elif pick < 0.72:
                place_tree('poplar', rx, ry, allow_hill=True, force=True)
            elif pick < 0.88:
                place_tree('yshrub', rx, ry, allow_hill=True, force=True)
            else:
                place_tree('shrub', rx, ry, allow_hill=True, force=True)

    # Extra South park trees & hill-border poplars matching video_20250822_140935.mp4
    for i in range(16):
        tx = 112.0 + i * 8.8
        ty = -82.0 + math.sin(i * 0.4) * 2.0
        if can_place(tx, ty, min_sep=3.4, allow_hill=True):
            place_tree('poplar', tx, ty, allow_hill=True, force=True)

    # 4. Perimeter Boundary Tree Screening & NW/SW Gardens
    for x in range(-218, 384, 14):
        place_tree('poplar', x, 179.0)
    for y in range(-146, 174, 14):
        place_tree('poplar', -213.0, y)
    for y in range(-58, 168, 14):
        place_tree('poplar', 398.0, y)
    for x in range(-196, 196, 15):
        y_edge = -152.0 if x < 45.0 else (-152.0 + (x - 45.0) * 0.23)
        place_tree('poplar', x, y_edge)

    # NW curving-path garden lawn scattered ornamental pines & shrubs (keeping clear of center plaza & glass corridor)
    nw_trees = [
        (-192, 50, 'pine'), (-188, 16, 'pine'), (-152, 50, 'pine'), (-138, 48, 'pine'),
        (-176, 36, 'shrub'), (-150, 30, 'yshrub'), (-168, 22, 'shrub'), (-142, 26, 'pine'),
        (-192, 30, 'shrub'), (-130, 52, 'poplar'), (-128, 30, 'shrub'),
        (-195, 20, 'poplar'), (-195, 42, 'poplar'), (-158, 56, 'pine'), (-138, 56, 'poplar'),
    ]
    for tx, ty, tk in nw_trees:
        place_tree(tk, tx, ty, force=True)

    # SW & SE park scattered trees
    for _ in range(240):
        rx = rng.uniform(-205.0, 145.0)
        ry = rng.uniform(-145.0, 60.0)
        if can_place(rx, ry, min_sep=5.6):
            place_tree('pine' if rng.random() < 0.45 else 'poplar', rx, ry, force=True)

    # 5. Double-Red-Flag Streetlamps (video_20250822_140935) & Solar Park Bollards
    lamp_idx = 0
    for lx in range(-162, -46, 22):
        for ly in (-6.5, 10.5):
            _instance(f'Lamp_{lamp_idx:03d}', lamp_mesh, lx, ly, 0.0, rot_z=0.0 if ly < 2 else math.pi, col=col)
            lamp_idx += 1
    for lx in range(-185, 365, 36):
        _instance(f'Lamp_{lamp_idx:03d}', lamp_mesh, lx, 71.8, 0.05, rot_z=-math.pi * 0.5, col=col)
        lamp_idx += 1
    for lx in (122, 148, 174, 200, 226):
        _instance(f'Lamp_{lamp_idx:03d}', lamp_mesh, lx, -75.0, 0.05, rot_z=-math.pi * 0.5, col=col)
        lamp_idx += 1

    # Lattice Solar Bollards along Siyuan Lake & hill paths
    bol_pts = [(119.5, 25.0), (138, 46), (165, 48), (190, 38), (202, 16), (195, -20), (144, -26)]
    for bi, (bx, by) in enumerate(bol_pts):
        bz = get_terrain_height(bx, by)
        _instance(f'Bollard_{bi:02d}', bollard_mesh, bx, by, bz, rot_z=rng.uniform(0, math.pi), col=col)

    # 6. Parked Cars in SW Lot + Iconic Red Sedan at West Gate (IMG_5969)
    car_idx = 0
    for ry in (-86.0, -109.0, -132.0):
        for c in range(8):
            if (int(ry) + c) % 3 == 0:
                continue
            cx = -198.0 + c * 7.6
            _instance(f'Car_{car_idx:02d}', car_meshes[car_idx % len(car_meshes)], cx, ry, 0.06,
                      rot_z=0.0 if c % 2 == 0 else math.pi, col=col)
            car_idx += 1
    # Red car parked south of West Gate monument (matching IMG_5969!)
    _instance('Car_WestGate_Red', car_meshes[-1], -214.0, -14.5, 0.08, rot_z=math.pi * 0.5, col=col)

    # 7. ~110 Parked Electric Scooters / E-Bikes cleanly inside the 5 NW White Sheds
    eb_idx = 0
    for s in range(5):
        sy = 73.0 + s * 10.0
        for col_i in range(22):
            ex = -199.0 + col_i * 2.9
            if (s + col_i) % 7 == 0:
                continue  # realistic open spaces
            row_off = -1.15 if (col_i % 2 == 0) else 1.15
            rot = 0.0 if row_off < 0 else math.pi
            _instance(f'EBike_{eb_idx:03d}', ebike_meshes[eb_idx % len(ebike_meshes)],
                      ex, sy + row_off, 0.12, rot_z=rot + rng.uniform(-0.08, 0.08), col=col)
            eb_idx += 1

    print(f'Instanced {len(placed_xy)} summer trees/shrubs, {lamp_idx} flag streetlamps, {car_idx+1} cars, {eb_idx} e-bikes.')
    return col
