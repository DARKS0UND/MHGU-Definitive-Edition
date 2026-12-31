"""hagi_em094.py : the carve files of Qurupeco and Crimson Qurupeco from 3U's tables (manifest fields 46..50 =
enemy\\hagi\\hagi_s0..s4, build_em094_arc.py; format tools/hagi4u.py, 3U's tables tools/items3u.py).

  hagi_em094.py qurupeco|crimson_qurupeco       print them

One carve point, the body with 3 carves, and one shiny drop (C); Low, High and G Rank as s1, s2 and s4, laid out as
GU's Yian Kut-Ku's: the body table first, the shiny drop's at the first `shiny` index byte. Crimson is in no Low Rank
quest and 3U's Low tables for him are placeholders: GU's filler there.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core tools
sys.path.insert(0, HERE)
import hagi4u, items3u, items_em094                 # noqa: E402

FIELD = {0: 47, 1: 48, 2: 50}                       # 3U rank -> manifest field (hagi_s1, s2, s4)


def files(name):
    """{manifest field: data} for fields 46..50"""
    em, _, ranks = items_em094.MONSTERS[name]
    m = items3u.code()
    gu_item, out = items_em094.materials(name, m).gu_item, dict.fromkeys(range(46, 51), hagi4u.filler())
    tables = [[[(n, c, gu_item(k)) for n, c, k in by_rank[items3u.RANKS[r]]] for by_rank in items3u.carves(m, em)]
              for r in ranks]
    out.update((FIELD[r], hagi4u.hagi(t, {hagi4u.KIND_BYTE['shiny']: 1})) for r, t in zip(ranks, tables))
    return out


if __name__ == '__main__':
    hagi4u.show(files(sys.argv[1]))
