"""efl3u2gu.py : MH3U effect data -> MHGU, from the Wii U files.

  efl3u2gu.py selftest   every effect file of the monster arcs against the 3DS version's

The Wii U's effect files (EFL 0x30120306, EAN 0x20120224) have the layout of GU's (0x20120306, 0x20120224), big-endian:
the words only change order. A word that is not one 32-bit value is named in FIELDS by the sizes of its parts in bits,
from the first one on: the Wii U packs them from the top bit down, GU from the bottom up. Found with the 1,098 files
whose blocks lie at the same places in the 3DS version (0x30110616, little-endian). GU's own files have the same block
sizes, the same values in the packed words, and 1,062 of 3,343 emitters and 458 of 3,315 time blocks byte for byte.
  * EFL: header, a 16-byte entry per element with four words offset | type << 24 (the last two: two 4-bit types), then
    the emitters' offsets. Element word 0 = time, 1 = unit (what is drawn), 2 and 3 = spread and movement.
  * unit +0x18 bits 12-15 (Intensity) are dropped, as in every file Capcom took over: the factor is at +0x20 too
    (tools/efl4u2gu.py UNIT_INTENSITY). Bit 19, which 4U's files lack, is there already.
  * The textures are twice the 3DS's and the billboards' sizes half of them: textures, EAN and EFL go together.
  * A strip (unit type 1) wider than GU can draw one becomes a sheet (type 2): sheet().

What a monster plays when is in its effect sequence (ESQ 0x20110217), which 4U and GU no longer have: esq() reads it.
"""
import itertools, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack, paths                               # noqa: E402

T_EFL, T_EAN, T_ESQ = 0x6D5AE854, 0x4E397417, 0x525BBF16
EFL_WIIU, EFL_GU, EAN_VER, ESQ_VER = 0x30120306, 0x20120306, 0x20120224, 0x20110217
HALVES, BYTES, NIBBLES, BITS = (16, 16), (8, 8, 8, 8), (4,) * 8, (1,) * 32
UNIT = {0: BYTES, 0x14: HALVES, 0x18: (4, 4, 4, 4, 1, 1, 1, 1, 4, 8), 0x38: HALVES, 0x3C: HALVES, 0x40: (8, 8, 16),
        0x44: HALVES}
INTENSITY = 0xF000                                  # unit +0x18
STRIP_MAX = 2047                                    # GU keeps a strip's width x 16 in 16 bits (0xaba5cc)
WHOLE = b'effect\\tex\\qe\\qe000\\qe000_tex64'      # an EAN of 3U's with one cell, the whole picture
# Unit +0x16, GU's own (0 in nearly all of 3U's and 4U's files): the fourth byte of a strip's vertices (0xa59bd8,
# 0xa74838, 0xaba5cc). At 0 a strip of any blend but alpha (a unit's byte 3, 1) shows nothing. 5 is the least GU gives
# such a strip: em037_00_004
STRIP_EDGE = 5


def strings(a, b, more):
    """UNIT's fields, resource paths at a..b and the given ones"""
    return {**UNIT, **{o: BYTES for o in range(a, b, 4)}, **more}


CURVE = (8,) + (1,) * 8 + (8, 3, 3, 1, 1)            # a curve's first word, its key count first
SPRITE = {0x50: (16, 8, 8), 0x54: HALVES}
TIME = {0x0C: (16, 8, 8), 0x30: NIBBLES, 0x48: HALVES, 0x4C: HALVES, 0x50: HALVES, 0x54: HALVES, 0x78: BYTES,
        0xA0: HALVES, 0xAC: HALVES, 0xB4: HALVES}
