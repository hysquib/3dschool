"""
Builder 4:
  - 4 Sky-Blue-Roofed 5-Story Dormitories + Outer-Side 1-Story Connecting Corridors
  - NE Canteen (文明用餐 banner & solar thermal collectors), NE Gymnasium, NW Logistics
  - L-Shaped Transparent Glass Corridor (glass_corridor, stopped cleanly west of N-S road)
  - 5 Parallel White Arched E-Bike Parking Sheds in NW zone
"""
import math
from geo_utils import (
    BMeshBuilder,
    add_exterior_staircase,
    add_pitched_roof,
    add_recessed_facade,
    ensure_collection,
)


def _build_dormitories_and_corridors(M):
    col = ensure_collection('06_Dormitories_Corridors')
    b = BMeshBuilder()

    dorm_configs = [
        {'id': 'nw1', 'x': -88.0, 'y': 155.0},
        {'id': 'nw2', 'x': -88.0, 'y': 100.0},
        {'id': 'ne1', 'x': 91.0, 'y': 155.0},
        {'id': 'ne2', 'x': 91.0, 'y': 100.0},
    ]

    w, d = 70.0, 18.0
    floors = 5
    floor_h = 3.45
    h = floors * floor_h  # 17.25 m
    base_z = 0.25

    for cfg in dorm_configs:
        cx, cy = cfg['x'], cfg['y']
        b.add_box(cx, cy, base_z * 0.5, w + 0.8, d + 0.8, base_z + 0.1, M['stone_plinth'], uv_scale=0.35)
        b.add_box(cx, cy, base_z + h * 0.5, w - 0.5, d - 0.5, h, M['stucco_white'], uv_scale=0.35)

        # True 3D recessed facades on South & North (charcoal grid pilasters + warm orange/charcoal accent bands)
        add_recessed_facade(
            b, cx, cy - d * 0.5, base_z, w, 'S', 12, floors, M,
            floor_h=floor_h, spandrel_h=1.05, band_mat_key='charcoal_pilaster',
            wall_mat_key='stucco_white', pilaster_every=2, ground_dark=False, mullions_per_bay=2,
        )
        add_recessed_facade(
            b, cx, cy + d * 0.5, base_z, w, 'N', 12, floors, M,
            floor_h=floor_h, spandrel_h=1.05, band_mat_key='charcoal_pilaster',
            wall_mat_key='stucco_white', pilaster_every=2, ground_dark=False, mullions_per_bay=2,
        )

        # Window safety guardrails across bays on floors 2..5 (dormitory realism)
        for fy_face in (cy - d * 0.5 - 0.16, cy + d * 0.5 + 0.16):
            for fl in range(1, floors):
                gz = base_z + fl * floor_h + 1.48
                b.add_box(cx, fy_face, gz, w - 2.0, 0.05, 0.05, M['window_mullion_dark'])

        # End facades (W and E) matching dorms_left_06.png: charcoal frame + orange inner accents + stair slit
        for sx in (-1.0, 1.0):
            ex = cx + sx * (w * 0.5)
            add_recessed_facade(
                b, ex, cy, base_z, d, 'E' if sx > 0 else 'W', 3, floors, M,
                floor_h=floor_h, spandrel_h=1.05, band_mat_key='orange_band',
                wall_mat_key='stucco_white', pilaster_every=1, ground_dark=False, mullions_per_bay=2,
            )
            # Projecting end stairwing penthouse cap matching dorms_drone_zoom.png
            stx = cx + sx * (w * 0.5 - 4.1)
            b.add_box(stx, cy, base_z + h + 0.75, 8.2, d + 1.2, 1.5, M['stucco_white'])
            add_pitched_roof(b, stx, cy, base_z + h + 1.5, d + 1.4, 8.4, 2.2, M['roof_blue_metal'], M['stucco_white'],
                             overhang=0.45, hipped=False, rot_z=math.pi * 0.5)

        # Bright Cerulean Sky-Blue Ribbed Hipped Roof stopping strictly inside end penthouses + dormers
        add_pitched_roof(
            b, cx, cy, base_z + h, w - 17.2, d + 0.6, 3.5, M['roof_blue_metal'], M['stucco_white'],
            overhang=0.75, hipped=True, dormer_count=4, louver_mat=M['roof_blue_metal'],
        )

    # OUTER-SIDE 1-STORY CONNECTING CORRIDORS ("宿舍楼靠外的一侧是用一层连廊连起来的")
    # NW pair: outer West side at X = -123.5 connecting dorm_nw1 (Y=146) and dorm_nw2 (Y=109)
    # NE pair: outer East side at X = +126.5 connecting dorm_ne1 (Y=146) and dorm_ne2 (Y=109)
    for cx_corr, span_len, cy_mid in [(-123.2, 38.5, 127.5), (126.2, 38.5, 127.5)]:
        cw, ch = 5.4, 4.3
        # Dark stone plinth & white body
        b.add_box(cx_corr, cy_mid, 0.25, cw + 0.4, span_len + 1.0, 0.5, M['stone_plinth'])
        b.add_box(cx_corr, cy_mid, 0.45 + ch * 0.5, cw, span_len + 0.8, ch, M['stucco_white'], uv_scale=0.35)
        # Rhythmic charcoal structural pilasters & recessed multi-pane corridor windows along both sides
        add_recessed_facade(
            b, cx_corr - cw * 0.5, cy_mid, 0.25, span_len, 'W', 8, 1, M,
            floor_h=ch, spandrel_h=0.95, band_mat_key='stone_plinth',
            wall_mat_key='stucco_white', pilaster_every=1, mullions_per_bay=2,
        )
        add_recessed_facade(
            b, cx_corr + cw * 0.5, cy_mid, 0.25, span_len, 'E', 8, 1, M,
            floor_h=ch, spandrel_h=0.95, band_mat_key='stone_plinth',
            wall_mat_key='stucco_white', pilaster_every=1, mullions_per_bay=2,
        )
        # Dark slate pitched roof over connecting corridor (matches dorms_left_06.png & sat_dorms_north.png!)
        add_pitched_roof(
            b, cx_corr, cy_mid, 0.45 + ch, span_len + 1.0, cw + 0.4, 1.85, M['roof_dark_tile'], M['stucco_white'],
            overhang=0.55, hipped=False, rot_z=math.pi * 0.5,
        )

    return b.to_object('Dormitories_And_OuterCorridors', col)


