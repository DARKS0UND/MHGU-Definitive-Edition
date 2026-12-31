"""mapui3u.py : the in-quest map screens of an MH3U map package (maps/3u/<MAP>), after its stage step.

  python3 tools/mapui3u.py MAP [--out DIR] [--preview DIR]
      write DIR/nativeNX/<lang>/arc/stage/mapUI/m<folder>d/aNN_ui_<lang>.arc (the areas, kind 49) and
      DIR/nativeNX/<lang>/arc/stage/map_com/m<folder>_<lang>.arc (the whole map, kind 55) for eng fre ger ita spa, and
      the English ones copied to chT / chS (default DIR = the package's romfs); --preview: the pictures as PNG

Both kinds of picture are drawn in GU's way (tools/mapstyle.py), as Capcom drew the Misty Peaks' for GU (DEVIATION):
  whole map: 3U's own picture (the Wii U's, 160 pixels at 3 x 3), its areas at 0.8 with GU's thin black edge, brighter
    colours, dotted ways and numbers. [stage] ways in package.toml holds the corners of the ways.
  area: 3U has no picture of a single area. It is the ground a hunter reaches (our collision), in the colours the whole
    map gives it, black edges that fade out at the exits, a line where the ground steps up, and GU's own arrows, numbers
    and camp icons, cut from its pictures of the Dunes. [stage] maprec in package.toml holds each area's scale and place
    on its picture; this tool works them out and stops when the file says something else.
"""
import argparse, collections, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths                                         # noqa: E402
sys.path.insert(0, paths.GU_PY)
import arcpack, hdtex, mapui4u2gu as mu, routes3u, sis, stage3u, stagenav, tex   # noqa: E402
import mapstyle                                      # noqa: E402
from mapstyle import N, TO, free_spot, glyph, pieces, put, spread    # noqa: E402
from romfs import RomFS                              # noqa: E402

T_SIS, T_SBC, T_TEX = 0x065375d5, 0x51fc779f, 0x241f5deb
WIIU_MAP = os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe', 'arc', 'ID', 'map')
ART = {2: 'ID_map_06', 3: 'ID_map_08', 5: 'ID_map_11'}   # 3U's whole map by day
ART_PX, ART_X = 160, 3                               # its pixels over the map's width, and the size the Wii U draws one
GU_WIDTH = 60000.0                                   # a GU whole map (0x505858): 256 pixels
CELL = 50.0                                          # the ground's grid
EDGE, FADE = 2, 7                                    # pixels: black edge, fade at an exit
REACH, DOTS = 17, 15                                 # and the room for an arrow, for the dots before a drop's

# the camp's tent and boxes by the kind of SIS point (stage3u.SPOTS), cut as mapstyle's glyphs
CAMP = {0: TO[0], 1: (0, 148, 152, 22, 20), 2: (0, 108, 96, 22, 20)}

_rom = RomFS(paths.GU_ROMFS)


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
        for to, (ex, ey, ez), r, h in self.exits:
            # not the ground above one (a drop: Sandy Plains 10 -> 11)
            in_it = ((x[None] - ex) ** 2 + (z[:, None] - ez) ** 2 < r * r) & (np.abs(self.height - ey) < h / 2)
            if in_it.any(): self.gates.append((to, ex, ez, r))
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
        for to, (ex, _, ez), r, _ in self.exits:
            walked = [g for g in self.gates if g[0] == to]
            if walked and (to, ex, ez, r) not in walked: continue   # that of a hidden place one starts in (Volcano 9)
            n = np.argmin(np.hypot(x - ex, z - ez))
            p, d = np.array([x[n], z[n]]), np.array([ex - x[n], ez - z[n]])
            if not any(to == b and np.linalg.norm(p - q) < 2000 for q, _, b in out):
                out.append((p, d / np.linalg.norm(d), to))
        return out

    def record(self, drops):
        """GU's (scale, x, y) of the area's picture, the largest that leaves room for the arrows and numbers; drops: the
        areas one only falls into"""
        j, i = np.nonzero(self.on)
        ground = np.array([(i.min(), j.min()), (i.max() + 1, j.max() + 1)]) * CELL + (self.x0, self.z0)
        for k in range(80, 0, -1):
            px = k * 0.05 * 64 / 10000                                          # pixels per unit (0x61c5e0)
            ends = [p * px + (REACH + DOTS * (to in drops)) * d for p, d, to in self.ends()]
            box = np.array([*(ground * px)] + ends)
            lo, hi = box.min(0), box.max(0)
            if (hi - lo).max() <= N - 6: return [round(k * 0.05, 2), *(int(v) for v in np.round(-(lo + hi) / 2))]


