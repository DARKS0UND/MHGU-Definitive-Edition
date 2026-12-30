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

What a monster plays when is in its effect sequence (ESQ 0x20110217), which 4U and GU no longer have: esq() reads it.
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack, paths                               # noqa: E402

T_EFL, T_EAN, T_ESQ = 0x6D5AE854, 0x4E397417, 0x525BBF16
EFL_WIIU, EFL_GU, EAN_VER, ESQ_VER = 0x30120306, 0x20120306, 0x20120224, 0x20110217
HALVES, BYTES, NIBBLES, BITS = (16, 16), (8, 8, 8, 8), (4,) * 8, (1,) * 32
UNIT = {0: BYTES, 0x14: HALVES, 0x18: (4, 4, 4, 4, 1, 1, 1, 1, 4, 8), 0x38: HALVES, 0x3C: HALVES, 0x40: (8, 8, 16),
        0x44: HALVES}
INTENSITY = 0xF000                                  # unit +0x18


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
