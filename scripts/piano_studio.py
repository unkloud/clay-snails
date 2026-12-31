"""Hand-sculpted clay toy upright piano, stool and metronome for Coda.

A compact two-octave (C4..B5, 14 white / 10 black keys) cherry-red clay
upright with butter-cream trim, brass accents, a moulded `CODA` nameplate,
a ticking brass-pendulum metronome and a round rose-clay pouf for Coda the
squid.  Every key is a separate object whose origin sits on the back hinge
(rotate local +X to press the front down), so key presses can be keyframed.

Units are Blender units (1 BU = 10 cm), `-Y` is the camera side, `+Z` up.
"""
import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import clay_studio as cs
import build_squid as bo
import copyright_notice as cn


# ---------------------------------------------------------------------------
# Keyboard layout
# ---------------------------------------------------------------------------

WHITE_NAMES = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
               'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5']
WHITE_W = 0.18
KEY_X0 = -WHITE_W * (len(WHITE_NAMES) - 1) / 2.0  # -1.17 for 14 keys
WHITE_TOP = 0.820
BLACK_TOP = 0.876
WHITE_TOP_Y = -1.14       # where tentacle tips touch the white keys
BLACK_TOP_Y = -1.035      # black keys sit further back
HINGE_Y = -0.86
HINGE_Z = 0.80

# black key -> (left white key name, right white key name)
BLACK_AFTER = [('C4', 'D4'), ('D4', 'E4'), ('F4', 'G4'), ('G4', 'A4'), ('A4', 'B4'),
               ('C5', 'D5'), ('D5', 'E5'), ('F5', 'G5'), ('G5', 'A5'), ('A5', 'B5')]


def note_key(name):
    """Pitch name -> keyboard info dict."""
    if name in WHITE_NAMES:
        i = WHITE_NAMES.index(name)
        return dict(name=name, kind='white', x=KEY_X0 + i * WHITE_W,
                    top_y=WHITE_TOP_Y, top_z=WHITE_TOP)
    # black: Cs4 / Ds4 ... -> boundary between white notes
    letter = name[0]
    octave = name[2:]
    left = letter + octave
    right = {'C': 'D', 'D': 'E', 'F': 'G', 'G': 'A', 'A': 'B'}[letter] + octave
    i = WHITE_NAMES.index(left)
    return dict(name=name, kind='black', x=KEY_X0 + (i + 0.5) * WHITE_W,
                top_y=BLACK_TOP_Y, top_z=BLACK_TOP)


def keyboard_info():
    return {n: note_key(n) for n in WHITE_NAMES + ['%ss%s' % (l, o) for l, o in
            [('C', '4'), ('D', '4'), ('F', '4'), ('G', '4'), ('A', '4'),
             ('C', '5'), ('D', '5'), ('F', '5'), ('G', '5'), ('A', '5')]]}


# ---------------------------------------------------------------------------
# Superellipsoid clay building blocks
# ---------------------------------------------------------------------------

def _sp(t, e):
    return math.copysign(abs(t) ** e, t)


def _superquad_verts(half, e1, e2, nu, nv, wobble=0.0, seed=0.0):
    a, b, c = half
    rings = []
    for i in range(1, nv):
        v = -0.5 * math.pi + math.pi * i / nv
        cv = _sp(math.cos(v), e1)
        sv = _sp(math.sin(v), e1)
        ring = []
        for j in range(nu):
            u = 2.0 * math.pi * j / nu
            x = a * cv * _sp(math.cos(u), e2)
            y = b * cv * _sp(math.sin(u), e2)
            z = c * sv
            if wobble:
                k = 1.0 + wobble * cs.fbm((x + seed * 0.37, y - seed * 0.21, z + seed),
                                          octaves=2, freq=1.6, offset=seed)
                x, y, z = x * k, y * k, z * k
            ring.append((x, y, z))
        rings.append(ring)
    verts = [v for ring in rings for v in ring]
    nb = len(verts)
    verts.append((0.0, 0.0, -c))
    nt = len(verts)
    verts.append((0.0, 0.0, c))
    faces = []
    for j in range(nu):
        jn = (j + 1) % nu
        faces.append((nb, jn, j))
    for i in range(len(rings) - 1):
        a0 = i * nu
        b0 = (i + 1) * nu
        for j in range(nu):
            jn = (j + 1) % nu
            faces.append((a0 + j, a0 + jn, b0 + jn, b0 + j))
    last = (len(rings) - 1) * nu
    for j in range(nu):
        jn = (j + 1) % nu
        faces.append((nt, last + j, last + jn))
    return verts, faces


