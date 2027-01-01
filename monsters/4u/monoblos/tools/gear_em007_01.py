"""gear_em007_01.py : Monoblos' armor (4U Mono S: HR, Mono X: G = 2 series pairs, 20 pieces, crafted from Monoblos
materials in 4U) as records appended to GU's loaded tables -> data file sections TBLA / TXTA (gen/*-armor.sec,
tools/portdata.py; module/gear.c). Formats, 4U records and the shared rules: tools/gear4u.py. Weapons:
gear_weapons_em007_01.py. Models: build.py step armor (tools/armor4u2gu.py, the 40 arcs pl_{m,f}_<part>{368..371}).
  gear_em007_01.py          write the sections
  gear_em007_01.py show     print them only
4U data (C, 2026-11-05): the pieces whose 4U create recipes use Monoblos materials, per pair the Blademaster piece IDs
below (Gunner = ID + 1), rarity 5 (S) / 9 (X), models 368 / 369 (S) and 370 / 371 (X) (no GU armor arc has them).
Left out: Monodevil Mail / Vest (White Monoblos materials) and Kirin Horn X / Crest X (Kirin's set, one Scarlet
Stouthorn).
Choices (the rules of Black Gravios' armor, listed for review):
  - Templates: GU Diablos Helm / Cap (738 / 739, HR) for S, Diablos Helm X / Cap X (976 / 977, G) for X: max level,
    limit levels, defense table, sound, look.
  - Skills by GU tree name.
  - Level rows: the templates' (Diablos 9 levels, Diablos X 5), Diablos' own materials swapped for his: Majestic Horn ->
    Scarlet Finehorn (his HR horn), Hyper Diablos Cortex -> Monoblos Cortex (GU has no Hyper Monoblos, as Black
    Gravios' Hyper Gravios Cortex), Diablos Hardhorn -> Scarlet Stouthorn (his G horn).
  - Default dye = 4U's colour index.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MON = os.path.dirname(HERE)                         # monsters/4u/monoblos
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(MON)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
sys.path.insert(0, HERE)
import gear4u, items_em007_01, portdata           # noqa: E402
from gear4u import EXE, RomFS, gu_arc, gmd, text4u   # noqa: E402
NAME = 'monoblos'
# (pair, 4U Blademaster IDs head / body / arms / waist / legs, GU template pair, model pair, level-row swaps)
PAIRS = [('Mono S', [668, 672, 656, 656, 664], (738, 739), (368, 369), {'Majestic Horn': 'Scarlet Finehorn'}),
         ('Mono X', [670, 674, 658, 658, 666], (976, 977), (370, 371),
          {'Hyper Diablos Cortex': 'Monoblos Cortex', 'Diablos Hardhorn': 'Scarlet Stouthorn'})]
TREE_4U_GU = {}
TEMPLATE_WORD = 'Diablos'        # no Diablos material may stay in the level rows (after PAIRS' swaps)
SUBSTITUTES = {}


def armor_specs(R, exe, mats):
    t4 = text4u('eng')
    gst = gmd(gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))['eng\\table\\skillTypeData_eng'])
    gtree = {gst[i]: i // 2 for i in range(0, len(gst), 2)}

    def tree(tree4, name):
        return gtree[TREE_4U_GU.get(name, name)]
    specs = []
    for pair, parts, tpl, model, swap in PAIRS:
        recipes = []
        for (part, _), k in zip(gear4u.PARTS, parts):
            r = [(t4['itemName'][it], c) for it, c in gear4u.armor_recipe_4u(exe, part, k)]
            assert r == [(t4['itemName'][it], c) for it, c in gear4u.armor_recipe_4u(exe, part, k + 1)], (pair, part)
            recipes.append([(SUBSTITUTES.get(n, n), c) for n, c in r])
        specs.append(dict(template=tpl, model=model, parts=parts, tree=tree, recipes=recipes,
                          level_swap=swap, template_word=TEMPLATE_WORD))
    return specs


def main():
    R = RomFS(gear4u.GU_ROMFS)
    exe = open(EXE, 'rb').read()
    mats = items_em007_01.materials(R, exe)
    specs = armor_specs(R, exe, mats)
    tables, texts = gear4u.armors(NAME, [mats], specs, R, exe)
    secs = [portdata.tbla(tables), portdata.txta(texts)]
    if sys.argv[1:] == ['show']:
        for s in secs: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s in secs: print('wrote', portdata.write_section(NAME, s, 'armor'))


if __name__ == '__main__':
    main()
