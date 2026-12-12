"""Cuts the recordings in sounds/src into the game's sounds: sounds.wav (all of them, one after the other) and
sounds.json (where each one is: {group: [[start, length], …]} in seconds). Needs ffmpeg, numpy and scipy.
    python3 design/sounds/make_sounds.py        then build_app.py, which copies both next to the page
WAV on purpose: every phone decodes it to the exact sample, so the cuts stay where they are.

A new recording: put it in src/, add its cuts to CUTS (file, start, end in seconds; start just before the hit)."""
import json, pathlib, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

HERE = pathlib.Path(__file__).resolve().parent
SR, GAP = 44100, 0.05

# Nolf's dice, 12 December 2026: two dice shaken in the hand and thrown on the board (4: thrown, not shaken).
CUTS = {
    # a whole throw, from the landing to the last little bounce. Order matters: game.html picks by length.
    'throw': [('dice-2', 1.592, 2.20), ('dice-4-no-shake', 1.172, 1.75), ('dice-1', 3.258, 4.32), ('dice-3', 1.738, 2.84)],
    # one bounce on its own: a die against the frame, the bar or the other die
    'knock': [('dice-3', 2.145, 2.212), ('dice-3', 2.343, 2.455), ('dice-3', 2.627, 2.76), ('dice-4-no-shake', 1.323, 1.398),
              ('dice-4-no-shake', 1.511, 1.553)],
    # the two dice clicking together in the hand
    'shake': [('dice-1', 1.504, 1.70), ('dice-1', 1.722, 1.87), ('dice-1', 1.886, 2.12), ('dice-1', 2.200, 2.305), ('dice-1', 2.312, 2.42),
              ('dice-1', 2.426, 2.60), ('dice-1', 2.888, 3.12), ('dice-2', 0.830, 0.932), ('dice-2', 0.936, 1.065), ('dice-2', 1.128, 1.33),
              ('dice-3', 0.716, 0.89), ('dice-3', 0.896, 1.09), ('dice-3', 1.102, 1.25), ('dice-3', 1.258, 1.49)],
}
# loudest sample of each group. Within a group every cut is brought to the same loudness (its busiest 50 ms).
PEAK = {'throw': 0.85, 'knock': 0.6, 'shake': 0.42}


def load(name):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'src' / (name + '.m4a')), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype='<f4').astype(float)
    return sosfiltfilt(butter(2, 110, 'highpass', fs=SR, output='sos'), x)   # the room's rumble


def cut(x, a, b):
    y = x[int(a * SR):int(b * SR)].copy()
    fi, fo = int(0.0015 * SR), int(min(0.12, (b - a) * 0.45) * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    return y


def loud(y):
    n = int(0.05 * SR)
    return np.sqrt(np.convolve(y ** 2, np.ones(n) / n, 'full').max())


src = {n: load(n) for n in {c[0] for g in CUTS.values() for c in g}}
out, table, t = [], {}, 0
for group, cuts in CUTS.items():
    ys = [cut(src[n], a, b) for n, a, b in cuts]
    ys = [y / loud(y) for y in ys]
    k = PEAK[group] / max(abs(y).max() for y in ys)
    table[group] = []
    for y in ys:
        table[group].append([round(t / SR, 5), round(len(y) / SR, 5)])
        out += [y * k, np.zeros(int(GAP * SR))]
        t += len(y) + int(GAP * SR)
wav = np.concatenate(out)
wavfile.write(HERE / 'sounds.wav', SR, np.round(wav * 32767).astype('<i2'))
(HERE / 'sounds.json').write_text(json.dumps(table) + '\n')
print('sounds.wav %.1f s, %d KB' % (len(wav) / SR, (HERE / 'sounds.wav').stat().st_size / 1024), {g: len(c) for g, c in table.items()})
