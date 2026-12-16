"""
Procedural Botanical Tree & Shrub Mesh Builder for 张北县第一中学 Summer 3D Model.

Replaces icosphere blobs with multi-level 3D curved branching skeletons, flared roots
(for sloped terrain grounding), curved 3D alpha-clipped botanical sprig cards, per-leaf
tangent normal maps, and upward-biased radial custom split loop normals.

All prototypes remain pure mesh datablocks compatible with Blender Cycles, EEVEE,
glTF 2.0 (.glb), and FBX (.fbx) instancing.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector

# 2x2 Quadrant UV rectangles (inset 0.006 to eliminate mipmap bleed across seams).
# PIL y=0 (top) corresponds to Blender V=1.0; PIL y=H (bottom) corresponds to V=0.0.
QUADRANT_UVS = (
    (0.006, 0.506, 0.494, 0.994),  # Q0: PIL top-left
    (0.506, 0.506, 0.994, 0.994),  # Q1: PIL top-right
    (0.006, 0.006, 0.494, 0.494),  # Q2: PIL bottom-left
    (0.506, 0.006, 0.994, 0.494),  # Q3: PIL bottom-right
)


class TreeBMesh:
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

    def add_branch_tube(self, pts_radii, segments, mat, v_values=None, v_range=(0.0, 1.0), cap_tip=True):
        """
        Extrudes a smooth tapered branch tube along a 3D polyline using parallel transport
        so curved/arching limbs never twist or pinch.
        """
        if len(pts_radii) < 2:
            return
        mid = self.slot(mat)
        pts = [Vector(p) for p, _ in pts_radii]
        rads = [r for _, r in pts_radii]
        n_pts = len(pts)

        # Compute cumulative arc-length if explicit v_values aren't provided
        if v_values is None:
            arc = [0.0]
            for i in range(1, n_pts):
                arc.append(arc[-1] + (pts[i] - pts[i - 1]).length)
            total_len = max(1e-5, arc[-1])
            v0, v1 = v_range
            v_values = [v0 + (a / total_len) * (v1 - v0) for a in arc]

        # Build parallel-transport frames along polyline
        tangents = []
        for i in range(n_pts):
            if i == 0:
                t = pts[1] - pts[0]
            elif i == n_pts - 1:
                t = pts[-1] - pts[-2]
            else:
                t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
            if t.length < 1e-6:
                t = Vector((0.0, 0.0, 1.0))
            else:
                t.normalize()
            tangents.append(t)

        t0 = tangents[0]
        ref = Vector((1.0, 0.0, 0.0)) if abs(t0.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        n_vec = t0.cross(ref).normalized()
        b_vec = t0.cross(n_vec).normalized()

        rings = []
        for i in range(n_pts):
            if i > 0:
                q_rot = tangents[i - 1].rotation_difference(tangents[i])
                n_vec = (q_rot @ n_vec).normalized()
                b_vec = tangents[i].cross(n_vec).normalized()
            ring_verts = []
            c = pts[i]
            r = max(0.008, rads[i])
            for s in range(segments):
                ang = (s / segments) * math.tau
                offset = n_vec * (math.cos(ang) * r) + b_vec * (math.sin(ang) * r)
                ring_verts.append(self.bm.verts.new(c + offset))
            rings.append(ring_verts)

        for i in range(n_pts - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            va, vb = v_values[i], v_values[i + 1]
            for s in range(segments):
                s_next = (s + 1) % segments
                u0 = s / segments
                u1 = (s + 1) / segments
                f = self.bm.faces.new([r0[s], r0[s_next], r1[s_next], r1[s]])
                f.material_index = mid
                f.smooth = True
                for loop, uv in zip(f.loops, [(u0, va), (u1, va), (u1, vb), (u0, vb)]):
                    loop[self.uv_layer].uv = uv

        # Base cap (invisible underground/inside parent branch)
        f_bot = self.bm.faces.new(list(reversed(rings[0])))
        f_bot.material_index = mid
        for loop in f_bot.loops:
            loop[self.uv_layer].uv = (0.5, v_values[0])

        if cap_tip:
            f_top = self.bm.faces.new(rings[-1])
            f_top.material_index = mid
            for loop in f_top.loops:
                loop[self.uv_layer].uv = (0.5, v_values[-1])

    def add_curved_sprig_card(
        self,
        origin,
        forward,
        up_hint,
        width,
        length,
        mat,
        quad_idx=0,
        flip_u=False,
        arch_u=0.14,
        arch_v=0.16,
        hang_from_top=False,
        segs_u=2,
        segs_v=2,
    ):
        """
        Adds a gently cupped and arched 3D foliage sprig card (segs_u x segs_v quads)
        with guaranteed non-degenerate tangent axes and inset atlas UVs.
        """
        mid = self.slot(mat)
        org = Vector(origin)
        fwd = Vector(forward)
        if fwd.length < 1e-6:
            fwd = Vector((0.0, 0.0, 1.0))
        else:
            fwd.normalize()

        uh = Vector(up_hint)
        if uh.length < 1e-6:
            uh = Vector((0.0, 0.0, 1.0))
        else:
            uh.normalize()
        if abs(fwd.dot(uh)) > 0.94:
            uh = Vector((1.0, 0.0, 0.0)) if abs(fwd.x) < 0.80 else Vector((0.0, 1.0, 0.0))

        side = fwd.cross(uh).normalized()
        normal = side.cross(fwd).normalized()

        u0, v0, u1, v1 = QUADRANT_UVS[quad_idx]

        grid = []
        uv_grid = []
        for iv in range(segs_v + 1):
            fv = iv / segs_v
            row_v = []
            row_uv = []
            # Longitudinal arch/droop curve
            if hang_from_top:
                # Curtain curves slightly outward at top then hangs gracefully down
                bend = arch_v * length * math.sin(fv * math.pi * 0.85)
            else:
                bend = arch_v * length * (math.sin(fv * math.pi) - 0.25 * fv)

            for iu in range(segs_u + 1):
                fu = iu / segs_u
                uc = (fu - 0.5) * 2.0
                cup = -arch_u * width * (uc * uc)
                pos = (
                    org
                    + fwd * (fv * length)
                    + side * (uc * width * 0.5)
                    + normal * (bend + cup)
                )
                row_v.append(self.bm.verts.new(pos))

                uu = (u1 - fu * (u1 - u0)) if flip_u else (u0 + fu * (u1 - u0))
                vv = (v1 - fv * (v1 - v0)) if hang_from_top else (v0 + fv * (v1 - v0))
                row_uv.append((uu, vv))
            grid.append(row_v)
            uv_grid.append(row_uv)

        for iv in range(segs_v):
            for iu in range(segs_u):
                f = self.bm.faces.new([
                    grid[iv][iu],
                    grid[iv][iu + 1],
                    grid[iv + 1][iu + 1],
                    grid[iv + 1][iu],
                ])
                f.material_index = mid
                f.smooth = True
                uvs = [
                    uv_grid[iv][iu],
                    uv_grid[iv][iu + 1],
                    uv_grid[iv + 1][iu + 1],
                    uv_grid[iv + 1][iu],
                ]
                for loop, uv in zip(f.loops, uvs):
                    loop[self.uv_layer].uv = uv

    def finalize_tree_mesh(self, name, canopy_center, foliage_mat_names, radial_blend=0.70, up_bias=0.25):
        """
        Converts BMesh to a Mesh datablock with radial upward-biased custom split loop
        normals on foliage cards (for soft volumetric shading) while keeping smooth
        cylindrical normals on bark tubes.
        """
        self.bm.normal_update()
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.materials:
            mesh.materials.append(mat)

        if hasattr(mesh, 'use_auto_smooth'):
            mesh.use_auto_smooth = True
        if hasattr(mesh, 'calc_normals_split'):
            mesh.calc_normals_split()

        cc = Vector(canopy_center)
        loop_normals = [(0.0, 0.0, 1.0)] * len(mesh.loops)

        for poly in mesh.polygons:
            mat_name = (
                mesh.materials[poly.material_index].name
                if poly.material_index < len(mesh.materials)
                else ''
            )
            is_foliage = mat_name in foliage_mat_names
            pnorm = poly.normal.normalized() if poly.normal.length > 1e-6 else Vector((0.0, 0.0, 1.0))

            for li in poly.loop_indices:
                lp = mesh.loops[li]
                geom = lp.normal.normalized() if lp.normal.length > 1e-6 else pnorm
                if not is_foliage:
                    loop_normals[li] = (geom.x, geom.y, geom.z)
                else:
                    vco = mesh.vertices[lp.vertex_index].co
                    diff = vco - cc
                    r = max(0.3, diff.length)
                    rad = (diff + Vector((0.0, 0.0, up_bias * r))).normalized()
                    if geom.dot(rad) < 0.0:
                        geom = -geom
                    blended = (rad * radial_blend + geom * (1.0 - radial_blend)).normalized()
                    loop_normals[li] = (blended.x, blended.y, blended.z)

        mesh.normals_split_custom_set(loop_normals)
        return mesh


def _perp_axes(vec):
    v = vec.normalized() if vec.length > 1e-6 else Vector((0.0, 0.0, 1.0))
    ref = Vector((1.0, 0.0, 0.0)) if abs(v.x) < 0.85 else Vector((0.0, 1.0, 0.0))
    u = v.cross(ref).normalized()
    w = v.cross(u).normalized()
    return v, u, w


def _add_sprig_tuft(
    tb,
    anchor,
    out_dir,
    mat,
    rng,
    count=3,
    width_range=(1.15, 1.55),
    length_range=(1.25, 1.70),
    quad_choices=(0, 1, 3),
    arch_u=0.14,
    arch_v=0.16,
    up_tilt=0.22,
):
    """Places a multi-angled 3D rosette tuft of curved botanical cards at a shoot node."""
    base_dir = Vector(out_dir)
    if base_dir.length < 1e-6:
        base_dir = Vector((0.0, 0.0, 1.0))
    else:
        base_dir.normalize()
    _, u_ax, w_ax = _perp_axes(base_dir)
    base_phase = rng.uniform(0.0, math.tau)

    for k in range(count):
        ang = base_phase + (k / max(1, count)) * math.tau + rng.uniform(-0.32, 0.32)
        radial_perp = u_ax * math.cos(ang) + w_ax * math.sin(ang)
        fwd = (base_dir + radial_perp * rng.uniform(0.32, 0.62) + Vector((0.0, 0.0, up_tilt))).normalized()
        up_h = (radial_perp * 0.55 + Vector((0.0, 0.0, 0.85))).normalized()
        # Rotate up_hint slightly around fwd for natural 3D roll
        roll = rng.uniform(-0.7, 0.7)
        up_rot = (up_h * math.cos(roll) + fwd.cross(up_h) * math.sin(roll)).normalized()
        w = rng.uniform(*width_range)
        l = rng.uniform(*length_range)
        qi = rng.choice(quad_choices)
        offset = radial_perp * rng.uniform(0.04, 0.16)
        tb.add_curved_sprig_card(
            Vector(anchor) + offset,
            fwd,
            up_rot,
            w,
            l,
            mat,
            quad_idx=qi,
            flip_u=(rng.random() < 0.5),
            arch_u=arch_u,
            arch_v=arch_v,
        )


def build_poplar_mesh(M, variant=0):
    """
    Northern Campus Poplar (白粉杨 / 杨树, 10.8-12.6 m):
      - Flared root to z=-0.45 m + lime-whitewashed lower trunk (z=0..1.55 m -> V=0.03..0.28)
      - Gently undulating upper leader to 10.0-11.2 m
      - 9-11 ascending primary limbs (30-48 deg) + secondary shoots forming upright ovoid crown
      - ~130-150 curved poplar sprig cards (darker core Q2, mid/outer sunlit Q0/Q1/Q3)
    """
    rng = random.Random(4100 + variant * 73)
    tb = TreeBMesh()

    total_h = [11.6, 12.4, 10.9][variant % 3]
    lean_x = rng.uniform(-0.22, 0.22)
    lean_y = rng.uniform(-0.22, 0.22)

    # Lower whitewashed trunk up to z = 6.2 m (V=0.0 at z=-0.45, V=0.03 at z=0, V=0.28 at z=1.55, V=1.0 at z=6.2)
    trunk_pts = [
        (Vector((0.0, 0.0, -0.45)), 0.31, 0.0),
        (Vector((0.0, 0.0, 0.00)), 0.24, 0.03),
        (Vector((lean_x * 0.12, lean_y * 0.12, 0.78)), 0.22, 0.155),
        (Vector((lean_x * 0.25, lean_y * 0.25, 1.55)), 0.20, 0.28),
        (Vector((lean_x * 0.45, lean_y * 0.40, 3.00)), 0.17, 0.52),
        (Vector((lean_x * 0.65, lean_y * 0.55, 4.60)), 0.145, 0.76),
        (Vector((lean_x * 0.80, lean_y * 0.70, 6.20)), 0.115, 1.00),
    ]
    tb.add_branch_tube(
        [(p, r) for p, r, _ in trunk_pts],
        segments=10,
        mat=M['bark_whitewash'],
        v_values=[v for _, _, v in trunk_pts],
        cap_tip=False,
    )

    # Upper dark central leader from z=6.15 to ~total_h - 1.3 m
    leader_top_z = total_h - 1.35
    leader_pts = [
        (Vector((lean_x * 0.80, lean_y * 0.70, 6.15)), 0.115),
        (Vector((lean_x * 0.90 + rng.uniform(-0.14, 0.14), lean_y * 0.80 + rng.uniform(-0.14, 0.14), 7.6)), 0.085),
        (Vector((lean_x * 0.85 + rng.uniform(-0.16, 0.16), lean_y * 0.85 + rng.uniform(-0.16, 0.16), 9.0)), 0.055),
        (Vector((lean_x * 0.75 + rng.uniform(-0.12, 0.12), lean_y * 0.75 + rng.uniform(-0.12, 0.12), leader_top_z)), 0.028),
    ]
    tb.add_branch_tube(leader_pts, segments=7, mat=M['bark_plain'], cap_tip=True)

    def trunk_center_at(z):
        if z <= 6.2:
            t = max(0.0, min(1.0, z / 6.2))
            return Vector((lean_x * 0.80 * t, lean_y * 0.70 * t, z))
        t = max(0.0, min(1.0, (z - 6.2) / max(0.5, leader_top_z - 6.2)))
        return leader_pts[0][0].lerp(leader_pts[-1][0], t)

    fol_mat = M['foliage_poplar_card']
    n_limbs = [10, 11, 9][variant % 3]
    az0 = rng.uniform(0.0, math.tau)
    golden_ang = 2.39996323  # ~137.5 deg spiral phyllotaxis

    for li in range(n_limbs):
        frac = li / max(1, n_limbs - 1)
        bz = 3.55 + frac * (leader_top_z - 4.35)
        b_org = trunk_center_at(bz)
        az = az0 + li * golden_ang + rng.uniform(-0.22, 0.22)
        # Ascending angle from vertical (broader at lower/mid crown, tighter near top)
        polar = math.radians(rng.uniform(34, 48) * (1.0 - 0.35 * frac))
        limb_len = rng.uniform(2.3, 3.4) * (1.05 - 0.38 * frac)
        dir_vec = Vector((
            math.sin(polar) * math.cos(az),
            math.sin(polar) * math.sin(az),
            math.cos(polar),
        )).normalized()
        mid_pt = b_org + dir_vec * (limb_len * 0.52) + Vector((0.0, 0.0, 0.22))
        tip_pt = b_org + dir_vec * limb_len + Vector((0.0, 0.0, 0.38))
        r_base = 0.078 * (1.0 - 0.45 * frac)
        tb.add_branch_tube([(b_org, r_base), (mid_pt, r_base * 0.62), (tip_pt, 0.020)],
                           segments=6, mat=M['bark_plain'])

        # Inner shaded foliage core tuft along mid limb
        _add_sprig_tuft(
            tb, mid_pt, dir_vec, fol_mat, rng,
            count=3, width_range=(1.25, 1.62), length_range=(1.30, 1.68),
            quad_choices=(2, 0), arch_u=0.14, arch_v=0.14, up_tilt=0.18,
        )

        # 2-3 curved secondary branches fanning off primary limb
        n_sec = 3 if frac < 0.70 else 2
        for si in range(n_sec):
            s_t = 0.42 + si * (0.45 / max(1, n_sec - 1))
            s_org = b_org.lerp(mid_pt, s_t * 1.4) if s_t < 0.6 else mid_pt.lerp(tip_pt, (s_t - 0.5) * 1.6)
            s_az = az + (si - (n_sec - 1) * 0.5) * 0.72 + rng.uniform(-0.18, 0.18)
            s_polar = polar + rng.uniform(-0.15, 0.24)
            s_dir = Vector((
                math.sin(s_polar) * math.cos(s_az),
                math.sin(s_polar) * math.sin(s_az),
                math.cos(s_polar),
            )).normalized()
            s_len = rng.uniform(1.05, 1.65) * (1.0 - 0.25 * frac)
            s_tip = s_org + s_dir * s_len + Vector((0.0, 0.0, 0.18))
            tb.add_branch_tube([(s_org, 0.032), (s_tip, 0.014)], segments=5, mat=M['bark_plain'])

            _add_sprig_tuft(
                tb, s_tip, s_dir, fol_mat, rng,
                count=3, width_range=(1.32, 1.80), length_range=(1.38, 1.86),
                quad_choices=(0, 1, 3), arch_u=0.15, arch_v=0.16, up_tilt=0.25,
            )

        # Terminal primary limb sprig tuft
        _add_sprig_tuft(
            tb, tip_pt, dir_vec, fol_mat, rng,
            count=3, width_range=(1.34, 1.82), length_range=(1.40, 1.88),
            quad_choices=(0, 1, 3), arch_u=0.15, arch_v=0.16, up_tilt=0.30,
        )

    # Crown apex leader tufts finishing ovoid columnar silhouette
    for apex_off in (Vector((0, 0, -0.4)), Vector((0.25, -0.15, 0.1)), Vector((-0.2, 0.2, 0.25))):
        _add_sprig_tuft(
            tb, leader_pts[-1][0] + apex_off, Vector((0.0, 0.0, 1.0)), fol_mat, rng,
            count=4, width_range=(1.22, 1.65), length_range=(1.30, 1.72),
            quad_choices=(1, 3, 0), arch_u=0.14, arch_v=0.15, up_tilt=0.55,
        )

    canopy_center = Vector((lean_x * 0.75, lean_y * 0.75, 4.4 + (total_h - 4.4) * 0.48))
    return tb.finalize_tree_mesh(
        f'Mesh_Poplar_v{variant}',
        canopy_center,
        {fol_mat.name},
        radial_blend=0.76,
        up_bias=0.35,
    )


def build_willow_mesh(M, variant=0):
    """
    Lakeside Weeping Willow (垂柳, 7.4-8.4 m tall, 7.5-8.8 m broad weeping spread):
      - Thick leaning fissured trunk (z=-0.45..3.0 m) + 6-8 wide arching limbs
      - Upper dome clothed in curved Q2/Q3 crown shoots
      - Cascading paired V-angled hanging ribbon curtains (Q0/Q1, hang_from_top=True)
        terminating safely at z >= 0.75 m above water/ground
    """
    rng = random.Random(4200 + variant * 89)
    tb = TreeBMesh()

    lean_x = rng.uniform(-0.40, 0.40)
    lean_y = rng.uniform(-0.35, 0.35)
    fork_z = 2.85 + variant * 0.22

    trunk_pts = [
        (Vector((0.0, 0.0, -0.45)), 0.38),
        (Vector((0.0, 0.0, 0.05)), 0.30),
        (Vector((lean_x * 0.35, lean_y * 0.35, 1.25)), 0.27),
        (Vector((lean_x * 0.75, lean_y * 0.75, 2.20)), 0.24),
        (Vector((lean_x, lean_y, fork_z)), 0.21),
    ]
    tb.add_branch_tube(trunk_pts, segments=10, mat=M['bark_plain'], v_range=(0.0, 1.0))

    fol_mat = M['foliage_willow_card']
    n_limbs = 7 if variant == 0 else 8
    az0 = rng.uniform(0.0, math.tau)
    crown_top_pts = []

    for li in range(n_limbs):
        az = az0 + (li / n_limbs) * math.tau + rng.uniform(-0.20, 0.20)
        ca, sa = math.cos(az), math.sin(az)
        rad_xy = Vector((ca, sa, 0.0))
        b0 = Vector((lean_x, lean_y, fork_z - 0.15))
        r_reach = rng.uniform(2.8, 3.8)
        apex_h = rng.uniform(2.3, 3.2)
        b1 = b0 + rad_xy * (r_reach * 0.42) + Vector((0.0, 0.0, apex_h * 0.68))
        b2 = b0 + rad_xy * (r_reach * 0.80) + Vector((0.0, 0.0, apex_h))
        b3 = b0 + rad_xy * r_reach + Vector((0.0, 0.0, apex_h * 0.74))
        tb.add_branch_tube([(b0, 0.14), (b1, 0.10), (b2, 0.068), (b3, 0.032)],
                           segments=7, mat=M['bark_plain'])
        crown_top_pts.extend([(b2, rad_xy), (b3, rad_xy)])

        # Upper dome arching shoot tufts (Q2, Q3)
        _add_sprig_tuft(
            tb, b2, (rad_xy * 0.7 + Vector((0, 0, 0.7))).normalized(), fol_mat, rng,
            count=3, width_range=(1.35, 1.80), length_range=(1.35, 1.85),
            quad_choices=(2, 3), arch_u=0.16, arch_v=0.18, up_tilt=0.30,
        )
        _add_sprig_tuft(
            tb, b3, (rad_xy * 0.88 + Vector((0, 0, 0.25))).normalized(), fol_mat, rng,
            count=3, width_range=(1.25, 1.70), length_range=(1.30, 1.75),
            quad_choices=(2, 3), arch_u=0.16, arch_v=0.20, up_tilt=0.10,
        )

        # 2-3 secondary outer drooping boughs per primary limb
        for si in (-1, 0, 1):
            s_az = az + si * 0.42 + rng.uniform(-0.10, 0.10)
            s_rad = Vector((math.cos(s_az), math.sin(s_az), 0.0))
            s_org = b1.lerp(b2, 0.55 if si != 0 else 0.90)
            s_mid = s_org + s_rad * rng.uniform(0.9, 1.35) + Vector((0.0, 0.0, rng.uniform(0.15, 0.45)))
            s_tip = s_mid + s_rad * rng.uniform(0.6, 1.0) + Vector((0.0, 0.0, -rng.uniform(0.45, 0.85)))
            tb.add_branch_tube([(s_org, 0.055), (s_mid, 0.034), (s_tip, 0.016)],
                               segments=5, mat=M['bark_plain'])

            # Upper shoot cluster covering secondary arch
            _add_sprig_tuft(
                tb, s_mid, (s_rad * 0.8 + Vector((0, 0, 0.45))).normalized(), fol_mat, rng,
                count=2, width_range=(1.20, 1.65), length_range=(1.25, 1.70),
                quad_choices=(2, 3), arch_u=0.15, arch_v=0.18, up_tilt=0.18,
            )

            # Paired V-angled hanging weeping curtains along s_mid and s_tip (Q0, Q1)
            for hang_pt, r_out in ((s_mid, s_rad), (s_tip, s_rad)):
                max_len = max(1.6, hang_pt.z - 0.82)
                c_len = min(max_len, rng.uniform(2.5, 3.85))
                c_wid = rng.uniform(0.95, 1.32)
                fwd_hang = (Vector((0.0, 0.0, -1.0)) + r_out * rng.uniform(0.05, 0.14)).normalized()
                tang = Vector((-r_out.y, r_out.x, 0.0))
                for v_sign in (-1.0, 1.0):
                    # Angled +/- 35 deg around vertical so curtain reads lush from all azimuths
                    up_h = (r_out * 0.82 + tang * (v_sign * 0.57)).normalized()
                    tb.add_curved_sprig_card(
                        hang_pt + r_out * rng.uniform(-0.12, 0.18),
                        fwd_hang,
                        up_h,
                        c_wid,
                        c_len,
                        fol_mat,
                        quad_idx=rng.choice((0, 1)),
                        flip_u=(rng.random() < 0.5),
                        arch_u=0.14,
                        arch_v=0.12,
                        hang_from_top=True,
                        segs_u=2,
                        segs_v=3,
                    )

    # Central crown summit fill so aerial camera never sees an empty hole in the middle
    for ci in range(4):
        c_ang = ci * math.pi * 0.5 + rng.uniform(-0.3, 0.3)
        c_pos = Vector((lean_x + math.cos(c_ang) * 0.9, lean_y + math.sin(c_ang) * 0.9, fork_z + 2.65))
        _add_sprig_tuft(
            tb, c_pos, Vector((math.cos(c_ang) * 0.45, math.sin(c_ang) * 0.45, 0.90)).normalized(),
            fol_mat, rng, count=3, width_range=(1.40, 1.85), length_range=(1.40, 1.85),
            quad_choices=(2, 3), arch_u=0.18, arch_v=0.18, up_tilt=0.45,
        )

    canopy_center = Vector((lean_x, lean_y, fork_z + 1.35))
    return tb.finalize_tree_mesh(
        f'Mesh_Willow_v{variant}',
        canopy_center,
        {fol_mat.name},
        radial_blend=0.76,
        up_bias=0.32,
    )


def build_pine_mesh(M, variant=0):
    """
    Chinese Oil-Pine (油松 Pinus tabuliformis, 7.6-10.2 m):
      - Sinuous russet-plated bark_pine trunk (root z=-0.45 m)
      - 5-6 whorled horizontal-to-upturned-tip bough tiers + fanning lateral shoots
      - Stratified cloud-like needle pad cards (sub-horizontal + angled volume tufts)
    """
    rng = random.Random(4300 + variant * 97)
    tb = TreeBMesh()

    # Variant 0: broad flat-topped landscape pine; 1: tall hillside pine; 2: medium ornamental pine
    total_h = [8.4, 10.0, 7.6][variant % 3]
    spread_scale = [1.14, 0.95, 0.92][variant % 3]
    n_tiers = [5, 6, 5][variant % 3]

    # Sinuous pine trunk
    trunk_pts = []
    n_t = 7
    wx, wy = 0.0, 0.0
    for ti in range(n_t):
        if ti == 0:
            tz = -0.45
            rad = 0.30
        elif ti == 1:
            tz = 0.05
            rad = 0.23
        else:
            frac = (ti - 1) / (n_t - 2)
            tz = frac * (total_h - 0.85)
            wx += rng.uniform(-0.24, 0.24)
            wy += rng.uniform(-0.24, 0.24)
            rad = 0.22 * (1.0 - 0.78 * frac)
        trunk_pts.append((Vector((wx, wy, tz)), rad))
    tb.add_branch_tube(trunk_pts, segments=9, mat=M['bark_pine'], v_range=(0.0, 1.0))

    def trunk_at(z):
        for i in range(len(trunk_pts) - 1):
            p0, _ = trunk_pts[i]
            p1, _ = trunk_pts[i + 1]
            if p0.z <= z <= p1.z:
                t = (z - p0.z) / max(1e-5, p1.z - p0.z)
                return p0.lerp(p1, t)
        return trunk_pts[-1][0]

    fol_mat = M['foliage_pine_card']
    az_base = rng.uniform(0.0, math.tau)

    for ti in range(n_tiers):
        frac = ti / max(1, n_tiers - 1)
        tier_z = 2.35 + frac * (total_h - 3.25)
        n_boughs = 5 if ti < n_tiers - 1 else 4
        tier_az = az_base + ti * 0.68

        for bi in range(n_boughs):
            az = tier_az + (bi / n_boughs) * math.tau + rng.uniform(-0.24, 0.24)
            b_org = trunk_at(tier_z + rng.uniform(-0.28, 0.28))
            b_dir_xy = Vector((math.cos(az), math.sin(az), 0.0))
            b_len = rng.uniform(2.0, 3.0) * spread_scale * (1.05 - 0.42 * frac)
            mid_pt = b_org + b_dir_xy * (b_len * 0.55) + Vector((0.0, 0.0, rng.uniform(-0.14, 0.30)))
            tip_pt = b_org + b_dir_xy * b_len + Vector((0.0, 0.0, rng.uniform(0.24, 0.65)))
            r_b = 0.085 * (1.0 - 0.45 * frac)
            tb.add_branch_tube([(b_org, r_b), (mid_pt, r_b * 0.62), (tip_pt, 0.022)],
                               segments=6, mat=M['bark_pine'])

            # Fanning lateral secondary boughs
            for side in (-1.0, 1.0):
                s_org = b_org.lerp(mid_pt, rng.uniform(0.55, 0.90))
                s_az = az + side * rng.uniform(0.45, 0.72)
                s_dir = Vector((math.cos(s_az), math.sin(s_az), 0.0))
                s_len = rng.uniform(1.0, 1.55) * spread_scale * (1.0 - 0.30 * frac)
                s_tip = s_org + s_dir * s_len + Vector((0.0, 0.0, rng.uniform(0.14, 0.46)))
                tb.add_branch_tube([(s_org, 0.036), (s_tip, 0.015)], segments=5, mat=M['bark_pine'])

                _add_pine_pad(tb, s_tip, s_dir, fol_mat, rng, scale=1.02 - 0.20 * frac)

            _add_pine_pad(tb, mid_pt, b_dir_xy, fol_mat, rng, scale=0.94 * (1.0 - 0.18 * frac))
            _add_pine_pad(tb, tip_pt, b_dir_xy, fol_mat, rng, scale=1.14 * (1.0 - 0.20 * frac))

    # Flat-topped umbrella apex crown pad
    top_pt = trunk_pts[-1][0]
    for ai in range(4):
        a = ai * math.pi * 0.5 + rng.uniform(-0.25, 0.25)
        a_dir = Vector((math.cos(a), math.sin(a), 0.18)).normalized()
        _add_pine_pad(tb, top_pt + a_dir * 0.45 + Vector((0, 0, 0.18)), a_dir, fol_mat, rng, scale=0.98)

    canopy_center = Vector((0.0, 0.0, 2.5 + (total_h - 2.5) * 0.52))
    return tb.finalize_tree_mesh(
        f'Mesh_Pine_v{variant}',
        canopy_center,
        {fol_mat.name},
        radial_blend=0.78,
        up_bias=0.40,
    )


def _add_pine_pad(tb, anchor, out_xy, mat, rng, scale=1.0):
    """Builds a layered fluffy 3D conifer needle cloud pad."""
    dir_xy = Vector((out_xy.x, out_xy.y, 0.0))
    if dir_xy.length < 1e-6:
        dir_xy = Vector((1.0, 0.0, 0.0))
    else:
        dir_xy.normalize()
    tang = Vector((-dir_xy.y, dir_xy.x, 0.0))
    w_pad = rng.uniform(1.30, 1.90) * scale
    l_pad = rng.uniform(1.20, 1.75) * scale

    # Primary domed sub-horizontal needle pad
    fwd_main = (dir_xy * 0.90 + Vector((0.0, 0.0, rng.uniform(0.18, 0.44)))).normalized()
    tb.add_curved_sprig_card(
        anchor - dir_xy * 0.25,
        fwd_main,
        Vector((0.0, 0.0, 1.0)),
        w_pad,
        l_pad,
        mat,
        quad_idx=rng.randint(0, 3),
        flip_u=(rng.random() < 0.5),
        arch_u=0.22,
        arch_v=0.24,
    )
    # Cross-angled volume pads (+/- 38 deg roll & varied vertical pitch) so pine clouds never look like flat bars
    for s in (-1.0, 1.0):
        fwd_s = (dir_xy * 0.78 + tang * (s * 0.36) + Vector((0.0, 0.0, rng.uniform(-0.18, 0.52)))).normalized()
        up_s = (Vector((0.0, 0.0, 0.76)) + tang * (s * 0.62)).normalized()
        tb.add_curved_sprig_card(
            anchor - dir_xy * 0.14 + tang * (s * 0.12),
            fwd_s,
            up_s,
            w_pad * 0.88,
            l_pad * 0.90,
            mat,
            quad_idx=rng.randint(0, 3),
            flip_u=(rng.random() < 0.5),
            arch_u=0.20,
            arch_v=0.22,
        )


def build_shrub_mesh(M, mat_key='foliage_shrub_card', variant=0):
    """
    Ornamental Garden Shrub (1.4-2.1 m diameter, 0.95-1.35 m height):
      - 6-9 slender dark woody stems radiating from z=-0.25 m
      - ~40-48 radiating curved leafy sprig cards across Q0-Q3
    """
    rng = random.Random(4400 + variant * 61 + (17 if 'yshrub' in mat_key else 0))
    tb = TreeBMesh()
    fol_mat = M[mat_key]

    n_stems = 7 + variant * 2
    diam_sc = 1.0 + variant * 0.14
    az0 = rng.uniform(0.0, math.tau)

    for si in range(n_stems):
        az = az0 + (si / n_stems) * math.tau + rng.uniform(-0.22, 0.22)
        polar = math.radians(rng.uniform(22, 58))
        s_dir = Vector((
            math.sin(polar) * math.cos(az),
            math.sin(polar) * math.sin(az),
            math.cos(polar),
        )).normalized()
        s_len = rng.uniform(0.60, 0.88) * diam_sc
        p0 = Vector((0.0, 0.0, -0.25))
        p1 = Vector((math.cos(az) * 0.10, math.sin(az) * 0.10, 0.12))
        p2 = p1 + s_dir * s_len
        tb.add_branch_tube([(p0, 0.036), (p1, 0.026), (p2, 0.012)], segments=5, mat=M['bark_plain'])

        # 4-5 radiating leafy sprig cards per woody stem
        _add_sprig_tuft(
            tb, p1.lerp(p2, 0.45), s_dir, fol_mat, rng,
            count=2, width_range=(0.58 * diam_sc, 0.82 * diam_sc),
            length_range=(0.62 * diam_sc, 0.88 * diam_sc),
            quad_choices=(0, 1, 2, 3), arch_u=0.16, arch_v=0.18, up_tilt=0.25,
        )
        _add_sprig_tuft(
            tb, p2, s_dir, fol_mat, rng,
            count=3, width_range=(0.65 * diam_sc, 0.94 * diam_sc),
            length_range=(0.68 * diam_sc, 0.96 * diam_sc),
            quad_choices=(0, 1, 2, 3), arch_u=0.16, arch_v=0.20, up_tilt=0.28,
        )

    # Top central crown cards
    _add_sprig_tuft(
        tb, Vector((0.0, 0.0, 0.52 * diam_sc)), Vector((0.0, 0.0, 1.0)), fol_mat, rng,
        count=4, width_range=(0.68 * diam_sc, 0.92 * diam_sc),
        length_range=(0.68 * diam_sc, 0.92 * diam_sc),
        quad_choices=(0, 1, 2, 3), arch_u=0.18, arch_v=0.18, up_tilt=0.60,
    )

    canopy_center = Vector((0.0, 0.0, 0.50 * diam_sc))
    return tb.finalize_tree_mesh(
        f'Mesh_{mat_key}_v{variant}',
        canopy_center,
        {fol_mat.name},
        radial_blend=0.72,
        up_bias=0.35,
    )