def art(m):
    """3U's whole map, 160 x 160 (its texture has each pixel 3 x 3)"""
    ents = arcpack.read(open(os.path.join(WIIU_MAP, ART[m] + '.arc'), 'rb').read())[1]
    img = tex.decode_wiiu(tex.parse_wiiu(next(d for _, t, d in ents if t == T_TEX)))
    return img[1:ART_PX * ART_X:ART_X, 1:ART_PX * ART_X:ART_X]


def coloured(a):
    """the areas' pixels of a whole map: lines, numbers and the camp's icon are grey (channels 6 apart at most), dark"""
    rgb = a[:, :, :3].astype(int)
    return (a[:, :, 3] > 128) & (np.ptp(rgb, 2) > 6) & (rgb.max(2) > 66)


def bright(colours):
    """3U's colours of an area as GU has them: a quarter brighter, but not its sand (the Misty Peaks in both games:
    (57, 101, 24) and (82, 130, 24), (96, 142, 51) and (123, 178, 66), (74, 162, 165) and (99, 207, 214); the orange
    (198, 134, 33) in both)"""
    c = np.asarray(colours, float)
    r, g, b = c[c.sum(1).argmax()]
    sand = r > g > b and 25 < 60 * (g - b) / (r - b) < 50                       # its hue
    return c if sand else c * min(1.28, 255 / c.max())


def piece(lit, area, width, centre):
    """the pixels (rows, columns) 3U's picture draws an area with, those with the most of its ground under them; lit =
    coloured() of the picture"""
    j, i = np.nonzero(area.on)
    u = ((i + 0.5) * CELL + area.x0 + centre[0] + width / 2) / width * ART_PX
    v = ((j + 0.5) * CELL + area.z0 + centre[1] + width / 2) / width * ART_PX
    under = np.zeros_like(lit)
    under[v.astype(int), u.astype(int)] = True
    return max(pieces(lit), key=lambda part: under[part].sum())


