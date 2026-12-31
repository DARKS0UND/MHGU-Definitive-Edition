"""items_em094.py : the materials and break rewards of Qurupeco and Crimson Qurupeco for module/items.c and
module/gear.c -> data file sections TBLA + TXTA (their items appended after GU's, notes/items-append.md) and BUI1 / BUI2
/ BUI4 (tools/portdata.py, tools/items4u.py, tools/items3u.py).

  items_em094.py qurupeco|crimson_qurupeco          write the sections
  items_em094.py qurupeco|crimson_qurupeco show     print them only

Materials (C): the 19 items of 3U named for the two or taken from their organs (3U 482..500), which GU lacks; the other
items of their carves and rewards are GU's (OTHER). Three have another English name there: GU's Screamer Sac is the
organ 3U calls a Screamer, and its Wyvern Gem and Lrg Wyvern Gem carry the French and German names of 3U's Wyvern
Stone and Lrg Wyvern Stone. GU has no category for them: they get their own (items4u.OWN_CATEGORY), Crimson's
materials in Qurupeco's as GU counts a subspecies'.
Rewards (C): 3U's capture reward = GU condition 10, its part breaks' groups 1 (beak) and 2 (wings) = 20 and 30 (GU
0x3a6f54), the group numbers of his part records (build_em094_arc.py). 3U's fourth table, paid for a monster that came
into the quest, has no GU row (its files hold the conditions 10..60 of captures and breaks only): left out. Crimson's
Low Rank tables are placeholders (he is in no Low Rank quest) and stay out.
"""
import collections, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
import paths                                        # noqa: E402
sys.path.insert(0, paths.GU_PY)
import gear4u, items3u, items4u, portdata           # noqa: E402
from romfs import RomFS                             # noqa: E402

# 3U IDs. Order = GU IDs from the monster's `items` in allocations.toml: never reorder once released (saves keep them)
MONSTERS = {'qurupeco': (3, range(482, 495), (0, 1, 2)), 'crimson_qurupeco': (51, range(495, 501), (1, 2))}
OTHER = {281: 450,      # Screamer -> Screamer Sac
         302: 408,      # Monster Bone M
         310: 414,      # Monster Keenbone
         312: 417,      # Monster Slogbone
         319: 440,      # Wyvern Stone -> Wyvern Gem
         320: 441,      # Lrg Wyvern Stone -> Lrg Wyvern Gem
         1072: 2128,    # Wyvern Tear
         1073: 2129}    # Lrg Wyvern Tear -> Large Wyvern Tear
CONDITIONS = (10, 20, 30)                           # capture, beak, wings
RANK_GU = {0: 1, 1: 2, 2: 4}                        # 3U rank -> GU bui_s<r>


def gu_name():
    return gear4u.gmd(gear4u.gu_arc(RomFS(paths.GU_ROMFS).read('/nativeNX/eng/arc/resident_eng.arc'))[
        'eng\\table\\itemData_eng'])[0::2]


def values(m, items):
    """[(3U item, GU category value)]: the most common value of the GU materials with the item's icon"""
    d = gear4u.gu_arc(RomFS(paths.GU_ROMFS).read('/nativeNX/loc/arc/resident.arc'))['table\\itemData']
    name, by_icon = gu_name(), collections.defaultdict(collections.Counter)
    for i in range(struct.unpack_from('<I', d, 4)[0]):
        r = d[8 + 44 * i:8 + 44 * (i + 1)]
        if r[4] == 0 and name[i] not in ('DUMMY', ''): by_icon[r[0x10]][r[0x1b]] += 1
    return [(k, by_icon[items3u.item_3u(m, k)[1]].most_common(1)[0][0]) for k in items]


def materials(name, m=None):
    """the monster's items3u.Materials: gu_item(k) = the GU item of any 3U item of the two monsters' tables"""
    other = dict(OTHER)
    for owner, (_, items, _) in MONSTERS.items():
        if owner != name:
            first = items4u.alloc.data_entry(owner)['items'][0]
            other.update((k, first + i) for i, k in enumerate(items))
    return items3u.Materials(name, values(m or items3u.code(), MONSTERS[name][1]), (), other)


def main():
    name = sys.argv[1]
    em, items, ranks = MONSTERS[name]
    m, text = items3u.code(), {lang: items3u.text_3u(lang) for lang in items4u.LANGS}
    item_text = {lang: (t['Item00'], t['ItemDetail']) for lang, t in text.items()}
    assert not {item_text['eng'][0][k] for k in items} & set(gu_name()), 'GU has an item of this name'
    mat = materials(name, m)
    out = [(s, None) for s in mat.append_sections(m, item_text)]
    if name in items4u.OWN_CATEGORY.values():
        own = items4u.category_sections(mat, [text[lang]['Monster'][em] for lang in items4u.LANGS], m)
        out += [(s, 'categories') for s in own]
    for rank in ranks:
        groups = items3u.rewards(m, em, rank)[:-1]
        assert len(groups) == len(CONDITIONS)
        rows = [(cond, [(c, n, mat.gu_item(k)) for n, c, k in g]) for cond, g in zip(CONDITIONS, groups)]
        out.append((items4u.bui_section(rows, RANK_GU[rank]), None))
    for s, part in out:
        if sys.argv[2:] == ['show']: print(s.tag, portdata.decode(s.tag, s.bytes()))
        else: print('wrote', portdata.write_section(name, s, part))


if __name__ == '__main__':
    main()
