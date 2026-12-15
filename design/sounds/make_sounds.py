"""Cuts the recordings in sounds/src into the game's sounds: sounds.wav (all of them, one after the other) and
sounds.json (where each one is, in seconds: {group: [[start, length], …]}; board closings also say how far in the two
halves meet: [start, length, hit]). Needs ffmpeg, numpy and scipy.
    python3 design/sounds/make_sounds.py        then build_app.py, which copies both next to the page
WAV on purpose: every phone decodes it to the exact sample, so the cuts stay where they are. 32 kHz: the recordings have
nothing above 16 kHz, and the file is a quarter smaller.

It also makes home.m4a and game1/game2.m4a, the guitar behind the home screen and behind a board (compressed: here the
exact sample doesn't matter).

A new recording: put it in src/, add its cuts to CUTS (file, start, end in seconds; start just before the hit)."""
import json, pathlib, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt

HERE = pathlib.Path(__file__).resolve().parent
SR, GAP = 32000, 0.05

# Nolf's recordings, 12 and 13 December 2026 (Voice Memos on an iPad).
CUTS = {
    # two dice: a whole throw, from the landing to the last little bounce. game.html picks by length.
    'throw': [('dice-2', 1.592, 2.20), ('dice-4-no-shake', 1.172, 1.75), ('dice-5-picked-up', 3.382, 3.97),
              ('dice-1', 3.258, 4.32), ('dice-3', 1.738, 2.84), ('dice-6-rolling', 1.913, 2.98)],
    # one die thrown alone (the opening roll)
    'one': [('one-die-1', 1.598, 1.98), ('one-die-2', 1.267, 1.74), ('one-die-3', 1.025, 1.64)],
    # one bounce on its own: a die against the frame, the bar or the other die
    'knock': [('dice-3', 2.145, 2.212), ('dice-3', 2.343, 2.455), ('dice-3', 2.627, 2.76), ('dice-4-no-shake', 1.323, 1.398),
              ('dice-4-no-shake', 1.511, 1.553)],
    # the two dice clicking together in the hand
    'shake': [('dice-1', 1.504, 1.70), ('dice-1', 1.722, 1.87), ('dice-1', 1.886, 2.12), ('dice-1', 2.426, 2.60), ('dice-1', 2.888, 3.12),
              ('dice-2', 0.936, 1.065), ('dice-2', 1.128, 1.33), ('dice-3', 0.716, 0.89), ('dice-3', 1.102, 1.25), ('dice-3', 1.258, 1.49),
              ('dice-5-picked-up', 2.487, 2.60), ('dice-5-picked-up', 2.672, 2.85), ('dice-shake-long', 1.925, 2.104),
              ('dice-shake-long', 5.791, 5.97), ('dice-shake-long', 8.127, 8.306), ('dice-shake-long', 9.945, 10.124),
              ('dice-shake-long', 12.645, 12.824), ('dice-shake-long', 13.883, 14.062), ('dice-shake-long', 15.967, 16.146),
              ('dice-shake-long', 17.683, 17.862)],
    # the waiting dice gathered up by the hand; and (last) put down on the wood again
    'pick': [('dice-slide-2-gathered', 0.455, 0.72), ('dice-5-picked-up', 0.979, 1.15), ('dice-5-picked-up', 1.520, 1.72)],
    # a checker put down: on the board, on the bar, in the tray
    'wood': [('checker-on-wood', 1.233, 1.45)],
    'bar': [('checker-on-bar', 1.296, 1.52)],
    'off': [('checker-off', 1.501, 1.66)],
    # the doubling die put down
    'double': [('double', 1.848, 2.06)],
    # the board folded shut: the checkers tumble, the halves meet, all goes quiet
    'close': [('board-close-1', 1.675, 2.46), ('board-close-2', 1.81, 2.56), ('board-close-3', 1.14, 2.20)],
}
MEET = {'board-close-1': 2.088, 'board-close-2': 2.228, 'board-close-3': 1.761}   # when the halves meet
# loudest sample of each group. Within a group every cut is brought to the same loudness (its busiest 50 ms).
PEAK = {'throw': 0.85, 'one': 0.75, 'knock': 0.6, 'shake': 0.42, 'pick': 0.4, 'wood': 0.6, 'bar': 0.6, 'off': 0.5, 'double': 0.75, 'close': 0.85}
LOW = {'throw': 110, 'one': 110, 'knock': 110, 'shake': 110, 'pick': 150}   # cut below (Hz): the room's rumble; 55 for the rest


def load(name, low):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(HERE / 'src' / (name + '.m4a')), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype='<f4').astype(float)
    return sosfiltfilt(butter(2, low, 'highpass', fs=SR, output='sos'), x)


def cut(x, a, b):
    y = x[int(a * SR):int(b * SR)].copy()
    fi, fo = int(0.0015 * SR), int(min(0.12, (b - a) * 0.45) * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.cos(np.linspace(0, np.pi / 2, fo)) ** 2
    return y


def loud(y):
    n = int(0.05 * SR)
    return np.sqrt(np.convolve(y ** 2, np.ones(n) / n, 'full').max())


out, table, t = [], {}, 0
def add(group, y, *more):
    global t
    table.setdefault(group, []).append([round(t / SR, 5), round(len(y) / SR, 5)] + [round(m, 4) for m in more])
    out.extend([y, np.zeros(int(GAP * SR))])
    t += len(y) + int(GAP * SR)


for group, cuts in CUTS.items():
    ys = [cut(load(n, LOW.get(group, 55)), a, b) for n, a, b in cuts]
    ys = [y / loud(y) for y in ys]
    k = PEAK[group] / max(abs(y).max() for y in ys)
    for y, (n, a, b) in zip(ys, cuts):
        add(group, y * k, *([MEET[n] - a] if n in MEET else []))
wav = np.concatenate(out)
wavfile.write(HERE / 'sounds.wav', SR, np.round(wav * 32767).astype('<i2'))
(HERE / 'sounds.json').write_text(json.dumps(table) + '\n')
print('sounds.wav %.1f s, %d KB' % (len(wav) / SR, (HERE / 'sounds.wav').stat().st_size / 1024), {g: len(c) for g, c in table.items()})

# Nolf's guitar (14-15 December 2026): home.m4a behind the home screen, game1/game2.m4a behind a board, one of the two
# at random. Each from the first note to the last one dying away, then a breath of silence, because it plays again:
# at home hardly any, so it comes round again pressing on (Quad, 15 December).
# AAC, no tags (the recordings' own say when and on what they were made).
for out, src, A, B, TAIL, DB, BREATH in [('home', 'home-guitar', 0.77, 77.2, 1.0, 3, 0.25),
                             ('game1', 'game-guitar-1', 1.2, 219.9, 2.0, 0, 3.5),  # already loud: louder would clip
                             ('game2', 'game-guitar-2', 0.45, 191.8, 2.0, 0, 3.5)]:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(HERE / 'src' / (src + '.m4a')), '-map_metadata', '-1', '-fflags', '+bitexact', '-ac', '1', '-af',
                    'atrim=%g:%g,asetpts=PTS-STARTPTS,highpass=f=45,afade=t=in:d=0.03,afade=t=out:st=%g:d=%g,volume=%ddB,apad=pad_dur=%g' % (A, B, B - A - TAIL, TAIL, DB, BREATH),
                    '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', str(HERE / (out + '.m4a'))], check=True)
    print('%s.m4a %.1f s, %d KB' % (out, B - A + BREATH, (HERE / (out + '.m4a')).stat().st_size / 1024))
