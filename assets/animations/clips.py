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


def penguin_akimbo(ctrl, t, p, rng):
    """Wobble's bouncy akimbo strut: rocks side to side on his clogs, pumps his
    elbows, chatters his lower jaw like a glib talker, flaps the fish tail,
    waggles his eyebrows and blinks.  Built for the penguin rig (char_wobble);
    unknown bones are ignored, so the root bounce still works on any character."""
    amt = p['amount']
    ph = p['phase']
    rate = p['strut_rate']
    flop = p['fish_flop']
    ang = TAU * (rate * t + ph)
    side = math.sin(ang)
    bounce = 0.5 - 0.5 * math.cos(2.0 * ang)          # two little hops per cycle
    lag = math.sin(ang - 0.5)

    ctrl.root_pose(
        offset=(0.055 * amt * side, 0.0, 0.050 * amt * bounce),
        rot_deg=(0.0, 2.4 * amt * side, 2.8 * amt * lag),
        scale=(1.0 + 0.012 * amt * bounce, 1.0 + 0.012 * amt * bounce,
               1.0 - 0.014 * amt * bounce),
    )

    # torso + head: counter-rocking pear body, bobbling head
    ctrl.bone_char('hips', ry=3.6 * amt * side, rz=2.2 * amt * lag)
    ctrl.bone_char('spine', ry=-2.4 * amt * side, rz=-2.6 * amt * lag)
    ctrl.bone_char('chest', ry=3.2 * amt * lag, rz=5.0 * amt * math.sin(ang + 0.25))
    ctrl.bone_char('neck', ry=-2.4 * amt * math.sin(ang + 0.35), rz=-2.0 * amt * lag)
    ctrl.bone_char('head', rx=3.0 * amt * math.sin(2.0 * ang + 0.5),
                   ry=5.5 * amt * math.sin(ang + 0.55),
                   rz=4.0 * amt * math.sin(ang + 0.85))

    # akimbo flippers (paddles only): alternating elbow pumps, tips stay on the hips
    pump_l = 0.5 + 0.5 * math.sin(2.0 * ang + 0.4)
    pump_r = 0.5 + 0.5 * math.sin(2.0 * ang + 0.4 + math.pi)
    ctrl.bone_char('flipper_L_upper', ry=-amt * (4.0 + 9.5 * pump_l), rz=3.5 * amt * pump_l)
    ctrl.bone_char('flipper_L_lower', ry=amt * (1.0 + 5.5 * pump_l), rz=-2.5 * amt * side,
                   rx=2.5 * amt * math.sin(2.0 * ang - 0.5))
    ctrl.bone_char('flipper_R_upper', ry=amt * (4.0 + 9.5 * pump_r), rz=-3.5 * amt * pump_r)
    ctrl.bone_char('flipper_R_lower', ry=-amt * (1.0 + 5.5 * pump_r), rz=-2.5 * amt * side,
                   rx=-2.5 * amt * math.sin(2.0 * ang - 0.5))

    # stubby legs + oversized clogs: tiny marching kicks on every hop
    kick_l = max(0.0, math.sin(ang))
    kick_r = max(0.0, -math.sin(ang))
    ctrl.bone_char('leg_L', rx=-7.0 * amt * kick_l, ry=2.0 * amt * side)
    ctrl.bone_char('foot_L', rx=9.0 * amt * kick_l)
    ctrl.bone_char('leg_R', rx=-7.0 * amt * kick_r, ry=2.0 * amt * side)
    ctrl.bone_char('foot_R', rx=9.0 * amt * kick_r)

    # upper beak bobs; the lower jaw chatters away like a smooth-talking huckster
    brow_up = 0.5 + 0.5 * math.sin(2.0 * ang + 0.1)
    ctrl.bone_char('beak', rx=1.8 * amt * math.sin(2.0 * ang + 0.2),
                   ry=2.2 * amt * lag)
    talk = 0.62 * math.sin(3.0 * ang + 0.4) + 0.38 * math.sin(2.0 * ang - 0.7)
    ctrl.bone_char('jaw', rx=amt * (4.2 + 5.2 * talk + 2.2 * brow_up),
                   ry=amt * (1.8 + 2.6 * math.sin(2.0 * ang + 0.9) + 1.4 * side),
                   rz=1.6 * amt * lag)

    # the little fish flaps along
    ctrl.bone_char('fish', ry=12.0 * amt * flop * math.sin(2.0 * ang - 0.9),
                   rz=8.0 * amt * flop * math.sin(ang + 0.3))

    # separate clay sunglasses bounce on their own bone (and slip a little on every hop)
    ctrl.bone_char('glasses', rx=2.6 * amt * math.sin(2.0 * ang - 0.55),
                   ry=2.4 * amt * math.sin(ang - 0.35) + 1.6 * amt * math.sin(2.0 * ang + 0.7),
                   rz=1.4 * amt * lag)

    # cowlick, tail, brows
    ctrl.bone_char('tuft', rx=5.0 * amt * math.sin(ang - 0.8),
                   ry=8.0 * amt * math.sin(2.0 * ang - 0.6))
    ctrl.bone_char('tail', rx=4.0 * amt * math.sin(2.0 * ang - 0.5),
                   rz=7.0 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('brow_L', ry=-amt * (2.0 + 7.0 * brow_up), rz=2.0 * amt * side)
    ctrl.bone_char('brow_R', ry=amt * (2.0 + 5.0 * (1.0 - brow_up)), rz=2.0 * amt * side)

    # clay blinks (squash the eye bones vertically) + eyelid accents
    b = blink_scale(t, p['blink_at'], duration=0.055, squash=0.16)
    bulge = 1.0 - b
    ctrl.bone_char('eye_L', scale=(1.0 + 0.12 * bulge, 1.0, b))
    ctrl.bone_char('eye_R', scale=(1.0 + 0.10 * bulge, 1.0, b))
    ctrl.bone_char('lid_L', rx=15.0 * bulge - 3.0 * amt * math.sin(2.0 * ang))
    ctrl.bone_char('lid_R', rx=10.0 * bulge + 5.0 * amt * math.sin(2.0 * ang + 0.9))


def _burst_pulse(t_sec, times, width=0.11):
    """Short anticipation/spit pulse around each glyph emission time."""
    v = 0.0
    for tt in times or []:
        d = abs(t_sec - tt)
        if d < width:
            v = max(v, (1.0 - d / width) ** 1.5)
    return v


def penguin_waddle_walk(ctrl, t, p, rng):
    """Wobble walks with real planted steps (solved by walk_ik.py) while rolling
    side to side, counter-twisting his torso/head and spitting comic swear
    glyphs: every burst opens the jaw wide, snaps the head back and flares the
    akimbo elbows.  Legs and feet are intentionally left at rest here."""
    amt = p['amount']
    ph = p['phase']
    travel = p['travel']
    flop = p['fish_flop']
    duration = p.get('shot_duration', 5.0)
    t_sec = t * duration
    burst = _burst_pulse(t_sec, p.get('rant_at'), width=p.get('burst_width', 0.13))

    # one full body-wave per step; left and right steps are pi apart
    ang = TAU * (t_sec / float(p.get('step_period', 0.625)) + ph)
    side = math.sin(ang)
    lag = math.sin(ang - 0.5)
    step_cos = math.cos(ang)

    ctrl.root_pose(
        offset=(travel * (t - 0.5), 0.055 * amt * math.sin(ang + 0.6), 0.0),
        rot_deg=(-2.2 * amt * burst,
                 3.6 * amt * math.sin(ang + 0.2),
                 3.0 * amt * math.sin(ang - 0.4)),
        scale=(1.0 + 0.012 * burst, 1.0, 1.0 - 0.016 * burst),
    )

    # pelvis twists with the leading foot; spine/chest counter-twist, head
    # stabilises with a lag and snaps back when he spits
    ctrl.bone_char('hips', ry=3.6 * amt * side, rz=5.0 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('spine', ry=-2.8 * amt * math.sin(ang + 0.2),
                   rz=-4.0 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('chest', ry=2.4 * amt * math.sin(ang - 0.3),
                   rz=3.2 * amt * math.sin(ang + 0.8))
    ctrl.bone_char('neck', ry=-2.0 * amt * math.sin(ang + 0.35) - 3.2 * burst,
                   rz=-2.0 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('head', rx=2.4 * amt * math.cos(2.0 * ang + 0.5) - 6.5 * burst,
                   ry=4.0 * amt * math.sin(ang + 0.55) - 2.5 * burst,
                   rz=-2.6 * amt * math.sin(ang + 0.85))

    # akimbo flippers: contralateral elbow pumps, tips stay near the hips
    pump_l = 0.5 + 0.5 * math.sin(ang)
    pump_r = 0.5 + 0.5 * math.sin(ang + math.pi)
    ctrl.bone_char('flipper_L_upper', ry=-amt * (4.0 + 9.0 * pump_l + 5.0 * burst),
                   rz=3.5 * amt * pump_l)
    ctrl.bone_char('flipper_L_lower', ry=amt * (1.0 + 5.5 * pump_l),
                   rz=-2.5 * amt * side, rx=2.5 * amt * step_cos)
    ctrl.bone_char('flipper_R_upper', ry=amt * (4.0 + 9.0 * pump_r + 5.0 * burst),
                   rz=-3.5 * amt * pump_r)
    ctrl.bone_char('flipper_R_lower', ry=-amt * (1.0 + 5.5 * pump_r),
                   rz=-2.5 * amt * side, rx=-2.5 * amt * step_cos)

    # jaw snaps wide open on each glyph, chatters in between
    talk = 0.62 * math.sin(3.0 * ang + 0.4) + 0.38 * math.sin(2.0 * ang - 0.7)
    ctrl.bone_char('beak', rx=1.6 * amt * math.sin(2.0 * ang + 0.2) - 4.0 * burst,
                   ry=2.2 * amt * lag)
    ctrl.bone_char('jaw', rx=amt * (4.0 + 3.6 * talk) + 14.0 * burst,
                   ry=amt * (1.8 + 2.4 * math.sin(2.0 * ang + 0.9) + 1.4 * side),
                   rz=1.8 * amt * lag)

    # fish, sunglasses, cowlick, tail, brows
    ctrl.bone_char('fish', ry=13.0 * amt * flop * math.sin(2.0 * ang - 0.9) + 8.0 * burst,
                   rz=8.0 * amt * flop * math.sin(ang + 0.3))
    ctrl.bone_char('glasses', rx=2.8 * amt * math.sin(2.0 * ang - 0.55) + 3.5 * burst,
                   ry=2.4 * amt * math.sin(ang - 0.35) + 1.6 * amt * math.sin(2.0 * ang + 0.7),
                   rz=1.4 * amt * lag)
    ctrl.bone_char('tuft', rx=5.2 * amt * math.sin(ang - 0.8) - 6.0 * burst,
                   ry=8.0 * amt * math.sin(2.0 * ang - 0.6))
    ctrl.bone_char('tail', rx=4.0 * amt * math.sin(2.0 * ang - 0.5),
                   rz=7.5 * amt * math.sin(ang + 0.4))
    brow_up = 0.5 + 0.5 * math.sin(ang + 0.1)
    ctrl.bone_char('brow_L', ry=-amt * (2.0 + 7.0 * brow_up) - 4.0 * burst,
                   rz=2.0 * amt * side)
    ctrl.bone_char('brow_R', ry=amt * (2.0 + 5.0 * (1.0 - brow_up)) + 3.0 * burst,
                   rz=2.0 * amt * side)

    # clay blinks (squash the eye bones vertically) + eyelid accents
    b = blink_scale(t, p['blink_at'], duration=0.055, squash=0.16)
    bulge = 1.0 - b
    ctrl.bone_char('eye_L', scale=(1.0 + 0.12 * bulge, 1.0, b))
    ctrl.bone_char('eye_R', scale=(1.0 + 0.10 * bulge, 1.0, b))
    ctrl.bone_char('lid_L', rx=15.0 * bulge - 3.0 * amt * math.sin(2.0 * ang))
    ctrl.bone_char('lid_R', rx=10.0 * bulge + 5.0 * amt * math.sin(2.0 * ang + 0.9))


def _pip_brow_lift(ctrl, dz_l, dz_r):
    """Key Pip's clay brow vertical offsets for the current stop-motion pose."""
    import rig_pip
    if ctrl.arm is not None and ctrl.arm.get('rig_type') == 'penguin_pip':
        rig_pip.set_brow_offsets(ctrl.arm, dz_l, dz_r, frame=ctrl.frame, key=True)


def pip_sit_idle(ctrl, t, p, rng):
    """Pip sits on his bottom with his big orange feet up (photo pose), breathing,
    tilting his head, glancing around with his dark irises, lifting one curious
    brow with the glance, twitching his flippers and doing on-twos clay blinks."""
    import rig_pip
    if ctrl.arm is not None and ctrl.arm.get('rig_type') == 'penguin_pip':
        rig_pip.set_location_offsets(ctrl.arm, 'sit', frame=ctrl.frame, key=True)
        rig_pip.set_brow_offsets(ctrl.arm, 0.012, 0.012, frame=ctrl.frame, key=False)

    amt = p['amount']
    ph = p['phase']
    ang = TAU * (p['cycles'] * t + ph)
    side = math.sin(ang)
    bob = math.sin(2.0 * ang)

    ctrl.root_pose(
        offset=(0.0, 0.0, 0.008 * amt * bob),
        rot_deg=(0.0, 0.7 * amt * side, 1.0 * amt * math.sin(ang - 0.4)),
        scale=(1.0 + 0.006 * amt * bob, 1.0 + 0.006 * amt * bob,
               1.0 - 0.008 * amt * bob),
    )
    ctrl.bone_char('spine', ry=1.2 * amt * side)
    ctrl.bone_char('chest', ry=-0.9 * amt * side, rz=1.2 * amt * math.sin(ang + 0.5))
    ctrl.bone_char('neck', ry=-1.0 * amt * side)
    ctrl.bone_char('head', rx=1.8 * amt * bob, ry=3.5 * amt * math.sin(ang + 0.35),
                   rz=2.8 * amt * math.sin(ang + 0.8))
    # flippers rest against the sides with a tiny clay wiggle
    ctrl.bone_char('flipper_L_upper', ry=4.0 - 2.5 * amt * side)
    ctrl.bone_char('flipper_R_upper', ry=-4.0 - 2.5 * amt * side)
    ctrl.bone_char('flipper_L_lower', ry=-3.0 + 1.8 * amt * side)
    ctrl.bone_char('flipper_R_lower', ry=3.0 + 1.8 * amt * side)
    # feet stay in the sitting pose but tap a toe once in a while
    tap = max(0.0, math.sin(TAU * (p['cycles'] * 0.5 * t + ph + 0.2))) ** 8
    ctrl.bone_char('foot_L', rx=-37.0 - 6.0 * amt * tap)
    ctrl.bone_char('foot_R', rx=-37.0 - 4.0 * amt * max(0.0, -side) ** 4)
    # dark irises glance around inside the white sclera; the brows follow the
    # gaze asymmetrically (one curious lift, plus a small perk on each blink)
    gaze = p['gaze'] * math.sin(TAU * (0.65 * t + ph + 0.12))
    ctrl.bone_char('iris_L', ry=5.0 * gaze, rz=6.0 * gaze)
    ctrl.bone_char('iris_R', ry=5.0 * gaze, rz=6.0 * gaze)
    b = blink_scale(t, p['blink_at'], duration=0.055, squash=0.14)
    bulge = 1.0 - b
    brow_perk = 0.022 * bulge
    _pip_brow_lift(ctrl,
                   0.010 + amt * (0.020 * max(0.0, gaze) + brow_perk),
                   0.010 + amt * (0.020 * max(0.0, -gaze) + brow_perk))
    ctrl.bone_char('brow_L', ry=-amt * (2.0 + 6.0 * max(0.0, gaze)) + 3.0 * bulge)
    ctrl.bone_char('brow_R', ry=amt * (2.0 + 6.0 * max(0.0, -gaze)) - 3.0 * bulge)
    ctrl.bone_char('tail', rz=5.0 * amt * math.sin(ang - 0.6))
    ctrl.bone_char('eye_L', scale=(1.0 + 0.10 * bulge, 1.0, b))
    ctrl.bone_char('eye_R', scale=(1.0 + 0.10 * bulge, 1.0, b))
    ctrl.bone_char('lid_L', rx=12.0 * bulge)
    ctrl.bone_char('lid_R', rx=12.0 * bulge)


def pip_waddle_walk(ctrl, t, p, rng):
    """Pip's wobbly side-to-side walk, meant to be paired with `foot_lock:` in
    shot.yaml (walk_ik solves the planted steps on leg_*/foot_*).  Flippers flap
    out of phase, the head counter-stabilises, the dark irises lead the turn and
    the body does a tiny clay squash on each contact."""
    import rig_pip
    if ctrl.arm is not None and ctrl.arm.get('rig_type') == 'penguin_pip':
        rig_pip.set_location_offsets(ctrl.arm, 'stand', frame=ctrl.frame, key=True)
        rig_pip.set_brow_offsets(ctrl.arm, 0.015, 0.015, frame=ctrl.frame, key=False)

    amt = p['amount']
    ph = p['phase']
    travel = p['travel']
    duration = p.get('shot_duration', 5.0)
    t_sec = t * duration
    ang = TAU * (t_sec / float(p['step_period']) + ph)
    side = math.sin(ang)
    lag = math.sin(ang - 0.45)
    step_cos = math.cos(ang)
    hop = 0.5 - 0.5 * math.cos(2.0 * ang)

    ctrl.root_pose(
        offset=(travel * (t - 0.5), 0.060 * amt * math.sin(ang + 0.5),
                0.014 * amt * hop),
        rot_deg=(-1.5 * amt * hop,
                 5.0 * amt * math.sin(ang + 0.2),
                 4.5 * amt * math.sin(ang - 0.4)),
        scale=(1.0 + 0.010 * amt * hop, 1.0 + 0.010 * amt * hop,
               1.0 - 0.014 * amt * hop),
    )
    ctrl.bone_char('hips', ry=4.5 * amt * side, rz=5.5 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('spine', ry=-3.2 * amt * side, rz=-4.5 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('chest', ry=2.4 * amt * lag, rz=3.0 * amt * math.sin(ang + 0.8))
    ctrl.bone_char('neck', ry=-2.0 * amt * lag)
    ctrl.bone_char('head', rx=2.0 * amt * step_cos, ry=4.0 * amt * math.sin(ang + 0.55),
                   rz=-3.5 * amt * math.sin(ang + 0.85))
    # flipper flap: opposite phase to the stepping foot
    pump_l = 0.5 + 0.5 * math.sin(ang)
    pump_r = 0.5 + 0.5 * math.sin(ang + math.pi)
    ctrl.bone_char('flipper_L_upper', ry=-amt * (5.0 + 14.0 * pump_l),
                   rz=4.0 * amt * pump_l)
    ctrl.bone_char('flipper_L_lower', ry=amt * (2.0 + 5.0 * pump_l))
    ctrl.bone_char('flipper_R_upper', ry=amt * (5.0 + 14.0 * pump_r),
                   rz=-4.0 * amt * pump_r)
    ctrl.bone_char('flipper_R_lower', ry=-amt * (2.0 + 5.0 * pump_r))
    ctrl.bone_char('beak', rx=1.6 * amt * step_cos)
    ctrl.bone_char('iris_L', ry=3.0 * side, rz=6.0 * amt * side)
    ctrl.bone_char('iris_R', ry=3.0 * side, rz=6.0 * amt * side)
    # eyebrows bob with each wobbly step and lift on the leading-foot side
    b = blink_scale(t, p['blink_at'], duration=0.055, squash=0.14)
    bulge = 1.0 - b
    _pip_brow_lift(ctrl,
                   0.010 + amt * (0.018 * hop + 0.015 * max(0.0, side) + 0.014 * bulge),
                   0.010 + amt * (0.018 * hop + 0.015 * max(0.0, -side) + 0.014 * bulge))
    ctrl.bone_char('brow_L', ry=-amt * (4.0 + 5.0 * hop + 3.0 * max(0.0, side)))
    ctrl.bone_char('brow_R', ry=amt * (4.0 + 5.0 * hop + 3.0 * max(0.0, -side)))
    ctrl.bone_char('tail', rz=7.5 * amt * side)
    ctrl.bone_char('eye_L', scale=(1.0 + 0.10 * bulge, 1.0, b))
    ctrl.bone_char('eye_R', scale=(1.0 + 0.10 * bulge, 1.0, b))
    ctrl.bone_char('lid_L', rx=12.0 * bulge)
    ctrl.bone_char('lid_R', rx=12.0 * bulge)


def pip_cheer(ctrl, t, p, rng):
    """Pip's happy chirp: sitting bounce, flippers up, open beak, raised brows
    and big clay blinks."""
    import rig_pip
    if ctrl.arm is not None and ctrl.arm.get('rig_type') == 'penguin_pip':
        rig_pip.set_location_offsets(ctrl.arm, 'sit', frame=ctrl.frame, key=True)
        rig_pip.set_brow_offsets(ctrl.arm, 0.030, 0.030, frame=ctrl.frame, key=False)

    amt = p['amount']
    ph = p['phase']
    ang = TAU * (p['bounce_rate'] * t + ph)
    hop = 0.5 - 0.5 * math.cos(2.0 * ang)
    side = math.sin(ang)

    ctrl.root_pose(
        offset=(0.0, 0.0, 0.085 * amt * hop),
        rot_deg=(0.0, 2.5 * amt * side, 3.0 * amt * math.sin(ang - 0.3)),
        scale=(1.0 + 0.018 * amt * hop, 1.0 + 0.018 * amt * hop,
               1.0 - 0.020 * amt * hop),
    )
    ctrl.bone_char('head', rx=-7.0 * amt * hop, ry=4.0 * amt * side,
                   rz=5.0 * amt * math.sin(ang + 0.4))
    ctrl.bone_char('flipper_L_upper', ry=-amt * (10.0 + 22.0 * hop))
    ctrl.bone_char('flipper_R_upper', ry=amt * (10.0 + 22.0 * hop))
    ctrl.bone_char('flipper_L_lower', ry=amt * 5.0 * hop)
    ctrl.bone_char('flipper_R_lower', ry=-amt * 5.0 * hop)
    ctrl.bone_char('jaw', rx=amt * (5.0 + 14.0 * hop))
    b = blink_scale(t, p['blink_at'], duration=0.055, squash=0.12)
    bulge = 1.0 - b
    _pip_brow_lift(ctrl, 0.025 + amt * (0.030 * hop + 0.014 * bulge),
                   0.025 + amt * (0.030 * hop + 0.014 * bulge))
    ctrl.bone_char('brow_L', ry=-amt * (6.0 + 5.0 * hop) + 4.0 * bulge)
    ctrl.bone_char('brow_R', ry=amt * (6.0 + 5.0 * hop) - 4.0 * bulge)
    ctrl.bone_char('tail', rz=10.0 * amt * side)
    ctrl.bone_char('eye_L', scale=(1.0 + 0.12 * bulge, 1.0, b))
    ctrl.bone_char('eye_R', scale=(1.0 + 0.12 * bulge, 1.0, b))


def _scarf_wind_ctrl(ctrl, t, params):
    """Drive the scarf chain through ActorController (shared by scarf clips)."""
    import rig_scarf
    rots = rig_scarf.scarf_wind_rotations(t, params)
    for bn, (rx, ry, rz) in rots.items():
        ctrl.bone_char(bn, rx=rx, ry=ry, rz=rz)


def scarf_wind(ctrl, t, p, rng):
    """Free-standing wind flutter for `prop_scarf` (or any scarf-rigged actor).

    A gust travels root -> tip through the 4-bone long tail and the 3-bone back
    tail; `direction` flips the sideways lash, `lift` scales the upward carry.
    """
    _scarf_wind_ctrl(ctrl, t, p)


def snowman_breeze(ctrl, t, p, rng):
    """Snowman standing in a gusty breeze: gentle body sway, curious head tilts,
    nose twitch, button-eye shimmy and a scarf that lifts and ripples in wind."""
    import rig_snowman
    rots = rig_snowman.breeze_rotations(getattr(ctrl, 'arm', None), t, p)
    ang = TAU * (p.get('cycles', 2.0) * t + p.get('phase', 0.0))
    A = p.get('amount', 1.0)
    ctrl.root_pose(
        offset=(0.0, 0.0, 0.010 * A * math.sin(ang + 0.2)),
        rot_deg=(0.35 * A * math.sin(ang + 0.1),
                 0.45 * A * math.sin(ang + 0.5),
                 0.40 * A * math.sin(ang + 0.7)),
        scale=(1.0, 1.0, 1.0 + 0.006 * A * math.sin(ang)))
    for bn, (rx, ry, rz) in rots.items():
        ctrl.bone_char(bn, rx=rx, ry=ry, rz=rz)


def snowman_shadow_fume(ctrl, t, p, rng):
    """Shadow (the dark twin) stews in the wind: hunched stomping bounce, head
    lowered and shaking side to side, carrot nose twitching fast, button eyes
    rattling and a black scarf snapping in sharper gusts."""
    import rig_scarf
    A = p.get('amount', 1.0)
    cyc = p.get('cycles', 2.0)
    ph = p.get('phase', 0.0)
    wind = p.get('wind', 1.30)
    direction = p.get('direction', 1.0)
    ang = TAU * (cyc * t + ph)
    stomp = abs(math.sin(TAU * (2.0 * cyc * t + ph + 0.08)))
    fume = 0.55 + 0.45 * math.sin(ang + 0.5)

    ctrl.root_pose(
        offset=(0.045 * A * math.sin(ang), 0.0, 0.020 * A * stomp),
        rot_deg=(1.2 * A * math.sin(2.0 * ang), 2.4 * A * math.sin(ang + 0.3),
                 1.5 * A * math.sin(ang + 0.1)),
        scale=(1.0 + 0.012 * A * stomp, 1.0 + 0.012 * A * stomp, 1.0 - 0.016 * A * stomp))
    # shoulders hunched, chin kept up just enough for the frown to glare at camera
    ctrl.bone_char('body', rx=2.2 * A + 1.2 * A * math.sin(ang + 0.4),
                   ry=3.4 * A * math.sin(ang + 0.2), rz=1.2 * A * math.sin(ang + 1.1))
    ctrl.bone_char('head', rx=2.8 * A + 1.8 * A * math.sin(2.0 * ang + 0.7),
                   ry=-5.0 * A * math.sin(ang + 0.9) * (0.6 + 0.4 * fume),
                   rz=4.8 * A * math.sin(ang + 0.4))
    ctrl.bone_char('nose', rx=4.0 * A * math.sin(3.0 * ang + 0.4) * fume,
                   ry=2.6 * A * math.sin(2.0 * ang + 1.2),
                   rz=5.0 * A * math.sin(3.0 * ang + 0.9))
    jitter = 0.40 + 0.60 * stomp
    ctrl.bone_char('eye_L', rx=2.6 * A * jitter * math.sin(5.0 * ang + 0.3),
                   ry=1.3 * A * jitter * math.sin(4.0 * ang + 1.1))
    ctrl.bone_char('eye_R', rx=2.6 * A * jitter * math.sin(5.0 * ang + 1.4),
                   ry=1.3 * A * jitter * math.sin(4.0 * ang + 0.2))

    # black scarf: sharper, faster snaps than the cute twin's gentle breeze
    wp = dict(rig_scarf.WIND_DEFAULTS)
    wp.update({'amount': wind * (0.72 + 0.28 * fume), 'cycles': cyc, 'phase': ph,
               'direction': direction, 'lift': 0.55 + 0.45 * fume, 'lag': 0.88})
    rots = rig_scarf.scarf_wind_rotations(t, wp)
    for bn, (rx, ry, rz) in rots.items():
        ctrl.bone_char(bn, rx=rx, ry=ry, rz=rz)


CLIPS = {
    'snowman_shadow_fume': {
        'fn': snowman_shadow_fume,
        'description': 'Shadow, the dark snowman twin, stews in the wind: hunched stomping bounce, lowered glaring head shake, twitching ember carrot, rattling button eyes and a snapping black scarf.',
        'defaults': {'amount': 1.0, 'cycles': 2.0, 'phase': 0.0, 'wind': 1.30,
                     'direction': 1.0},
    },
    'scarf_wind': {
        'fn': scarf_wind,
        'description': 'Travelling wind gust through an independent scarf prop: the long tail lifts and ripples, the short back tail flaps, the loop shivers.',
        'defaults': {'amount': 1.0, 'cycles': 2.0, 'phase': 0.0, 'direction': 1.0,
                     'lift': 1.0, 'lag': 1.0},
    },
    'snowman_breeze': {
        'fn': snowman_breeze,
        'description': 'Snowman sways in a gusty breeze, tilts his head, twitches his carrot nose, shimmies his marble eyes, lets his floppy red Santa hat and pom-pom lag behind and his independent coral plaid scarf tails flutter on the wind.',
        'defaults': {'amount': 1.0, 'cycles': 2.0, 'phase': 0.0, 'wind': 0.95,
                     'direction': 1.0},
    },
    'pip_sit_idle': {
        'fn': pip_sit_idle,
        'description': 'Pip sits with his big orange feet up, breathes, glances around with dark irises, lifts a curious brow with each glance, wiggles his flippers and blinks.',
        'defaults': {'amount': 1.0, 'cycles': 1.2, 'phase': 0.0,
                     'gaze': 1.0, 'blink_at': [0.34, 0.78]},
    },
    'pip_waddle_walk': {
        'fn': pip_waddle_walk,
        'description': 'Pip walks with a wobbly side-to-side waddle, flapping flippers and brows bouncing with each step (pair with shot.yaml foot_lock for planted feet).',
        'defaults': {'amount': 1.0, 'phase': 0.0, 'step_period': 0.55,
                     'travel': 3.2, 'blink_at': [0.25, 0.72]},
    },
    'pip_cheer': {
        'fn': pip_cheer,
        'description': 'Pip bounces happily in his sitting pose, raises both flippers, chirps with his brows up and blinks.',
        'defaults': {'amount': 1.0, 'phase': 0.0, 'bounce_rate': 1.4,
                     'blink_at': [0.42, 0.86]},
    },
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
    'penguin_akimbo': {
        'fn': penguin_akimbo,
        'description': 'Wobble the penguin bounces on his lime-green cotton slippers in an akimbo strut: elbows pump, jaw chatters, fish flaps, sunglasses bounce, eyebrows waggle, clay blinks.',
        'defaults': {
            'amount': 1.0, 'phase': 0.0, 'strut_rate': 1.5, 'fish_flop': 1.0,
            'blink_at': [0.30, 0.74],
        },
    },
    'penguin_waddle_walk': {
        'fn': penguin_waddle_walk,
        'description': 'Wobble walks with foot-locked planted steps (pair with shot.yaml foot_lock), rolling side to side and snapping his jaw open on each rant burst to spit comic swear glyphs.',
        'defaults': {
            'amount': 1.0, 'phase': 0.0, 'step_period': 0.625, 'travel': 3.6,
            'fish_flop': 1.0, 'burst_width': 0.14, 'rant_at': [],
            'blink_at': [0.22, 0.58, 0.86],
        },
    },
}
