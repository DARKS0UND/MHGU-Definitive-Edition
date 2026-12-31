"""mapui3u.py : the in-quest map screens of an MH3U map package (maps/3u/<MAP>), after its stage step.

  python3 tools/mapui3u.py MAP [--out DIR] [--preview DIR]
      write DIR/nativeNX/<lang>/arc/stage/mapUI/m<folder>d/aNN_ui_<lang>.arc (the areas, kind 49) and
      DIR/nativeNX/<lang>/arc/stage/map_com/m<folder>_<lang>.arc (the whole map, kind 55) for eng fre ger ita spa, and
      the English ones copied to chT / chS (default DIR = the package's romfs); --preview: the pictures as PNG

The whole map is 3U's own picture, the Wii U's (3 x 3 pixels for each of the 3DS's). 3U has no picture of a single
area, GU shows one: it is drawn here in the way Capcom drew the Misty Peaks' for GU (DEVIATION): the ground a hunter
reaches (our collision), in the colours the whole map gives it, black edges that fade out at the exits, a line where the
ground steps up, and GU's own arrows, numbers and camp icons, cut from its pictures of the Dunes. [stage] maprec in
package.toml holds each area's scale and place on its picture; this tool works them out and stops when the file says
something else.
"""
import argparse, collections, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths                                         # noqa: E402
sys.path.insert(0, paths.GU_PY)
import arcpack, hdtex, mapui4u2gu as mu, routes3u, sis, stage3u, stagenav, tex   # noqa: E402
from romfs import RomFS                              # noqa: E402

T_SIS, T_SBC, T_TEX = 0x065375d5, 0x51fc779f, 0x241f5deb
WIIU_MAP = os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe', 'arc', 'ID', 'map')
ART = {2: 'ID_map_06', 3: 'ID_map_08'}               # 3U's whole map by day
ART_PX, ART_X = 160, 3                               # its pixels over the map's width, and the size the Wii U draws one
GU_WIDTH = 60000.0                                   # a GU whole map (0x505858): 256 pixels
N, CELL = 128, 50.0                                  # an area picture's pixels (GU draws each 2 x 2); the ground's grid
EDGE, FADE, REACH = 2, 7, 17                         # pixels: black edge, fade at an exit, room for an arrow
GLOW = 34                                            # how much wider GU's highlights are than the areas (its Dunes)

# GU's glyphs in its pictures of the Dunes: (area, x, y, width, height) in the 256-pixel picture. Arrows clockwise from
# the east; the numbers of the exits (0 the camp) and, larger, of the area itself; the camp's tent and boxes by the kind
# of SIS point (stage3u.SPOTS)
ARROWS = ((11, 192, 116, 28, 36), (9, 168, 182, 26, 28), (0, 104, 196, 36, 28), (4, 32, 186, 26, 28),
          (7, 0, 72, 28, 36), (1, 40, 80, 28, 28), (0, 114, 42, 34, 28), (6, 170, 54, 30, 26))
TO = ((1, 132, 224, 24, 22), (0, 122, 14, 12, 24), (0, 112, 226, 20, 24), (1, 20, 58, 20, 24), (1, 120, 16, 20, 24),
      (4, 32, 14, 20, 24), (2, 64, 218, 20, 24), (2, 18, 8, 20, 24), (5, 14, 170, 20, 24), (7, 6, 114, 20, 24),
      (4, 16, 220, 32, 24), (10, 4, 84, 26, 24))
OWN = (None, (1, 194, 70, 14, 30), (2, 176, 36, 26, 30), (3, 28, 46, 24, 30), (4, 178, 36, 24, 30),
       (5, 196, 190, 24, 30),
       (6, 52, 42, 24, 30), (7, 200, 58, 24, 30), (8, 48, 48, 24, 30), (9, 40, 42, 24, 30), (10, 186, 188, 38, 30),
       (11, 44, 56, 28, 30))
CAMP = {0: TO[0], 1: (0, 148, 152, 22, 20), 2: (0, 108, 96, 22, 20)}

_rom = RomFS(paths.GU_ROMFS)
_dunes = {}


def glyph(at):
    area, x, y, w, h = at
    if area not in _dunes:
        ents = arcpack.read(_rom.read('/nativeNX/eng/arc/stage/mapUI/m05d/a%02d_ui_eng.arc' % area))[1]
        _dunes[area] = tex.decode(next(d for p, t, d in ents if t == T_TEX and 'm05a%02d' % area in p))
    return _dunes[area][y:y + h:2, x:x + w:2]


