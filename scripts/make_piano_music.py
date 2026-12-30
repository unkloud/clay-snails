"""Synthesise Coda's Lemon Waltz offline -> WAV (stdlib + numpy only).

A bright toy-piano / celesta hybrid: additive partials with soft inharmonic
stretch, a tiny hammer thump, key-position stereo spread, and a short warm
studio reverb (FFT convolution with a decaying noise impulse response).
No scipy / ffmpeg / external synth needed.

Usage (from clay-snails/):
  python3 scripts/make_piano_music.py
  python3 scripts/make_piano_music.py --out build/audio/coda_piano_wav.wav

Output: build/audio/coda_piano_wav.wav   (48 kHz, 16-bit stereo, 13.5 s)
"""
import argparse
import math
import os
import sys
import time
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import coda_piano_score as score

SR = 48000


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def _rng(seed):
    return np.random.default_rng(seed)


def piano_voice(freq, sustain, vel, seed=0, bright=1.0):
    """One toy-piano / celesta note (mono float32), length = sustain + 0.9 s."""
    rng = _rng(seed)
    total = sustain + 0.9
    n = int(total * SR)
    t = np.arange(n, dtype=np.float64) / SR

    # partials: (harmonic, amplitude, decay factor, extra inharmonicity)
    partials = [
        (1.0, 1.00, 1.00, 1.0),
        (2.0, 0.46 * bright, 0.72, 1.0),
        (3.0, 0.24 * bright, 0.52, 1.0),
        (4.0, 0.13 * bright, 0.40, 0.6),
        (5.0, 0.075 * bright, 0.32, 0.6),
        (6.0, 0.050 * bright, 0.26, 0.8),   # celesta-ish chime
        (8.0, 0.028 * bright, 0.19, 1.2),
        (10.0, 0.014 * bright, 0.15, 1.5),
    ]
    base_tau = 0.95 * (440.0 / freq) ** 0.42
    base_tau *= 0.85 + 0.55 * min(1.0, sustain / 1.2)
    B = 0.00032                               # inharmonicity coefficient
    y = np.zeros(n, dtype=np.float64)
    for k, amp, dk, binho in partials:
        fk = k * freq * math.sqrt(1.0 + B * binho * k * k)
        if fk > 0.44 * SR:
            continue
        tau = base_tau * dk
        env = np.exp(-t / tau) * (1.0 - np.exp(-t / 0.0022))
        phase = rng.uniform(0.0, 2.0 * math.pi)
        y += amp * env * np.sin(2.0 * math.pi * fk * t + phase)
        # a second, very slightly detuned string for warmth on low partials
        if k <= 2.0:
            f2 = fk * (1.0 + rng.uniform(0.00045, 0.0009))
            y += amp * 0.35 * env * np.sin(2.0 * math.pi * f2 * t + phase * 0.7)

    # soft attack bloom (clay-toy hammers are felt, not steel)
    y *= 1.0 - np.exp(-t / 0.0035)

    # little hammer thump: band-limited noise burst
    nn = int(0.018 * SR)
    thump = rng.normal(0.0, 1.0, nn)
    thump = np.diff(thump, prepend=0.0)       # tilt toward highs
    thump *= np.exp(-np.arange(nn) / (0.0045 * SR))
    y[:nn] += 0.055 * thump

    # damp on key release: smooth 0.16 s fade starting at `sustain`
    rel = np.clip((sustain + 0.16 - t) / 0.16, 0.0, 1.0)
    rel = rel * rel * (3.0 - 2.0 * rel)
    y *= rel

    # never leave a DC tail
    tail = int(0.05 * SR)
    y[-tail:] *= np.linspace(1.0, 0.0, tail)
    return (vel * y).astype(np.float32)


def pan_gains(pan):
    """Equal-power pan, pan in [-1, 1]."""
    a = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4.0
    return math.cos(a), math.sin(a)


