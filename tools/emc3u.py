"""emc3u.py : an MH3U monster's AI scripts (em_cmd00, EMC 0x20110601) in the form of 4U's, which GU runs too. Addresses
are the 3DS version's.

  emc3u.py EM             the groups' script counts and the state tests that have no GU twin
  emc3u.py selftest       the monsters both games have: converted scripts against GU's own

3U's interpreter (0x847c5c) knows 113 instructions (lengths at 0xb11325), GU's 167 (tools/emc.py). Both games mean the
same by a number, with these differences (C: the handlers, and 1,099 scripts of 18 monsters that GU kept):
  * LONGER instructions have a first argument more in GU, the slot of the target they ask about: 0, the main one.
    0x67 has lost its argument.
  * 0x6a (is the quest rank below the CASE value): G rank is 3 in 3U and 5 in GU. High is 2 and 3, so 2 stays.
  * 0x4b (the target's state): kind 0x0d is GU's 0x12. GU answers no to the kinds under 7: 0 = in water, 1..5 = one
    blight each. Kind 0x0c = a lowered resistance (hunter status 0x3007c00, built at 3U 0x8fa48c; 0xc00 in GU's word,
    0x29edf4) is another test in GU: the port replaces it (STATE).
  * 0x2a (which map): GU's own tables name 3U's maps by MAPS. Under a map whose areas GU numbers anew (the Deserted
    Island, routes3u.ISLAND), the areas 0x07 and 0x56 ask about change with it.
Then the scripts are 4U's: what GU lacks of those (0x03 area moves, 0x36 / 0x4d patrols, 0x46 em number) goes through
the 4U ports' tools (emc.em_only, ai4u).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emc, emdata3u, paths                         # noqa: E402

LENS, COUNT = 0xB11325, 0x9D
LONGER = {0x01, 0x0B, 0x11, 0x16, 0x1B, 0x1D, 0x2E, 0x33, 0x4B, 0x57, 0x58, 0x6C, 0x6D, 0x70}
IF, CASE, ELSE, END = 0, 1, 2, 0xFF                 # the second byte of a block instruction
MAPS = {1: 0xF5, 2: 0xF4, 3: 0xF3, 5: 0xF1, 12: 4}  # 3U's map -> its number in GU's tables; 0xf1.. = not in GU


def groups(em):
    """[[script bytes] per group] of a 3U monster, as in its file"""
    return emc.parse(emdata3u.load(em)['em_cmd00'][1])[1]


def lens():
    with open(os.path.join(paths.DUMP_3DS, 'exefs', 'mem.bin'), 'rb') as f:
        f.seek(LENS - emdata3u.CODE)
        return f.read(COUNT)


def convert(script, table, maps, state, areas={}):
    """one script in GU's form; maps = {3U map: GU map}, state = the instruction that stands in for 0x4b kind 0x0c,
    areas = {3U map: {its area: GU's area}}"""
    out, swapped = [], []                           # swapped: per open 0x4b block, whether the port replaces it
    on = []                                         # per open 0x2a block, the map of its case
    for t in emc.tokens(script, table):
        op, sub = t[0], t[1] if len(t) > 1 else None
        block = op < len(table) and table[op] >= 0x80
        if op == 0x4B:
            if sub == IF: swapped.append(t[2] == 0x0C)
            now = swapped[-1]
            if sub == END: swapped.pop()
            if now:
                out.append(state + bytes([state[0], CASE, 1]) if sub == IF else bytes([state[0]]) + t[1:])
                continue
            if sub == IF and t[2] == 0x0D: t = t[:2] + b'\x12' + t[3:]
        if op in LONGER and not block: t = bytes([op, 0]) + t[1:]
        elif op in LONGER and sub == IF: t = t[:2] + b'\0' + t[2:]
        elif op == 0x67 and sub == IF: t = t[:2]
        elif op == 0x6A and t[1:] == bytes([CASE, 3]): t = bytes([op, CASE, 5])
        elif op == 0x2A and block:
            if sub == IF: on.append(None)
            elif sub == END: on.pop()
            else: on[-1] = t[2] if sub == CASE else None
            if sub == CASE: t = bytes([op, CASE, maps[t[2]]])
        elif op in (0x07, 0x56) and sub == CASE and on and on[-1] in areas:
            t = bytes([op, CASE, areas[on[-1]][t[2]]])
        out.append(t)
    return b''.join(out)


def selftest():
    """converted scripts against the ones GU has at the same place, for the monsters both games have"""
    import arcpack
    with open(paths.GU_MAIN, 'rb') as f:
        gu_lens = f.read()[emc.LEN_TABLE:emc.LEN_TABLE + emc.LEN_COUNT]
    table = lens()
    maps = {m: m for m in range(256)} | MAPS
    kept = equal = 0
    for em, gu in sorted(emdata3u.SHARED.items()):
        with open(os.path.join(paths.GU_ROMFS, 'nativeNX', 'arc', 'enemy', 'em%s_00.arc' % gu), 'rb') as f:
            theirs = emc.parse(next(d for _, t, d in arcpack.read(f.read())[1] if t == 0x3AABBA02))[1]
        same = []
        for ours, those in zip(groups(em), theirs):
            for a, b in zip(ours, those):
                if not a or not b: continue
                a, b = emc.tokens(convert(a, table, maps, b'\x6f\0\xff'), gu_lens), emc.tokens(b, gu_lens)
                if [t[0] for t in a] == [t[0] for t in b]: same.append(a == b)
        print('em%03d -> em%s: %d scripts with the same instructions, %d equal' % (em, gu, len(same), sum(same)))
        kept, equal = kept + len(same), equal + sum(same)
    print('%d of %d equal; the others hold numbers GU changed (actions, script calls, chances)' % (equal, kept))


if __name__ == '__main__':
    if sys.argv[1] == 'selftest':
        selftest()
    else:
        table = lens()
        for g, scripts in enumerate(groups(int(sys.argv[1]))):
            print('group %d: %d scripts' % (g, len(scripts)))
            for i, s in enumerate(scripts):
                kinds = {t[2] for t in emc.tokens(s, table) if t[:2] == b'\x4b\0'} & {1, 2, 3, 4, 5, 6, 12}
                if kinds: print('  script %d asks for the state %s' % (i, sorted(kinds)))