def spread(mask, n=1):
    """mask and what lies within n steps of it"""
    for _ in range(n):
        m = np.pad(mask, 1)
        mask = m[1:-1, 1:-1] | m[:-2, 1:-1] | m[2:, 1:-1] | m[1:-1, :-2] | m[1:-1, 2:]
    return mask


def pieces(mask):
    """the connected parts of a mask, as index arrays (rows, columns)"""
    left, out = mask.copy(), []
    for start in zip(*np.nonzero(mask)):
        if not left[start]: continue
        left[start] = False
        todo, cells = collections.deque([start]), []
        while todo:
            j, i = todo.popleft()
            cells.append((j, i))
            for q in ((j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)):
                if 0 <= q[0] < mask.shape[0] and 0 <= q[1] < mask.shape[1] and left[q]:
                    left[q] = False
                    todo.append(q)
        out.append(tuple(np.array(cells).T))
    return out


class Area:
    """an area's ground from above: `on` = what a hunter reaches up to the exits, `height`, on a grid of CELL"""

    def __init__(self, tables, g, k):
        name = 'stage\\%sd\\%sa%02dd\\' % (g, g, k)
        s = sis.parse(tables[name + '%sa%02dd-info' % (g, k), T_SIS])
        at = lambda r: np.array(struct.unpack_from('<3f', r, 4))
        self.points = [(struct.unpack_from('<H', r, 16)[0], at(r)) for r in s['sec'][0]]
        self.exits = [(r[17], at(r), *struct.unpack_from('<2f', r, 20)) for r in s['sec'][1]]
        starts = [at(r) for r in s['sec'][2]] + [p for kind, p in self.points if kind < 14]
        ground, wall = (stagenav.sbc_tris(tables[name + 'collision\\%sa%02dd-a-%s' % (g, k, x), T_SBC], floor_ids=True)
                        for x in ('g00', 'w00'))
        floors = ground[0][(np.abs(self.up(ground[0])) > 0.5) & (ground[1] != 0)]
        self.x0, self.z0 = floors[:, :, 0].min() - 3 * CELL, floors[:, :, 2].min() - 3 * CELL
        shape = [int((floors[:, :, a].max() - o) / CELL) + 4 for a, o in ((2, self.z0), (0, self.x0))]
        self.height = np.full(shape, -np.inf)
        for t in floors: self.fill(t)
        x, z = (np.arange(shape[1]) + 0.5) * CELL + self.x0, (np.arange(shape[0]) + 0.5) * CELL + self.z0
        shut = np.isinf(self.height)
        self.gates = []                                                         # the exits one walks into
        for _, (ex, ey, ez), r, h in self.exits:
            # not the ground above one (a drop: Sandy Plains 10 -> 11)
            in_it = ((x[None] - ex) ** 2 + (z[:, None] - ez) ** 2 < r * r) & (np.abs(self.height - ey) < h / 2)
            if in_it.any(): self.gates.append((ex, ez, r))
            shut |= in_it
        w = stagenav._samples(wall[0][np.abs(self.up(wall[0])) < 0.5], CELL)
        j, i = self.cell(w[:, 0], w[:, 2])
        inside = (j >= 0) & (j < shape[0]) & (i >= 0) & (i < shape[1])
        j, i, y = j[inside], i[inside], w[inside, 1]
        over = y - self.height[j, i]
        hit = (over > 30) & (over < 150)                                        # a wall in a hunter's way
        shut[j[hit], i[hit]] = True
        first = [self.cell(p[0], p[2]) for p in starts]
        on = np.zeros(shape, bool)
        for part in pieces(~shut):
            if any(((part[0] == a) & (part[1] == b)).any() for a, b in first): on[part] = True
        on = ~spread(~spread(on, 3), 3)                                         # the walls' own cells
        for part in pieces(~on):
            if len(part[0]) * CELL * CELL < 8e5: on[part] = True                # rocks and pillars
        self.on = on & ~np.isinf(self.height)

    @staticmethod
    def up(t):
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        return n[:, 1] / np.maximum(np.linalg.norm(n, axis=1), 1e-9)

    def cell(self, x, z):
        return np.floor((z - self.z0) / CELL).astype(int), np.floor((x - self.x0) / CELL).astype(int)

    def fill(self, t):
        """a floor triangle's heights into the grid, the highest one stays"""
        (j0, j1), (i0, i1) = [(int(v.min()), int(v.max()) + 1) for v in self.cell(t[:, 0], t[:, 2])]
        x, z = np.meshgrid((np.arange(i0, i1) + 0.5) * CELL + self.x0, (np.arange(j0, j1) + 0.5) * CELL + self.z0)
        a, b, c = t
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        if abs(d) < 1e-6: return
        u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d
        v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
        inside = (u >= 0) & (v >= 0) & (u + v <= 1)
        part = self.height[j0:j1, i0:i1]
        part[inside] = np.maximum(part, u * a[1] + v * b[1] + (1 - u - v) * c[1])[inside]

    def ends(self):
        """[(where the way out leaves the ground, the direction outwards, area it leads to)], ways out side by side as
        one"""
        j, i = np.nonzero(self.on)
        x, z = (i + 0.5) * CELL + self.x0, (j + 0.5) * CELL + self.z0
        out = []
        for to, (ex, _, ez), _, _ in self.exits:
            n = np.argmin(np.hypot(x - ex, z - ez))
            p, d = np.array([x[n], z[n]]), np.array([ex - x[n], ez - z[n]])
            if not any(to == b and np.linalg.norm(p - q) < 2000 for q, _, b in out):
                out.append((p, d / np.linalg.norm(d), to))
        return out

    def record(self):
        """GU's (scale, x, y) of the area's picture, the largest that leaves room for the arrows and numbers"""
        j, i = np.nonzero(self.on)
        ground = np.array([(i.min(), j.min()), (i.max() + 1, j.max() + 1)]) * CELL + (self.x0, self.z0)
        for k in range(80, 0, -1):
            px = k * 0.05 * 64 / 10000                                          # pixels per unit (0x61c5e0)
            box = np.array([*(ground * px)] + [p * px + REACH * d for p, d, _ in self.ends()])
            lo, hi = box.min(0), box.max(0)
            if (hi - lo).max() <= N - 6: return [round(k * 0.05, 2), *(int(v) for v in np.round(-(lo + hi) / 2))]


