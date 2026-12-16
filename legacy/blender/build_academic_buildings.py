"""
Builder 3: 4 Symmetrical 5-Story Teaching Buildings (with Grand 2nd-Floor South Exterior Staircases
on the two Southern wings + 崇慧楼 portico), Observatory Lab Building (with silver geodesic dome),
Academic Report Hall (double V-staircases + 报告厅), and North-Central Complex (卓行楼).
"""
import math
from geo_utils import (
    BMeshBuilder,
    add_exterior_staircase,
    add_geodesic_dome,
    add_pitched_roof,
    add_recessed_facade,
    ensure_collection,
)


def _build_teaching_and_observatory(M):
    col = ensure_collection('04_Teaching_Observatory')
    b = BMeshBuilder()

    # 1. 4 Symmetrical 5-Story Teaching Buildings (2x2 Grid around Clock Tower)
    teaching_configs = [
        {'id': 'nw', 'x': -54.0, 'y': 34.0, 'inner_dir': 1.0, 'south_stairs': False, 'chonghui': False},
        {'id': 'sw', 'x': -54.0, 'y': -26.0, 'inner_dir': 1.0, 'south_stairs': True, 'chonghui': True},
        {'id': 'ne', 'x': 57.0, 'y': 34.0, 'inner_dir': -1.0, 'south_stairs': False, 'chonghui': False},
        {'id': 'se', 'x': 57.0, 'y': -26.0, 'inner_dir': -1.0, 'south_stairs': True, 'chonghui': False},
    ]

    w, d = 68.0, 20.0
    floors = 5
    floor_h = 3.65
    h = floors * floor_h  # 18.25 m
    base_z = 0.25

    for cfg in teaching_configs:
        cx, cy = cfg['x'], cfg['y']
        idir = cfg['inner_dir']

        # Solid structural core + plinth
        b.add_box(cx, cy, base_z * 0.5, w + 0.9, d + 0.9, base_z + 0.1, M['stone_plinth'], uv_scale=0.35)
        b.add_box(cx, cy, base_z + h * 0.5, w - 0.5, d - 0.5, h, M['stucco_cream'], uv_scale=0.35)

        # True 3D recessed window facades on South (-Y) and North (+Y)
        skip_s = {10, 11} if (cfg['south_stairs'] and idir > 0) else ({0, 1} if cfg['south_stairs'] else None)
        add_recessed_facade(
            b, cx, cy - d * 0.5, base_z, w, 'S', 12, floors, M,
            floor_h=floor_h, pilaster_every=2, band_mat_key='orange_band',
            ground_dark=True, mullions_per_bay=3, skip_bays=skip_s,
        )
        add_recessed_facade(
            b, cx, cy + d * 0.5, base_z, w, 'N', 12, floors, M,
            floor_h=floor_h, pilaster_every=2, band_mat_key='orange_band',
            ground_dark=True, mullions_per_bay=3,
        )

        # Outer end facade (farther from Clock Tower): white stucco volume framed by open charcoal corner pilasters & tie beams (万图图04)
        outer_x = cx - idir * (w * 0.5 - 3.3)
        b.add_box(outer_x, cy, base_z + h * 0.5, 6.4, d, h, M['stucco_white'], uv_scale=0.35)
        for py in (-d * 0.5, d * 0.5):
            b.add_box(outer_x - idir * 3.05, cy + py * 0.96, base_z + h * 0.5 + 0.25, 0.85, 0.85, h + 0.55, M['charcoal_pilaster'])
            b.add_box(outer_x + idir * 2.85, cy + py * 0.96, base_z + h * 0.5 + 0.25, 0.85, 0.85, h + 0.55, M['charcoal_pilaster'])
        for fz in (0.35, 7.4, 14.6, base_z + h + 0.25):
            b.add_box(outer_x, cy, fz, 6.75, d + 1.15, 0.52, M['charcoal_pilaster'])

        # Inner end facing Clock Tower (万图图09): 3-story curtain wall + entrance + twin white stair towers
        inner_face_x = cx + idir * (w * 0.5)
        b.add_box(inner_face_x, cy, base_z + 5.8 + 5.5, 0.28, d - 9.8, 11.8, M['window_interior_dark'])
        b.add_box(inner_face_x + idir * 0.14, cy, base_z + 5.8 + 5.5, 0.06, d - 10.0, 11.4, M['glass_arch'])
        # Curtain wall mullions
        for mz in range(4):
            b.add_box(inner_face_x + idir * 0.18, cy, base_z + 6.4 + mz * 3.3, 0.10, d - 9.6, 0.12, M['window_mullion_dark'])
        for my_i in range(-2, 3):
            b.add_box(inner_face_x + idir * 0.18, cy + my_i * 2.2, base_z + 11.3, 0.10, 0.10, 11.6, M['window_mullion_dark'])

        # Dark-eaved entrance canopy + door glass + steps facing Clock Tower
        b.add_box(inner_face_x + idir * 1.4, cy, 4.35, 3.0, d - 8.4, 0.55, M['charcoal_pilaster'])
        b.add_box(inner_face_x + idir * 0.14, cy, 2.0, 0.16, d - 10.4, 3.4, M['glass_arch'])
        add_exterior_staircase(
            b, inner_face_x + idir * 0.4, cy, 1.15, 0.05,
            0.0 if idir > 0 else math.pi, 9.2, 2.4, 6,
            M['granite_light'], M['stainless_steel'], side_cheeks=False,
        )

        # Twin tall white stair towers flanking inner end (with top 3D red louvers & tilted shed roof)
        for ys in (-1.0, 1.0):
            tx = inner_face_x - idir * 1.6
            ty = cy + ys * (d * 0.5 - 2.1)
            th = h + 5.2
            b.add_box(tx, ty, th * 0.5, 5.6, 4.4, th, M['stucco_white'], uv_scale=0.35)
            for cy_off in (-2.05, 2.05):
                b.add_box(tx + idir * 2.65, ty + cy_off, th * 0.5, 0.52, 0.52, th + 0.1, M['charcoal_pilaster'])
            for f in range(1, 5):
                b.add_box(tx + idir * 2.86, ty, f * 3.9, 0.28, 4.4, 0.44, M['charcoal_pilaster'])
            # 3D Red louver vent panel near top
            b.add_box(tx + idir * 2.84, ty, th - 2.1, 0.10, 2.9, 2.1, M['window_interior_dark'])
            for lk in range(-5, 6):
                b.add_box(tx + idir * 2.90, ty + lk * 0.25, th - 2.1, 0.08, 0.06, 2.0, M['louver_red'])
            # Tilted white mono-pitch shed roof (local +X is outer inner_dir: tilt UP inward or DOWN outward)
            # Tilt DOWN away from center axis: if idir > 0 (+X toward axis), roof higher toward Clock Tower!
            b.add_box(tx + idir * 0.6, ty, th + 0.55, 7.2, 5.8, 0.44, M['stucco_white'], rot_y=-idir * 0.16)

        # Hipped Dark Slate Roof + White Overhanging Eaves + 5 Triangular Dormers per slope
        add_pitched_roof(
            b, cx, cy, base_z + h, w + 0.4, d + 1.2, 4.3, M['roof_dark_tile'], M['stucco_white'],
            overhang=0.9, hipped=True, dormer_count=5, louver_mat=M['charcoal_pilaster'],
        )

        # GRAND SOUTH EXTERIOR STAIRCASE TO 2ND FLOOR on the TWO SOUTHERN buildings (teaching_sw & teaching_se)
        if cfg['south_stairs']:
            st_x = cx + idir * (w * 0.5 - 8.2)
            st_y_wall = cy - d * 0.5
            # 3-story glazed stair curtain bay above 2nd floor (Z = 4.0..18.0) on South face
            b.add_box(st_x, st_y_wall - 0.12, 11.2, 10.4, 0.35, 13.6, M['charcoal_pilaster'])
            b.add_box(st_x, st_y_wall - 0.28, 11.2, 9.4, 0.08, 12.6, M['glass_arch'])
            for gmz in (7.5, 11.2, 14.9):
                b.add_box(st_x, st_y_wall - 0.32, gmz, 9.6, 0.10, 0.14, M['window_mullion_dark'])
            for gmx in (-3.0, 0.0, 3.0):
                b.add_box(st_x + gmx, st_y_wall - 0.32, 11.2, 0.12, 0.10, 12.8, M['window_mullion_dark'])

            # 2nd-floor entry canopy above landing (Z = 7.4 m)
            b.add_box(st_x, st_y_wall - 2.1, 7.35, 11.2, 3.8, 0.55, M['stucco_white'])
            for px in (-4.8, 4.8):
                b.add_box(st_x + px, st_y_wall - 3.4, 5.55, 0.55, 0.55, 3.4, M['charcoal_pilaster'])

            # 2nd-floor landing deck (Z = 3.70 m, Y = st_y_wall - 1.75) + recessed ground entrance underneath
            b.add_box(st_x, st_y_wall - 1.75, 1.85, 10.6, 3.5, 3.70, M['stucco_white'], uv_scale=0.35)
            b.add_box(st_x, st_y_wall - 3.52, 2.0, 6.2, 0.12, 2.8, M['glass_arch'])

            # Grand wide concrete exterior staircase descending straight South (-Y, dir = -pi/2) down to ground!
            add_exterior_staircase(
                b, st_x, st_y_wall - 3.5, 3.70, 0.05,
                -math.pi * 0.5, 9.4, 7.2, 20,
                M['granite_light'], M['stainless_steel'], cheek_mat=M['stucco_white'], side_cheeks=True,
            )

        # Optional 1-story White Entrance Colonnade Wing bearing red "崇慧楼" plaque (万图图04)
        if cfg['chonghui']:
            wing_cx, wing_cy = cx - w * 0.5 + 6.5, cy + d * 0.5 + 3.8
            b.add_box(wing_cx, wing_cy, 2.35, 16.5, 8.2, 4.7, M['stucco_white'], uv_scale=0.35)
            b.add_box(wing_cx, wing_cy, 4.85, 17.2, 8.8, 0.45, M['stucco_white'])
            # Vertical slotted windows along east/north wall of colonnade + portal doorway
            for sx_off in range(-6, 7):
                if abs(sx_off) <= 1:
                    continue
                b.add_box(wing_cx + sx_off * 1.15, wing_cy + 4.12, 2.3, 0.52, 0.14, 3.2, M['glass_arch'])
            b.add_box(wing_cx, wing_cy + 4.12, 1.85, 3.2, 0.25, 3.6, M['window_interior_dark'])
            b.add_box(wing_cx - 8.28, wing_cy, 1.85, 0.25, 3.8, 3.6, M['window_interior_dark'])
            # Red "崇慧楼" plaque mounted crisply on North & West faces (matching 万图图04)
            b.add_facing_sign(wing_cx, wing_cy + 4.15, 3.85, 6.4, 1.65, 'N', M['sign_chonghui'])
            b.add_facing_sign(wing_cx - 8.28, wing_cy, 3.85, 6.4, 1.65, 'W', M['sign_chonghui'])

    # 2. OBSERVATORY LAB BUILDING (办公实验楼 · 天文观测台 at (-148, -38))
    ox, oy = -148.0, -38.0
    ow, od = 76.0, 21.0
    b.add_box(ox, oy, base_z * 0.5, ow + 0.9, od + 0.9, base_z + 0.1, M['stone_plinth'], uv_scale=0.35)
    b.add_box(ox, oy, base_z + h * 0.5, ow - 0.5, od - 0.5, h, M['stucco_cream'], uv_scale=0.35)

    # 3D recessed window facades (leave central tower bay clear on North face)
    add_recessed_facade(
        b, ox, oy + od * 0.5, base_z, ow, 'N', 13, floors, M,
        floor_h=floor_h, pilaster_every=2, band_mat_key='orange_band',
        ground_dark=True, mullions_per_bay=3, skip_bays={5, 6, 7},
    )
    add_recessed_facade(
        b, ox, oy - od * 0.5, base_z, ow, 'S', 13, floors, M,
        floor_h=floor_h, pilaster_every=2, band_mat_key='orange_band',
        ground_dark=True, mullions_per_bay=3,
    )
    # East & West ends: white stucco wall panels framed by dark charcoal corner frame & tie beams (万图图07)
    for es in (-1.0, 1.0):
        ex = ox + es * (ow * 0.5 - 2.6)
        b.add_box(ex, oy, base_z + h * 0.5, 5.0, od, h, M['stucco_white'], uv_scale=0.35)
        for py in (-od * 0.5, od * 0.5):
            b.add_box(ex + es * 2.35, oy + py * 0.96, base_z + h * 0.5 + 0.25, 0.85, 0.85, h + 0.55, M['charcoal_pilaster'])
            b.add_box(ex - es * 2.35, oy + py * 0.96, base_z + h * 0.5 + 0.25, 0.85, 0.85, h + 0.55, M['charcoal_pilaster'])
        for fz in (0.35, 7.2, 13.8, base_z + h + 0.25):
            b.add_box(ex, oy, fz, 5.35, od + 1.05, 0.48, M['charcoal_pilaster'])

    add_pitched_roof(
        b, ox, oy, base_z + h, ow + 0.4, od + 1.0, 4.3, M['roof_dark_tile'], M['stucco_white'],
        overhang=0.95, hipped=True, dormer_count=5, louver_mat=M['charcoal_pilaster'],
    )

    # Projecting North-Central Observatory Portal Tower (X = -152, Y = -25.0) matching 万图图07
    tx, ty = ox - 4.0, oy + od * 0.5 + 2.4
    tw, td, th = 13.6, 10.2, 24.6
    # Dark charcoal open-frame tower sides & portal crossbars
    for sx in (-1.0, 1.0):
        b.add_box(tx + sx * (tw * 0.5 - 0.6), ty, th * 0.5, 1.2, td, th, M['charcoal_pilaster'])
    b.add_box(tx, ty - td * 0.5 + 0.6, th * 0.5, tw - 1.2, 1.2, th, M['charcoal_pilaster'])
    # Interior recessed atrium backing wall & 5x4 glass curtain wall up the shaft
    b.add_box(tx, ty + 1.2, 10.2, tw - 2.2, 4.0, 18.0, M['stucco_white'])
    b.add_box(tx, ty + 3.25, 10.5, tw - 2.4, 0.16, 17.5, M['glass_arch'])
    for amz in range(1, 5):
        b.add_box(tx, ty + 3.35, amz * 3.8, tw - 2.2, 0.12, 0.16, M['window_mullion_dark'])
    # Horizontal charcoal portal tie beams on North face
    b.add_box(tx, ty + td * 0.5 - 0.5, 17.6, tw - 2.4, 1.04, 1.2, M['charcoal_pilaster'])
    b.add_box(tx, ty + td * 0.5 - 0.5, th - 0.5, tw + 0.2, 1.2, 1.0, M['charcoal_pilaster'])
    # 5th-floor cantilevered black-mullioned glass observatory box (Z = 18.2..24.2)
    b.add_box(tx, ty, 21.1, tw - 1.2, td - 0.4, 5.4, M['window_interior_dark'])
    b.add_box(tx, ty + td * 0.5 - 0.05, 21.1, tw - 1.6, 0.16, 5.0, M['glass_arch'])
    for mx_i in range(-3, 4):
        b.add_box(tx + mx_i * 1.75, ty + td * 0.5 + 0.05, 21.1, 0.10, 0.10, 5.2, M['window_mullion_dark'])
    for mz_i in range(-1, 2):
        b.add_box(tx, ty + td * 0.5 + 0.05, 21.1 + mz_i * 1.4, tw - 1.4, 0.10, 0.10, M['window_mullion_dark'])

    # White roof parapet collar, drum & High-Detail Geodesic Silver Dome!
    b.add_box(tx, ty, th + 0.35, tw + 0.8, td + 0.8, 0.70, M['stucco_white'])
    b.add_cylinder(tx, ty, th + 1.45, 5.5, 5.7, 1.75, 28, M['stucco_white'])
    add_geodesic_dome(b, tx, ty, th + 2.35, 5.45, M['silver_dome'], M['window_mullion_dark'], subdivisions=2)

    # Grand North Exterior Concrete Staircase descending Northward (+Y, dir = +pi/2) matching 万图图07!
    b.add_box(tx, ty + td * 0.5 - 1.0, 1.9, 10.6, 3.0, 3.8, M['stucco_white'])
    add_exterior_staircase(
        b, tx, ty + td * 0.5 + 0.4, 3.70, 0.05,
        math.pi * 0.5, 9.6, 7.6, 20,
        M['granite_light'], M['stainless_steel'], cheek_mat=M['charcoal_pilaster'], side_cheeks=True,
    )

    return b.to_object('Teaching_And_Observatory', col)


