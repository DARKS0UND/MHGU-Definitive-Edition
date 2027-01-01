"""gear_em021_01.py : Emerald Congalala's armor (4U Conga U and Conga Z: HR + G = 2 series pairs, 20 pieces, crafted
from Emerald Congalala materials in 4U) as records appended to GU's loaded tables -> data file sections TBLA / TXTA
(gen/*-armor.sec, tools/portdata.py; module/gear.c). Formats, 4U records and the shared rules: tools/gear4u.py. Weapons:
gear_weapons_em021_01.py. Models: none built: 4U Conga U / Z wear models 181 / 182, which GU already ships (its Conga
GX series 890 / 891 use them, C: allocations.toml emerald_congalala).
  gear_em021_01.py          write the sections
  gear_em021_01.py show     print them only
4U data (C, 2026-12-05: the 4U create recipes holding its materials): Conga U (Blademaster IDs head 212, body 213, arms
208, waist 207, legs 209; Gunner = ID + 1, the same recipes), rarity 5, from its High Rank materials; Conga Z (G rank:
head 564, body 568, arms 552, waist 552, legs 560), rarity 8, from its G materials. Left out: 4U's mixed sets that only
take one of its materials besides other monsters' (arms 822 Najarala, waist 864 / legs 872 ticket sets: not its own
series, as Purple Gypceros'). No GU set is named Conga U / Z (GU has Conga, Conga X, Conga GX).
Choices (the rules of Monoblos' armor, listed for review):
  - Template: GU has no High Rank Congalala set (Conga = Low Rank 718 / 719, Conga X = G 843 / 844, C), so Conga U takes
    GU Gypceros Helm S / Cap S (313 / 314, HR; Purple Gypceros' template, a fanged-beast-free choice: only its level
    rows, defense table and sound reach the piece); Conga Z takes GU Conga Helm X / Cap X (843 / 844, G).
  - Level rows: the template's, the template monster's own materials swapped for its (LEVEL_SWAP, LEVEL_SWAP_G).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MON = os.path.dirname(HERE)                         # monsters/4u/emerald_congalala
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(MON)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
sys.path.insert(0, HERE)
import gear4u, items_em021_01, portdata           # noqa: E402
from gear4u import EXE, RomFS, gu_arc, gmd, text4u   # noqa: E402
NAME = 'emerald_congalala'
LEVEL_SWAP = {'Hyper Gypceros Hide': 'E.Congalala Pelt+'}
LEVEL_SWAP_G = {'Hyper Congalala Pelt+': 'E.Congalala Fur',   # GU has no Hyper Emerald: its G pelt stands in
                'Congalala Hardclaw': 'E.Congalala Hardclaw'}  # (Purple Gypceros' / Monoblos' rule); its own claw
PAIRS = [('Conga U', [212, 213, 208, 207, 209], (313, 314), (181, 182), LEVEL_SWAP, 'Gypceros'),
         ('Conga Z', [564, 568, 552, 552, 560], (843, 844), (181, 182), LEVEL_SWAP_G, 'Congalala')]
TREE_4U_GU = {}
DROPPED_TREES = set()
# Recipe items under another GU name: 4U Killer Beetle (257) = GU Shiny Beetle (392: the same description word for word,
# C); GU has no Rhenoplos: Rhenoplos Bone -> Large Herbivore Bone (Tigerstripe Zamtrios' and Black Diablos' rule)
SUBSTITUTES = {'Killer Beetle': 'Shiny Beetle', 'Rhenoplos Bone': 'Large Herbivore Bone'}


def armor_specs(R, exe, mats):
    t4 = text4u('eng')
    gst = gmd(gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))['eng\\table\\skillTypeData_eng'])
    gtree = {gst[i]: i // 2 for i in range(0, len(gst), 2)}

    def tree(tree4, name):
        if name in DROPPED_TREES: return None
        return gtree[TREE_4U_GU.get(name, name)]
    specs = []
    for pair, parts, tpl, model, swap, word in PAIRS:
        recipes = []
        for (part, _), k in zip(gear4u.PARTS, parts):
            r = [(t4['itemName'][it], c) for it, c in gear4u.armor_recipe_4u(exe, part, k)]
            assert r == [(t4['itemName'][it], c) for it, c in gear4u.armor_recipe_4u(exe, part, k + 1)], (pair, part)
            recipes.append([(SUBSTITUTES.get(n, n), c) for n, c in r])
        specs.append(dict(template=tpl, model=model, parts=parts, tree=tree, recipes=recipes,
                          level_swap=swap, template_word=word))
    return specs


def main():
    R = RomFS(gear4u.GU_ROMFS)
    exe = open(EXE, 'rb').read()
    mats = items_em021_01.materials(R, exe)
    specs = armor_specs(R, exe, mats)
    tables, texts = gear4u.armors(NAME, [mats], specs, R, exe)
    secs = [portdata.tbla(tables), portdata.txta(texts)]
    if sys.argv[1:] == ['show']:
        for s in secs: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s in secs: print('wrote', portdata.write_section(NAME, s, 'armor'))


if __name__ == '__main__':
    main()