def art(m):
    """3U's whole map, 512 x 512"""
    ents = arcpack.read(open(os.path.join(WIIU_MAP, ART[m] + '.arc'), 'rb').read())[1]
    return tex.decode_wiiu(tex.parse_wiiu(next(d for _, t, d in ents if t == T_TEX)))


def shades(img, area, width, centre):
    """(colour, place) of the whole map's pixels inside an area, place in the area's units: like colours as one, without
    the area's darker rim"""
    a = img[1:ART_PX * ART_X:ART_X, 1:ART_PX * ART_X:ART_X].astype(int)
    lit = (a[:, :, 3] > 128) & (a[:, :, :3].max(2) - a[:, :, :3].min(2) > 25)   # lines and numbers are grey
    unit = width / ART_PX
    j, i = np.nonzero(area.on)
    u = ((i + 0.5) * CELL + area.x0 + centre[0] + width / 2) / unit
    v = ((j + 0.5) * CELL + area.z0 + centre[1] + width / 2) / unit
    under = np.zeros_like(lit)
    under[v.astype(int), u.astype(int)] = True
    j, i = max(pieces(lit), key=lambda part: under[part].sum())
    mine = np.zeros_like(lit)
    mine[j, i] = True
    core = mine & ~spread(~mine)
    j, i = np.nonzero(core if core.sum() > 8 else mine)
    colours, group = [], []
    for c in a[j, i, :3]:
        near = [n for n, q in enumerate(colours) if np.abs(q - c).max() < 16]
        if not near: colours.append(c)
        group.append(near[0] if near else len(colours) - 1)
    return np.array(colours), np.array(group), np.stack([(i + 0.5) * unit - width / 2 - centre[0],
                                                         (j + 0.5) * unit - width / 2 - centre[1]], 1), unit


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


