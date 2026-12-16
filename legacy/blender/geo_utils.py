"""
Reusable architectural BMesh builders for 张北县第一中学 Summer 3D Model:
  - True 3D recessed window facades with mullions, pilasters, spandrel bands & plinths
  - Hipped / gabled roofs with overhanging white eaves & 3D dormers
  - Monumental exterior concrete staircases with concrete cheek walls & steel handrails
  - Faceted silver geodesic astronomical dome
  - Square 4-pillar island pavilion & hexagonal 6-pillar hilltop pavilion
  - Guaranteed-orientation UV signage quads
"""
import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def ensure_collection(name, parent=None):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        target = parent if parent is not None else bpy.context.scene.collection
        target.children.link(col)
    return col


def link_object(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)


class BMeshBuilder:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new('UVMap')
        self.materials = []
        self._mat_to_idx = {}

    def slot(self, mat):
        if mat.name not in self._mat_to_idx:
            self._mat_to_idx[mat.name] = len(self.materials)
            self.materials.append(mat)
        return self._mat_to_idx[mat.name]

    def _assign_box_uvs(self, faces, uv_scale):
        for f in faces:
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    u, v = co.x, co.y
                elif ay >= ax:
                    u, v = co.x, co.z
                else:
                    u, v = co.y, co.z
                loop[self.uv_layer].uv = (u * uv_scale, v * uv_scale)

    def add_box(self, cx, cy, cz, sx, sy, sz, mat, rot_x=0.0, rot_y=0.0, rot_z=0.0, uv_scale=1.0):
        mid = self.slot(mat)
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret['verts']
        scale_m = Matrix.Diagonal((sx, sy, sz, 1.0))
        rot_m = Euler((rot_x, rot_y, rot_z), 'XYZ').to_matrix().to_4x4()
        trans_m = Matrix.Translation((cx, cy, cz))
        bmesh.ops.transform(self.bm, matrix=trans_m @ rot_m @ scale_m, verts=verts)
        faces = list({f for v in verts for f in v.link_faces})
        for f in faces:
            f.material_index = mid
            f.normal_update()
        self._assign_box_uvs(faces, uv_scale)
        return faces

    def add_box_mat_sides(self, cx, cy, cz, sx, sy, sz, mats_6, rot_z=0.0, uv_scale=1.0):
        """mats_6 order: [+X East, -X West, +Y North, -Y South, +Z Top, -Z Bottom]."""
        mids = [self.slot(m) for m in mats_6]
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = ret['verts']
        scale_m = Matrix.Diagonal((sx, sy, sz, 1.0))
        rot_m = Euler((0.0, 0.0, rot_z), 'XYZ').to_matrix().to_4x4()
        trans_m = Matrix.Translation((cx, cy, cz))
        bmesh.ops.transform(self.bm, matrix=trans_m @ rot_m @ scale_m, verts=verts)
        faces = list({f for v in verts for f in v.link_faces})
        inv_rot = Euler((0.0, 0.0, -rot_z), 'XYZ').to_matrix()
        for f in faces:
            f.normal_update()
            ln = inv_rot @ f.normal
            if abs(ln.x) >= abs(ln.y) and abs(ln.x) >= abs(ln.z):
                f.material_index = mids[0] if ln.x > 0 else mids[1]
            elif abs(ln.y) >= abs(ln.z):
                f.material_index = mids[2] if ln.y > 0 else mids[3]
            else:
                f.material_index = mids[4] if ln.z > 0 else mids[5]
        self._assign_box_uvs(faces, uv_scale)
        return faces

    def add_cylinder(self, cx, cy, cz, r1, r2, depth, segments, mat, rot_x=0.0, rot_y=0.0, rot_z=0.0, uv_scale=1.0):
        mid = self.slot(mat)
        ret = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=r1,
            radius2=r2,
            depth=depth,
        )
        verts = ret['verts']
        rot_m = Euler((rot_x, rot_y, rot_z), 'XYZ').to_matrix().to_4x4()
        trans_m = Matrix.Translation((cx, cy, cz))
        bmesh.ops.transform(self.bm, matrix=trans_m @ rot_m, verts=verts)
        faces = list({f for v in verts for f in v.link_faces})
        for f in faces:
            f.material_index = mid
            f.smooth = (segments >= 10)
            f.normal_update()
            if abs(f.normal.z) > 0.7:
                for loop in f.loops:
                    co = loop.vert.co
                    loop[self.uv_layer].uv = (co.x * uv_scale, co.y * uv_scale)
            else:
                for loop in f.loops:
                    co = loop.vert.co
                    ang = math.atan2(co.y - cy, co.x - cx) / (2 * math.pi) + 0.5
                    v_h = (co.z - (cz - depth * 0.5)) / max(0.01, depth)
                    loop[self.uv_layer].uv = (ang, v_h)
        return faces

    def add_uv_quad(self, p0, p1, p2, p3, mat, uv_rect=(0.0, 0.0, 1.0, 1.0)):
        """p0=BL, p1=BR, p2=TR, p3=TL from viewer's perspective (normal points outward)."""
        mid = self.slot(mat)
        verts = [self.bm.verts.new(p) for p in (p0, p1, p2, p3)]
        face = self.bm.faces.new(verts)
        face.material_index = mid
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for loop, uv in zip(face.loops, uvs):
            loop[self.uv_layer].uv = uv
        return face

    def add_facing_sign(self, cx, cy, cz, w, h, facing, mat):
        """
        Places a guaranteed upright, left-to-right readable UV quad on a cardinal face:
          facing in {'S', 'N', 'W', 'E'}
        """
        hw, hh = w * 0.5, h * 0.5
        if facing == 'S':  # Normal -Y; viewer looks +Y; left=-X, right=+X
            p0 = (cx - hw, cy, cz - hh)
            p1 = (cx + hw, cy, cz - hh)
            p2 = (cx + hw, cy, cz + hh)
            p3 = (cx - hw, cy, cz + hh)
        elif facing == 'N':  # Normal +Y; viewer looks -Y; left=+X, right=-X
            p0 = (cx + hw, cy, cz - hh)
            p1 = (cx - hw, cy, cz - hh)
            p2 = (cx - hw, cy, cz + hh)
            p3 = (cx + hw, cy, cz + hh)
        elif facing == 'W':  # Normal -X; viewer looks +X; left=+Y, right=-Y
            p0 = (cx, cy + hw, cz - hh)
            p1 = (cx, cy - hw, cz - hh)
            p2 = (cx, cy - hw, cz + hh)
            p3 = (cx, cy + hw, cz + hh)
        elif facing == 'E':  # Normal +X; viewer looks -X; left=-Y, right=+Y
            p0 = (cx, cy - hw, cz - hh)
            p1 = (cx, cy + hw, cz - hh)
            p2 = (cx, cy + hw, cz + hh)
            p3 = (cx, cy - hw, cz + hh)
        else:
            raise ValueError(f'Unknown facing: {facing}')
        return self.add_uv_quad(p0, p1, p2, p3, mat)

    def add_prism_tris(self, tris_with_uvs, mat, smooth=False):
        mid = self.slot(mat)
        for p0, p1, p2, uv0, uv1, uv2 in tris_with_uvs:
            vs = [self.bm.verts.new(p0), self.bm.verts.new(p1), self.bm.verts.new(p2)]
            f = self.bm.faces.new(vs)
            f.material_index = mid
            f.smooth = smooth
            for loop, uv in zip(f.loops, (uv0, uv1, uv2)):
                loop[self.uv_layer].uv = uv

    def add_foliage_cluster(self, cx, cy, cz, rx, ry, rz, mat, subdivisions=2, jitter=0.14, seed=1):
        """Creates an organically deformed smooth icosphere cluster for realistic summer foliage."""
        import random
        mid = self.slot(mat)
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=subdivisions, radius=1.0)
        verts = ret['verts']
        rng = random.Random(seed)
        for v in verts:
            j = 1.0 + rng.uniform(-jitter, jitter)
            v.co.x = cx + v.co.x * rx * j
            v.co.y = cy + v.co.y * ry * j
            v.co.z = cz + v.co.z * rz * j
        faces = list({f for v in verts for f in v.link_faces})
        for f in faces:
            f.material_index = mid
            f.smooth = True
            f.normal_update()
            for loop in f.loops:
                co = loop.vert.co
                loop[self.uv_layer].uv = (co.x * 0.25, co.y * 0.25)
        return faces

    def to_object(self, name, collection):
        self.bm.normal_update()
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.materials:
            mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        link_object(obj, collection)
        return obj


