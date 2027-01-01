"""gear_em009_01.py : Purple Gypceros' armor (4U Gypceros U and Gypceros Z: HR + G = 2 series pairs, 20 pieces, crafted from
Purple Gypceros materials in 4U) as records appended to GU's loaded tables -> data file sections TBLA / TXTA
(gen/*-armor.sec, tools/portdata.py; module/gear.c). Formats, 4U records and the shared rules: tools/gear4u.py. Weapons:
gear_weapons_em009_01.py. Models: build.py step armor (tools/armor4u2gu.py --opaque-tint, the 40 arcs
pl_{m,f}_<part>{145,146,414,415}).
  gear_em009_01.py          write the sections
  gear_em009_01.py show     print them only
4U data (C, 2026-11-29): Gypceros U, the pieces whose 4U create recipes use his High Rank materials
(Blademaster IDs head 202, body 203, arms 198, waist 197, legs 199; Gunner = ID + 1, the same recipes), rarity 6, models
145 / 146; Gypceros Z (G rank: head 556, body 560, arms 544, waist 544, legs 552), rarity 8, models 414 / 415, from his G
materials. No GU armor arc or series has these models, and no GU set is named Gypceros U / Z (GU has Gypceros, S, R, X,
XR). Every piece's dye is 41 (one per series, as GU's).
Choices (the rules of Monoblos' armor, listed for review):
  - Template: GU Gypceros Helm S / Cap S (313 / 314, HR) for Gypceros U, GU Gypceros Helm X / Cap X (815 / 816, G) for
    Gypceros Z: max level, limit levels, defense table, sound, look.
  - Skills: every tree (Expert, Stun, Wind Res, Handicraft, Stam Recov) has its GU name.
  - Level rows: the template's, Gypceros' own materials swapped for his (LEVEL_SWAP, LEVEL_SWAP_G; GU has no Hyper
    Purple Gypceros: his High / G hide stand in, Monoblos' rule).
  - Recipes: every item is a GU item (C: no substitute needed).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MON = os.path.dirname(HERE)                         # monsters/4u/purple_gypceros
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(MON)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
sys.path.insert(0, HERE)
import gear4u, items_em009_01, portdata           # noqa: E402
from gear4u import EXE, RomFS, gu_arc, gmd, text4u   # noqa: E402
NAME = 'purple_gypceros'
LEVEL_SWAP = {'Hyper Gypceros Hide': 'Rubbery Purple Hide'}
LEVEL_SWAP_G = {'Hyper Gypceros Piel': 'Rubbery Purple Hide+'}
PAIRS = [('Gypceros U', [202, 203, 198, 197, 199], (313, 314), (145, 146), LEVEL_SWAP),
         ('Gypceros Z', [556, 560, 544, 544, 552], (815, 816), (414, 415), LEVEL_SWAP_G)]
TREE_4U_GU = {}
DROPPED_TREES = set()
TEMPLATE_WORD = '\0'
SUBSTITUTES = {}


def armor_specs(R, exe, mats):
    t4 = text4u('eng')
    gst = gmd(gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))['eng\\table\\skillTypeData_eng'])
    gtree = {gst[i]: i // 2 for i in range(0, len(gst), 2)}

    def tree(tree4, name):
        if name in DROPPED_TREES: return None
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
    mats = items_em009_01.materials(R, exe)
    specs = armor_specs(R, exe, mats)
    tables, texts = gear4u.armors(NAME, [mats], specs, R, exe)
    secs = [portdata.tbla(tables), portdata.txta(texts)]
    if sys.argv[1:] == ['show']:
        for s in secs: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s in secs: print('wrote', portdata.write_section(NAME, s, 'armor'))


if __name__ == '__main__':
    main()