def _build_canteen_gym_logistics(M):
    col = ensure_collection('07_Canteen_Gym_Logistics')
    b = BMeshBuilder()

    # 1. NE CANTEEN (+189, +144) matching IMG_5970
    cx, cy = 189.0, 144.0
    mw, md, mh = 52.0, 28.0, 11.4  # 3 stories: 3.8m each
    b.add_box(cx - 4.0, cy, 0.2, mw + 0.6, md + 0.6, 0.4, M['stone_plinth'])
    b.add_box(cx - 4.0, cy, 0.2 + mh * 0.5, mw - 0.4, md - 0.4, mh, M['stucco_white'])

    add_recessed_facade(
        b, cx - 4.0, cy - md * 0.5, 0.2, mw, 'S', 9, 3, M,
        floor_h=3.8, spandrel_h=0.95, pilaster_every=2, band_mat_key='orange_band', mullions_per_bay=3,
    )
    add_recessed_facade(
        b, cx - 4.0, cy + md * 0.5, 0.2, mw, 'N', 9, 3, M,
        floor_h=3.8, spandrel_h=0.95, pilaster_every=2, band_mat_key='orange_band', mullions_per_bay=3,
    )
    add_recessed_facade(
        b, cx - 4.0 - mw * 0.5, cy, 0.2, md, 'W', 5, 3, M,
        floor_h=3.8, spandrel_h=0.95, pilaster_every=2, band_mat_key='orange_band', mullions_per_bay=2,
    )
    # Dark low-sloped eave cornice & dark roof deck + eastern 2-story annex
    add_pitched_roof(b, cx - 4.0, cy, 0.2 + mh, mw, md, 2.2, M['roof_dark_tile'], M['stucco_white'], overhang=0.75, hipped=True)

    b.add_box(cx + 24.0, cy + 4.0, 3.8, 18.0, 18.0, 7.6, M['stucco_cream'])
    add_recessed_facade(b, cx + 24.0, cy - 5.0, 0.0, 18.0, 'S', 3, 2, M, floor_h=3.8, mullions_per_bay=2)
    b.add_box(cx + 24.0, cy + 4.0, 7.75, 18.8, 18.8, 0.35, M['roof_dark_tile'])

    # South Entrance Gabled Portico, Double Glass Doors & Red Banner ("文明用餐...") matching IMG_5970
    py_port = cy - md * 0.5 - 2.6
    b.add_box(cx - 4.0, py_port, 0.28, 16.8, 5.6, 0.56, M['granite_light'])
    for px_off in (-11.2, -9.2, 1.2, 3.2):
        b.add_box(cx + px_off, py_port - 2.1, 2.75, 0.62, 0.62, 4.4, M['charcoal_pilaster'])
    add_pitched_roof(b, cx - 4.0, py_port, 4.95, 5.8, 16.8, 2.35, M['stucco_white'], M['stucco_white'],
                     overhang=0.4, hipped=False, rot_z=math.pi * 0.5)
    # Recessed glazed entry doors & crimson LED banner
    b.add_box(cx - 4.0, cy - md * 0.5 - 0.14, 2.05, 11.4, 0.16, 3.1, M['glass_arch'])
    b.add_box(cx - 4.0, cy - md * 0.5 - 0.24, 4.15, 11.8, 0.18, 1.18, M['flag_red'])
    b.add_facing_sign(cx - 4.0, cy - md * 0.5 - 0.35, 4.15, 11.6, 1.10, 'S', M['sign_canteen_banner'])

    # Roof Solar Thermal Collector Array (5 x 6 angled solar racks)
    for r in range(5):
        for c in range(6):
            sx = cx - 22.0 + c * 7.2
            sy = cy - 9.5 + r * 4.5
            b.add_box(sx, sy, 12.95, 5.6, 1.9, 0.16, M['solar_panel'], rot_x=0.36)
            b.add_box(sx, sy, 12.45, 4.8, 0.12, 0.85, M['charcoal_pilaster'])

    # 2. NE GYMNASIUM / AUDITORIUM (+188, +96)
    gx, gy = 188.0, 96.0
    b.add_box(gx - 6.0, gy, 0.2, 52.6, 28.6, 0.4, M['stone_plinth'])
    b.add_box(gx - 6.0, gy, 6.8, 52.0, 28.0, 13.2, M['stucco_cream'])
    add_recessed_facade(b, gx - 6.0, gy - 14.0, 0.2, 52.0, 'S', 8, 3, M, floor_h=4.3, pilaster_every=2, mullions_per_bay=3)
    add_recessed_facade(b, gx - 6.0, gy + 14.0, 0.2, 52.0, 'N', 8, 3, M, floor_h=4.3, pilaster_every=2, mullions_per_bay=3)
    # Barrel-vaulted arched dark roof shell
    segs = 14
    r_vault = 14.6
    for s in range(segs):
        a0 = (s / segs) * math.pi
        a1 = ((s + 1) / segs) * math.pi
        am = 0.5 * (a0 + a1)
        vy = gy + math.cos(am) * r_vault
        vz = 13.4 + math.sin(am) * (r_vault * 0.28)
        seg_w = r_vault * (math.pi / segs) * 1.04
        b.add_box(gx - 6.0, vy, vz, 53.2, seg_w, 0.34, M['roof_dark_tile'], rot_x=(am - math.pi * 0.5) * 0.34)
    # Eastern 2-story annex
    b.add_box(gx + 27.0, gy - 1.0, 4.1, 18.0, 24.0, 8.2, M['stucco_white'])
    add_recessed_facade(b, gx + 27.0, gy - 13.0, 0.0, 18.0, 'S', 3, 2, M, floor_h=4.0, mullions_per_bay=2)
    b.add_box(gx + 27.0, gy - 1.0, 8.35, 18.8, 24.8, 0.35, M['roof_dark_tile'])

    # 3. NW LOGISTICS SERVICE BUILDING (-168, +148) matching lv_0 panorama
    lx, ly = -168.0, 148.0
    b.add_box(lx, ly, 0.2, 68.6, 20.6, 0.4, M['stone_plinth'])
    b.add_box(lx, ly, 5.45, 68.0, 20.0, 10.5, M['stucco_cream'])
    add_recessed_facade(b, lx, ly - 10.0, 0.2, 68.0, 'S', 11, 3, M, floor_h=3.45, pilaster_every=2, mullions_per_bay=2)
    add_recessed_facade(b, lx, ly + 10.0, 0.2, 68.0, 'N', 11, 3, M, floor_h=3.45, pilaster_every=2, mullions_per_bay=2)
    add_pitched_roof(b, lx, ly, 10.7, 68.0, 20.0, 3.2, M['roof_dark_tile'], M['stucco_white'], overhang=0.75, hipped=False)

    return b.to_object('Canteen_Gym_Logistics', col)