FIELDS = {
    ('time',): TIME,
    (1, 0): strings(0x70, 0x170, SPRITE),
    (1, 1): strings(0x70, 0x174, {0x50: HALVES, 0x54: HALVES, 0x174: NIBBLES, 0x1A8: HALVES, 0x1E0: (4, 4, 4, 4, 16)}),
    (1, 2): strings(0x70, 0x170, {**SPRITE, 0x1A0: NIBBLES}),
    (1, 4): {**UNIT, 0x50: (8, 8, 8, 4, 4), 0x54: HALVES, 0x90: NIBBLES, 0xB0: BITS},
    (1, 5): strings(0x50, 0x90, {0x100: (4, 4, 4, 10, 10), 0x10C: (16, 12, 1, 1, 2), 0x130: HALVES, 0x134: HALVES}),
    (1, 15): strings(0x70, 0x174, {0x50: HALVES, 0x54: HALVES, 0x174: NIBBLES, 0x178: HALVES}),
    (1, 20): strings(0x70, 0x170, {**SPRITE, 0x1AC: BITS}),
    (2,): {0: HALVES, 4: HALVES, 8: HALVES, 0x0C: BITS},
    (3,): {4: NIBBLES, 0x38: HALVES, 0x48: HALVES},
    (3, 8): {4: NIBBLES, 0xA4: BITS},
    ('emitter',): {0: (8, 4, 4, 4, 4, 4, 4), 4: (1,) * 16 + (16,), 0x64: HALVES, 0x68: HALVES, 0x6C: HALVES},
    ('bounds',): {4: (16, 4, 4, 4, 4), 8: HALVES, 0x0C: (16, 8, 8)},
}
# where a block holds the offsets of its curves (u16, those of WIDE 32-bit); the time ones have u16 values
CURVES = {('time',): (0xB4, 0xB6), (1, 0): (0x38, 0x3A, 0x42, 0x44, 0x46, 0x198),
          (1, 1): (0x3A, 0x42, 0x50, 0x1A8, 0x1AA, 0x1E2), (1, 2): (0x3A, 0x42, 0x44, 0x1AC, 0x1B0, 0x1B4),
          (1, 5): (0x3A, 0x42, 0x130, 0x132), (1, 15): (0x42, 0x17A), (1, 20): (0x3A, 0x42), (3,): (0x38, 0x3A),
          ('emitter',): (0x68, 0x6A, 0x6C)}
WIDE = (0x198, 0x1AC, 0x1B0, 0x1B4)


def word(b, at, sizes):
    """the word at b[at:] with its parts packed from the bottom bit up"""
    v, out, top, low = struct.unpack_from('>I', b, at)[0], 0, 32, 0
    for n in sizes:
        top -= n
        out |= (v >> top & (1 << n) - 1) << low
        low += n
    assert low == 32, sizes
    return out


def words(b, fields):
    """b in GU's byte order; fields = {offset: the bit sizes of a packed word}"""
    return b''.join(struct.pack('<I', word(b, i, fields.get(i, (32,)))) for i in range(0, len(b), 4))


def block(d, at, end, kind):
    """one block of the file in GU's byte order"""
    if kind not in FIELDS: raise ValueError('effect unit type %d: its fields are not known' % kind[1])
    b, fields = d[at:end], dict(FIELDS[kind])
    for p in CURVES.get(kind, CURVES[(3,)] if kind[0] == 3 else ()):
        if p + 4 > len(b): continue
        c = struct.unpack_from('>I' if p in WIDE else '>H', b, p)[0]
        if not c: continue
        fields[c] = CURVE
        if p == 0xB4: fields.update({c + 8 + 8 * i: HALVES for i in range(b[c])})      # start delays: {frame, 2 x u16}
    return words(b, fields)


def strip_width(b):
    """the greatest width of a strip's unit (GU's byte order): its size x its width, each a value or a curve"""
    width = 1
    for value, curve in ((0x28, 0x3A), (0x180, 0x1AA)):
        at = struct.unpack_from('<H', b, curve)[0]
        keys = struct.iter_unpack('<4x2f', b[at + 4:at + 4 + 12 * b[at]]) if at else [
            struct.unpack_from('<2f', b, value)]
        width *= max(abs(v) + abs(more) for v, more in keys)
    return width


