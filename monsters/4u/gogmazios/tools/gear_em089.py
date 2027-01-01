"""gear_em089.py : Gogma armor (+ the Arcana skill and jewels) as records appended to GU's loaded tables -> data file
sections TBLA / TXTA / SKIL (gen/*-armor.sec, tools/portdata.py; module/gear.c). See notes/content-plan.md "Armor and
weapons" / "Skills". Formats, 4U records and rules: tools/gear4u.py.

  gear_em089.py          write the sections
  gear_em089.py show     print them only

Choices (notes/content-plan.md):
  - IDs: series 1287 (Blademaster) / 1288 (Gunner) = the v1.0 table count; module/gear.c appends only when the loaded
    count is that number (v1.4 item count = v1.0's, 2991).
  - Template: GU Akantor Mask X / Fangs X (series 1054 / 1055, rarity 10, the X tier 4U Gogma belongs to: 4U def
    110 = 4U Akantor Mask X 110, Kaiser Crown X 109): max level, limit levels, defense table, colours, sound, look.
  - Defense: 4U def x mean GU/4U ratio of the Elder X sets present in both games (Blademaster: Kaiser Crown X
    128/109, Akantor Mask X 134/110, Ukanlos Mask X 136/106, Kushala Glare X 132/109 -> 1.222; Gunner: Kaiser Mask X
    76/63, Akantor Fangs X 80/64, Ukanlos Fangs X 81/60, Kushala Snarl X 79/63 -> 1.265): 110 -> 134, 64 -> 81
    (issue #50; Ukanlos / Kushala and the Gunner's Akantor were missing, 132 / 77 before).
  - Model: 4U's own numbers, 352 Blademaster / 353 Gunner (4U armor record +0 male / +2 female model = 0x160 /
    0x161). GU keeps 4U model numbers and 352 / 353 are unused gaps in its file list; the arcs come from
    tools/armor4u2gu.py (romfs/nativeNX/arc/player/com/{m,f}/{352,353}/<part>.arc).
  - Cosmicite Ore (4U rarity 8, top regular G ore, no GU item) -> Meldspar Ore (GU's top regular G ore, rarity 8).
  - Levels: the template's level rows (spheres); Akantor materials -> Gogmazios ones (crystal -> Dragonsphire).
  - Arcana (+10 = Enlightened Blade = Awaken + Element Atk Up + Status Atk Up): tools/gear4u.py own_skills, with the
    FreeElemnt tree (+10 = Awaken) for every port.
  - Arcane Jwl 1 / 2 / 3, True Arcane Jwl 3: 4U's decoration records in the DUMMY decorations 2889.. (items_em089),
    recipes = DECO_RECIPES (port choice, see there).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MON = os.path.dirname(HERE)                         # monsters/4u/gogmazios
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(MON)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
sys.path.insert(0, HERE)
import gear4u, portdata
import items_em089
from gear4u import EXE, RomFS, gu_arc

SERIES_FIRST = 1287
GU_TREES = {'Expert': 70, 'Artillery': 90, 'Avarice': 199, 'Sharpener': 34, 'Dead Eye': 66, 'Normal Up': 48,
            'Normal S+': 52, 'Reload Spd': 45}
ARMOR = dict(
    name='gogmazios', materials=[items_em089.MATERIALS],
    template=(1054, 1055),               # GU Akantor Mask X / Fangs X
    model=(352, 353),                    # 4U Gogma Blademaster / Gunner models
    parts=[550, 554, 538, 538, 546],     # 4U Blademaster IDs: head, body, arms, waist, legs
    defense={110: 134, 64: 81},          # 4U defense -> GU (module docstring)
    tree=lambda tree4, name: GU_TREES[name],
    # 4U armor recipes (create table, notes/content-plan.md appendix): (item name, count) per part
    recipes=[[('Gogmazios Gasher', 2), ('Gogmazios Battlement', 4), ('Gogmazios Fortress', 2), ('Purecrystal', 2)],
             [('Gogmazios Battlement', 3), ('Wartorn Dragonsphire', 1), ('Heavy Drakesbone Oil', 5), ('Allfire Stone', 3)],
             [('Gogmazios Offenders', 5), ('Gogmazios Fiberwing', 2), ('Gogmazios Fortress', 5), ('Meldspar Ore', 3)],
             [('Gogmazios Fiberwing', 2), ('Gogmazios Fortress', 5), ('Seregios Dissenter', 1), ('Gogmazios Briartail', 1)],
             [('Gogmazios Fortress', 5), ('Gogmazios Battlement', 4), ('Gogmazios Offenders', 5), ('Lrg ElderDragon Bone', 6)]],
    level_swap={'Great Wyvern Crystal': 'Wartorn Dragonsphire'},   # template level-row materials -> Gogmazios
    template_word='Akantor')             # default dye = 4U Gogma's 0x29 (user 2026-10-21; was Akantor X's 0x0a)
# Arcane jewels (gear4u.jewels). 4U has NO recipe for them: they are among the 93 decorations absent from 4U's recipe
# table (0xf553e0, 229 x 24 B) and come from weighted reward lists (0xf61198.., Blademaster / Gunner; the source
# of those lists is not traced). GU crafts every decoration, so PORT CHOICE: recipes in GU's G-rank pattern (Bloodrun
# Jewel for sizes 1-2, Lazurite Jewel for size 3, + Gogmazios materials).
DECO_RECIPES = {1838: [('Bloodrun Jewel', 1), ('Gogmazios Battlement', 1), ('Heavy Drakesbone Oil', 1)],
                1839: [('Bloodrun Jewel', 1), ('Gogmazios Fortress', 1), ('Gogmazios Fiberwing', 1)],
                1840: [('Lazurite Jewel', 1), ('Gogmazios Gasher', 1), ('Gogmazios Offenders', 2)],
                1841: [('Lazurite Jewel', 1), ('Wartorn Dragonsphire', 1), ('Gogmazios Briartail', 1)]}


def main():
    R = RomFS(gear4u.GU_ROMFS)
    exe = open(EXE, 'rb').read()
    res = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    names = gear4u.gu_item_names(R, ARMOR['materials'])
    tables, texts = gear4u.armor(ARMOR, R, exe)       # TBLA / TXTA entries (tools/portdata.py)
    assert tables[0]['base'] == SERIES_FIRST

    t, x, skil = gear4u.own_skills(res)               # Arcana and FreeElemnt, for every port
    tables += t
    texts += x
    tables += gear4u.jewels('gogmazios', items_em089.DECOS, DECO_RECIPES, names, R, exe)

    secs = [portdata.tbla(tables), portdata.txta(texts), skil]
    if sys.argv[1:] == ['show']:
        for s in secs: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s in secs: print('wrote', portdata.write_section('gogmazios', s, 'armor'))


if __name__ == '__main__':
    main()
