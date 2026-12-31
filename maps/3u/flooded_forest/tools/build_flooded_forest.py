"""build_flooded_forest.py : MH3U's Flooded Forest (its map 3) as an alias of GU's Primal Forest (stage 13, folder m39).

  python3 maps/3u/flooded_forest/tools/build_flooded_forest.py [--out DIR]     default: maps/3u/flooded_forest/romfs

tools/map3u.py builds it; here is only what is particular to this map. Notes: ../notes/flooded-forest.md.
"""
import argparse
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import map3u                                         # noqa: E402
import paths                                         # noqa: E402
import routes3u                                      # noqa: E402

CFG = types.SimpleNamespace(                         # areas by the numbers of 3U's files
    name='flooded_forest', m=3, areas=routes3u.DRAWN[3],
    water={0: 0.0, 3: 0.0}, slots={},
    # deep water closed at 3U's own wall for whoever walks; the ledge of 8 has only the edge its monsters stop at
    shore={0: (), 1: (), 3: (), 6: (), 8: (0x40000433,)},
    # the swims from and to 8 are closed; the drop from 7, into its lake in 3U, lands where one comes up from 3
    moved={(0, 8): None, (6, 8): None, (8, 6): None, (7, 8): 3})


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=paths.map_romfs('flooded_forest'))
    map3u.build(CFG, ap.parse_args().out)
