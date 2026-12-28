"""frenzy_rock.py : the rocks a frenzied or Apex Tigrex or Brute Tigrex throws (issue #100), for the arcs those monsters
load: tools/frenzy_arc.py (em032_15), monsters/4u/brute_tigrex and monsters/4u/apex (em032_03). C = read in code / data.

4U (v1.1) picks the kind of its rock shell uShell001 when a throw starts (0x7152a0..0x715424): 10 while frenzied
(0x93731c) or Apex (0x936418 bit 32), else 3 / 50 / 51 / 52 by the ground; every throw but Molten Tigrex's own starts there
(C). Kind 10 is kind 3 in every per-kind table of the class (the static ones emulated from the init 0xd34794) but its
effects (em011_002 / 003 / 004 with their own element masks) and its attack record 9: record 3 + the infecting bit (0x13)
and its amount (0x18), which GU reads at the same places (Gore Magala's own shells, C).
GU kept the ground kinds only: em032_00_shell00 holds each throw's kinds once per ground, the same motion, another effect
and hit file (C). So our copy of the family makes every kind the frenzy rock, and module/shellswap.c hands it to the
shell requests of a frenzied or Apex Tigrex. Its PEL u is ours too, with the record IDs GU's tied sounds know.
"""
import os, re, struct

import arcpack, efl4u2gu, paths

CODE_4U, B4U = os.path.join(paths.DUMP_4U, 'exefs_v11', 'code.bin'), 0x100000
SRC_4U = os.path.join(paths.DUMP_4U, 'romfs', 'data', 'em011.arc')
KIND, KIND_GU = 10, 3                               # 4U's frenzy rock; the 4U kind GU's kinds 0..2 / 12..14 are
FX = (0x1017980, 0x1018140, 0x1017d60)              # uShell001: {group, element, u16, mask} per kind: flight, wall, ground
RECORD_OF, RECORDS = 0x101ae30, 0x1019f30           # its attack record per kind (u32), the 40-byte records
EFL_TABLE = 0xef895c                                # EFL path by group, element
FAMILY = ('shell\\em\\em032_00_shell00\\em032_00_00', 'shell\\em\\em032_15_shell00\\em032_15_00')
PEL = ('effect\\pel\\em\\em032_00u', 'effect\\pel\\em\\em032_15u')
IDS = (0, 33, 30)                                   # list-2 records of FX's effects: GU's flight and two impact IDs, which
                                                    # em032_00u's tied sounds give the same requests (201 + 203, 202)
KINDS, EF_HEAD, EF_SLOT = 18, 393, 24               # GU's kinds; its ef files: head, then slots of 6 u32 (+20 the record)
EF_SLOTS = (IDS[0], IDS[1], IDS[2], IDS[1])         # flight, wall, ground, wall
FLAGS = slice(2 + 0x34, 2 + 0x48)                   # a record's post flags (record = 2 + 160 bytes)
T_SHELL = 0x4AA69872
SWAP_C = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'module', 'shellswap.c')