def sheet(b):
    """A strip's unit (GU's byte order) as the sheet that looks like it (type 2, corners in floats: 0x9b6b10): upright
    on its foot and turned to the camera about its own axis (0xafcce8), whatever way the effect is turned, as in GU's
    own em037_00_002. Only for a straight strip that stands upright, which 3U's wide ones all do."""
    axis, along = b[0x1E0] & 15, b[0x1E1] & 15
    turn = tuple(round(x, 3) for x in struct.unpack_from('<6f', b, 0x1B0))
    up = (axis, *turn) in ((2,) + (0,) * 6, (5, 1.571) + (0,) * 5)          # +y, or -z turned a quarter about x
    if b[0x170:0x178] != bytes((4, 2, 0, 0, 0, 4, 0, 0)) or not up:
        raise ValueError('a strip %d wide that is not one upright line: GU draws %d at most' % (
            strip_width(b), STRIP_MAX))
    out = bytearray(b[:0x170] + bytes(0x80))
    out[6] |= 0x10                                  # without the effect's own turn (0xaeca60, 0xa5a128)
    out[0x51] ^= 2                                  # a strip's picture runs from its foot, a sheet's from its top
    # A strip is cut out of its texture in pixels (0xab956c), a sheet in fractions of it. The Volcano's fire clouds have
    # a texture of one 64 x 64 cloud and an EAN of three cells that size: as a strip the whole cloud, else a quarter.
    if struct.unpack_from('<f', b, 0x5C)[0]: out[0x130:0x170] = WHOLE.ljust(0x40, b'\0')
    struct.pack_into('<If', out, 0x1A0, 0x360044 | along << 8, 1.0)
    struct.pack_into('<I', out, 0x1B8, 5000)        # this and the ones: as in every sheet of both games
    struct.pack_into('<4f', out, 0x1E0, *[1.0] * 4)
    w, h = struct.unpack_from('<4f', b, 0x180), struct.unpack_from('<4f', b, 0x1E8)     # value, more, growth, more
    struct.pack_into('<8f', out, 0x1C0, *(x / 2 for x in w[:2] + h[:2] + w[2:] + h[2:]))
    for field, old, part in ((0x3A, 0x3A, 1), (0x42, 0x42, 1), (0x1B0, 0x1AA, 0.5), (0x1B4, 0x1E2, 0.5)):
        at = struct.unpack_from('<H', b, old)[0]
        if not at: continue
        curve = bytearray(b[at:at + 4 + 12 * b[at]])
        for i in range(8, len(curve), 12) if part != 1 else ():
            struct.pack_into('<2f', curve, i, *(x * part for x in struct.unpack_from('<2f', curve, i)))
        struct.pack_into('<H', out, field, len(out))
        out += curve + bytes(-len(curve) % 16)
    return bytes(out) + bytes(len(b) - len(out))


def efl(d):
    """a Wii U effect file (EFL) as GU's"""
    magic, version = struct.unpack_from('>II', d, 0)
    if magic != 0x004C4645 or version != EFL_WIIU: raise ValueError('not a Wii U MH3U effect file: %s' % d[:8].hex())
    n, emitters = struct.unpack_from('>HH', d, 0x10)
    table = 0x30 + 16 * n
    out = bytearray(words(d[:table + 4 * emitters], {}))
    struct.pack_into('<I', out, 4, EFL_GU)
    struct.pack_into('<HHI', out, 0x10, n, emitters, word(d, 0x14, NIBBLES))
    kinds = {}
    for i in range(n):
        for k in range(4):
            v = struct.unpack_from('>I', d, 0x30 + 16 * i + 4 * k)[0]
            low = v >> 24 if k < 2 else v >> 28
            kind = low if k < 2 else low | (v >> 24 & 15) << 4
            struct.pack_into('<I', out, 0x30 + 16 * i + 4 * k, (v & 0xFFFFFF) << 8 | kind)
            kinds[v & 0xFFFFFF] = [('time',), (1, low), (2,), (3, 8) if low == 8 else (3,)][k]
    kinds.update(zip(struct.unpack_from('>%dI' % emitters, d, table), [('emitter',)] * emitters))
    kinds.update(zip(struct.unpack_from('>4I', d, 0x20), [('time',), (3,), ('emitter',), ('bounds',)]))
    kinds.pop(0, None)
    starts = sorted(kinds) + [len(d) - 0x30]
    assert len(out) <= starts[0] + 0x30, 'the header runs into the first block'
    out += bytes(starts[0] + 0x30 - len(out))
    for at, end in zip(starts, starts[1:]):
        b = bytearray(block(d, at + 0x30, end + 0x30, kinds[at]))
        if kinds[at][0] == 1: struct.pack_into('<I', b, 0x18, struct.unpack_from('<I', b, 0x18)[0] & ~INTENSITY)
        if kinds[at] == (1, 1) and strip_width(b) > STRIP_MAX:
            b = sheet(b)
            for i in range(0x34, table, 16):
                if struct.unpack_from('<I', out, i)[0] >> 8 == at: out[i] = 2
        elif kinds[at] == (1, 1) and b[3] != 1: struct.pack_into('<H', b, 0x16, STRIP_EDGE)
        out += b
    return bytes(out)


