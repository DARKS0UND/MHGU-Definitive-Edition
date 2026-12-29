"""gear_star_knight.py : the quests package's star_knight entry (allocations.toml [[shared]], issue #126): 4U's Star Knight
set and sword and the four USJ items GU lacks, as records appended to GU's loaded tables -> data file sections TBLA /
TXTA / KIRX of shared/4u/quests/gen/star_knight.bin (tools/portdata.py; module/gear.c). Shared rules: tools/items4u.py,
tools/gear4u.py, tools/weapons4u.py.
  gear_star_knight.py          write the sections
  gear_star_knight.py show     print them only
4U data (C, 2026-12-29):
  - Items 1723 Immenseness Ticket, 1724 Immenseness Ticket S, 1887 Wonderful Pass, 1888 Special Pass. The passes come from
    the two event quests of the USJ collaboration: m60229 "USJ: Tigrex 3D" (GU quest 11163) gives the Wonderful Pass,
    m60230 "USJ: A Colorful Feast" (11164) the Special Pass; so do the tickets, 1723 in m60229 and 1724 in m60230.
  - The set: Blademaster IDs head 858, body 862, arms 846, waist 846, legs 854 (Gunner = ID + 1, the same recipes),
    rarity 10, model 565, made of Special Passes and Zinogre / Seregios materials.
  - The sword: SnS 232, rarity 10, model 131, no 4U parent or child; made of Wonderful Passes and Tigrex materials.
GU already has a Star Knight set and sword of its own: MHXX's (armor 676 / 677, SnS 100; shared/mhxx/events), rarity 6 with
other skills. Both games' share the names and the models, which that package ships (package.toml requires). The names stay
4U's (the maintainer's decision; GU itself has two sets named Varia Suit, 684 and 1273).
Choices:
  - Template: GU Regios Helm X / Cap X (968 / 969): its level rows ask for armor spheres, Hyper Seregios Scale X and
    Seregios Lens, materials of this set's own monsters, so none is swapped; levels, defense growth: as every GU G set.
  - Defense: 4U defense x the mean GU / 4U ratio of the sets that are rarity 10 in both games (ANCHORS).
  - Sword: attack and element scaled as every ported weapon (weapons4u.gu_scale); stand-in: MHXX's Star Knight Sword. Its
    4U sharpness is no GU row and the table is full: KIRX (notes/gear-weapons.md).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import gear4u, items4u, portdata, weapons4u     # noqa: E402
from gear4u import EXE, RomFS, gu_arc, gmd, text4u   # noqa: E402

NAME = 'star_knight'
MATERIALS = items4u.Materials(NAME, [(1723, 0), (1724, 0), (1887, 0), (1888, 0)])   # category value 0: GU's tickets
PARTS = [858, 862, 846, 846, 854]           # 4U Blademaster head, body, arms, waist, legs
TEMPLATE = (968, 969)
MODEL = 565
SWORD, SWORD_STANDIN = 232, 100
# (4U Blademaster head, GU series; Gunner = + 1 in both): Kushala X, Kaiser X, Silver Sol Z, Golden Lune Z, Grand Divine
# Ire / Crusher, Esurient Z, Brachydium, Akantor X, Ukanlos X
ANCHORS = [(644, 996), (634, 1002), (592, 1004), (582, 1006), (652, 1048), (630, 1050), (618, 1052), (636, 1054),
           (642, 1058)]


def armor(R, exe):
    t4 = text4u('eng')
    res = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    series = res['table\\armorSeriesData']
    gst = gmd(gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))['eng\\table\\skillTypeData_eng'])
    gtree = {gst[i]: i // 2 for i in range(0, len(gst), 2)}
    defense = {}
    for g in range(2):
        ratios = []
        for k4, gu in ANCHORS:
            a, r = gear4u.armor_4u(exe, 33, k4 + g), series[8 + 127 * (gu + g):][:127]
            assert a['rare'] == 10 and r[103] + 1 == 10, (k4 + g, gu + g, 'an anchor is rarity 10 in both games')
            ratios.append(r[106] / a['defense'])
        d4 = gear4u.armor_4u(exe, 33, PARTS[0] + g)['defense']
        defense[d4] = int(d4 * sum(ratios) / len(ratios) + 0.5)
    recipes = []
    for (part, _), k in zip(gear4u.PARTS, PARTS):
        r = gear4u.armor_recipe_4u(exe, part, k)
        assert r == gear4u.armor_recipe_4u(exe, part, k + 1), (part, 'the Gunner recipe differs')
        recipes.append([(t4['itemName'][it], c) for it, c in r])
    print('defense', defense)
    for (part, _), r in zip(gear4u.PARTS, recipes): print('%-5s %s' % (part, r))
    return gear4u.armor(dict(name=NAME, materials=[MATERIALS], template=TEMPLATE, model=(MODEL, MODEL), parts=PARTS,
                             defense=defense, tree=lambda _, name: gtree[name], recipes=recipes, level_swap={},
                             template_word='\0'), R, exe)     # no word: the template's materials are the set's own


def sword(R, exe):
    res = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    lres = gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))
    raw, elem = weapons4u.gu_scale(1, res, lres, text4u('eng'), exe)
    sharp = weapons4u.weapon_4u(exe, 1, weapons4u.CLASS_INFO[1][2], SWORD)['sharp']
    v = weapons4u.KIRE.dec(exe[weapons4u.KIRE_4U + 14 * sharp - gear4u.EXE_BASE:][:14])
    kn, rows = weapons4u.table(res['table\\kireajiData'], weapons4u.KIRE)
    assert v not in rows, 'GU has the 4U sharpness: use its row'
    near = min(range(kn), key=lambda r: (sum(abs(rows[r][k] - v[k]) for k in v), r))    # as the other ports' kire_near
    exact = []
    tables, texts, hooks, summary, log, kire = weapons4u.build(dict(
        name=NAME, materials=MATERIALS, status={}, kire_4u=[sharp], kire_near={sharp: near}, pwl_fix=[],
        classes=[dict(nn=1, ids4u=(SWORD,), standin=SWORD_STANDIN, raw_scale=raw, elem_scale=elem)]), exact)
    secs, hk = weapons4u.sections(tables, texts, hooks, [], exact)
    with open(weapons4u.OUT_HOOKS, encoding='utf-8') as f: have = set(f.read().split())
    missing = [l for l in hk.splitlines() if not set(l.split()) <= have]
    assert not missing, 'module/gear_hooks.txt lacks %s' % missing
    weapons4u.show(summary, log, kire, tables, hooks, {})
    print('sharpness: 4U', tuple(v.values()), 'KIRX', exact)
    return secs


def main():
    R = RomFS(gear4u.GU_ROMFS)
    exe = open(EXE, 'rb').read()
    items = MATERIALS.append_sections(exe, {lang: items4u.text_4u(lang) for lang in items4u.LANGS}, R)
    tables, texts = armor(R, exe)
    secs = [(s, 'items') for s in items] + [(portdata.tbla(tables), 'armor'), (portdata.txta(texts), 'armor')] + \
        [(s, 'weapons') for s in sword(R, exe)]
    if sys.argv[1:] == ['show']:
        for s, _ in secs: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s, part in secs: print('wrote', portdata.write_section(NAME, s, part))


if __name__ == '__main__':
    main()
