"""ai_em094.py EM : the AI table of Qurupeco (3) or Crimson Qurupeco (51), from 3U's em_cmd00. Prints its groups.

tools/emc3u.py turns every script into GU's form. What is left to do is what GU's engine does in another way:
  * AREA MOVES. 3U's scripts pick the next area and fly there themselves (g0 s5, g1 s55). GU's engine does both and asks
    the monster for a script per part of the way, by kind (area_act_tbl, section AATO). So g0 s0 and s5 become what
    Capcom made of them for GU's Barioth and Rathian, whose 3U scripts are the same there, and his own pieces of the way
    follow group 1 as kinds: 7 up into the air, 9 on to the next area, 8 the landing, and so on (`kinds`). Rathian's and
    Nargacuga's kinds are cut out of their 3U scripts at the same places.
    One script leaves by itself in a fight (g1 s57, after a minute in the area): it ends his stay instead (LEAVE).
  * PATROLS. 0x36 / 0x4d (walk route n) are GU's 0x96 / 0x97, Capcom's own change; the routes are section PT4U.
  * RIDING. A monster with a hunter on its back runs group 13 (0x8282c), which 3U does not have. Capcom gave Barioth two
    bucking moves and his roar there. Qurupeco bucks with two of his own motions (em094_act.c 1/110, 1/111); only
    Crimson roars.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ai4u, emc, emc3u, paths, routes3u            # noqa: E402

CRIMSON = 51
MAPS = emc3u.MAPS | {1: 6}
SPAT_ON = b'\x6f\0\x0c'         # his own question 12 (em094_song.c qp_cond): have his target's resistances been lowered
LEAVE = bytes.fromhex('6f000d6f026fff')     # .. 13: his stay in the area is over
CALL, PREY = 0x14, bytes((0, 1, 4))     # run a script of group 1; action 1/4, he eats a fish


def h(text):
    return bytes.fromhex(text.replace(' ', ''))


LAND, WALK_TO, FLY_UP = h('14 14'), h('14 15'), h('14 4c')     # g1 s20, s21, s76: 3U's own
KINDS = {
    0: LAND + h('0a00 0a0101 0000ff 0a02 00010a 0aff ff'),      # waits: looks around, unless he knows of a hunter
    1: LAND + WALK_TO + h('ff'),                                # limping, he walks before he takes off (3U g0 s5)
    2: LAND + WALK_TO + h('6b 000106 ff'),                      # to bed (3U g0 s4)
    7: h('0c00 0c0100 000301 0c0103 000402 0c02 0cff 000306 ff'),       # g1 s55 in two: up ..
    9: h('000307 00030c 000309 ff'),                                    # .. and across
    8: h('000302 ff'),                                          # g1 s16's end
    18: LAND + FLY_UP + h('000311 000305 00030a 000302 ff'),    # onto a ledge and off it, and the flight within an area
    20: FLY_UP + h('000311 ff'),                                # in two: g1 s45, how he leaves the cliff
    24: h('000311 000313 000305 00030a ff'),
    21: h('000311 000302 ff')}
KINDS[19] = KINDS[18]
EAT = 3
RIDDEN = h('0200 020132 00016e 00016f 020132 00016f 00016e 02ff ff')
RIDDEN_CRIMSON = h('0200 020128 00016e 00016f 020128 00016f 00016e 020114 000100 00016f 02ff ff')
ARRIVE = h('88 a00000 a100 ff')         # g20 s0 of every GU table


def replace_arm(toks, op, arm, lens):
    """toks with the IF arm of the first block of `op` replaced"""
    i = toks.index(bytes((op, emc3u.IF)))
    end = ai4u.block_end(toks, i, lens)
    other = next(k for k in range(i, end + 1) if toks[k] == bytes((op, emc3u.ELSE)))
    return toks[:i + 1] + arm + toks[other:]


def eating(toks, lens):
    """g0 s4's meal on each map, as a script of its own: where the water is he sings, walks to the edge, turns to it and
    eats a fish, one time in four (0x41). GU's engine sends him there hungry and asks for kind 3."""
    out, on = b'', None
    for i, t in enumerate(toks):
        if t[0] == 0x2A and t[1] == emc3u.CASE: on = t
        if t[0] == 0x41 and t[1] == emc3u.IF and on:
            body = toks[i + 1:next(k for k in range(i, len(toks)) if toks[k] == bytes((0x41, emc3u.ELSE)))]
            if PREY in body: out += on + b''.join(body)
    return h('2a00') + out + h('2a02 2aff ff')


def table(em, lens):
    """(the file's version, 3U's groups in GU's form, his groups for GU, {kind: number of its script in group 1})"""
    ver = emc.parse(emc3u.emdata3u.load(em)['em_cmd00'][1])[0]
    own = emc3u.lens()
    groups = [[emc.em_only(emc3u.convert(s, own, MAPS, SPAT_ON, {1: routes3u.ISLAND}), em, lens) for s in g]
              for g in emc3u.groups(em)]
    before = [list(g) for g in groups]
    root, roam = emc.tokens(groups[0][0], lens), emc.tokens(groups[0][4], lens)
    if root[1:3] != [h('14 37'), h('61 02')] or h('54 00') not in root:
        raise ValueError('em_cmd00 of monster %d: g0 s0 is not laid out as expected' % em)
    groups[0][0] = b''.join(replace_arm(replace_arm(root, 0x61, [h('9e 00 00')], lens), 0x54, [], lens))
    groups[0][4] = b''.join({0x36: b'\x96', 0x4D: b'\x97'}.get(t[0], t[:1]) + t[1:] for t in roam)
    groups[0][5] = h('940000 950000 ff')
    away = {h('14 3a'): LEAVE, h('14 10'): h('14 06')}          # picks the next area (s58), flies there (s16)
    groups[1][57] = b''.join(away.get(t, t) for t in emc.tokens(groups[1][57], lens))
    kinds = {}
    for kind, script in sorted((KINDS | {EAT: eating(roam, lens)}).items()):
        kinds[kind] = len(groups[1])
        groups[1].append(script)
    groups += [[RIDDEN_CRIMSON if em == CRIMSON else RIDDEN], [], [], [], [], [], [], [ARRIVE]]
    return ver, before, groups, kinds


if __name__ == '__main__':
    em = int(sys.argv[1])
    with open(paths.GU_MAIN, 'rb') as f:
        lens = f.read()[emc.LEN_TABLE:emc.LEN_TABLE + emc.LEN_COUNT]
    ver, before, groups, kinds = table(em, lens)
    print(hex(ver), [len(g) for g in before], [len(g) for g in groups], kinds)
