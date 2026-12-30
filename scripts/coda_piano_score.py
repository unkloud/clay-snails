"""Score, timing and arm choreography for "Coda's Lemon Waltz".

The same module drives both the Blender animation (`build_octopus_piano.py`)
and the offline piano synthesiser (`make_piano_music.py`), so picture and
sound stay locked: every note event carries its beat, key, arm, velocity and
hold length.  One beat is 0.5 s (120 bpm); a pose is 1/12 s, so a beat is
exactly 6 poses / 12 frames on twos.

The piece: an 8-bar waltz in G major (24 beats = 12.0 s) plus a 3-beat outro
(the final chord rings while Coda throws two arms up and taps a last high B5).
Total 27 beats = 13.5 s = 162 poses = 324 frames at 24 fps.

Hand assignment (Coda sits behind the toy upright):
  arm 08 -> bass (C4..G4)          arm 03 -> melody (F5..B5)
  arm 01 -> low chord tone         arm 02 -> high chord tone
  arms 04/07 -> raised show arms (cheer / sway, never touch the keys)
  arms 05/06 -> lower side arms (mostly behind the piano)
"""
import math

BPM = 120.0
BEAT_SEC = 60.0 / BPM
BEATS_PER_BAR = 3
POSE_RATE = 12
FPS = 24
FRAMES_PER_POSE = 2
POSES_PER_BEAT = 6
BARS = 8
OUTRO_BEATS = 3
TOTAL_BEATS = BARS * BEATS_PER_BAR + OUTRO_BEATS      # 27
TOTAL_POSES = int(TOTAL_BEATS * POSES_PER_BEAT)       # 162
TOTAL_FRAMES = TOTAL_POSES * FRAMES_PER_POSE          # 324
DURATION = TOTAL_BEATS * BEAT_SEC                     # 13.5 s

MELODY_ARM = '03'
BASS_ARM = '08'
CHORD_ARMS = ('01', '02')

# ---------------------------------------------------------------------------
# Original 8-bar waltz in G major: | G | Em | C | D | G | C | D | G |
# ---------------------------------------------------------------------------
BARS_SPEC = [
    dict(chord='G',  bass='G4', voicing=('B4', 'D5'), melody=[('B5', 1), ('A5', 1), ('G5', 1)]),
    dict(chord='Em', bass='E4', voicing=('B4', 'E5'), melody=[('G5', 1), ('Fs5', 1), ('G5', 1)]),
    dict(chord='C',  bass='C4', voicing=('G4', 'E5'), melody=[('A5', 1), ('G5', 1), ('A5', 1)]),
    dict(chord='D',  bass='D4', voicing=('A4', 'D5'), melody=[('A5', 1), ('Fs5', 2)]),
    dict(chord='G',  bass='G4', voicing=('B4', 'D5'), melody=[('B5', 1), ('A5', 1), ('G5', 1)]),
    dict(chord='C',  bass='C4', voicing=('G4', 'E5'), melody=[('G5', 1), ('A5', 1), ('B5', 1)]),
    dict(chord='D',  bass='D4', voicing=('A4', 'D5'), melody=[('A5', 1), ('Fs5', 1), ('A5', 1)]),
    dict(chord='G',  bass='G4', voicing=('B4', 'D5'), melody=[('G5', 3)]),
]

# Outro "ta-da": a single high B5 twinkle on beat 25 (the middle beat of the
# 3-beat outro bar), pressed by the melody arm.
OUTRO_DING = dict(beat=24 + 1, key='B5', arm=MELODY_ARM, dur=0.5,
                  hold_poses=2, sustain=1.6, vel=0.78)

NOTE_SEMITONE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
KEY_X0 = -0.18 * 13 / 2.0       # keep in sync with piano_studio.KEY_X0 (-1.17)
WHITE_W = 0.18


def note_to_midi(name):
    """'Fs5' -> 78 (F#5).  's' is the sharp accidental."""
    step = NOTE_SEMITONE[name[0]]
    rest = name[1:]
    if rest.startswith('s'):
        step += 1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + step


def key_x(name):
    """Keyboard x-centre for a pitch name ('Fs4' etc.), in Blender units."""
    from_white = {'C': 0.0, 'D': 1.0, 'E': 2.0, 'F': 3.0, 'G': 4.0, 'A': 5.0, 'B': 6.0}
    letter, rest = name[0], name[1:]
    octave = int(rest[-1])
    sharp = 's' in rest
    idx = from_white[letter] + (octave - 4) * 7 + (0.5 if sharp else 0.0)
    return KEY_X0 + idx * WHITE_W