def picture(k, area, rec, img, width, centre):
    px = rec[0] * 64 / 10000
    place = lambda p: np.asarray(p) * px + 64 + np.array(rec[1:])
    axis = (np.arange(N) + 0.5 - 64)
    x, z = np.meshgrid((axis - rec[1]) / px, (axis - rec[2]) / px)
    j, i = area.cell(x, z)
    inside = (j >= 1) & (j < area.on.shape[0] - 1) & (i >= 1) & (i < area.on.shape[1] - 1)
    j, i = np.where(inside, j, 1), np.where(inside, i, 1)
    on = inside & (sum(area.on[j + a, i + b] for a in (-1, 0, 1) for b in (-1, 0, 1)) > 4)
    height = np.where(on, area.height[j, i], np.nan)

    colours, group, at, unit = shades(img, area, width, centre)
    d2 = (x[:, :, None] - at[:, 0]) ** 2 + (z[:, :, None] - at[:, 1]) ** 2
    w = np.exp(-(d2 - d2.min(2, keepdims=True)) / (2 * unit * unit))
    out = np.zeros((N, N, 4))
    out[:, :, :3] = colours[np.argmax([w[:, :, group == n].sum(2) for n in range(len(colours))], 0)]
    ny, nx = np.indices((N, N))
    out[(ny % 2 == 0) & ((nx + ny) % 4 == 0), :3] *= 0.88                       # GU's grain
    for n, dark in ((3, 0.9), (2, 0.75), (1, 0.55)): out[spread(~on, n), :3] *= dark
    with np.errstate(invalid='ignore'):
        step = np.zeros((N, N), bool)
        step[:, 1:] |= np.abs(np.diff(height, axis=1)) > max(120, 1.5 / px)
        step[1:] |= np.abs(np.diff(height, axis=0)) > max(120, 1.5 / px)
    out[step, :3] *= 0.6
    edge = spread(on, EDGE) & ~on
    soft = spread(on, EDGE + 1) & ~on & ~edge
    out[edge | soft, :3] = 0
    out[:, :, 3] = 255 * on + 255 * edge + 110 * soft
    for ex, ez, r in area.gates:
        out[:, :, 3] *= np.clip((np.hypot(x - ex, z - ez) - r) * px / FADE, 0, 1)

    taken = spread(on, EDGE + 2)
    for kind, p in area.points:
        if k == 0 and kind in CAMP:
            g = glyph(CAMP[kind])
            u, v = place(p[[0, 2]]) - np.array(g.shape[1::-1]) / 2
            put(out, g, int(round(u)), int(round(v)), taken)
    ends = area.ends()
    for p, d, _ in ends:
        g = glyph(ARROWS[round(np.arctan2(d[1], d[0]) / (np.pi / 4)) % 8]).copy()
        for part in pieces(g[:, :, 3] > 40):
            if len(part[0]) < 30: g[part] = 0                                   # what the cut has of a number beside it
        u, v = place(p) + 8 * d - np.array(g.shape[1::-1]) / 2
        put(out, g, *(int(np.clip(round(c), 0, N - s)) for c, s in ((u, g.shape[1]), (v, g.shape[0]))), taken)
    for p, d, to in ends:
        g = glyph(TO[to])
        put(out, g, *free_spot(taken, g, place(p) + 20 * d), taken)
    if k: put(out, glyph(OWN[k]), *free_spot(taken, glyph(OWN[k]), np.argwhere(on).mean(0)[::-1]), taken)
    return out.round().astype(np.uint8)


def highlights(img, tables, g, n, k_whole):
    """{GU's highlight of an area on the whole map: (position, size)}, in its 256 pixels"""
    out = {}
    lit = (img[:, :, 3] > 128) & (np.ptp(img[:, :, :3].astype(int), 2) > 25)
    parts = pieces(lit)
    info = tables['stage\\%sd\\%sd' % (g, g), 0x6ff78212]
    centres = {k: struct.unpack_from('<2i', info, 8 + 20 * k) for k in range(n)}
    for k, c in centres.items():
        v, u = [c[i] * k_whole * 512 / GU_WIDTH + 256 for i in (1, 0)]
        rows, cols = min(parts, key=lambda q: np.hypot(q[0] - v, q[1] - u).min() if len(q[0]) > 60 else 1e9)
        lo, hi = np.array([cols.min(), rows.min()]) / 2, np.array([cols.max() + 1, rows.max() + 1]) / 2
        out['area%02d' % k] = (lo + hi) / 2 - 128, hi - lo + GLOW
    return out


