"""ui_icons.py : the ported monsters' icon atlas, a third page after GU's HD_cmn_micon00 / 01 (module/icons.c).

  ui_icons.py OUT_DIR     write FILES (the micon, HUD and item icon atlases) into OUT_DIR (module/build.py does)

package_icons(): each monster package's and shared package's icon (its package.toml `icon` picture, else its `icon_4u`
art, else its `main` entry's or first entry's with a ui_icon) as 72 x 72 RGBA, the 4U 36-pixel art at 2x: the
installer's roster icons (tools/release.py icons-<release>.zip, a release asset like the zips; never in git).
map_icons(): each map package's minimap for the same zip, 4U's quest map of its stage.

GU's icon setter 0x56ef50 only knows UI indexes 0..195 (micon00 / 01); index 196 + k is cell k of this atlas, shown by
the module's hook on that setter. The atlas has the size and cell grid of the micon01 the game loaded, because the
sprite keeps micon01's .gui texture entry (its UVs): micon_sd = GU's 512x512 (72-pixel cells), micon_hd = the "HD UI
v4" mod's 1024x1024 (144-pixel cells). Cell k: column k % 7, row k // 7 (0x560918 kind 3, as micon01).

Cells: 0 = 4U's "?" (quest boards of 4U quests whose icon is 0), then every allocations.toml entry with a ui_icon
(196 + k): 4U eng core_common.arc `cmn_micon_BM_MQ_NOMIP`, 36-pixel art at its icon_4u index (indexes 0..97 = the left
block, 7 columns; 98.. = the right block, 7 columns from x 256), nearest-neighbour scaled. A 3U port has icon_3u
instead: its cell in the Wii U's `td_icon_m_ID_eng` (1024x1024, 9 columns of 112 pixels, twice the 3DS's), redrawn by
icon3u.py. Both get GU's tone (tone()).

The HD pack (tools/hdtex.py pack) has the 4U art drawn at HD UI's size instead, in the same colours: module/icons/
4u_<icon_4u>.png, tar.png and item_<x>_<y>.png (x, y = ITEM_SPOTS).
"""
import functools, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import alloc, icon3u, paths
sys.path.insert(0, paths.GU_PY)
import arcpack, tex
import hdtex                      # HD_TEX: the HD pack's build

SRC_4U = os.path.join(paths.ROOT, 'dump/4u/romfs/eng/data/core_common.arc')
SRC_3U = os.path.join(paths.DUMP_WIIU, 'base/content/nativeCafe/arc/ID/ID_cock_eng.arc')
ATLASES = (('micon_sd.tex', 512, 72), ('micon_hd.tex', 1024, 144))   # module/icons.c s_atlas
CELLS = 49                       # rows 0..6 (7 * 72 = 504 pixels of 512)
# HUD status atlas (icons.c icons_hud_own): the size of GU's quest_eng.arc HD_hud_icon (256) / HD UI v4's (1024),
# transparent except 4U's tar icon in GU's web cell 22 (0x63487c draws kind 6 = 12 x 16 cells x 2, 10 columns), so
# the sprite keeps GU's rect. Art: 4U qst_icon_BM_MQ_NOMIP (128 x 256, 14 x 18 cells, 12 x 16 art from x + 1, 9
# columns), tar = row 7 column 1 (user 2026-11-01); GU's cell 22 is 4U's web icon (row 2 column 4) at exactly 2x.
HUD_ATLASES = (('hudicon_sd.tex', 256, 2), ('hudicon_hd.tex', 1024, 8))
HUD_TAR_4U = (7, 1)
HUD_WEB_CELL = 22
# Item icon atlas (icons.c icons_item_own, wystone.c wyb_icon): the size of GU's resident HD_cmn_icon (256 x 512 units
# at 2x: 512 x 1024) / HD UI v4's (4x: 1024 x 2048), so the sprite keeps its entry's UVs, transparent except 4U's
# Wystone icons (4U items 1237..1240 / 1813..1816 = icons 104..107, Brace / Element / Force / Drive: four shapes,
# grey art tinted by the record colour as GU's). 4U cmn_icon_GSM_NOMIP (256 x 512 units 1:1, 4 bit grey + 4 bit
# alpha per byte) has them at 16 units (row y 144, x 96.., the 0x560918 kind 0 size) and 24 units (4U 0xc117d8:
# x = icon % 10 * 24, y = 208 + icon // 10 * 24, the kind 1 size); our atlas keeps those spots (wystone.c ITEM_SPOT)
ITEM_ATLASES = (('itemicon_sd.tex', 2, 'rgba8'), ('itemicon_hd.tex', 4, 'bc3'))   # 4x: one block per 4U pixel
ITEM_SPOTS = ((16, [(96 + 16 * k, 144) for k in range(4)]), (24, [(96 + 24 * k, 448) for k in range(4)]))
# Quest card pictures (icons.c icons_card_own): GU's cards show their stage with one of 16 pictures of HD_questCounter,
# a GUI sequence each (`stmp_place` of counter_down.gui and counter_board_down.gui, which number them differently). Our
# sheets have GU's size (1024) / HD UI v4's (2048) and a picture in the cell of a GU stage's, whose sequence shows it;
# only the cells of the full 156 x 88 pixels. Sheet 0 = the maps' own ([stage] card), 1 = those of GU's maps (CARDS_GU).
CARD_ATLASES = (('card_sd.tex', 0, 1024, '.png', 2), ('card_hdui.tex', 0, 2048, '_hd.png', 1),    # the art's scale in
                ('card_gu_sd.tex', 1, 1024, '.png', 2), ('card_gu_hdui.tex', 1, 2048, '_hd.png', 1))   # it at the end
