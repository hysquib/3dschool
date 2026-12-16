"""
Builder 2: West Main Gate (中都大街主入口 + 思源水渠),
Rebuilt Monumental Curved-Colonnade South Gate (南大门),
and Open-Cage 3-Face-Inscribed Clock Tower (钟楼塔: 腾飞/开拓/卓越的一中).
"""
import math
from config import CLOCK_TOWER_INSCRIPTIONS
from geo_utils import BMeshBuilder, ensure_collection


def _build_west_gate(b, M):
    # 1. Rounded green lawn island (-220, +2)
    cx, cy = -220.0, 2.0
    b.add_box(cx, cy, 0.12, 11.4, 21.6, 0.24, M['grass_summer'], uv_scale=0.15)
    for px in (-5.8, 5.8):
        b.add_box(cx + px, cy, 0.16, 0.28, 21.8, 0.32, M['granite_curb'])
    for py in (-10.8, 10.8):
        b.add_box(cx, cy + py, 0.16, 11.8, 0.28, 0.32, M['granite_curb'])

    # Warm sandy-cream School Monument (-218.5, +2) matching IMG_5969
    mx, my = -218.5, 2.0
    b.add_box(mx, my, 0.28, 1.75, 14.2, 0.36, M['stone_plinth'], uv_scale=0.4)
    b.add_box(mx, my, 1.62, 1.25, 13.6, 2.35, M['sandstone_gate'], uv_scale=0.35)
    b.add_facing_sign(mx - 0.64, my, 1.62, 13.4, 2.25, 'W', M['sign_west_front'])
    b.add_facing_sign(mx + 0.64, my, 1.62, 13.4, 2.25, 'E', M['sign_west_back'])

    # 2. Twin Symmetrical L-shaped Cantilevered Gatehouses (-198, +2 ± 17.6)
    for side_y in (-1.0, 1.0):
        gy = 2.0 + side_y * 17.6
        gx = -198.0
        # Plinth & body
        b.add_box(gx, gy, 0.35, 9.2, 14.8, 0.70, M['stone_plinth'], uv_scale=0.4)
        b.add_box(gx, gy, 3.55, 8.8, 14.4, 5.70, M['sandstone_gate'], uv_scale=0.35)

        # Recessed 2x3 separated windows on West & East faces (IMG_5969 / 06-正门广场广角)
        for row in (0, 1):
            wh = 2.05 if row == 0 else 1.15
            wz = 1.75 if row == 0 else 4.25
            for col in (0, 1, 2):
                wy = gy + side_y * 1.4 + (col - 1) * 2.35
                for sx in (-4.41, 4.41):
                    b.add_box(gx + sx, wy, wz, 0.08, 1.28, wh, M['window_interior_dark'])
                    b.add_box(gx + sx * 1.005, wy, wz, 0.04, 1.20, wh - 0.08, M['glass_arch'])
                    # Frame & middle horizontal mullion
                    b.add_box(gx + sx * 1.01, wy, wz, 0.06, 1.28, 0.06, M['window_mullion_dark'])

        # Cantilevered L-wing slab projecting strictly inward from gatehouse face (gy - side_y*7.2 to -12.6) without coplanar overlap
        b.add_box(gx, gy - side_y * 9.9, 5.5, 8.72, 5.4, 1.85, M['sandstone_gate'], uv_scale=0.35)
        # Inner dark pier ending cleanly below L-wing slab bottom (z=4.575)
        b.add_box(gx - 3.4, gy - side_y * 7.2, 2.28, 1.1, 0.8, 4.56, M['stone_plinth'])

    # North entrance bulletin kiosk & guard booth (IMG_5974)
    b.add_box(-205.5, 22.0, 1.4, 3.8, 2.8, 2.8, M['stucco_white'])
    b.add_box(-205.5, 22.0, 2.95, 4.2, 3.2, 0.45, M['flag_red'])
    b.add_box(-207.2, 16.5, 1.2, 1.8, 2.6, 1.4, M['bulletin_blue'], rot_z=0.3)

    # Retractable metal picket gate across driveway
    for i in range(25):
        py = -10.0 + i * 0.67
        b.add_box(-198.0, py, 1.1, 0.08, 0.08, 2.0, M['iron_dark'])
    b.add_box(-198.0, -2.0, 2.05, 0.14, 16.5, 0.14, M['iron_dark'])
    b.add_box(-198.0, 2.0, 2.05, 0.14, 16.5, 0.14, M['iron_dark'])

    # Vertical red welcome banners
    for by in (-14.0, 18.0):
        b.add_box(-210.0, by, 1.3, 0.45, 0.9, 2.6, M['flag_red'])

    # Interior Motto Screen Wall ("团结 严谨 求实 创新") at X = -178, Y = +2
    b.add_box(-178.0, 2.0, 0.28, 1.5, 11.4, 0.56, M['stone_plinth'])
    b.add_box(-178.0, 2.0, 1.66, 1.0, 10.8, 2.25, M['sandstone_gate'])
    b.add_facing_sign(-178.52, 2.0, 1.66, 10.6, 2.15, 'W', M['sign_motto'])
    b.add_facing_sign(-177.48, 2.0, 1.66, 10.6, 2.15, 'E', M['sign_motto'])

    # Central Linear Reflecting Water Canal (X = -166..-50, Y = +2) matching IMG_5976
    b.add_box(-108.0, 2.0, 0.24, 118.0, 4.4, 0.48, M['stone_plinth'], uv_scale=0.3)
    b.add_box(-108.0, 2.0, 0.44, 116.4, 3.3, 0.14, M['water_canal'], uv_scale=0.2)
    for ux in (-166.0, -50.0):
        for uy_off in (-1.7, 1.7):
            b.add_box(ux, 2.0 + uy_off, 0.63, 1.0, 1.0, 1.25, M['stone_plinth'])
            b.add_cylinder(ux, 2.0 + uy_off, 1.48, 0.45, 0.85, 0.45, 12, M['terracotta_pot'])
            b.add_cylinder(ux, 2.0 + uy_off, 1.82, 0.72, 0.55, 0.34, 10, M['flower_red'])
    # Low stone footbridge crossings
    for bx in (-132.0, -86.0):
        b.add_box(bx, 2.0, 0.54, 4.5, 4.6, 0.18, M['granite_light'], uv_scale=0.3)