def ean(d):
    """a Wii U texture animation (EAN) as GU's: entries {offset, frames, pivot, .., cell}, frames {x, y, w, h, UVs}"""
    magic, version, _, count = struct.unpack_from('>4I', d, 0)
    if magic != 0x004E4145 or version != EAN_VER:
        raise ValueError('not a Wii U MH3U texture animation: %s' % d[:8].hex())
    fields = {0x0C: (24, 8)}
    for e in range(0x10, 0x10 + 32 * (count >> 8), 32):
        at, frames = struct.unpack_from('>IH', d, e)
        fields.update({o: HALVES for o in (e + 4, e + 24, e + 28)})
        fields.update({0x10 + at + 24 * i + o: HALVES for i in range(frames) for o in (0, 4)})
    return words(d, fields)


def esq(d, order='>'):
    """The effects a monster's motions play (3DS 0x332e8c, the effect's side 0x334fcc / 0x335b60 / 0x333f48; order '<' =
    the 3DS's file): ({motion: [record]}, {motion: [(frame, joint, kind)]}), frames counted in the motion's own.
    Record: frame, ground (0 land, 1 water, 2 lava, None on all three), group (3 = the monster's own files, 36 = the
    common ones numbered at 0x163904), file, joint (-1 the model), mode (0 the units live in the joint's space, 1
    placed once, 2 follows the joint), part (of the joint: 0 position and rotation, 1 position, 2 rotation), flags (1 on
    the ground or water, 2 the body's rotation, 4 without the joint's scale, 0x10 / 0x20 / 0x40 only the x / y / z
    rotation, 0x80 ends with the motion), code (the class plays it itself, slot 39), pos, rot (degrees), scl, sound
    (bank, request; bank 32 = none). The second list is the feet: kind 1 / 2 step, 3 slide, 0 landing, 4 fall, 5 wing
    beat (0x16249c gives the common effects of a kind on each ground, 0x1635a8 their size on the monster)."""
    if struct.unpack_from(order + '2I', d) != (0x515345, ESQ_VER): raise ValueError('not an ESQ 0x20110217')
    at = struct.unpack_from(order + '7I', d, 8) + (len(d),)
    if any((b - a) % n for a, b, n in zip(at, at[1:], (60, 60, 60, 12, 60, 16, 2))): raise ValueError('ESQ sections')
    effects, feet = {}, {}
    for motion, row in enumerate(struct.unpack_from(order + '%dH' % ((at[7] - at[6]) // 2), d, at[6])):
        if row == 0xFFFF: continue
        *first, a, b, c, steps, always = struct.unpack_from(order + '5H5B', d, at[5] + 16 * row)
        for part, ground, n in ((0, 0, a), (1, 1, b), (2, 2, c), (4, None, always)):
            for i in range(first[part], first[part] + n):
                m, frame, group, file, joint, mode, bone, flags, code, *f = struct.unpack_from(
                    order + 'If2Hh2B2H9f2H', d, at[part] + 60 * i)
                if m != motion: raise ValueError('ESQ record of motion %d in the row of motion %d' % (m, motion))
                effects.setdefault(motion, []).append(dict(
                    frame=frame, ground=ground, group=group, file=file, joint=-1 if joint == 255 else joint, mode=mode,
                    part=bone, flags=flags, code=code, pos=f[:3], rot=f[3:6], scl=f[6:9], sound=tuple(f[9:])))
        for i in range(first[3], first[3] + steps):
            m, frame, joint, kind = struct.unpack_from(order + 'IfhH', d, at[3] + 12 * i)
            if m != motion: raise ValueError('ESQ step of motion %d in the row of motion %d' % (m, motion))
            feet.setdefault(motion, []).append((frame, -1 if joint == 255 else joint, kind))
    return effects, feet


# The common effects 3U starts for the kinds of a sequence's feet (0x335df4, table 0xb0511c)
FEET = {0: 0x5c, 1: 0x5e, 2: 0x5f, 3: 0x60, 4: 0x68, 5: 0x6b}
# GU's ground dust for 3U's common effects, as the PEL c id GU's monsters keep it under. From the 18 monsters both games
# have, at the same frame of the same motion: 5c 68 cm202_020, 5e 5f cm202_001, 6b cm202_021, 67 cm202_006, 69
# cm202_080; 60 (a sliding foot) is cm202_002 by its use, 66 (Qurupeco only) is 69 with one more element.
DUST = {0x5c: 5, 0x68: 5, 0x5e: 0, 0x5f: 0, 0x60: 2, 0x6b: 6, 0x67: 250, 0x66: 3000, 0x69: 3000}


def placed_as_3u(r, tail=None):
    """The bytes from +0x34 on of a PEL record for an esq() record: a GU record's (tail), else Capcom's for a joint
    record, with 3U's placement."""
    import efl4u2gu
    t = bytearray(0x34) + (tail or efl4u2gu.PEL_TAIL_LOCAL)
    t[0x36] = r['mode'] == 1            # placed once at its frame, else it follows the joint
    # turned with the joint, with the body (which is what a record on the model means), or not at all
    t[0x38] = 2 if r['part'] == 1 else int(r['flags'] & 2 > 0 or r['joint'] < 0)
    t[0x3a] = 0                         # plays out
    t[0x3c] = {0x10: 0, 0x20: 1, 0x40: 2}.get(r['flags'] & 0x70, 3)
    # on the ground (S): on 80 to 94 % of GU's ground dust records against 16 % of its monsters' own effects; Rathian's
    # wing-beat dust has it on a joint up to 318 units above the ground
    t[0x5c] = r['flags'] & 1
    t[0x86] = r['mode'] == 0            # its units in the joint's space
    if tail is None: t[0x48:0x4c] = b'\xff' * 4         # all its elements
    return bytes(t[0x34:])


def ground_colour(d):
    """A converted EFL that 3U multiplies by the ground's colour (header block +0x2c: bit 4, byte +0xe 1; 0x2701c0) with
    GU's mean dust colour at the same brightness instead, for the map's palette on its PEL record (ground_palette);
    None for any other."""
    import efl4u2gu
    head = 0x30 + struct.unpack_from('<I', d, 0x2c)[0]
    if head == 0x30 or not d[head] & 0x10 or d[head + 0xe] != 1: return None
    out = bytearray(d)
    for e in efl4u2gu.efl_parse(d)['ents']:
        unit = (e[1] >> 8) + 0x30
        level = struct.unpack_from('<f', d, unit + 0x20)[0] * max(d[unit + 0x48:unit + 0x4b]) / 255
        struct.pack_into('<f', out, unit + 0x20, level / efl4u2gu.DUST_LEVEL)
        for c in (unit + 0x48, unit + 0x4c): out[c:c + 3] = bytes(efl4u2gu.DUST_MEAN)
    return bytes(out)


def ground_palette(tail):
    """a PEL record's bytes from +0x34 on with GU's own dust's lerp to the map's palette"""
    t = bytearray(0x34) + tail
    struct.pack_into('<HHf', t, 0x64, 7, 0, 0.5)
    t[0x70], t[0x71], t[0x73] = 1, 3, 1
    return bytes(t[0x34:])


def dust(gu, step):
    """{3U common effect: (GU path, scale of 3U's 1.0, tail)} as GU monster `gu` has it; step: the 3U monster's own size
    of steps (0x1635a8), which stands for the size GU gives `gu`."""
    import arcdiff, efl4u2gu
    pel = {p: d for p, _, d in arcpack.read(efl4u2gu.gu_rom().read('/nativeNX/arc/enemy/%s.arc' % gu))[1]}[
        'effect\\pel\\em\\%sc' % gu]
    n, body = efl4u2gu.pel_lists(pel)[1]
    recs = {struct.unpack_from('<H', r, 0x30)[0]: (p, struct.unpack_from('<f', r, 0x20)[0] / step, r[0x34:])
            for p, _, r in arcdiff.pel_records(body, n)}
    return {k: recs[i] for k, i in DUST.items()}


def motion_effects(effects, frames, gu_of):
    """A monster's motion effects as GU's: ({list: PSL}, its PEL list-1 records in id order from 1). effects: esq()'s;
    frames: {motion list: [frame count of each slot, 0 = empty]}; gu_of(record): (GU's effect path, scale, the bytes
    from +0x34 on), or None to leave the record out. 3U starts an effect once, at a frame: one PSL frame, unless the
    record has been given a 'last' one."""
    import efl4u2gu
    ids, recs, tracks = {}, [], {}
    for lst, counts in frames.items():
        rows = []
        for i, n in enumerate(counts):
            slots, on = [], [0] * n
            for r in effects.get(100 * lst + i, ()) if n else ():
                got = gu_of(r)
                if not got or r['frame'] >= n: continue
                path, scl, tail = got
                key = path, tuple(scl), tail, r['joint'], tuple(r['pos']), tuple(r['rot'])
                if key not in ids:
                    ids[key] = len(ids) + 1
                    recs.append(efl4u2gu.pel_record(path, dict(r, id=ids[key], scl=scl, gu=bytes(0x34) + tail)))
                if ids[key] not in slots: slots.append(ids[key])
                for f in range(int(r['frame']), min(int(r.get('last', r['frame'])) + 1, n)):
                    on[f] |= 1 << slots.index(ids[key])
            if len(slots) > 32: raise ValueError('motion %d: %d effects, GU has 32 slots' % (100 * lst + i, len(slots)))
            runs = [(b, len(list(g))) for b, g in itertools.groupby(on)]
            rows.append((i, n, slots + [0] * (32 - len(slots)), runs) if slots else None)
        tracks[lst] = efl4u2gu.build_psl(rows, set(ids.values()))
    return tracks, recs


def selftest():
    """each file against the 3DS version's, where both have their blocks at the same places"""
    import collections
    count, seen = collections.Counter(), set()
    roots = [os.path.join(paths.DUMP_3DS, 'romfs'), os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe')]
    for name in sorted(os.listdir(os.path.join(roots[0], 'arc', 'enemy'))):
        two = []
        for root in roots:
            with open(os.path.join(root, 'arc', 'enemy', name), 'rb') as f:
                two.append({(p, t): d for p, t, d in arcpack.read(f.read())[1] if t in (T_EFL, T_EAN, T_ESQ)})
        for key in sorted(two[0].keys() & two[1].keys() - seen):
            a = two[0][key]
            seen.add(key)
            if key[1] == T_ESQ:
                count['sequences: ' + ('equal' if esq(a, '<') == esq(two[1][key]) else 'other')] += 1
                continue
            try: b = {T_EFL: efl, T_EAN: ean}[key[1]](two[1][key])
            except ValueError as e:
                print('%s: %s' % (key[0], e))
                continue
            if len(a) != len(b) or key[1] == T_EFL and (a[0x10:0x14] != b[0x10:0x14] or a[0x30:0x40] != b[0x30:0x40]):
                count['files with another layout'] += 1
                continue
            count['files'] += 1
            for i in range(8, len(a), 4):
                (x, y), (n, m) = zip(*(struct.unpack_from('<fI', d[i:i + 4] * 2) for d in (a, b)))
                same = 'equal' if n == m else 'rounding' if abs(x - y) <= 1e-5 * abs(x) else 'half or double' if \
                    2 * n == m or x and abs(abs(y / x - 1.25) - 0.75) < 1e-4 else 'other'
                count['words: ' + same] += 1
    for k, n in sorted(count.items()): print('%-28s %d' % (k, n))


if __name__ == '__main__':
    selftest()
