"""Cuts the drawing of the old inlaid case (src/board_drawn.png, 1178 x 1000: two leaves one above the other, the
points lying sideways) into pieces the board puts back together at its own exact geometry, whatever the screen:

  points.webp   every whole point of the drawing, each in a cell of its own (CW x CH), base at the top, its tip on
                the cell's centre line, the half dark triangles either side. The walnut of the dark triangles is
                evened out (same tone from cell to cell, the grain kept) so neighbouring points sit on one ground.
  rosette.webp  the rosette with its walnut frame, made whole and symmetric: the cleanest quarter mirrored four ways.
  band.webp     the plain olive of the centre band, a tile that repeats side by side.

game.html (PH) knows the sizes below.
    python3 design/board/make_board.py"""
import pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = pathlib.Path(__file__).resolve().parent
src = Image.open(HERE / 'src' / 'board_drawn.png').convert('RGB')
A = np.asarray(src).astype(np.float32)

CW, CH = 70, 370          # one point's cell: as wide as the points' pitch in the drawing, as long as a point
HALF = 34.5               # half the pitch

# tips of the whole points (pixels in the drawing), per side: (x of the base, x of the tip side, tips' y)
SIDES = [
    (66, 436, [124, 191, 260, 331, 401]),            # upper leaf, left
    (1106, 738, [122, 187, 255, 328, 395]),          # upper leaf, right
    (66, 436, [606, 673, 742, 812, 880]),            # lower leaf, left
    (1106, 738, [627, 692, 760, 829, 889]),          # lower leaf, right
]
cells = []
for xb, xt, tips in SIDES:
    for ty in tips:
        x0, x1 = min(xb, xt), max(xb, xt)
        c = src.crop((x0, int(round(ty - HALF)), x1, int(round(ty + HALF))))
        if xb > xt: c = c.transpose(Image.Transpose.FLIP_LEFT_RIGHT)       # base on the left
        c = c.resize((CH, CW), Image.LANCZOS).transpose(Image.Transpose.ROTATE_270)   # base at the top
        cells.append(np.asarray(c).astype(np.float32))

# even out the dark walnut: its local tone (a soft average of the dark pixels only) is pulled to one tone for all
def lum(a): return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
# the dark ground is everything outside the point's triangle (base across the top, tip at the bottom centre),
# kept a few pixels off its bone border
yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
halfw = (CW / 2) * (1 - yy / (CH - 3))                   # the triangle's half width at each height
outside = np.clip((np.abs(xx - CW / 2) - halfw - 2.5) / 2.5, 0, 1)
masks = [outside * np.clip((150 - lum(c)) / 30, 0, 1) for c in cells]   # leave the pale strips alone
target = sum((c * m[..., None]).sum((0, 1)) for c, m in zip(cells, masks)) / sum(m.sum() for m in masks)
out = []
for c, m in zip(cells, masks):
    num = np.stack([nd.gaussian_filter(c[..., k] * m, 14) for k in range(3)], 2)
    den = nd.gaussian_filter(m, 14)[..., None]
    local = num / np.maximum(den, 1e-3)
    fixed = c * (target / np.maximum(local, 1))
    w = (m * 0.9)[..., None]
    out.append(np.clip(c * (1 - w) + fixed * w, 0, 255))
sheet = np.concatenate(out, 1).astype(np.uint8)
Image.fromarray(sheet).save(HERE / 'points.webp', quality=92)
print('points.webp', len(out), 'cells of', (CW, CH))

# the rosette: centred on its diamond, the top-left quarter mirrored into the other three
def rosette(cx, cy, h=147):
    sq = np.asarray(src.crop((int(cx - h), int(cy - h), int(cx + h), int(cy + h)))).copy()
    n = sq.shape[0] // 2
    q = sq[:n, :n]
    top = np.concatenate([q, q[:, ::-1]], 1)
    return np.concatenate([top, top[::-1]], 0)
Image.fromarray(rosette(587.5, 282.5)).save(HERE / 'rosette.webp', quality=94)
print('rosette.webp', 2 * 147)

# the centre band's plain olive: the strip above the upper rosette, its ends mirrored so it tiles
band = np.asarray(src.crop((442, 82, 731, 130))).astype(np.float32)
band = np.concatenate([band, band[:, ::-1]], 1)
Image.fromarray(band.astype(np.uint8)).save(HERE / 'band.webp', quality=92)
print('band.webp', band.shape[1::-1])