def _build_south_gate(b, M):
    """
    High-detail South Gate (南大门):
      - Symmetrical semicircular grass & summer flowerbed islands
      - Curved Arched Sandstone Colonnade wing walls with 5 arched portal bays + pitched roofs + end towers
      - Flanking symmetrical guardhouse pavilions
      - Central light-grey granite monument wall "张北一中" (01-校门钟楼正面.webp)
      - 18.5 m National Flagpole on ceremonial dais at (0, -72)
    """
    # Twin smooth non-overlapping front crescent lawn & summer flowerbed islands
    for sx in (-1.0, 1.0):
        n_arc = 10
        g_verts_bot = []
        g_verts_top = []
        f_verts_top = []
        mid_g = b.slot(M['grass_summer'])
        mid_c = b.slot(M['granite_curb'])
        mid_fr = b.slot(M['flower_red'])
        mid_fg = b.slot(M['flower_gold'])
        for i in range(n_arc + 1):
            t = i / n_arc
            a = math.radians(10.0 + t * 68.0)
            cx_i = sx * (6.8 + math.sin(a) * 21.0)
            cy_i = -152.0 - math.cos(a) * 6.0
            ang_i = -sx * a * 0.6
            # Normal perpendicular to curve
            nx_i = -math.sin(ang_i) * sx
            ny_i = math.cos(ang_i)
            w_grass = 1.65
            w_flower = 0.72
            p_in_b = b.bm.verts.new((cx_i - nx_i * w_grass, cy_i - ny_i * w_grass, 0.0))
            p_out_b = b.bm.verts.new((cx_i + nx_i * w_grass, cy_i + ny_i * w_grass, 0.0))
            p_in_t = b.bm.verts.new((cx_i - nx_i * w_grass, cy_i - ny_i * w_grass, 0.24))
            p_out_t = b.bm.verts.new((cx_i + nx_i * w_grass, cy_i + ny_i * w_grass, 0.24))
            g_verts_bot.append((p_in_b, p_out_b))
            g_verts_top.append((p_in_t, p_out_t))
            pf_in = b.bm.verts.new((cx_i - nx_i * w_flower, cy_i - ny_i * w_flower, 0.38))
            pf_out = b.bm.verts.new((cx_i + nx_i * w_flower, cy_i + ny_i * w_flower, 0.38))
            pf_in_b = b.bm.verts.new((cx_i - nx_i * w_flower, cy_i - ny_i * w_flower, 0.245))
            pf_out_b = b.bm.verts.new((cx_i + nx_i * w_flower, cy_i + ny_i * w_flower, 0.245))
            f_verts_top.append((pf_in_b, pf_out_b, pf_in, pf_out))
        for i in range(n_arc):
            ib0, ob0 = g_verts_bot[i]
            ib1, ob1 = g_verts_bot[i + 1]
            it0, ot0 = g_verts_top[i]
            it1, ot1 = g_verts_top[i + 1]
            for is_top, verts, m_idx in [
                (True, [it0, ot0, ot1, it1], mid_g),
                (False, [ib0, ib1, it1, it0], mid_c),
                (False, [ob0, ot0, ot1, ob1], mid_c),
            ]:
                if sx > 0:
                    verts = list(reversed(verts))
                f = b.bm.faces.new(verts)
                f.material_index = m_idx
                for loop in f.loops:
                    co = loop.vert.co
                    loop[b.uv_layer].uv = (co.x * 0.22, co.y * 0.22) if is_top else ((co.x + co.y) * 0.35, co.z * 0.65)
            fib0, fob0, fit0, fot0 = f_verts_top[i]
            fib1, fob1, fit1, fot1 = f_verts_top[i + 1]
            m_fl = mid_fr if i % 2 == 0 else mid_fg
            for is_top, verts in (
                (True, [fit0, fot0, fot1, fit1]),
                (False, [fib0, fib1, fit1, fit0]),
                (False, [fob0, fot0, fot1, fob1]),
            ):
                if sx > 0:
                    verts = list(reversed(verts))
                f = b.bm.faces.new(verts)
                f.material_index = m_fl
                for loop in f.loops:
                    co = loop.vert.co
                    loop[b.uv_layer].uv = (co.x * 0.22, co.y * 0.22) if is_top else ((co.x + co.y) * 0.35, co.z * 0.65)
        # End caps
        for idx, flip in ((0, sx < 0), (n_arc, sx > 0)):
            ib, ob = g_verts_bot[idx]
            it, ot = g_verts_top[idx]
            cverts = [ib, ob, ot, it]
            f = b.bm.faces.new(list(reversed(cverts)) if flip else cverts)
            f.material_index = mid_c
            for loop in f.loops:
                co = loop.vert.co
                loop[b.uv_layer].uv = ((co.x + co.y) * 0.35, co.z * 0.65)

    # Outer Triumphal Corner Tower Piers (X = ±38.5, Y = -152)
    for sx in (-1.0, 1.0):
        tx, ty = sx * 38.5, -152.0
        b.add_box(tx, ty, 0.45, 5.4, 4.8, 0.90, M['stone_plinth'], uv_scale=0.3)
        b.add_box(tx, ty, 4.8, 4.6, 4.0, 8.2, M['sandstone_gate'], uv_scale=0.3)
        # Corner vertical pilasters
        for px in (-2.1, 2.1):
            for py in (-1.8, 1.8):
                b.add_box(tx + px, ty + py, 4.8, 0.72, 0.72, 8.4, M['sandstone_gate'])
        # Dark recessed arch niche on South & North faces
        b.add_box(tx, ty, 3.8, 2.2, 4.12, 4.8, M['window_interior_dark'])
        b.add_box(tx, ty, 9.15, 5.2, 4.6, 0.55, M['stucco_white'])
        b.add_cylinder(tx, ty, 10.15, 3.4, 0.2, 1.5, 4, M['roof_dark_tile'], rot_z=math.pi * 0.25, uv_scale=0.45)

        # 5 Rhythmic Arched Portal Bays curving smoothly inward from (sx*35.5, -150.6) to (sx*15.5, -143.5)
        p_start = (sx * 35.5, -150.6)
        p_end = (sx * 15.5, -143.5)
        n_bays = 5
        bay_dx = p_end[0] - p_start[0]
        bay_dy = p_end[1] - p_start[1]
        bay_len = math.hypot(bay_dx, bay_dy) / n_bays
        ang = math.atan2(bay_dy, bay_dx)
        ca, sa = math.cos(ang), math.sin(ang)

        # 6 non-overlapping boundary piers between bays
        for pi in range(n_bays + 1):
            tp = pi / n_bays
            px = p_start[0] + bay_dx * tp
            py = p_start[1] + bay_dy * tp
            b.add_box(px, py, 0.34, 1.05, 2.50, 0.68, M['stone_plinth'], rot_z=ang)
            b.add_box(px, py, 2.95, 0.94, 2.25, 4.55, M['sandstone_gate'], rot_z=ang)
            b.add_box(px, py, 5.38, 1.06, 2.38, 0.32, M['stone_plinth'], rot_z=ang)

        for bi in range(n_bays):
            tm = (bi + 0.5) / n_bays
            bx = p_start[0] + bay_dx * tm
            by = p_start[1] + bay_dy * tm
            span_w = bay_len - 0.98
            # Plinth threshold & sandstone entablature spandrel above opening
            b.add_box(bx, by, 0.16, span_w, 2.15, 0.32, M['stone_plinth'], rot_z=ang)
            b.add_box(bx, by, 5.15, span_w, 2.02, 1.75, M['sandstone_gate'], rot_z=ang)
            # Decorative arch haunches & central keystone block
            for side in (-1.0, 1.0):
                b.add_box(bx + ca * side * (span_w * 0.34), by + sa * side * (span_w * 0.34), 4.02,
                          span_w * 0.28, 2.04, 0.72, M['sandstone_gate'], rot_z=ang)
            b.add_box(bx, by, 4.35, 0.42, 2.12, 0.52, M['granite_light'], rot_z=ang)
            # Open vertical wrought-iron picket grille bars (no solid black slab!)
            for p_off in (-1.15, -0.77, -0.38, 0.0, 0.38, 0.77, 1.15):
                bar_h = 3.65 - abs(p_off) * 0.25
                b.add_box(bx + ca * p_off, by + sa * p_off, 0.32 + bar_h * 0.5, 0.07, 0.07, bar_h, M['iron_dark'], rot_z=ang)
            for rz in (1.15, 3.05):
                b.add_box(bx, by, rz, span_w * 0.92, 0.10, 0.08, M['iron_dark'], rot_z=ang)
            # Individual dark charcoal pitched pediment roof cap (southgate_drone_zoom)
            b.add_box(bx, by, 6.20, bay_len - 0.08, 2.52, 0.34, M['stucco_white'], rot_z=ang)
            b.add_cylinder(bx, by, 6.95, bay_len * 0.52, 0.18, 1.22, 4, M['roof_dark_tile'], rot_z=ang + math.pi * 0.25, uv_scale=0.45)

        # Symmetrical Inner Guardhouse Pavilion at (sx * 12.2, -142)
        gx, gy = sx * 12.2, -142.0
        b.add_box(gx, gy, 0.35, 5.6, 6.2, 0.70, M['stone_plinth'])
        b.add_box(gx, gy, 3.15, 5.2, 5.8, 4.9, M['sandstone_gate'], uv_scale=0.35)
        for wz in (1.8, 3.9):
            for wy_off in (-1.4, 0.0, 1.4):
                b.add_box(gx - sx * 2.62, gy + wy_off, wz, 0.08, 0.95, 1.25, M['glass_arch'])
                b.add_box(gx + sx * 2.62, gy + wy_off, wz, 0.08, 0.95, 1.25, M['glass_arch'])
        b.add_box(gx, gy, 5.82, 6.3, 6.9, 0.45, M['stucco_white'])
        b.add_cylinder(gx, gy, 6.65, 4.2, 0.2, 1.35, 4, M['roof_dark_tile'], rot_z=math.pi * 0.25)

    # Central Light-Grey Granite School Name Monument Wall "张北一中" at (0, -143.5) (01-校门钟楼正面.webp)
    b.add_box(0.0, -143.5, 0.24, 11.4, 1.65, 0.48, M['stone_plinth'], uv_scale=0.35)
    b.add_box(0.0, -143.5, 1.65, 10.8, 1.15, 2.38, M['granite_light'], uv_scale=0.35)
    b.add_facing_sign(0.0, -144.10, 1.65, 10.6, 2.28, 'S', M['sign_south_wall'])
    b.add_facing_sign(0.0, -142.90, 1.65, 10.6, 2.28, 'N', M['sign_south_wall'])

    # Flower planter & viewing blocks in front of South Gate wall (22-校园俯瞰 & 01-校门正面)
    b.add_box(0.0, -145.6, 0.24, 10.8, 1.5, 0.48, M['granite_curb'])
    b.add_box(0.0, -145.6, 0.56, 10.2, 1.1, 0.28, M['flower_red'])
    for bx in (-3.2, 3.2):
        b.add_box(bx, -147.2, 0.35, 1.8, 0.85, 0.68, M['sandstone_gate'])

    # Retractable metal picket gates on both sides of the central wall
    for side_x in (-1.0, 1.0):
        for px in range(7):
            bar_x = side_x * (5.8 + px * 0.58)
            b.add_box(bar_x, -143.5, 1.05, 0.08, 0.08, 1.85, M['iron_dark'])
        b.add_box(side_x * 7.6, -143.5, 1.98, 4.0, 0.14, 0.14, M['iron_dark'])

    # Ceremonial National Flagpole on Stepped Circular Dais at (0, -72)
    b.add_cylinder(0.0, -72.0, 0.22, 3.2, 3.1, 0.44, 24, M['granite_curb'])
    b.add_cylinder(0.0, -72.0, 0.58, 2.4, 2.25, 0.36, 24, M['granite_light'])
    b.add_cylinder(0.0, -72.0, 10.0, 0.15, 0.08, 18.6, 14, M['stainless_steel'])
    b.add_cylinder(0.0, -72.0, 19.45, 0.22, 0.22, 0.36, 12, M['brass_gold'])

    # Smooth waving crimson flag mesh extending East from pole
    fx0, fy0, fz0 = 0.12, -72.0, 16.5
    nx, nz = 16, 8
    fw, fh = 3.8, 2.5
    fgrid = []
    fmid = b.slot(M['flag_red'])
    for iz in range(nz + 1):
        row = []
        vz = fz0 + (iz / nz) * fh
        for ix in range(nx + 1):
            u = ix / nx
            vx = fx0 + u * fw
            vy = fy0 + math.sin(u * math.pi * 2.2) * 0.28 * u
            row.append(b.bm.verts.new((vx, vy, vz)))
        fgrid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            f = b.bm.faces.new([fgrid[iz][ix], fgrid[iz][ix + 1], fgrid[iz + 1][ix + 1], fgrid[iz + 1][ix]])
            f.material_index = fmid
            f.smooth = True


