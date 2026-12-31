"""build.py : rebuild every Crimson Qurupeco output from the dumps (game data: the outputs are gitignored, never
published).

  python3 monsters/3u/crimson_qurupeco/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs (monsters/3u/crimson_qurupeco/): romfs/ (the monster arc em094_01, its quests), gen/crimson_qurupeco.bin (its data
  file), tools/em094_01_manifest.json. Its tools and its class are Qurupeco's (monsters/3u/qurupeco), as in MH3U.
"""
import os, sys
MON = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MON, '..', '..', '..', 'tools'))
from steps import py, main

T = os.path.join(MON, '..', 'qurupeco', 'tools')
NAME = 'crimson_qurupeco'

STEPS = [
    ('arc', 'monster arc (model, motions, AI, effects, sounds, data, areas, carves) + manifest + FILE + AATO',
     lambda: [py(os.path.join(T, 'build_em094_arc.py'), NAME)]),
    ('name', 'TXTA monsterName (3U names, 5 languages)', lambda: [py(os.path.join(T, 'name_em094.py'), NAME)]),
    ('items', 'TBLA + TXTA (6 materials) + BUI2 / BUI4', lambda: [py(os.path.join(T, 'items_em094.py'), NAME)]),
    ('notes', "Hunter's Notes entry 153", lambda: [py(os.path.join(T, 'notes_em094.py'), NAME)]),
    ('quest', 'quests 10588 11187', lambda: [py(os.path.join(T, 'build_em094_quest.py'), NAME)]),
    ('pack', 'gen/*.sec -> gen/crimson_qurupeco.bin', lambda: [py('tools/portdata.py', 'pack', NAME)]),
]

if __name__ == '__main__':
    main(NAME, STEPS)