def add_recessed_facade(
    builder,
    center_x,
    center_y,
    base_z,
    length,
    facing,
    bay_count,
    floors,
    M,
    floor_h=3.6,
    spandrel_h=1.15,
    pier_ratio=0.22,
    band_mat_key='orange_band',
    wall_mat_key='stucco_cream',
    has_pilasters=True,
    pilaster_every=2,
    ground_dark=False,
    recess_depth=0.22,
    mullions_per_bay=2,
    upper_transom=True,
    skip_bays=None,
):
    """
    Constructs a detailed true-3D recessed window facade along a horizontal baseline.
    `facing`: 'S' (-Y), 'N' (+Y), 'W' (-X), 'E' (+X).
    """
    skip_bays = set(skip_bays or ())
    total_h = floors * floor_h

    if facing == 'S':
        u_vec = Vector((1.0, 0.0, 0.0))
        n_vec = Vector((0.0, -1.0, 0.0))
        rot_z = 0.0
    elif facing == 'N':
        u_vec = Vector((-1.0, 0.0, 0.0))
        n_vec = Vector((0.0, 1.0, 0.0))
        rot_z = math.pi
    elif facing == 'W':
        u_vec = Vector((0.0, -1.0, 0.0))
        n_vec = Vector((-1.0, 0.0, 0.0))
        rot_z = -math.pi * 0.5
    elif facing == 'E':
        u_vec = Vector((0.0, 1.0, 0.0))
        n_vec = Vector((1.0, 0.0, 0.0))
        rot_z = math.pi * 0.5
    else:
        raise ValueError(facing)

    origin = Vector((center_x, center_y, base_z))

    def box_local(u, n, z, su, sn, sz, mat):
        pos = origin + u_vec * u + n_vec * n + Vector((0.0, 0.0, z))
        builder.add_box(pos.x, pos.y, pos.z, su, sn, sz, mat, rot_z=rot_z, uv_scale=0.5)

    # Dark stone plinth at ground level (slightly recessed from pilaster face to avoid Z-fight)
    box_local(0.0, -0.09, 0.25, length + 0.08, 0.36, 0.54, M['stone_plinth'])

    bay_step = (length - 0.8) / bay_count
    pier_w = max(0.38, bay_step * pier_ratio)
    win_w = bay_step - pier_w

    for b in range(bay_count + 1):
        pu = -length * 0.5 + 0.4 + b * bay_step
        pw = pier_w * 1.15 if (b == 0 or b == bay_count) else pier_w
        if ground_dark:
            box_local(pu, -0.14, floor_h * 0.5, pw, 0.30, floor_h - 0.04, M['charcoal_pilaster'])
            if total_h > floor_h:
                box_local(pu, -0.14, floor_h + (total_h - floor_h) * 0.5, pw, 0.30, total_h - floor_h - 0.04, M[wall_mat_key])
        else:
            box_local(pu, -0.14, total_h * 0.5, pw, 0.30, total_h - 0.04, M[wall_mat_key])

        if has_pilasters and (b % pilaster_every == 0):
            pil_w = 0.46 if (b == 0 or b == bay_count) else 0.36
            box_local(pu, 0.11, total_h * 0.5, pil_w, 0.26, total_h + 0.10, M['charcoal_pilaster'])

    for f in range(floors):
        fz0 = f * floor_h
        is_gf = (f == 0)
        band_mat = M['charcoal_pilaster'] if (is_gf and ground_dark) else (
            M[band_mat_key] if f > 0 else M['stone_plinth']
        )
        apron_h = 0.65 if is_gf else spandrel_h
        box_local(0.0, -0.11, fz0 + apron_h * 0.5, length - 0.04, 0.30, apron_h, band_mat)
        box_local(0.0, 0.00, fz0 + apron_h + 0.04, length - 0.06, 0.20, 0.08, M['stucco_white'])

        lintel_h = 0.34
        box_local(0.0, -0.11, fz0 + floor_h - lintel_h * 0.5, length - 0.04, 0.30, lintel_h, M[wall_mat_key])

        win_z0 = fz0 + apron_h + 0.08
        win_z1 = fz0 + floor_h - lintel_h
        win_h = win_z1 - win_z0
        win_zc = 0.5 * (win_z0 + win_z1)

        box_local(0.0, -recess_depth - 0.10, win_zc, length - 0.4, 0.08, win_h + 0.04, M['window_interior_dark'])

        for b in range(bay_count):
            if b in skip_bays:
                bu = -length * 0.5 + 0.4 + (b + 0.5) * bay_step
                box_local(bu, -0.11, win_zc, win_w + 0.04, 0.30, win_h, M[wall_mat_key])
                continue
            bu = -length * 0.5 + 0.4 + (b + 0.5) * bay_step
            box_local(bu, -recess_depth - 0.01, win_zc, win_w - 0.06, 0.02, win_h - 0.06, M['glass_arch'])
            box_local(bu, -recess_depth + 0.02, win_z1 - 0.035, win_w, 0.08, 0.07, M['window_mullion_white'])
            box_local(bu, -recess_depth + 0.02, win_z0 + 0.035, win_w, 0.08, 0.07, M['window_mullion_white'])
            box_local(bu - win_w * 0.5 + 0.035, -recess_depth + 0.02, win_zc, 0.07, 0.08, win_h, M['window_mullion_white'])
            box_local(bu + win_w * 0.5 - 0.035, -recess_depth + 0.02, win_zc, 0.07, 0.08, win_h, M['window_mullion_white'])
            for m in range(1, mullions_per_bay):
                mu = bu - win_w * 0.5 + (m / mullions_per_bay) * win_w
                box_local(mu, -recess_depth + 0.02, win_zc, 0.055, 0.07, win_h - 0.04, M['window_mullion_white'])
            if upper_transom:
                tz = win_z0 + win_h * 0.72
                box_local(bu, -recess_depth + 0.025, tz, win_w - 0.04, 0.07, 0.06, M['window_mullion_white'])


