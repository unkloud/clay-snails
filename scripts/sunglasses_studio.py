"""Clay sunglasses for Wobble -- built as an independent wearable prop.

The same canonical geometry is used twice:
  * `add_sunglasses_to_collection(..., worn=False)` builds the standalone prop
    `prop_sunglasses` (root at the origin, sunglasses standing on their bottom
    rims at z = 0, temples curving back for display).
  * `add_sunglasses_to_collection(..., worn=True)` places the exact same clay
    pieces on Wobble's face at the rest pose of his `glasses` bone (front frame
    resting on top of the big beak, temples hugging the sides of his head).

Canonical glasses space (before placement): origin at the centre of the front
frame, +X = character's left, -Y = front (lens side), +Z = up.  The worn
placement is  T(WEAR_ORIGIN) @ R_y(askew) @ R_x(tilt); the temple curves are
authored in worn world space and converted back to canonical space, so they
hug Wobble's head when worn and still look like real temples on the prop.
"""
import bpy
import math
from mathutils import Vector, Matrix

import clay_studio as cs


SUNGLASSES = {
    'name': 'Sunglasses',
    'wear_origin': (0.0, -0.985, 2.735),
    'wear_tilt_x_deg': -17.0,      # bottom rail pushed forward onto the beak
    'wear_askew_y_deg': -2.5,      # worn slightly crooked, because Wobble
    'lens_cx': 0.325, 'lens_a': 0.250, 'lens_b': 0.155,
    'lens_p': 3.0, 'lens_lift': 0.030, 'lens_widen_top': 0.060,
    'wrap': 0.085,
    'rim_rn': 0.048, 'rim_rb': 0.058,
    'lens_bulge': 0.032,
    # Grouped, rounded wayfarer-style brow bar.
    'brow_bar_keys': [
        (-0.585, 0.184, 0.030, 0.030, 0.040),
        (-0.480, 0.203, 0.036, 0.036, 0.042),
        (-0.320, 0.214, 0.038, 0.038, 0.042),
        (-0.120, 0.215, 0.039, 0.039, 0.042),
        (0.000, 0.207, 0.026, 0.042, 0.042),
        (0.120, 0.215, 0.039, 0.039, 0.042),
        (0.320, 0.214, 0.038, 0.038, 0.042),
        (0.480, 0.203, 0.036, 0.036, 0.042),
        (0.585, 0.184, 0.030, 0.030, 0.040),
    ],
    # Keyhole bridge over the top of the beak.
    'bridge_keys': [
        (-0.112, 0.058, 0.028, 0.032, 0.036),
        (-0.060, 0.042, 0.033, 0.030, 0.042),
        (0.000, 0.036, 0.033, 0.029, 0.045),
        (0.060, 0.042, 0.033, 0.030, 0.042),
        (0.112, 0.058, 0.028, 0.032, 0.036),
    ],
    # Temples authored in worn world space: (x, y, z, thickness_X, width)
    'temple_world_keys': {
        'L': [(0.612, -0.930, 2.791, 0.024, 0.040),
              (0.640, -0.790, 2.790, 0.026, 0.047),
              (0.676, -0.580, 2.785, 0.027, 0.048),
              (0.696, -0.340, 2.775, 0.027, 0.046),
              (0.694, -0.080, 2.758, 0.026, 0.044),
              (0.692, 0.100, 2.714, 0.025, 0.041),
              (0.676, 0.200, 2.620, 0.023, 0.035),
              (0.650, 0.238, 2.545, 0.016, 0.025)],
        'R': [(-0.612, -0.930, 2.791, 0.024, 0.040),
              (-0.640, -0.790, 2.790, 0.026, 0.047),
              (-0.676, -0.580, 2.785, 0.027, 0.048),
              (-0.696, -0.340, 2.775, 0.027, 0.046),
              (-0.694, -0.080, 2.758, 0.026, 0.044),
              (-0.692, 0.100, 2.714, 0.025, 0.041),
              (-0.676, 0.200, 2.620, 0.023, 0.035),
              (-0.650, 0.238, 2.545, 0.016, 0.025)],
    },
    'mirror_x': 1.0,
}


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def _make_lens_material(name='Clay_Sunglasses_Wobble_Lens'):
    """Deep ink-blue glossy lens: almost black, but catches crisp studio highlights."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (620, 40)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (280, 40)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # faint colour mottling so it still belongs to the hand-made clay world
    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-760, 160)
    noise = nodes.new('ShaderNodeTexNoise')
    noise.location = (-540, 160)
    noise.inputs['Scale'].default_value = 5.0
    noise.inputs['Detail'].default_value = 3.0
    noise.inputs['Roughness'].default_value = 0.55
    noise.inputs['Distortion'].default_value = 0.25
    links.new(tex.outputs['Object'], noise.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-280, 180)
    el = ramp.color_ramp.elements
    el[0].position = 0.30
    el[0].color = cs.hex_lin('#070B10')
    el[1].position = 0.72
    el[1].color = cs.hex_lin('#172431')
    mid = el.new(0.50)
    mid.color = cs.hex_lin('#0D141C')
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    bsdf.inputs['Roughness'].default_value = 0.075
    bsdf.inputs['Metallic'].default_value = 0.0
    cs._set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.78)
    cs._set_input(bsdf, ['IOR'], 1.52)
    cs._set_input(bsdf, ['Coat Weight', 'Clearcoat'], 0.85)
    cs._set_input(bsdf, ['Coat Roughness', 'Clearcoat Roughness'], 0.035)
    cs._set_input(bsdf, ['Coat IOR'], 1.5)

    # one soft ripple so reflections wobble a little like hand-pressed resin
    n_bump = nodes.new('ShaderNodeTexNoise')
    n_bump.location = (-540, -200)
    n_bump.inputs['Scale'].default_value = 3.2
    n_bump.inputs['Detail'].default_value = 2.0
    n_bump.inputs['Roughness'].default_value = 0.50
    links.new(tex.outputs['Object'], n_bump.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-120, -150)
    bump.inputs['Strength'].default_value = 0.10
    bump.inputs['Distance'].default_value = 0.012
    links.new(n_bump.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_sunglasses_materials():
    return {
        'frame': cs.make_clay_material(
            'Clay_Sunglasses_Wobble_Frame', base_hex='#0D0F12', dark_hex='#040506',
            light_hex='#20242A', roughness=0.42, spec=0.50, sheen=0.05,
            coarse_bump=(9.0, 4.0, 0.24, 0.011),
            fine_bump=(150.0, 3.0, 0.30, 0.0045),
            color_noise_scale=4.0, fine_color_scale=40.0,
            ramp_positions=(0.36, 0.50, 0.64), seed_offset=41.0),
        'lens': _make_lens_material(),
    }


# ---------------------------------------------------------------------------
# Local math / placement
# ---------------------------------------------------------------------------

def _wear_rotation(cfg=SUNGLASSES):
    rx = math.radians(cfg['wear_tilt_x_deg'])
    ry = math.radians(cfg['wear_askew_y_deg'])
    return Matrix.Rotation(ry, 3, 'Y') @ Matrix.Rotation(rx, 3, 'X')


def wear_matrix(cfg=SUNGLASSES):
    return Matrix.Translation(Vector(cfg['wear_origin'])) @ _wear_rotation(cfg).to_4x4()


def _wrap_y(x, cfg=SUNGLASSES):
    return cfg['wrap'] * (x / 0.63) ** 2


def _loop_xz(sx, th, cfg=SUNGLASSES, scale=1.0):
    c, s = math.cos(th), math.sin(th)
    p = cfg['lens_p']
    R = (abs(c) ** p + abs(s) ** p) ** (-1.0 / p)
    u = R * c * scale
    v = R * s * scale
    u *= 1.0 + cfg['lens_widen_top'] * v
    z = cfg['lens_b'] * v + cfg['lens_lift'] * sx * u
    x = cfg['lens_cx'] * sx + cfg['lens_a'] * u
    return x, z


# ---------------------------------------------------------------------------
# Builders (canonical coordinates; caller applies placement)
# ---------------------------------------------------------------------------

def _spline(keys, n_per_seg):
    out = []
    pts = [tuple(k) for k in keys]
    dim = len(pts[0])
    for i in range(len(pts) - 1):
        p0, p1 = pts[max(i - 1, 0)], pts[i]
        p2, p3 = pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for s in range(n_per_seg):
            t = s / n_per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2.0 * p1[k]) + (-p0[k] + p2[k]) * t +
                       (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2 +
                       (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3)
                for k in range(dim)))
    out.append(pts[-1])
    return out


def _sweep(name, keys, collection, material, n_ref=(0.0, 1.0, 0.0), n_per_seg=12,
           n_sides=20, wobble=0.028, seed=0.0, noise_low=0.006, noise_fine=0.0026,
           freq=2.6):
    chain = _spline(keys, n_per_seg)
    centers = [Vector(p[:3]) for p in chain]
    rNs = [max(0.006, p[3]) for p in chain]
    rBs = [max(0.006, p[4]) for p in chain]
    n = len(centers)
    verts = []
    prev_T, N = None, None
    for i in range(n):
        if i == 0:
            T = (centers[1] - centers[0]).normalized()
        elif i == n - 1:
            T = (centers[-1] - centers[-2]).normalized()
        else:
            T = (centers[i + 1] - centers[i - 1]).normalized()
        if N is None:
            ref = Vector(n_ref)
            N = ref - T * ref.dot(T)
            if N.length < 1e-4:
                N = T.cross(Vector((1.0, 0.0, 0.0)))
            N.normalize()
        else:
            N = prev_T.rotation_difference(T) @ N
            N = (N - T * N.dot(T)).normalized()
        B = T.cross(N).normalized()
        prev_T = T
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            mod_n = 1.0 + wobble * math.sin(3.0 * a + 0.7 + i * 0.05) + \
                0.5 * wobble * math.sin(2.0 * a - 0.9 + i * 0.032)
            mod_b = 1.0 + wobble * math.sin(3.0 * a + 1.9 + i * 0.043)
            p = centers[i] + N * (math.cos(a) * rNs[i] * mod_n) + \
                B * (math.sin(a) * rBs[i] * mod_b)
            verts.append(tuple(p))
    faces = []
    for i in range(n - 1):
        for j in range(n_sides):
            a = i * n_sides + j
            b = i * n_sides + (j + 1) % n_sides
            c = (i + 1) * n_sides + (j + 1) % n_sides
            d = (i + 1) * n_sides + j
            faces.append((a, b, c, d))
    c0 = len(verts)
    verts.append(tuple(centers[0]))
    for j in range(n_sides):
        faces.append((c0, (j + 1) % n_sides, j))
    c1 = len(verts)
    base = (n - 1) * n_sides
    verts.append(tuple(centers[-1]))
    for j in range(n_sides):
        faces.append((base + j, base + (j + 1) % n_sides, c1))
    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=noise_low, freq_low=freq,
                         amp_fine=noise_fine, freq_fine=freq * 2.8, seed=seed)
    return obj


def _build_rim(name, side, sx, collection, material, cfg, seed):
    n_theta, n_sides = 112, 16
    verts, faces = [], []
    pts = []
    for j in range(n_theta):
        th = 2.0 * math.pi * j / n_theta
        x, z = _loop_xz(sx, th, cfg)
        pts.append(Vector((x, _wrap_y(x, cfg), z)))
    for j in range(n_theta):
        p = pts[j]
        T = (pts[(j + 1) % n_theta] - pts[j - 1]).normalized()
        N = Vector((-T.z, 0.0, T.x))
        if N.length < 1e-5:
            N = Vector((0.0, 0.0, 1.0))
        N.normalize()
        B = T.cross(N).normalized()
        for k in range(n_sides):
            a = 2.0 * math.pi * k / n_sides
            mod_n = 1.0 + 0.036 * math.sin(3.0 * a + 0.5 + j * 0.045) + \
                0.022 * math.sin(2.0 * a - 0.7 + j * 0.03)
            mod_b = 1.0 + 0.028 * math.sin(3.0 * a + 1.6 + j * 0.038)
            q = p + N * (math.cos(a) * cfg['rim_rn'] * mod_n) + \
                B * (math.sin(a) * cfg['rim_rb'] * mod_b)
            verts.append(tuple(q))
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        for k in range(n_sides):
            kn = (k + 1) % n_sides
            faces.append((j * n_sides + k, jn * n_sides + k,
                          jn * n_sides + kn, j * n_sides + kn))
    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=0.005, freq_low=3.0, amp_fine=0.0022,
                         freq_fine=9.0, seed=seed)
    return obj


def _build_lens(name, sx, collection, material, cfg, seed, n_r=12, n_theta=72):
    wrap = cfg['wrap']
    bulge = cfg['lens_bulge']

    def xy(th, r):
        x, z = _loop_xz(sx, th, cfg, scale=r)
        return x, z

    verts, faces = [], []
    front_rings, back_rings = [], []
    x0, z0 = _loop_xz(sx, 0.0, cfg, scale=0.0)
    yc0 = wrap * (x0 / 0.63) ** 2
    fc = len(verts)
    verts.append((x0, yc0 - 0.010 - bulge, z0))
    for i in range(1, n_r + 1):
        r = i / n_r
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            x, z = xy(th, r)
            yc = wrap * (x / 0.63) ** 2
            y = yc - 0.010 - bulge * max(0.0, 1.0 - r * r) ** 0.62
            ring.append(len(verts))
            verts.append((x, y, z))
        front_rings.append(ring)
    bc = len(verts)
    verts.append((x0, yc0 + 0.032, z0))
    for i in range(1, n_r + 1):
        r = i / n_r
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            x, z = xy(th, r)
            yc = wrap * (x / 0.63) ** 2
            ring.append(len(verts))
            verts.append((x, yc + 0.032, z))
        back_rings.append(ring)

    def fan(center, ring, flip):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((center, ring[jn], ring[j]) if flip else (center, ring[j], ring[jn]))

    def connect(ra, rb, flip):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            f = (ra[j], ra[jn], rb[jn], rb[j])
            faces.append(f[::-1] if flip else f)

    fan(fc, front_rings[0], False)
    fan(bc, back_rings[0], True)
    for k in range(n_r - 1):
        connect(front_rings[k], front_rings[k + 1], False)
        connect(back_rings[k], back_rings[k + 1], True)
    connect(front_rings[-1], back_rings[-1], False)
    obj = cs.mesh_object(name, verts, faces, collection, material)
    cs.add_surface_noise(obj, amp_low=0.0022, freq_low=3.2, amp_fine=0.0009,
                         freq_fine=10.0, seed=seed)
    return obj


def _canon_world_keys(keys, cfg):
    C = Vector(cfg['wear_origin'])
    Ri = _wear_rotation(cfg).inverted()
    out = []
    for (x, y, z, rn, rb) in keys:
        p = Ri @ (Vector((x, y, z)) - C)
        out.append((p.x, p.y, p.z, rn, rb))
    return out


def build_canonical_parts(prefix, collection, mats, cfg=SUNGLASSES):
    """Build all sunglasses pieces in canonical glasses space."""
    pieces = []
    for side, sx, seed in (('L', 1.0, 301.0), ('R', -1.0, 303.0)):
        pieces.append(_build_rim(f'{prefix}_Rim_{side}', side, sx, collection,
                                 mats['frame'], cfg, seed))
        pieces.append(_build_lens(f'{prefix}_Lens_{side}', sx, collection,
                                  mats['lens'], cfg, seed + 1.1))

        wkeys = cfg['temple_world_keys'][side]
        ckeys = _canon_world_keys(wkeys, cfg)
        pieces.append(_sweep(f'{prefix}_Temple_{side}', ckeys, collection, mats['frame'],
                             n_ref=(1.0, 0.0, 0.0), n_per_seg=14, n_sides=18,
                             wobble=0.028, seed=seed + 2.3, noise_low=0.005,
                             noise_fine=0.0022))

    # brow bar and bridge follow the face-form wrap
    for pname, keys, seed, nr in (('BrowBar', cfg['brow_bar_keys'], 311.0, 0.040),
                                  ('Bridge', cfg['bridge_keys'], 313.0, 0.034)):
        kk = []
        for (x, z, yoff, rn, rb) in keys:
            y = _wrap_y(x, cfg) + yoff - (0.060 if pname == 'BrowBar' else 0.050)
            kk.append((x, y, z, rn, rb))
        pieces.append(_sweep(f'{prefix}_Frame{pname}', kk, collection, mats['frame'],
                             n_ref=(0.0, 1.0, 0.0), n_per_seg=13, n_sides=18,
                             wobble=0.026, seed=seed, noise_low=0.005,
                             noise_fine=0.0023))
    return pieces


def _bbox(pieces):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for obj in pieces:
        for v in obj.data.vertices:
            for i in range(3):
                lo[i] = min(lo[i], v.co[i])
                hi[i] = max(hi[i], v.co[i])
    return lo, hi


def _apply_matrix(pieces, M, clamp_ground=False):
    for obj in pieces:
        obj.data.transform(M)
        if clamp_ground:
            for v in obj.data.vertices:
                if v.co.z < 0.0:
                    v.co.z = 0.0
        obj.data.update()


def place_as_prop(pieces, cfg=SUNGLASSES):
    """Stand the glasses upright on their bottom rims at z = 0, centred in X/Y."""
    lo, hi = _bbox(pieces)
    cx = 0.5 * (lo.x + hi.x)
    cy = 0.5 * (lo.y + hi.y)
    M = Matrix.Translation(Vector((-cx, -cy, -lo.z)))
    _apply_matrix(pieces, M, clamp_ground=True)
    return M


def place_worn(pieces, cfg=SUNGLASSES):
    _apply_matrix(pieces, wear_matrix(cfg), clamp_ground=False)


def add_sunglasses_to_collection(collection, prefix, worn=False, cfg=SUNGLASSES):
    """Create the sunglasses pieces in an existing collection (not parented)."""
    mats = make_sunglasses_materials()
    pieces = build_canonical_parts(prefix, collection, mats, cfg)
    if worn:
        place_worn(pieces, cfg)
    else:
        place_as_prop(pieces, cfg)
    return pieces


def build_prop_asset(cfg, scene):
    """Builder hook for scripts/build_assets.py (standalone prop_sunglasses)."""
    coll = cs.new_collection(cfg['collection'], scene)
    root = bpy.data.objects.new(cfg['root'], None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.3
    coll.objects.link(root)
    prefix = cfg.get('prefix', 'Sunglasses')
    pieces = add_sunglasses_to_collection(coll, prefix, worn=False)
    for obj in pieces:
        obj.parent = root
    root['wearable_prop'] = True
    root['worn_by'] = 'char_wobble'
    root['glasses_bone'] = 'glasses'
    root['wear_origin'] = tuple(SUNGLASSES['wear_origin'])
    root['wear_tilt_x_deg'] = SUNGLASSES['wear_tilt_x_deg']
    root['wear_askew_y_deg'] = SUNGLASSES['wear_askew_y_deg']
    return {'collection': coll, 'root': root, 'armature': None}