def add_block(name, coll, mat, half, e1=0.24, e2=0.24, nu=28, nv=10,
              wobble=0.0, seed=0.0, location=(0.0, 0.0, 0.0),
              center_rel=(0.0, 0.0, 0.0), rotation=None, parent=None):
    """Rounded clay box (superellipsoid) with its object origin at `location`.

    Vertices are `center_rel` + superquad around the object origin, so a
    shared origin at (0,0,0) keeps procedural materials continuous across
    static piano parts, while keys / pendulums get real hinge pivots.
    """
    verts, faces = _superquad_verts(half, e1, e2, nu, nv, wobble, seed)
    cx, cy, cz = center_rel
    verts = [(x + cx, y + cy, z + cz) for (x, y, z) in verts]
    obj = cs.mesh_object(name, verts, faces, coll, mat)
    obj.location = Vector(location)
    if rotation is not None:
        obj.rotation_euler = Euler(rotation, 'XYZ')
    if parent is not None:
        obj.parent = parent
    return obj


def add_taper_block(name, coll, mat, bottom_half, top_half, height, taper=0.42,
                    e1=0.26, e2=0.26, nu=28, nv=12, location=(0, 0, 0),
                    parent=None):
    """Tapered superquad (metronome body): wider at z=-h/2, narrower at +h/2."""
    a, b, c = bottom_half[0], bottom_half[1], height / 2.0
    verts, faces = _superquad_verts((a, b, c), e1, e2, nu, nv)
    out = []
    for x, y, z in verts:
        t = (z + c) / (2.0 * c) if c > 0 else 0.0
        sx = 1.0 - (1.0 - top_half[0] / a) * t
        sy = 1.0 - (1.0 - top_half[1] / b) * t
        out.append((x * sx, y * sy, z + c))
    obj = cs.mesh_object(name, out, faces, coll, mat)
    obj.location = Vector(location)
    if parent is not None:
        obj.parent = parent
    return obj


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def _set_metal(mat, value):
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs['Metallic'].default_value = value
            return