def _build_north_complex_and_report_hall(M):
    col = ensure_collection('05_NorthComplex_ReportHall')
    b = BMeshBuilder()

    # 1. ACADEMIC REPORT HALL (学术报告厅 at (+2, +40)) matching IMG_5971 & 万图图08
    rx, ry = 2.0, 40.0
    rw, rd, rh = 22.0, 34.0, 8.6
    b.add_box(rx, ry, 0.2, rw + 0.6, rd + 0.6, 0.4, M['stone_plinth'])
    b.add_box(rx, ry, rh * 0.5, rw - 0.4, rd - 0.4, rh, M['stucco_white'], uv_scale=0.35)

    # East & West long facades with 2-floor recessed windows & orange horizontal bands (万图图08)
    add_recessed_facade(b, rx - rw * 0.5, ry, 0.2, rd, 'W', 6, 2, M, floor_h=4.2, pilaster_every=2, mullions_per_bay=3)
    add_recessed_facade(b, rx + rw * 0.5, ry, 0.2, rd, 'E', 6, 2, M, floor_h=4.2, pilaster_every=2, mullions_per_bay=3)

    # South facade (facing Clock Tower, Y = +23): vertical white masonry fins + orange accents + slotted glass
    south_y = ry - rd * 0.5
    b.add_box(rx, south_y + 0.05, 4.3, rw - 1.2, 0.14, 7.8, M['glass_arch'])
    b.add_box(rx, south_y + 0.02, 4.2, rw, 0.24, 0.72, M['orange_band'])
    for fk in range(-8, 9):
        fx = rx + fk * 1.25
        if abs(fk) <= 2:
            continue
        is_pil = (abs(fk) == 5 or abs(fk) == 8)
        b.add_box(fx, south_y - 0.16, 4.3, 0.46 if is_pil else 0.34, 0.55, 8.4,
                  M['charcoal_pilaster'] if is_pil else M['stucco_white'])

    # Low-pitched roof (dark grey slate with overhanging white gable fascia)
    add_pitched_roof(b, rx, ry, rh, rw, rd, 3.2, M['roof_dark_tile'], M['stucco_white'], overhang=0.95, hipped=False)

    # Symmetrical Double V-Shaped Exterior Staircases + 2nd-floor terrace + 报告厅 plaque (IMG_5971)
    ty_land = south_y - 2.3
    b.add_box(rx, ty_land, 1.85, 9.2, 4.6, 3.7, M['stucco_white'], uv_scale=0.35)
    # Ground-floor multi-pane windows under landing
    for gx in (-2.2, 2.2):
        b.add_box(rx + gx, ty_land - 2.32, 2.0, 2.8, 0.10, 1.85, M['glass_arch'])
        b.add_box(rx + gx, ty_land - 2.36, 2.0, 2.85, 0.08, 0.08, M['window_mullion_white'])
    # Cantilevered pitched white porch canopy on twin charcoal pillars
    for px in (-3.4, 3.4):
        b.add_box(rx + px, ty_land - 1.75, 5.5, 0.62, 0.62, 3.6, M['charcoal_pilaster'])
    add_pitched_roof(b, rx, ty_land - 0.2, 7.2, 10.0, 5.4, 1.45, M['stucco_white'], M['stucco_white'], overhang=0.3, hipped=False)

    # Black & Gold "报告厅" plaque centered on 2nd-floor balcony parapet
    b.add_box(rx, ty_land - 2.35, 4.25, 5.3, 0.22, 1.38, M['charcoal_pilaster'])
    b.add_facing_sign(rx, ty_land - 2.48, 4.25, 5.15, 1.28, 'S', M['sign_baogaoting'])

    # Left & Right flights descending East & West along the South facade
    add_exterior_staircase(
        b, rx - 4.6, ty_land - 0.6, 3.70, 0.05,
        math.pi, 2.4, 6.4, 12, M['granite_light'], M['stainless_steel'], side_cheeks=False, open_carriage=True,
    )
    add_exterior_staircase(
        b, rx + 4.6, ty_land - 0.6, 3.70, 0.05,
        0.0, 2.4, 6.4, 12, M['granite_light'], M['stainless_steel'], side_cheeks=False, open_carriage=True,
    )

    # 2. NORTH-CENTRAL GRAND COMPLEX (图书艺术综合楼 · 卓行楼 at (+2, +134)) matching 万图图11
    nx, ny = 2.0, 134.0
    wing_w, wing_d, wing_h = 22.0, 48.0, 15.0

    # Twin symmetrical south-projecting wings (X = 2 ± 28, Y = 132)
    for wx_off in (-28.0, 28.0):
        wx, wy = nx + wx_off, ny - 2.0
        b.add_box(wx, wy, wing_h * 0.5, wing_w - 0.4, wing_d - 0.4, wing_h, M['stucco_cream'], uv_scale=0.35)
        add_recessed_facade(b, wx, wy - wing_d * 0.5, 0.0, wing_w, 'S', 4, 4, M, floor_h=3.75, pilaster_every=1, mullions_per_bay=3)
        add_recessed_facade(b, wx, wy + wing_d * 0.5, 0.0, wing_w, 'N', 4, 4, M, floor_h=3.75, pilaster_every=1, mullions_per_bay=3)
        add_recessed_facade(b, wx - wing_w * 0.5, wy, 0.0, wing_d, 'W', 8, 4, M, floor_h=3.75, pilaster_every=2, mullions_per_bay=3)
        add_recessed_facade(b, wx + wing_w * 0.5, wy, 0.0, wing_d, 'E', 8, 4, M, floor_h=3.75, pilaster_every=2, mullions_per_bay=3)

        # Sky-blue pitched gable roof rotated 90 deg so crisp gables face South (-Y) & North (+Y)
        add_pitched_roof(
            b, wx, wy, wing_h, wing_d, wing_w, 4.5, M['roof_blue_metal'], M['stucco_white'],
            overhang=0.9, hipped=False, rot_z=math.pi * 0.5,
        )

        # 3D Vertical Charcoal Gable Battens & Horizontal Tie Band on South Gable (万图图11!)
        gy_front = wy - wing_d * 0.5 - 0.94
        b.add_box(wx, gy_front, wing_h + 0.32, wing_w + 1.8, 0.34, 0.56, M['charcoal_pilaster'])
        for bi in range(-3, 4):
            ox_b = bi * 2.95
            bh = max(0.0, 4.45 * (1.0 - abs(ox_b) / 11.8) - 0.35)
            if bh > 0.35:
                b.add_box(wx + ox_b, gy_front, wing_h + 0.45 + bh * 0.5, 0.44, 0.30, bh, M['charcoal_pilaster'])

    # Recessed central atrium joining twin wings (X = 2, Y = +136)
    cx_h, cy_h = nx, ny + 2.0
    b.add_box(cx_h, cy_h, 6.75, 34.0, 22.0, 13.5, M['stucco_white'])
    add_recessed_facade(b, cx_h, cy_h - 11.0, 0.0, 34.0, 'S', 6, 3, M, floor_h=4.4, pilaster_every=2, mullions_per_bay=3)
    add_pitched_roof(b, cx_h, cy_h, 13.5, 34.0, 22.0, 3.6, M['roof_blue_metal'], M['stucco_white'], overhang=0.7, hipped=True)

    # Northern courtyard cross-wing (X = 2, Y = +154)
    b.add_box(nx, ny + 20.0, 7.25, 82.0, 16.0, 14.5, M['stucco_cream'])
    add_pitched_roof(b, nx, ny + 20.0, 14.5, 82.0, 16.0, 3.8, M['roof_blue_metal'], M['stucco_white'], overhang=0.85, hipped=False)

    # Triangular entrance canopy on 4 pillars + wood-slat fan plaque "卓行楼" (万图图11)
    py_port = ny - 11.8
    b.add_box(nx, py_port, 4.3, 16.0, 5.5, 0.55, M['stucco_white'])
    for px in (-6.8, -4.4, 4.4, 6.8):
        b.add_box(nx + px, py_port - 2.3, 2.15, 0.56, 0.56, 4.3, M['charcoal_pilaster'])
    add_pitched_roof(b, nx, py_port, 4.55, 16.2, 5.6, 2.15, M['roof_dark_tile'], M['stucco_white'], overhang=0.35, hipped=False)
    b.add_box(nx, cy_h - 11.15, 3.5, 11.0, 0.20, 6.8, M['glass_arch'])
    # "卓行楼" plaque centered cleanly above canopy at Z = 8.4 m
    b.add_box(nx, py_port + 2.2, 8.4, 6.4, 0.28, 2.4, M['wood_dark'])
    b.add_facing_sign(nx, py_port + 2.04, 8.4, 6.2, 2.25, 'S', M['sign_zhuoxing'])

    # 4 Blue-Framed Glass Campus Showcase Bulletin Boards ("校园风采") in forecourt (万图图11)
    for idx, bx_off in enumerate((-21.5, -14.5, 14.5, 21.5)):
        bx, by = nx + bx_off, ny - 31.0
        b.add_box(bx, by, 1.9, 5.2, 0.22, 2.6, M['bulletin_blue'])
        smat = M['sign_bulletin_1'] if idx % 2 == 0 else M['sign_bulletin_2']
        b.add_facing_sign(bx, by - 0.13, 1.9, 4.7, 2.1, 'S', smat)
        b.add_facing_sign(bx, by + 0.13, 1.9, 4.7, 2.1, 'N', smat)
        for px in (-2.5, 2.5):
            b.add_box(bx + px, by, 1.6, 0.22, 0.22, 3.2, M['bulletin_blue'])

    return b.to_object('NorthComplex_And_ReportHall', col)


def build_academic_buildings(M):
    o1 = _build_teaching_and_observatory(M)
    o2 = _build_north_complex_and_report_hall(M)
    return o1, o2
