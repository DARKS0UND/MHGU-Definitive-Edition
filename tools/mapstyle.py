"""mapstyle.py : GU's way of drawing the in-quest map pictures, for the screens of the ported maps (tools/mapui4u2gu.py,
tools/mapui3u.py and the MH4U maps' own build_*_ui.py).

GU's pictures are 128-pixel drawings at 2x, and where both games have a map they are MH4U's own (C, compared):
  whole map: the same pixels (4U m03 / m04 / m15 / m17 / m11 / m12 / m16 / m09 / m20 / m10 = GU 13 / 14 / 12 / 5 / 9 /
    10 / 16 / 19 / 20 / 25). The dots of the ways have the colour of the area they are nearer to, which the 3DS's
    texture compression took out of MH4U's: colour_ways() puts it back.
  area: MH4U's layout (lyt mNNaNN_map.arc) in one picture, 44 areas of the first four compared: the arrows of its group
    g_yaji and the numbers of its layer suji where their panes are. GU moved the arrows outward until they are off the
    ground, and added the numbers on the camp's own map: area4u() does both, with GU's glyphs.
"""
import collections, itertools, math, os, re, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths                                         # noqa: E402
sys.path.insert(0, paths.GU_PY)
import arcpack, tex                                  # noqa: E402
from romfs import RomFS                              # noqa: E402

N = 128                                              # a picture's pixels (GU draws each 2 x 2)

# GU's glyphs in its pictures of the Dunes: (area, x, y, width, height) in the 256-pixel picture. Arrows clockwise from
# the east; the numbers of the exits (0 the camp) and, larger, of the area itself
ARROWS = ((11, 192, 116, 28, 36), (9, 168, 182, 26, 28), (0, 104, 196, 36, 28), (4, 32, 186, 26, 28),
          (7, 0, 72, 28, 36), (1, 40, 80, 28, 28), (0, 114, 42, 34, 28), (6, 170, 54, 30, 26))
TO = ((1, 132, 224, 24, 22), (0, 122, 14, 12, 24), (0, 112, 226, 20, 24), (1, 20, 58, 20, 24), (1, 120, 16, 20, 24),
      (4, 32, 14, 20, 24), (2, 64, 218, 20, 24), (2, 18, 8, 20, 24), (5, 14, 170, 20, 24), (7, 6, 114, 20, 24),
      (4, 16, 220, 32, 24), (10, 4, 84, 26, 24))
OWN = (None, (1, 194, 70, 14, 30), (2, 176, 36, 26, 30), (3, 28, 46, 24, 30), (4, 178, 36, 24, 30),
       (5, 196, 190, 24, 30),
       (6, 52, 42, 24, 30), (7, 200, 58, 24, 30), (8, 48, 48, 24, 30), (9, 40, 42, 24, 30), (10, 186, 188, 38, 30),
       (11, 44, 56, 28, 30))
DOT = (5, 68, 182, 12, 12)                           # before the arrow of a one-way drop, twice
# and in its whole maps, 128 pixels: (x, y, width, height) of the camp's icon and the numbers in the Dunes', and of the
# heads on a one-way line, (stage, ..), down and down to the right
WHOLE = ((118, 110, 9, 8), (99, 75, 6, 12), (64, 95, 10, 12), (81, 64, 10, 12), (109, 9, 10, 12), (82, 20, 10, 12),
         (47, 114, 10, 12), (27, 68, 10, 12), (16, 102, 10, 12), (27, 43, 10, 12), (43, 3, 14, 12), (10, 2, 12, 12))
HEADS = ((5, 9, 57, 7, 4), (14, 78, 76, 6, 6))
GLOW = 34                                               # how much wider its mark of the hunter's area is than the area

_rom = RomFS(paths.GU_ROMFS)
_dunes = {}