def swap(lang, sub, folder, name, out, change):
    """GU's arc nativeNX/<lang>/arc/stage/<sub>/<name> with its entries changed, at our folder's place"""
    ents = arcpack.read(_rom.read('/nativeNX/%s/arc/stage/%s/%s_%s.arc' % (lang, sub, name, lang)))[1]
    new = [(p, t, change(p.split('\\')[-1], t, d)) for p, t, d in ents]
    hits = sum(a[2] is not b[2] for a, b in zip(ents, new))
    dst = os.path.join(out, 'nativeNX', lang, 'arc', 'stage', *folder.split('/')) + '_%s.arc' % lang
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(arcpack.build(new))
    return hits


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('map')
    ap.add_argument('--out')
    ap.add_argument('--preview')
    a = ap.parse_args()
    pkg, out = paths.package_toml(a.map), a.out or paths.map_romfs(a.map)
    g, m, folder, st = 'm%02d' % pkg['gu_stage'], pkg['stage_3u'], pkg['folder'], pkg['stage']
    width, centres = stage3u.whole_map(m)
    file_of = {gu: f for f, gu in routes3u.DRAWN[m].items()}
    n, img = len(file_of), art(m)
    tables = {(p, t): d for p, t, d in arcpack.read(open(os.path.join(
        out, 'nativeNX', 'loc', 'arc', 'stage', 'map_com', 'm%02d.arc' % folder), 'rb').read())[1]}
    areas = [Area(tables, g, k) for k in range(n)]
    want = [area.record() for area in areas]
    if want != st['maprec']: sys.exit('maps/3u/%s/package.toml: [stage] maprec should be %s' % (a.map, want))
    whole = np.zeros((512, 512, 4), np.uint8)
    side, off = ART_PX * ART_X, (512 - ART_PX * ART_X) // 2
    whole[off:off + side, off:off + side] = img[:side, :side]
    k_whole = side / 512 * GU_WIDTH / width
    if abs(st['wholemap_k'] - k_whole) > 1e-6: sys.exit('[stage] wholemap_k should be %.6f' % k_whole)
    pics = [picture(k, areas[k], want[k], img, width, centres[file_of[k]]) for k in range(n)]
    if a.preview:
        from PIL import Image
        os.makedirs(a.preview, exist_ok=True)
        for k, p in enumerate(pics):
            Image.fromarray(p.repeat(2, 0).repeat(2, 1)).save(os.path.join(a.preview, 'a%02d.png' % k))
        Image.fromarray(whole).save(os.path.join(a.preview, 'whole.png'))
    data = [tex.encode_gu(hdtex.get(p.repeat(2, 0).repeat(2, 1), 'ui\\map\\m%02da%02d' % (folder, k), 'ui', scale=2),
                          'bc3', mips=1) for k, p in enumerate(pics)]
    whole_tex, glow = tex.encode_gu(whole, 'bc3', mips=1), highlights(whole, tables, g, n, k_whole)

    for lang in mu.LANGS:
        for k in range(n):
            def area_file(base, t, d):
                if base == 'HD_%sa%02ddn_BM_NOMIP' % (g, k): return data[k]
                if t != mu.TYPE_GUI: return d
                # GU's lights on the exits' numbers stand at the Dunes' numbers: off the screen, as on every ported map
                off = {i: (mu.OFFSCREEN, -mu.OFFSCREEN) for i, v in mu.gui_items(d)[1].items()
                       if i.startswith(('Tex_area', 'AnimP_', 'Anim_area')) and 'PosX' in v}
                return mu.gui_set_pos(d, off) if off else d
            swap(lang, 'mapUI/%sd' % g, 'mapUI/m%02dd/a%02d_ui' % (folder, k), 'a%02d_ui' % k, out, area_file)

        def whole_file(base, t, d):
            if base == 'HD_map_%sdn_BM_NOMIP' % g[1:]: return whole_tex
            if base != 'map%sdn' % g[1:]: return d
            items = mu.gui_items(d)[1]
            users = collections.Counter(v for ps in items.values() for _, kind, v in ps.values() if kind == 4)
            size = {i: {'Size': (*glow[i][1], 0.0, 0.0)} for i in glow
                    if i in items and users[items[i]['Size'][2]] == 1}
            return mu.gui_set_vec(mu.gui_set_floats(d, {i: {'PosX': p[0], 'PosY': p[1], 'Rotation': 0.0}
                                                        for i, (p, _) in glow.items() if i in items}), size)
        if swap(lang, 'map_com', 'map_com/m%02d' % folder, g, out, whole_file) != 2:
            sys.exit('GU %s_%s: no whole map' % (g, lang))
    mu.zh_copies(out, folder)
    print('%d area pictures and the whole map in %s' % (n, ' '.join(mu.LANGS)))


if __name__ == '__main__':
    main()
