"""Shared modelling, material and studio helpers for the clay snails Terry & Pedro.

Pure Blender Python (no numpy dependency).  Run inside Blender 5.2 LTS (also compatible with 4.5 LTS).
"""
import bpy
import bmesh
import math
from mathutils import Vector, Euler, noise


# ---------------------------------------------------------------------------
# Small math helpers
# ---------------------------------------------------------------------------

def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def gauss(x, mu, sigma):
    d = (x - mu) / sigma
    return math.exp(-0.5 * d * d)


def wrap_pi(a):
    """Wrap an angle into (-pi, pi]."""
    while a <= -math.pi:
        a += 2.0 * math.pi
    while a > math.pi:
        a -= 2.0 * math.pi
    return a


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, alpha=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def hex_srgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def fbm(p, octaves=3, freq=1.0, gain=0.5, offset=0.0):
    """Affordable deterministic fractal noise in roughly [-1, 1]."""
    v = Vector((p[0] * freq + offset, p[1] * freq + offset * 0.37 + 4.1,
                p[2] * freq - offset * 0.61 - 2.3))
    total = 0.0
    norm = 0.0
    amp = 1.0
    for _ in range(octaves):
        total += amp * noise.noise(v)
        norm += amp
        amp *= gain
        v = v * 2.03 + Vector((13.1, 7.7, 5.3))
    return total / norm


# ---------------------------------------------------------------------------
# Blender helpers
# ---------------------------------------------------------------------------

def new_collection(name, scene):
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll


