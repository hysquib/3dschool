"""
Builder 5:
  - Siyuan Lake (思源湖) + Red/Charcoal/Yellow Checker Curb + Oval Island + Bridge + 4-Pillar Pavilion
  - Southern Hill North-Slope Calligraphy & Gold Relief Mural + Miniature Great Wall Battlements
  - Southeast Hilltop 6-Pillar Hexagonal Pavilion (展望山凉亭) + Winding Stone Steps + Boulders
  - 400m Track & Football Pitch, 10-Bay Tensile Grandstand, 3-Flagpole Dais, Basketball & SE Courts
  - Yuanzhongdu Museum (元中都博物馆) & Northern Residential Context
"""
import math
import bmesh
from mathutils import Vector

from config import SE_PAVILION_POS, SIYUAN_LAKE_CENTER, SIYUAN_LAKE_PTS, get_terrain_height
from geo_utils import BMeshBuilder, add_chinese_pavilion, ensure_collection


def _closed_catmull(pts, samples=84):
    n = len(pts)
    out = []
    segs = n
    per_seg = max(3, samples // n)
    for i in range(segs):
        p0 = Vector(pts[(i - 1) % n])
        p1 = Vector(pts[i % n])
        p2 = Vector(pts[(i + 1) % n])
        p3 = Vector(pts[(i + 2) % n])
        for s in range(per_seg):
            t = s / per_seg
            t2, t3 = t * t, t * t * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((q.x, q.y))
    return out


def _offset_outward(pts, offset_fn):
    n = len(pts)
    out = []
    for i in range(n):
        px, py = pts[i]
        nx_p, ny_p = pts[(i + 1) % n]
        prx, pry = pts[(i - 1) % n]
        tx, ty = nx_p - prx, ny_p - pry
        tl = math.hypot(tx, ty) or 1.0
        # For CCW points around center, outward normal is (+ty, -tx) -> verify sign via radial dot
        ox, oy = ty / tl, -tx / tl
        if ox * (px - SIYUAN_LAKE_CENTER[0]) + oy * (py - SIYUAN_LAKE_CENTER[1]) < 0:
            ox, oy = -ox, -oy
        d = offset_fn(px, py)
        out.append((px + ox * d, py + oy * d))
    return out


def _add_ring_strip(b, inner_pts, outer_pts, z, mat, u_repeat=0.25):
    mid = b.slot(mat)
    n = len(inner_pts)
    vi = [b.bm.verts.new((x, y, z)) for (x, y) in inner_pts]
    vo = [b.bm.verts.new((x, y, z)) for (x, y) in outer_pts]
    acc = 0.0
    for i in range(n):
        j = (i + 1) % n
        seg_l = math.hypot(inner_pts[j][0] - inner_pts[i][0], inner_pts[j][1] - inner_pts[i][1])
        f = b.bm.faces.new([vi[i], vo[i], vo[j], vi[j]])
        f.material_index = mid
        u0, u1 = acc * u_repeat, (acc + seg_l) * u_repeat
        for loop, uv in zip(f.loops, [(u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)]):
            loop[b.uv_layer].uv = uv
        acc += seg_l


def _add_star_fill(b, pts, cx, cy, z, mat, uv_scale=0.05):
    mid = b.slot(mat)
    vc = b.bm.verts.new((cx, cy, z))
    ring = [b.bm.verts.new((x, y, z)) for (x, y) in pts]
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        v1, v2 = ring[i], ring[j]
        # Guarantee +Z normal
        cross_z = (v1.co.x - cx) * (v2.co.y - cy) - (v1.co.y - cy) * (v2.co.x - cx)
        verts = [vc, v1, v2] if cross_z >= 0 else [vc, v2, v1]
        f = b.bm.faces.new(verts)
        f.material_index = mid
        for loop in f.loops:
            co = loop.vert.co
            loop[b.uv_layer].uv = (co.x * uv_scale, co.y * uv_scale)


def _build_siyuan_lake_and_hills(M):
    col = ensure_collection('09_SiyuanLake_Hills_Pavilions')
    b = BMeshBuilder()

    # 1. SIYUAN LAKE WATER, COPING CURB, AND CHECKERED LAKESIDE WALKWAY
    shore_pts = _closed_catmull(SIYUAN_LAKE_PTS, samples=84)
    curb_pts = _offset_outward(shore_pts, lambda x, y: 1.35)
    # Full checkered promenade on N/W/E, narrow 1.4m coping path along South mural toe
    walk_pts = _offset_outward(
        curb_pts,
        lambda x, y: 4.5 if y > -14.0 else (1.5 if 134.0 <= x <= 194.0 else 3.8),
    )

    _add_star_fill(b, shore_pts, SIYUAN_LAKE_CENTER[0], SIYUAN_LAKE_CENTER[1], 0.04, M['lakebed_dark'], uv_scale=0.05)
    _add_star_fill(b, shore_pts, SIYUAN_LAKE_CENTER[0], SIYUAN_LAKE_CENTER[1], 0.24, M['water_siyuan'], uv_scale=0.08)
    _add_ring_strip(b, shore_pts, curb_pts, 0.30, M['granite_light'], u_repeat=0.2)
    # Extrude vertical inner stone wall of coping down into water
    mid_curb = b.slot(M['granite_curb'])
    n_pts = len(shore_pts)
    vt = [b.bm.verts.new((x, y, 0.30)) for (x, y) in shore_pts]
    vb = [b.bm.verts.new((x, y, 0.04)) for (x, y) in shore_pts]
    for i in range(n_pts):
        j = (i + 1) % n_pts
        f = b.bm.faces.new([vt[j], vb[j], vb[i], vt[i]])
        f.material_index = mid_curb
    _add_ring_strip(b, curb_pts, walk_pts, 0.26, M['checker_curb'], u_repeat=0.14)

    # Western lakeside waterfront plaza apron
    b.add_cylinder(122.0, 5.0, 0.14, 10.5, 10.5, 0.18, 28, M['brick_walkway'], uv_scale=0.16)

    # 2. LAKE ISLAND (+158, +25) + BRIDGE + 4-PILLAR SQUARE PAVILION (IMG_5973 / lv_0)
    ix, iy = 158.0, 25.0
    # Scaled oval stone revetment slope, brick perimeter, green lawn, cosmos flowers
    segs = 32
    for ring_i, (r_bot, r_top, z0, z1, mat) in enumerate([
        (10.6, 8.6, 0.05, 0.72, M['granite_curb']),
        (8.4, 8.2, 0.72, 0.84, M['brick_walkway']),
        (6.6, 6.4, 0.86, 0.97, M['grass_summer']),
    ]):
        for s in range(segs):
            a0 = (s / segs) * 2.0 * math.pi
            a1 = ((s + 1) / segs) * 2.0 * math.pi
            # Oval scaling
            def ip(r, a, zz):
                return (ix + math.cos(a) * r * 1.18, iy + math.sin(a) * r * 0.92, zz)
            p0 = ip(r_bot, a0, z0)
            p1 = ip(r_bot, a1, z0)
            p2 = ip(r_top, a1, z1)
            p3 = ip(r_top, a0, z1)
            b.add_uv_quad(p0, p1, p2, p3, mat, uv_rect=(0, 0, 1, 1))
        if ring_i == 2:
            # Top cap of island lawn at 0.97 (clear above 0.855 brick ring)
            _add_star_fill(b, [ip(r_top, (s / segs) * 2.0 * math.pi, z1)[:2] for s in range(segs)],
                           ix, iy, z1, mat, uv_scale=0.15)
    # Brick ring walkway top cap at 0.855 (distinct Z from 0.84 sloped band below and 0.97 turf above)
    _add_ring_strip(
        b,
        [(ix + math.cos((s / segs) * 2.0 * math.pi) * 6.5 * 1.18,
          iy + math.sin((s / segs) * 2.0 * math.pi) * 6.5 * 0.92) for s in range(segs)],
        [(ix + math.cos((s / segs) * 2.0 * math.pi) * 8.2 * 1.18,
          iy + math.sin((s / segs) * 2.0 * math.pi) * 8.2 * 0.92) for s in range(segs)],
        0.855, M['brick_walkway'], u_repeat=0.25,
    )
    # Cosmos flower borders around island (IMG_20250822_143250)
    for fi in range(22):
        fa = (fi / 22.0) * 2.0 * math.pi
        fx = ix + math.cos(fa) * 6.0 * 1.18
        fy = iy + math.sin(fa) * 6.0 * 0.92
        fmat = M['cosmos_pink'] if fi % 3 != 0 else M['cosmos_white']
        b.add_cylinder(fx, fy, 1.18, 0.52, 0.36, 0.45, 7, fmat)

    # Authentic 4-pillar square pavilion centered on island
    add_chinese_pavilion(b, ix, iy, 0.96, 'island_4col', M)

    # Arched wooden & crimson railing bridge to NW shore ((150, 29) -> (139, 39))
    bx1, by1, bx2, by2 = 151.0, 29.0, 139.0, 39.5
    b_len = math.hypot(bx2 - bx1, by2 - by1)
    b_ang = math.atan2(by2 - by1, bx2 - bx1)
    bcx, bcy = 0.5 * (bx1 + bx2), 0.5 * (by1 + by2)
    b_segs = 12
    for i in range(b_segs):
        t = (i + 0.5) / b_segs - 0.5
        d_along = t * b_len
        px = bcx + math.cos(b_ang) * d_along
        py = bcy + math.sin(b_ang) * d_along
        az = 0.78 + (1.0 - (t * 2.0) ** 2) * 1.10
        b.add_box(px, py, az, b_len / b_segs + 0.12, 2.7, 0.20, M['wood_warm'], rot_z=b_ang)
        for ry_off in (-1.22, 1.22):
            rx = px - math.sin(b_ang) * ry_off
            ry = py + math.cos(b_ang) * ry_off
            b.add_box(rx, ry, az + 0.48, 0.12, 0.12, 0.92, M['flag_red'], rot_z=b_ang)
            b.add_box(rx, ry, az + 0.92, b_len / b_segs + 0.12, 0.12, 0.10, M['flag_red'], rot_z=b_ang)

    # 3. SOUTHERN HILL NORTH-SLOPE CALLIGRAPHY & GOLD RELIEF MURAL (IMG_20250822_143250)
    # Placed strictly on the NORTH slope of the Southern Hill (facing +Y across Siyuan Lake).
    # Runs smoothly from East end (u=0, X=192) to West end (u=1, X=136) so left->right matches camera!
    m_slices = 24
    m_verts_bot = []
    m_verts_top = []
    m_pts_top = []
    for i in range(m_slices + 1):
        u = i / m_slices
        mx = 192.0 * (1.0 - u) + 136.0 * u
        curve_y = math.sin(u * math.pi) * 6.2
        y_toe = -29.2 - curve_y
        y_crest = y_toe - 10.6
        z_toe = 0.34
        z_crest = 6.15
        m_verts_bot.append((mx, y_toe, z_toe))
        m_verts_top.append((mx, y_crest, z_crest))
        m_pts_top.append((mx, y_crest, z_crest, u))

    for i in range(m_slices):
        u0 = i / m_slices
        u1 = (i + 1) / m_slices
        p0 = m_verts_bot[i]
        p1 = m_verts_bot[i + 1]
        p2 = m_verts_top[i + 1]
        p3 = m_verts_top[i]
        # Viewer facing South (-Y): p0=East toe (left, u0,0), p1=West toe (right, u1,0),
        # p2=West crest (top-right, u1,1), p3=East crest (top-left, u0,1). Normal points North (+Y) & Up (+Z)!
        b.add_uv_quad(p0, p1, p2, p3, M['mural_hill'], uv_rect=(u0, 0.0, u1, 1.0))

        # Retaining toe curb & upper solid stone coping shelf (hides earth edge cleanly)
        xm = 0.5 * (p0[0] + p1[0])
        ym_toe = 0.5 * (p0[1] + p1[1])
        ym_top = 0.5 * (p2[1] + p3[1])
        seg_ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        seg_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.15
        b.add_box(xm, ym_toe + 0.15, 0.25, seg_l, 0.55, 0.50, M['granite_curb'], rot_z=seg_ang)
        b.add_box(xm, ym_top - 0.85, 6.08, seg_l, 1.85, 0.65, M['mural_crenellation'], rot_z=seg_ang)

    # Miniature Great Wall Crenellated Battlement (垛口) along the top crest of the mural!
    merlon_n = 46
    for mi in range(merlon_n):
        u = (mi + 0.5) / merlon_n
        mx = 192.0 * (1.0 - u) + 136.0 * u
        curve_y = math.sin(u * math.pi) * 6.2
        ym_top = -29.2 - curve_y - 10.6
        dx = -56.0
        dy = -math.cos(u * math.pi) * math.pi * 6.2
        ang = math.atan2(dy, dx)
        b.add_box(mx, ym_top - 0.18, 6.58, 0.56, 0.36, 0.44, M['mural_crenellation'], rot_z=ang)

    # 4. SOUTHEAST HILLTOP PAVILION ((210, -48), summit Z = 11.5 m) & WINDING STONE STEPS
    px_pav, py_pav = SE_PAVILION_POS
    pz_pav = get_terrain_height(px_pav, py_pav)
    add_chinese_pavilion(b, px_pav, py_pav, pz_pav, 'hilltop_hex', M)

    # Winding stone steps ascending SE slope from lakeside path (192, -16) to Pavilion plateau (206, -42)
    step_pts = []
    n_steps = 30
    for i in range(n_steps):
        t = i / (n_steps - 1)
        sx = 192.0 + t * 14.5 + math.sin(t * math.pi * 1.3) * 2.2
        sy = -14.0 - t * 28.0
        sz = get_terrain_height(sx, sy)
        ang = math.atan2(-28.0, 14.5 + math.cos(t * math.pi * 1.3) * math.pi * 2.2)
        b.add_box(sx, sy, sz + 0.12, 1.15, 2.3, 0.36, M['granite_light'], rot_z=ang, uv_scale=0.3)

    # Granite rockery boulders embedded cleanly on South & East hill slopes
    boulder_spots = [
        (198, -22, 2.4, 1.9, 1.5), (202, -12, 2.8, 2.3, 1.8), (207, 4, 2.6, 2.2, 1.6),
        (210, 16, 2.2, 1.9, 1.4), (199, -36, 2.5, 2.1, 1.6), (170, -48, 2.3, 1.8, 1.4),
        (146, -46, 2.4, 2.0, 1.5), (222, -32, 2.1, 1.8, 1.3),
    ]
    for idx, (rx, ry, sx_b, sy_b, sz_b) in enumerate(boulder_spots):
        rz_base = get_terrain_height(rx, ry)
        b.add_cylinder(rx, ry, rz_base + sz_b * 0.2, sx_b, sx_b * 0.62, sz_b, 7, M['rock_granite'],
                       rot_x=(idx % 3) * 0.25, rot_y=((idx + 1) % 3) * 0.22, rot_z=idx * 0.9)

    return b.to_object('SiyuanLake_Hills_Mural_Pavilions', col)


def _build_stadium_courts_and_context(M):
    col = ensure_collection('10_Stadium_Courts_Context')
    b = BMeshBuilder()

    # 1. 400m Running Track & Striped Summer Football Pitch (+334, +40)
    b.add_uv_quad(
        (276.0, -54.0, 0.12),
        (392.0, -54.0, 0.12),
        (392.0, 134.0, 0.12),
        (276.0, 134.0, 0.12),
        M['track_pitch'],
    )
    # 2 Detailed Football Goals with White Crossbars & Net Slabs
    for end_sign in (-1.0, 1.0):
        gy = 40.0 + end_sign * 52.0
        for gx_off in (-3.66, 3.66):
            b.add_cylinder(334.0 + gx_off, gy, 1.34, 0.07, 0.07, 2.44, 8, M['stucco_white'])
        b.add_cylinder(334.0, gy, 2.56, 0.07, 0.07, 7.46, 8, M['stucco_white'], rot_y=math.pi * 0.5)
        b.add_box(334.0, gy + end_sign * 1.0, 1.32, 7.32, 2.0, 2.4, M['glass_clear'])

    # 2. SW Practice Turf Field (+288, -52) (73 x 41 m, strictly below 0.12 track quad)
    b.add_box(288.0, -52.0, 0.08, 73.0, 41.0, 0.02, M['grass_summer'], uv_scale=0.14)

    # 3. WEST GRANDSTAND (+273, +42) matching lv_0 00:09! (curved ends, concrete bleachers, blue/red seats, 10-bay tensile canopy)
    gx_s, gy_s = 273.0, 42.0
    stand_len = 112.0
    b.add_box(gx_s - 2.0, gy_s, 0.65, 16.0, stand_len, 1.30, M['granite_light'], uv_scale=0.25)
    # 8 Stepped bleacher tiers rising toward West
    for t in range(8):
        tx = gx_s + 5.5 - t * 1.65
        tz = 0.65 + t * 0.68
        b.add_box(tx, gy_s, tz, 1.65, stand_len - 2.0, 0.68, M['granite_light'], uv_scale=0.3)
        # Blue seating flanks + central Red VIP section
        b.add_box(tx, gy_s - 35.0, tz + 0.44, 0.85, 36.0, 0.28, M['seat_blue'])
        b.add_box(tx, gy_s + 35.0, tz + 0.44, 0.85, 36.0, 0.28, M['seat_blue'])
        b.add_box(tx, gy_s, tz + 0.44, 0.85, 28.0, 0.28, M['seat_red'])
    # Curved semi-cylindrical stepped bleachers at South & North grandstand ends (lv_0 00:09!)
    for end_s in (-1.0, 1.0):
        ecy = gy_s + end_s * (stand_len * 0.5)
        for t in range(7):
            rad = 9.0 - t * 1.15
            b.add_cylinder(gx_s - 1.5, ecy, 0.5 + t * 0.65, rad, rad, 0.65, 16, M['granite_light'])
        # Stainless pipe railings around top/sides of concrete stand
        b.add_box(gx_s - 8.8, ecy, 5.9, 14.0, 0.08, 0.08, M['stainless_steel'])

    # Rear wall + 10-bay Scalloped Translucent White Arched Tensile-Membrane Canopy
    b.add_box(gx_s - 9.2, gy_s, 3.2, 1.1, stand_len, 6.4, M['granite_curb'])
    n_bays = 10
    bay_len = stand_len / n_bays
    arch_segs = 8
    for bi in range(n_bays):
        by = gy_s - stand_len * 0.5 + (bi + 0.5) * bay_len
        # Curved arched membrane bay curving in Y
        for ai in range(arch_segs):
            u0 = (ai / arch_segs) * 2.0 - 1.0
            u1 = ((ai + 1) / arch_segs) * 2.0 - 1.0
            um = 0.5 * (u0 + u1)
            ay = by + um * (bay_len * 0.48)
            az = 9.8 + (1.0 - um * um) * 2.2
            tilt_x = math.atan2(-2.0 * um * 2.2, bay_len * 0.48)
            seg_y = (bay_len * 1.04) / arch_segs
            b.add_box(gx_s + 0.2, ay, az, 20.5, seg_y, 0.10, M['tensile_membrane_white'],
                      rot_x=tilt_x, rot_y=-0.12)
        # White tubular steel column & cantilever roof truss arm
        py_tr = by - bay_len * 0.48
        b.add_cylinder(gx_s - 8.6, py_tr, 4.8, 0.22, 0.25, 9.6, 10, M['stucco_white'])
        b.add_box(gx_s + 0.2, py_tr, 9.6, 19.6, 0.24, 0.26, M['stucco_white'], rot_y=-0.12)
    b.add_cylinder(gx_s - 8.6, gy_s + stand_len * 0.5, 4.8, 0.22, 0.25, 9.6, 10, M['stucco_white'])

    # 4. East Sideline 3-Flagpole Ceremonial Dais & Red/Cream Tiers (+394, +40) matching IMG_5972
    b.add_box(394.0, 40.0, 0.55, 5.5, 16.0, 1.1, M['granite_light'])
    b.add_box(394.5, 16.0, 0.35, 3.2, 36.0, 0.65, M['seat_red'])
    for fi, fy_off in enumerate((-3.2, 0.0, 3.2)):
        fh = 16.5 if fi == 1 else 14.2
        b.add_cylinder(394.0, 40.0 + fy_off, 1.1 + fh * 0.5, 0.13, 0.08, fh, 10, M['stainless_steel'])
    b.add_box(394.0, 40.0 + 1.65, 16.6, 0.04, 3.2, 2.1, M['flag_red'])

    # 4 Stadium Floodlight Towers
    for fx, fy in [(274, 122), (274, -42), (392, 122), (392, -42)]:
        b.add_cylinder(fx, fy, 12.0, 0.52, 0.26, 24.0, 10, M['light_steel_frame'])
        ang = math.atan2(40.0 - fy, 334.0 - fx)
        b.add_box(fx, fy, 24.2, 0.42, 5.4, 2.2, M['stucco_white'], rot_z=ang)

    # 5. 6 NE Outdoor Basketball Courts (+323, +151) with green chain-link fence & 12 glass hoops
    b.add_uv_quad((270.5, 130.5, 0.12), (375.5, 130.5, 0.12), (375.5, 171.5, 0.12), (270.5, 171.5, 0.12), M['bball_courts_6'])
    # Green perimeter fences
    b.add_box(323.0, 171.5, 1.8, 105.0, 0.12, 3.6, M['fence_green'])
    b.add_box(323.0, 130.5, 1.8, 105.0, 0.12, 3.6, M['fence_green'])
    b.add_box(270.5, 151.0, 1.8, 0.12, 41.0, 3.6, M['fence_green'])
    b.add_box(375.5, 151.0, 1.8, 0.12, 41.0, 3.6, M['fence_green'])
    for i in range(6):
        hx = 279.0 + i * 17.6
        for sy in (-1.0, 1.0):
            hy = 151.0 + sy * 16.5
            b.add_cylinder(hx, hy, 1.7, 0.10, 0.08, 3.4, 8, M['stainless_steel'])
            b.add_box(hx, hy - sy * 0.6, 3.35, 1.8, 0.08, 1.05, M['glass_clear'])
            b.add_cylinder(hx, hy - sy * 0.92, 3.05, 0.25, 0.25, 0.06, 12, M['hoop_orange'])

    # 6. 2 SE Outdoor Sports Courts (+191, -105) parallel to 南山路 + fence (video_20250822_140935)
    se_ang = -0.22
    b.add_box(191.0, -105.0, 0.08, 58.0, 28.0, 0.08, M['se_courts_2'], rot_z=se_ang)
    # Use quad UVs explicitly so se_courts_2 maps [0..1]
    ca, sa = math.cos(se_ang), math.sin(se_ang)
    def sec_p(lx, ly):
        return (191.0 + lx * ca - ly * sa, -105.0 + lx * sa + ly * ca, 0.13)
    b.add_uv_quad(sec_p(-29, -14), sec_p(29, -14), sec_p(29, 14), sec_p(-29, 14), M['se_courts_2'])
    for fx_off, fy_off, fsx, fsy in [(0, -14.2, 58.0, 0.12), (0, 14.2, 58.0, 0.12), (-29.2, 0, 0.12, 28.4), (29.2, 0, 0.12, 28.4)]:
        wp = sec_p(fx_off, fy_off)
        b.add_box(wp[0], wp[1], 1.75, fsx, fsy, 3.5, M['fence_green'], rot_z=se_ang)

    # 7. SURROUNDING CONTEXT: YUANZHONGDU MUSEUM (元中都博物馆, +495, +62, IMG_5972) & NORTHERN APTS
    b.add_box(495.0, 62.0, 0.6, 92.0, 90.0, 1.2, M['stone_plinth'])
    for mx, my, rad_b, rad_t, h_m in [
        (474, 86, 21.5, 17.5, 18.0),
        (474, 38, 21.5, 17.5, 20.5),
        (516, 86, 21.5, 17.5, 17.0),
        (516, 38, 21.5, 17.5, 18.0),
        (495, 62, 27.5, 22.0, 22.0),
    ]:
        b.add_cylinder(mx, my, 1.2 + h_m * 0.5, rad_b, rad_t, h_m, 4, M['museum_stone'], rot_z=math.pi * 0.25, uv_scale=0.14)
        # Signature narrow horizontal slit windows mounted flush on sloped West stone wall (IMG_5972)
        wall_tilt = math.atan2((rad_b - rad_t) * 0.7071, h_m)
        for frac, y_off, w_len, w_h in [(0.72, 0.0, 7.6, 1.45), (0.44, 2.4, 4.6, 1.25)]:
            r_frac = rad_b + (rad_t - rad_b) * frac
            wx_slit = mx - r_frac * 0.7071 - 0.14
            b.add_box(wx_slit, my + y_off, 1.2 + h_m * frac, 0.36, w_len, w_h, M['window_interior_dark'], rot_y=wall_tilt)

    # Distant residential blocks North of 兴石路 (Y = +240, +292)
    for ay in (240.0, 292.0):
        for ax in (-170.0, -85.0, 0.0, 85.0, 170.0, 255.0):
            b.add_box(ax, ay, 8.5, 58.0, 14.0, 16.0, M['apt_wall'])
            b.add_box(ax, ay, 17.6, 59.0, 15.0, 2.2, M['apt_roof'])

    return b.to_object('Stadium_Courts_And_Context', col)


def build_lake_hill_sports(M):
    o1 = _build_siyuan_lake_and_hills(M)
    o2 = _build_stadium_courts_and_context(M)
    return o1, o2