def whole_map(a, ways, areas, drops):
    """3U's whole map (art()) as GU draws one, 128 pixels: the areas at 0.8, their patterns' pixels as they are, the
    ways [from, to, [x, y] ..] through points of 3U's picture, GU's numbers. areas: {area: piece()}, without those that
    are closed; drops: the (from, to) without a way back"""
    out, zoom = np.zeros((N, N, 4)), ART_PX / N
    at = {k: np.array(p[::-1]).T / zoom for k, p in areas.items()}              # (x, y) on GU's
    links, paths = [frozenset(w[:2]) for w in ways], []
    for f, t, *points in ways:
        points = [np.array(q) / zoom for q in points]
        ends = [at[k][np.argmin(np.hypot(*(at[k] - q).T))] for k, q in ((f, points[0]), (t, points[-1]))]
        paths.append((f, t, mapstyle.draw_way(out, [tuple(int(c) for c in q) for q in (ends[0], *points, ends[1])],
                                              links.count(frozenset((f, t))) == 2 or (f, t) in drops)))
    for k, p in areas.items():
        flat, dotted, colours = np.full(a.shape[:2], -1), np.zeros(a.shape[:2], bool), []
        for j, i in zip(*p):                                                    # like colours as one
            c = a[j, i, :3].astype(int)
            n = next((n for n, q in enumerate(colours) if np.abs(q - c).max() < 24), len(colours))
            if n == len(colours): colours.append(c)
            flat[j, i] = n
        group, shape = flat.copy(), flat >= 0
        rim = shape & mapstyle.around(~shape)
        dark, edge = np.bincount(group[rim]).argmax(), spread(~shape, 3)
        for j, i in zip(*p):                                                    # the pattern: unlike what is around it
            near = group[max(j - 2, 0):j + 3, max(i - 2, 0):i + 3]
            if not (group[j, i] == dark and edge[j, i]):
                near = near[near >= 0]
                flat[j, i] = np.bincount(near).argmax()
                dotted[j, i] = flat[j, i] != group[j, i]
        colours = bright(colours)
        y, x = np.indices((N, N))
        sy, sx = ((y + 0.5) * zoom).astype(int), ((x + 0.5) * zoom).astype(int)
        on = shape[sy, sx]
        c = np.array([p[0].mean(), p[1].mean()])
        ty, tx = (np.clip(np.round(q + m - m / zoom).astype(int), 0, ART_PX - 1) for q, m in ((y, c[0]), (x, c[1])))
        pat = on & dotted[ty, tx] & (flat[ty, tx] == flat[sy, sx])
        out[mapstyle.around(on) & ~on] = (0, 0, 0, 255)
        out[on, :3], out[on, 3] = colours[flat[sy, sx][on]], 255
        out[pat, :3] = colours[group[ty, tx][pat]]
        for f, t, path in paths:
            if mapstyle.hidden(path, on): sys.exit('[stage] ways: %d - %d runs behind area %d' % (f, t, k))
    # 3U's numbers and camp icon: each belongs to the area it is nearest to
    marks = pieces(mapstyle.around((a[:, :, 3] > 128) & (a[:, :, :3].min(2) > 215)))
    far = sorted((np.hypot(p[0][:, None] - q[0], p[1][:, None] - q[1]).min(), n, k)
                 for n, p in enumerate(marks) if len(p[0]) > 20 for k, q in areas.items())
    want = {}
    for _, n, k in far:
        if k not in want and n not in [m for m, _ in want.values()]:
            want[k] = n, np.array([marks[n][1].mean(), marks[n][0].mean()]) / zoom
    taken = out[:, :, 3] > 0
    for k in sorted(want):
        g = mapstyle.whole_glyph(k)
        put(out, g, *free_spot(taken, g, want[k][1]), taken)
    return mapstyle.colour_ways(out.round().astype(np.uint8))


def shades(img, area, width, centre):
    """(colour, place) of the whole map's pixels inside an area, place in the area's units: like colours as one, without
    the area's darker rim and the marks of its pattern"""
    a, lit, unit = img.astype(int), coloured(img), width / ART_PX
    j, i = piece(lit, area, width, centre)
    mine = np.zeros_like(lit)
    mine[j, i] = True
    core = mine & ~spread(~mine)
    j, i = np.nonzero(core if core.sum() > 8 else mine)
    colours, group = [], []
    for c in a[j, i, :3]:
        near = [n for n, q in enumerate(colours) if np.abs(q - c).max() < 16]
        if not near: colours.append(c)
        group.append(near[0] if near else len(colours) - 1)
    flat = np.full(lit.shape, -1)
    flat[j, i] = group
    for part in [p for n in range(len(colours)) for p in pieces(flat == n) if len(p[0]) < 8]:
        mark = np.zeros_like(lit)
        mark[part] = True
        near = np.unique(flat[mapstyle.around(mark) & ~mark])
        if len(near) == 1: flat[part] = near[0]                                 # in the middle of another colour
    return bright(colours), flat[j, i], np.stack([(i + 0.5) * unit - width / 2 - centre[0],
                                                  (j + 0.5) * unit - width / 2 - centre[1]], 1), unit


