"""build.py : rebuild the 4U quests package from the dumps (game data: the outputs are gitignored, never published).

  python3 shared/4u/quests/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs: the quests' files under shared/4u/quests/romfs/nativeNX/loc (tools/build_quests4u.py) and the data file
shared/4u/quests/gen/star_knight.bin (tools/gear_star_knight.py), shipped in core. Inputs: dump/4u/romfs (quest00 /
01.arc), the 4U exe, the 4U DLC extdata (tools/extdata4u.py) and the GU RomFS of tools/paths.py. One line per step on
stdout, the step's own output (each quest's placement and rows) in $BUILD_LOGS/<step>.log (tools/steps.py).
"""
import os, sys
PKG = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PKG, '..', '..', '..', 'tools'))
from steps import py, main

STEPS = [
    ('quests', 'the 4U quest batch (allocations.toml [[shared]] quests)',
     lambda: [py(os.path.join(PKG, 'tools', 'build_quests4u.py'))]),
    ('gear', 'TBLA + TXTA + KIRX: the USJ passes and tickets, the Star Knight set and sword (star_knight)',
     lambda: [py(os.path.join(PKG, 'tools', 'gear_star_knight.py'))]),
    ('pack', 'gen/star_knight/*.sec -> gen/star_knight.bin', lambda: [py('tools/portdata.py', 'pack', 'star_knight')]),
]

if __name__ == '__main__':
    main('quests', STEPS)