def add_pitched_roof(
    builder,
    cx,
    cy,
    base_z,
    width,
    depth,
    ridge_h,
    roof_mat,
    trim_mat,
    overhang=0.95,
    hipped=True,
    rot_z=0.0,
    dormer_count=0,
    louver_mat=None,
):
    w = width + overhang * 2.0
    d = depth + overhang * 2.0
    hw, hd = w * 0.5, d * 0.5
    eave_h = 0.42
    ridge_x_half = max(0.5, hw - hd * 0.85) if hipped else hw

    builder.add_box(cx, cy, base_z + eave_h * 0.5, w, d, eave_h, trim_mat, rot_z=rot_z, uv_scale=0.3)

    rot_m = Euler((0.0, 0.0, rot_z), 'XYZ').to_matrix()
    org = Vector((cx, cy, base_z))

    def wp(x, y, z):
        v = org + rot_m @ Vector((x, y, z))
        return (v.x, v.y, v.z)

    z0 = eave_h - 0.02
    zr = ridge_h
    uv_s = 0.18
    p_sw, p_se = wp(-hw, -hd, z0), wp(hw, -hd, z0)
    p_rw, p_re = wp(-ridge_x_half, 0.0, zr), wp(ridge_x_half, 0.0, zr)
    slope_len = math.hypot(hd, zr - z0)
    slope_tris = [
        (p_sw, p_se, p_re, (0, 0), (w * uv_s, 0), ((hw + ridge_x_half) * uv_s, slope_len * uv_s)),
        (p_sw, p_re, p_rw, (0, 0), ((hw + ridge_x_half) * uv_s, slope_len * uv_s), ((hw - ridge_x_half) * uv_s, slope_len * uv_s)),
    ]
    p_ne, p_nw = wp(hw, hd, z0), wp(-hw, hd, z0)
    slope_tris += [
        (p_ne, p_nw, p_rw, (0, 0), (w * uv_s, 0), ((hw + ridge_x_half) * uv_s, slope_len * uv_s)),
        (p_ne, p_rw, p_re, (0, 0), ((hw + ridge_x_half) * uv_s, slope_len * uv_s), ((hw - ridge_x_half) * uv_s, slope_len * uv_s)),
    ]
    if hipped:
        slope_tris += [
            (p_nw, p_sw, p_rw, (0, 0), (d * uv_s, 0), (hd * uv_s, slope_len * uv_s)),
            (p_se, p_ne, p_re, (0, 0), (d * uv_s, 0), (hd * uv_s, slope_len * uv_s)),
        ]
    else:
        gable_tris = [
            (p_nw, p_sw, p_rw, (0, 0), (d * 0.25, 0), (hd * 0.25, (zr - z0) * 0.25)),
            (p_se, p_ne, p_re, (0, 0), (d * 0.25, 0), (hd * 0.25, (zr - z0) * 0.25)),
        ]
        builder.add_prism_tris(gable_tris, trim_mat)

    builder.add_prism_tris(slope_tris, roof_mat)

    rc = org + rot_m @ Vector((0.0, 0.0, zr + 0.06))
    builder.add_box(rc.x, rc.y, rc.z, ridge_x_half * 2.0 + 0.3, 0.44, 0.24, trim_mat, rot_z=rot_z)

    if dormer_count > 0:
        l_mat = louver_mat if louver_mat is not None else roof_mat
        span = width - 12.0
        step = span / max(1, dormer_count)
        start_x = -0.5 * (dormer_count - 1) * step
        for y_sign in (-1.0, 1.0):
            for i in range(dormer_count):
                dx = start_x + i * step
                dy = y_sign * (depth * 0.26)
                dz = eave_h + (zr - eave_h) * 0.36
                dc = org + rot_m @ Vector((dx, dy, dz))
                builder.add_box(dc.x, dc.y, dc.z + 0.55, 2.5, 2.2, 1.35, trim_mat, rot_z=rot_z)
                fpos = org + rot_m @ Vector((dx, dy + y_sign * 1.12, dz + 0.58))
                builder.add_box(fpos.x, fpos.y, fpos.z, 1.95, 0.14, 0.92, l_mat, rot_z=rot_z)
                for xs in (-1.0, 1.0):
                    rc_pos = org + rot_m @ Vector((dx + xs * 0.72, dy + y_sign * 0.15, dz + 1.52))
                    tilt = rot_m @ Euler((0.0, xs * 0.52, 0.0), 'XYZ').to_matrix()
                    eul = tilt.to_euler('XYZ')
                    builder.add_box(rc_pos.x, rc_pos.y, rc_pos.z, 1.65, 2.65, 0.18, roof_mat,
                                    rot_x=eul.x, rot_y=eul.y, rot_z=eul.z)


