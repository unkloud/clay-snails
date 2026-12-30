"""Hollow, gift-holding clay Christmas stockings for Terry & Pedro.

The stockings are procedural Blender models built from the family craft photos:
a pink colourway with grumpy green gift-bringers (Pedro's) and a lime / blue
plaid colourway with smiley, star, butterfly and rhinestone beads (Terry's).
Both are real hollow shells -- a watertight, open-mouthed clay wall with a
rolled lip -- so small gifts can sit inside.  Decorations are pressed-on clay
appliques, glassy rhinestone beads and raised white "folded corner" patches.

Pure Blender Python (tested with Blender 5.2 LTS and 4.5 LTS, no numpy dependency).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

import clay_studio as cs
from clay_studio import (
    clamp, lerp, smoothstep, hex_lin, new_collection, mesh_object,
    add_surface_noise, make_clay_material, make_studio_material,
    build_cyclorama, setup_world, add_area_light, make_camera, look_at,
    _set_input,
)

TAU = 2.0 * math.pi


# ---------------------------------------------------------------------------
# Small 2-D helpers
# ---------------------------------------------------------------------------

def _profile(keys, t):
    """Smooth piecewise interpolation of [(t, value), ...]."""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    for k in range(len(keys) - 1):
        t0, v0 = keys[k]
        t1, v1 = keys[k + 1]
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            u = u * u * (3.0 - 2.0 * u)
            return lerp(v0, v1, u)
    return keys[-1][1]


def _smooth2d(points, per_seg=5):
    """Catmull-Rom through 2-D points, with duplicated ends."""
    pts = [Vector((p[0], p[1], 0.0)) for p in points]
    if len(pts) == 2:
        out = []
        for i in range(per_seg + 1):
            out.append(tuple(pts[0].lerp(pts[1], i / per_seg))[:2])
        return out
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for s in range(per_seg):
            t = s / per_seg
            t2 = t * t
            t3 = t2 * t
            q = 0.5 * ((2.0 * p1) + (-p0 + p2) * t +
                       (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                       (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
            out.append((q.x, q.y))
    out.append((pts[-1].x, pts[-1].y))
    return out


def _ellipse_pts(rx, ry, n=28, exp=2.3, rot=0.0, cx=0.0, cy=0.0):
    """Superellipse outline (exp > 2 is a little boxier / hand-cut)."""
    out = []
    cr, sr = math.cos(rot), math.sin(rot)
    for k in range(n):
        a = TAU * k / n
        c, s = math.cos(a), math.sin(a)
        x = rx * math.copysign(abs(c) ** (2.0 / exp), c)
        y = ry * math.copysign(abs(s) ** (2.0 / exp), s)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def _rot2(x, y, ang):
    c, s = math.cos(ang), math.sin(ang)
    return x * c - y * s, x * s + y * c


# ---------------------------------------------------------------------------
# The stocking shape: swept superellipse tube with an open mouth and inner cavity
# ---------------------------------------------------------------------------

# Centreline of the sock in the XZ plane, from the mouth down the leg, round a
# circular heel and out along the foot to the toe.  The toe points to +X.
_HW_KEYS = [
    (0.000, 0.500), (0.025, 0.472), (0.070, 0.455), (0.180, 0.452),
    (0.340, 0.460), (0.460, 0.475), (0.560, 0.478), (0.680, 0.458),
    (0.800, 0.450), (0.900, 0.445),
]
_HD_KEYS = [
    (0.000, 0.405), (0.030, 0.398), (0.080, 0.412), (0.200, 0.432),
    (0.360, 0.452), (0.480, 0.470), (0.580, 0.488), (0.700, 0.495),
    (0.820, 0.490), (0.900, 0.482),
]


class StockingShape:
    """Parametric hollow sock.  t=0 is the mouth, t=1 the toe tip.

    Cross-sections are superellipses: phi=0 is the front (towards -Y),
    phi=+pi/2 is +N (towards the toe on the leg, up on the foot).
    """

    def __init__(self, n_phi=96, n_out=190, n_in=170, wall=0.115,
                 toe_start=0.90, inner_end=0.965, inner_start=0.875,
                 cuff=False, cuff_t=0.070, cuff_bulge=0.042,
                 rib_amp=0.020, ribs=26,
                 lip_r=0.078, lip_h=0.078, lip_segs=9,
                 exp_out=2.25, exp_in=2.15):
        self.n_phi = n_phi
        self.n_out = n_out
        self.n_in = n_in
        self.wall = wall
        self.toe_start = toe_start
        self.inner_end = inner_end
        self.inner_start = inner_start
        self.cuff = cuff
        self.cuff_t = cuff_t
        self.cuff_bulge = cuff_bulge
        self.rib_amp = rib_amp
        self.ribs = ribs
        self.lip_r = lip_r
        self.lip_h = lip_h
        self.lip_segs = lip_segs
        self.exp_out = exp_out
        self.exp_in = exp_in
        self._build_path()
        self._bvh = None
        self._outer_data = None

    # -- centreline -----------------------------------------------------------
    def _controls(self):
        cx, cz, R = 0.88, 1.34, 0.88
        pts = [(-0.10, 3.58), (-0.085, 3.24), (-0.06, 2.82), (-0.03, 2.32),
               (-0.008, 1.82)]
        for deg in range(180, 271, 15):
            a = math.radians(deg)
            pts.append((cx + R * math.cos(a), cz + R * math.sin(a)))
        # foot: gentle lift towards the toe
        pts += [(1.20, 0.46), (1.54, 0.46), (1.86, 0.462), (2.12, 0.472),
                (2.32, 0.49), (2.47, 0.515)]
        return pts

    def _build_path(self):
        controls = self._controls()
        chain3 = cs._catmull_rom_chain([(x, 0.0, z) for x, z in controls], 20)
        raw = [(p.x, p.z) for p in chain3]
        cum = [0.0]
        for i in range(1, len(raw)):
            cum.append(cum[-1] + math.hypot(raw[i][0] - raw[i - 1][0],
                                            raw[i][1] - raw[i - 1][1]))
        self.length = cum[-1]
        n = 420
        P = []
        target = self.length * 0.999
        seg = 0
        for k in range(n):
            s = target * k / (n - 1)
            while seg < len(cum) - 2 and cum[seg + 1] < s:
                seg += 1
            u = (s - cum[seg]) / max(1e-9, cum[seg + 1] - cum[seg])
            x = lerp(raw[seg][0], raw[seg + 1][0], u)
            z = lerp(raw[seg][1], raw[seg + 1][1], u)
            P.append(Vector((x, 0.0, z)))
        T, N = [], []
        for k in range(n):
            a = P[min(k + 1, n - 1)]
            b = P[max(k - 1, 0)]
            t = (a - b).normalized()
            T.append(t)
            N.append(Vector((-t.z, 0.0, t.x)))
        self._P, self._T, self._N = P, T, N

    def frame(self, t):
        t = clamp(t, 0.0, 0.999)
        f = t * (len(self._P) - 1)
        i = int(f)
        i = min(i, len(self._P) - 2)
        u = f - i
        P = self._P[i].lerp(self._P[i + 1], u)
        T = self._T[i].lerp(self._T[i + 1], u).normalized()
        N = self._N[i].lerp(self._N[i + 1], u).normalized()
        return P, T, N

    # -- profiles -------------------------------------------------------------
    def _taper_out(self, t):
        if t <= self.toe_start:
            return 1.0
        u = (t - self.toe_start) / (1.0 - self.toe_start)
        return math.sqrt(max(0.0, 1.0 - u * u))

    def _taper_in(self, t):
        if t >= self.inner_end:
            return 0.0
        if t <= self.inner_start:
            return 1.0
        u = (t - self.inner_start) / (self.inner_end - self.inner_start)
        return math.sqrt(max(0.0, 1.0 - u * u))

    def _cuff_mask(self, t):
        if not self.cuff:
            return 0.0
        return 1.0 - smoothstep(self.cuff_t - 0.004, self.cuff_t + 0.004, t)

    def outer_dims(self, t):
        hw = _profile(_HW_KEYS, t)
        hd = _profile(_HD_KEYS, t)
        if self.cuff:
            m = self._cuff_mask(t)
            hw *= (1.0 + self.cuff_bulge * m)
            hd *= (1.0 + self.cuff_bulge * m)
        tp = self._taper_out(t)
        return max(0.003, hw * tp), max(0.003, hd * tp)

    def inner_dims(self, t):
        hw = _profile(_HW_KEYS, t) - self.wall
        hd = _profile(_HD_KEYS, t) - self.wall
        tp = self._taper_in(t)
        return max(0.002, hw * tp), max(0.002, hd * tp)

    def superellipse(self, phi, exp):
        s, c = math.sin(phi), math.cos(phi)
        a = math.copysign(abs(s) ** (2.0 / exp), s)
        b = math.copysign(abs(c) ** (2.0 / exp), c)
        return a, b

    # -- surface sampling -----------------------------------------------------
    def _raw_point(self, t, phi, inner=False):
        P, T, N = self.frame(t)
        if inner:
            hw, hd = self.inner_dims(t)
            exp = self.exp_in
        else:
            hw, hd = self.outer_dims(t)
            exp = self.exp_out
            if self.cuff:
                m = self._cuff_mask(t)
                if m > 0.0:
                    k = 1.0 + self.rib_amp * math.cos(self.ribs * phi) * m
                    hw *= k
                    hd *= k
        a, b = self.superellipse(phi, exp)
        return P + N * (hw * a) + Vector((0.0, -hd * b, 0.0))

    def _outer_point_raw(self, t, phi):
        return self._raw_point(t, phi, inner=False)

    def outer_point(self, t, phi, offset=0.0):
        p = self._outer_point_raw(t, phi)
        if offset == 0.0:
            return p
        return p + self.outer_normal(t, phi) * offset

    def outer_normal(self, t, phi):
        t0 = max(1e-4, t - 1.5e-3)
        t1 = min(0.998, t + 1.5e-3)
        pt = self._outer_point_raw(t1, phi) - self._outer_point_raw(t0, phi)
        pp = self._outer_point_raw(t, phi + 1.5e-3) - self._outer_point_raw(t, phi - 1.5e-3)
        n = pt.cross(pp)
        if n.length < 1e-12:
            n = self._outer_point_raw(t, phi) - self.frame(t)[0]
        n.normalize()
        P = self.frame(t)[0]
        if n.dot(self._outer_point_raw(t, phi) - P) < 0.0:
            n = -n
        return n

    def inner_point(self, t, phi):
        return self._raw_point(t, phi, inner=True)

    # -- outer-only BVH for front-facing applique projection ------------------
    def outer_arrays(self):
        if self._outer_data is not None:
            return self._outer_data
        n = self.n_phi
        ts = [(k / (self.n_out - 1)) * (1.0 - 1e-5) for k in range(self.n_out)]
        verts = []
        for t in ts:
            for j in range(n):
                phi = TAU * j / n
                verts.append(tuple(self._outer_point_raw(t, phi)))
        faces = []
        for i in range(self.n_out - 1):
            for j in range(n):
                jn = (j + 1) % n
                a = i * n + j
                b = (i + 1) * n + j
                faces.append((a, b, (i + 1) * n + jn, i * n + jn))
        tip = len(verts)
        pe = self.frame(1.0)[0]
        verts.append((pe.x, pe.y, pe.z))
        base = (self.n_out - 1) * n
        for j in range(n):
            faces.append((tip, base + j, base + (j + 1) % n))
        self._outer_data = (verts, faces)
        return self._outer_data

    def bvh(self):
        if self._bvh is None:
            verts, faces = self.outer_arrays()
            self._bvh = BVHTree.FromPolygons(verts, faces, all_triangles=False, epsilon=0.0)
        return self._bvh

    def front_hit(self, x, z):
        loc, nor, idx, dist = self.bvh().ray_cast(Vector((x, -30.0, z)),
                                                  Vector((0.0, 1.0, 0.0)), 60.0)
        if loc is None:
            raise ValueError('front_hit missed the stocking at x=%.3f z=%.3f' % (x, z))
        return loc, nor

    # -- measurements ---------------------------------------------------------
    def cavity_stats(self):
        """Return volume, opening size and depth of the hollow interior."""
        n = self.n_phi
        ts = [(k / (self.n_in - 1)) * (self.inner_end - 1e-5) for k in range(self.n_in)]
        verts = []
        for t in ts:
            for j in range(n):
                phi = TAU * j / n
                verts.append(tuple(self.inner_point(t, phi)))
        faces = []
        for i in range(self.n_in - 1):
            for j in range(n):
                jn = (j + 1) % n
                faces.append((i * n + j, (i + 1) * n + j, (i + 1) * n + jn, i * n + jn))
        # closed cap at the mouth
        c0 = len(verts)
        Pm = self.frame(0.0)[0]
        verts.append((Pm.x, Pm.y, Pm.z))
        for j in range(n):
            faces.append((c0, j, (j + 1) % n))
        # closed cap at the inner toe
        c1 = len(verts)
        Pe = self.frame(self.inner_end)[0]
        verts.append((Pe.x, Pe.y, Pe.z))
        base = (self.n_in - 1) * n
        for j in range(n):
            faces.append((c1, base + (j + 1) % n, base + j))
        me = bpy.data.meshes.new('_cavity_probe')
        me.from_pydata(verts, [], faces)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        vol = abs(bm.calc_volume(signed=True))
        bm.free()
        bpy.data.meshes.remove(me)
        zs = [v[2] for v in verts]
        xs = [v[0] for v in verts]
        ys = [v[1] for v in verts]
        hw, hd = self.inner_dims(0.0)
        return {
            'volume': vol,
            'opening_w': 2.0 * hw,
            'opening_d': 2.0 * hd,
            'mouth_z': Pm.z,
            'floor_z': min(zs),
            'depth': Pm.z - min(zs),
            'x_min': min(xs), 'x_max': max(xs),
            'y_min': min(ys), 'y_max': max(ys),
        }


def build_shell(shape, collection, mats, name, main_mat, lip_mat, cuff_mat,
                inner_mat, seed=0.0):
    """Build the watertight hollow shell (outer skin + rolled lip + inner skin).

    Topology is a closed manifold sphere: outer tube -> toe cap -> (back over
    the inner toe cap) -> inner tube -> rolled mouth lip -> outer mouth ring.
    The only way in is the real, open mouth.
    """
    n = shape.n_phi
    m_main, m_lip = 0, 1
    m_cuff = 2 if cuff_mat is not None else 0
    m_inner = 3 if cuff_mat is not None else 2
    mat_list = [main_mat, lip_mat]
    if cuff_mat is not None:
        mat_list.append(cuff_mat)
    mat_list.append(inner_mat)

    verts = []
    faces = []
    fmats = []

    # -- outer skin (mouth -> toe) -------------------------------------------
    outer_t = [(k / (shape.n_out - 1)) * (1.0 - 1e-5) for k in range(shape.n_out)]
    outer_start = 0
    for t in outer_t:
        for j in range(n):
            verts.append(tuple(shape.outer_point(t, TAU * j / n)))
    for i in range(shape.n_out - 1):
        for j in range(n):
            jn = (j + 1) % n
            a = outer_start + i * n + j
            b = outer_start + (i + 1) * n + j
            faces.append((a, b, outer_start + (i + 1) * n + jn, outer_start + i * n + jn))
            if cuff_mat is not None and 0.5 * (outer_t[i] + outer_t[i + 1]) <= shape.cuff_t:
                fmats.append(m_cuff)
            else:
                fmats.append(m_main)
    # outer toe cap fan
    tip = len(verts)
    ptip = shape.frame(1.0)[0]
    verts.append((ptip.x, ptip.y, ptip.z))
    last = outer_start + (shape.n_out - 1) * n
    for j in range(n):
        faces.append((tip, last + j, last + (j + 1) % n))
        fmats.append(m_main)

    # -- rolled mouth lip: outer mouth ring -> bulge rings -> inner mouth ring -
    P0, T0, N0 = shape.frame(0.0)
    hw_o, hd_o = shape.outer_dims(0.0)
    hw_i, hd_i = shape.inner_dims(0.0)
    # cuff rings use the ribbed outer dims; radial bulge is added on top.
    prev_ring = outer_start

    def lip_ring(k, total):
        s = k / (total + 1.0)
        extra = shape.lip_r * (math.sin(math.pi * s) ** 0.72)
        up = shape.lip_h * (math.sin(math.pi * s) ** 0.85)
        ring = []
        for j in range(n):
            phi = TAU * j / n
            hw = lerp(hw_o, hw_i, s) + extra
            hd = lerp(hd_o, hd_i, s) + extra
            if k > 0 and shape.cuff:
                m = shape._cuff_mask(0.0)
                kk = 1.0 + shape.rib_amp * math.cos(shape.ribs * phi) * m
                hw = lerp(hw_o * kk, hw_i, s) + extra
                hd = lerp(hd_o * kk, hd_i, s) + extra
            a, b = shape.superellipse(phi, shape.exp_out if s < 0.5 else shape.exp_in)
            p = P0 + N0 * (hw * a) + Vector((0.0, -hd * b, 0.0)) - T0 * up
            ring.append(len(verts))
            verts.append(tuple(p))
        return ring

    lip_rings = []
    for k in range(1, shape.lip_segs + 1):
        lip_rings.append(lip_ring(k, shape.lip_segs))
        # connect previous ring -> this ring
        cur = lip_rings[-1]
        for j in range(n):
            jn = (j + 1) % n
            if prev_ring == outer_start:
                a, b = outer_start + j, outer_start + jn
            else:
                a, b = prev_ring[j], prev_ring[jn]
            faces.append((a, b, cur[jn], cur[j]))
            fmats.append(m_lip)
        prev_ring = cur

    # -- inner skin (mouth -> inner toe) --------------------------------------
    inner_t = [(k / (shape.n_in - 1)) * (shape.inner_end - 1e-5) for k in range(shape.n_in)]
    inner_first = len(verts)
    for t in inner_t:
        for j in range(n):
            verts.append(tuple(shape.inner_point(t, TAU * j / n)))
    # inner mouth ring = first inner ring; connect it to the last lip ring
    cur = [inner_first + j for j in range(n)]
    for j in range(n):
        jn = (j + 1) % n
        faces.append((prev_ring[j], prev_ring[jn], cur[jn], cur[j]))
        fmats.append(m_lip)
    for i in range(shape.n_in - 1):
        for j in range(n):
            jn = (j + 1) % n
            faces.append((inner_first + i * n + j,
                          inner_first + (i + 1) * n + j,
                          inner_first + (i + 1) * n + jn,
                          inner_first + i * n + jn))
            fmats.append(m_inner)
    # inner toe cap fan
    ic = len(verts)
    Pie = shape.frame(shape.inner_end)[0]
    verts.append((Pie.x, Pie.y, Pie.z))
    ilast = inner_first + (shape.n_in - 1) * n
    for j in range(n):
        faces.append((ic, ilast + (j + 1) % n, ilast + j))
        fmats.append(m_inner)

    obj = mesh_object(name, verts, faces, collection, mat_list[0])
    for m in mat_list[1:]:
        obj.data.materials.append(m)
    assert len(obj.data.polygons) == len(fmats), (len(obj.data.polygons), len(fmats))
    for poly, mi in zip(obj.data.polygons, fmats):
        poly.material_index = mi
    add_surface_noise(obj, amp_low=0.011, freq_low=1.5,
                      amp_fine=0.0032, freq_fine=5.0, seed=seed,
                      protect_ground=True, ground_soft=0.16)
    return obj


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_gem_material(name, base_hex, light_hex, dark_hex, metallic=0.0,
                      roughness=0.16, coat=0.85, seed=0.0):
    """Glassy, slightly faceted rhinestone / resin bead."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    tex = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 16.0
    noise.inputs['Detail'].default_value = 2.0
    noise.inputs['Roughness'].default_value = 0.5
    links.new(tex.outputs['Object'], noise.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    el[0].position = 0.32
    el[0].color = hex_lin(dark_hex)
    el[1].position = 0.70
    el[1].color = hex_lin(light_hex)
    mid = el.new(0.5)
    mid.color = hex_lin(base_hex)
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = roughness
    _set_input(bsdf, ['Coat Weight', 'Clearcoat'], coat)
    _set_input(bsdf, ['Coat Roughness', 'Clearcoat Roughness'], 0.05)
    if 'IOR' in bsdf.inputs:
        bsdf.inputs['IOR'].default_value = 1.5
    _set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.55)
    return mat