def glyph(at):
    area, x, y, w, h = at
    if area not in _dunes:
        ents = arcpack.read(_rom.read('/nativeNX/eng/arc/stage/mapUI/m05d/a%02d_ui_eng.arc' % area))[1]
        _dunes[area] = tex.decode(next(d for p, t, d in ents if t == 0x241f5deb and 'm05a%02d' % area in p))
    return _dunes[area][y:y + h:2, x:x + w:2]


def spread(mask, n=1):
    """mask and what lies within n steps of it"""
    for _ in range(n):
        m = np.pad(mask, 1)
        mask = m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
    return mask


def pieces(mask, near=((1, 0), (-1, 0), (0, 1), (0, -1))):
    """the connected parts of a mask, as index arrays (rows, columns)"""
    left, out = mask.copy(), []
    for start in zip(*np.nonzero(mask)):
        if not left[start]: continue
        left[start] = False
        todo, cells = collections.deque([start]), []
        while todo:
            j, i = todo.popleft()
            cells.append((j, i))
            for q in ((j + a, i + b) for a, b in near):
                if 0 <= q[0] < mask.shape[0] and 0 <= q[1] < mask.shape[1] and left[q]:
                    left[q] = False
                    todo.append(q)
        out.append(tuple(np.array(cells).T))
    return out


def put(img, g, x, y, taken):
    h, w = g.shape[:2]
    part, a = img[y:y + h, x:x + w], g[:, :, 3:4] / 255.0
    part[:, :, :3] = g[:, :, :3] * a + part[:, :, :3] * (1 - a)
    part[:, :, 3] = np.maximum(part[:, :, 3], g[:, :, 3])
    taken[y:y + h, x:x + w] = True


def free_spot(taken, g, want):
    """the free place for a glyph whose middle is nearest to `want`"""
    h, w = g.shape[:2]
    s = np.pad(np.cumsum(np.cumsum(taken, 0), 1), ((1, 0), (1, 0)))
    full = s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w]
    y, x = np.nonzero(full == 0)
    n = np.argmin(np.hypot(x + w / 2 - want[0], y + h / 2 - want[1]))
    return x[n], y[n]


def arrow(d):
    """GU's arrow in the direction d (x, y)"""
    g = glyph(ARROWS[round(np.arctan2(d[1], d[0]) / (np.pi / 4)) % 8]).copy()
    for part in pieces(g[:, :, 3] > 40):
        if len(part[0]) < 30: g[part] = 0                                       # what the cut has of a number beside it
    return g


# ---------------------------------------------------------------- MH4U's layouts

def lyt_panes(lyt):
    """{name: pane} of every pane / group record (+4 name offset, +8 record size, +0xc pos x, y); picture panes (0x6c)
    also w / h, scale, UV, rotation (+0x48, 65536 = 360), flags (+0x54), texture index (+0x58), file offset (draw
    order); and the lyt's texture paths in header order"""
    out = {}
    for m in re.finditer(rb'([A-Za-z]\w+)\0', lyt):
        no = m.start()
        for o in range(0, no, 4):
            if struct.unpack_from('<I', lyt, o + 4)[0] != no: continue
            sz = struct.unpack_from('<I', lyt, o + 8)[0]
            if sz < 0x40 or o + sz > len(lyt): continue
            p = {'off': o, 'size': sz, 'pos': struct.unpack_from('<2f', lyt, o + 0xc)}
            if sz == 0x6c:
                p.update(wh=struct.unpack_from('<2f', lyt, o + 0x18), scale=struct.unpack_from('<2f', lyt, o + 0x20),
                         uv=struct.unpack_from('<4f', lyt, o + 0x28),
                         rot=struct.unpack_from('<f', lyt, o + 0x48)[0] * 360 / 65536,
                         flags=struct.unpack_from('<I', lyt, o + 0x54)[0],
                         tex=struct.unpack_from('<I', lyt, o + 0x58)[0])
            out[m.group(1).decode()] = p
            break
    texs = [s.decode() for s in re.findall(rb'((?:eng\\)?lyt\\[\w\\]+)\0', lyt)]
    return out, texs



