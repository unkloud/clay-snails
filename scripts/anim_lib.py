"""Stop-motion pose baking helpers.

Animations in clay-snails are procedural: each clip is sampled at `pose_rate`
(12 poses/s by default) and every channel is keyed with CONSTANT interpolation,
so at 24 fps every pose is held for two frames ("on twos").  The same bakers
also add the tiny camera and light "boil" that sells hand-shot stop motion.
"""
import math
import random
from mathutils import Vector, Euler, Quaternion


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a))
    return t * t * (3.0 - 2.0 * t)


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def blink_scale(t, blink_at, duration=0.07, squash=0.14):
    """Vertical scale (0..1) for a quick clay eyeball squash-blink."""
    s = 1.0
    for b in blink_at:
        d = abs(t - b)
        if d < duration:
            k = 1.0 - d / duration
            s = min(s, 1.0 - (1.0 - squash) * k)
    return s


def iter_fcurves(action):
    if action is None:
        return []
    fcs = []
    try:
        if hasattr(action, 'fcurves') and len(action.fcurves):
            fcs = list(action.fcurves)
    except Exception:
        fcs = []
    if not fcs:
        try:
            for layer in action.layers:
                for strip in layer.strips:
                    for cbag in getattr(strip, 'channelbags', []):
                        fcs += list(cbag.fcurves)
        except Exception:
            pass
    return fcs


def force_constant_interpolation(id_block, label=''):
    ad = getattr(id_block, 'animation_data', None)
    if ad is None or ad.action is None:
        return
    fcs = iter_fcurves(ad.action)
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
        fc.update()
    if not fcs:
        print(f'[anim] warning: no F-Curves found on {label or id_block.name}')


class ActorController:
    """Applies one clip pose to an actor (root empty + optional armature) and keys it."""

    def __init__(self, actor_id, root, armature, base_loc, base_rot_euler,
                 base_scale, seed=0):
        self.actor_id = actor_id
        self.root = root
        self.arm = armature
        self.base_loc = Vector(base_loc)
        self.base_rot = Vector(base_rot_euler)
        self.base_scale = Vector(base_scale)
        self.rng = random.Random(seed)

        self.rest = {}
        self.bone_names = []
        if armature is not None:
            for b in armature.data.bones:
                self.rest[b.name] = b.matrix_local.to_3x3().copy()
                self.bone_names.append(b.name)

        self.frame = 0
        self.t = 0.0
        self.cur_root_loc = self.base_loc.copy()
        self.cur_root_rot = self.base_rot.copy()
        self.cur_root_scale = self.base_scale.copy()
        self.cur_bones = {}

    # ---- clip-facing API -----------------------------------------------------
    def begin_pose(self, frame, pose_index, n_poses):
        self.frame = frame
        self.t = 0.0 if n_poses <= 1 else pose_index / (n_poses - 1)
        self.cur_root_loc = self.base_loc.copy()
        self.cur_root_rot = self.base_rot.copy()
        self.cur_root_scale = self.base_scale.copy()
        self.cur_bones = {bn: (Quaternion((1.0, 0.0, 0.0, 0.0)), Vector((1.0, 1.0, 1.0)))
                          for bn in self.bone_names}

    def root_pose(self, offset=None, rot_deg=None, scale=None):
        """Offsets relative to the actor's placement in shot.yaml."""
        if offset is not None:
            self.cur_root_loc = self.base_loc + Vector(offset)
        if rot_deg is not None:
            self.cur_root_rot = self.base_rot + Vector([math.radians(a) for a in rot_deg])
        if scale is not None:
            s = Vector(scale) if hasattr(scale, '__len__') else Vector((scale, scale, scale))
            self.cur_root_scale = Vector((self.base_scale[i] * s[i] for i in range(3)))

    def bone_local(self, name, x=0.0, y=0.0, z=0.0, scale=None):
        """Rotate about the bone's own local axes (degrees)."""
        if name not in self.rest:
            return
        R = Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ').to_matrix()
        self.cur_bones[name] = (R.to_quaternion(),
                                Vector(scale) if scale is not None else Vector((1.0, 1.0, 1.0)))

    def bone_char(self, name, rx=0.0, ry=0.0, rz=0.0, scale=None):
        """Rotate about character-space axes (degrees): X = +left, Y = +back, Z = +up."""
        if name not in self.rest:
            return
        R = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix()
        rest = self.rest[name]
        q = (rest.inverted() @ R @ rest).to_quaternion()
        self.cur_bones[name] = (q, Vector(scale) if scale is not None else Vector((1.0, 1.0, 1.0)))

    def commit(self):
        f = self.frame
        root = self.root
        root.location = self.cur_root_loc
        root.rotation_mode = 'XYZ'
        root.rotation_euler = self.cur_root_rot
        root.scale = self.cur_root_scale
        root.keyframe_insert('location', frame=f)
        root.keyframe_insert('rotation_euler', frame=f)
        root.keyframe_insert('scale', frame=f)
        if self.arm is not None:
            for bn, (q, sc) in self.cur_bones.items():
                pb = self.arm.pose.bones.get(bn)
                if pb is None:
                    continue
                pb.rotation_mode = 'QUATERNION'
                pb.rotation_quaternion = q
                pb.scale = sc
                pb.keyframe_insert('rotation_quaternion', frame=f)
                pb.keyframe_insert('scale', frame=f)


