"""build_em094_quest.py : Qurupeco's and Crimson Qurupeco's MH3U quests for GU, by tools/quest3u2gu.py.

  build_em094_quest.py qurupeco|crimson_qurupeco

Stat rows: in 3U each of his one-target hunts has the usual rows of its star, so in GU he takes those of a GU hunt of
the star the quest goes to (QUESTS 'rows'). Placement: notes/quests.md.
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))), 'tools'))
sys.path.insert(0, HERE)
import alloc, items_em094, paths, portdata, quest3u2gu, quest_gates     # noqa: E402

RAISED = {(4, 8): 89}                               # the top of a mound GU has at 3U's start point of that area
# id = GU quest, tpl = its template, rows = {3U em: (GU quest, boss slot) whose stat rows it takes}, starts = the same
# for where it starts: 11805's Land Arena is not GU's Arena, and MH3U's points lie under GU's stands there
QUESTS = {
    'qurupeco': {
        '01303': dict(id=352, tpl=333, rows={3: (333, 0), 12: (327, 2), 1: (334, 2)}),
        '01614': dict(id=851, tpl=838, rows={3: (936, 0), 7: (622, 4), 1: (801, 2)}),
        '01906': dict(id=952, tpl=936, rows={64: (936, 0), 7: (622, 4), 3: (921, 3)}),
        '11105': dict(id=10240, tpl=10222, rows={3: (10222, 0), 1: (10201, 2), 42: (10217, 2)}),
        '11305': dict(id=10453, tpl=10429, rows={3: (10409, 0), 1: (10403, 2), 42: (10430, 3), 59: (10403, 2)}),
        '11309': dict(id=10587, tpl=10532, rows={1: (10532, 0), 7: (10524, 3), 3: (10507, 3)}),
        '11640': dict(id=11182, tpl=11235, rows={3: (11232, 1), 7: (11210, 4), 41: (11203, 4), 71: (11307, 4)}),
        '11616': dict(id=11183, tpl=11235, rows={62: (11235, 0), 41: (11203, 4), 3: (11203, 4)}),
        '01302': dict(id=353, tpl=333, rows={3: (333, 0), 12: (327, 2)}),
        '11611': dict(id=11184, tpl=11107, rows={3: (11107, 0), 7: (11107, 3)}),
        '20315': dict(id=11185, tpl=11235, rows={3: (11235, 0), 71: (11307, 4)}),
    },
    'crimson_qurupeco': {
        '20202': dict(id=10588, tpl=10542, rows={3: (10542, 0), 51: (10542, 0)}),
        '11805': dict(id=11187, tpl=11365, rows={3: (11348, 1), 51: (11348, 1)}, starts={3: (639, 0), 51: (639, 1)}),
        '01605': dict(id=755, tpl=709, rows={51: (709, 0), 7: (622, 4), 46: (701, 2)}),
        '11306': dict(id=10455, tpl=10415, rows={51: (10415, 0), 7: (10415, 4), 62: (10403, 2)}),
        '11612': dict(id=11189, tpl=11107, rows={51: (11107, 0), 46: (11117, 2), 62: (11117, 2)}),
        '11732': dict(id=11190, tpl=11235, rows={51: (11232, 1), 72: (11203, 4)}),
    },
}
SETS = 41                           # setEmMain numbers b_mSSemNNN_VV: 41 + 2 * quest, + 1 for a second one of a species
                                    # (names no quest of GU's has: the builder stops at one)


def call_section(held):
    """CA3U from build()'s areas of the monsters held back for his call (module/em094_song.c may_come)"""
    s = portdata.Section('CA3U')
    s.u32(len(held))
    for quest, areas in sorted(held.items()): s.raw(struct.pack('<I4H', quest, *areas, *[0] * (4 - len(areas))))
    return s


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in QUESTS: sys.exit(__doc__.strip())
    name = sys.argv[1]
    mat, order = items_em094.materials(name), [no for d in QUESTS.values() for no in d]
    gates, held = quest3u2gu.build(
        alloc.monster(name), paths.monster(name),
        {no: dict(spec, set=SETS + 2 * order.index(no)) for no, spec in QUESTS[name].items()},
        {k: mat.gu_item(k) for k in [*mat.other, *dict(mat.items)]}, RAISED)
    if gates: print('wrote', portdata.write_section(name, quest_gates.section(gates), 'quest'))
    print('wrote', portdata.write_section(name, call_section(held), 'quest'))


if __name__ == '__main__':
    main()
