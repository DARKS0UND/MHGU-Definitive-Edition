"""build_sandy_plains.py : MH3U's Sandy Plains (its map 2) as an alias of GU's Dunes (stage 5 -> folder m38).

  python3 maps/3u/sandy_plains/tools/build_sandy_plains.py [--out DIR]     default: maps/3u/sandy_plains/romfs

tools/map3u.py builds it; here is only what is particular to this map. Notes: ../notes/sandy-plains.md.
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

CFG = types.SimpleNamespace(
    name='sandy_plains', m=2, areas=routes3u.DRAWN[2],
    ledges={9: {0x40000001}},      # the rock steps of the water cave (3U's file area 9), its only way up to area 11
    water={9: 0.0},                # its pool, where one fishes: the height of the water's surface in 3U's collision
    slots={7: 3})                  # GU's code keeps breakables 1 and 2 of area 7 for the Dunes' caving floor (0x512b20)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=paths.map_romfs('sandy_plains'))
    map3u.build(CFG, ap.parse_args().out)
