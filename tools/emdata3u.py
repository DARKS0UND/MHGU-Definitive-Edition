"""emdata3u.py : an MH3U monster's data files (inside its own arc) into MHGU's enemy data files. The 3DS files are read;
the Wii U ones hold the same data, big-endian. 4U's twin is tools/emdata4u.py.

  emdata3u.py selftest      rebuild GU's own files of the monsters both games have, and count what is equal

  bodydata / cambodydata (em_body00 / em_cambody00, BDD 0x20110219): the same file in both games. The flags at +10 mean
      the same (hit, push and camera passes: 3U 0x983604, 0x9873c8, 0x986fb4; GU 0x16c0c0, 0x17cf40, 0x17f750), but GU
      has no test for 0x400, a volume that is only there while a timer of the monster runs (Qurupeco's alone in 3U): it
      gets 0xc0, which every pass of GU skips, and keeps its number. The 0x200 GU adds has no reader in GU (S).
  attackdata (em_hitdata00, HTD 0x20110209, 32-byte records -> HDE 0x20160121, 32-byte records): record n stays record n
      (C, 19 monsters, 651 records both games fill). Bytes 0..17 keep their place; then 3U +20 -> GU +24, +21 -> +25,
      +22 (not 0) -> +26 = 2, +24 -> +29; +28 = 6 (0xFE on the empty record 0) as emdata4u.attackdata; +12 = the flags
      in GU's numbering (emdata4u.attack_flags: 3U's are 4U's). GU's frenzy mark (+19 = 0x40) stays out.
      +6, what the hit does to a hunter: GU's own numbering (REACTION).
      +18 >> 2, the power against destructible objects: an index in a table, which GU changed (OBJECT_POWER).
  hitsize (em_hitsize00, HTS 0x20110212 -> 0x20131015): 40-byte records -> 48, as emdata4u.hitsize(off2_gu=True); 3U
      counts the closing 0xFFFF record of a group, GU does not. The u16 at +10 is left-over memory in 3U's files, 0 in
      GU's.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack, emdata4u, paths                     # noqa: E402

T_BDD, T_HTD, T_HTS = 0x1AC7B52D, 0x0C6016B9, 0x5653C1B0
# hunter reactions, 3U number -> GU number: the switch groups of the two reaction functions (3U 0x8f509c, GU 0x2ee534)
# and the records of the monsters both games have. GU dropped two kinds after 5, and gathered the winds and tremors.
REACTION = {**{n: n for n in range(4)}, **{n: n - 2 for n in range(6, 36)}, 4: 37, 5: 42,
            **{n: n + 1 for n in range(37, 41)}, **{n: n + 2 for n in range(41, 46)}}
# 3U 0xc404e0 = 0 5 10 20 25 40 50 100 200, GU 0x173ec24 = 0 5 15 25 40 50 100 200; 10 -> 5 and 20 -> 15 are Capcom's
OBJECT_POWER = (0, 1, 1, 2, 3, 4, 5, 6, 7)


def load(em):
    """{file name: (type, data)} of the 3DS arc of a 3U monster (its number)"""
    with open(os.path.join(paths.DUMP_3DS, 'romfs', 'arc', 'enemy', 'em%03d.arc' % em), 'rb') as f:
        return {name.split('\\')[-1]: (t, d) for name, t, d in arcpack.read(f.read())[1]}


def bodydata(d):
    b = bytearray(d)
    for o in range(16, 16 + 44 * struct.unpack_from('<I', d, 8)[0], 44):
        flags, = struct.unpack_from('<H', b, o + 10)
        if flags & 0x400:
            struct.pack_into('<H', b, o + 10, 0xC0)
    return bytes(b)


def attackdata(d):
    out = []
    for o in range(16, len(d), 32):
        a = d[o:o + 32]
        if not any(a):
            out.append(bytes(28) + b'\xfe' + bytes(3))
            continue
        r = bytearray(a[:18]) + bytes(14)
        kind, = struct.unpack_from('<H', a, 6)
        if kind not in REACTION:
            raise ValueError('attack record %d: no GU number known for the hunter reaction %d' % (o // 32, kind))
        struct.pack_into('<H', r, 6, REACTION[kind])
        struct.pack_into('<H', r, 12, emdata4u.attack_flags(struct.unpack_from('<H', a, 12)[0]))
        r[18], r[24], r[25], r[26], r[28] = a[18] & 3, a[20], a[21], 2 if a[22] else 0, 6
        r[29], r[31] = a[24], OBJECT_POWER[a[18] >> 2]
        out.append(bytes(r))
    return struct.pack('<4sIII', b'HDE\0', 0x20160121, len(out), 0) + b''.join(out)


def hitsize(d):
    groups = []
    for i in range(struct.unpack_from('<I', d, 8)[0]):
        n, o = struct.unpack_from('<II', d, 16 + 8 * i)
        recs = [d[o + 40 * k:o + 40 * k + 40] for k in range(n)]
        assert not recs or recs.pop()[:2] == b'\xff\xff', 'hit size group %d has no closing record' % i
        groups.append(b''.join(r[:10] + bytes(2) + r[12:28] + bytes(4) + r[28:] + bytes(4) for r in recs))
    groups.append(b'')
    table, off = b'', 16 + 8 * len(groups)
    for g in groups:
        table += struct.pack('<II', len(g) // 48, off)
        off += len(g)
    return struct.pack('<4sIII', b'HTS\0', 0x20131015, len(groups), 0) + table + b''.join(groups)


# 3U number -> GU file of the monsters both games have (Arzuros left out: he uses reaction 47)
SHARED = {1: '001', 2: '002', 5: '042', 6: '007', 7: '043', 8: '044', 9: '045', 15: '046', 16: '047', 19: '049',
          41: '057', 43: '061', 44: '062', 46: '055', 47: '056', 59: '037', 66: '010', 74: '063'}


def selftest():
    def groups(h):
        rows = [struct.unpack_from('<II', h, 16 + 8 * i) for i in range(struct.unpack_from('<I', h, 8)[0])]
        return [[h[o + 48 * k:o + 48 * k + 48] for k in range(n)] for n, o in rows]
    for em, gu in SHARED.items():
        with open(os.path.join(paths.GU_ROMFS, 'nativeNX', 'arc', 'enemy', 'em%s_00.arc' % gu), 'rb') as f:
            ref = {name.split('\\')[-1]: d for name, _, d in arcpack.read(f.read())[1]}
        src = load(em)
        a, b = attackdata(src['em_hitdata00'][1]), ref['em%s_00_attackdata' % gu]
        n = min(len(a), len(b))
        # byte 28 is GU's own and varies there; the rest of a record is equal unless GU retuned the attack
        same = sum(a[o:o + 28] + a[o + 29:o + 32] == b[o:o + 28] + b[o + 29:o + 32] for o in range(16, n, 32))
        h, g = groups(hitsize(src['em_hitsize00'][1])), groups(ref['em%s_00_hitsize' % gu])
        print('em%03d em%s_00  attacks equal %2d of %2d   hit sizes in the same group %2d of %2d' % (
            em, gu, same, (n - 16) // 32, sum(r in y for x, y in zip(h, g) for r in x), sum(map(len, h))))


if __name__ == '__main__':
    if sys.argv[1:] != ['selftest']:
        sys.exit(__doc__.strip())
    selftest()