def make_piano_materials():
    mats = {}
    stamps = [
        ((-0.52, -0.02, 1.281), (1, 0, 0), (0, 1, 0), 0.24, 0.19, 5, 0.4, 0.0),
        ((0.82, -0.746, 0.44), (1, 0, 0), (0, 0, 1), 0.24, 0.23, 5, 1.1, 1.3),
    ]
    mats['cherry'] = bo.make_clay_material(
        'Clay_Piano_Cherry', '#B44632', '#7A2A23', '#DA6C4D',
        roughness=0.46, spec=0.38, sheen=0.04,
        coarse=(5.0, 5.0, 0.24, 0.010), pebble=(28.0, 3.0, 0.14, 0.0045),
        fine=(170.0, 2.4, 0.22, 0.0022),
        stamps=stamps, stamp_bump=(0.28, 0.006),
        color_scale=(2.4, 20.0), subsurface=0.06, sub_radius=(1.0, 0.35, 0.16),
        sub_scale=0.08, seed=0.4, coat=0.26, coat_rough=0.22)
    mats['cherry_dark'] = bo.make_clay_material(
        'Clay_Piano_CherryDark', '#8B302B', '#571A1D', '#B0443A',
        roughness=0.50, spec=0.36, sheen=0.05,
        coarse=(5.0, 5.0, 0.22, 0.009), pebble=(28.0, 3.0, 0.12, 0.004),
        fine=(170.0, 2.4, 0.20, 0.002),
        color_scale=(2.6, 22.0), subsurface=0.04, seed=1.7,
        coat=0.18, coat_rough=0.26)
    mats['cream'] = bo.make_clay_material(
        'Clay_Piano_Cream', '#F3E1BD', '#D3B98D', '#FFF4DA',
        roughness=0.62, spec=0.30, sheen=0.08,
        coarse=(5.5, 4.0, 0.20, 0.008), pebble=(30.0, 2.8, 0.12, 0.004),
        fine=(175.0, 2.2, 0.20, 0.0022),
        color_scale=(3.0, 24.0), subsurface=0.08, seed=2.3, coat=0.08)
    mats['ivory'] = bo.make_clay_material(
        'Clay_Piano_IvoryKey', '#FFF6E1', '#E6D2AB', '#FFFDF6',
        roughness=0.56, spec=0.34, sheen=0.06,
        coarse=(6.0, 4.0, 0.18, 0.006), pebble=(34.0, 2.6, 0.10, 0.0035),
        fine=(180.0, 2.2, 0.18, 0.0018),
        color_scale=(3.0, 26.0), subsurface=0.10, sub_radius=(1.0, 0.55, 0.30),
        sub_scale=0.06, seed=3.1, coat=0.12, coat_rough=0.20)
    mats['ebony'] = bo.make_clay_material(
        'Clay_Piano_EbonyKey', '#2C2421', '#110D0C', '#4C3F38',
        roughness=0.50, spec=0.38, sheen=0.06,
        coarse=(6.5, 4.0, 0.18, 0.005), pebble=(36.0, 2.6, 0.10, 0.003),
        fine=(180.0, 2.2, 0.18, 0.0016),
        color_scale=(3.2, 28.0), subsurface=0.0, seed=4.2, coat=0.20,
        coat_rough=0.20)
    mats['gold'] = bo.make_clay_material(
        'Clay_Piano_Brass', '#E6B24D', '#B27C2C', '#FFD97E',
        roughness=0.42, spec=0.46, sheen=0.04,
        coarse=(6.0, 4.0, 0.16, 0.006), pebble=(32.0, 2.6, 0.10, 0.003),
        fine=(175.0, 2.2, 0.16, 0.0016),
        color_scale=(3.0, 24.0), subsurface=0.0, seed=5.0, coat=0.22,
        coat_rough=0.20)
    _set_metal(mats['gold'], 0.42)
    mats['soundboard'] = bo.make_clay_material(
        'Clay_Piano_AmberWood', '#9A6638', '#643F22', '#BE864D',
        roughness=0.58, spec=0.30, sheen=0.05,
        coarse=(4.5, 5.0, 0.26, 0.010), pebble=(22.0, 3.0, 0.16, 0.005),
        fine=(160.0, 2.4, 0.24, 0.0024),
        color_scale=(2.2, 14.0), subsurface=0.03, seed=6.4, coat=0.10)
    mats['rose'] = bo.make_clay_material(
        'Clay_Pouf_Rose', '#C97A72', '#9A514E', '#E7A29A',
        roughness=0.86, spec=0.22, sheen=0.14,
        coarse=(4.8, 4.0, 0.30, 0.011), pebble=(18.0, 3.0, 0.22, 0.006),
        fine=(165.0, 2.4, 0.26, 0.0026),
        color_scale=(2.6, 18.0), subsurface=0.06, seed=7.1)
    # floating clay note colours
    mats['note_cream'] = bo.make_clay_material(
        'Clay_Note_Cream', '#FFE9B0', '#D8B56A', '#FFF5D8',
        roughness=0.68, spec=0.28, sheen=0.10,
        coarse=(7.0, 3.0, 0.16, 0.005), pebble=None,
        fine=(170.0, 2.2, 0.16, 0.0018),
        color_scale=(4.0, 20.0), subsurface=0.08, seed=8.0,
        emission='#FFDFA0', emission_strength=0.16)
    mats['note_coral'] = bo.make_clay_material(
        'Clay_Note_Coral', '#F58C6B', '#C85F46', '#FFB79B',
        roughness=0.66, spec=0.28, sheen=0.10,
        coarse=(7.0, 3.0, 0.16, 0.005), pebble=None,
        fine=(170.0, 2.2, 0.16, 0.0018),
        color_scale=(4.0, 20.0), subsurface=0.08, seed=9.2,
        emission='#FF9C7C', emission_strength=0.14)
    mats['note_gold'] = bo.make_clay_material(
        'Clay_Note_Gold', '#FFD56B', '#D39E3A', '#FFF0B0',
        roughness=0.64, spec=0.30, sheen=0.10,
        coarse=(7.0, 3.0, 0.16, 0.005), pebble=None,
        fine=(170.0, 2.2, 0.16, 0.0018),
        color_scale=(4.0, 20.0), subsurface=0.06, seed=10.4,
        emission='#FFD27A', emission_strength=0.18)
    return mats


