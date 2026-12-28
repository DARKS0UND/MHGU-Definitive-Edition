"""build.py : rebuild the MHXX events package from the dumps (game data: the outputs are gitignored, never published).

  python3 shared/mhxx/events/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs: the data file shared/mhxx/events/gen/events.bin (the quests' slots and the text, tools/build_events.py), shipped
in core, and the gear's models and the Guild Card images shared/mhxx/events/romfs/nativeNX/arc/... Inputs: the MHXX
RomFS (tools/paths.py MHXX_ROMFS, version 1.5.1) and the GU RomFS. One line per step on stdout, the step's own output in
$BUILD_LOGS/<step>.log (tools/steps.py).
"""
import os, sys
PKG = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PKG, '..', '..', '..', 'tools'))
from steps import py, main

BUILD = os.path.join(PKG, 'tools', 'build_events.py')
STEPS = [
    ('data', 'EVTQ + TXTD: the quests\' slots, and the text GU left as DUMMY', lambda: [py(BUILD, 'data')]),
    ('models', 'romfs: MHXX\'s gear models and Guild Card images', lambda: [py(BUILD, 'models')]),
    ('pack', 'gen/*.sec -> gen/events.bin', lambda: [py('tools/portdata.py', 'pack', 'events')]),
]

if __name__ == '__main__':
    main('events', STEPS)
