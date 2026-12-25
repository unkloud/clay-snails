"""Reusable procedural animation clips (sampled on twos by build_shot.py).

Each clip is  def fn(ctrl, t, params, rng)  where
  ctrl    ActorController for the current pose (root empty + optional armature)
  t       normalised shot time 0..1 (clips only see their own start/end)
  params  merged defaults + values from shot.yaml
  rng     deterministic random.Random seeded from the film + shot + actor

Conventions: character space is +X forward, +Y left, +Z up, front is -Y.
See scripts/anim_lib.py and scripts/rig_snails.py for the pose helpers.
"""
import math
from anim_lib import smoothstep, blink_scale

TAU = 2.0 * math.pi


def peek_curious(ctrl, t, p, rng):
    """Snail notices something above/behind it: lifts its head, reaches with both
    eye stalks, sways, and blinks twice.  Works for any rigged snail."""
    phase = p['phase']
    lift = p['lift']
    lean = p['lean']
    sway = p['sway']
    turn = p['turn']

    delay = p['delay']
    env = smoothstep(delay + 0.03, delay + 0.34, t) * (1.0 - 0.08 * smoothstep(0.82, 1.0, t))
    ang = TAU * (1.5 * t + phase)

    # gentle overall bob / rock of the whole snail
    bob = math.sin(TAU * (1.5 * t + phase + 0.12))
    root_rot = (0.7 * math.sin(TAU * (t + phase)), 0.0,
                1.4 * math.sin(TAU * (0.75 * t + phase)))
    ctrl.root_pose(
        offset=(0.0, 0.0, 0.035 * env + 0.012 * bob * env),
        rot_deg=root_rot,
        scale=(1.0, 1.0, 1.0 + 0.012 * bob * env),
    )

    # spine: mid and head lift / turn toward the stocking
    ctrl.bone_local('body_mid', x=lean * 0.35 * env + 0.7 * bob * env,
                    z=turn * 0.35 + 0.8 * math.sin(TAU * (t + phase)))
    ctrl.bone_local('body_head', x=lift * env + 1.2 * bob * env,
                    z=turn * 0.55 + 2.0 * math.sin(TAU * (t + phase + 0.08)))

    # eye stalks reach forward + sway side to side, out of phase with each other
    reach_l = 6.5 * env + 4.0 * math.sin(ang) + 1.5
    reach_r = 5.5 * env + 3.8 * math.sin(ang + 0.75) + 1.0
    side_l = sway * 0.55 * math.sin(ang + 1.0)
    side_r = -sway * 0.55 * math.sin(ang + 0.35)
    twist = 2.0 * math.sin(ang + 0.4)
    ctrl.bone_char('stalk_L_1', rx=side_l * 0.40, ry=reach_l * 0.45, rz=twist * 0.5)
    ctrl.bone_char('stalk_L_2', rx=side_l * 0.85, ry=reach_l * 0.80, rz=twist)
    ctrl.bone_char('stalk_R_1', rx=side_r * 0.40, ry=reach_r * 0.45, rz=-twist * 0.5)
    ctrl.bone_char('stalk_R_2', rx=side_r * 0.85, ry=reach_r * 0.80, rz=-twist)

    # clay blinks (vertical squash + sideways bulge on the eye bones) + tiny bob
    b = blink_scale(t, p['blink_at'], duration=0.05, squash=0.24)
    bulge = 1.0 - b
    ctrl.bone_local('eye_L', scale=(1.0 + 0.035 * math.sin(ang) + 0.14 * bulge,
                                    b, 1.0 + 0.025 * math.cos(ang) + 0.08 * bulge))
    ctrl.bone_local('eye_R', scale=(1.0 + 0.035 * math.sin(ang + 0.6) + 0.14 * bulge,
                                    b, 1.0 + 0.025 * math.cos(ang + 0.6) + 0.08 * bulge))


def idle_breath(ctrl, t, p, rng):
    """Quiet resting loop: tiny breathing bob, sleepy stalk sway, occasional blink."""
    phase = p['phase']
    amp = p['amount']
    rate = p['cycles']
    ang = TAU * (rate * t + phase)

    ctrl.root_pose(offset=(0.0, 0.0, 0.012 * amp * math.sin(ang)),
                   scale=(1.0, 1.0, 1.0 + 0.010 * amp * math.sin(ang)))
    ctrl.bone_local('body_head', x=1.2 * amp * math.sin(ang + 0.3),
                    z=1.5 * amp * math.sin(TAU * (0.5 * rate * t + phase)))
    ctrl.bone_char('stalk_L_1', rx=2.5 * amp * 0.4 * math.sin(ang + 0.7),
                   ry=2.5 * amp * 0.4 * math.sin(ang + 0.2))
    ctrl.bone_char('stalk_L_2', rx=2.5 * amp * 0.8 * math.sin(ang + 0.9),
                   ry=2.5 * amp * 0.8 * math.sin(ang + 0.4))
    ctrl.bone_char('stalk_R_1', rx=2.2 * amp * 0.4 * math.sin(ang + 1.5),
                   ry=2.2 * amp * 0.4 * math.sin(ang + 1.0))
    ctrl.bone_char('stalk_R_2', rx=2.2 * amp * 0.8 * math.sin(ang + 1.7),
                   ry=2.2 * amp * 0.8 * math.sin(ang + 1.2))
    b = blink_scale(t, p['blink_at'], duration=0.05, squash=0.24)
    bulge = 1.0 - b
    ctrl.bone_local('eye_L', scale=(1.0 + 0.14 * bulge, b, 1.0 + 0.08 * bulge))
    ctrl.bone_local('eye_R', scale=(1.0 + 0.14 * bulge, b, 1.0 + 0.08 * bulge))


def prop_wiggle(ctrl, t, p, rng):
    """Subtle squash-and-sway for a resting prop (a stocking that has just been
    filled and is settling on the table)."""
    amt = p['amount']
    ph = p['beat_phase']
    ang = TAU * (1.5 * t + ph)
    jiggle = 0.5 + 0.5 * math.sin(TAU * (2.0 * t + ph))
    settle = smoothstep(0.0, 0.18, t)
    ctrl.root_pose(
        offset=(0.0, 0.0, 0.012 * amt * math.sin(ang) * settle),
        rot_deg=(0.16 * amt * math.sin(ang + 0.7) * settle,
                 0.12 * amt * math.sin(ang + 1.9) * settle,
                 0.30 * amt * math.sin(ang) * settle),
        scale=(1.0 - 0.006 * amt * jiggle,
               1.0 + 0.008 * amt * jiggle,
               1.0 - 0.010 * amt * jiggle),
    )


CLIPS = {
    'peek_curious': {
        'fn': peek_curious,
        'description': 'Lift head toward a stocking, reach with both eye stalks, sway and blink.',
        'defaults': {
            'lift': 14.0, 'lean': 4.0, 'sway': 8.0, 'turn': 4.0,
            'delay': 0.0, 'phase': 0.0, 'blink_at': [0.36, 0.80],
        },
    },
    'idle_breath': {
        'fn': idle_breath,
        'description': 'Quiet breathing bob with sleepy eye-stalk sway and one blink.',
        'defaults': {
            'amount': 1.0, 'cycles': 1.0, 'phase': 0.0, 'blink_at': [0.62],
        },
    },
    'prop_wiggle': {
        'fn': prop_wiggle,
        'description': 'Small clay squash-and-sway for stockings or gift boxes settling in place.',
        'defaults': {'amount': 1.0, 'beat_phase': 0.0},
    },
}
