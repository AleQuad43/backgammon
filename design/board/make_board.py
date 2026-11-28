"""Makes the board's surface (board.webp) from the drawing of the old inlaid case (src/board_drawn.png, 1178 x 1000:
two leaves one above the other, the points lying sideways). It is turned a quarter clockwise so the points run up
and down as on the app's board: a leaf's left-hand points become the top row, its right-hand ones the bottom row.
The board (game.html, PH) cuts the rows and the two rosettes out of it, in the turned picture's pixels:
  lower leaf -> left half, upper leaf -> right half.
    python3 design/board/make_board.py"""
import pathlib
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
im = Image.open(HERE / 'src' / 'board_drawn.png').convert('RGB').transpose(Image.Transpose.ROTATE_270)
im.save(HERE / 'board.webp', quality=92)
print('board.webp', im.size)

# The ground between the rows (beside the rosettes): walnut taken from the wide ends of the dark points, the pieces
# laid over one another with soft edges and random turns, so it is the same wood, grain running up and down.
import numpy as np
a = np.asarray(im).astype(np.float32)
patches = [(130, 392, 176, 432), (414, 396, 450, 432), (677, 392, 731, 430), (822, 392, 868, 432)]
W, H = 384, 192
rnd = np.random.default_rng(7)
out = np.zeros((H, W, 3), np.float32); wsum = np.zeros((H, W, 1), np.float32)
base = np.median(np.concatenate([a[y0:y1, x0:x1].reshape(-1, 3) for x0, y0, x1, y1 in patches]), 0)
for n in range(260):
    x0, y0, x1, y1 = patches[rnd.integers(len(patches))]
    p = a[y0:y1, x0:x1]
    if rnd.random() < 0.5: p = p[:, ::-1]
    if rnd.random() < 0.5: p = p[::-1]
    ph, pw = p.shape[:2]
    yy, xx = np.mgrid[0:ph, 0:pw]
    wgt = (np.sin(np.pi * (yy + 0.5) / ph) * np.sin(np.pi * (xx + 0.5) / pw))[..., None] ** 1.5
    ox, oy = rnd.integers(-pw // 2, W - pw // 2), rnd.integers(-ph // 2, H - ph // 2)
    for dy in (0, -H, H):           # wrap round, so the tile repeats without a seam
        for dx in (0, -W, W):
            X0, Y0 = ox + dx, oy + dy
            xs, ys = max(0, X0), max(0, Y0); xe, ye = min(W, X0 + pw), min(H, Y0 + ph)
            if xe <= xs or ye <= ys: continue
            out[ys:ye, xs:xe] += p[ys - Y0:ye - Y0, xs - X0:xe - X0] * wgt[ys - Y0:ye - Y0, xs - X0:xe - X0]
            wsum[ys:ye, xs:xe] += wgt[ys - Y0:ye - Y0, xs - X0:xe - X0]
g = np.where(wsum > 0.05, out / np.maximum(wsum, 1e-6), base)
# same tone as the wood where the rows end (the dark pieces there, leaving out the pale tips and strips), so the
# ground carries straight on from the rows
ends = np.concatenate([a[400:430, 80:920].reshape(-1, 3), a[743:773, 80:920].reshape(-1, 3)])
ends = ends[ends.mean(1) < 95]
g = g * (ends.mean(0) / g.reshape(-1, 3).mean(0))
Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).save(HERE / 'ground.webp', quality=92)
print('ground.webp', (W, H))