def _build_nw_glass_corridor_and_sheds(M):
    """
    Rebuilt NW Garden L-Shaped Glass Corridor (西大门玻璃连廊, ┌ shape at NE corner of NW garden) & 5 White E-Bike Sheds:
      - Glass Corridor sits cleanly at NE corner of NW garden lawn (IMG_5974):
        E-W Leg A (X in [-144.0..-118.1], Y = +55.5) + N-S Leg B (X = -116.0, Y in [+22.0..+57.6])
        Stopping 28 m shy of teaching_nw and west of N-S internal road (-104)!
      - Crystal-clear architectural glass + light-grey slender steel frame + pale mint-white roof!
      - 5 parallel white arched translucent canopy e-bike sheds at X in [-202..-134], Y in [+73..+113].
    """
    col = ensure_collection('08_NW_Garden_Corridor_Sheds')
    b = BMeshBuilder()

    # 1. L-SHAPED TRANSPARENT GLASS CORRIDOR (┌ shape)
    cw = 4.2
    ch = 3.55
    # Leg A (E-W top bar): X = -144.0..-118.1 (len 25.9m, cx = -131.05), Y = +55.5 (Y spans +53.4..+57.6)
    leg_a_cx, leg_a_cy, leg_a_len = -131.05, 55.5, 25.9
    b.add_box(leg_a_cx, leg_a_cy, 0.11, leg_a_len, cw + 0.8, 0.22, M['granite_light'], uv_scale=0.35)
    # Flush mint-white canopy roof stopping strictly at Leg B roof edge (X = -118.65) so zero corner Z-fighting
    b.add_box(-131.675, leg_a_cy, 0.22 + ch + 0.14, 26.05, cw + 1.1, 0.26, M['roof_corridor_mint'])
    # Steel portal columns & transom bars along Leg A (stop before -118.1)
    n_bays_a = 8
    for i in range(n_bays_a):
        bx = -144.0 + i * (leg_a_len / n_bays_a)
        for sy in (-cw * 0.5, cw * 0.5):
            b.add_box(bx, leg_a_cy + sy, 0.22 + ch * 0.5, 0.16, 0.16, ch, M['light_steel_frame'])
        b.add_box(bx, leg_a_cy, 0.22 + ch - 0.08, 0.14, cw, 0.14, M['light_steel_frame'])

    # Wall glass along Leg A (flush up to X=-118.1 junction)
    for sy in (-cw * 0.5, cw * 0.5):
        b.add_box(leg_a_cx, leg_a_cy + sy, 0.42, leg_a_len, 0.20, 0.40, M['granite_curb'])
        b.add_box(leg_a_cx, leg_a_cy + sy, 0.22 + ch - 0.10, leg_a_len, 0.12, 0.12, M['light_steel_frame'])
        b.add_box(leg_a_cx, leg_a_cy + sy, 1.55, leg_a_len, 0.08, 0.08, M['light_steel_frame'])
        b.add_box(leg_a_cx, leg_a_cy + sy, 0.62 + (ch - 0.5) * 0.5, leg_a_len, 0.04, ch - 0.6, M['glass_clear'])

    # Interior wooden benches inside Leg A
    for bi in range(4):
        b.add_box(-140.5 + bi * 5.8, leg_a_cy + cw * 0.5 - 0.55, 0.46, 2.4, 0.52, 0.42, M['wood_warm'])

    # Leg B (N-S East leg): X = -116.0 (X spans -118.1..-113.9), Y = +22.0..+57.6 (len 35.6m, cy = +39.8)
    leg_b_cx, leg_b_cy, leg_b_len = -116.0, 39.8, 35.6
    b.add_box(leg_b_cx, leg_b_cy, 0.11, cw + 0.8, leg_b_len, 0.22, M['granite_light'], uv_scale=0.35)
    b.add_box(leg_b_cx, 39.55, 0.22 + ch + 0.14, cw + 1.1, 36.2, 0.26, M['roof_corridor_mint'])
    n_bays_b = 10
    for i in range(n_bays_b + 1):
        by = 22.0 + i * (leg_b_len / n_bays_b)
        for sx in (-cw * 0.5, cw * 0.5):
            if sx < 0 and 53.0 < by < 57.2:
                continue  # keep NW ┌ corner walkway junction open
            b.add_box(leg_b_cx + sx, by, 0.22 + ch * 0.5, 0.16, 0.16, ch, M['light_steel_frame'])
        b.add_box(leg_b_cx, by, 0.22 + ch - 0.08, cw, 0.14, 0.14, M['light_steel_frame'])

    # East glass wall runs continuously Y=22..57.6; West wall keeps corner [53.4..57.6] & path entry [36..40] open
    for sub_cy, sub_len in ((leg_b_cy, leg_b_len),):
        wx_e = leg_b_cx + cw * 0.5
        b.add_box(wx_e, sub_cy, 0.42, 0.20, sub_len, 0.40, M['granite_curb'])
        b.add_box(wx_e, sub_cy, 0.22 + ch - 0.10, 0.12, sub_len, 0.12, M['light_steel_frame'])
        b.add_box(wx_e, sub_cy, 1.55, 0.08, sub_len, 0.08, M['light_steel_frame'])
        b.add_box(wx_e, sub_cy, 0.62 + (ch - 0.5) * 0.5, 0.04, sub_len, ch - 0.6, M['glass_clear'])
    wx_w = leg_b_cx - cw * 0.5
    for seg_cy, seg_len in ((28.75, 13.5), (46.95, 12.9)):
        b.add_box(wx_w, seg_cy, 0.42, 0.20, seg_len, 0.40, M['granite_curb'])
        b.add_box(wx_w, seg_cy, 0.22 + ch - 0.10, 0.12, seg_len, 0.12, M['light_steel_frame'])
        b.add_box(wx_w, seg_cy, 1.55, 0.08, seg_len, 0.08, M['light_steel_frame'])
        b.add_box(wx_w, seg_cy, 0.62 + (ch - 0.5) * 0.5, 0.04, seg_len, ch - 0.6, M['glass_clear'])
    for bi in range(4):
        b.add_box(leg_b_cx + cw * 0.5 - 0.55, 25.5 + bi * 7.2, 0.46, 0.52, 2.4, 0.42, M['wood_warm'])

    # 2. 5 PARALLEL WHITE ARCHED E-BIKE PARKING SHEDS (西北电动车棚: X=-202..-134, Y=73..113)
    # Dark paved ground pad across entire shed park
    b.add_box(-168.0, 93.0, 0.05, 74.0, 50.0, 0.10, M['asphalt_road'], uv_scale=0.1)

    shed_len = 68.0
    shed_w = 6.4
    for s in range(5):
        sy = 73.0 + s * 10.0
        scx = -168.0
        # Raised concrete bike-stand pad under each shed
        b.add_box(scx, sy, 0.08, shed_len + 0.6, shed_w, 0.08, M['plaza_granite'], uv_scale=0.15)
        # Galvanized steel posts & trusses every 8.5 m
        for p in range(9):
            px = scx - shed_len * 0.5 + p * (shed_len / 8.0)
            for dy_p in (-2.5, 2.5):
                b.add_cylinder(px, sy + dy_p, 1.28, 0.08, 0.08, 2.45, 8, M['light_steel_frame'])
            b.add_box(px, sy, 2.58, 0.12, shed_w + 0.2, 0.12, M['light_steel_frame'])
            # Tiny gable apex truss strut
            b.add_box(px, sy, 2.95, 0.10, 0.10, 0.70, M['light_steel_frame'])
        # Curved multi-panel translucent white arched canopy membrane roof!
        arc_segs = 6
        half_w = shed_w * 0.52
        for ai in range(arc_segs):
            t0 = (ai / arc_segs) * 2.0 - 1.0
            t1 = ((ai + 1) / arc_segs) * 2.0 - 1.0
            tm = 0.5 * (t0 + t1)
            y_pos = sy + tm * half_w
            z_pos = 2.45 + (1.0 - tm * tm) * 0.85
            slope_ang = math.atan2(-2.0 * tm * 0.85, half_w)
            panel_w = (shed_w * 1.08) / arc_segs
            b.add_box(scx, y_pos, z_pos, shed_len + 0.6, panel_w, 0.06, M['shed_membrane_white'], rot_x=slope_ang)

    return b.to_object('NW_GlassCorridor_And_EBikeSheds', col)


def build_living_nw_east(M):
    o1 = _build_dormitories_and_corridors(M)
    o2 = _build_canteen_gym_logistics(M)
    o3 = _build_nw_glass_corridor_and_sheds(M)
    return o1, o2, o3