CARD_CELLS = ((1, 0, 297), (13, 0, 653), (8, 162, 475), (12, 162, 564), (4, 164, 386), (7, 0, 475), (11, 0, 564),
              (2, 162, 297), (3, 0, 386), (14, 162, 653), (9, 0, 742), (5, 162, 742))      # (GU stage, x, y)
# GU's own maps whose card shows only a flag (GU stage: its picture module/cards/<name>.png, <name>_hd.png)
CARDS_GU = {9: 'arena', 10: 'v_slayground', 15: 'f_slayground', 16: 'sanctuary', 17: 'forlorn_arena',
            18: 'sacred_pinnacle', 19: 'ingle_isle', 20: 'polar_field', 21: 'wyverns_end', 25: 'castle_schrade',
            26: 'fortress', 27: 'forlorn_citadel'}
CARD_ALPHA = 128                 # GU's pictures: one colour, half transparent on the card
FILES = [f[0] for f in ATLASES + HUD_ATLASES + ITEM_ATLASES + CARD_ATLASES]


def cards():
    """per sheet {picture: its CARD_CELLS entry} (the maps of one place share theirs)"""
    stages = [paths.package_toml(mp)['stage'] for mp in alloc.stages()]
    sheets = (sorted({st['card'] for st in stages if 'card' in st}),
              ['module/cards/%s.png' % name for name in CARDS_GU.values()])
    for files in sheets:
        assert len(files) <= len(CARD_CELLS), (len(files), 'quest card pictures', len(CARD_CELLS), 'cells')
    return [dict(zip(files, CARD_CELLS)) for files in sheets]


def card_art(path, k):
    """a card picture (78 x 44 blocks, HD 4 x) at k times its size: its colour everywhere, its shape as the alpha"""
    from PIL import Image
    a = np.asarray(Image.open(os.path.join(paths.ROOT, path)).convert('RGBA'))
    n = 4 if path.endswith('_hd.png') else 1
    assert a.shape == (44 * n, 78 * n, 4), (path, a.shape[1::-1], 'not', (78 * n, 44 * n))
    solid = a[a[..., 3] == 255]
    assert len(solid) and (solid == solid[0]).all(), (path, 'a card picture has one colour')
    art = np.empty_like(a)
    art[..., :3], art[..., 3] = solid[0, :3], (a[..., 3].astype(int) * CARD_ALPHA + 127) // 255
    return art.repeat(k, 0).repeat(k, 1)


def cells():
    """{cell: (icon key, index)}: cell 0 = 4U's '?', then the monsters' (ui_icon - ICON_PAGE2), 4U's OUTBREAK icons at
    the end"""
    out = {k: ('icon_4u', i) for k, i in ((0, 0), (alloc.ICON_OUTBREAK - alloc.ICON_PAGE2, 88),
                                          (alloc.ICON_OUTBREAK_APEX - alloc.ICON_PAGE2, 122))}
    for m in alloc.monsters():
        if 'ui_icon' not in m: continue
        k = m['ui_icon'] - alloc.ICON_PAGE2
        assert 0 < k < CELLS and k not in out, (m['name'], m['ui_icon'])
        out[k] = icon_key(m)
    return out


def icon_key(m):
    return ('icon_3u', m['icon_3u']) if 'icon_3u' in m else ('icon_4u', m['icon_4u'])