def build_events():
    """Flatten the score into note events (sorted by beat, then voice)."""
    events = []
    for b, bar in enumerate(BARS_SPEC):
        base = b * BEATS_PER_BAR
        # left hand: root on beat 1, staccato dyad on beats 2 & 3
        events.append(dict(beat=float(base), key=bar['bass'], arm=BASS_ARM,
                           voice='bass', dur=1.0, hold_poses=None, sustain=1.15,
                           vel=0.72, bar=b, beat_in_bar=1))
        for k in (1, 2):
            vel = 0.50 if k == 1 else 0.41
            for arm, key, vscale in zip(CHORD_ARMS, bar['voicing'], (1.0, 0.92)):
                events.append(dict(beat=float(base + k), key=key, arm=arm,
                                   voice='chord', dur=0.5, hold_poses=2,
                                   sustain=0.40, vel=vel * vscale, bar=b,
                                   beat_in_bar=k + 1))
        # right hand melody
        beat = base
        for key, dur in bar['melody']:
            start_pose = int(round(beat * POSES_PER_BEAT))
            if b == BARS - 1:
                # final G5: held for the full bar, then lifted on beat 24 so
                # the melody arm is free for the outro twinkle at beat 25
                hold = int(round(dur * POSES_PER_BEAT))
                sustain = 2.9
            elif dur >= 2:
                # long note: leave 2 poses to lift/cross/find the next note
                next_pose = int(round((beat + dur) * POSES_PER_BEAT))
                hold = next_pose - start_pose - 3
                sustain = 0.5 + 0.5 * dur + 0.25
            else:
                hold = 3
                sustain = 0.72
            events.append(dict(beat=float(beat), key=key, arm=MELODY_ARM,
                               voice='melody', dur=float(dur), hold_poses=hold,
                               sustain=sustain, bar=b, beat_in_bar=int(round(beat - base)) + 1,
                               vel=0.84 if beat == base else 0.75))
            beat += dur
    events.append(dict(OUTRO_DING, bar=BARS, beat_in_bar=2, voice='ding', dur=0.5))

    # default hold for bass notes: 3 poses (a snappy 1/8 s at 12 poses/s)
    for ev in events:
        if ev.get('hold_poses') is None:
            ev['hold_poses'] = 3
        ev['start_pose'] = int(round(ev['beat'] * POSES_PER_BEAT))
        ev['key'] = ev['key'].replace('#', 's')
    events.sort(key=lambda e: (e['beat'], e['arm']))
    return events


def validate_events(events, n_poses=TOTAL_POSES):
    """Check the per-arm press windows never overlap and leave a lift pose."""
    by_arm = {}
    for ev in events:
        by_arm.setdefault(ev['arm'], []).append(ev)
    for arm, evs in by_arm.items():
        evs.sort(key=lambda e: e['start_pose'])
        for a, b in zip(evs, evs[1:]):
            end = a['start_pose'] + a['hold_poses']          # release pose
            if end > b['start_pose']:
                raise ValueError(f'arm {arm}: {a["key"]}@{a["start_pose"]} overlaps '
                                 f'{b["key"]}@{b["start_pose"]}')
            if end == b['start_pose']:
                raise ValueError(f'arm {arm}: no lift pose between {a["key"]} and {b["key"]}')
        last = evs[-1]
        if last['start_pose'] + last['hold_poses'] > n_poses:
            raise ValueError(f'arm {arm}: last press runs past the timeline')
    return by_arm


def events_by_arm(events=None):
    events = events if events is not None else build_events()
    validate_events(events)
    out = {}
    for ev in events:
        out.setdefault(ev['arm'], []).append(ev)
    for arm in out:
        out[arm].sort(key=lambda e: e['start_pose'])
    return out


def arm_schedule(events, arm, n_poses=TOTAL_POSES):
    """Per-pose shape-key weights for one playing arm.

    Returns a list of `{shape_name: weight}` dicts (shape names are
    `'<key>_up'` / `'<key>_down'` as built by `octopus_piano_rig`).  Between a
    release and the next press the arm lifts from the old key, takes one
    linear in-between pose (50/50 of the two `_up` shapes) and settles over
    the next key one pose before pressing.
    """
    evs = [e for e in events if e['arm'] == arm]
    evs.sort(key=lambda e: e['start_pose'])
    weights = [dict() for _ in range(n_poses)]
    if not evs:
        return weights
    first = evs[0]
    for p in range(0, first['start_pose']):
        weights[p] = {first['key'] + '_up': 1.0}
    for i, ev in enumerate(evs):
        s, h, key = ev['start_pose'], ev['hold_poses'], ev['key']
        for p in range(s, min(s + h, n_poses)):
            weights[p] = {key + '_down': 1.0}
        rel = s + h
        nxt = evs[i + 1] if i + 1 < len(evs) else None
        next_s = nxt['start_pose'] if nxt is not None else n_poses + 999
        next_key = nxt['key'] if nxt is not None else key
        if rel >= n_poses:
            continue
        if next_key == key:
            for p in range(rel, min(next_s, n_poses)):
                weights[p] = {key + '_up': 1.0}
            continue
        # lift pose on the old key
        weights[rel] = {key + '_up': 1.0}
        # one in-between pose if there is room before the pre-press pose
        if rel + 2 <= next_s - 1:
            weights[rel + 1] = {key + '_up': 0.5, next_key + '_up': 0.5}
            arrive = rel + 2
        else:
            arrive = rel + 1
        for p in range(arrive, min(next_s, n_poses)):
            weights[p] = {next_key + '_up': 1.0}
    return weights


def first_press_pose(events=None):
    events = events if events is not None else build_events()
    return min(e['start_pose'] for e in events)


if __name__ == '__main__':
    evs = build_events()
    by_arm = events_by_arm(evs)
    print(f'{len(evs)} note events, {TOTAL_BEATS} beats, {DURATION:.2f}s, '
          f'{TOTAL_POSES} poses, {TOTAL_FRAMES} frames')
    for arm, es in sorted(by_arm.items()):
        print(f' arm {arm}: ' + ', '.join(f'{e["key"]}@{e["start_pose"]}(+{e["hold_poses"]})'
                                          for e in es))
    for arm in ('08', '01', '02', '03'):
        sched = arm_schedule(evs, arm)
        used = sorted({k for w in sched for k in w})
        print(f' arm {arm} shapes used: {used}')
