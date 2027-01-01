"""emdata3u.py : an MH3U monster's data files (inside its own arc) into MHGU's enemy data files. The 3DS files are read;
the Wii U ones hold the same data, big-endian. 4U's twin is tools/emdata4u.py.

  emdata3u.py selftest      rebuild GU's own files of the monsters both games have, and count what is equal

  bodydata / cambodydata (em_body00 / em_cambody00, BDD 0x20110219): the same file in both games. The flags at +10 mean
      the same (hit, push and camera passes: 3U 0x983604, 0x9873c8, 0x986fb4; GU 0x16c0c0, 0x17cf40, 0x17f750), but for
      0x400, a volume that is only there while a timer of the monster runs (Qurupeco's alone in 3U): 0x8000 in GU, which
      counts for shots only (0x16c4d8, its timer rec+0x5dec; Kushala's wind). GU's 0x200 is new since 4U: a hit from
      a jump on such a volume builds a mount up (0x9dc98; 0x400 while the monster's attack id is 1). GU's mountable
      monsters have it on head, neck, trunk, wings, thighs and the root of the tail, the others on none: `off`.
  attackdata (em_hitdata00, HTD 0x20110209, 32-byte records -> HDE 0x20160121, 32-byte records): record n stays record n
      (C, 19 monsters, 651 records both games fill). Bytes 0..17 keep their place; then 3U +20 -> GU +24, +21 -> +25,
      +22 (not 0) -> +26 = 2, +24 -> +29; +28 = 6 (0xFE on the empty record 0) as emdata4u.attackdata; +12 = the flags
      in GU's numbering (emdata4u.attack_flags: 3U's are 4U's). GU's +19 = 0x40 (S: frenzy) stays out.
      +6, what the hit does to a hunter: GU's own numbering (REACTION).
      +18 >> 2, the power against destructible objects: an index in a table, which GU changed (OBJECT_POWER).
  dttune (em_status00, EMS 0x20110824): HP, parts, hit zones, sight, target choice, rage, stamina, ailments, limp and
      capture, traps: tune() writes them into a donor file, the times doubled (3U counts 30 frames a second, GU 60).
  dtbase (the species row in 3U's code, not a file): scale, size class, collision spheres, shiny drops: base().
  dtbparts (the same row, and the carve points' table): part breaks, look and jaw joints, carves: parts(); which mesh
      groups a break shows or hides: part_rows().
  hitsize (em_hitsize00, HTS 0x20110212 -> 0x20131015): 40-byte records -> 48, as emdata4u.hitsize(off2_gu=True); 3U
      counts the closing 0xFFFF record of a group, GU does not. The u16 at +10 is left-over memory in 3U's files, 0 in
      GU's.
  shells (arc/shell/shell.arc, shl_hitdata / shl_hitsize of every class): the same two layouts, into the 56-byte HDS
      (0x20160209) and the HTS (+10 = 0x0848) of a GU shell family: shell_family(). 3U's +24..+31 are GU's +29..+36 (C:
      the same values in the same places in 433 and 1,227 records).
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack, emdata4u, gu_schema, guemu, paths, quest3u  # noqa: E402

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


def bodydata(d, off=None):
    """off: the joints whose volumes a mount does not start from (shins, feet, the tail's end); None = no volume does"""
    b = bytearray(d)
    for o in range(16, 16 + 44 * struct.unpack_from('<I', d, 8)[0], 44):
        joint, flags = struct.unpack_from('<H8xH', b, o)
        if flags & 0x400:
            flags = 0x8000
        elif off is not None and joint not in off:
            flags |= 0x200
        struct.pack_into('<H', b, o + 10, flags)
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
        r[29], r[31] = a[24], OBJECT_POWER[a[18] >> 2 & 15]
        out.append(bytes(r))
    return struct.pack('<4sIII', b'HDE\0', 0x20160121, len(out), 0) + b''.join(out)


def size_row(r, word=bytes(2)):
    """3U's joint 1000 is the object itself, 255 in GU (0x16e038), which would look for a joint of that number; 1001,
    its second point, is the same in both (0x16e02c)"""
    joint, = struct.unpack_from('<H', r)
    return struct.pack('<H', 255 if joint == 1000 else joint) + r[2:10] + word + r[12:28] + bytes(4) + r[28:] + bytes(4)


def hts(groups):
    table, off = b'', 16 + 8 * len(groups)
    for g in groups:
        table += struct.pack('<II', len(g) // 48, off)
        off += len(g)
    return struct.pack('<4sIII', b'HTS\0', 0x20131015, len(groups), 0) + table + b''.join(groups)


def hitsize(d):
    groups = []
    for i in range(struct.unpack_from('<I', d, 8)[0]):
        n, o = struct.unpack_from('<II', d, 16 + 8 * i)
        recs = [d[o + 40 * k:o + 40 * k + 40] for k in range(n)]
        assert not recs or recs.pop()[:2] == b'\xff\xff', 'hit size group %d has no closing record' % i
        groups.append(b''.join(size_row(r) for r in recs))
    return hts(groups + [b''])


# GU's shell family whose files the ports' shells are given (module/shell.h, row 175): Kushala Daora's first
SHELL_ARC, SHELL_SRC = '/nativeNX/arc/enemy/em024_00.arc', 'shell\\em\\em024_00_shell00\\em024_00_00'
T_HDS, T_SHELL = 0x4EB68CEE, 0x4AA69872


def shell_family(rom, code, records):
    """[(path, type, data)] of the GU shell family of monster `code` (em094_00), its definition last: Kushala's under a
    name of the same length (its effect list and effect sounds become the monster's own too), with the hits of 3U's
    shell records [(class, number)]. The caller deals with the status bits from 22 up (record +18, +19): GU's record has
    no room for them."""
    with open(os.path.join(paths.DUMP_3DS, 'romfs', 'arc', 'shell', 'shell.arc'), 'rb') as f:
        files = {name: d for name, _, d in arcpack.read(f.read())[1]}
    hds, sizes = b'', []
    for i, (cls, n) in enumerate(records):
        a = files['shell\\%03d\\shl_hitdata' % cls][16 + 32 * n:48 + 32 * n]
        r = attackdata(bytes(16) + a)[16:]
        hds += r[:25] + bytes([i]) + r[26:29] + a[24:32] + bytes(3) + struct.pack('<fB', 1.0, r[31]) + bytes(11)
        size = files['shell\\%03d\\shl_hitsize' % cls]
        count, at = struct.unpack_from('<II', size, 16 + 8 * a[21])
        sizes.append(b''.join(size_row(size[at + 40 * k:at + 40 * k + 40], b'\x48\x08') for k in range(count - 1)))
    ours = {T_HDS: struct.pack('<4sIII', b'HDS\0', 0x20160209, len(records), 0) + hds, T_HTS: hts(sizes)}
    dst = SHELL_SRC.replace('em024_00', code)
    assert len(dst) == len(SHELL_SRC), code
    out = [(dst + p[len(SHELL_SRC):], t, ours.get(t, d.replace(b'em024_00', code.encode())))
           for p, t, d in arcpack.read(rom.read(SHELL_ARC))[1] if p.startswith(SHELL_SRC)]
    if out[-1][:2] != (dst, T_SHELL) or not {T_HDS, T_HTS} <= {t for _, t, _ in out}:
        raise ValueError('%s: GU\'s family %s is not laid out as expected' % (SHELL_ARC, SHELL_SRC))
    return out


# The status file (EMS): its blocks in the order 3U's loader 0x29c744 reads them, each starting on 16 bytes. A list is
# an optional group behind one presence byte; #x = a u32 count of the 4- or 24-byte rows of block x, which comes next.
# The names are the blocks' offsets in the loaded object.
STATUS = (('d0', 36), ('f8', 24), ('fc', 24), [('68', 16)], [('6c', 16)], [('70', 3)], [('74', 48)], ('78', 80),
          [('7c', 80)], ('#80', 24), [('84', 24)], ('88', 32), ('100', 16), [('104', 28)],
          [('114', 16), ('118', 28), ('11c', 28)], [('120', 16), ('124', 28), ('128', 8)], [], [('94', 56)],
          [('98', 52)], [('9c', 4)], [('138', 4), ('13c', 40), ('#140', 4)], [('a4', 16)], [('a8', 12)], [('ac', 12)],
          [('b0', 12)], [('b4', 12)], [('b8', 8)], [('bc', 56)])
TRAPS = ('144', '148', '14c')       # pitfall, flash bomb, shock trap


def status(d):
    """{block name: bytes} of an em_status file"""
    out, pos = {}, 16

    def take(n):
        nonlocal pos
        b = d[pos:pos + n]
        if len(b) != n:
            raise ValueError('em_status ends inside a block at %#x' % pos)
        pos = (pos + n + 15) & ~15
        return b
    for entry in STATUS:
        if isinstance(entry, list):
            if not take(1)[0]:
                continue
            if not entry:
                raise ValueError('em_status: no monster is known to have the group before %#x' % pos)
        for name, size in entry if isinstance(entry, list) else (entry,):
            if name[0] == '#':
                name, size = name[1:], size * struct.unpack('<I', take(4))[0]
            out[name] = take(size)
    for n in out['bc'][14:22] if 'bc' in out else ():       # where the slime shows on each part: GU has no such field
        take(32 * n)
    if take(1)[0]:
        for name in TRAPS:                                  # an unused entry keeps its place
            used, times = take(1)[0], take(6)
            if used:
                out[name] = times
    return out


def times(block, *at):
    """a block of u16 with the times doubled: 3U counts 30 frames a second, GU 60"""
    w = list(struct.unpack('<%dH' % (len(block) // 2), block))
    for i in at:
        w[i] *= 2
    return struct.pack('<%dH' % len(w), *w)


def rebuild(kind, donor, fields, blocks):
    """donor (a GU enemy data file) loaded and written back by GU's own code, with other values: fields {offset in the
    object: bytes}, blocks {offset of a pointer: block, None = no block, or a function of the donor's bytes}. A block
    is bytes, or a list of bytes and pointers, each pointer a 1-tuple with its block (or None)."""
    loader, vtable, reset = gu_schema.KINDS[kind]
    writer = struct.unpack_from('<I', guemu.MEM, vtable + 4 * 12)[0]

    def modify(uc, state):
        def put(block):
            if isinstance(block, list):
                block = b''.join(x if isinstance(x, bytes) else pointer(x[0]) for x in block)
            at = state['alloc'](len(block))
            uc.mem_write(at, block)
            return at

        def pointer(block):
            return struct.pack('<I', 0 if block is None else put(block))
        sizes = dict(state['blocks'])
        for off, block in blocks.items():
            if callable(block):
                at = struct.unpack('<I', uc.mem_read(guemu.OBJ + off, 4))[0]
                block = block(bytes(uc.mem_read(at, sizes[at])))
            uc.mem_write(guemu.OBJ + off, pointer(block))
        for off, value in fields.items():
            uc.mem_write(guemu.OBJ + off, value)
    out, err = guemu.load_modify_write(loader, writer, vtable, donor, modify, alloc=gu_schema.ALLOC, skip={reset})
    back = guemu.run(loader, vtable, out, alloc=gu_schema.ALLOC, skip={reset})[0]
    if back['pos'] != len(out):
        raise ValueError('%s: GU reads %d of the %d bytes written (%s)' % (kind, back['pos'], len(out), err))
    return out


# dttune: a block's presence byte (0 = there, 1 = null: C, all 138 GU files)
TUNE_GATE = {0x74: 0x102, 0x88: 0x106, 0x98: 0x114, 0x9C: 0x115, 0xA0: 0x116, 0xA4: 0x117, 0xA8: 0x118, 0xB4: 0x11B}
# 3U's own target weights (0xc72834), what most monsters have. GU halved the scale: its own are 50 (0x1734c70), and
# Rathian's 100 and 25 are 50 and 12 there
WEIGHTS = struct.pack('<7I', 100, 0, 0, 0, 0, 0, 0)


def ailments(bits):
    """a hunter's ailments, 3U's word (W+0x704) -> GU's (+0x2850): the blights keep their bits 0..9, all resistances
    down (weak, strong) go from 24 and 25 to 10 and 11, slimeblight's stages (21..23) have none (GU's Brachydios)"""
    if bits & ~0x3E003FF: raise ValueError('no GU bit known for the ailments %#x' % bits)
    return bits & 0x3FF | (bits >> 24 & 3) << 10


def tune(em, donor, extracts, blast, mount):
    """GU dttune from the 3U status file. From the donor: what 3U does not have (mounting, the second half of the rage
    row, a fourth trap time, GU's scalars at +0xe0). extracts: the kinsect extract of each of the 8 parts, 0 = part not
    used (GU 0x17251c, new in 4U); blast: GU's 7 u16 in place of 3U's slime, which GU set anew on every monster; mount:
    rebuild's blocks for a mount: when he shakes the hunter (+0xc8, by his motions), where they sit (+0xcc)."""
    s = status(load(em)['em_status00'][1])
    parts = b''
    for i, extract in enumerate(extracts):
        breaks = s['74'][6 * i:6 * i + 6] if '74' in s else b'\0\0\0\0\xff\xff'
        # 3U writes 0x7f for a part that only a cut takes off, GU 0x7e
        parts += s['68'][2 * i:2 * i + 2] + breaks[:2] + breaks[2:3].replace(b'\x7f', b'\x7e') + breaks[3:] + \
            struct.pack('<H', extract)
    # sight: joint, near, far, up, down, then half angles: sight and flash bomb, each across and up. 3U has no limit up,
    # and its flash row is on its own; an angle of 0 = never blinded (GU's Nibelsnarf)
    flash = struct.unpack_from('<H', s['84'], 20)[0] if '84' in s else 10012         # 3U 0x82f700
    senses = [r[:4] + bytes(4) + r[4:20] + struct.pack('<4H', *struct.unpack_from('<H', r, 20), 0x4000, flash,
                                                      0x4000 if flash else 0)
              for r in (s['80'][o:o + 24] for o in range(0, len(s['80']), 24))]
    ranges = [r for r in (s['88'][:16], s['88'][16:]) if any(r)]
    weights = None
    if s.get('11c', WEIGHTS) != WEIGHTS:
        w = struct.unpack('<3iIiIi', s['11c'])          # [4]: added for a hunter with one of the ailments [3], [6]: [5]
        by = 2 if w[1] else 1                           # Capcom's: Rathian and Rathalos halved, Barioth and Zinogre not
        weights = [([(None,), (None,), (struct.pack('<4iQiIii', *(x // by for x in w[:3]), 0, ailments(w[3]), w[4],
                                                    ailments(w[5]), w[6], 0),)],), (None,), (None,)]
    limp = [s['b8'][i:i + 2] for i in (2, 4, 6)]            # Low, High, G
    focus = s['f8'][:4] + s['f8'][8:20] + bytes(20)
    traps = [b''.join(struct.pack('<H', 2 * t) for t in (struct.unpack('<3H', s[k]) if k in s else default))
             for k, default in zip(TRAPS, ((900,) * 3, (900,) * 3, (300,) * 3))]       # defaults: 3U 0x844360, 0x842564
    levels = [struct.unpack_from('<5H', s['13c'], 10 * i) for i in range(4)]
    tables = [struct.pack('<2H', at1, n1) + (struct.pack('<2H', at2, n2) if n1 < 100 else b'') + b'\xff' * 4
              for n1, at1, n2, at2, _ in levels]
    end = next((i + 1 for i in range(len(s.get('70', b''))) if s['70'][i] == 0xFF), 0)
    blocks = {
        0x68: parts, 0x6C: s['70'][:end].replace(b'\x7f', b'\x7e') if end else None, 0x70: s['78'], 0x74: s.get('7c'),
        0x78: b''.join(senses), 0x7C: b''.join(ranges), 0x80: bytes(12 * len(ranges)),
        0x84: [(s['100'],), (None,)], 0x88: weights or [(None,)] * 3,
        0x8C: lambda old: times(s['94'], 1) + old[56:],
        0x94: [s['138'][:2] + bytes(2),
               (sum(([(t,), struct.pack('<2H', lv[4], 0)] for t, lv in zip(tables, levels)), []) +
                [bytes(4), b'\xff\xff\0\0'],),
               (s['140'][:-1] + b'\0',)],
        0xF4: struct.pack('<5I', *(len(t) // 2 for t in tables), 0),
        0x98: times(s['a4'], 1, 3, 7), 0x9C: times(s['a8'], 1, 3), 0xA0: times(s['ac'], 1, 3),
        0xA4: times(s['b0'], 1, 3), 0xA8: times(s['b4'], 1, 3),
        0xB4: s['b8'][:2] + limp[0] + limp[1] * 2 + limp[2] * 2, 0xB8: struct.pack('<7H', *blast),
        0xBC: [(t,) for t in traps] + [(struct.pack('<3H', 300, 300, 300),)],
        0xD4: focus, 0xD8: focus} | mount
    fields = {0x64: s['d0'][:4], 0xF8: bytes([end]), 0xF9: bytes([len(senses)]), 0xFA: bytes([len(ranges)] * 2),
              0xFC: bytes([1, 5, len(s['140']) // 4]), 0x100: b'\1\1',
              0x107: bytes([weights is None, 1, 1, 0]), 0x11E: bytes(4)}
    fields.update((gate, bytes([blocks[off] is None])) for off, gate in TUNE_GATE.items())
    return rebuild('dttune', donor, fields, blocks)


CODE = 0x100000                         # address of the 3DS code dump
SPECIES, CARVES = 0xC1C008, 0xC21D98    # tables by monster number (set at 0x5bfee4): species rows, carve points


def species(em):
    """(read(address, n), address of the monster's species row) in 3U's code"""
    code = quest3u.code()

    def read(at, n):
        return code[at - CODE:at - CODE + n]
    row = read_ptr(read, SPECIES + 4 * em)
    if not row:
        raise ValueError('MH3U has no monster %d' % em)
    return read, read_ptr(read, row)


def read_ptr(read, at):
    return struct.unpack('<I', read(at, 4))[0]


def rows(read, at, size, end):
    """the rows of a list that a row starting with `end` closes; none at a null address"""
    out = []
    while at and read(at + size * len(out), len(end)) != end:
        out.append(read(at + size * len(out), size))
    return out


def part_rows(em):
    """which mesh groups show, from the species row (3U 0x852118), as emdata4u.part_rows: [(group, condition, mode,
    param, level)], the conditions 4U's. Rows for a cut-off piece on the ground (+16 not 0xff) are left out."""
    read, row = species(em)
    return [struct.unpack('<IHHII', b[:16]) for b in rows(read, read_ptr(read, row + 0x90), 20, b'\xff' * 4)
            if b[16] == 0xFF]


def parts(em, donor, groups, points):
    """GU dtbparts from 3U: the breaks {part, count in Low, in High, what it is to the rewards} (groups: that last
    number, 3U's -> GU's), the joints that look at a hunter or carry a jaw or a tail, and the carve points (`points`
    of them: body, tail, ..). 3U's other joint kinds have no GU record: cut-off pieces (0, 3) and a sway (2, 3U
    0x8368cc). The rest stays the donor's (hunger, mesh states)."""
    read, row = species(em)
    breaks = b''.join(bytes([b[0], b[1], b[1], groups[b[4]]])
                      for b in rows(read, read_ptr(read, row + 0x88), 48, b'\xff'))
    joints = [b[:16] for b in rows(read, read_ptr(read, row + 0x94), 24, b'\xff' * 4) if b[4] in (1, 4, 255)]
    carves = b''
    for i in range(points):
        b = read(read_ptr(read, CARVES + 4 * em) + 16 * i, 16)
        carves += struct.pack('<BBH4s4B', i, b[2], 0, b[4:8], 0, b[11], 0, 0)
    return rebuild('dtbparts', donor, {0x8C: bytes([len(breaks) // 4, len(joints), points])},
                   {0x64: breaks or None, 0x68: b''.join(joints) or None, 0x6C: carves or None})


def base(em, donor, flags, kin, map_height, push_height):
    """GU dtbase from the 3U species row. From the donor: what 3U does not have (+0x74, +0x78, +0xac.. +0xb4: slope and
    joint points). flags: GU's own bits (+0x6c; 3U's 0x41041 is 0x66 on Barroth, Uragaan, Volvidon); kin: the monsters
    he does not take as enemies, u16 {em, variant << 8} (GU 0x7feb4); map_height / push_height: where the two collision
    spheres sit above his feet, 0 in 3U and raised by GU on every monster."""
    read, row = species(em)

    def block(off, n):
        return read(read_ptr(read, row + off), n)

    def sphere(off, height):
        b = block(off, 52)
        return b[:4] + struct.pack('<f', height) + b[8:]
    size_class, size = read(row + 0x0C, 2)
    fields = {0x64: read(row + 8, 4), 0x68: bytes([size_class + 1, size, 0, 0]), 0x6C: struct.pack('<I', flags),
              0x98: read(row + 0x70, 20), 0xBD: b'\0', 0xBF: bytes([len(kin)])}
    blocks = {0x70: block(0x34, 28) + bytes(4), 0x7C: None, 0x84: sphere(0x50, map_height),
              0x88: sphere(0x54, push_height), 0x8C: struct.pack('<2H', 2700, 3600),      # GU's on every monster
              0x90: struct.pack('<%dH' % len(kin), *kin), 0x94: block(0x6C, 1)}
    return rebuild('dtbase', donor, fields, blocks)


# 3U number -> GU file of the monsters both games have (Arzuros left out: he uses reaction 47)
SHARED = {1: '001', 2: '002', 5: '042', 6: '007', 7: '043', 8: '044', 9: '045', 15: '046', 16: '047', 19: '049',
          41: '057', 43: '061', 44: '062', 46: '055', 47: '056', 59: '037', 66: '010', 74: '063'}


def selftest():
    def groups(h):
        rows = [struct.unpack_from('<II', h, 16 + 8 * i) for i in range(struct.unpack_from('<I', h, 8)[0])]
        return [[h[o + 48 * k:o + 48 * k + 48] for k in range(n)] for n, o in rows]

    def gu_files(gu):
        with open(os.path.join(paths.GU_ROMFS, 'nativeNX', 'arc', 'enemy', 'em%s_00.arc' % gu), 'rb') as f:
            return {name.split('\\')[-1]: d for name, _, d in arcpack.read(f.read())[1]}

    def rebuilt(kind, em, ref, donor):
        # GU's own choices are read from its file, everything else comes from 3U or the donor (Kushala Daora)
        loader, vtable, reset = gu_schema.KINDS[kind]

        def loaded(d):
            state, _, obj, uc = guemu.run(loader, vtable, d, alloc=gu_schema.ALLOC, skip={reset})
            return obj, uc, [bytes(uc.mem_read(p, n)) for p, n in state['blocks']]
        obj, uc, theirs = loaded(ref)

        def block(off, fmt):
            return struct.unpack(fmt, uc.mem_read(struct.unpack_from('<I', obj, off)[0], struct.calcsize(fmt)))
        if kind == 'dttune':
            mine = tune(em, donor, [block(0x68, '<40H')[5 * i + 4] for i in range(8)], block(0xB8, '<7H'), {})
        elif kind == 'dtbparts':
            b = block(0x64, '%dB' % (4 * obj[0x8C]))
            read, row = species(em)
            named = {r[4]: dict(zip(b[::4], b[3::4])).get(r[0], 0)
                     for r in rows(read, read_ptr(read, row + 0x88), 48, b'\xff')}
            mine = parts(em, donor, named, obj[0x8E])
        else:
            mine = base(em, donor, struct.unpack_from('<I', obj, 0x6C)[0], block(0x90, '<%dH' % obj[0xBF]),
                        block(0x84, '<2f')[1], block(0x88, '<2f')[1])
        ours = loaded(mine)[2]
        return '%2d of %2d' % (sum(b in ours for b in theirs), len(theirs))
    donor = {k.split('_')[-1]: d for k, d in gu_files('024').items()}
    for em, gu in SHARED.items():
        ref = gu_files(gu)
        src = load(em)
        a, b = attackdata(src['em_hitdata00'][1]), ref['em%s_00_attackdata' % gu]
        n = min(len(a), len(b))
        # byte 28 is GU's own and varies there; the rest of a record is equal unless GU retuned the attack
        same = sum(a[o:o + 28] + a[o + 29:o + 32] == b[o:o + 28] + b[o + 29:o + 32] for o in range(16, n, 32))
        h, g = groups(hitsize(src['em_hitsize00'][1])), groups(ref['em%s_00_hitsize' % gu])
        stats = [rebuilt(kind, em, ref['em%s_00_%s' % (gu, kind)], donor[kind])
                 for kind in ('dttune', 'dtbase', 'dtbparts')]
        print('em%03d em%s_00  attacks equal %2d of %2d   hit sizes in the same group %2d of %2d   blocks equal: '
              'dttune %s, dtbase %s, dtbparts %s' % (em, gu, same, (n - 16) // 32,
                                                    sum(r in y for x, y in zip(h, g) for r in x),
                                                    sum(map(len, h)), *stats))


if __name__ == '__main__':
    if sys.argv[1:] != ['selftest']:
        sys.exit(__doc__.strip())
    selftest()
