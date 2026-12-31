"""build.py : rebuild the Sandy Plains map package from the dumps (game data: the outputs are gitignored, never
published).

  python3 maps/3u/sandy_plains/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs: maps/3u/sandy_plains/romfs/ (stage folder m38 = MH3U's map 2 on the alias of GU stage 5, the Dunes: area and
stage arcs, map_com, area streams; its area maps and whole map; its Harvest Tours, package.toml [[tour]]) and its own
data file maps/3u/sandy_plains/gen/sandy_plains.bin (the board name; the fish; the ways, walking rounds and resting
places of the monsters that come here). Inputs: MH3U's 3DS and Wii U dumps, dump/3u/m02_unpacked (made when missing) and
the GU dumps of tools/paths.py. The installer's Harvest Tours card brings it (bundles/harvest_tours). Notes:
maps/3u/sandy_plains/notes/sandy-plains.md.
One line per step on stdout, the step's own output in $BUILD_LOGS/<step>.log (tools/steps.py).
"""
import os, sys
MAP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MAP, '..', '..', '..', 'tools'))
from steps import py, main

STEPS = [
    ('stage', 'stage m38 (alias of 5)',
     lambda: [py(os.path.join(MAP, 'tools', 'build_sandy_plains.py'), flags=('-B',))]),
    ('ui', 'its area maps + whole map (after stage)', lambda: [py('tools/mapui3u.py', 'sandy_plains', flags=('-B',))]),
    ('tours', 'Harvest Tours 240 754 10133 10454 11186 (MH3U 01201 01601 11103 11303 11603)',
     lambda: [py('tools/quest3u2gu.py', 'sandy_plains', flags=('-B',))]),
    ('stagename', 'board name "S. Plains" (TXTA)',
     lambda: [py('tools/stage_name_map.py', 'sandy_plains', flags=('-B',))]),
    ('pack', 'gen/*.sec -> gen/sandy_plains.bin', lambda: [py('tools/portdata.py', 'pack', 'sandy_plains')]),
]

if __name__ == '__main__':
    main('sandy_plains', STEPS)