def make_ir(seconds=1.45, decay=0.30, seed=7, sr=SR):
    rng = _rng(seed)
    n = int(seconds * sr)
    t = np.arange(n, dtype=np.float64) / sr
    noise = rng.normal(0.0, 1.0, n)
    # gentle one-pole lowpass sweep: darken with time
    ir = noise * np.exp(-t / decay)
    # smooth the very top end with a short moving average
    k = 6
    ker = np.ones(k, dtype=np.float64) / k
    ir = np.convolve(ir, ker, mode='same')
    ir[: int(0.012 * sr)] = 0.0                # 12 ms pre-delay
    # remove the last few ms click
    fade = int(0.08 * sr)
    ir[-fade:] *= np.linspace(1.0, 0.0, fade)
    ir /= np.sqrt(np.sum(ir * ir))
    return ir.astype(np.float32)


def fft_convolve(sig, ir):
    n = len(sig) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    out = np.fft.irfft(np.fft.rfft(sig, nfft) * np.fft.rfft(ir, nfft), nfft)
    return out[: len(sig)].astype(np.float32)


def render(events=None):
    events = events if events is not None else score.build_events()
    t0 = time.time()
    total_len = int((score.DURATION + 1.4) * SR)
    dry = np.zeros((total_len, 2), dtype=np.float32)
    n_notes = 0
    for i, ev in enumerate(events):
        freq = midi_to_hz(score.note_to_midi(ev['key']))
        vel = ev['vel']
        sustain = ev.get('sustain', 0.8)
        if ev['voice'] == 'ding':
            # extra chime partials for the closing twinkle
            y = piano_voice(freq, sustain, vel, seed=1000 + i, bright=1.55)
        elif ev['voice'] == 'melody':
            y = piano_voice(freq, sustain, vel, seed=1000 + i, bright=1.12)
        elif ev['voice'] == 'bass':
            y = piano_voice(freq, sustain, vel, seed=1000 + i, bright=0.92)
        else:
            y = piano_voice(freq, sustain, vel, seed=1000 + i, bright=0.95)
        pan = 0.58 * (score.key_x(ev['key']) / 1.17)
        # lower voices sit slightly more centre; high twinkle a touch wider
        if ev['voice'] == 'bass':
            pan *= 0.85
        gl, gr = pan_gains(pan)
        start = int(round(ev['beat'] * score.BEAT_SEC * SR))
        end = min(total_len, start + len(y))
        # tiny timing humanisation (<= 4 ms) so the waltz breathes
        hum = int(((i * 37) % 11 - 5) * 0.0006 * SR)
        start = max(0, start + hum)
        end = min(total_len, start + len(y))
        seg = y[: end - start]
        dry[start:end, 0] += gl * seg
        dry[start:end, 1] += gr * seg
        n_notes += 1

    # reverb (decorrelated stereo impulse responses)
    wet = np.zeros_like(dry)
    wet[:, 0] = fft_convolve(dry[:, 0], make_ir(seed=7))
    wet[:, 1] = fft_convolve(dry[:, 1], make_ir(seed=19))
    mix = dry + 0.24 * wet

    # crop to exact film duration, fades
    n_out = int(round(score.DURATION * SR))
    out = mix[:n_out].astype(np.float64)
    fin = int(0.008 * SR)
    out[:fin] *= np.linspace(0.0, 1.0, fin)[:, None]
    fout = int(0.55 * SR)
    out[-fout:] *= (np.linspace(1.0, 0.0, fout) ** 1.4)[:, None]

    # gentle soft-knee limiter then normalise to about -1 dBFS
    peak = float(np.max(np.abs(out)))
    out /= max(peak, 1e-9)
    out = np.tanh(out * 1.25) / math.tanh(1.25)
    out *= 0.89
    rms = float(np.sqrt(np.mean(out * out)))
    print(f'[music] {n_notes} notes, {score.DURATION:.2f}s, peak 0.89, '
          f'rms {20 * math.log10(max(rms, 1e-9)):.1f} dBFS, synth {time.time() - t0:.1f}s')
    return out.astype(np.float32)


def write_wav(path, stereo):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f'[music] wrote {os.path.relpath(path, ROOT)} '
          f'({os.path.getsize(path) / 1024 / 1024:.2f} MB)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'audio', 'coda_piano_wav.wav'))
    args = ap.parse_args()
    out = render()
    write_wav(args.out, out)


if __name__ == '__main__':
    main()