def labels4u(lyt, ends, named=None):
    """[(arrow's place, its direction, a one-way drop?, number's place or None, area)] for `ends`, our exits [(u, v,
    area)] in the picture's pixels: each has the arrow of MH4U's layout it is nearest to (the pairs that are nearest
    together; an exit MH4U draws no arrow for is left out). named: {our area number: MH4U's}, where they differ"""
    panes = lyt_panes(lyt)[0]
    arrows = [p for n, p in panes.items() if re.search(r'_yaji\d', n)]
    at = {}
    for n, p in panes.items():
        m = re.fullmatch(r'ui\d+a\d+_(\d+|camp)(?:_\d)?', n)
        q = -np.array(p['pos'])
        if m: at.setdefault(m[1], []).append(q + (200, 120) if q[0] < 0 else q)     # < 0: not in the group that stands
                                                                                # there (the camp's icon, its map)
    far = np.array([[np.hypot(-a['pos'][0] - u, -a['pos'][1] - v) for a in arrows] for u, v, _ in ends])
    n = min(len(ends), len(arrows))
    pairs = min((list(zip(some, order)) for some in itertools.combinations(range(len(ends)), n)
                 for order in itertools.permutations(range(len(arrows)), n)),
                key=lambda ps: sum(far[e, a] for e, a in ps))
    out = []
    for e, a in pairs:
        to, t = ends[e][2], math.radians(arrows[a]['rot'])
        name = str((named or {}).get(to, to)) if to else 'camp'
        mids = at.get(name) or [q for c in name if len(name) > 1 for q in at.get(c, ())]    # m02's 10: panes 1 and 0
        place = -np.array(arrows[a]['pos'])
        if len(mids) > len(str(to)): mids = [min(mids, key=lambda q: np.hypot(*(q - place)))]   # one number per exit
        out.append((place, np.array([math.sin(t), -math.cos(t)]), arrows[a]['wh'][1] > 20,
                    np.mean(mids, 0) if mids else None, to))
    return out



def corner(p, g):
    """the top left pixel of a glyph with its middle at p, inside the picture"""
    return tuple(int(np.clip(round(c - s / 2), 0, N - s)) for c, s in zip(p, g.shape[1::-1]))


def labelled(img, labels, own=None):
    """a picture (128 pixels) with GU's arrows and numbers at `labels` [(arrow's place, its direction, a one-way drop?,
    number's place or None, area)], and the area's own number where the picture lacks it: (picture, [(x, y, area)] of
    the numbers' middles)"""
    out, places, numbers = img.astype(float), [], []
    land = out[:, :, 3] > 100
    taken = spread(land, 2)
    for p, d, drop, number, to in labels:
        parts = [(arrow(d), 0)] + drop * [(glyph(DOT), 8), (glyph(DOT), 14.5)]
        for push in range(5 * drop, 24):                                        # off the ground, as GU's are
            spots = [(g, *corner(p + (push - back) * d, g)) for g, back in parts]
            if not any((taken[y:y + len(g), x:x + g.shape[1]] & (g[:, :, 3] > 100)).any() for g, x, y in spots): break
        for g, x, y in spots: put(out, g, x, y, taken)
        numbers.append((glyph(TO[to]), p + (push + 14) * d if number is None else number + push * d, to))
    for g, want, to in numbers:
        x, y = free_spot(taken, g, want)
        put(out, g, x, y, taken)
        places.append((x + g.shape[1] / 2, y + g.shape[0] / 2, to))
    if own: put(out, glyph(OWN[own]), *free_spot(taken, glyph(OWN[own]), np.argwhere(land).mean(0)[::-1]), taken)
    return out.round().astype(np.uint8), places


def area4u(img, lyt, ends, named=None):
    """MH4U's picture of an area (its atlas' left 128 pixels) with the arrows and numbers of its layout at `ends`"""
    return labelled(img[:N, :N], labels4u(lyt, ends, named))


