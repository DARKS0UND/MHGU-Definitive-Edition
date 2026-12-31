"""build_volcano.py : MH3U's Volcano (its map 5) as an alias of GU's Volcanic Hollow (stage 12 -> folder m40).

  python3 maps/3u/volcano/tools/build_volcano.py [--out DIR]     default: maps/3u/volcano/romfs

tools/map3u.py builds it; here is only what is particular to this map. Notes: ../notes/volcano.md.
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
    name='volcano', m=5, areas=routes3u.DRAWN[5],
    water={6: 0.0},                # its pool, where one fishes: the height of the water's surface in 3U's collision
    slots={}, shore={}, moved={})  # no deep water


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=paths.map_romfs('volcano'))
    map3u.build(CFG, ap.parse_args().out)