def mesh_object(name, verts, faces, collection, material=None, smooth=True):
    me = bpy.data.meshes.new(name + "_mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    # Make the closed shell consistently outward-facing.
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    if material is not None:
        me.materials.append(material)
    return obj


def add_surface_noise(obj, amp_low=0.012, freq_low=1.2,
                      amp_fine=0.004, freq_fine=4.0,
                      seed=0.0, protect_ground=False, ground_soft=0.14):
    """Displace vertices along their normals to give hand-shaped clay wobble."""
    me = obj.data
    me.update()
    normals = [v.normal.copy() for v in me.vertices]
    new_coords = []
    for v, n in zip(me.vertices, normals):
        p = v.co
        d = amp_low * fbm((p.x, p.y, p.z), octaves=2, freq=freq_low, offset=seed)
        d += amp_fine * fbm((p.x, p.y, p.z), octaves=2, freq=freq_fine,
                            offset=seed + 31.7)
        if protect_ground:
            d *= smoothstep(0.0, ground_soft, p.z)
        q = p + n * d
        if protect_ground and q.z < 0.0:
            q.z = 0.0
        new_coords.append(q)
    for v, q in zip(me.vertices, new_coords):
        v.co = q
    me.update()


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def _set_input(node, names, value):
    if isinstance(names, str):
        names = [names]
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
    return False


def _principled(mat):
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None


def make_clay_material(name, base_hex, dark_hex, light_hex,
                       roughness=0.88, spec=0.26, sheen=0.12,
                       coarse_bump=(5.5, 5.0, 0.22, 0.012),
                       fine_bump=(140.0, 2.4, 0.30, 0.004),
                       color_noise_scale=3.0, fine_color_scale=24.0,
                       ramp_positions=(0.34, 0.50, 0.66),
                       seed_offset=0.0):
    """Matte, slightly speckled, hand-worked clay material."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (1050, 80)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (720, 80)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-1180, 120)

    # --- colour: broad mottling + small-scale speckle ---------------------
    noise_a = nodes.new('ShaderNodeTexNoise')
    noise_a.location = (-940, 420)
    noise_a.inputs['Scale'].default_value = color_noise_scale
    noise_a.inputs['Detail'].default_value = 4.0
    noise_a.inputs['Roughness'].default_value = 0.58
    noise_a.inputs['Distortion'].default_value = 0.35
    noise_a.noise_dimensions = '3D'
    if 'W' in noise_a.inputs:
        noise_a.inputs['W'].default_value = seed_offset
    links.new(tex.outputs['Object'], noise_a.inputs['Vector'])

    noise_b = nodes.new('ShaderNodeTexNoise')
    noise_b.location = (-940, 160)
    noise_b.inputs['Scale'].default_value = fine_color_scale
    noise_b.inputs['Detail'].default_value = 2.6
    noise_b.inputs['Roughness'].default_value = 0.66
    noise_b.inputs['Distortion'].default_value = 0.15
    noise_b.noise_dimensions = '3D'
    links.new(tex.outputs['Object'], noise_b.inputs['Vector'])

    mix_a = nodes.new('ShaderNodeMath')
    mix_a.operation = 'MULTIPLY'
    mix_a.location = (-680, 390)
    mix_a.inputs[1].default_value = 0.70
    links.new(noise_a.outputs['Fac'], mix_a.inputs[0])

    mix_b = nodes.new('ShaderNodeMath')
    mix_b.operation = 'MULTIPLY'
    mix_b.location = (-680, 190)
    mix_b.inputs[1].default_value = 0.30
    links.new(noise_b.outputs['Fac'], mix_b.inputs[0])

    mix_sum = nodes.new('ShaderNodeMath')
    mix_sum.operation = 'ADD'
    mix_sum.location = (-470, 300)
    links.new(mix_a.outputs[0], mix_sum.inputs[0])
    links.new(mix_b.outputs[0], mix_sum.inputs[1])

    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-240, 330)
    ramp.color_ramp.interpolation = 'LINEAR'
    el = ramp.color_ramp.elements
    el[0].position = ramp_positions[0]
    el[0].color = hex_lin(dark_hex)
    el[1].position = ramp_positions[2]
    el[1].color = hex_lin(light_hex)
    mid = el.new(ramp_positions[1])
    mid.color = hex_lin(base_hex)
    links.new(mix_sum.outputs[0], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    # --- surface response -------------------------------------------------
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = 0.0
    _set_input(bsdf, ['Specular IOR Level', 'Specular'], spec)
    _set_input(bsdf, ['Sheen Weight', 'Sheen'], sheen)
    _set_input(bsdf, ['Sheen Roughness'], 0.75)
    if 'IOR' in bsdf.inputs:
        bsdf.inputs['IOR'].default_value = 1.45

    # --- two-layer bump: soft hand lumps + dry fine grain ------------------
    cs, cd, cstr, cdist = coarse_bump
    n_coarse = nodes.new('ShaderNodeTexNoise')
    n_coarse.location = (-700, -220)
    n_coarse.inputs['Scale'].default_value = cs
    n_coarse.inputs['Detail'].default_value = cd
    n_coarse.inputs['Roughness'].default_value = 0.62
    n_coarse.inputs['Distortion'].default_value = 0.45
    n_coarse.noise_dimensions = '3D'
    links.new(tex.outputs['Object'], n_coarse.inputs['Vector'])

    bump_c = nodes.new('ShaderNodeBump')
    bump_c.location = (-220, -190)
    bump_c.inputs['Strength'].default_value = cstr
    bump_c.inputs['Distance'].default_value = cdist
    links.new(n_coarse.outputs['Fac'], bump_c.inputs['Height'])

    fs, fd, fstr, fdist = fine_bump
    n_fine = nodes.new('ShaderNodeTexNoise')
    n_fine.location = (-700, -500)
    n_fine.inputs['Scale'].default_value = fs
    n_fine.inputs['Detail'].default_value = fd
    n_fine.inputs['Roughness'].default_value = 0.72
    n_fine.inputs['Distortion'].default_value = 0.20
    n_fine.noise_dimensions = '3D'
    links.new(tex.outputs['Object'], n_fine.inputs['Vector'])

    bump_f = nodes.new('ShaderNodeBump')
    bump_f.location = (240, -330)
    bump_f.inputs['Strength'].default_value = fstr
    bump_f.inputs['Distance'].default_value = fdist
    links.new(n_fine.outputs['Fac'], bump_f.inputs['Height'])
    links.new(bump_c.outputs['Normal'], bump_f.inputs['Normal'])
    links.new(bump_f.outputs['Normal'], bsdf.inputs['Normal'])

    return mat


def make_studio_material(name='Studio_Charcoal', base='#1F1C1A', dark='#151312',
                         light='#2B2724'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()
    out = nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (260, 0)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    bsdf.inputs['Roughness'].default_value = 0.74
    bsdf.inputs['Metallic'].default_value = 0.0
    _set_input(bsdf, ['Specular IOR Level', 'Specular'], 0.28)

    tex = nodes.new('ShaderNodeTexCoord')
    tex.location = (-720, 0)
    noise_n = nodes.new('ShaderNodeTexNoise')
    noise_n.location = (-500, 120)
    noise_n.inputs['Scale'].default_value = 2.6
    noise_n.inputs['Detail'].default_value = 4.0
    noise_n.inputs['Roughness'].default_value = 0.6
    links.new(tex.outputs['Object'], noise_n.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.location = (-240, 150)
    el = ramp.color_ramp.elements
    el[0].position = 0.32
    el[0].color = hex_lin(dark)
    el[1].position = 0.68
    el[1].color = hex_lin(light)
    m = el.new(0.5)
    m.color = hex_lin(base)
    links.new(noise_n.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])

    n_bump = nodes.new('ShaderNodeTexNoise')
    n_bump.location = (-500, -220)
    n_bump.inputs['Scale'].default_value = 85.0
    n_bump.inputs['Detail'].default_value = 3.0
    n_bump.inputs['Roughness'].default_value = 0.65
    links.new(tex.outputs['Object'], n_bump.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-100, -150)
    bump.inputs['Strength'].default_value = 0.22
    bump.inputs['Distance'].default_value = 0.005
    links.new(n_bump.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


# ---------------------------------------------------------------------------
# Body: lofted superellipse cross-sections
# ---------------------------------------------------------------------------

def _sample_profile(keys, n):
    xs0 = [k[0] for k in keys]
    xmin, xmax = xs0[0], xs0[-1]
    xs = [xmin + (xmax - xmin) * i / (n - 1) for i in range(n)]
    cols = [[], [], []]
    for x in xs:
        # locate segment
        k = 0
        while k < len(keys) - 2 and x > keys[k + 1][0]:
            k += 1
        x0, x1 = keys[k][0], keys[k + 1][0]
        t = 0.0 if x1 == x0 else clamp((x - x0) / (x1 - x0))
        for c in range(3):
            cols[c].append(lerp(keys[k][c + 1], keys[k + 1][c + 1], t))

    def gauss_smooth(vals, sigma):
        rad = int(sigma * 3)
        wts = [math.exp(-0.5 * (k / sigma) ** 2) for k in range(-rad, rad + 1)]
        out = []
        for i in range(len(vals)):
            s = 0.0
            ws = 0.0
            for off, w in zip(range(-rad, rad + 1), wts):
                j = min(max(i + off, 0), len(vals) - 1)
                s += vals[j] * w
                ws += w
            out.append(s / ws)
        return out

    w = gauss_smooth(cols[0], 4.0)
    zb = gauss_smooth(cols[1], 4.5)
    zt = gauss_smooth(cols[2], 4.5)
    w = [max(0.004, v) for v in w]
    return xs, w, zb, zt


def build_body(name, keys, collection, material,
               n_x=150, n_phi=72, n_top=2.18, n_bot=2.65,
               noise_low=0.014, freq_low=1.3, noise_fine=0.004, seed=0.0,
               extra_shape=None):
    xs, ws, zbs, zts = _sample_profile(keys, n_x)
    if extra_shape is not None:
        extra_shape(xs, ws, zbs, zts)
    verts = []
    for i, x in enumerate(xs):
        w = ws[i]
        zb = max(0.0, zbs[i])
        zt = zts[i]
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        for j in range(n_phi):
            a = 2.0 * math.pi * j / n_phi
            ca, sa = math.cos(a), math.sin(a)
            e = 2.0 / (n_top if sa >= 0.0 else n_bot)
            y = w * math.copysign(abs(ca) ** e, ca)
            z = zc + hz * math.copysign(abs(sa) ** e, sa)
            if z < 0.0:
                z = 0.0
            verts.append((x, y, z))
    faces = []
    for i in range(n_x - 1):
        for j in range(n_phi):
            a = i * n_phi + j
            b = i * n_phi + (j + 1) % n_phi
            c = (i + 1) * n_phi + (j + 1) % n_phi
            d = (i + 1) * n_phi + j
            faces.append((a, b, c, d))
    # centre caps
    c0 = len(verts)
    verts.append((xs[0] - 0.012, 0.0, 0.5 * (zbs[0] + zts[0])))
    for j in range(n_phi):
        faces.append((c0, (j + 1) % n_phi, j))
    c1 = len(verts)
    base = (n_x - 1) * n_phi
    verts.append((xs[-1] + 0.012, 0.0, 0.5 * (zbs[-1] + zts[-1])))
    for j in range(n_phi):
        faces.append((c1, base + j, base + (j + 1) % n_phi))

    obj = mesh_object(name, verts, faces, collection, material)
    add_surface_noise(obj, amp_low=noise_low, freq_low=freq_low,
                      amp_fine=noise_fine, freq_fine=4.5, seed=seed,
                      protect_ground=True, ground_soft=0.16)
    return obj


# ---------------------------------------------------------------------------
# Eye stalks: Catmull-Rom swept tube with varying radius
# ---------------------------------------------------------------------------

def _catmull_rom_chain(points, n_per_seg):
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        for s in range(n_per_seg):
            t = s / n_per_seg
            t2 = t * t
            t3 = t2 * t
            out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t +
                              (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                              (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def build_stalk(name, key_points, collection, material,
                n_per_seg=14, n_sides=22, seed=0.0,
                wobble=0.035, noise_low=0.006, noise_fine=0.0025):
    """key_points: [(x, y, z, radius), ...] from base (in body) to tip (in eye ball)."""
    chain = _catmull_rom_chain(key_points, n_per_seg)
    centers = [p.xyz for p in chain]
    radii = [max(0.02, p.w) for p in chain]
    n = len(centers)

    # regularise radius a little (Catmull-Rom can overshoot at the flared base)
    for i in range(1, n - 1):
        radii[i] = min(radii[i], 0.5 * (radii[i - 1] + radii[i + 1]) * 1.04)

    verts = []
    prev_T = None
    N = None
    for i in range(n):
        if i == 0:
            T = (centers[1] - centers[0]).normalized()
        elif i == n - 1:
            T = (centers[-1] - centers[-2]).normalized()
        else:
            T = (centers[i + 1] - centers[i - 1]).normalized()
        if N is None:
            ref = Vector((0.0, 1.0, 0.0))
            N = T.cross(ref)
            if N.length < 1e-4:
                N = T.cross(Vector((1.0, 0.0, 0.0)))
            N.normalize()
        else:
            q = prev_T.rotation_difference(T)
            N = (q @ N)
            N = (N - T * N.dot(T)).normalized()
        B = T.cross(N).normalized()
        prev_T = T
        r0 = radii[i]
        for j in range(n_sides):
            a = 2.0 * math.pi * j / n_sides
            # slightly uneven hand-rolled thickness
            rr = r0 * (1.0 + wobble * math.sin(3.0 * a + 0.6 + i * 0.045) +
                       0.5 * wobble * math.sin(2.0 * a - 0.9 + i * 0.031))
            p = centers[i] + (N * math.cos(a) + B * math.sin(a)) * rr
            verts.append(tuple(p))
    faces = []
    for i in range(n - 1):
        for j in range(n_sides):
            a = i * n_sides + j
            b = i * n_sides + (j + 1) % n_sides
            c = (i + 1) * n_sides + (j + 1) % n_sides
            d = (i + 1) * n_sides + j
            faces.append((a, b, c, d))
    # caps
    c0 = len(verts)
    verts.append(tuple(centers[0]))
    for j in range(n_sides):
        faces.append((c0, (j + 1) % n_sides, j))
    c1 = len(verts)
    base = (n - 1) * n_sides
    verts.append(tuple(centers[-1]))
    for j in range(n_sides):
        faces.append((c1, base + j, base + (j + 1) % n_sides))

    obj = mesh_object(name, verts, faces, collection, material)
    add_surface_noise(obj, amp_low=noise_low, freq_low=2.2,
                      amp_fine=noise_fine, freq_fine=6.5, seed=seed)
    return obj


# ---------------------------------------------------------------------------
# Eye balls: hand-rolled clay spheres
# ---------------------------------------------------------------------------

def build_eye_ball(name, center, radii, rotation, collection, material,
                   segments=64, rings=32, seed=0.0,
                   noise_low=0.012, noise_fine=0.004, lump=0.035):
    cx, cy, cz = center
    rx, ry, rz = radii
    rot = Euler(rotation, 'XYZ').to_matrix()
    verts = []
    faces = []

    def add_local(v):
        w = rot @ Vector(v)
        return (cx + w.x, cy + w.y, cz + w.z)

    # poles
    verts.append(add_local((0.0, 0.0, rz)))
    ring_start = []
    for i in range(1, rings):
        th = math.pi * i / rings
        st, ct = math.sin(th), math.cos(th)
        ring_start.append(len(verts))
        for j in range(segments):
            ph = 2.0 * math.pi * j / segments
            # subtle non-spherical hand-rolled irregularity
            bump = 1.0 + lump * (0.55 * math.sin(2.0 * ph + 0.4) * st +
                                 0.45 * math.sin(3.0 * th + 1.0))
            verts.append(add_local((rx * st * math.cos(ph) * bump,
                                    ry * st * math.sin(ph) * bump,
                                    rz * ct)))
    bottom = len(verts)
    verts.append(add_local((0.0, 0.0, -rz)))

    # top fan
    for j in range(segments):
        faces.append((0, ring_start[0] + j, ring_start[0] + (j + 1) % segments))
    # quads
    for i in range(len(ring_start) - 1):
        a0 = ring_start[i]
        b0 = ring_start[i + 1]
        for j in range(segments):
            jn = (j + 1) % segments
            faces.append((a0 + j, b0 + j, b0 + jn, a0 + jn))
    # bottom fan
    last = ring_start[-1]
    for j in range(segments):
        faces.append((bottom, last + (j + 1) % segments, last + j))

    obj = mesh_object(name, verts, faces, collection, material)
    add_surface_noise(obj, amp_low=noise_low, freq_low=3.2,
                      amp_fine=noise_fine, freq_fine=8.0, seed=seed)
    return obj


# ---------------------------------------------------------------------------
# Shell: thick hand-flattened clay disc with a carved spiral coil
# ---------------------------------------------------------------------------

def build_shell(name, spec, collection, material):
    """Build a thick, slightly oval clay disc whose two faces carry a spiral groove.

    Spec keys (world units):
      cx, cz, rx, rz, h_center, h_edge, rho0
      turns, theta0 (deg), r_out, r_in
      groove_depth, groove_width, band_bulge
      wobble: [(harmonic, amplitude, phase), ...]
      notch: (theta_deg, depth, width_rad) or None
      dimple: dict(dx, dz, sx, sz, depth, angle_deg) or None
      n_theta, n_face, n_rim
    """
    cx, cz = spec['cx'], spec['cz']
    rx, rz = spec['rx'], spec['rz']
    Hc, He = spec['h_center'], spec['h_edge']
    rho0 = spec.get('rho0', 0.905)
    turns = spec['turns']
    theta0 = math.radians(spec['theta0'])
    R_out, R_in = spec['r_out'], spec['r_in']
    g_depth = spec['groove_depth']
    g_width = spec['groove_width']
    bulge = spec.get('band_bulge', 0.015)
    wobble = spec.get('wobble', [])
    notch = spec.get('notch')
    dimple = spec.get('dimple')
    n_theta = spec.get('n_theta', 320)
    n_face = spec.get('n_face', 92)
    n_rim = spec.get('n_rim', 14)

    k_spiral = 2.0 * math.pi * turns / (R_out - R_in)
    s_min = -0.085
    s_max = 1.0

    def R_of(theta):
        R = 1.0
        for h, amp, ph in wobble:
            R += amp * math.sin(h * theta + ph)
        if notch is not None:
            th_n, depth_n, width_n = notch
            R -= depth_n * math.exp(-0.5 * (wrap_pi(theta - th_n) / width_n) ** 2)
        return R

    def H_base(q):
        u = smoothstep(0.06, rho0 * 0.985, q)
        return Hc + (He - Hc) * u

    def spiral_components(q, theta):
        """Returns (band_bulge_value, groove_depth_amount) at normalised radius q."""
        s = (R_out - q) / (R_out - R_in)
        if s < s_min or s > s_max:
            return 0.0, 0.0
        fade = smoothstep(s_min, s_min + 0.045, s) * (1.0 - smoothstep(0.90, 1.0, s))
        if fade <= 0.0:
            return 0.0, 0.0
        th_g = theta0 + 2.0 * math.pi * turns * s
        phase = wrap_pi(theta - th_g)
        # approximate perpendicular distance to the spiral centreline
        d = q * abs(phase) / math.sqrt(1.0 + (k_spiral * q) ** 2)
        if d < g_width:
            g = 0.5 + 0.5 * math.cos(math.pi * d / g_width)
        else:
            g = 0.0
        b = bulge * math.cos(phase)
        return b * fade, g_depth * g * fade

    def dimple_value(q, theta):
        if dimple is None:
            return 0.0
        qx, qz = q * math.cos(theta), q * math.sin(theta)
        dx, dz = dimple.get('dx', 0.0), dimple.get('dz', 0.0)
        ang = math.radians(dimple.get('angle_deg', 0.0))
        ux, uz = qx - dx, qz - dz
        u = ux * math.cos(ang) + uz * math.sin(ang)
        v = -ux * math.sin(ang) + uz * math.cos(ang)
        sx, sz = dimple['sx'], dimple['sz']
        return dimple['depth'] * math.exp(-(u / sx) ** 2 - (v / sz) ** 2)

    def face_height(q, theta):
        b, g = spiral_components(q, theta)
        return H_base(q) + b - dimple_value(q, theta) - g

    def face_no_groove(q, theta):
        b, _ = spiral_components(q, theta)
        return H_base(q) + b - dimple_value(q, theta)

    verts = []
    faces = []
    ring_indices = []

    # front centre (-Y side, faces the main camera)
    h0 = face_height(0.0, 0.0)
    verts.append((cx, -h0, cz))

    # front face rings
    for i in range(1, n_face + 1):
        rho = rho0 * i / n_face
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            R = R_of(th)
            q = rho * R
            x = cx + rx * q * math.cos(th)
            z = cz + rz * q * math.sin(th)
            h = face_height(q, th)
            ring.append(len(verts))
            verts.append((x, -h, z))
        ring_indices.append(ring)

    # rounded rim, from front junction (beta=0) around to back junction (beta=pi)
    for k in range(1, n_rim):
        beta = math.pi * k / n_rim
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            R = R_of(th)
            fr = rho0 + (1.0 - rho0) * math.sin(beta)
            q = fr * R
            x = cx + rx * q * math.cos(th)
            z = cz + rz * q * math.sin(th)
            qj = rho0 * R
            Hj = face_no_groove(qj, th)
            _, g_rim = spiral_components(q, th)
            y = -Hj * math.cos(beta) + g_rim
            ring.append(len(verts))
            verts.append((x, y, z))
        ring_indices.append(ring)

    # back face rings, from rim junction inward
    for i in range(n_face, 0, -1):
        rho = rho0 * i / n_face
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta
            R = R_of(th)
            q = rho * R
            x = cx + rx * q * math.cos(th)
            z = cz + rz * q * math.sin(th)
            h = face_height(q, th)
            ring.append(len(verts))
            verts.append((x, h, z))
        ring_indices.append(ring)

    # back centre
    h0b = face_height(0.0, 0.0)
    back_center = len(verts)
    verts.append((cx, h0b, cz))

    # connect rings
    def connect(ra, rb):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            faces.append((ra[j], ra[jn], rb[jn], rb[j]))

    # front fan (centre -> first ring)
    first = ring_indices[0]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append((0, first[jn], first[j]))
    for r in range(len(ring_indices) - 1):
        connect(ring_indices[r], ring_indices[r + 1])
    # back fan
    last = ring_indices[-1]
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        faces.append((back_center, last[j], last[jn]))

    obj = mesh_object(name, verts, faces, collection, material)
    add_surface_noise(obj, amp_low=spec.get('noise_low', 0.006),
                      freq_low=spec.get('noise_freq', 1.8),
                      amp_fine=spec.get('noise_fine', 0.0022),
                      freq_fine=6.0, seed=spec.get('seed', 0.0))
    return obj


# ---------------------------------------------------------------------------
# Cyclorama / studio / lights / cameras / render settings
# ---------------------------------------------------------------------------

def build_cyclorama(collection, material, floor_r=7.2, cove_r=3.8,
                    height=18.0, segments=96):
    r_wall = floor_r + cove_r
    profile = [(0.45, 0.0), (1.0, 0.0), (1.8, 0.0), (2.8, 0.0),
               (4.0, 0.0), (5.2, 0.0), (6.3, 0.0), (floor_r, 0.0)]
    # quarter-circle cove
    for i in range(1, 9):
        t = 0.5 * math.pi * i / 8.0
        profile.append((floor_r + cove_r * math.sin(t), cove_r * (1.0 - math.cos(t))))
    for z in (cove_r + 1.4, cove_r + 3.0, cove_r + 5.5, cove_r + 9.0, height):
        profile.append((r_wall, z))

    verts = [(0.0, 0.0, 0.0)]
    ring_starts = []
    for r, z in profile:
        ring_starts.append(len(verts))
        for j in range(segments):
            th = 2.0 * math.pi * j / segments
            verts.append((r * math.cos(th), r * math.sin(th), z))
    faces = []
    # centre fan (normal +Z)
    s0 = ring_starts[0]
    for j in range(segments):
        faces.append((0, s0 + j, s0 + (j + 1) % segments))
    for k in range(len(profile) - 1):
        ra, rb = ring_starts[k], ring_starts[k + 1]
        for j in range(segments):
            jn = (j + 1) % segments
            faces.append((ra + j, rb + j, rb + jn, ra + jn))
    return mesh_object('Studio_Cyclorama', verts, faces, collection, material)


def look_at(obj, target):
    d = Vector(target) - obj.location
    if d.length < 1e-6:
        return
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def make_camera(name, location, target, collection, lens=68.0,
                ortho=False, ortho_scale=4.3, dof_target=None, fstop=5.6):
    cam_data = bpy.data.cameras.new(name + '_data')
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 80.0
    if ortho:
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = ortho_scale
    cam = bpy.data.objects.new(name, cam_data)
    collection.objects.link(cam)
    cam.location = Vector(location)
    look_at(cam, target)
    if dof_target is not None and not ortho:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = (Vector(dof_target) - Vector(location)).length
        cam_data.dof.aperture_fstop = fstop
    return cam


def add_area_light(name, location, target, collection, energy, color,
                   size=4.0, shape='DISK'):
    ld = bpy.data.lights.new(name + '_data', type='AREA')
    ld.shape = shape
    ld.size = size
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    collection.objects.link(ob)
    ob.location = Vector(location)
    look_at(ob, target)
    return ob


def setup_world(scene, color=(0.010, 0.009, 0.008), strength=0.55):
    world = bpy.data.worlds.new('Studio_World')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (color[0], color[1], color[2], 1.0)
    bg.inputs['Strength'].default_value = strength
    scene.world = world
    return world


def setup_render(scene, samples=128, res=(1500, 1200), exposure=0.25,
                 look='AgX - Medium High Contrast'):
    scene.render.engine = 'CYCLES'
    # GPU (CUDA) if available, otherwise CPU
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'CUDA'
        prefs.refresh_devices()
        gpu_found = False
        for d in prefs.devices:
            if d.type == 'CUDA':
                d.use = True
                gpu_found = True
            else:
                d.use = False
        scene.cycles.device = 'GPU' if gpu_found else 'CPU'
    except Exception as exc:  # pragma: no cover
        print('GPU setup fallback:', exc)
        scene.cycles.device = 'CPU'

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 4
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    try:
        scene.view_settings.look = look
    except Exception:
        pass
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0


def render_view(scene, camera, filepath, res=(1500, 1200), samples=128):
    scene.camera = camera
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.cycles.samples = samples
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
