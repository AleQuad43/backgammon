"""Cuts the drawing of the old inlaid case (src/board_drawn.png, 1178 x 1000: two leaves one above the other, the
points lying sideways) into pieces the board puts back together at its own exact geometry, whatever the screen:

  points.webp   20 cells, each a copy of the drawing's most complete point (MODEL) on its own walnut; one cell each (CW x CH), base at the top, its tip on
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
# exact geometry for every point: the drawing's inside of the point within one precise triangle, a crisp bone border
# along its two sides, and outside it nothing but walnut (so no stray bits of neighbouring points)
rnd = np.random.default_rng(11)
inside = np.clip((halfw - np.abs(xx - CW / 2) - 3.2) / 1.0, 0, 1)            # the point's face, inside the border
edge = np.clip((halfw - np.abs(xx - CW / 2)) / 1.0, 0, 1) - inside            # the bone border, ~3 px
# walnut to lay outside the points: pieces of the wide dark ends of the triangles, overlapped with soft edges
pool = [(c, x0) for c in out for x0 in (1, CW - 15)]
def walnut():
    acc = np.zeros((CH, CW, 3), np.float32); ws = np.zeros((CH, CW, 1), np.float32)
    for _ in range(90):
        c, x0 = pool[rnd.integers(len(pool))]
        p = c[CH - 120:CH - 8, x0:x0 + 14]
        if rnd.random() < 0.5: p = p[::-1]
        ph, pw = p.shape[:2]
        yy2, xx2 = np.mgrid[0:ph, 0:pw]
        wgt = ((np.sin(np.pi * (yy2 + 0.5) / ph) * np.sin(np.pi * (xx2 + 0.5) / pw)) ** 2)[..., None]
        oy, ox = rnd.integers(-ph // 2, CH - ph // 2), rnd.integers(-pw // 2, CW - pw // 2)
        ys, xs = max(0, oy), max(0, ox); ye, xe = min(CH, oy + ph), min(CW, ox + pw)
        if ye <= ys or xe <= xs: continue
        acc[ys:ye, xs:xe] += p[ys - oy:ye - oy, xs - ox:xe - ox] * wgt[ys - oy:ye - oy, xs - ox:xe - ox]
        ws[ys:ye, xs:xe] += wgt[ys - oy:ye - oy, xs - ox:xe - ox]
    return np.where(ws > 0.02, acc / np.maximum(ws, 1e-6), target)
bone = np.array([232, 214, 172], np.float32)
clean = []
def fit(c):
    """stretch the point's pale face so its two sides meet the bone border exactly (the drawing's faces are not all as
    wide as the triangle): the face's sides are found row by row, straightened into two lines, and every row of the
    face is mapped from between those lines to between the border's; past the end of the face, toward the tip, the
    rows are left as they are"""
    c = c.copy(); Lc = lum(c); rows = []
    for y in range(CH):
        hw = halfw[y, 0] - 3.2
        if hw < 3: break
        a0, b0 = CW / 2 - hw, CW / 2 + hw
        lo, hi = int(max(0, a0 - 5)), int(min(CW, b0 + 5))
        idx = np.where(Lc[y, lo:hi] > 115)[0] + lo
        if len(idx) >= 0.6 * (b0 - a0): rows.append((y, idx.min(), idx.max()))
    if len(rows) < 20: return c
    r = np.array(rows, np.float32)
    pl = np.polyfit(r[:, 0], r[:, 1], 1); pr = np.polyfit(r[:, 0], r[:, 2], 1)
    xs = np.arange(CW, dtype=np.float32)
    for y in range(int(r[:, 0].max()) + 1):
        hw = halfw[y, 0] - 3.2; a0, b0 = CW / 2 - hw, CW / 2 + hw
        l, rr = np.polyval(pl, y), np.polyval(pr, y)
        src_x = l + (xs - a0) / max(1e-3, b0 - a0) * (rr - l)
        sel = (xs >= a0) & (xs <= b0)
        for k in range(3): c[y, sel, k] = np.interp(src_x[sel], xs, c[y, :, k])
    return c
# every point is drawn the same: the drawing's points differ (dashes missing on one side, faces cut unevenly), so the
# most complete one (dashes on both sides, at the base and toward the tip) lends its face and border to all twenty;
# only the walnut around them stays each cell's own
MODEL = 6
model = fit(out[MODEL])
for c in out:
    c = model
    wn = walnut()
    wn = wn * (target / wn.reshape(-1, 3).mean(0))                        # one walnut tone for all
    grain = 1 + (rnd.random((CH, CW)) - 0.5) * 0.08
    face = c * inside[..., None] + wn * (1 - inside[..., None] - edge[..., None]) + (bone * grain[..., None]) * edge[..., None]
    clean.append(np.clip(face, 0, 255))
out = clean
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
# drawn at four times the size and gone over as if in coloured pencil: the soft colour kept underneath, the grain
# put back as fine strokes, light and dark, running along the strip, so it stays crisp when the band is tall
band = src.crop((442, 82, 731, 130))
K = 4
big = np.asarray(band.resize((band.width * K, band.height * K), Image.LANCZOS)).astype(np.float32)
big = nd.gaussian_filter(big, (5, 40, 0))                 # the colour underneath, smooth
rnd = np.random.default_rng(3)
h, w = big.shape[:2]
ink = np.zeros((h, w), np.float32)
for _ in range(3200):                                     # pencil strokes along the grain, each a little wavy
    y, x, ln = rnd.uniform(0, h), rnd.uniform(-60, w), rnd.uniform(40, 260)
    amp, ph, wd, v = rnd.uniform(0.3, 1.2), rnd.uniform(0, 6.3), rnd.uniform(0.6, 1.3), rnd.choice([-1, 1, 1]) * rnd.uniform(0.3, 1)
    xs = np.arange(int(max(0, x)), int(min(w, x + ln)))
    if not len(xs): continue
    ys = y + amp * np.sin(xs / 37 + ph)
    t = np.clip((xs - x) / ln, 0, 1)
    fade = np.sin(np.pi * t) ** 0.6                       # strokes start and end soft
    for dy in range(-2, 3):
        yy = np.clip((ys + dy).astype(int), 0, h - 1)
        wgt = np.clip(1 - abs(dy) / wd, 0, 1) * fade
        ink[yy, xs] += v * wgt
ink = np.clip(ink, -2, 2)
paper = (rnd.random((h, w)) - 0.5) * 0.06                 # the tooth of the paper
lit = 1 - 0.2 * np.clip(ink, 0, None) + 0.09 * np.clip(-ink, 0, None) + paper
big = np.clip(big * lit[..., None], 0, 255)
# halfway toward the walnut between the points, so the band belongs with the rest of the ground
m = big.reshape(-1, 3).mean(0)
big = big * 0.5 + big * (target * 1.35 / m) * 0.5
big = np.concatenate([big, big[:, ::-1]], 1)
Image.fromarray(big.astype(np.uint8)).save(HERE / 'band.webp', quality=92)
print('band.webp', big.shape[1::-1][1:])