def add_exterior_staircase(
    builder,
    top_x,
    top_y,
    top_z,
    bottom_z,
    dir_angle_rad,
    width,
    run_len,
    steps,
    step_mat,
    rail_mat,
    cheek_mat=None,
    side_cheeks=True,
    open_carriage=False,
):
    """
    Builds a stepped concrete exterior staircase descending along `dir_angle_rad`.
    When `open_carriage=True`, builds an open sloped stringer ramp + support column
    matching the Report Hall double exterior staircases in IMG_5971!
    """
    dx = math.cos(dir_angle_rad)
    dy = math.sin(dir_angle_rad)
    perp_x = -dy
    perp_y = dx
    rise = (top_z - bottom_z) / steps
    tread = run_len / steps
    pitch = math.atan2(top_z - bottom_z, run_len)
    slope_len = math.hypot(run_len, top_z - bottom_z)

    mid_x = top_x + dx * (run_len * 0.5)
    mid_y = top_y + dy * (run_len * 0.5)
    mid_z = 0.5 * (top_z + bottom_z)

    if open_carriage:
        # Sloped structural soffit carriage beam + open underside support column
        builder.add_box(mid_x, mid_y, mid_z - 0.18, slope_len + 0.3, width, 0.42,
                        step_mat, rot_y=pitch, rot_z=dir_angle_rad, uv_scale=0.35)
        for s in range(steps):
            frac = (s + 0.5) / steps
            cx = top_x + dx * (frac * run_len)
            cy = top_y + dy * (frac * run_len)
            sz = top_z - s * rise
            builder.add_box(cx, cy, sz - rise * 0.5, tread + 0.06, width - 0.04, rise + 0.14,
                            step_mat, rot_z=dir_angle_rad, uv_scale=0.35)
        sup_x = top_x + dx * (run_len * 0.72)
        sup_y = top_y + dy * (run_len * 0.72)
        sup_h = bottom_z + (top_z - bottom_z) * 0.28 - 0.2
        if sup_h > 0.25:
            builder.add_box(sup_x, sup_y, bottom_z + sup_h * 0.5, 0.55, 0.55, sup_h, step_mat)
    else:
        for s in range(steps):
            frac = (s + 0.5) / steps
            cx = top_x + dx * (frac * run_len)
            cy = top_y + dy * (frac * run_len)
            sz = top_z - s * rise
            h_blk = sz - bottom_z
            builder.add_box(cx, cy, bottom_z + h_blk * 0.5, tread + 0.08, width, h_blk,
                            step_mat, rot_z=dir_angle_rad, uv_scale=0.35)

    cmat = cheek_mat if cheek_mat is not None else step_mat
    for side in (-1.0, 1.0):
        off = side * (width * 0.5 + 0.18)
        sx = mid_x + perp_x * off
        sy = mid_y + perp_y * off
        if side_cheeks:
            builder.add_box(sx, sy, mid_z + 0.15, slope_len + 0.4, 0.34, 1.35,
                            cmat, rot_y=pitch, rot_z=dir_angle_rad, uv_scale=0.35)
        rail_z = mid_z + 1.05
        builder.add_box(sx, sy, rail_z, slope_len + 0.2, 0.07, 0.07,
                        rail_mat, rot_y=pitch, rot_z=dir_angle_rad)
        n_posts = max(3, steps // 2 + 1) if open_carriage else max(3, steps // 3 + 1)
        for p in range(n_posts):
            pf = p / (n_posts - 1)
            px = top_x + dx * (pf * run_len) + perp_x * off
            py = top_y + dy * (pf * run_len) + perp_y * off
            pz_base = top_z - pf * (top_z - bottom_z)
            builder.add_cylinder(px, py, pz_base + 0.52, 0.025, 0.025, 1.05, 6, rail_mat)


def add_geodesic_dome(builder, cx, cy, base_z, radius, panel_mat, strut_mat, subdivisions=2):
    """Builds a faceted metallic silver geodesic observatory dome with 3D exterior strut ribs."""
    # Temporary bmesh to generate subdivided icosphere cleanly
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=radius)
    tmp.verts.ensure_lookup_table()
    tmp.faces.ensure_lookup_table()

    # Keep faces extending down to -0.35*radius (3/4 sphere sitting atop drum)
    z_cutoff = -0.32 * radius
    dome_center_z = base_z + 0.32 * radius
    kept_faces = [f for f in tmp.faces if f.calc_center_median().z >= z_cutoff]

    p_mid = builder.slot(panel_mat)
    s_mid = builder.slot(strut_mat)

    seen_edges = set()
    for f in kept_faces:
        vs = [builder.bm.verts.new((v.co.x + cx, v.co.y + cy, v.co.z + dome_center_z)) for v in f.verts]
        nf = builder.bm.faces.new(vs)
        nf.material_index = p_mid
        nf.smooth = False
        for loop in nf.loops:
            co = loop.vert.co
            loop[builder.uv_layer].uv = (co.x * 0.2, co.y * 0.2)

        for e in f.edges:
            v0, v1 = e.verts[0], e.verts[1]
            key = (min(v0.index, v1.index), max(v0.index, v1.index))
            if key in seen_edges:
                continue
            seen_edges.add(key)
            p0 = Vector((v0.co.x + cx, v0.co.y + cy, v0.co.z + dome_center_z))
            p1 = Vector((v1.co.x + cx, v1.co.y + cy, v1.co.z + dome_center_z))
            vec = p1 - p0
            elen = vec.length
            if elen < 0.05:
                continue
            mid_p = 0.5 * (p0 + p1) + (0.5 * (v0.co + v1.co)).normalized() * 0.04
            quat = vec.normalized().to_track_quat('X', 'Z')
            eul = quat.to_euler('XYZ')
            builder.add_box(mid_p.x, mid_p.y, mid_p.z, elen, 0.075, 0.075, strut_mat,
                            rot_x=eul.x, rot_y=eul.y, rot_z=eul.z)

    tmp.free()


