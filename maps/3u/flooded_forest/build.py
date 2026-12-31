"""build.py : rebuild the Flooded Forest map package from the dumps (game data: the outputs are gitignored, never
published).

  python3 maps/3u/flooded_forest/build.py [STEP ...]      default: every step, in order (--list: the steps)

Outputs: maps/3u/flooded_forest/romfs/ (stage folder m39 = MH3U's map 3, without its two under-water areas, on the alias
of GU stage 13, the Primal Forest: area and stage arcs, map_com, area streams; its area maps and whole map; its Harvest
Tours, package.toml [[tour]]) and its own data file maps/3u/flooded_forest/gen/flooded_forest.bin (the board name; the
fish; the ways, walking rounds and resting places of the monsters that come here). Inputs: MH3U's 3DS and Wii U dumps,
dump/3u/m03_unpacked (made when missing) and the GU dumps of tools/paths.py. The installer's Harvest Tours card brings
it (bundles/harvest_tours). Notes: maps/3u/flooded_forest/notes/flooded-forest.md.
One line per step on stdout, the step's own output in $BUILD_LOGS/<step>.log (tools/steps.py).
"""
import os, sys
MAP = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(MAP, '..', '..', '..', 'tools'))
from steps import py, main

STEPS = [
    ('stage', 'stage m39 (alias of 13)',
     lambda: [py(os.path.join(MAP, 'tools', 'build_flooded_forest.py'), flags=('-B',))]),
    ('ui', 'its area maps + whole map (after stage)',
     lambda: [py('tools/mapui3u.py', 'flooded_forest', flags=('-B',))]),
    ('tours', 'Harvest Tours 354 852 10241 10589 11188 (MH3U 01301 01602 11104 11304 11604)',
     lambda: [py('tools/quest3u2gu.py', 'flooded_forest', flags=('-B',))]),
    ('stagename', 'board name "F. Forest" (TXTA)',
     lambda: [py('tools/stage_name_map.py', 'flooded_forest', flags=('-B',))]),
    ('pack', 'gen/*.sec -> gen/flooded_forest.bin', lambda: [py('tools/portdata.py', 'pack', 'flooded_forest')]),
]

if __name__ == '__main__':
    main('flooded_forest', STEPS)