def bake_actor_clip(ctrl, clip_fn, params, pose_frames, seed=0):
    rng = random.Random(seed)
    n = len(pose_frames)
    for idx, f in enumerate(pose_frames):
        ctrl.begin_pose(f, idx, n)
        clip_fn(ctrl, ctrl.t, params, rng)
        ctrl.commit()
    force_constant_interpolation(ctrl.root, f'{ctrl.actor_id}_Root')
    if ctrl.arm is not None:
        force_constant_interpolation(ctrl.arm, f'{ctrl.actor_id}_Rig')


def bake_camera(camera, cam_cfg, pose_frames, boil_loc=0.0, boil_rot_deg=0.0, seed=0):
    rng = random.Random(seed)
    loc0 = Vector(cam_cfg['location'])
    loc1 = Vector(cam_cfg.get('end_location', loc0))
    tgt0 = Vector(cam_cfg['target'])
    tgt1 = Vector(cam_cfg.get('end_target', tgt0))
    focus0 = Vector(cam_cfg.get('focus', tgt0))
    focus1 = Vector(cam_cfg.get('end_focus', cam_cfg.get('focus', tgt1)))
    if not cam_cfg.get('move', True):
        loc1, tgt1, focus1 = loc0, tgt0, focus0
    n = len(pose_frames)
    camera.rotation_mode = 'XYZ'
    for idx, f in enumerate(pose_frames):
        t = 0.0 if n <= 1 else idx / (n - 1)
        e = ease_in_out(t) if cam_cfg.get('ease', True) else t
        loc = loc0.lerp(loc1, e)
        tgt = tgt0.lerp(tgt1, e)
        focus = focus0.lerp(focus1, e)
        if boil_loc:
            loc = loc + Vector((rng.uniform(-1, 1) * boil_loc,
                                rng.uniform(-1, 1) * boil_loc * 0.6,
                                rng.uniform(-1, 1) * boil_loc * 0.5))
        d = tgt - loc
        eul = d.to_track_quat('-Z', 'Y').to_euler('XYZ')
        if boil_rot_deg:
            eul.x += math.radians(rng.uniform(-1, 1) * boil_rot_deg)
            eul.y += math.radians(rng.uniform(-1, 1) * boil_rot_deg * 0.5)
            eul.z += math.radians(rng.uniform(-1, 1) * boil_rot_deg * 0.4)
        camera.location = loc
        camera.rotation_euler = eul
        camera.keyframe_insert('location', frame=f)
        camera.keyframe_insert('rotation_euler', frame=f)
        if camera.data.dof.use_dof:
            camera.data.dof.focus_distance = max(0.1, (focus - loc).length)
            camera.data.keyframe_insert('dof.focus_distance', frame=f)
    force_constant_interpolation(camera, 'Camera')
    force_constant_interpolation(camera.data, 'CameraData')


def bake_lights(lights, pose_frames, flicker=0.0, seed=0):
    """lights: [(light_object, base_energy), ...]."""
    if flicker <= 0.0:
        return
    n = len(pose_frames)
    for li, (light, base_energy) in enumerate(lights):
        rng = random.Random(seed + 101 * (li + 1))
        for idx, f in enumerate(pose_frames):
            t = 0.0 if n <= 1 else idx / (n - 1)
            drift = 0.55 * math.sin(2.0 * math.pi * 0.6 * t + li * 1.7)
            jitter = 0.45 * rng.uniform(-1, 1)
            light.data.energy = base_energy * (1.0 + flicker * (drift + jitter))
            light.data.keyframe_insert('energy', frame=f)
        force_constant_interpolation(light.data, f'Light_{light.name}')