def add_chinese_pavilion(builder, cx, cy, base_z, style, M):
    """
    Builds either:
      - style='island_4col': Authentic 4-pillar tapered sandy-tan square pavilion
        with dark timber eaves & dark blue-grey ribbed pyramidal roof (IMG_5973 / lv_0).
      - style='hilltop_hex': Hexagonal 6-pillar scenic hilltop pavilion on stepped granite base
        with curved wooden bench seating (美人靠), perimeter railings, rafters & hexagonal tiled roof.
    """
    if style == 'island_4col':
        # Raised stone base platform
        builder.add_box(cx, cy, base_z + 0.24, 6.8, 6.8, 0.48, M['granite_light'], uv_scale=0.35)
        # 4 pedestals + tapered square sandy pillars (matching lv_0 00:06 & IMG_5973)
        for px in (-2.3, 2.3):
            for py in (-2.3, 2.3):
                builder.add_box(cx + px, cy + py, base_z + 0.72, 1.12, 1.12, 0.52, M['granite_curb'], uv_scale=0.4)
                builder.add_cylinder(cx + px, cy + py, base_z + 2.55, 0.68, 0.44, 3.15, 4,
                                     M['pavilion_pillar_tan'], rot_z=math.pi * 0.25)
        # Dark fascia beams + interior exposed ceiling rafters
        z_beam = base_z + 4.35
        builder.add_box(cx, cy, z_beam, 6.2, 6.2, 0.52, M['wood_dark'])
        for r_off in (-1.8, -0.9, 0.0, 0.9, 1.8):
            builder.add_box(cx + r_off, cy, z_beam - 0.16, 0.14, 5.8, 0.18, M['wood_warm'])
            builder.add_box(cx, cy + r_off, z_beam - 0.16, 5.8, 0.14, 0.18, M['wood_warm'])
        # Flared eave plate + 4-sided pyramidal tiled roof + corner hip ridges & finial
        builder.add_box(cx, cy, z_beam + 0.34, 7.6, 7.6, 0.24, M['wood_dark'])
        builder.add_cylinder(cx, cy, z_beam + 1.58, 5.8, 0.18, 2.35, 4, M['roof_pavilion_tile'],
                             rot_z=math.pi * 0.25, uv_scale=0.45)
        for ang_deg in (45, 135, 225, 315):
            a = math.radians(ang_deg)
            rx = cx + math.cos(a) * 2.85
            ry = cy + math.sin(a) * 2.85
            builder.add_box(rx, ry, z_beam + 1.62, 6.0, 0.18, 0.20, M['granite_light'],
                            rot_y=0.385, rot_z=a)
        builder.add_cylinder(cx, cy, z_beam + 2.95, 0.28, 0.06, 0.55, 10, M['granite_light'])

    elif style == 'hilltop_hex':
        # Stepped hexagonal granite podium
        builder.add_cylinder(cx, cy, base_z + 0.25, 5.6, 5.4, 0.50, 6, M['granite_curb'], uv_scale=0.3)
        builder.add_cylinder(cx, cy, base_z + 0.65, 4.9, 4.8, 0.34, 6, M['granite_light'], uv_scale=0.35)
        z_floor = base_z + 0.82
        R_col = 3.55
        cols = []
        for i in range(6):
            a = i * math.pi / 3.0 + math.pi / 6.0
            px = cx + math.cos(a) * R_col
            py = cy + math.sin(a) * R_col
            cols.append((px, py, a))
            builder.add_cylinder(px, py, z_floor + 0.18, 0.36, 0.32, 0.36, 12, M['granite_light'])
            builder.add_cylinder(px, py, z_floor + 2.08, 0.22, 0.19, 3.45, 14, M['pavilion_pillar_redwood'])

        # Perimeter beam ring, wooden backrest benches (美人靠) on 4 closed bays, open on North-West & South-East entry bays
        for i in range(6):
            x0, y0, _ = cols[i]
            x1, y1, _ = cols[(i + 1) % 6]
            mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            ang = math.atan2(y1 - y0, x1 - x0)
            seg_len = math.hypot(x1 - x0, y1 - y0)
            # Upper lintel beam
            builder.add_box(mx, my, z_floor + 3.65, seg_len + 0.1, 0.28, 0.42, M['wood_dark'], rot_z=ang)
            if i not in (1, 4):
                # Wooden perimeter bench + backrest railing
                builder.add_box(mx, my, z_floor + 0.46, seg_len - 0.35, 0.58, 0.12, M['wood_warm'], rot_z=ang)
                builder.add_box(mx, my, z_floor + 0.96, seg_len - 0.35, 0.10, 0.48, M['wood_warm'], rot_z=ang)

        # Tiered upturned hexagonal dark ceramic tile roof + white hip ribs + brass finial
        z_roof = z_floor + 3.92
        builder.add_cylinder(cx, cy, z_roof + 0.10, 4.95, 4.65, 0.26, 6, M['wood_dark'], rot_z=math.pi / 6.0)
        builder.add_cylinder(cx, cy, z_roof + 0.95, 5.25, 2.35, 1.45, 6, M['roof_pavilion_tile'],
                             rot_z=math.pi / 6.0, uv_scale=0.45)
        builder.add_cylinder(cx, cy, z_roof + 2.30, 2.45, 0.22, 1.35, 6, M['roof_pavilion_tile'],
                             rot_z=math.pi / 6.0, uv_scale=0.45)
        for i in range(6):
            a = i * math.pi / 3.0 + math.pi / 6.0
            rx = cx + math.cos(a) * 2.65
            ry = cy + math.sin(a) * 2.65
            builder.add_box(rx, ry, z_roof + 1.62, 5.6, 0.16, 0.18, M['granite_light'], rot_y=0.50, rot_z=a)
        builder.add_cylinder(cx, cy, z_roof + 3.25, 0.28, 0.05, 0.72, 14, M['brass_gold'])