def lights(img, places, area):
    """GU's lights on an area's picture (128 pixels) with its numbers at `places` (labelled()): [(area, x, y, size)]
    from the middle of its 256 pixels, one behind the area itself, first, and one behind the number of each way out.
    The place and size of the first are the mean rule of 103 of GU's own (9 and 30 pixels off)"""
    y, x = max(pieces((img[:, :, 3] > 128) & (img[:, :, :3].max(2) > 46)), key=lambda p: len(p[0]))
    own = area, 2 * x.mean() - 127, 2 * y.mean() - 127, 1.39 * (np.ptp(x) + np.ptp(y))
    return [own] + [(to, 2 * u - N, 2 * v - N, 46.0) for u, v, to in places]


# ---------------------------------------------------------------- whole maps

ROUND = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


def around(mask):
    """mask and the eight neighbours of what is in it"""
    m = np.pad(mask, 1)
    return np.any([np.roll(m, (j, i), (0, 1)) for j in (-1, 0, 1) for i in (-1, 0, 1)], 0)[1:-1, 1:-1]


def whole_map(stage):
    """GU's whole map of a stage, 128 pixels"""
    ents = arcpack.read(_rom.read('/nativeNX/eng/arc/stage/map_com/m%02d_eng.arc' % stage))[1]
    return tex.decode(next(d for p, t, d in ents if t == 0x241f5deb and 'HD_map' in p))[::2, ::2]


def whole_glyph(k):
    """the number of area k (0 the camp's icon) as GU's whole maps have it"""
    x, y, w, h = WHOLE[k]
    g = whole_map(5)[y:y + h, x:x + w].copy()
    g[~around((g[:, :, 3] > 128) & (g[:, :, :3].min(2) > 215))] = 0             # what the cut has of a way beside it
    return g