# ---------------------------------------------------------------------------
# Piano, keys, metronome, pouf
# ---------------------------------------------------------------------------

def build_piano(scene, origin=(0.0, 0.0, 0.0)):
    """Build the whole clay piano set.  Returns a dict with roots / keys / mats."""
    t0 = __import__('time').time()
    coll = cs.new_collection('prop_piano', scene)
    root = bpy.data.objects.new('Piano_Root', None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    root.location = Vector(origin)
    coll.objects.link(root)

    mats = make_piano_materials()

    def block(name, mat, center, half, e1=0.24, e2=0.24, nu=28, nv=10,
              wobble=0.0, seed=0.0, center_world=None):
        # static parts all share origin (0,0,0) so the clay stamps stay put
        return add_block(name, coll, mats[mat], half, e1=e1, e2=e2, nu=nu, nv=nv,
                         wobble=wobble, seed=seed, location=(0, 0, 0),
                         center_rel=center, parent=root)

    # ---- main cherry case ---------------------------------------------------
    block('Piano_LowerCase', 'cherry', (0.0, -0.36, 0.445), (1.50, 0.36, 0.235),
          e1=0.20, e2=0.20, nu=40, nv=12, wobble=0.008, seed=1.0)
    block('Piano_Plinth', 'cherry_dark', (0.0, -0.36, 0.158), (1.545, 0.385, 0.052),
          e1=0.22, e2=0.22, nu=36, nv=8, wobble=0.006, seed=2.0)
    block('Piano_UpperCase', 'cherry', (0.0, -0.355, 1.065), (1.50, 0.385, 0.175),
          e1=0.22, e2=0.20, nu=40, nv=12, wobble=0.008, seed=3.0)
    block('Piano_TopLid', 'cherry_dark', (0.0, -0.385, 1.250), (1.575, 0.445, 0.037),
          e1=0.27, e2=0.23, nu=40, nv=10, wobble=0.008, seed=4.0)

    # cream + brass trims
    block('Piano_LidInlay', 'cream', (0.0, -0.822, 1.248), (1.24, 0.022, 0.018),
          e1=0.42, e2=0.42, nu=28, nv=8)
    block('Piano_LidSideL', 'cream', (1.545, -0.385, 1.248), (0.022, 0.36, 0.016),
          e1=0.42, e2=0.42, nu=24, nv=8)
    block('Piano_LidSideR', 'cream', (-1.545, -0.385, 1.248), (0.022, 0.36, 0.016),
          e1=0.42, e2=0.42, nu=24, nv=8)
    block('Piano_BellyRail', 'cream', (0.0, -0.728, 0.238), (1.30, 0.020, 0.018),
          e1=0.40, e2=0.40, nu=28, nv=8)

    # lower decorative panel
    block('Piano_LowerInlay', 'cream', (0.0, -0.724, 0.445), (1.20, 0.016, 0.135),
          e1=0.26, e2=0.26, nu=32, nv=10)
    block('Piano_LowerPanel', 'cherry_dark', (0.0, -0.733, 0.445), (1.115, 0.014, 0.092),
          e1=0.26, e2=0.26, nu=32, nv=10)
    for k, gx in enumerate((-0.82, -0.41, 0.41, 0.82)):
        block(f'Piano_PanelBead_{k+1}', 'gold', (gx, -0.742, 0.445),
              (0.052, 0.016, 0.052), e1=0.55, e2=0.55, nu=18, nv=8)

    # keybed + cheek blocks + fallboard
    block('Piano_Keybed', 'cherry_dark', (0.0, -1.095, 0.712), (1.50, 0.405, 0.052),
          e1=0.22, e2=0.22, nu=40, nv=10, wobble=0.006, seed=5.0)
    block('Piano_KeybedLip', 'cream', (0.0, -1.488, 0.722), (1.34, 0.020, 0.020),
          e1=0.42, e2=0.42, nu=28, nv=8)
    for sgn, tag in ((1.0, 'L'), (-1.0, 'R')):
        block(f'Piano_Cheek_{tag}', 'cherry', (sgn * 1.405, -1.105, 0.895),
              (0.095, 0.385, 0.145), e1=0.30, e2=0.28, nu=26, nv=10,
              wobble=0.006, seed=6.0 + sgn)
    block('Piano_Fallboard', 'cherry_dark', (0.0, -0.802, 0.888), (1.295, 0.052, 0.115),
          e1=0.22, e2=0.22, nu=34, nv=10)
    block('Piano_FallRail', 'gold', (0.0, -0.856, 0.806), (1.20, 0.012, 0.012),
          e1=0.42, e2=0.42, nu=28, nv=8)

    # raised gold clay nameplate on the lower front panel (always readable
    # from the camera, clear of the tentacles playing on the keys)
    curve = bpy.data.curves.new('Piano_Logo_curve', 'FONT')
    curve.body = 'CODA'
    curve.size = 0.132
    curve.space_character = 1.08
    curve.extrude = 0.014
    curve.bevel_depth = 0.0035
    curve.bevel_resolution = 2
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.resolution_u = 8
    curve.materials.append(mats['gold'])
    logo = bpy.data.objects.new('Piano_Logo', curve)
    coll.objects.link(logo)
    logo.location = (0.0, -0.762, 0.442)
    logo.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    logo.parent = root

    # front legs under the keybed + little brass bun feet, hidden rear pads
    for i, fx in enumerate((1.31, -1.31)):
        block(f'Piano_FrontLeg_{i+1}', 'cherry_dark', (fx, -1.30, 0.385),
              (0.090, 0.090, 0.305), e1=0.34, e2=0.34, nu=24, nv=10,
              wobble=0.006, seed=7.0 + i)
        block(f'Piano_FrontCollar_{i+1}', 'gold', (fx, -1.30, 0.115),
              (0.110, 0.110, 0.032), e1=0.40, e2=0.40, nu=22, nv=8)
        block(f'Piano_FrontFoot_{i+1}', 'cherry_dark', (fx, -1.30, 0.060),
              (0.125, 0.125, 0.060), e1=0.50, e2=0.50, nu=22, nv=8)
    for i, fx in enumerate((1.26, -1.26)):
        block(f'Piano_RearFoot_{i+1}', 'cherry_dark', (fx, -0.17, 0.075),
              (0.120, 0.120, 0.075), e1=0.50, e2=0.50, nu=22, nv=8)
    block('Piano_PedalBox', 'cherry_dark', (0.0, -0.97, 0.112), (0.26, 0.115, 0.045),
          e1=0.30, e2=0.30, nu=24, nv=8)
    for k, px in enumerate((-0.14, 0.0, 0.14)):
        block(f'Piano_Pedal_{k+1}', 'gold', (px, -1.115, 0.095), (0.038, 0.135, 0.024),
              e1=0.36, e2=0.36, nu=20, nv=8)

    # ---- keys ---------------------------------------------------------------
    keys = {}
    for name in WHITE_NAMES:
        info = note_key(name)
        pivot = (info['x'], HINGE_Y, HINGE_Z)
        cen_w = (info['x'], HINGE_Y - 0.285, WHITE_TOP - 0.030)
        # use a shared hinge origin: local center is relative to pivot
        key = add_block(f'Piano_Key_{name}', coll, mats['ivory'],
                        (0.083, 0.285, 0.030), e1=0.18, e2=0.18, nu=24, nv=8,
                        location=pivot, center_rel=(0.0, -0.285, WHITE_TOP - 0.030 - HINGE_Z),
                        parent=root)
        key['pitch'] = name
        key['kind'] = 'white'
        key['rest_z'] = 0.0
        keys[name] = key
    for l, r in BLACK_AFTER:
        info_l = note_key(l)
        info_r = note_key(r)
        bx = 0.5 * (info_l['x'] + info_r['x'])
        info = note_key(l[0] + 's' + l[1])
        pivot = (bx, HINGE_Y, HINGE_Z)
        key = add_block(f'Piano_Key_{info["name"]}', coll, mats['ebony'],
                        (0.052, 0.170, 0.041), e1=0.18, e2=0.18, nu=22, nv=8,
                        location=pivot, center_rel=(0.0, -0.170, BLACK_TOP - 0.041 - HINGE_Z),
                        parent=root)
        key['pitch'] = info['name']
        key['kind'] = 'black'
        keys[info['name']] = key

    # ---- metronome (top-left back corner) -----------------------------------
    mx, my = -1.16, 0.0
    base_z = 1.286
    add_taper_block('Metronome_Body', coll, mats['cream'],
                    bottom_half=(0.126, 0.112), top_half=(0.060, 0.068),
                    height=0.40, taper=0.42, e1=0.28, e2=0.28, nu=28, nv=12,
                    location=(mx, my, base_z), parent=root)
    block('Metronome_Foot', 'cherry_dark', (mx, my, base_z + 0.016),
          (0.142, 0.128, 0.022), e1=0.30, e2=0.30, nu=24, nv=8)
    block('Metronome_Scale', 'cherry_dark', (mx, my - 0.118, base_z + 0.155),
          (0.040, 0.010, 0.125), e1=0.30, e2=0.30, nu=20, nv=8)
    block('Metronome_Cap', 'gold', (mx, my, base_z + 0.405),
          (0.066, 0.074, 0.020), e1=0.36, e2=0.36, nu=22, nv=8)
    pend = bpy.data.objects.new('Metronome_Pendulum', None)
    pend.empty_display_type = 'PLAIN_AXES'
    pend.empty_display_size = 0.12
    pend.location = (mx, my - 0.132, base_z + 0.095)
    coll.objects.link(pend)
    pend.parent = root

    def add_pend_part(name, mat, half, center_rel, e=0.30, nu=16, nv=8):
        return add_block(name, coll, mats[mat], half, e1=e, e2=e, nu=nu, nv=nv,
                         location=(0, 0, 0), center_rel=center_rel, parent=pend)

    add_pend_part('Metronome_Rod', 'gold', (0.010, 0.012, 0.170), (0.0, 0.0, 0.160), e=0.35)
    add_pend_part('Metronome_Weight', 'cherry', (0.040, 0.022, 0.056), (0.0, -0.004, 0.185), e=0.34)
    add_pend_part('Metronome_WeightBead', 'gold', (0.017, 0.026, 0.017), (0.0, -0.010, 0.185), e=0.5)

    # ---- rose pouf for Coda -------------------------------------------------
    pouf = bpy.data.objects.new('Pouf_Root', None)
    pouf.empty_display_type = 'PLAIN_AXES'
    pouf.empty_display_size = 0.3
    coll.objects.link(pouf)
    pouf.parent = root
    add_block('Pouf_Cushion', coll, mats['rose'], (0.62, 0.62, 0.115),
              e1=0.58, e2=0.58, nu=40, nv=14, wobble=0.010, seed=11.0,
              location=(0, 0, 0), center_rel=(0.30, 0.66, 0.345),
              parent=pouf)
    add_block('Pouf_Base', coll, mats['cherry_dark'], (0.48, 0.48, 0.16),
              e1=0.5, e2=0.5, nu=32, nv=10, wobble=0.006, seed=12.0,
              location=(0, 0, 0), center_rel=(0.30, 0.66, 0.19),
              parent=pouf)
    # tiny brass tassels at the cushion seam
    for k, ang in enumerate((25.0, 95.0, 155.0, 215.0, 275.0, 335.0)):
        a = math.radians(ang)
        add_block(f'Pouf_Tassel_{k+1}', coll, mats['gold'], (0.030, 0.030, 0.055),
                  e1=0.5, e2=0.5, nu=16, nv=8, location=(0, 0, 0),
                  center_rel=(0.30 + 0.615 * math.cos(a), 0.66 + 0.615 * math.sin(a), 0.285),
                  parent=pouf)

    for ob in coll.all_objects:
        if ob.type in ('MESH', 'FONT'):
            ob['finish'] = 'hand-worked clay'
    cn.stamp_collection(coll, 'Piano')

    print(f'[piano] built {len([o for o in coll.all_objects if o.type == "MESH"])} meshes, '
          f'{len(keys)} keys in {__import__("time").time() - t0:.2f}s')
    return {'collection': coll, 'root': root, 'materials': mats,
            'keys': keys, 'pendulum': pend, 'pouf': pouf}


# ---------------------------------------------------------------------------
# Floating clay music notes
# ---------------------------------------------------------------------------

def _ellipsoid_verts(rx, ry, rz, nu=18, nv=10):
    return _superquad_verts((rx, ry, rz), 0.85, 0.85, nu, nv)


def _build_note_object(name, coll, mat, parts):
    """Merge [(verts, faces, (tx,ty,tz), (rx,ry,rz))] into one closed mesh."""
    verts, faces = [], []
    for pv, pf, loc, rot in parts:
        base = len(verts)
        e = Euler(rot, 'XYZ').to_matrix() if rot else None
        for (x, y, z) in pv:
            v = Vector((x, y, z))
            if e is not None:
                v = e @ v
            verts.append((v.x + loc[0], v.y + loc[1], v.z + loc[2]))
        for f in pf:
            faces.append(tuple(base + i for i in f))
    return cs.mesh_object(name, verts, faces, coll, mat)


def build_note_meshes(scene, mats):
    """Three tiny clay music-note objects (origin at the note head centre)."""
    t0 = __import__('time').time()
    coll = cs.new_collection('clay_notes', scene)

    def e_part(rx, ry, rz, loc, rot=(0, 0, 0), nu=14, nv=8):
        pv, pf = _ellipsoid_verts(rx, ry, rz, nu, nv)
        return (pv, pf, loc, rot)

    notes = {}
    # quarter note: head + stem
    notes['quarter'] = _build_note_object(
        'Coda_Beat_Quarter', coll, mats['note_cream'], [
            e_part(0.125, 0.090, 0.055, (0, 0, 0), (0, 0, -0.36), 20, 10),
            e_part(0.025, 0.028, 0.255, (0.092, 0.0, 0.235), (0, 0.06, 0), 12, 8),
        ])
    # eighth note: head + stem + little clay flag
    notes['eighth'] = _build_note_object(
        'Coda_Beat_Eighth', coll, mats['note_gold'], [
            e_part(0.125, 0.090, 0.055, (0, 0, 0), (0, 0, -0.36), 20, 10),
            e_part(0.025, 0.028, 0.255, (0.092, 0.0, 0.235), (0, 0.06, 0), 12, 8),
            e_part(0.115, 0.030, 0.045, (0.178, 0.0, 0.430), (0, 0.55, 0.18), 14, 8),
            e_part(0.032, 0.028, 0.105, (0.250, 0.0, 0.345), (0, -0.55, 0.30), 12, 8),
        ])
    # beamed pair
    notes['beamed'] = _build_note_object(
        'Coda_Beat_Beamed', coll, mats['note_coral'], [
            e_part(0.125, 0.090, 0.055, (0.0, 0.0, 0.0), (0, 0, -0.36), 20, 10),
            e_part(0.125, 0.090, 0.055, (0.36, 0.0, 0.07), (0, 0, -0.36), 20, 10),
            e_part(0.025, 0.028, 0.255, (0.092, 0.0, 0.235), (0, 0.06, 0), 12, 8),
            e_part(0.025, 0.028, 0.255, (0.452, 0.0, 0.305), (0, 0.06, 0), 12, 8),
            e_part(0.225, 0.032, 0.052, (0.272, 0.0, 0.475), (0, 0.12, 0.0), 16, 8),
        ])
    for key, ob in notes.items():
        ob['part'] = 'clay_note'
    print(f'[piano] built {len(notes)} clay-note meshes in {__import__("time").time() - t0:.2f}s')
    return notes, coll