def make_plaid_clay_material(name='Clay_Stocking_Plaid'):
    """Lime / blue tartan as pressed coloured clay (procedural, with clay bump)."""
    mat = make_clay_material(
        name, base_hex='#C9D642', dark_hex='#A8B52E', light_hex='#E0E769',
        roughness=0.91, spec=0.22, sheen=0.10,
        coarse_bump=(6.0, 5.0, 0.26, 0.014),
        fine_bump=(150.0, 2.6, 0.42, 0.0045),
        color_noise_scale=3.2, fine_color_scale=26.0,
        ramp_positions=(0.34, 0.50, 0.66), seed_offset=4.2)
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    for lk in list(bsdf.inputs['Base Color'].links):
        links.remove(lk)

    def m(op, a=None, b=None):
        n = nodes.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                links.new(v, n.inputs[i])
        return n.outputs[0]

    def band(value, lo, hi, soft=0.005):
        r1 = nodes.new('ShaderNodeMapRange')
        r1.inputs['From Min'].default_value = lo - soft
        r1.inputs['From Max'].default_value = lo + soft
        r1.inputs['To Min'].default_value = 0.0
        r1.inputs['To Max'].default_value = 1.0
        r2 = nodes.new('ShaderNodeMapRange')
        r2.inputs['From Min'].default_value = hi - soft
        r2.inputs['From Max'].default_value = hi + soft
        r2.inputs['To Min'].default_value = 1.0
        r2.inputs['To Max'].default_value = 0.0
        links.new(value, r1.inputs['Value'])
        links.new(value, r2.inputs['Value'])
        return m('MULTIPLY', r1.outputs[0], r2.outputs[0])

    def mix_rgb(col_a, col_b, fac):
        n = nodes.new('ShaderNodeMixRGB')
        n.blend_type = 'MIX'
        if isinstance(col_a, str):
            n.inputs['Color1'].default_value = hex_lin(col_a)
        else:
            links.new(col_a, n.inputs['Color1'])
        if isinstance(col_b, str):
            n.inputs['Color2'].default_value = hex_lin(col_b)
        else:
            links.new(col_b, n.inputs['Color2'])
        if isinstance(fac, (int, float)):
            n.inputs['Fac'].default_value = fac
        else:
            links.new(fac, n.inputs['Fac'])
        return n.outputs['Color']

    tex = nodes.new('ShaderNodeTexCoord')
    sep = nodes.new('ShaderNodeSeparateXYZ')
    links.new(tex.outputs['Object'], sep.inputs['Vector'])
    # hand-cut wobble: perturb both plaid axes with soft noise
    wob = nodes.new('ShaderNodeTexNoise')
    wob.inputs['Scale'].default_value = 3.8
    wob.inputs['Detail'].default_value = 2.0
    wob.inputs['Roughness'].default_value = 0.55
    links.new(tex.outputs['Object'], wob.inputs['Vector'])
    wob_c = m('SUBTRACT', wob.outputs['Fac'], 0.5)
    wob_s = m('MULTIPLY', wob_c, 0.055)
    X = m('ADD', sep.outputs['X'], wob_s)
    Z = m('ADD', sep.outputs['Z'], m('MULTIPLY', wob_c, -0.045))

    P = 0.68
    inv = 1.0 / P
    u = m('FRACT', m('ADD', m('MULTIPLY', X, inv), 0.57))
    v = m('FRACT', m('ADD', m('MULTIPLY', Z, inv), 0.21))

    def both(lo, hi, soft=0.005):
        return band(u, lo, hi, soft), band(v, lo, hi, soft)

    wu, wv = both(0.15, 0.41, 0.006)          # broad blue bands
    tu, tv = both(0.66, 0.73, 0.004)          # narrow navy band
    cu1, cv1 = both(0.545, 0.567, 0.003)      # cream pin-stripes
    cu2, cv2 = both(0.845, 0.867, 0.003)
    gu1, gv1 = both(0.088, 0.101, 0.003)      # dark olive stitch lines
    gu2, gv2 = both(0.459, 0.472, 0.003)

    wide = m('MAXIMUM', wu, wv)
    wide_both = m('MULTIPLY', wu, wv)
    thin = m('MAXIMUM', tu, tv)
    cream = m('MAXIMUM', m('MAXIMUM', cu1, cv1), m('MAXIMUM', cu2, cv2))
    olive = m('MAXIMUM', m('MAXIMUM', gu1, gv1), m('MAXIMUM', gu2, gv2))

    col = mix_rgb('#BBCB2C', '#4E86BE', m('MULTIPLY', wide, 0.97))
    col = mix_rgb(col, '#285A91', m('MULTIPLY', wide_both, 0.94))
    col = mix_rgb(col, '#34679E', m('MULTIPLY', thin, 0.96))
    col = mix_rgb(col, '#DEE474', m('MULTIPLY', cream, 0.90))
    col = mix_rgb(col, '#47571E', m('MULTIPLY', olive, 0.82))

    # broad home-made mottling so the pattern reads as coloured clay, not print
    mot = nodes.new('ShaderNodeTexNoise')
    mot.inputs['Scale'].default_value = 2.8
    mot.inputs['Detail'].default_value = 4.0
    mot.inputs['Roughness'].default_value = 0.58
    mot.inputs['Distortion'].default_value = 0.35
    links.new(tex.outputs['Object'], mot.inputs['Vector'])
    mramp = nodes.new('ShaderNodeValToRGB')
    mel = mramp.color_ramp.elements
    mel[0].position = 0.30
    mel[0].color = (0.62, 0.62, 0.57, 1.0)
    mel[1].position = 0.72
    mel[1].color = (1.10, 1.10, 1.02, 1.0)
    mm = mel.new(0.50)
    mm.color = (1.0, 1.0, 1.0, 1.0)
    links.new(mot.outputs['Fac'], mramp.inputs['Fac'])
    mul = nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = 0.55
    links.new(col, mul.inputs['Color1'])
    links.new(mramp.outputs['Color'], mul.inputs['Color2'])
    links.new(mul.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def make_stocking_materials():
    """All clay / applique / gem materials used by the stocking props."""
    m = {}
    # --- shells ------------------------------------------------------------
    m['pink'] = make_clay_material(
        'Clay_Stocking_Pink', base_hex='#E096A1', dark_hex='#BF7683',
        light_hex='#F2BEC5', roughness=0.89, spec=0.24, sheen=0.12,
        coarse_bump=(4.8, 4.8, 0.22, 0.012), fine_bump=(160.0, 2.4, 0.34, 0.0038),
        color_noise_scale=3.0, fine_color_scale=25.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=2.1)
    m['pink_lip'] = make_clay_material(
        'Clay_Stocking_Pink_Lip', base_hex='#EBA9B0', dark_hex='#CC8892',
        light_hex='#F9D2D5', roughness=0.86, spec=0.27, sheen=0.14,
        coarse_bump=(5.0, 4.5, 0.22, 0.011), fine_bump=(150.0, 2.4, 0.30, 0.0036),
        color_noise_scale=3.2, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=5.3)
    m['pink_inner'] = make_clay_material(
        'Clay_Stocking_Pink_Inside', base_hex='#B27A84', dark_hex='#8F5C66',
        light_hex='#CB98A1', roughness=0.93, spec=0.18, sheen=0.06,
        coarse_bump=(6.0, 4.5, 0.28, 0.014), fine_bump=(130.0, 2.5, 0.40, 0.0048),
        color_noise_scale=3.6, fine_color_scale=30.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=8.7)
    m['plaid'] = make_plaid_clay_material('Clay_Stocking_Plaid')
    m['plaid_lip'] = make_clay_material(
        'Clay_Stocking_Plaid_Lip', base_hex='#D2DA4D', dark_hex='#B4C13A',
        light_hex='#E9ED7B', roughness=0.89, spec=0.24, sheen=0.12,
        coarse_bump=(5.2, 4.6, 0.24, 0.012), fine_bump=(150.0, 2.5, 0.34, 0.0040),
        color_noise_scale=3.4, fine_color_scale=27.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=11.6)
    m['plaid_cuff'] = make_clay_material(
        'Clay_Stocking_Plaid_Cuff', base_hex='#CFD949', dark_hex='#AEBB37',
        light_hex='#E7EB79', roughness=0.90, spec=0.23, sheen=0.11,
        coarse_bump=(5.5, 5.0, 0.30, 0.013), fine_bump=(145.0, 2.6, 0.40, 0.0042),
        color_noise_scale=3.6, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=14.0)
    m['plaid_inner'] = make_clay_material(
        'Clay_Stocking_Plaid_Inside', base_hex='#4C7268', dark_hex='#34564E',
        light_hex='#678D82', roughness=0.92, spec=0.19, sheen=0.07,
        coarse_bump=(6.0, 4.5, 0.28, 0.014), fine_bump=(130.0, 2.5, 0.42, 0.0048),
        color_noise_scale=3.4, fine_color_scale=30.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=17.2)

    # --- shared decoration clays -------------------------------------------
    m['white'] = make_clay_material(
        'Clay_Stocking_White', base_hex='#F1EBDF', dark_hex='#D7CEC0',
        light_hex='#FFFAF1', roughness=0.90, spec=0.23, sheen=0.13,
        coarse_bump=(5.0, 4.6, 0.24, 0.011), fine_bump=(155.0, 2.5, 0.38, 0.0038),
        color_noise_scale=3.4, fine_color_scale=26.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=21.0)
    m['red'] = make_clay_material(
        'Clay_Stocking_Red', base_hex='#B43D32', dark_hex='#892A23',
        light_hex='#D66455', roughness=0.87, spec=0.26, sheen=0.10,
        coarse_bump=(5.5, 4.8, 0.28, 0.013), fine_bump=(150.0, 2.5, 0.40, 0.0042),
        color_noise_scale=3.4, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=23.4)
    m['green'] = make_clay_material(
        'Clay_Stocking_Green', base_hex='#9DB33C', dark_hex='#7B912B',
        light_hex='#C5D45F', roughness=0.88, spec=0.25, sheen=0.12,
        coarse_bump=(5.5, 4.8, 0.28, 0.012), fine_bump=(150.0, 2.5, 0.40, 0.0040),
        color_noise_scale=3.6, fine_color_scale=27.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=26.8)
    m['dark'] = make_clay_material(
        'Clay_Stocking_Dark', base_hex='#3B2B21', dark_hex='#241812',
        light_hex='#5D4535', roughness=0.82, spec=0.30, sheen=0.08,
        coarse_bump=(7.0, 4.2, 0.28, 0.010), fine_bump=(120.0, 2.6, 0.44, 0.0038),
        color_noise_scale=4.6, fine_color_scale=42.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=29.5)
    m['yellow'] = make_clay_material(
        'Clay_Stocking_Yellow', base_hex='#EFC43C', dark_hex='#CFA122',
        light_hex='#FFE26B', roughness=0.84, spec=0.28, sheen=0.12,
        coarse_bump=(5.4, 4.6, 0.24, 0.011), fine_bump=(150.0, 2.4, 0.34, 0.0038),
        color_noise_scale=3.3, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=32.1)
    m['blue'] = make_clay_material(
        'Clay_Stocking_Blue', base_hex='#4B8EC3', dark_hex='#346B9A',
        light_hex='#7FB7DF', roughness=0.87, spec=0.26, sheen=0.11,
        coarse_bump=(5.4, 4.8, 0.26, 0.012), fine_bump=(150.0, 2.5, 0.38, 0.0040),
        color_noise_scale=3.4, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=35.0)
    m['purple'] = make_clay_material(
        'Clay_Stocking_Purple', base_hex='#C76A9A', dark_hex='#9A4674',
        light_hex='#E79EC2', roughness=0.87, spec=0.26, sheen=0.12,
        coarse_bump=(5.4, 4.8, 0.26, 0.012), fine_bump=(150.0, 2.5, 0.38, 0.0040),
        color_noise_scale=3.4, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=38.2)
    m['shell'] = make_clay_material(
        'Clay_Stocking_Shell_Pink', base_hex='#E1789C', dark_hex='#BC567C',
        light_hex='#F4A3BF', roughness=0.86, spec=0.27, sheen=0.13,
        coarse_bump=(5.2, 4.6, 0.22, 0.011), fine_bump=(148.0, 2.4, 0.34, 0.0038),
        color_noise_scale=3.2, fine_color_scale=27.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=41.3)
    m['shell_line'] = make_clay_material(
        'Clay_Stocking_Shell_Line', base_hex='#B55076', dark_hex='#8E3A5B',
        light_hex='#D47598', roughness=0.88, spec=0.24, sheen=0.10,
        coarse_bump=(5.5, 4.5, 0.24, 0.011), fine_bump=(150.0, 2.4, 0.36, 0.0038),
        color_noise_scale=3.4, fine_color_scale=28.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=43.8)
    m['cream'] = make_clay_material(
        'Clay_Stocking_Cream', base_hex='#EBDDBF', dark_hex='#CEBE9C',
        light_hex='#FAF0DC', roughness=0.89, spec=0.24, sheen=0.12,
        coarse_bump=(5.0, 4.6, 0.24, 0.012), fine_bump=(155.0, 2.5, 0.36, 0.0040),
        color_noise_scale=3.3, fine_color_scale=27.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=46.5)

    # --- glossy beads (yellow-green rhinestones + amber gold) ----------------
    m['cut'] = make_clay_material(
        'Clay_Stocking_Section_Cut', base_hex='#EADAC4', dark_hex='#CDB99E',
        light_hex='#FAF0DF', roughness=0.94, spec=0.16, sheen=0.05,
        coarse_bump=(6.0, 4.4, 0.20, 0.008), fine_bump=(150.0, 2.5, 0.34, 0.0032),
        color_noise_scale=3.0, fine_color_scale=24.0,
        ramp_positions=(0.35, 0.50, 0.65), seed_offset=55.0)

    # --- glossy beads (yellow-green rhinestones + amber gold) ----------------
    m['gold_gem'] = make_gem_material(
        'Gem_Stocking_Gold_Amber', base_hex='#DA9C12', light_hex='#FFD64E',
        dark_hex='#955C06', metallic=0.90, roughness=0.17, coat=0.60, seed=1.0)
    m['lime_gem'] = make_gem_material(
        'Gem_Stocking_Lime_Green', base_hex='#B5C726', light_hex='#E4E95A',
        dark_hex='#7F9016', metallic=0.18, roughness=0.15, coat=0.90, seed=2.0)
    return m


# ---------------------------------------------------------------------------
# Front-projected clay appliques (comfortably follow the stocking's front face)
# ---------------------------------------------------------------------------

class FrontProjector:
    """Maps local (u, v, w) -> world, hugging the front of the stocking.

    u is horizontal (+X), v is vertical (+Z), w is height out of the surface
    (towards the viewer, -Y).  Each vertex ray-casts the outer skin so even big
    appliques sit flush on the curved clay.
    """

    def __init__(self, shape, x0, z0):
        self.shape = shape
        self.x0, self.z0 = x0, z0

    def map(self, u, v, w):
        x = self.x0 + u
        z = self.z0 + v
        loc, _ = self.shape.front_hit(x, z)
        return (x, loc.y - w, z)


def decal_slab(name, proj, pts, mat, coll, base=0.010, thick=0.040,
               dome=0.006, embed=0.030):
    """Closed, softly bevelled clay cut-out from a star-convex outline."""
    n = len(pts)
    cu = sum(p[0] for p in pts) / n
    cv = sum(p[1] for p in pts) / n
    rings = [
        (0.55, base + thick + dome * 0.45),
        (0.84, base + thick * 0.965 + dome * 0.14),
        (0.945, base + thick * 0.78),
        (1.0, base + thick * 0.32),
        (1.0, base - embed),
    ]
    verts = []
    top_c = proj.map(cu, cv, base + thick + dome)
    verts.append(top_c)
    for scale, h in rings:
        for u, v in pts:
            verts.append(proj.map(cu + (u - cu) * scale, cv + (v - cv) * scale, h))
    bot_c = len(verts)
    verts.append(proj.map(cu, cv, base - embed))
    faces = []
    # top fan
    for j in range(n):
        faces.append((0, 1 + j, 1 + (j + 1) % n))
    # top rings
    for r in range(len(rings) - 1):
        ra = 1 + r * n
        rb = 1 + (r + 1) * n
        for j in range(n):
            jn = (j + 1) % n
            faces.append((ra + j, rb + j, rb + jn, ra + jn))
    # bottom fan
    last = 1 + (len(rings) - 1) * n
    for j in range(n):
        faces.append((bot_c, last + (j + 1) % n, last + j))
    return mesh_object(name, verts, faces, coll, mat)


def decal_ribbon(name, proj, path, width, mat, coll, base=0.030,
                 thick=0.032, smooth=5, taper_end=0.72):
    """Puffy clay coil along a 2-D path (mouths, brows, sleeves, legs, curls)."""
    pts = _smooth2d(path, per_seg=smooth)
    n = len(pts)
    if n < 2:
        raise ValueError('ribbon needs at least two points')
    offs = [(-0.5, 0.0), (-0.34, 0.80), (0.0, 1.0), (0.34, 0.80), (0.5, 0.0)]
    m = len(offs)
    verts = []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            tx, ty = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / ln, tx / ln
        f = i / (n - 1)
        edge = min(smoothstep(0.0, 0.16, f), smoothstep(0.0, 0.16, 1.0 - f))
        ww = width * lerp(taper_end, 1.0, edge)
        for off, hf in offs:
            verts.append(proj.map(x + nx * ww * off, y + ny * ww * off,
                                  base + thick * hf))
    faces = []
    for i in range(n - 1):
        for k in range(m):
            kn = (k + 1) % m
            a = i * m + k
            b = (i + 1) * m + k
            faces.append((a, b, (i + 1) * m + kn, i * m + kn))
    # rounded-ish end caps
    for end_i, flip in ((0, False), (n - 1, True)):
        cx, cy = pts[end_i]
        if end_i == 0:
            tx, ty = pts[1][0] - cx, pts[1][1] - cy
        else:
            tx, ty = cx - pts[end_i - 1][0], cy - pts[end_i - 1][1]
        ln = math.hypot(tx, ty) or 1.0
        # tiny forward nub to round the end
        nub = proj.map(cx + tx / ln * width * 0.18, cy + ty / ln * width * 0.18,
                       base + thick * 0.45)
        c = len(verts)
        verts.append(nub)
        base_i = end_i * m
        for k in range(m):
            kn = (k + 1) % m
            if end_i == 0:
                faces.append((c, base_i + kn, base_i + k))
            else:
                faces.append((c, base_i + k, base_i + kn))
    return mesh_object(name, verts, faces, coll, mat)


def decal_ellipse(name, proj, cu, cv, rx, ry, mat, coll, rot=0.0, n=28,
                  exp=2.3, **kw):
    pts = _ellipse_pts(rx, ry, n=n, exp=exp, rot=rot, cx=cu, cy=cv)
    return decal_slab(name, proj, pts, mat, coll, **kw)


def add_gem(name, proj, mat, coll, u, v, radius, height=1.0, twist=0.25,
            n=14, base=-0.010):
    """A chunky faceted rhinestone, conformed to the stocking front."""
    rings = [
        (1.00, base - 0.026),
        (1.00, base + 0.018 * height),
        (0.88, base + 0.058 * height),
        (0.66, base + 0.090 * height),
        (0.36, base + 0.110 * height),
    ]
    verts = []
    for k, (rr, hh) in enumerate(rings):
        ang0 = twist + (0.0 if k < 2 else 0.12 * k)
        for j in range(n):
            a = ang0 + TAU * j / n
            verts.append(proj.map(u + radius * rr * math.cos(a),
                                  v + radius * rr * math.sin(a), hh))
    top = len(verts)
    verts.append(proj.map(u, v, base + 0.120 * height))
    faces = []
    for k in range(len(rings) - 1):
        for j in range(n):
            jn = (j + 1) % n
            a = k * n + j
            b = (k + 1) * n + j
            faces.append((a, b, (k + 1) * n + jn, k * n + jn))
    last = (len(rings) - 1) * n
    for j in range(n):
        faces.append((top, last + j, last + (j + 1) % n))
    # bottom cap (closed)
    bot = len(verts)
    verts.append(proj.map(u, v, base - 0.026))
    for j in range(n):
        faces.append((bot, (j + 1) % n, j))
    return mesh_object(name, verts, faces, coll, mat, smooth=False)


def add_gem_row(shape, coll, mat, name, xs, z, radius, height=1.0, twist0=0.2):
    objs = []
    for i, x in enumerate(xs):
        proj = FrontProjector(shape, x, z)
        objs.append(add_gem(f'{name}_{i + 1:02d}', proj, mat, coll, 0.0, 0.0,
                            radius, height=height, twist=twist0 + i * 0.31))
    return objs


def add_gem_trail(shape, coll, mat, name, points, radius=0.062, height=0.95):
    """points: [(x, z), ...] in stocking local coordinates."""
    objs = []
    for i, (x, z) in enumerate(points):
        proj = FrontProjector(shape, x, z)
        rr = radius * (1.0 - 0.08 * (i % 2))
        objs.append(add_gem(f'{name}_{i + 1:02d}', proj, mat, coll, 0.0, 0.0,
                            rr, height=height, twist=0.15 + i * 0.43))
    return objs


# ---------------------------------------------------------------------------
# White "folded corner" patches that wrap the real clay surface
# ---------------------------------------------------------------------------

def build_param_fan_patch(shape, coll, mat, name, t0, phi0, dt, dphi, outline,
                          lift=0.020, rings=3, base=0.002, embed=0.016):
    """Raised patch in (t, phi) space; outline is a star-convex loop in [-1, 1]^2."""
    n = len(outline)

    def P(a, b, h):
        return tuple(shape.outer_point(t0 + a * dt, phi0 + b * dphi, offset=h))

    top_h = base + lift + 0.006
    verts = [P(0.0, 0.0, top_h)]
    ring_heights = [base + lift * (1.0 - 0.22 * (r / rings) ** 2) for r in range(1, rings + 1)]
    for r in range(1, rings + 1):
        s = r / rings
        h = ring_heights[r - 1]
        for a, b in outline:
            verts.append(P(a * s, b * s, h))
    bot_ring_start = len(verts)
    for a, b in outline:
        verts.append(P(a, b, base - embed))
    bot_c = len(verts)
    verts.append(P(0.0, 0.0, base - embed))
    faces = []
    for j in range(n):
        faces.append((0, 1 + j, 1 + (j + 1) % n))
    for r in range(rings - 1):
        ra = 1 + r * n
        rb = 1 + (r + 1) * n
        for j in range(n):
            jn = (j + 1) % n
            faces.append((ra + j, rb + j, rb + jn, ra + jn))
    top_last = 1 + (rings - 1) * n
    for j in range(n):
        jn = (j + 1) % n
        faces.append((top_last + j, bot_ring_start + j, bot_ring_start + jn, top_last + jn))
        faces.append((bot_c, bot_ring_start + jn, bot_ring_start + j))
    return mesh_object(name, verts, faces, coll, mat)


def rounded_triangle_outline(corners, radius=0.22, n_corner=5):
    """Rounded triangle corners -> star-convex outline around its centroid."""
    pts = [Vector((c[0], c[1], 0.0)) for c in corners]
    out = []
    for i in range(3):
        c = pts[i]
        a = pts[(i - 1) % 3]
        b = pts[(i + 1) % 3]
        da = (a - c)
        db = (b - c)
        la, lb = da.length, db.length
        p_start = c + da.normalized() * min(radius, la * 0.45)
        p_end = c + db.normalized() * min(radius, lb * 0.45)
        for k in range(n_corner + 1):
            t = k / n_corner
            q = (1 - t) ** 2 * p_start + 2 * (1 - t) * t * c + t * t * p_end
            out.append((q.x, q.y))
    return out


def build_heel_patch(shape, coll, mat, name, t0=0.602, phi0=0.40, dt=0.052,
                     dphi=0.80, mirror=1.0):
    corners = [(-0.92 * mirror, -0.62), (0.72 * mirror, -0.50), (0.34 * mirror, 0.96)]
    outline = rounded_triangle_outline(corners, radius=0.34, n_corner=6)
    return build_param_fan_patch(shape, coll, mat, name, t0, phi0, dt, dphi,
                                 outline, lift=0.020, rings=3)


def build_toe_patch(shape, coll, mat, name, phi_max=1.05, ns=9, nphi=34,
                    slant=0.035):
    """White toe cap with a curved, slightly slanted hand-cut boundary."""
    ts = []
    for i in range(nphi + 1):
        phi = lerp(-phi_max, phi_max, i / nphi)
        w = abs(phi) / phi_max
        t_lo = 0.930 - 0.042 * (1.0 - w * w) + slant * (2.0 * (i / nphi) - 1.0) * (1.0 - 0.5 * w)
        t_hi = 0.9960 - 0.040 * (w ** 1.8)
        if t_hi - t_lo < 0.010:
            t_lo = t_hi - 0.010
        ts.append((phi, t_lo, t_hi))
    top = []
    for i, (phi, t_lo, t_hi) in enumerate(ts):
        col = []
        for k in range(ns + 1):
            s = k / ns
            t = lerp(t_lo, t_hi, s)
            rise = 0.022 + 0.004 * math.sin(math.pi * s) * (1.0 - 0.4 * abs(phi) / phi_max)
            col.append(tuple(shape.outer_point(t, phi, offset=rise)))
        top.append(col)
    bot = []
    for i, (phi, t_lo, t_hi) in enumerate(ts):
        col = []
        for k in range(ns + 1):
            t = lerp(t_lo, t_hi, k / ns)
            col.append(tuple(shape.outer_point(t, phi, offset=-0.012)))
        bot.append(col)
    verts = []
    idx_top = []
    for i in range(nphi + 1):
        row = []
        for k in range(ns + 1):
            row.append(len(verts))
            verts.append(top[i][k])
        idx_top.append(row)
    idx_bot = []
    for i in range(nphi + 1):
        row = []
        for k in range(ns + 1):
            row.append(len(verts))
            verts.append(bot[i][k])
        idx_bot.append(row)
    faces = []
    for i in range(nphi):
        for k in range(ns):
            faces.append((idx_top[i][k], idx_top[i + 1][k], idx_top[i + 1][k + 1], idx_top[i][k + 1]))
            faces.append((idx_bot[i][k], idx_bot[i][k + 1], idx_bot[i + 1][k + 1], idx_bot[i + 1][k]))
    # perimeter walls: i=0, i=nphi, k=0, k=ns
    for k in range(ns):
        faces.append((idx_top[0][k], idx_top[0][k + 1], idx_bot[0][k + 1], idx_bot[0][k]))
        faces.append((idx_top[nphi][k + 1], idx_top[nphi][k], idx_bot[nphi][k], idx_bot[nphi][k + 1]))
    for i in range(nphi):
        faces.append((idx_top[i][0], idx_bot[i][0], idx_bot[i + 1][0], idx_top[i + 1][0]))
        faces.append((idx_top[i + 1][ns], idx_bot[i + 1][ns], idx_bot[i][ns], idx_top[i][ns]))
    return mesh_object(name, verts, faces, coll, mat)


# ---------------------------------------------------------------------------
# Pressed clay motifs: grumpy green gift-bringer, smiley, star, butterfly, shell
# ---------------------------------------------------------------------------

class _ScaledProjector:
    def __init__(self, base, scale):
        self.base = base
        self.scale = scale

    def map(self, u, v, w):
        return self.base.map(u * self.scale, v * self.scale, w * self.scale)


def build_grouch_figure(shape, coll, mats, prefix, x0, z0, s=1.0):
    """A little green grump in a red Santa coat, pressed onto the pink clay.

    All coordinates are local to the figure (feet at v=-0.44, hat top at
    v~+0.48); `s` scales the whole applique.  Total height at s=1 is ~0.92.
    """
    proj = _ScaledProjector(FrontProjector(shape, x0, z0), s)
    objs = []

    def slab(tag, pts, mat, base, thick, dome=0.006, embed=0.026):
        o = decal_slab(f'{prefix}_{tag}', proj, pts, mats[mat], coll,
                       base=base, thick=thick, dome=dome, embed=embed)
        objs.append(o)
        return o

    def ell(tag, cu, cv, rx, ry, mat, rot=0.0, base=0.02, thick=0.04,
            dome=0.006, exp=2.3, n=26):
        pts = _ellipse_pts(rx, ry, n=n, exp=exp, rot=rot, cx=cu, cy=cv)
        return slab(tag, pts, mat, base, thick, dome=dome)

    def rib(tag, path, width, mat, base=0.03, thick=0.03, taper_end=0.72, smooth=5):
        o = decal_ribbon(f'{prefix}_{tag}', proj, path, width, mats[mat], coll,
                         base=base, thick=thick, taper_end=taper_end, smooth=smooth)
        objs.append(o)
        return o

    # --- shoes, legs --------------------------------------------------------
    ell('Shoe_L', -0.100, -0.405, 0.090, 0.040, 'red', rot=-0.14,
        base=0.018, thick=0.038, exp=2.1)
    ell('Shoe_R', 0.110, -0.405, 0.090, 0.040, 'red', rot=0.18,
        base=0.018, thick=0.038, exp=2.1)
    ell('ShoeTip_L', -0.172, -0.392, 0.036, 0.023, 'red', rot=-0.32,
        base=0.026, thick=0.032, exp=2.1)
    ell('ShoeTip_R', 0.186, -0.380, 0.036, 0.023, 'red', rot=0.34,
        base=0.026, thick=0.032, exp=2.1)
    rib('Leg_L', [(-0.060, -0.232), (-0.072, -0.300), (-0.085, -0.368)],
        0.052, 'green', base=0.016, thick=0.032, taper_end=0.82)
    rib('Leg_R', [(0.060, -0.232), (0.075, -0.300), (0.090, -0.368)],
        0.052, 'green', base=0.016, thick=0.032, taper_end=0.82)
    ell('AnkleFluff_L', -0.084, -0.368, 0.034, 0.028, 'white',
        base=0.040, thick=0.030, dome=0.004)
    ell('AnkleFluff_R', 0.086, -0.368, 0.034, 0.028, 'white',
        base=0.040, thick=0.030, dome=0.004)

    # --- red coat + white trim ---------------------------------------------
    ell('Coat', 0.0, -0.070, 0.186, 0.226, 'red', base=0.012, thick=0.044,
        dome=0.008, exp=2.45, n=32)
    for i in range(7):
        x = lerp(-0.156, 0.156, i / 6.0)
        w = abs(x) / 0.156
        y = -0.283 + 0.020 * w ** 1.8 + (0.004 if i % 2 else 0.0)
        r = 0.040 - 0.003 * w + (0.004 if i % 2 else 0.0)
        ell(f'HemFluff_{i + 1}', x, y, r, r * 0.95, 'white',
            base=0.040, thick=0.036, dome=0.006, n=22)
    ell('Button_1', 0.0, 0.020, 0.022, 0.022, 'white', base=0.050, thick=0.028, n=20)
    ell('Button_2', 0.0, -0.088, 0.022, 0.022, 'white', base=0.050, thick=0.028, n=20)
    for i in range(5):
        x = lerp(-0.124, 0.124, i / 4.0)
        y = 0.146 + (0.006 if i % 2 else 0.0)
        ell(f'CollarFluff_{i + 1}', x, y, 0.043, 0.041, 'white',
            base=0.040, thick=0.036, dome=0.006, n=22)

    # --- arms: hand on hip (left) + pointing finger (right) ----------------
    rib('Sleeve_L', [(-0.150, 0.078), (-0.220, 0.030), (-0.245, -0.040)],
        0.078, 'red', base=0.026, thick=0.038, taper_end=0.85)
    ell('Cuff_L', -0.245, -0.060, 0.046, 0.038, 'white', rot=0.20,
        base=0.046, thick=0.034, dome=0.006)
    ell('Hand_L', -0.245, -0.118, 0.054, 0.047, 'green', rot=-0.25,
        base=0.044, thick=0.034, dome=0.006)
    ell('Hand_L_Finger1', -0.276, -0.156, 0.024, 0.034, 'green', rot=0.55,
        base=0.044, thick=0.028, dome=0.005, n=20)
    ell('Hand_L_Finger2', -0.228, -0.162, 0.022, 0.032, 'green', rot=-0.12,
        base=0.044, thick=0.028, dome=0.005, n=20)

    rib('Sleeve_R', [(0.150, 0.078), (0.232, 0.115), (0.298, 0.188)],
        0.078, 'red', base=0.026, thick=0.038, taper_end=0.85)
    ell('Cuff_R', 0.303, 0.204, 0.046, 0.038, 'white', rot=-0.55,
        base=0.046, thick=0.034, dome=0.006)
    ell('Hand_R', 0.333, 0.252, 0.052, 0.046, 'green', rot=0.35,
        base=0.044, thick=0.034, dome=0.006)
    rib('PointingFinger', [(0.350, 0.270), (0.380, 0.310), (0.404, 0.344)],
        0.034, 'green', base=0.046, thick=0.030, taper_end=0.60)
    ell('Thumb_R', 0.300, 0.284, 0.030, 0.022, 'green', rot=0.15,
        base=0.044, thick=0.028, dome=0.005, n=20)

    # --- head, ears ---------------------------------------------------------
    ell('Ear_L', -0.170, 0.262, 0.058, 0.030, 'green', rot=0.55,
        base=0.028, thick=0.038, dome=0.005, n=22)
    ell('Ear_R', 0.170, 0.262, 0.058, 0.030, 'green', rot=-0.55,
        base=0.028, thick=0.038, dome=0.005, n=22)
    ell('Head', 0.0, 0.245, 0.156, 0.128, 'green', base=0.034, thick=0.050,
        dome=0.008, exp=2.35, n=32)

    # --- face: sclera, pupils, glints, angry brows, nose, smirk -------------
    for side, sx in (('L', -1.0), ('R', 1.0)):
        cx = sx * 0.052
        ell(f'EyeWhite_{side}', cx, 0.259, 0.035, 0.027, 'yellow',
            base=0.083, thick=0.016, dome=0.004, exp=2.1, n=22)
        ell(f'Pupil_{side}', cx - sx * 0.010, 0.257, 0.014, 0.018, 'dark',
            base=0.094, thick=0.014, dome=0.003, exp=2.0, n=18)
        ell(f'Glint_{side}', cx - sx * 0.016, 0.266, 0.0055, 0.0055, 'white',
            base=0.104, thick=0.008, dome=0.002, n=12)
    rib('Brow_L', [(-0.090, 0.302), (-0.060, 0.290), (-0.028, 0.279)],
        0.025, 'dark', base=0.088, thick=0.022, taper_end=0.55, smooth=4)
    rib('Brow_R', [(0.028, 0.279), (0.062, 0.290), (0.092, 0.302)],
        0.025, 'dark', base=0.088, thick=0.022, taper_end=0.55, smooth=4)
    ell('Nose', 0.0, 0.230, 0.020, 0.015, 'green', base=0.083, thick=0.022,
        dome=0.004, n=18)
    rib('Mouth', [(-0.072, 0.201), (-0.045, 0.187), (-0.008, 0.187),
                  (0.030, 0.198), (0.070, 0.202)],
        0.020, 'dark', base=0.086, thick=0.020, taper_end=0.55, smooth=5)

    # --- floppy Santa hat + fluffy brim + pom-pom ---------------------------
    hat = [(-0.150, 0.335), (-0.142, 0.385), (-0.105, 0.430), (-0.045, 0.462),
           (0.035, 0.476), (0.110, 0.466), (0.168, 0.442), (0.210, 0.405),
           (0.168, 0.372), (0.148, 0.336)]
    slab('Hat', hat, 'red', 0.046, 0.046, dome=0.010, embed=0.026)
    for i in range(6):
        x = lerp(-0.132, 0.132, i / 5.0)
        y = 0.327 + (0.006 if i % 2 else 0.0)
        ell(f'HatBrim_{i + 1}', x, y, 0.044, 0.042, 'white',
            base=0.064, thick=0.042, dome=0.007, n=22)
    ell('HatPom', 0.210, 0.408, 0.060, 0.057, 'white', base=0.066, thick=0.050,
        dome=0.010, n=24)
    return objs


def build_smiley(shape, coll, mats, name, x0, z0, radius=0.19):
    proj = FrontProjector(shape, x0, z0)
    r = radius
    objs = []
    pts = _ellipse_pts(r, r, n=38, exp=2.12)
    objs.append(decal_slab(f'{name}_Disc', proj, pts, mats['yellow'], coll,
                           base=0.010, thick=0.040, dome=0.010, embed=0.026))
    for side, sx in (('L', -1.0), ('R', 1.0)):
        objs.append(decal_ellipse(f'{name}_Eye_{side}', proj, sx * 0.34 * r, 0.20 * r,
                                  0.078 * r, 0.125 * r, mats['dark'], coll,
                                  n=18, base=0.052, thick=0.018, embed=0.012))
        objs.append(decal_ellipse(f'{name}_Glint_{side}', proj, sx * 0.34 * r - 0.022 * r,
                                  0.235 * r, 0.024 * r, 0.030 * r, mats['white'], coll,
                                  n=12, base=0.068, thick=0.008, embed=0.006))
    smile = [(-0.54 * r, -0.10 * r), (-0.36 * r, -0.32 * r), (0.0, -0.41 * r),
             (0.36 * r, -0.32 * r), (0.54 * r, -0.10 * r)]
    objs.append(decal_ribbon(f'{name}_Smile', proj, smile, 0.090 * r, mats['dark'], coll,
                             base=0.054, thick=0.022, taper_end=0.52, smooth=6))
    return objs


def build_star(shape, coll, mats, name, x0, z0, radius=0.135, mat='blue',
               gem_mat='gold_gem'):
    proj = FrontProjector(shape, x0, z0)
    R, r = radius, radius * 0.46
    pts = []
    for k in range(10):
        a = math.pi / 2.0 + k * math.pi / 5.0
        rr = R if k % 2 == 0 else r
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    objs = [decal_slab(f'{name}_Star', proj, pts, mats[mat], coll,
                       base=0.012, thick=0.040, dome=0.009, embed=0.026)]
    objs.append(add_gem(f'{name}_StarGem', proj, mats[gem_mat], coll, 0.0, 0.0,
                        radius * 0.30, height=0.95, twist=0.35, base=0.036))
    return objs


def build_butterfly(shape, coll, mats, name, x0, z0, scale=1.0):
    proj = _ScaledProjector(FrontProjector(shape, x0, z0), scale)
    objs = []

    def ell(tag, cu, cv, rx, ry, mat, rot=0.0, base=0.012, thick=0.034,
            dome=0.007, n=24, exp=2.15):
        pts = _ellipse_pts(rx, ry, n=n, exp=exp, rot=rot, cx=cu, cy=cv)
        o = decal_slab(f'{name}_{tag}', proj, pts, mats[mat], coll,
                       base=base, thick=thick, dome=dome, embed=0.024)
        objs.append(o)
        return o

    # wings
    ell('WingUpper_L', -0.082, 0.052, 0.080, 0.100, 'purple', rot=0.48,
        base=0.014, thick=0.036, n=26)
    ell('WingUpper_R', 0.082, 0.052, 0.080, 0.100, 'purple', rot=-0.48,
        base=0.014, thick=0.036, n=26)
    ell('WingLower_L', -0.066, -0.055, 0.058, 0.074, 'shell', rot=-0.40,
        base=0.012, thick=0.034, n=24)
    ell('WingLower_R', 0.066, -0.055, 0.058, 0.074, 'shell', rot=0.40,
        base=0.012, thick=0.034, n=24)
    # wing dots
    for tag, cu, cv, r, mat in (
            ('DotUL1', -0.100, 0.078, 0.024, 'yellow'), ('DotUL2', -0.062, 0.030, 0.017, 'white'),
            ('DotUR1', 0.100, 0.078, 0.024, 'yellow'), ('DotUR2', 0.062, 0.030, 0.017, 'white'),
            ('DotLL', -0.068, -0.060, 0.017, 'yellow'), ('DotLR', 0.068, -0.060, 0.017, 'yellow')):
        ell(tag, cu, cv, r, r, mat, base=0.047, thick=0.015, dome=0.004, n=16, exp=2.0)
    # body, head, antennae
    objs.append(decal_ribbon(f'{name}_Body', proj, [(0.0, -0.105), (0.0, -0.030), (0.0, 0.078)],
                             0.032, mats['dark'], coll, base=0.046, thick=0.030,
                             taper_end=0.60, smooth=5))
    ell('Head', 0.0, 0.096, 0.029, 0.026, 'dark', base=0.050, thick=0.030, n=18, exp=2.0)
    for tag, pts in (('Antenna_L', [(-0.010, 0.110), (-0.032, 0.152), (-0.060, 0.166)]),
                     ('Antenna_R', [(0.010, 0.110), (0.032, 0.152), (0.060, 0.166)])):
        objs.append(decal_ribbon(f'{name}_{tag}', proj, pts, 0.014, mats['dark'], coll,
                                 base=0.054, thick=0.020, taper_end=0.65, smooth=4))
    for tag, cu in (('AntDot_L', -0.064), ('AntDot_R', 0.064)):
        ell(tag, cu, 0.168, 0.017, 0.017, 'yellow', base=0.058, thick=0.020,
            dome=0.004, n=14, exp=2.0)
    return objs


def build_shell_sticker(shape, coll, mats, name, x0, z0, radius=0.16):
    proj = FrontProjector(shape, x0, z0)
    R = radius
    outline = []
    for k in range(25):
        th = math.radians(lerp(-18.0, 198.0, k / 24.0))
        rr = 0.88 * (1.0 + 0.075 * math.cos(5.0 * (th - math.radians(90.0))))
        outline.append((rr * R * math.cos(th), R * (-0.12 + rr * math.sin(th))))
    hinge = [(-0.23 * R, -0.62 * R), (-0.12 * R, -0.86 * R), (0.0, -0.95 * R),
             (0.12 * R, -0.86 * R), (0.23 * R, -0.62 * R)]
    outline += hinge
    backing = [(u * 1.09, v * 1.075 - 0.005 * R) for u, v in outline]
    objs = [decal_slab(f'{name}_Backing', proj, backing, mats['white'], coll,
                       base=0.010, thick=0.026, dome=0.005, embed=0.024)]
    objs.append(decal_slab(f'{name}_Shell', proj, outline, mats['shell'], coll,
                           base=0.028, thick=0.034, dome=0.010, embed=0.022))
    # radiating ribs
    for i, deg in enumerate((34.0, 62.0, 90.0, 118.0, 146.0)):
        th = math.radians(deg)
        p0 = (0.10 * R * math.cos(th), R * (-0.32 + 0.10 * math.sin(th)))
        pm = (0.40 * R * math.cos(th), R * (-0.20 + 0.40 * math.sin(th)))
        p1 = (0.68 * R * math.cos(th), R * (-0.12 + 0.68 * math.sin(th)))
        objs.append(decal_ribbon(f'{name}_Rib_{i + 1}', proj, [p0, pm, p1],
                                 0.040 * R, mats['shell_line'], coll,
                                 base=0.052, thick=0.018, taper_end=0.45, smooth=4))
    return objs


# ---------------------------------------------------------------------------
# Clay gifts (display only -- to show that the stockings really hold presents)
# ---------------------------------------------------------------------------

def _rounded_box_data(size, bevel, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type='OFFSET',
                    segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    bm.verts.index_update()
    bm.faces.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return verts, faces


def _ellipsoid_data(radii, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0),
                    segments=20, rings=12):
    rx, ry, rz = radii
    rm = Euler(rot, 'XYZ').to_matrix()
    L = Vector(loc)
    verts = []
    faces = []
    verts.append(tuple(rm @ Vector((0.0, 0.0, rz)) + L))
    ring_starts = []
    for i in range(1, rings):
        th = math.pi * i / rings
        st, ct = math.sin(th), math.cos(th)
        ring_starts.append(len(verts))
        for j in range(segments):
            ph = TAU * j / segments
            p = Vector((rx * st * math.cos(ph), ry * st * math.sin(ph), rz * ct))
            verts.append(tuple(rm @ p + L))
    bottom = len(verts)
    verts.append(tuple(rm @ Vector((0.0, 0.0, -rz)) + L))
    for j in range(segments):
        faces.append((0, ring_starts[0] + j, ring_starts[0] + (j + 1) % segments))
    for i in range(len(ring_starts) - 1):
        a0, b0 = ring_starts[i], ring_starts[i + 1]
        for j in range(segments):
            jn = (j + 1) % segments
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    last = ring_starts[-1]
    for j in range(segments):
        faces.append((bottom, last + (j + 1) % segments, last + j))
    return verts, faces


def _bake_verts(verts, center, rot_z):
    c, s = math.cos(rot_z), math.sin(rot_z)
    cx, cy, cz = center
    out = []
    for v in verts:
        x, y, z = v[0], v[1], v[2]
        out.append((cx + x * c - y * s, cy + x * s + y * c, cz + z))
    return out


def build_gift_box(name, coll, mats, center, size, rot_deg=0.0,
                   box_mat='cream', ribbon_mat='red', seed=0):
    """Rounded clay present with crossed ribbons and a bow on top."""
    rot = math.radians(rot_deg)
    sx, sy, sz = size
    bevel = min(sx, sy, sz) * 0.13
    bw = max(0.064, 0.215 * min(sx, sy))
    top = sz * 0.5
    objs = []

    def add(tag, data, mat, smooth=True):
        verts, faces = data
        verts = _bake_verts(verts, center, rot)
        o = mesh_object(f'{name}_{tag}', verts, faces, coll, mats[mat], smooth=smooth)
        objs.append(o)
        return o

    add('Box', _rounded_box_data(size, bevel, 3), box_mat)
    add('RibbonA', _rounded_box_data((bw, sy + 0.030, sz + 0.036), 0.020, 3), ribbon_mat)
    add('RibbonB', _rounded_box_data((sx + 0.030, bw, sz + 0.022), 0.020, 3), ribbon_mat)
    top_z = top + 0.020
    # bow loops
    add('BowLoop_L', _ellipsoid_data((0.078, 0.035, 0.053), loc=(-0.078, 0.0, top_z + 0.055),
                                     rot=(0.18, 0.68, 0.12)), ribbon_mat)
    add('BowLoop_R', _ellipsoid_data((0.078, 0.035, 0.053), loc=(0.078, 0.0, top_z + 0.055),
                                     rot=(-0.18, -0.68, -0.12)), ribbon_mat)
    add('BowKnot', _ellipsoid_data((0.040, 0.041, 0.043), loc=(0.0, 0.0, top_z + 0.052),
                                   rot=(0.0, 0.2, 0.0)), ribbon_mat)
    add('BowTail_L', _ellipsoid_data((0.082, 0.032, 0.016), loc=(-0.070, -0.028, top_z + 0.026),
                                     rot=(0.05, 0.22, 0.40)), ribbon_mat)
    add('BowTail_R', _ellipsoid_data((0.082, 0.032, 0.016), loc=(0.070, 0.020, top_z + 0.028),
                                     rot=(-0.05, -0.22, -0.34)), ribbon_mat)
    return objs


# ---------------------------------------------------------------------------
# Mirrored stockings, studio and verification
# ---------------------------------------------------------------------------

def mirror_mesh_objects_x(objs):
    """Mirror baked (identity-transform) mesh objects across X=0, keeping normals out."""
    for ob in objs:
        if ob.type != 'MESH':
            continue
        me = ob.data
        for v in me.vertices:
            v.co.x = -v.co.x
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()


def build_stocking_studio(scene, target='solo'):
    """Charcoal clay studio, lights and cameras.  Returns (cams, lights)."""
    coll = new_collection('Studio', scene)
    stage_mat = make_studio_material()
    if target == 'solo':
        build_cyclorama(coll, stage_mat, floor_r=9.5, cove_r=4.2, height=22.0)
    else:
        build_cyclorama(coll, stage_mat, floor_r=16.8 if target == 'props' else 15.8,
                        cove_r=4.8, height=22.0)
    setup_world(scene)
    if target == 'solo':
        key = add_area_light('Light_Key', (3.0, -7.2, 6.8), (0.95, 0.0, 1.75), coll,
                             energy=980.0, color=(1.0, 0.87, 0.74), size=4.8)
        fill = add_area_light('Light_Fill', (6.2, -5.2, 3.3), (0.85, 0.0, 1.55), coll,
                              energy=300.0, color=(0.72, 0.83, 1.0), size=5.4)
        rim = add_area_light('Light_Rim', (0.8, 4.8, 5.8), (0.95, 0.0, 2.0), coll,
                             energy=920.0, color=(1.0, 0.80, 0.62), size=3.8)
        top = add_area_light('Light_TopSoft', (-0.3, -1.0, 7.8), (0.95, 0.0, 1.8), coll,
                             energy=190.0, color=(1.0, 0.94, 0.86), size=5.2)
    elif target == 'duo':
        key = add_area_light('Light_Key', (1.8, -7.6, 6.9), (0.0, 0.0, 1.85), coll,
                             energy=1320.0, color=(1.0, 0.87, 0.74), size=5.6)
        fill = add_area_light('Light_Fill', (6.6, -5.8, 3.8), (0.0, 0.0, 1.7), coll,
                              energy=400.0, color=(0.72, 0.83, 1.0), size=6.0)
        rim = add_area_light('Light_Rim', (0.5, 5.4, 6.0), (0.0, 0.0, 2.0), coll,
                             energy=1180.0, color=(1.0, 0.80, 0.62), size=4.4)
        top = add_area_light('Light_TopSoft', (0.0, -1.2, 8.2), (0.0, 0.0, 1.9), coll,
                             energy=250.0, color=(1.0, 0.94, 0.86), size=6.2)
    else:  # props with Terry & Pedro
        key = add_area_light('Light_Key', (1.6, -8.2, 7.2), (0.0, 0.0, 1.65), coll,
                             energy=1550.0, color=(1.0, 0.87, 0.74), size=6.2)
        fill = add_area_light('Light_Fill', (7.2, -6.2, 4.0), (0.0, 0.0, 1.5), coll,
                              energy=470.0, color=(0.72, 0.83, 1.0), size=6.6)
        rim = add_area_light('Light_Rim', (0.5, 6.0, 6.2), (0.0, 0.0, 1.85), coll,
                             energy=1420.0, color=(1.0, 0.80, 0.62), size=4.8)
        top = add_area_light('Light_TopSoft', (0.0, -1.4, 8.6), (0.0, 0.0, 1.7), coll,
                             energy=290.0, color=(1.0, 0.94, 0.86), size=6.8)
    lights = {'key': key, 'fill': fill, 'rim': rim, 'top': top}

    cams = {}
    if target == 'solo':
        cams['hero'] = make_camera('Cam_Hero', (4.7, -9.6, 5.9), (1.02, 0.0, 1.68), coll,
                                   lens=68.0, dof_target=(1.02, 0.0, 1.85), fstop=8.0)
        cams['front'] = make_camera('Cam_Front', (1.05, -10.2, 2.02), (1.05, 0.0, 1.86), coll,
                                    ortho=True, ortho_scale=5.70)
        cams['threequarter'] = make_camera('Cam_ThreeQuarter', (5.8, -10.1, 5.8), (1.02, 0.0, 1.88), coll,
                                           ortho=True, ortho_scale=5.70)
        cams['top'] = make_camera('Cam_TopLookIn', (1.05, -2.3, 11.6), (1.05, 0.0, 1.66), coll,
                                  ortho=True, ortho_scale=4.8)
        cams['side'] = make_camera('Cam_Side_ToeOn', (11.2, 0.0, 2.02), (1.05, 0.0, 1.86), coll,
                                   ortho=True, ortho_scale=5.70)
        cams['back'] = make_camera('Cam_Back', (1.05, 10.2, 2.02), (1.05, 0.0, 1.86), coll,
                                   ortho=True, ortho_scale=5.70)
    elif target == 'duo':
        cams['hero'] = make_camera('Cam_Hero', (0.8, -14.6, 5.9), (0.0, 0.0, 1.70), coll,
                                   lens=64.0, dof_target=(0.0, 0.0, 1.7), fstop=8.0)
        cams['front'] = make_camera('Cam_Front', (0.0, -14.0, 2.05), (0.0, 0.0, 1.85), coll,
                                    ortho=True, ortho_scale=7.8)
    else:
        cams['hero'] = make_camera('Cam_Hero', (0.35, -18.4, 5.45), (0.0, 0.0, 1.72), coll,
                                   lens=57.5, dof_target=(0.0, -0.5, 1.65), fstop=8.0)
    scene.camera = cams['hero']
    return cams, lights


def verify_shell(shape, shell_obj, label='stocking', mirror_x=False):
    """Topology + open-mouth checks for a built hollow stocking."""
    bm = bmesh.new()
    bm.from_mesh(shell_obj.data)
    non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    euler = len(bm.verts) - len(bm.edges) + len(bm.faces)
    volume = bm.calc_volume(signed=True)
    counts = {'verts': len(bm.verts), 'edges': len(bm.edges), 'faces': len(bm.faces)}
    bm.free()
    bpy.context.view_layer.update()
    P0 = shape.frame(0.0)[0]
    ray_x = -P0.x if mirror_x else P0.x
    hit, loc, nor, idx = shell_obj.ray_cast(Vector((ray_x, 0.0, P0.z + 6.0)),
                                            Vector((0.0, 0.0, -1.0)))
    # ray must pass through the open mouth and land deep in the cavity
    mouth_clear = bool(hit and loc.z < P0.z - 1.8)
    res = {
        'label': label, 'non_manifold_edges': non_manifold, 'boundary_edges': boundary,
        'euler': euler, 'shell_volume': volume, 'closed_shell': volume > 0.05,
        'verts': counts['verts'], 'edges': counts['edges'], 'faces': counts['faces'],
        'mouth_hit': hit, 'mouth_ray_hit_z': loc.z if hit else None,
        'mouth_z': P0.z, 'mouth_clear': mouth_clear,
    }
    res['ok'] = (non_manifold == 0 and boundary == 0 and euler == 2 and
                 res['closed_shell'] and mouth_clear)
    return res


def _cavity_bvh(shape):
    """BVH of the closed inner cavity (mouth capped at t=0, toe capped at inner_end)."""
    n = shape.n_phi
    ts = [(k / (shape.n_in - 1)) * (shape.inner_end - 1e-5) for k in range(shape.n_in)]
    verts = []
    for t in ts:
        for j in range(n):
            verts.append(tuple(shape.inner_point(t, TAU * j / n)))
    faces = []
    for i in range(shape.n_in - 1):
        for j in range(n):
            jn = (j + 1) % n
            faces.append((i * n + j, (i + 1) * n + j, (i + 1) * n + jn, i * n + jn))
    c0 = len(verts)
    Pm = shape.frame(0.0)[0]
    verts.append((Pm.x, Pm.y, Pm.z))
    for j in range(n):
        faces.append((c0, j, (j + 1) % n))
    c1 = len(verts)
    Pe = shape.frame(shape.inner_end)[0]
    verts.append((Pe.x, Pe.y, Pe.z))
    base = (shape.n_in - 1) * n
    for j in range(n):
        faces.append((c1, base + (j + 1) % n, base + j))
    return BVHTree.FromPolygons(verts, faces, all_triangles=False, epsilon=0.0)


def points_inside_closed(bvh, point, direction=Vector((1.0, 0.137, 0.071)).normalized()):
    """Ray-parity point-in-mesh test for a closed BVH."""
    p = Vector(point)
    hits = 0
    for _ in range(64):
        loc, nor, idx, dist = bvh.ray_cast(p, direction, 50.0)
        if loc is None:
            break
        hits += 1
        p = loc + direction * 1e-4
    return hits % 2 == 1


def gift_fit_report(shape, gifts, margin=0.0, mirror_x=False):
    """Check that every gift vertex below the mouth sits inside the real cavity."""
    if not gifts:
        return {'gift_points_below_mouth': 0, 'gift_points_outside': 0,
                'min_wall_clearance': None, 'gifts_inside': True}
    cb = _cavity_bvh(shape)
    mouth_z = shape.frame(0.0)[0].z
    checked = 0
    outside = 0
    min_clear = 1e9
    for ob in gifts:
        for v in ob.data.vertices:
            co = v.co
            if co.z >= mouth_z - 0.02:
                continue
            px = -co.x if mirror_x else co.x
            checked += 1
            inside = points_inside_closed(cb, (px, co.y, co.z))
            if not inside:
                outside += 1
            loc, nor, idx, dist = cb.find_nearest((px, co.y, co.z), 5.0)
            if dist is not None:
                # signed clearance: negative if outside
                min_clear = min(min_clear, dist if inside else -dist)
    res = {
        'gift_points_below_mouth': checked,
        'gift_points_outside': outside,
        'min_wall_clearance': None if min_clear > 1e8 else min_clear,
        'gifts_inside': (outside == 0) and (min_clear > margin),
    }
    return res


def mesh_bounds(objs):
    xs, ys, zs = [], [], []
    for ob in objs:
        if ob.type != 'MESH':
            continue
        for v in ob.data.vertices:
            xs.append(v.co.x)
            ys.append(v.co.y)
            zs.append(v.co.z)
    return {'x': (min(xs), max(xs)), 'y': (min(ys), max(ys)), 'z': (min(zs), max(zs))}