def head(d):
    """(the head of a one-way line in the direction d, white where it takes the line's colour; the pixel of its tip)"""
    stage, x, y, w, h = HEADS[d[0] != 0 and d[1] != 0]
    g, tip = whole_map(stage)[y:y + h, x:x + w].copy(), (h - 1, w - 1 if d[0] and d[1] else w // 2)
    g[(g[:, :, 3] > 128) & (g[:, :, :3].max(2) >= 46), :3] = 255
    if d[0] and not d[1]: g, tip = g.transpose(1, 0, 2), tip[::-1]              # to the right
    if d[0] < 0: g, tip = g[:, ::-1], (tip[0], g.shape[1] - 1 - tip[1])
    if d[1] < 0: g, tip = g[::-1], (g.shape[0] - 1 - tip[0], tip[1])
    return g, tip


def draw_way(img, points, one_way=False):
    """a way through `points` [(x, y)] as GU draws one: every other pixel of it a dot (white here: colour_ways()), black
    above it or on its left, on both sides if one-way, with a head early on its longest part and one at its end. Returns
    its pixels [(x, y)]"""
    path = [tuple(points[0])]
    for x, y in points[1:]:
        while path[-1] != (x, y):
            path.append(tuple(int(a + np.sign(b - a)) for a, b in zip(path[-1], (x, y))))
    steps = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])]
    for (x, y), (dx, dy) in zip(path, steps + steps[-1:]):
        for side in (-1, 1) if one_way or dx and dy else (-1,):
            q = (y, x + side) if dy else (y + side, x)
            if 0 <= q[0] < N and 0 <= q[1] < N: img[q] = (0, 0, 0, 255)
    for i, (x, y) in enumerate(path): img[y, x] = (0, 0, 0, 255) if i % 2 else (255, 255, 255, 255)
    if not one_way: return path
    runs = [list(r) for _, r in itertools.groupby(range(len(steps)), key=lambda i: steps[i])]
    longest = max(runs, key=len)
    # the path's last pixels lie in the area
    for i, d in ((longest[len(longest) // 4], steps[longest[0]]), (len(path) - 3, steps[-1])):
        g, tip = head(d)
        x, y = path[i][0] - tip[1], path[i][1] - tip[0]
        part, solid = img[y:y + g.shape[0], x:x + g.shape[1]], g[:, :, 3] > 128
        part[solid] = g[solid]
    return path


def hidden(path, ground):
    """does a way (draw_way()) run behind this ground? Its last pixels lie in the areas it joins"""
    return any(ground[y, x] for x, y in path[3:-3])


def shrunk(img, f, at):
    """(an area's picture without arrows as GU's whole maps have one, its ground): f times smaller, its middle at the
    pixel `at`, the commonest colour of each cell, a darker rim, a black edge"""
    lit = (img[:, :, 3] > 128) & (img[:, :, :3].max(2) > 40)                    # not the picture's own black edge
    mid = np.argwhere(lit).mean(0) + 0.5
    out = np.zeros((N, N, 4), np.uint8)
    for y in range(N):
        for x in range(N):
            j, i = [int(round(m + (q - c) * f)) for m, q, c in zip(mid, (y, x), at[::-1])]
            if min(j, i) < 0: continue
            solid, ground = [q[j:int(round(j + f)), i:int(round(i + f))] for q in (img[:, :, 3] > 128, lit)]
            if solid.size < int(f) ** 2 or solid.mean() < 0.5 or not ground.any(): continue
            cell = img[j:int(round(j + f)), i:int(round(i + f))][ground]
            out[y, x] = (*collections.Counter(tuple(int(v) for v in c[:3]) for c in cell).most_common(1)[0][0], 255)
    ground = out[:, :, 3] > 0
    rim = ground & around(~ground)
    out[rim, :3] = out[rim, :3] * 0.72
    out[around(ground) & ~ground] = (0, 0, 0, 255)
    return out, ground


def highlight(ground):
    """(position, size) of GU's mark of the hunter's area around this ground of a whole map, in its 256 pixels"""
    y, x = np.nonzero(ground)
    lo, hi = 2 * np.array([x.min(), y.min()]), 2 * np.array([x.max() + 1, y.max() + 1])
    return (lo + hi) / 2 - 128, hi - lo + GLOW


def colour_ways(img):
    """MH4U's whole map with the dots of its ways in the colour of the area they are nearer to along the way"""
    out, op, rgb = img.copy(), img[:, :, 3] > 128, img[:, :, :3].astype(int)
    black = op & (rgb.max(2) < 46)
    parts = pieces(op & ~black)
    white = [p for p in parts if np.median(rgb[p].min(1)) > 215]                # the numbers and the camp's icon
    areas = [p for p in parts if len(p[0]) >= 12 and not any(p is w for w in white)]
    dots = np.zeros_like(op)
    for p in parts:
        if len(p[0]) < 12: dots[p] = True                                       # the heads' colour too
    owner, todo = np.full(op.shape, -1), collections.deque()
    way = op & (black | dots)
    def reach(j, i, k):
        for a, b in ROUND:
            q = j + a, i + b
            if 0 <= q[0] < op.shape[0] and 0 <= q[1] < op.shape[1] and way[q] and owner[q] < 0:
                owner[q] = k
                todo.append(q)
    for k, p in enumerate(areas):
        for j, i in zip(*p): reach(j, i, k)
    while todo: reach(*(q := todo.popleft()), owner[q])
    for p in pieces(way & (owner < 0), ROUND):                                  # a way that touches no area
        owner[p] = np.argmin([np.hypot(p[0][:, None] - a[0], p[1][:, None] - a[1]).min() for a in areas])
    for k, p in enumerate(areas):
        light = rgb[p][rgb[p].sum(1) >= np.median(rgb[p].sum(1))]
        out[dots & (owner == k), :3] = np.median(light, 0).round()
    return out