def icon_4u(img, i):
    """4U index i: 0..97 = the left half's 7 x 14 grid from x 0, 98.. = the right half's from x 256 (its gutter columns
    are 291 / 292, 363 / 364, ...; 252 cut the cells 4 pixels left: user 2026-10-27, Tigerstripe off-centre)"""
    x0, c, r = (0, i % 7, i // 7) if i < 98 else (256, (i - 98) % 7, (i - 98) // 7)
    return img[r * 36:r * 36 + 36, x0 + c * 36:x0 + c * 36 + 36]


def tone(img):
    """an MH4U or MH3U icon in GU's tone: GU and MH4U share 54 icons, 37 of them the same art but for this"""
    out = img.copy()
    out[..., :3] = (img[..., :3] * .92 + 8).round()
    return out


@functools.cache
def sheet_4u():
    with open(SRC_4U, 'rb') as f:
        return tone(tex.decode([d for p, _, d in arcpack.read(f.read())[1] if p.endswith('cmn_micon_BM_MQ_NOMIP')][0]))


def spread(art):
    """art with its colours carried out under its clear pixels: enlarged, its edge has no dark rim"""
    rgb, known = art[..., :3] * 1.0, (art[..., 3] > 0) * 1.0
    rgb[known == 0] = 0
    while (known == 0).any():
        k, c = np.pad(known, 1), np.pad(rgb * known[..., None], ((1, 1), (1, 1), (0, 0)))
        near = [(slice(y, y + art.shape[0]), slice(x, x + art.shape[1])) for y in range(3) for x in range(3)]
        n, total = sum(k[w] for w in near), sum(c[w] for w in near)
        new = (known == 0) & (n > 0)
        rgb[new], known[new] = total[new] / n[new][:, None], 1
    return np.dstack([rgb.round().astype(np.uint8), art[..., 3]])


def drawn(name, w, h):
    """the HD pack's icon module/icons/<name>.png"""
    from PIL import Image
    path = os.path.join(paths.ROOT, 'module/icons', name + '.png')
    img = np.asarray(Image.open(path).convert('RGBA'))
    assert img.shape == (h, w, 4), (path, img.shape[1::-1], 'not', (w, h))
    return img


@functools.cache
def sheet_3u():
    with open(SRC_3U, 'rb') as f:
        return tex.decode([d for p, _, d in arcpack.read(f.read())[1] if p.endswith('td_icon_m_ID_eng')][0])


def icon_3u(i, size):
    """3U index i: GU's pixel art, and at HD UI's size its smooth drawing"""
    x, y = i % 9 * 112, i // 9 * 112
    art = sheet_3u()[y:y + 112, x:x + 112]
    if size == 144: return tone(icon3u.smooth(art, size))
    return tone(icon3u.pixel(art)).repeat(size // 36, 0).repeat(size // 36, 1)


def build(out_dir):
    src = sheet_4u()
    want = cells()
    for name, size, cell in ATLASES:
        img = np.zeros((size, size, 4), np.uint8)
        for k, (key, i) in want.items():
            x, y = (k % 7) * cell, (k // 7) * cell
            if key == 'icon_3u':
                img[y:y + cell, x:x + cell] = icon_3u(i, cell)
                continue
            if name == 'micon_hd.tex' and hdtex.active():
                img[y:y + cell, x:x + cell] = drawn('4u_%d' % i, cell, cell)
                continue
            art = icon_4u(src, i)
            if name == 'micon_hd.tex': art = spread(art)
            img[y:y + cell, x:x + cell] = art.repeat(cell // 36, 0).repeat(cell // 36, 1)
        with open(os.path.join(out_dir, name), 'wb') as f:
            f.write(tex.encode_gu(img, 'bc3', mips=1))
    _, e = arcpack.read(open(SRC_4U, 'rb').read())
    qst = tex.decode([d for p, _, d in e if p.endswith('qst_icon_BM_MQ_NOMIP')][0])
    r, c = HUD_TAR_4U
    art = qst[r * 18:r * 18 + 16, c * 14 + 1:c * 14 + 13]
    for name, size, s in HUD_ATLASES:
        img = np.zeros((size, size, 4), np.uint8)
        x, y = (HUD_WEB_CELL % 10) * 12 * s, (HUD_WEB_CELL // 10) * 16 * s
        img[y:y + 16 * s, x:x + 12 * s] = (drawn('tar', 12 * s, 16 * s) if hdtex.active() and name == 'hudicon_hd.tex'
                                           else art.repeat(s, 0).repeat(s, 1))
        with open(os.path.join(out_dir, name), 'wb') as f:
            f.write(tex.encode_gu(img, 'bc3', mips=1))
    v = tex.decode([d for p, _, d in e if p.endswith('cmn_icon_GSM_NOMIP')][0])[..., 0]   # tex.py reads it as L8
    la = np.stack([(v >> 4) * 17] * 3 + [(v & 15) * 17], -1).astype(np.uint8)
    for name, s, fmt in ITEM_ATLASES:
        img = np.zeros((512 * s, 256 * s, 4), np.uint8)
        for c, spots in ITEM_SPOTS:
            for x, y in spots:
                cell = la[y:y + c, x:x + c]
                img[y * s:(y + c) * s, x * s:(x + c) * s] = (
                    drawn('item_%d_%d' % (x, y), c * s, c * s) if hdtex.active() and name == 'itemicon_hd.tex'
                    else cell.repeat(s, 0).repeat(s, 1))
        with open(os.path.join(out_dir, name), 'wb') as f:
            f.write(tex.encode_gu(img, fmt, mips=1))
    for name, sheet, size, ext, k in CARD_ATLASES:
        img = np.zeros((size, size, 4), np.uint8)
        for path, (_, x, y) in cards()[sheet].items():
            art, u = card_art(path[:-len('.png')] + ext, k), size // 1024
            h, w = art.shape[:2]
            img[y * u:y * u + h + u, x * u:x * u + w + u, :3] = art[0, 0, :3]   # past the edge: no dark rim filtered in
            img[y * u:y * u + h, x * u:x * u + w] = art
        with open(os.path.join(out_dir, name), 'wb') as f:
            f.write(tex.encode_gu(img, 'bc3', mips=1))
    return FILES


def package_icons():
    """{package: 72 x 72 x 4 uint8}: its package.toml `icon` (a picture in the repo, for a monster without 4U art:
    the Crimson Fatalis), else the 4U art at 2x (nearest) of its `icon_4u` index (the Apex and frenzy packages: 4U's
    OUTBREAK icons), else its `main` entry's icon, else its first entry's with a ui_icon"""
    from PIL import Image
    src = sheet_4u()
    out = {}
    for p in alloc.packages() + paths.shared():
        pt = paths.package_toml(p)
        if 'icon' in pt:
            img = Image.open(os.path.join(paths.ROOT, pt['icon'])).convert('RGBA')
            out[p] = np.asarray(img.resize((72, 72), Image.LANCZOS))
            continue
        if 'icon_4u' in pt:
            out[p] = np.ascontiguousarray(icon_4u(src, pt['icon_4u']).repeat(2, 0).repeat(2, 1))
            continue
        ms = sorted((m for m in alloc.monsters() if alloc.package(m) == p and 'ui_icon' in m),
                    key=lambda m: m['name'] != pt.get('main'))
        if ms:
            key, i = icon_key(ms[0])
            out[p] = icon_3u(i, 72) if key == 'icon_3u' else np.ascontiguousarray(
                icon_4u(src, i).repeat(2, 0).repeat(2, 1))
    return out


def map_icons():
    """{map package: RGBA}: 4U's quest map of its package.toml stage_4u (eng m<stage>_map.arc m<stage>d_ID, or its
    quest_map texture where 4U has one map per area; a 128-pixel frame; only its quest_map_cut [x0, y0, x1, y1] when
    it has one), or 3U's whole map (stage_3u), cut to a square around the drawing: in a small tile the frame's empty
    margin would leave the map a speck"""
    out = {}
    for mp in paths.maps():
        pt = paths.package_toml(mp)
        if 'stage_3u' in pt:
            import mapui3u
            img = mapui3u.art(pt['stage_3u'])
        else:
            st = 'm%02d' % pt['stage_4u']
            _, e = arcpack.read(open(os.path.join(os.path.dirname(SRC_4U), st + '_map.arc'), 'rb').read())
            name = 'lyt\\quest\\%s\\%s' % (st, pt.get('quest_map', st + 'd_ID'))
            img = np.asarray(tex.decode([d for p, _, d in e if p in (name, 'eng\\' + name)][0]))   # Everwood's: eng\\
        if 'quest_map_cut' in pt:
            x0, y0, x1, y1 = pt['quest_map_cut']
            img = img[y0:y1, x0:x1]
        ys, xs = np.nonzero(img[..., 3])
        cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
        half = max(np.ptp(xs), np.ptp(ys)) // 2 + 3
        pad = np.pad(img, ((half, half), (half, half), (0, 0)))   # a square that runs past the frame stays square
        out[mp] = np.ascontiguousarray(pad[cy:cy + 2 * half, cx:cx + 2 * half])
    return out


if __name__ == '__main__':
    print('wrote', build(sys.argv[1]))
