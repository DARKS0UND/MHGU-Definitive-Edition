"""gear_em013_06.py : G-rank Crimson Fatalis' armor (4U Wroth, 1 series pair, 10 pieces, crafted from its materials in
4U) as records appended to GU's loaded tables -> data file sections TBLA / TXTA (gen/*-armor.sec, tools/portdata.py;
module/gear.c). Formats, 4U records and the shared rules: tools/gear4u.py. Weapons: gear_weapons_em013_06.py. Models:
build.py step armor (tools/armor4u2gu.py, Wroth's 20 arcs pl_{m,f}_<part>{410,411}).
  gear_em013_06.py          write the sections
  gear_em013_06.py show     print them only
4U data (C, 2026-11-22): the pieces whose 4U create recipes use its materials: Wroth (Blademaster piece IDs below,
Gunner = ID + 1, rarity 10, models 410 / 411, no GU armor arc has them) and GX Fatalis Crimson. GX is NOT ported: GU
already ships it as its own (series 1076 / 1077, models 505 / 506, Capcom's conversion: Arcana -> Elemental, crafted
with GU's EX C.Fatalis Ticket); a first port of it duplicated GU's set and was dropped (the maintainer, 2026-11-22;
notes/plan.md 12).
Choices (the earlier ports' rules, listed for review):
  - Template: GU Fatalis Crimson (1074 / 1075, G rank, the same species): max level, limit levels, defense table,
    sound, look.
  - Skills by GU tree name (Wroth's 4U trees all have GU trees of the same name).
  - Level rows: the template's, unchanged: its monster materials are GU's Crimson Fatalis ones = its own (C:
    items_em013_06.RENAMED), so nothing is swapped (TEMPLATE_WORD None, as Shrouded Nerscylla's).
  - Recipe items: its renamed materials (items_em013_06.RENAMED) by GU's names; B.Gravios Pallium = Black Gravios'
    own (OTHER_PORTS: the mod ships as one since 4.0.0; a Gravios Pallium stand-in before); the items neither GU nor
    a port has -> SUBSTITUTES (the maintainer, 2026-11-22: GU stand-ins of the same rarity tier).
  - Default dye = 4U's colour index.
"""
import importlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MON = os.path.dirname(HERE)                         # monsters/4u/g_crimson_fatalis
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(MON)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
sys.path.insert(0, HERE)
import gear4u, items_em013_06, paths, portdata    # noqa: E402
from gear4u import EXE, RomFS, gu_arc, gmd, text4u   # noqa: E402
NAME = 'g_crimson_fatalis'
# (pair, 4U Blademaster IDs head / body / arms / waist / legs, GU template pair, model pair)
PAIRS = [('Wroth', [698, 702, 686, 686, 694], (1074, 1075), (410, 411))]
TEMPLATE_WORD = None                     # the templates' materials are its own (see above)
SUBSTITUTES = {'Earth Dragonsphire': 'Heavenly Dragonsphire',   # Dah'ren Mohran's (not in GU)
               'Skyblade Drgnsphire': 'Azure Dragonsphire'}
OTHER_PORTS = (('black_gravios', 'items_em005_01'),)          # B.Gravios Pallium


def other_materials(R, exe):
    """the OTHER_PORTS' Materials (their items tools, by path; Red Khezu's)"""
    out = []
    for pkg, mod in OTHER_PORTS:
        sys.path.append(os.path.join(paths.monster(pkg), 'tools'))
        out.append(importlib.import_module(mod).materials(R, exe))
    return out


def armor_specs(R, exe):
    t4 = text4u('eng')
    lres = gu_arc(R.read('/nativeNX/eng/arc/resident_eng.arc'))
    gst = gmd(lres['eng\\table\\skillTypeData_eng'])
    gtree = {gst[i]: i // 2 for i in range(0, len(gst), 2)}
    gi = gmd(lres['eng\\table\\itemData_eng'])
    renamed = {t4['itemName'][k]: gi[2 * g] for k, g in items_em013_06.RENAMED.items()}
    specs = []
    for pair, parts, tpl, model in PAIRS:
        recipes = []
        for (part, _), k in zip(gear4u.PARTS, parts):
            r = [(t4['itemName'][it], c) for it, c in gear4u.armor_recipe_4u(exe, part, k)]
            assert r == [(t4['itemName'][it], c) for it, c in gear4u.armor_recipe_4u(exe, part, k + 1)], (pair, part)
            recipes.append([(SUBSTITUTES.get(n, renamed.get(n, n)), c) for n, c in r])
        specs.append(dict(template=tpl, model=model, parts=parts, tree=lambda tree4, name: gtree[name], recipes=recipes,
                          level_swap={},
                          template_word=TEMPLATE_WORD))
    return specs


def main():
    R = RomFS(gear4u.GU_ROMFS)
    exe = open(EXE, 'rb').read()
    mats = items_em013_06.materials(R)
    specs = armor_specs(R, exe)
    tables, texts = gear4u.armors(NAME, [mats] + other_materials(R, exe), specs, R, exe)
    secs = [portdata.tbla(tables), portdata.txta(texts)]
    if sys.argv[1:] == ['show']:
        for s in secs: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s in secs: print('wrote', portdata.write_section(NAME, s, 'armor'))


if __name__ == '__main__':
    main()
