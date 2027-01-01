"""icon3u.py : an MH3U monster icon redrawn as GU's are (ui_icons.py)

MH3U's icons are smooth drawings of 112 pixels (the Wii U's) in flat colours inside a dark brown outline. GU's are art
of 36 pixels, one colour each, without an outline; HD UI's are the same art with smooth edges. Both are made here from
MH3U's drawing: pixel() for GU's size, smooth() for HD UI's.
The result is a starting point, not a rule: it was looked at and accepted for both Qurupeco only. Every later port's is
put beside GU's own and shown to the maintainer first, and drawn by hand where it does not hold up.
"""
import numpy as np

OUTLINE = np.array((83, 69, 58))   # the outline's colour in every MH3U icon
FILL = 34                          # GU's art keeps one of its 36 pixels free on each side
LINE_WEIGHT = 0.8                  # a pixel is left empty when the outline covers more than this of the largest colour


def _flat(a):
    """the drawing's flat colours: those of pixels like their four neighbours, the most frequent first"""
    q = (a[..., :3] // 4).astype(int)
    key = q[..., 0] * 4096 + q[..., 1] * 64 + q[..., 2]
    key[a[..., 3] < 200] = -1
    c = key[1:-1, 1:-1]
    inner = (c >= 0) & (c == key[:-2, 1:-1]) & (c == key[2:, 1:-1]) & (c == key[1:-1, :-2]) & (c == key[1:-1, 2:])
    keys, n = np.unique(c[inner], return_counts=True)
    pal = []
    for k in keys[np.argsort(-n)]:
        v = a[key == k][:, :3].mean(0)
        if all(np.abs(v - p).max() > 20 for p in pal): pal.append(v)
    pal = np.array(pal[:24])
    line = int(np.abs(pal - OUTLINE).sum(1).argmin())
    assert np.abs(pal[line] - OUTLINE).max() < 12, (pal[line], 'is not the outline of an MH3U icon')
    return pal, line


def _dist(a, pal):
    return ((a[..., None, :3] - pal[None, None]) ** 2).sum(-1)


def pixel(art):
    """art (112 x 112 x 4) as 36 x 36 pixels: each takes the flat colour covering most of it"""
    a = art.astype(float)
    pal, line = _flat(a)
    lab = _dist(a, pal).argmin(-1)
    lab[(a[..., 3] < 128) | (lab == line)] = -1
    ys, xs = np.nonzero(lab >= 0)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    s = max(y1 - y0, x1 - x0) / FILL
    y0, x0 = y1 - s * FILL, x0 - (s * FILL - (x1 - x0)) / 2      # GU's stand on the lower edge, in the middle
    t = (np.arange(FILL * 8) + .5) / 8 * s
    rows, cols = (np.clip((o + t).astype(int), 0, len(lab) - 1) for o in (y0, x0))
    parts = lab[rows][:, cols].reshape(FILL, 8, FILL, 8).swapaxes(1, 2).reshape(FILL, FILL, -1)
    out = np.zeros((36, 36, 4), np.uint8)
    for r in range(FILL):
        for c in range(FILL):
            v, n = np.unique(parts[r, c], return_counts=True)
            k = v[(n * np.where(v < 0, LINE_WEIGHT, 1)).argmax()]
            if k >= 0: out[r + 1, c + 1] = *pal[k].round(), 255
    return out


def smooth(art, size):
    """art as size x size pixels without its outline: a pixel between a colour and the outline becomes that colour, as
    clear as the outline had covered it"""
    from PIL import Image
    a = art.astype(float)
    pal, line = _flat(a)
    d = _dist(a, pal)
    lab, sure = d.argmin(-1), (d.min(-1) < 200) & (a[..., 3] > 200)
    rgb, alpha = np.zeros(a.shape[:2] + (3,)), np.zeros(a.shape[:2])
    for y, x in zip(*np.nonzero(a[..., 3] >= 8)):
        if sure[y, x]:
            if lab[y, x] != line: rgb[y, x], alpha[y, x] = pal[lab[y, x]], 1
            continue
        around = slice(max(0, y - 2), y + 3), slice(max(0, x - 2), x + 3)
        near = [pal[k] for k in sorted(set(lab[around][sure[around]].tolist()) - {line})]
        # the mix of two colours nearby it is: a colour with the outline (0), or two colours of the drawing (60: only
        # when that is clearly nearer)
        mixes = [(pal[line], f, 0) for f in near] + [(f, g, 60) for f in near for g in near if f is not g]
        best = None
        for p, q, cost in mixes:
            t = float(np.clip(((a[y, x, :3] - p) * (q - p)).sum() / ((q - p) ** 2).sum(), 0, 1))
            e = ((p + t * (q - p) - a[y, x, :3]) ** 2).sum() + cost
            if best is None or e < best[0]: best = (e, p + t * (q - p), 1) if cost else (e, q, t)
        if best: rgb[y, x], alpha[y, x] = best[1], best[2] * a[y, x, 3] / 255
    ys, xs = np.nonzero(alpha > .5)
    cut = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
    h, w = alpha[cut].shape
    s = size * FILL / 36 / max(h, w)
    h, w = round(h * s), round(w * s)
    # colours times their opacity, so that clear parts add none
    pre = np.dstack([rgb * alpha[..., None], alpha * 255])[cut].astype(np.float32)
    pre = np.dstack([np.asarray(Image.fromarray(pre[..., k]).resize((w, h), Image.LANCZOS)) for k in range(4)])
    al = np.clip(pre[..., 3], 0, 255)
    out = np.zeros((size, size, 4), np.uint8)
    y, x = size - round(size / 36) - h, (size - w) // 2
    out[y:y + h, x:x + w, :3] = np.clip(pre[..., :3] / np.maximum(al, 1)[..., None] * 255, 0, 255)
    out[y:y + h, x:x + w, 3] = al
    return out
