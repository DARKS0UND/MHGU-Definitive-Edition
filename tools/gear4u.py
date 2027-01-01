"""gear4u.py : MH4U armor -> records appended to GU's loaded armor tables (data file sections TBLA / TXTA,
tools/portdata.py; module/gear.c), shared by the monsters' gear tools (monsters/<game>/<name>/tools/gear_*.py, which give the
spec); also the 4U text / item helpers the weapon tool (tools/weapons4u.py) uses.

  import gear4u
  tables, texts = gear4u.armor(spec)

spec = dict(name=allocations.toml name, materials=[items4u.Materials], template=(GU Blademaster, Gunner series),
model=(Blademaster, Gunner model), parts=[4U Blademaster ID of head, body, arms, waist, legs] (Gunner = ID + 1),
tree=f(4U tree ID, 4U tree name) -> GU tree (None: dropped),
recipes=[[(item name, count)] x 4] per part, level_swap={template
level-row material: ours}, template_word=a word no level-row material may keep (the template monster's name),
res_majority=True when one 4U part's resists differ: the series takes the other four parts' (GU's series holds one set;
optional, default: all five equal, asserted)).

GU tables (file formats, MHGU_Editor docs/07 + this tool's checks; every new record starts from a GU record):
  armorSeriesData (resident.arc, 127 B): +0 u32 ID, +4 u16 sort, +6 5 x enabled part, +11 u16 model, +13 male,
    female, Blademaster, Gunner, +17 u32 price, +21 unique resist flag / ID, +23 5 x s8 resist F W T I D,
    +28 5 parts x 5 x {u16 skill tree, s8 points}, +103 rarity - 1, +104 max level, +105 levels past the limit,
    +106 defense, +107 defense-growth table, +108 5 x slots, +113.. colours (14 B), sound types +120 male, +123
    female (GU's mSeTypeMale .. mUniqueSeTypeIdFemale).
  armorSeriesData_<lang> GMD: 10 strings per series = 5 part names, then 5 descriptions (4U's, via EXP_4U).
  armorCreateA00..A04 (blacksmith.arc, 42 B, one per part): +0 4 x u16 armor ID, +8 u16, +10 4 x {u16 item, u8 count,
    u8 flag}, +26 provision {u16 group, u8 value}, +30 scraps given {u16 item, u8 count}.
  armorProcessA00 (38 B, one per level past 1): +0 4 x u16 armor ID, +8 u16 level, +10 4 x {u16 item, u8 count},
    +22 provision, +26 scraps.
4U (v1.1 exe dump/4u/exefs_v11/mem.bin at 0x100000): armor records 40 B via the equipment pointer table 0xf58868
  (entries 33 head, 29 body, 30 arms, 31 waist, 32 legs): +5 rarity - 1, +7 defense, +8 u32 price, +12 5 x s8
  resist, +17 slots, +30 5 x {u8 tree, s8 points}; create recipes in the table 0xf3f000.. (types 5 head, 1 body,
  2 arms, 3 waist, 4 legs).
Rules (port choices made for Gogmazios, kept for every monster):
  - IDs: a monster's series pair (Blademaster, Gunner) follows GU's and the earlier monsters' (allocations.toml
    [monster.append] armor_series / armor_create / armor_process); sort = ID.
  - Template: a GU pair of the same tier: max level, limit levels, defense table, colours, sound, look.
  - Defense: GU's for the rarity (gu_defense).
  - Model: 4U's own numbers (GU keeps 4U model numbers; arcs from tools/armor4u2gu.py).
  - Colour (C, 2026-10-21): 4U armor record +19 = an index into GU's table\\equipBaseColorData (125 RGB, resident.arc),
    and GU's series record keeps it as the default dye of both colour slots (+116, +119): Zamtrios 0x2b, Zamtrios X
    0x0b, Akantor X 0x0a, Kirin 0x29, Tigrex 0x16 equal in both games. 4U armor textures are grey metal tinted by
    it (Zamtrios Z 0x36 = ff 91 41 gold; the template's 0x0b turned it icy silver, test 2026-10-21), so the default
    is 4U's index (spec colour='template' keeps the template's).
  - Levels: the template's level rows (spheres), its monster materials swapped for ours.
  - Scraps (GU's rule, as the weapons, notes/gear-weapons.md "Scraps"): each part's create record gives
    weapons4u.SCRAP_NUM of the monster's family at the tier of the series' rarity (weapons4u.gear_scrap; a variant's
    family where the part's recipe holds its material); the template's level rows give none.
"""
import os, struct, sys
from statistics import median

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths
sys.path.insert(0, paths.GU_PY)
import alloc                                        # noqa: E402
from items4u import EXE, EXE_BASE, ITEM_TABLE, LANGS, msg4u as text4u, gu_text as gu_str   # noqa: E402,F401 (for users)
from build_assets import RomFS, arc as gu_arc, gmd  # noqa: E402

