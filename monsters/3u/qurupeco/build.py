"""build.py : rebuild every Qurupeco output from the dumps (game data: the outputs are gitignored, never published).

  python3 monsters/3u/qurupeco/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs (monsters/3u/qurupeco/): romfs/ (his assets package: the monster arc em094_00, his quests),
  gen/qurupeco.bin (his data file, packed from the gen/*.sec sections, tools/portdata.py), tools/em094_00_manifest.json.
  Crimson Qurupeco's gear is in this package too (his weapons are later steps of Qurupeco's).
Inputs: dump/3u (the 3DS and Wii U versions, notes/3u-formats.md) and the GU RomFS / main of tools/paths.py. One line
  per step on stdout, the step's own output in $BUILD_LOGS/<step>.log (tools/steps.py).
His own class em094 (3U uEm003) is module code (module/), built by module/build.py. Crimson Qurupeco
(monsters/3u/crimson_qurupeco) runs the same class and tools.
"""
import os, sys
MON = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MON, '..', '..', '..', 'tools'))
import steps
from steps import DUMP, py, main

T = os.path.join(MON, 'tools')
ROMFS = os.path.join(MON, 'romfs')
NAME = 'qurupeco'
GEAR = os.path.join(DUMP, 'converted', 'qurupeco_gear')     # the model arcs, as the MH4U converters take them
# MH3U model: GU's number, where GU has the same one free or a free one of the same moving parts
ARMOR = {25: 25, 26: 26, 177: 570, 178: 571, 92: 572, 93: 573, 157: 567, 158: 569}
# GU helm whose XFS a helm takes: 321 shows the whole face and no hair (the men's helms and the women's hat cover all of
# it). For the women's headbands and jester cap, of GU's 329 patterns those that let the least hair through the helm
# and leave no bald spot over the 30 hairstyles, then picked on renders
XFS_FROM = {**{n: 321 for n in ARMOR.values()}, **{('f', n): 36 for n in (25, 26, 570, 571)}, ('f', 573): 39,
            ('f', 569): 39}
WEAPONS = {1: {7: 63, 43: 64}, 2: {14: 70, 28: 71, 7: 7, 45: 45}, 4: {2: 2, 23: 27}, 8: {18: 18, 21: 46},
           9: {7: 7, 12: 61}, 10: {6: 46, 31: 47}, 12: {13: 58, 30: 59}}
PREFIX = {1: 'one', 2: 'ham', 4: 'hbg', 8: 'axe', 9: 'gun', 10: 'bow', 12: 'hue'}



def gear_sources():
    """MH3U's armor and weapon arcs (3DS models, Wii U textures); a weapon converts under MH3U's number"""
    return [py('tools/gear3u.py', 'armor', GEAR, *['%d:%d' % x for x in ARMOR.items()])] + \
        [py('tools/gear3u.py', 'weapon', GEAR, nn, *models) for nn, models in WEAPONS.items()]


def weapons():
    """the oil shell of his two swords, one tomahawk: the axe head alone, from the height GU's own (001/002) has"""
    for nn, models in WEAPONS.items():
        for model, gu in models.items():
            yield steps.weapon(ROMFS, nn, '%s%03d' % (PREFIX[nn], model), '%03d' % gu, '--model', gu, '--alpha-test-4u',
                               '--anim-4u', '--shield-bone0', '--hd-game', '3u',
                               *(('--oil-from', 36) if nn == 1 else ()), src=GEAR)


def sounds():
    return [py('tools/gear3u.py', 'sound', nn, model, gu,
               os.path.join(ROMFS, 'nativeNX', 'arc', 'weapon', 'w%02d' % nn, 'snd', '%03d.arc' % gu))
            for nn, models in WEAPONS.items() for model, gu in models.items()]


STEPS = [
    ('arc', 'monster arc (model, motions, AI, effects, sounds, data, areas, carves) + manifest + FILE + AATO',
     lambda: [py(os.path.join(T, 'build_em094_arc.py'), NAME)]),
    ('name', 'TXTA monsterName (3U names, 5 languages)', lambda: [py(os.path.join(T, 'name_em094.py'), NAME)]),
    ('items', 'TBLA + TXTA (13 materials and their category) + BUI1 / BUI2 / BUI4',
     lambda: [py(os.path.join(T, 'items_em094.py'), NAME)]),
    ('gearsrc', "MH3U's gear model arcs, both monsters', in dump/converted/qurupeco_gear", gear_sources),
    ('armor', 'armor model arcs', lambda: steps.armor(ROMFS, ARMOR.values(), '--opaque-tint', '--alpha-test-4u',
                                                      pad=True, xfs_from=XFS_FROM, src=GEAR)),
    ('weapons', 'weapon model arcs', weapons),
    ('sounds', 'weapon sound arcs', sounds),
    ('gear', 'armor records (5 series pairs)', lambda: [py(os.path.join(T, 'gear_em094.py'))]),
    ('gearw', 'weapon table records (11 lines, 45 weapons)', lambda: [py(os.path.join(T, 'gear_weapons_em094.py'))]),
    ('notes', "Hunter's Notes entry 152", lambda: [py(os.path.join(T, 'notes_em094.py'), NAME)]),
    ('quest', 'quests 352 / 353 / 851 / 952 / 10240 / 10453 / 10587 / 11182 .. 11185 + QGAT',
     lambda: [py(os.path.join(T, 'build_em094_quest.py'), NAME)]),
    ('pack', 'gen/*.sec -> gen/qurupeco.bin', lambda: [py('tools/portdata.py', 'pack', NAME)]),
]

if __name__ == '__main__':
    main(NAME, STEPS)
