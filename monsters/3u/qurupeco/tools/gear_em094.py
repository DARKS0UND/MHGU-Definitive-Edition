"""gear_em094.py : Qurupeco's and Crimson Qurupeco's MH3U armor (5 series pairs, 50 pieces) as records appended to GU's
loaded tables -> data file sections TBLA / TXTA of the qurupeco entry (gen/*-armor.sec, tools/portdata.py;
module/gear.c). The shared rules: tools/gear4u.py; MH3U's records: tools/gear3u.py. C = read in data, S = strong.

  gear_em094.py          write the sections
  gear_em094.py show     print them only

MH3U (C): Qurupeco (rarity 2), Qurupeco S (5), Qurupeco X (8) of his materials, Qurupeco U (6) and Z (9) of Crimson's, U
and Z with the defense and price of S and X. Blademaster and Gunner pieces share one recipe. Both monsters' sets are in
this package, as their weapons are (gear_weapons_em094.py: the lines mix both monsters' materials).
Choices, for review:
  - Templates (max level, defense growth, level rows): GU's Kut-Ku sets, the fire-spitting bird wyvern of the same three
    tiers; for U and Z Lagiacrus S and X, a thunder set of their rarity (GU gives rarity 6 and 9 fewer levels). The
    template's monster materials in the level rows become his of the same rarity, its gems GU's wyvern gems.
  - Defense: Royal Ludroth's sets have his defense in MH3U (14, 42, 78 against 14, 41, 76) and are in GU under their
    names: GU / MH3U of the set of that tier. GU's growth rows then differ by rarity, so the first level is set for the
    last one to keep MH3U's relation (U ends as S does, Z as X does).
  - Resistances, slots, skill points, rarity, price, dye, armor sounds (cloth; X and Z shell): MH3U's.
DEVIATIONS: Awaken (FreeElemnt, 4 points on the Blademaster X set) has no GU tree, dropped as in the MH4U ports; GU has
no Killer Beetle: Hercudrome, a beetle of the same rarity. Wyvern Stone and Lrg Wyvern Stone are GU's gems under their
MH3U names (C: one name in the other languages). No scraps (weapons4u.NO_SCRAP).
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..', 'tools'))
import gear3u, gear4u, items_em094, portdata        # noqa: E402
from gear4u import RomFS, gmd, gu_arc               # noqa: E402

NAME = 'qurupeco'
# set, MH3U Blademaster IDs head / body / arms / waist / legs (Gunner = ID + 1), GU's models (gear3u.py armor: build.py
# ARMOR), GU template pair, anchor (MH3U head, GU series), level-row swaps, the template monster's word
SCALE_S, SHARD = {'Hyper Kut-Ku Scale': 'Qurupeco Scale+'}, {'Hyper Kut-Ku Shard': 'Qurupeco Shard'}
PAIRS = [('Qurupeco', (16, 16, 15, 17, 17), (25, 26), (103, 104), (18, 115), {}, 'Kut-Ku'),
         ('Qurupeco S', (93, 96, 91, 95, 96), (25, 26), (307, 308), (97, 327), SCALE_S, 'Kut-Ku'),
         ('Qurupeco U', (95, 98, 93, 97, 98), (570, 571), (452, 453), (97, 327),
          {'Hyper Lagiacrus Hide': 'C.Peco Scale+', 'Lagiacrus Sapphire': 'Bird Wyvern Gem'}, 'Lagiacrus'),
         ('Qurupeco X', (227, 231, 224, 228, 230), (572, 573), (809, 810), (231, 821), SHARD, 'Kut-Ku'),
         ('Qurupeco Z', (229, 233, 226, 230, 232), (567, 569), (918, 919), (231, 821),
          {'Hyper Lagiacrus Piel': 'C.Peco Shard', 'Lagiacrus Mantle': 'Lrg Wyvern Gem'}, 'Lagiacrus')]
GU_SETS = {103: 'Kut-Ku Helm', 307: 'Kut-Ku Helm S', 809: 'Kut-Ku Helm X', 452: 'Lagiacrus Helm S',
           918: 'Lagiacrus Helm X', 115: 'Ludroth Helm', 327: 'Ludroth Helm S', 821: 'Ludroth Helm X'}
DROPPED_TREES = {'FreeElemnt'}
SUBSTITUTES = {'Killer Beetle': 'Hercudrome', 'Wyvern Stone': 'Wyvern Gem', 'Lrg Wyvern Stone': 'Lrg Wyvern Gem'}


def armor_specs(R, game):
    resident = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    eng = gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))
    series, growth = resident['table\\armorSeriesData'], resident['table\\armorBuildData']
    trees = {nm: i for i, nm in enumerate(gmd(eng['eng\\table\\skillTypeData_eng'])[0::2])}
    names = gmd(eng['eng\\table\\armorSeriesData_eng'])
    assert {i: names[10 * i] for i in GU_SETS} == GU_SETS

    def gu_defense(i):
        """(first level, what the levels add) of GU series i"""
        first, row = series[8 + 127 * i + 106:][:2]
        return first, sum(growth[8 + 20 * row:][:20])

    specs = []
    for name, parts, model, template, (head, gu), swap, word in PAIRS:
        assert game.text('eng')['HeadName'][parts[0]] == 'Qurupeco Helm' + name[8:], (name, parts)
        defense = {}
        for g in range(2):
            d3 = game.armor('Head', parts[0] + g)['defense']
            first, added = gu_defense(gu + g)
            defense[d3] = round(d3 * first / game.armor('Head', head + g)['defense']) + added - \
                gu_defense(template[g])[1]
        recipes = []
        for (part, _), k in zip(gear4u.PARTS, parts):
            assert game.armor_recipe(part, k) == game.armor_recipe(part, k + 1), (name, part)
            recipes.append([(SUBSTITUTES.get(item, item), n) for item, n in game.armor_recipe(part, k)])
        specs.append(dict(template=template, model=model, parts=parts, defense=defense, recipes=recipes,
                          level_swap=swap, template_word=word,
                          tree=lambda _, tree: None if tree in DROPPED_TREES else trees[tree]))
    return specs


def check_names(R, texts):
    """none of his pieces has a GU piece's name, in any language"""
    for lang, strs in zip(gear4u.LANGS, texts[0][2]):
        gu = gmd(gu_arc(R.read('/nativeNX/%s/arc/resident_%s.arc' % (lang, lang)))['%s\\table\\armorSeriesData_%s' % (
            lang, lang)])
        mine = {x for i, x in enumerate(strs) if i % 10 < 5}
        assert len(mine) == 50 and not mine & set(gu), (lang, len(mine), mine & set(gu))


def main():
    R, game = RomFS(gear4u.GU_ROMFS), gear3u.MH3U()
    specs = armor_specs(R, game)
    for (name, *_), s in zip(PAIRS, specs): print('%-11s defense %s' % (name, s['defense']))
    materials = [items_em094.materials(m) for m in ('qurupeco', 'crimson_qurupeco')]
    tables, texts = gear4u.armors(NAME, materials, specs, R, game=game)
    check_names(R, texts)
    for s in (portdata.tbla(tables), portdata.txta(texts)):
        if sys.argv[1:] == ['show']: print(s.tag, portdata.decode(s.tag, s.bytes()))
        else: print('wrote', portdata.write_section(NAME, s, 'armor'))


if __name__ == '__main__':
    main()
