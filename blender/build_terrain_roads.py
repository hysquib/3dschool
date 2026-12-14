"""
Builder 1: Bashang summer plateau, 4 boundary avenues with street signs,
trapezoidal campus lawn + sculpted Siyuan Hill (South + East ridges with flat SE summit),
internal roads, plazas, South Medallion, SW parterre garden, NW curving-path garden lawn,
and detailed perimeter stone-pier & iron-railing fence.
"""
import math
import bmesh
from mathutils import Vector

from config import CAMPUS_POLYGON, SE_PAVILION_POS, get_terrain_height
from geo_utils import BMeshBuilder, ensure_collection


def _add_flat_rect(b, cx, cy, z, w, d, mat, rot_z=0.0, uv_scale=0.1, thickness=0.04):
    b.add_box(cx, cy, z - thickness * 0.5, w, d, thickness, mat, rot_z=rot_z, uv_scale=uv_scale)


def _add_road_strip(b, x1, y1, x2, y2, width, z, asphalt_mat, line_mat, curb_mat=None, dashed=True, edge_lines=False):
    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy)
    ang = math.atan2(dy, dx)
    cx = 0.5 * (x1 + x2)
    cy = 0.5 * (y1 + y2)

    b.add_box(cx, cy, z - 0.03, length, width, 0.06, asphalt_mat, rot_z=ang, uv_scale=0.08)

    if dashed:
        dash_n = max(1, int(length // 12))
        ux, uy = dx / (length or 1.0), dy / (length or 1.0)
        for i in range(dash_n):
            dist = -length * 0.5 + 6.0 + i * 12.0
            b.add_box(cx + ux * dist, cy + uy * dist, z + 0.008, 4.8, 0.24, 0.015, line_mat, rot_z=ang)

    if edge_lines or curb_mat is not None:
        nx, ny = -dy / (length or 1.0), dx / (length or 1.0)
        for side in (-1.0, 1.0):
            if edge_lines:
                off = side * (width * 0.5 - 0.45)
                b.add_box(cx + nx * off, cy + ny * off, z + 0.008, length, 0.16, 0.015, line_mat, rot_z=ang)
            if curb_mat is not None:
                off = side * (width * 0.5 + 0.14)
                b.add_box(cx + nx * off, cy + ny * off, z + 0.06, length, 0.24, 0.16, curb_mat, rot_z=ang, uv_scale=0.3)


def _add_curved_ribbon_path(b, pts, width, z, mat, uv_scale=0.25):
    """Creates a smooth Catmull-like / quadratic subdivided ribbon footpath in XY at elevation z."""
    # Subdivide spline
    dense = []
    n = len(pts)
    for i in range(n - 1):
        p0 = Vector(pts[max(0, i - 1)])
        p1 = Vector(pts[i])
        p2 = Vector(pts[i + 1])
        p3 = Vector(pts[min(n - 1, i + 2)])
        steps = 10
        for s in range(steps):
            t = s / steps
            t2 = t * t
            t3 = t2 * t
            q = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            dense.append((q.x, q.y))
    dense.append(pts[-1])

    mid = b.slot(mat)
    prev_l = prev_r = None
    acc_len = 0.0
    prev_p = None
    for idx, (x, y) in enumerate(dense):
        if idx == 0:
            tx, ty = dense[1][0] - x, dense[1][1] - y
        elif idx == len(dense) - 1:
            tx, ty = x - dense[-2][0], y - dense[-2][1]
        else:
            tx, ty = dense[idx + 1][0] - dense[idx - 1][0], dense[idx + 1][1] - dense[idx - 1][1]
        tl = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / tl, tx / tl
        if prev_p is not None:
            acc_len += math.hypot(x - prev_p[0], y - prev_p[1])
        prev_p = (x, y)
        vl = b.bm.verts.new((x + nx * width * 0.5, y + ny * width * 0.5, z))
        vr = b.bm.verts.new((x - nx * width * 0.5, y - ny * width * 0.5, z))
        if prev_l is not None:
            f = b.bm.faces.new([prev_l, prev_r, vr, vl])
            f.material_index = mid
            u0 = (acc_len - math.hypot(x - dense[idx - 1][0], y - dense[idx - 1][1])) * uv_scale
            u1 = acc_len * uv_scale
            for loop, uv in zip(f.loops, [(u0, 0), (u0, width * uv_scale), (u1, width * uv_scale), (u1, 0)]):
                loop[b.uv_layer].uv = uv
        prev_l, prev_r = vl, vr


def build_terrain_roads(M):
    col = ensure_collection('01_Terrain_Roads_Plazas')
    b = BMeshBuilder()

    # 1. Outer Bashang Plateau Ground (2400 x 2400m)
    nx, ny = 68, 68
    span = 2400.0
    step = span / nx
    verts_grid = []
    outer_mid = b.slot(M['grass_outer'])
    for iy in range(ny + 1):
        row = []
        y = -span * 0.5 + iy * step
        for ix in range(nx + 1):
            x = -span * 0.5 + ix * step
            r = math.hypot(x - 80.0, y - 20.0)
            z = -0.18
            if r > 520.0:
                hill = math.sin(x * 0.008) * math.cos(y * 0.007) * 16.0 + math.sin((x + y) * 0.015) * 6.0
                blend = min(1.0, (r - 520.0) / 360.0)
                z += max(0.0, hill) * blend
            row.append(b.bm.verts.new((x, y, z)))
        verts_grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            f = b.bm.faces.new([v00, v10, v11, v01])
            f.material_index = outer_mid
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[b.uv_layer].uv = (co.x * 0.03, co.y * 0.03)

    # 2. Exact Trapezoidal Campus Summer Lawn Polygon (Z = 0.0)
    grass_mid = b.slot(M['grass_summer'])
    poly_verts = [b.bm.verts.new((x, y, 0.0)) for (x, y) in CAMPUS_POLYGON]
    # Note: polygon points are clockwise -> reverse for +Z normal
    pf = b.bm.faces.new(list(reversed(poly_verts)))
    pf.material_index = grass_mid
    for loop in pf.loops:
        co = loop.vert.co
        loop[b.uv_layer].uv = (co.x * 0.08, co.y * 0.08)

    # 3. Sculpted High-Resolution Siyuan Hill Mesh (展望山: South + East of Siyuan Lake)
    hx0, hx1, hy0, hy1 = 108.0, 246.0, -92.0, 54.0
    hnx, hny = 88, 92
    hdx, hdy = (hx1 - hx0) / hnx, (hy1 - hy0) / hny
    hgrid = []
    for iy in range(hny + 1):
        row = []
        y = hy0 + iy * hdy
        for ix in range(hnx + 1):
            x = hx0 + ix * hdx
            h = get_terrain_height(x, y)
            z = h if h > 0.05 else -0.05
            row.append(b.bm.verts.new((x, y, z)))
        hgrid.append(row)
    for iy in range(hny):
        for ix in range(hnx):
            v00 = hgrid[iy][ix]
            v10 = hgrid[iy][ix + 1]
            v11 = hgrid[iy + 1][ix + 1]
            v01 = hgrid[iy + 1][ix]
            if max(v00.co.z, v10.co.z, v11.co.z, v01.co.z) <= -0.04:
                continue
            f = b.bm.faces.new([v00, v10, v11, v01])
            f.material_index = grass_mid
            f.smooth = True
            for loop in f.loops:
                co = loop.vert.co
                loop[b.uv_layer].uv = (co.x * 0.10, co.y * 0.10)

    # 4. Surrounding 4 Boundary Asphalt Avenues (Z staggered cleanly to eliminate intersection z-fighting)
    # 中都大街 (West, N-S)
    _add_road_strip(b, -242, 320, -220, -320, 22, -0.062, M['asphalt_road'], M['road_line_white'], dashed=True)
    # 兴石路 (North, E-W)
    _add_road_strip(b, -360, 196, 560, 200, 18, -0.055, M['asphalt_road'], M['road_line_white'], dashed=True)
    # 察哈尔大街 (East, N-S)
    _add_road_strip(b, 405, 320, 424, -240, 20, -0.062, M['asphalt_road'], M['road_line_white'], dashed=True)
    # 南山路 (South 3 segments)
    _add_road_strip(b, -320, -174, 48, -164, 22, -0.055, M['asphalt_road'], M['road_line_white'], dashed=True)
    _add_road_strip(b, 48, -164, 225, -124, 22, -0.055, M['asphalt_road'], M['road_line_white'], dashed=True)
    _add_road_strip(b, 225, -124, 520, -48, 22, -0.055, M['asphalt_road'], M['road_line_white'], dashed=True)

    # Street Name Signs
    for mat_key, sx, sy, facing in [
        ('street_zhongdu', -234, -32, 'W'),
        ('street_xingshi', 85, 191, 'N'),
        ('street_chahar', 416, 60, 'E'),
        ('street_nanshan', -120, -162, 'S'),
    ]:
        b.add_cylinder(sx, sy, 1.9, 0.11, 0.11, 3.8, 10, M['charcoal_pilaster'])
        b.add_box(sx, sy, 3.5, 4.6 if facing in ('N', 'S') else 0.14, 0.14 if facing in ('N', 'S') else 4.6, 1.15, M['charcoal_pilaster'])
        off = 0.08
        if facing == 'S':
            b.add_facing_sign(sx, sy - off, 3.5, 4.5, 1.08, 'S', M[mat_key])
            b.add_facing_sign(sx, sy + off, 3.5, 4.5, 1.08, 'N', M[mat_key])
        elif facing == 'N':
            b.add_facing_sign(sx, sy + off, 3.5, 4.5, 1.08, 'N', M[mat_key])
            b.add_facing_sign(sx, sy - off, 3.5, 4.5, 1.08, 'S', M[mat_key])
        elif facing == 'W':
            b.add_facing_sign(sx - off, sy, 3.5, 4.5, 1.08, 'W', M[mat_key])
            b.add_facing_sign(sx + off, sy, 3.5, 4.5, 1.08, 'E', M[mat_key])
        else:
            b.add_facing_sign(sx + off, sy, 3.5, 4.5, 1.08, 'E', M[mat_key])
            b.add_facing_sign(sx - off, sy, 3.5, 4.5, 1.08, 'W', M[mat_key])

    # 5. Internal Campus Asphalt Road Network (staggered N-S 0.044 vs E-W 0.056 -> zero z-fighting!)
    # Main E-W dividing avenue (Y = +66)
    _add_road_strip(b, -216, 66, 388, 66, 10.0, 0.056, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)
    # West perimeter internal road
    _add_road_strip(b, -210, 174, -203, -146, 8.5, 0.044, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)
    # North perimeter internal road
    _add_road_strip(b, -210, 174, 386, 176, 8.5, 0.052, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)
    # N-S West internal road (X = -104)
    _add_road_strip(b, -104, -68, -104, 173, 8.5, 0.044, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)
    # N-S East internal road (X = 249)
    _add_road_strip(b, 249, -76, 249, 173, 9.0, 0.044, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)
    # West Gate turnaround loop driveway
    _add_flat_rect(b, -222, 2, 0.058, 28, 56, M['asphalt_road'], uv_scale=0.08)
    # NW Logistics asphalt yard
    _add_flat_rect(b, -166, 152, 0.050, 84, 32, M['asphalt_road'], uv_scale=0.08)
    # South Park perimeter footpath road
    _add_road_strip(b, 108, -78, 194, -76, 3.6, 0.052, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)
    _add_road_strip(b, 194, -76, 249, -62, 3.6, 0.052, M['asphalt_road'], M['road_line_white'], M['granite_curb'], dashed=False, edge_lines=True)

    # 6. Central Plazas & Brick Walkways (strict non-overlapping Z heights so zero black Z-fighting!)
    _add_flat_rect(b, -214, 2, 0.076, 58, 52, M['plaza_granite'], uv_scale=0.06)
    _add_flat_rect(b, -104, 2, 0.084, 166, 18, M['plaza_granite'], uv_scale=0.06)
    _add_flat_rect(b, 0, 0, 0.094, 44, 56, M['plaza_granite'], uv_scale=0.06)
    _add_flat_rect(b, 0, -54, 0.086, 22, 54, M['plaza_granite'], uv_scale=0.06)
    _add_flat_rect(b, 0, 26, 0.086, 22, 46, M['plaza_granite'], uv_scale=0.06)
    _add_flat_rect(b, 0, -106, 0.094, 64, 54, M['plaza_granite'], uv_scale=0.06)

    # Semicircular South Gate Apron connecting south into 南山路
    b.add_cylinder(0, -152, 0.044, 37.5, 37.5, 0.06, 36, M['plaza_granite'], uv_scale=0.08)
    _add_flat_rect(b, 0, -162, 0.068, 44, 22, M['plaza_granite'], uv_scale=0.06)

    # Medallion inlay in South Square (0, -102)
    b.add_uv_quad(
        (-13.0, -115.0, 0.115),
        (13.0, -115.0, 0.115),
        (13.0, -89.0, 0.115),
        (-13.0, -89.0, 0.115),
        M['south_medallion'],
    )

    # North complex forecourt brick plaza (卓行楼) & rear courtyard
    _add_flat_rect(b, 2, 95, 0.092, 86, 26, M['brick_walkway'], uv_scale=0.14)
    _add_flat_rect(b, 2, 138, 0.084, 40, 32, M['plaza_granite'], uv_scale=0.06)

    # Teaching building courtyard brick walkways (flanking Clock Tower Square cleanly, non-overlapping!)
    _add_flat_rect(b, -55, 4, 0.098, 64, 12, M['brick_walkway'], uv_scale=0.14)
    _add_flat_rect(b, 57, 4, 0.098, 66, 12, M['brick_walkway'], uv_scale=0.14)
    _add_flat_rect(b, -54, -44, 0.088, 72, 10, M['plaza_granite'], uv_scale=0.06)
    _add_flat_rect(b, 57, -44, 0.088, 72, 10, M['plaza_granite'], uv_scale=0.06)

    # Dormitory courtyard brick walkways (matching lv_0 panorama)
    _add_flat_rect(b, -88, 128, 0.092, 78, 38, M['brick_walkway'], uv_scale=0.16)
    _add_flat_rect(b, 91, 128, 0.092, 78, 38, M['brick_walkway'], uv_scale=0.16)

    # 7. SW Parking Lot (-170, -109) + SW Formal Parterre Garden (-85, -112)
    b.add_uv_quad(
        (-209.0, -140.0, 0.06),
        (-131.0, -140.0, 0.06),
        (-131.0, -78.0, 0.06),
        (-209.0, -78.0, 0.06),
        M['parking_lot'],
    )

    # SW Parterre paths + central ring (strict non-overlapping Z elevations!)
    _add_flat_rect(b, -85, -112, 0.098, 64, 5.0, M['brick_walkway'], uv_scale=0.14)
    _add_flat_rect(b, -85, -112, 0.092, 5.0, 64, M['brick_walkway'], uv_scale=0.14)
    for ox, oy, sx, sy in [(-85, -81, 64, 3.6), (-85, -143, 64, 3.6)]:
        _add_flat_rect(b, ox, oy, 0.096, sx, sy, M['brick_walkway'], uv_scale=0.14)
    for ox, oy, sx, sy in [(-116, -112, 3.6, 58.4), (-54, -112, 3.6, 58.4)]:
        _add_flat_rect(b, ox, oy, 0.090, sx, sy, M['brick_walkway'], uv_scale=0.14)
    b.add_cylinder(-85, -112, 0.088, 11.5, 11.5, 0.04, 36, M['plaza_granite'], uv_scale=0.12)
    b.add_cylinder(-85, -112, 0.102, 8.2, 8.2, 0.04, 32, M['grass_summer'], uv_scale=0.2)
    # Low manicured perimeter hedges along SW parterre cross
    for qx in (-101, -69):
        for qy in (-96, -128):
            b.add_box(qx, qy, 0.45, 22, 0.9, 0.85, M['foliage_shrub'])
            b.add_box(qx, qy - 12 if qy < -112 else qy + 12, 0.45, 22, 0.9, 0.85, M['foliage_shrub'])

    # 8. NW CURVING-PATH GARDEN LAWN (-196..-118, +14..+58) matching nw_corridor_sheds_zoom.png
    # Central circular plaza at (-164, +36) with brick/granite ring + curved stone benches + red/cream sculpture
    gcx, gcy = -164.0, 36.0
    b.add_cylinder(gcx, gcy, 0.08, 7.6, 7.6, 0.12, 36, M['plaza_granite'], uv_scale=0.15)
    b.add_cylinder(gcx, gcy, 0.14, 5.6, 5.6, 0.08, 32, M['brick_walkway'], uv_scale=0.22)
    # Garden sculpture pedestal + cream/red symbolic modern monument (replacing inaccurate needle)
    b.add_cylinder(gcx, gcy, 0.48, 2.2, 2.4, 0.65, 16, M['sandstone_gate'])
    b.add_box(gcx, gcy, 2.1, 1.4, 1.4, 2.6, M['stucco_cream'])
    b.add_box(gcx, gcy, 3.85, 1.9, 0.5, 1.4, M['red_sculpture'])
    b.add_cylinder(gcx, gcy, 4.9, 0.85, 0.85, 0.35, 16, M['red_sculpture'], rot_x=math.pi * 0.5)
    # Stone benches around central circle
    for a_deg in (30, 120, 210, 300):
        a = math.radians(a_deg)
        b.add_box(gcx + math.cos(a) * 6.5, gcy + math.sin(a) * 6.5, 0.38, 2.2, 0.55, 0.45,
                  M['sandstone_gate'], rot_z=a + math.pi * 0.5)
    # Two secondary small garden nodes seen in nw_corridor_sheds_zoom.png
    b.add_box(-182, 22, 0.09, 4.4, 4.4, 0.12, M['brick_walkway'], rot_z=0.25, uv_scale=0.25)
    b.add_cylinder(-152, 20, 0.09, 2.6, 2.6, 0.12, 24, M['brick_walkway'], uv_scale=0.25)
    # 6 Smooth S-curved white stone garden pathways radiating out cleanly
    garden_splines = [
        [(-164, 42), (-162, 49), (-165, 55), (-163, 61)],        # North toward sheds
        [(-158, 37), (-145, 35), (-133, 39), (-121, 38)],        # East toward L-corridor N-leg
        [(-158, 34), (-149, 27), (-151, 20), (-144, 11)],        # SE toward W-E promenade
        [(-168, 30), (-175, 25), (-182, 22), (-188, 14)],        # SW past golden square node
        [(-170, 35), (-180, 33), (-189, 36), (-198, 34)],        # West toward west perimeter walk
        [(-169, 40), (-177, 45), (-183, 52), (-187, 60)],        # NNW toward sheds
    ]
    for spline in garden_splines:
        _add_curved_ribbon_path(b, spline, 1.9, 0.10, M['granite_light'], uv_scale=0.25)

    # 9. Campus Perimeter Stone Piers & Black Wrought-Iron Fence
    def is_gate_opening(x, y, edge_idx):
        if edge_idx in (3, 4) and abs(x) < 39.5:  # South Gate opening
            return True
        if edge_idx == 6 and -24.0 < y < 25.0:     # West Gate opening
            return True
        if edge_idx == 0 and ((-178 < x < -156) or (215 < x < 236)):  # North service gates
            return True
        return False

    n_poly = len(CAMPUS_POLYGON)
    for e in range(n_poly):
        x1, y1 = CAMPUS_POLYGON[e]
        x2, y2 = CAMPUS_POLYGON[(e + 1) % n_poly]
        elen = math.hypot(x2 - x1, y2 - y1)
        ang = math.atan2(y2 - y1, x2 - x1)
        steps = max(2, int(round(elen / 8.0)))
        seg_len = elen / steps
        for i in range(steps):
            t0 = i / steps
            t1 = (i + 1) / steps
            px = x1 + (x2 - x1) * t0
            py = y1 + (y2 - y1) * t0
            mx = x1 + (x2 - x1) * ((t0 + t1) * 0.5)
            my = y1 + (y2 - y1) * ((t0 + t1) * 0.5)
            if not is_gate_opening(px, py, e):
                b.add_box(px, py, 1.18, 0.65, 0.65, 2.36, M['charcoal_pilaster'])
                b.add_box(px, py, 2.42, 0.78, 0.78, 0.16, M['granite_light'])
            if not is_gate_opening(mx, my, e):
                # Low stone plinth
                b.add_box(mx, my, 0.30, seg_len, 0.30, 0.60, M['granite_curb'], rot_z=ang)
                # Top & bottom horizontal iron bars
                b.add_box(mx, my, 2.02, seg_len, 0.08, 0.08, M['iron_dark'], rot_z=ang)
                b.add_box(mx, my, 0.72, seg_len, 0.08, 0.08, M['iron_dark'], rot_z=ang)
                # Vertical iron pickets every 0.4m (clean silhouette)
                ux, uy = (x2 - x1) / elen, (y2 - y1) / elen
                p_count = max(4, int(seg_len / 0.55))
                for k in range(p_count):
                    off = -seg_len * 0.5 + (k + 0.5) * (seg_len / p_count)
                    b.add_box(mx + ux * off, my + uy * off, 1.38, 0.045, 0.045, 1.40, M['iron_dark'], rot_z=ang)

    obj = b.to_object('Campus_Terrain_Roads_Plazas', col)
    return obj
