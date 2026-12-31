"""build.py : rebuild every Qurupeco output from the dumps (game data: the outputs are gitignored, never published).

  python3 monsters/3u/qurupeco/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs (monsters/3u/qurupeco/): romfs/ (his assets package: the monster arc em094_00, his quests),
  gen/qurupeco.bin (his data file, packed from the gen/*.sec sections, tools/portdata.py), tools/em094_00_manifest.json.
Inputs: dump/3u (the 3DS and Wii U versions, notes/3u-formats.md) and the GU RomFS / main of tools/paths.py. One line per
  step on stdout, the step's own output in $BUILD_LOGS/<step>.log (tools/steps.py).
His own class em094 (3U uEm003) is module code (module/), built by module/build.py. Crimson Qurupeco
(monsters/3u/crimson_qurupeco) runs the same class and tools.
"""
import os, sys
MON = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MON, '..', '..', '..', 'tools'))
from steps import py, main

T = os.path.join(MON, 'tools')
NAME = 'qurupeco'

STEPS = [
    ('arc', 'monster arc (model, motions, AI, effects, sounds, data, areas, carves) + manifest + FILE + AATO',
     lambda: [py(os.path.join(T, 'build_em094_arc.py'), NAME)]),
    ('name', 'TXTA monsterName (3U names, 5 languages)', lambda: [py(os.path.join(T, 'name_em094.py'), NAME)]),
    ('items', 'TBLA + TXTA (13 materials and their category) + BUI1 / BUI2 / BUI4',
     lambda: [py(os.path.join(T, 'items_em094.py'), NAME)]),
    ('quest', 'quests 352 / 851 / 952 / 10240 / 10453 / 10587 / 11182 / 11183 + QGAT',
     lambda: [py(os.path.join(T, 'build_em094_quest.py'), NAME)]),
    ('pack', 'gen/*.sec -> gen/qurupeco.bin', lambda: [py('tools/portdata.py', 'pack', NAME)]),
]

if __name__ == '__main__':
    main(NAME, STEPS)