def add(ents):
    """an arc's entries with the frenzy rocks' files appended, notes"""
    E = efl4u2gu
    code = open(CODE_4U, 'rb').read()
    u32 = lambda a: struct.unpack_from('<I', code, a - B4U)[0]
    record = lambda k: code[RECORDS + 40 * u32(RECORD_OF + 4 * k) - B4U:][:40]
    G = {(p, t): d for p, t, d in ents}
    # his PEL u: 4U's effects on GU's post flags
    gu, i = {}, 0
    n, body = E.pel_lists(G[(PEL[0], E.T['PEL'])])[2]
    for _ in range(n):
        r = body[i + 1 + body[i]:i + 1 + body[i] + 162]
        gu[struct.unpack_from('<H', r, 2 + 0x30)[0]] = r
        i += 1 + body[i] + 162
    S, efl, recs, zero = E.sources(SRC_4U, []), {}, b'', (0.0, 0.0, 0.0)
    for table, rid in zip(FX, IDS):
        group, element, _, mask = struct.unpack_from('<BBHI', code, table + 8 * KIND - B4U)
        at = u32(u32(EFL_TABLE + 4 * group) + 4 * element) - B4U
        path = code[at:code.index(b'\0', at)].decode('ascii')
        efl[path] = E.convert_efl(S[(path, E.T['EFL'])])
        assert not E.check_efl(efl[path])[1], path
        rec = bytearray(E.pel_record(path, dict(id=rid, joint=-1, k=-1, mask=mask, pos=zero, rot=zero,
                                                scl=(1.0, 1.0, 1.0), follow=rid == IDS[0]), S))
        at = 1 + rec[0]
        rec[at + FLAGS.start:at + FLAGS.stop] = gu[rid][FLAGS]
        recs += rec
    conv, log = {'TEX': {}, 'EAN': {}, 'MRL': {}, 'MOD': {}}, []
    E.resources(S, {q for p in efl for q in E.efl_paths(S[(p, E.T['EFL'])])}, conv, log, {}, efl)
    assert not [l for l in log if 'MISSING' in l or 'NOT converted' in l], log
    out = [(p, E.T[k], conv[k][p]) for k in ('TEX', 'EAN', 'MRL', 'MOD') for p in sorted(conv[k])]
    out += [(p, E.T['EFL'], d) for p, d in efl.items()]
    out.append((PEL[1], E.T['PEL'], G[(PEL[0], E.T['PEL'])][:8] + struct.pack('<III', 0, 0, len(IDS)) + recs))
    assert [n for n, _ in E.pel_lists(out[-1][2])] == [0, 0, len(IDS)]
    # his shell family: every kind with the frenzy rock's effects and GU's hit entry 0, that entry made 4U's record
    r3, r10 = record(KIND_GU), record(KIND)
    changed = [i for i in range(40) if r3[i] != r10[i]]
    assert changed == [0x13, 0x18], ('4U record of kind 10 against kind 3', changed)
    fam = {p[len(FAMILY[0]):]: (t, d) for p, t, d in ents if p.startswith(FAMILY[0])}
    assert len(fam) == 3 + 4 * KINDS and list(fam)[-1] == '', 'GU em032_00_shell00: files'
    for suffix, (t, d) in fam.items():
        d = bytearray(d)
        if suffix.startswith('_ef'):
            assert len(d) == EF_HEAD + EF_SLOT * len(EF_SLOTS), suffix
            d = bytearray(fam['_ef000'][1])
            for k, rid in enumerate(EF_SLOTS):
                struct.pack_into('<I', d, EF_HEAD + EF_SLOT * k + 20, rid)
        elif suffix == '_hitdata':
            assert bytes(d[16 + 4:16 + 0x12]) == r3[4:0x12] and not d[16 + 0x13] and not d[16 + 0x18], 'GU hit entry 0'
            for i in changed: d[16 + i] = r10[i]
        elif suffix.startswith('_hit') and suffix != '_hitsize':
            d = fam['_hit000'][1]
        elif not suffix:
            for a, b in (FAMILY, PEL):
                assert len(a) == len(b) and a.encode() in d, a
                d = d.replace(a.encode(), b.encode())
        out.append((FAMILY[1] + suffix, t, bytes(d)))
    assert out[-1][:2] == (FAMILY[1], T_SHELL)
    want = '#define FRZ_ROCK_HASH 0x%08xu' % E.phash(FAMILY[1])
    assert want in open(SWAP_C, encoding='utf-8').read(), 'module/shellswap.c: ' + want
    assert all(G.get((p, E.T['EFL']), d) == d for p, d in efl.items()), 'the arc holds a rock effect with other bytes'
    new = [e for e in out if e[:2] not in G]
    return ents + new, ['frenzy rocks: %s, %d files added' % (FAMILY[1], len(new))]