def _build_clock_tower(b, M):
    """
    Hero Clock Tower (钟楼塔, (0, 0), ~34.8 m) matching 01-校门钟楼正面.webp & tower_west_06.png:
      - Open-cage 3x3 dark charcoal exterior structural skeleton
      - Inner stucco core with recessed 3D dark terracotta-red vertical louvers
      - 3 DISTINCT VERTICAL INSCRIPTIONS on 3 faces (editable in config.py):
          South (-Y): 腾 飞 的 一 中
          West  (-X): 开 拓 的 一 中
          East  (+X): 卓 越 的 一 中
          North (+Y): NO text (pure white backing + louvers)
      - 3 stepped overhanging white cornice bands + open belfry with bronze bell + pyramidal roof
    """
    # 1. Stepped stone podium (Z = 0..1.15)
    b.add_box(0, 0, 0.22, 10.8, 10.8, 0.44, M['stone_plinth'], uv_scale=0.3)
    b.add_box(0, 0, 0.80, 8.8, 8.8, 0.72, M['granite_light'], uv_scale=0.3)

    # 2. Outer 3x3 Open-Cage Structural Charcoal Frame (6.8 x 6.8 m, Z = 1.15..23.15)
    z_base = 1.15
    shaft_h = 22.0
    z_top = z_base + shaft_h
    zc = z_base + shaft_h * 0.5

    # 4 heavy corner piers at ±3.10
    for px in (-3.10, 3.10):
        for py in (-3.10, 3.10):
            b.add_box(px, py, zc, 0.64, 0.64, shaft_h, M['charcoal_pilaster'])

    # 8 intermediate vertical mullions framing the center plaque bay (±1.22 on each face)
    for m in (-1.22, 1.22):
        b.add_box(m, -3.14, zc, 0.44, 0.48, shaft_h, M['charcoal_pilaster'])
        b.add_box(m, 3.14, zc, 0.44, 0.48, shaft_h, M['charcoal_pilaster'])
        b.add_box(-3.14, m, zc, 0.48, 0.44, shaft_h, M['charcoal_pilaster'])
        b.add_box(3.14, m, zc, 0.48, 0.44, shaft_h, M['charcoal_pilaster'])

    # 7 horizontal floor cage perimeter beams (Z = 4.65, 8.35, 12.05, 15.75, 19.45, 23.15)
    tier_h = 3.70
    for t in range(1, 7):
        tz = z_base + 3.5 + (t - 1) * tier_h
        # Recessed perimeter beam bars (0.40 deep inside 0.48 mullions; 5.56 span strictly between 0.64 corner piers)
        b.add_box(0, -3.14, tz, 5.56, 0.40, 0.46, M['charcoal_pilaster'])
        b.add_box(0, 3.14, tz, 5.56, 0.40, 0.46, M['charcoal_pilaster'])
        b.add_box(-3.14, 0, tz, 0.40, 5.56, 0.46, M['charcoal_pilaster'])
        b.add_box(3.14, 0, tz, 0.40, 5.56, 0.46, M['charcoal_pilaster'])

    # 3. Inner Recessed Core (4.85 x 4.85 m) + 3D Red Vertical Louvers
    # Ground story core (Z = 1.15..4.65)
    b.add_box(0, 0, z_base + 1.75, 4.95, 4.95, 3.5, M['stucco_cream'], uv_scale=0.4)
    # Dark framed entrance doors on South & North
    b.add_box(0, -2.50, z_base + 1.25, 1.45, 0.12, 2.35, M['window_interior_dark'])
    b.add_box(0, 2.50, z_base + 1.25, 1.45, 0.12, 2.35, M['window_interior_dark'])

    # Upper core shaft (Z = 4.65..23.15)
    b.add_box(0, 0, 4.65 + 9.25, 4.65, 4.65, 18.5, M['stucco_cream'], uv_scale=0.4)

    # 3D brick-red vertical steel louvers wrapping all 5 upper tiers + ground corner wings
    for t in range(6):
        t_z0 = z_base if t == 0 else z_base + 3.5 + (t - 1) * tier_h
        t_h = 3.5 if t == 0 else tier_h - 0.45
        t_zc = t_z0 + t_h * 0.5 + 0.1
        for k in range(-9, 10):
            off = k * 0.25
            if t == 0 and abs(off) < 1.15:
                continue  # keep door area clear on ground tier
            # South & North louver bars
            b.add_box(off, -2.62, t_zc, 0.06, 0.12, t_h, M['louver_red'])
            b.add_box(off, 2.62, t_zc, 0.06, 0.12, t_h, M['louver_red'])
            # West & East louver bars
            b.add_box(-2.62, off, t_zc, 0.12, 0.06, t_h, M['louver_red'])
            b.add_box(2.62, off, t_zc, 0.12, 0.06, t_h, M['louver_red'])

    # Thin horizontal steel railings across the open outer corner bays (01-校门钟楼正面.webp)
    for t in range(1, 6):
        rz = z_base + 3.5 + (t - 1) * tier_h + 1.05
        for s1 in (-1.0, 1.0):
            b.add_box(s1 * 2.11, -3.14, rz, 1.32, 0.06, 0.07, M['charcoal_pilaster'])
            b.add_box(s1 * 2.11, 3.14, rz, 1.32, 0.06, 0.07, M['charcoal_pilaster'])
            b.add_box(-3.14, s1 * 2.11, rz, 0.06, 1.32, 0.07, M['charcoal_pilaster'])
            b.add_box(3.14, s1 * 2.11, rz, 0.06, 1.32, 0.07, M['charcoal_pilaster'])

    # 4. 3-Face Vertical Character Plaques (Tiers 5 -> 1 top-to-bottom)
    face_map = [
        ('south', 'S', (0.0, -2.86), 0.0),
        ('west', 'W', (-2.86, 0.0), 0.0),
        ('east', 'E', (2.86, 0.0), 0.0),
    ]
    for key, facing, (fx, fy), _ in face_map:
        chars = CLOCK_TOWER_INSCRIPTIONS[key]
        for idx, ch in enumerate(chars):
            tier_idx = 4 - idx  # top char on tier 5 (idx=4), bottom char on tier 1 (idx=0)
            pz = z_base + 3.5 + tier_idx * tier_h + 0.22 + (tier_h - 0.45) * 0.5
            # Backing white plaque box
            sx, sy = (1.92, 0.14) if facing in ('S', 'N') else (0.14, 1.92)
            b.add_box(fx, fy, pz, sx, sy, 2.02, M['stucco_white'])
            sign_off = -0.08 if facing in ('S', 'W') else 0.08
            if facing == 'S':
                b.add_facing_sign(fx, fy + sign_off, pz, 1.88, 1.98, 'S', M[f'tower_char_{ch}'])
            elif facing == 'W':
                b.add_facing_sign(fx + sign_off, fy, pz, 1.88, 1.98, 'W', M[f'tower_char_{ch}'])
            elif facing == 'E':
                b.add_facing_sign(fx + sign_off, fy, pz, 1.88, 1.98, 'E', M[f'tower_char_{ch}'])

    # 5. Crown Section: Dark open frieze encircled by 3 overhanging white cornice rings (Z = 23.15..26.35)
    b.add_box(0, 0, 24.45, 5.8, 5.8, 2.5, M['charcoal_pilaster'])
    for r_i, (rw, rz) in enumerate([(7.8, 23.45), (8.4, 24.25), (9.0, 25.05)]):
        b.add_box(0, 0, rz, rw, rw, 0.34, M['stucco_white'])
    # Thick white belfry terrace slab
    b.add_box(0, 0, 25.95, 9.2, 9.2, 0.82, M['stucco_white'])

    # 6. Open 4-Pillar White Belfry & Hanging Bronze Bell (Z = 26.36..30.9)
    for px in (-2.75, 2.75):
        for py in (-2.75, 2.75):
            b.add_box(px, py, 28.35, 0.72, 0.72, 4.0, M['stucco_white'])
    b.add_box(0, 0, 30.65, 7.2, 7.2, 0.68, M['stucco_white'])

    # Hanging bronze bell inside belfry
    b.add_box(0, 0, 29.85, 3.6, 0.45, 0.45, M['wood_dark'])
    b.add_cylinder(0, 0, 28.95, 0.58, 0.35, 1.25, 20, M['bronze_bell'])
    b.add_cylinder(0, 0, 28.10, 1.05, 0.58, 0.52, 20, M['bronze_bell'])
    b.add_cylinder(0, 0, 27.68, 1.18, 1.05, 0.24, 20, M['bronze_bell'])

    # 7. Pyramidal Slate Roof & Finial Spire (Z = 31.0..34.8)
    b.add_cylinder(0, 0, 32.75, 5.4, 0.18, 3.6, 4, M['roof_dark_tile'], rot_z=math.pi * 0.25, uv_scale=0.4)
    for ang_deg in (45, 135, 225, 315):
        a = math.radians(ang_deg)
        b.add_box(math.cos(a) * 2.79, math.sin(a) * 2.79, 32.80, 6.30, 0.16, 0.16, M['stucco_white'], rot_y=0.605, rot_z=a)
    b.add_cylinder(0, 0, 34.75, 0.22, 0.04, 1.1, 10, M['stucco_white'])

    # Small slender flagpole directly South of Clock Tower (0, -8.5)
    b.add_cylinder(0.0, -8.5, 6.5, 0.11, 0.06, 13.0, 10, M['stainless_steel'])
    b.add_box(1.1, -8.5, 12.1, 2.2, 0.04, 1.4, M['flag_red'])


def build_gates_and_clock(M):
    col_gates = ensure_collection('02_Gates_Axes')
    b_gates = BMeshBuilder()
    _build_west_gate(b_gates, M)
    _build_south_gate(b_gates, M)
    obj_gates = b_gates.to_object('Campus_Gates_And_Axes', col_gates)

    col_clock = ensure_collection('03_ClockTower_Core')
    b_clock = BMeshBuilder()
    _build_clock_tower(b_clock, M)
    obj_clock = b_clock.to_object('Clock_Tower_Hero', col_clock)

    return obj_gates, obj_clock