def picture(k, area, rec, img, width, centre, drops):       # drops: the areas one only falls into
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
    for to, ex, ez, r in area.gates:
        if to not in drops: out[:, :, 3] *= np.clip((np.hypot(x - ex, z - ez) - r) * px / FADE, 0, 1)

    taken = spread(on, EDGE + 2)
    for kind, p in area.points:
        if k == 0 and kind in CAMP:
            g = glyph(CAMP[kind])
            u, v = place(p[[0, 2]]) - np.array(g.shape[1::-1]) / 2
            put(out, g, int(round(u)), int(round(v)), taken)
    return mapstyle.labelled(out, [(place(p), d, to in drops, None, to) for p, d, to in area.ends()], k)[0]


def highlights(img, tables, g, areas, k_whole):
    """{GU's highlight of an area on the whole map: (position, size)}, in its 256 pixels"""
    out = {}
    img = img[::2, ::2]
    parts = [p for p in pieces(coloured(img)) if len(p[0]) > 15]
    info = tables['stage\\%sd\\%sd' % (g, g), 0x6ff78212]
    centres = {k: struct.unpack_from('<2i', info, 8 + 20 * k) for k in areas}
    for k, c in centres.items():
        v, u = [c[i] * k_whole * N / GU_WIDTH + N / 2 for i in (1, 0)]
        ground = np.zeros((N, N), bool)
        ground[min(parts, key=lambda q: np.hypot(q[0] - v, q[1] - u).min())] = True
        out['area%02d' % k] = mapstyle.highlight(ground)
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
    img = art(m)
    tables = {(p, t): d for p, t, d in arcpack.read(open(os.path.join(
        out, 'nativeNX', 'loc', 'arc', 'stage', 'map_com', 'm%02d.arc' % folder), 'rb').read())[1]}
    areas = {k: Area(tables, g, k) for k in sorted(file_of)}                    # GU's numbers without the closed areas'
    links = {(k, e[0]) for k, area in areas.items() for e in area.exits}
    drops = {q for q in links if q[::-1] not in links}      # 3U's picture leaves one out: the Sandy Plains' 0 -> 7
    falls = {k: [b for a, b in drops if a == k] for k in areas}
    want = [areas[k].record(falls[k]) if k in areas else [1.0, 0, 0] for k in range(max(areas) + 1)]
    if want != st['maprec']: sys.exit('maps/3u/%s/package.toml: [stage] maprec should be %s' % (a.map, want))
    k_whole = GU_WIDTH / width
    if abs(st['wholemap_k'] - k_whole) > 1e-6: sys.exit('[stage] wholemap_k should be %.6f' % k_whole)
    drawn = {tuple(sorted(w[:2])) for w in st['ways'] if tuple(w[:2]) not in drops}
    if drawn != {q for q in links - drops if q[0] < q[1]}:
        sys.exit('[stage] ways: %s are not the ways out of the areas, %s' % (sorted(drawn), sorted(links)))
    parts = {k: piece(coloured(img), area, width, centres[file_of[k]]) for k, area in areas.items()}
    if len({(p[0][0], p[1][0]) for p in parts.values()}) < len(parts): sys.exit('two areas on one place of the picture')
    whole = whole_map(img, st['ways'], parts, drops).repeat(2, 0).repeat(2, 1)
    pics = {k: picture(k, area, want[k], img, width, centres[file_of[k]], falls[k]) for k, area in areas.items()}
    if a.preview:
        from PIL import Image
        os.makedirs(a.preview, exist_ok=True)
        for k, p in pics.items():
            Image.fromarray(p.repeat(2, 0).repeat(2, 1)).save(os.path.join(a.preview, 'a%02d.png' % k))
        Image.fromarray(whole).save(os.path.join(a.preview, 'whole.png'))
    data = {k: tex.encode_gu(hdtex.get(p.repeat(2, 0).repeat(2, 1), 'ui\\map\\m%02da%02d' % (folder, k), 'ui', scale=2),
                             'bc3', mips=1) for k, p in pics.items()}
    whole_tex, glow = tex.encode_gu(whole, 'bc3', mips=1), highlights(whole, tables, g, areas, k_whole)

    for lang in mu.LANGS:
        for k in areas:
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
    print('%d area pictures and the whole map in %s' % (len(areas), ' '.join(mu.LANGS)))


if __name__ == '__main__':
    main()