GU_ROMFS = paths.GU_ROMFS
# GU table classes (main offsets: element alloc / free / ctor / parse, in-memory element size; module/gear.c)
CLS_ARMOR_SERIES = (0xd4768, 0xd47a4, 0xd47d0, 0xd75fc, 140)
CLS_ARMOR_CREATE = (0x4a7f4c, 0x4a7f88, 0x4a7fb4, 0x4a8c68, 48)
CLS_ARMOR_PROCESS = (0x4a94f8, 0x4a9534, 0x4a9560, 0x4aa02c, 44)
PARTS = [('Head', 33), ('Body', 29), ('Arm', 30), ('Waist', 31), ('Leg', 32)]    # 4U text part, pointer-table entry
# 4U description index per armor ID (u16 tables, one per part) -> core_common <Part>Exp_<lang>. Found by vote over
# the armor GU took from 4U (GU description = 4U text): 532/564 head pairs agree, the rest differ in wording (C).
EXP_4U = {'Head': 0xef1308, 'Body': 0xeef4f8, 'Arm': 0xeefc90, 'Waist': 0xef0408, 'Leg': 0xef0b80}


def exp_4u(exe, table, k):
    return struct.unpack_from('<H', exe, table - EXE_BASE + 2 * k)[0]


def gu_item_names(R, materials, game_names=None):
    """GU item name -> ID (DUMMY slots left out), plus our materials (items4u.Materials list) by their names in the
    game they come from (game_names, its item names; default 4U's)"""
    it = gmd(gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))['eng\\table\\itemData_eng'])
    names = {it[2 * i]: i for i in range(len(it) // 2) if it[2 * i] not in ('DUMMY', '')}
    for m in materials:
        for i, (k4, _) in enumerate(m.items):            # DUMMY in the RomFS
            names[(game_names or text4u('eng')['itemName'])[k4]] = m.gu_first + i
    return names


def armor_4u(exe, ptab_index, k):
    o = struct.unpack_from('<I', exe, 0xf58868 + 4 * ptab_index - EXE_BASE)[0] - EXE_BASE + 40 * k
    r = exe[o:o + 40]
    return dict(rare=r[5] + 1, defense=r[7], price=struct.unpack_from('<I', r, 8)[0],
                res=list(struct.unpack_from('5b', r, 12)), slots=r[17], colour=r[19],
                skills=[(r[30 + 2 * j], struct.unpack_from('b', r, 31 + 2 * j)[0]) for j in range(5) if r[30 + 2 * j]])


class MH4U:
    """MH4U as armors() reads it; tools/gear3u.py has MH3U"""
    def __init__(self, exe=None):
        self.exe = exe or open(EXE, 'rb').read()

    def text(self, lang):
        return text4u(lang)         # looked up at each call: Dah'ren Mohran's gear tool puts its own in its place

    def armor(self, part, k):
        return armor_4u(self.exe, dict(PARTS)[part], k)

    def armor_exp(self, part, k):
        return exp_4u(self.exe, EXP_4U[part], k)

    def head_defenses(self, rare, g):
        """first defense of its heads of a rarity, Blademaster (g 0) or Gunner (1): the record's byte 4, 0x0f / 0x1f"""
        table, = struct.unpack_from('<I', self.exe, 0xf58868 + 4 * dict(PARTS)['Head'] - EXE_BASE)
        heads = [(self.armor('Head', k), self.exe[table + 40 * k + 4 - EXE_BASE])
                 for k, name in enumerate(self.text('eng')['HeadName']) if name and 'DUMMY' not in name]
        return [x['defense'] for x, kind in heads if x['rare'] == rare and kind == (0x0f, 0x1f)[g] and x['defense'] > 1]


def gu_defense(series, game, x, g):
    """first defense of source piece x, Blademaster (g 0) or Gunner (1): the median of GU's full sets of its rarity,
    plus half of what it stands above or below its own game's median there. GU's defense goes by rarity; slots, skill
    points and resistances hardly count (C). Of the sets in both games with one rarity (C), first defense: typically 2
    off Capcom's in G Rank, 91 % within 5; the ratio of one matching set, the rule up to 6.3.1, 4 and 57 %."""
    gu = [r[106] for r in (series[8 + 127 * i:][:127] for i in range(cnt(series)))
          if r[103] + 1 == x['rare'] and r[15 + g] and all(r[6:11]) and r[106] > 1]
    return round(median(gu) + (x['defense'] - median(game.head_defenses(x['rare'], g))) / 2)


def cnt(d):
    return struct.unpack_from('<I', d, 4)[0]


CREATE_4U = (0xf3f000, 0xf55400)         # 4U create recipes, 24 B: +4 u16 type, +6 u16 ID, +8 4 x {u16 item, u16 count}
CREATE_TYPE_4U = {'Head': 5, 'Body': 1, 'Arm': 2, 'Waist': 3, 'Leg': 4}


def armor_recipe_4u(exe, part, k):
    """4U create recipe of armor piece k of a part -> [(4U item, count)]"""
    hits = [a for a in range(CREATE_4U[0], CREATE_4U[1], 24)
            if struct.unpack_from('<HH', exe, a + 4 - EXE_BASE) == (CREATE_TYPE_4U[part], k)]
    assert len(hits) == 1, (part, k, hits)
    v = struct.unpack_from('<8H', exe, hits[0] + 8 - EXE_BASE)
    return [(it, c) for it, c in zip(v[0::2], v[1::2]) if it]


def armor(spec, R=None, exe=None):
    """[TBLA table dicts] and [TXTA entries] of the monster's armor series pair, create recipes and level rows"""
    return armors(spec['name'], spec['materials'], [spec], R, exe)


def armors(name, materials, specs, R=None, exe=None, game=None):
    """the same for several series pairs: specs = [the per-pair keys of armor's spec (template, model, parts,
    tree, recipes, level_swap, template_word, colour)], IDs in list order (pair s = first + 2 s);
    one TBLA block per table (allocations.toml armor_series = 2 x pairs, armor_create = pairs).
    Opt-in (Great Jaggi, 2026-12-15): a spec with single=True is ONE head-only series for both classes (a 4U mask,
    GU's own way: e.g. Gargwa Mask 89 = enabled head only, male / female / Blademaster / Gunner all 1, one create row in
    armorCreateA00 with IDs (series, 0, 0, 0)): template = one GU single series, model = one number, parts = [4U head
    ID], recipes = [head recipe] (fewer than 4 items: the rest item 0, count 0). Singles come after every pair (IDs
    first + 2 x pairs + j); armor_series = 2 x pairs + singles, armor_create = pairs, armor_create_head = singles (its
    rows go to A00 only; A00's base also counts the earlier entries' armor_create_head). Without a single spec every
    byte is as before.
    game: where the sets come from (default MH4U)."""
    a = alloc.data_entry(name)['append']
    R = R or RomFS(GU_ROMFS)
    game = game or MH4U(exe)
    res = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    bs = gu_arc(R.read('/nativeNX/arc/facility/blacksmith.arc'))
    names = gu_item_names(R, materials, game.text('eng')['itemName'])
    st4 = game.text('eng')['skillType']
    gu_tree = lambda spec, tree4: OWN_TREES.get(st4[tree4]) or spec['tree'](tree4, st4[tree4])
    series = res['table\\armorSeriesData']
    first = cnt(series) + alloc.offset(name, 'armor_series')
    singles = [s for s in specs if s.get('single')]
    pairs = [s for s in specs if not s.get('single')]
    assert list(specs) == pairs + singles, 'single specs after the pairs'
    specs = pairs
    assert a.get('armor_series') == 2 * len(specs) + len(singles) and a.get('armor_create') == len(specs), \
        'allocations.toml armor_series / armor_create'
    assert a.get('armor_create_head', 0) == len(singles), 'allocations.toml armor_create_head'
    first_single = first + 2 * len(specs)
    tables, texts = [], []

    # ---- armor series: Blademaster, Gunner per pair
    recs = []
    for s, g in [(s, g) for s in range(len(specs)) for g in range(2)]:
        spec, f = specs[s], first + 2 * s
        tpl_ids = spec['template']
        r = bytearray(series[8 + 127 * tpl_ids[g]: 8 + 127 * (tpl_ids[g] + 1)])
        p = [game.armor(part, k0 + g) for (part, _), k0 in zip(PARTS, spec['parts'])]
        assert all(x['rare'] == p[0]['rare'] and x['price'] == p[0]['price'] and x['defense'] == p[0]['defense'] and
                   (spec.get('colour_majority') or x['colour'] == p[0]['colour']) for x in p), p
        colour = p[0]['colour']
        if spec.get('colour_majority'):   # one 4U part's dye differs (Khezu U's Mail 46, the others 41): GU's series
            colour = max((x['colour'] for x in p), key=lambda v: sum(y['colour'] == v for y in p))   # holds one: the
            assert sum(x['colour'] == colour for x in p) >= 4, p   # other parts' (GU's own Khezu sets did so, C)
        res = p[0]['res']
        if spec.get('res_majority'):    # one 4U part's resists differ (Seltas Z's Faulds): the other parts' set, GU's series
            res = max((x['res'] for x in p), key=lambda v: sum(y['res'] == v for y in p))   # holds one (a listed deviation)
            assert sum(x['res'] == res for x in p) >= 4, p
        assert spec.get('res_majority') or all(x['res'] == res for x in p), p
        struct.pack_into('<I', r, 0, f + g)
        struct.pack_into('<H', r, 4, f + g)                          # sort after every GU series
        struct.pack_into('<H', r, 11, spec['model'][g])
        r[13:17] = bytes([1, 1, 1 - g, g])
        struct.pack_into('<I', r, 17, p[0]['price'])
        r[21] = r[22] = 0
        struct.pack_into('5b', r, 23, *res)
        r[28:103] = bytes(75)
        for part, x in enumerate(p):
            kept = [(gu_tree(spec, tree4), pts) for tree4, pts in x['skills']]
            for j, (tree, pts) in enumerate([s for s in kept if s[0] is not None]):
                struct.pack_into('<Hb', r, 28 + 15 * part + 3 * j, tree, pts)
        r[103] = p[0]['rare'] - 1
        r[106] = gu_defense(series, game, p[0], g)
        if spec.get('colour', '4u') == '4u':        # default dye of both colour slots = 4U's tint (COLOUR notes)
            r[116] = r[119] = colour
        if 'sound' in p[0]:         # MH3U's (mSeTypeMale, mSeTypeFemale, no unique one); 4U's: the template's stay
            r[120:126] = bytes([p[0]['sound'][0], 0, 0, p[0]['sound'][1], 0, 0])
        r[108:113] = bytes(x['slots'] for x in p)
        recs.append(bytes(r))
    for j, spec in enumerate(singles):                  # opt-in: one head-only series for both classes (docstring)
        r = bytearray(series[8 + 127 * spec['template']: 8 + 127 * (spec['template'] + 1)])
        assert list(r[6:11]) == [1, 0, 0, 0, 0] and list(r[13:17]) == [1, 1, 1, 1], 'template is no single head'
        x = game.armor('Head', spec['parts'][0])
        struct.pack_into('<I', r, 0, first_single + j)
        struct.pack_into('<H', r, 4, first_single + j)
        struct.pack_into('<H', r, 11, spec['model'])
        struct.pack_into('<I', r, 17, x['price'])
        r[21] = r[22] = 0
        struct.pack_into('5b', r, 23, *x['res'])
        r[28:103] = bytes(75)
        kept = [(gu_tree(spec, tree4), pts) for tree4, pts in x['skills']]
        for k, (tree, pts) in enumerate([s for s in kept if s[0] is not None]):
            struct.pack_into('<Hb', r, 28 + 3 * k, tree, pts)
        r[103] = x['rare'] - 1
        r[106] = gu_defense(series, game, x, 1)         # 4U's masks are marked as Gunner pieces
        if spec.get('colour', '4u') == '4u':
            r[116] = r[119] = x['colour']
        r[108:113] = bytes([x['slots'], 0, 0, 0, 0])
        recs.append(bytes(r))
    tables.append(dict(path='table\\armorSeriesData', cls=CLS_ARMOR_SERIES, rec_bytes=127, base=first,
                       records=b''.join(recs)))                         # Blademaster, Gunner per pair

    # ---- names: 10 strings per series (Blademaster then Gunner: 5 names, 5 descriptions), 5 languages
    text = []
    for lang in LANGS:
        t = game.text(lang)
        strs = []
        for spec in specs:
            for g in range(2):
                strs += [t[part + 'Name'][k0 + g] for (part, _), k0 in zip(PARTS, spec['parts'])]
                strs += [t[part + 'Exp'][game.armor_exp(part, k0 + g)] for (part, _), k0 in zip(PARTS, spec['parts'])]
        strs = [gu_str(s) for s in strs]
        if singles:                 # opt-in: the head's 4U name / description, the other parts' strings the template's
            g = gmd(gu_arc(R.read('/nativeNX/%s/arc/resident_%s.arc' % (lang, lang)))
                    ['%s\\table\\armorSeriesData_%s' % (lang, lang)])
        for spec in singles:
            fill, k0 = g[10 * spec['template']: 10 * spec['template'] + 10], spec['parts'][0]
            strs += [gu_str(t['HeadName'][k0])] + fill[1:5] + \
                [gu_str(t['HeadExp'][game.armor_exp('Head', k0)])] + fill[6:10]
        text.append(strs)
    texts.append(('armorSeriesData', first * 10, text))

    # ---- create recipes, one per part and pair
    import weapons4u                                # here: weapons4u imports this module
    off = alloc.offset(name, 'armor_create')
    for part in range(5):
        t = bs['table\\armorCreateA%02d' % part]
        n = cnt(t)
        recs = []
        for s, spec in enumerate(specs):
            tpl_ids, f = spec['template'], first + 2 * s
            tpl = [t[8 + 42 * i: 50 + 42 * i] for i in range(n)
                   if struct.unpack_from('<H', t, 8 + 42 * i)[0] == tpl_ids[0]]
            r = bytearray(tpl[0])
            struct.pack_into('<4H', r, 0, f, f + 1, 0, 0)
            for k in range(4):
                nm, c = spec['recipes'][part][k]
                struct.pack_into('<HB', r, 10 + 4 * k, names[nm], c)       # the flag byte (+13 on the first) stays
            rare = game.armor('Head', spec['parts'][0])['rare']     # the series' (asserted equal above)
            scrap = weapons4u.gear_scrap(name, rare, spec['recipes'][part], names.__getitem__)
            struct.pack_into('<HB', r, 30, scrap, weapons4u.SCRAP_NUM if scrap else 0)
            recs.append(bytes(r))
        base = n + off
        if part == 0:               # A00 also holds the earlier entries' single head rows (0 before Great Jaggi)
            base += alloc.offset(name, 'armor_create_head')
        for j, spec in enumerate(singles if part == 0 else []):    # opt-in: the singles' head rows (A00 only)
            tpl = [t[8 + 42 * i: 50 + 42 * i] for i in range(n)
                   if struct.unpack_from('<4H', t, 8 + 42 * i) == (spec['template'], 0, 0, 0)]
            assert len(tpl) == 1, ('single template create row', spec['template'])
            r = bytearray(tpl[0])
            struct.pack_into('<4H', r, 0, first_single + j, 0, 0, 0)
            rec = spec['recipes'][0]
            assert 1 <= len(rec) <= 4, rec
            for k in range(4):
                nm, c = rec[k] if k < len(rec) else (None, 0)
                struct.pack_into('<HB', r, 10 + 4 * k, names[nm] if nm else 0, c)
            rare = game.armor('Head', spec['parts'][0])['rare']     # scraps as the pairs' (the head's rarity)
            struct.pack_into('<HB', r, 30, weapons4u.gear_scrap(name, rare, rec, names.__getitem__),
                             weapons4u.SCRAP_NUM)
            recs.append(bytes(r))
        tables.append(dict(path='table\\armorCreateA%02d' % part, cls=CLS_ARMOR_CREATE, rec_bytes=42, base=base,
                           records=b''.join(recs)))

    # ---- level rows
    t = bs['table\\armorProcessA00']
    n = cnt(t)
    it_names = {v: k for k, v in names.items()}
    lv = []
    for s, i in [(s, i) for s in range(len(specs)) for i in range(n)]:
            spec, f = specs[s], first + 2 * s   # one row per level holds the whole set (Blademaster + Gunner IDs)
            tpl_ids, swap = spec['template'], spec.get('level_swap', {})
            ours = {tpl_ids[0]: f, tpl_ids[1]: f + 1, 0: 0}
            r = bytearray(t[8 + 38 * i: 46 + 38 * i])
            ids = struct.unpack_from('<4H', r, 0)
            if tpl_ids[0] not in ids: continue
            struct.pack_into('<4H', r, 0, *(ours[x] for x in ids))
            for k in range(4):
                item = struct.unpack_from('<H', r, 10 + 3 * k)[0]
                if item and it_names.get(item) in swap:
                    struct.pack_into('<H', r, 10 + 3 * k, names[swap[it_names[item]]])
                final = it_names.get(struct.unpack_from('<H', r, 10 + 3 * k)[0], '')
                assert spec['template_word'] not in final.split(), final      # no template-monster material left
            lv.append(bytes(r))
    for j, i in [(j, i) for j in range(len(singles)) for i in range(n)]:     # opt-in: the singles' rows
        spec, swap = singles[j], singles[j].get('level_swap', {})
        r = bytearray(t[8 + 38 * i: 46 + 38 * i])
        if struct.unpack_from('<4H', r, 0) != (spec['template'], 0, 0, 0): continue
        struct.pack_into('<4H', r, 0, first_single + j, 0, 0, 0)
        for k in range(4):
            item = struct.unpack_from('<H', r, 10 + 3 * k)[0]
            if item and it_names.get(item) in swap:
                struct.pack_into('<H', r, 10 + 3 * k, names[swap[it_names[item]]])
            final = it_names.get(struct.unpack_from('<H', r, 10 + 3 * k)[0], '')
            assert spec['template_word'] not in final.split(), final
        lv.append(bytes(r))
    assert a.get('armor_process') == len(lv), 'allocations.toml armor_process != %d level rows' % len(lv)
    tables.append(dict(path='table\\armorProcessA00', cls=CLS_ARMOR_PROCESS, rec_bytes=38,
                       base=n + alloc.offset(name, 'armor_process'), records=b''.join(lv)))
    return tables, texts


# 4U's skill trees GU lacks, as GU trees 206.. with skills 328.. (the v1.0 table counts). Gogmazios' package ships them
# for every port (monsters/4u/gogmazios/tools/gear_em089.py): its records are the first in the append order, all later
# gear chains on them. What the skills do is module/gear.c's: Enlightened Blade (SKIL) answers yes for the skills it
# holds in 4U, gear_element_c and gear_latent_c ask for Awaken.
CLS_SKILL_TYPE = (0x4cd4e0, 0x4cd51c, 0x4cd548, 0x4cda28, 24)
CLS_SKILL = (0x4cc3fc, 0x4cc438, 0x4cc464, 0x4ccc10, 24)
TREE_FIRST, SKILL_FIRST = 206, 328
# (4U tree, its +10 skill, the GU skill whose per-class bytes that gets): Arcana = Enlightened Blade, as the compound
# Elementality; FreeElemnt = Awaken, as Element Atk Up (2 = a stronger skill holds it, C: GU's pairs)
OWN_SKILLS = ((140, 273, 319), (17, 17, 76))
OWN_TREES = {'Arcana': TREE_FIRST, 'FreeElemnt': TREE_FIRST + 1}         # by 4U's (and MH3U's) tree name
ENLIGHTENED_GRANTS = (76, 79, SKILL_FIRST + 1)                           # Element Atk Up, Status Atk +1, Awaken


def own_skills(res):
    """([TBLA tables], [TXTA texts], SKIL section) of OWN_SKILLS (res = GU resident.arc)"""
    import portdata
    tt, ts = res['table\\skillTypeData'], res['table\\skillData']
    assert cnt(tt) == TREE_FIRST and cnt(ts) == SKILL_FIRST
    t4 = [text4u(lang) for lang in LANGS]     # tree name + description, skill name + description
    trees = skills = b''
    for k, (_, _, like) in enumerate(OWN_SKILLS):
        trees += struct.pack('<IB7H', TREE_FIRST + k, 0, 0, 0, 0, *[SKILL_FIRST + k] * 4)
        skills += struct.pack('<I', SKILL_FIRST + k) + ts[8 + 18 * like + 4: 8 + 18 * (like + 1)]
    tables = [dict(path='table\\skillTypeData', cls=CLS_SKILL_TYPE, rec_bytes=19, base=TREE_FIRST, records=trees),
              dict(path='table\\skillData', cls=CLS_SKILL, rec_bytes=18, base=SKILL_FIRST, records=skills)]
    texts = [('skillTypeData', TREE_FIRST * 2, [[gu_str(t[c][tree]) for tree, _, _ in OWN_SKILLS
                                                 for c in ('skillType', 'skillTypeExp')] for t in t4]),
             ('skillData', SKILL_FIRST * 2, [[gu_str(t[c][skill]) for _, skill, _ in OWN_SKILLS
                                              for c in ('skillName', 'skillExp')] for t in t4])]
    skil = portdata.Section('SKIL')
    skil.u32(1, SKILL_FIRST, *ENLIGHTENED_GRANTS)
    return tables, texts, skil


# Jewels. 4U decoration table: 8-B records {u16 item, u8 size, u8 tree, s8 points, u8 tree, s8 points, u8 0}, record =
# the item record's u16 at +10, minus 1 (C). GU: decoData (resident.arc, 5 B): size, u8 tree, s8 points, u8 tree, s8
# points, record k = item 2638 + k; decoCreate (blacksmith.arc, 16 B): u16 item, u16 how many of its first materials
# the hunter must have obtained once for the smithy to list it (0x6f2db0, C), 4 x {u16 item, u8 count}
CLS_DECO = (0x184140, 0x18417c, 0x1841a8, 0x184484, 12)
CLS_DECO_CREATE = (0x4aacd4, 0x4aad10, 0x4aad3c, 0x4ab294, 20)
DECO_4U, DECO_ITEM0 = 0xf578dc, 2638
DECO_CREATE_4U = (0xf553e0, 229)         # 4U's jewel recipes, 24 B: +6 u16 item, +8 4 x {u16 item, u16 count}
DECO_OBTAINED = 2                        # as 242 of GU's 275 recipes; 4U's first byte is 2 in all 229 (C)


def jewel_recipe_4u(exe, item):
    """4U recipe of a jewel -> [(4U item, count)]"""
    rows = [struct.unpack_from('<9H', exe, DECO_CREATE_4U[0] + 24 * i + 6 - EXE_BASE) for i in range(DECO_CREATE_4U[1])]
    v, = [r[1:] for r in rows if r[0] == item]
    return [(it, c) for it, c in zip(v[0::2], v[1::2]) if it]


def jewels(name, decos, recipes, names, R, exe):
    """[TBLA tables] of a package's jewels [(4U item, GU item)]: 4U's size and points, recipes = {4U item: [(item name,
    count)]}"""
    dd = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))['table\\decoData']
    dc = gu_arc(R.read('/nativeNX/arc/facility/blacksmith.arc'))['table\\decoCreate']
    st4 = text4u('eng')['skillType']
    st = gmd(gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))['eng\\table\\skillTypeData_eng'])[0::2]
    tree = lambda t: OWN_TREES.get(st4[t]) or st.index(st4[t])
    off = alloc.offset(name, 'decoration')
    deco = crt = b''
    for i, (k4, gu) in enumerate(decos):
        assert gu == DECO_ITEM0 + cnt(dd) + off + i, (gu, cnt(dd), off)
        k = struct.unpack_from('<H', exe, ITEM_TABLE - EXE_BASE + 20 * k4 + 10)[0] - 1
        it, size, t1, p1, t2, p2 = struct.unpack_from('<HBBbBb', exe, DECO_4U - EXE_BASE + 8 * k)
        assert it == k4, (it, k4)
        deco += struct.pack('<BBbBb', size, tree(t1), p1, tree(t2) if t2 else 0, p2)
        crt += struct.pack('<HH', gu, DECO_OBTAINED) + b''.join(struct.pack('<HB', names[n], c) for n, c in recipes[k4])
        crt += bytes(12 - 3 * len(recipes[k4]))
    return [dict(path='table\\decoData', cls=CLS_DECO, rec_bytes=5, base=cnt(dd) + off, records=deco),
            dict(path='table\\decoCreate', cls=CLS_DECO_CREATE, rec_bytes=16, base=cnt(dc) + off, records=crt)]
