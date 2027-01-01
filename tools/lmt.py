"""lmt.py : copy animations between MT LMT v67 motion lists (MH4U / MHGU, 32-bit; file offsets, relocated by the game
at load). Layout read off 4U em022 / em092 and GU em067_00 (tools/efl4u2gu.py lmt_events reads the same events):

  header      'LMT\\0', u16 version 67, u16 animation count, u32 animation offsets (0 = empty slot)
  animation   0x40 bytes: +0 track table, +4 track count, +8 frames, +0xc loop frame, +0x34 event block (0 = none)
  track       0x24 bytes: u8 buffer type, usage, joint type, bone id, f32 weight, +8 buffer size, +0xc buffer,
              +0x10 f32 reference frame[4], +0x20 bounds (0x20 bytes, 0 = none)
  event block 4 groups x 0x48 bytes: u16 remap[32], u32 count, u32 pointer to count x {u32 bits, u32 frames}
  usage       0 a bone's rotation, 1 its place, 2 its size, in its parent's frame; on bone 255 the rotation (3) and the
              place (4) of the monster's path
  keys        each with the frames to the next one. By buffer type: 1 (x y z) and 2 (rotation) = the reference value
              alone; 4 = u16 x3 + u16 frames, value = bounds[4:] + bounds[:4] x v / 65535; 5 = the same in u8 / 255; 6 =
              u64, x y z w 14-bit signed / 4095 from bit 42 down, frames from bit 56; 7 = u32, x y z w 7-bit from bit 21
              down, bounded, frames from bit 28; 11 / 12 / 13 = u32, x / y / z = bits 0..13, w = 14..27, bounded, the
              other two their bounds' minimum, frames from bit 28; 14 = 48-bit, x y z w 11-bit, bounded, frames from bit
              44; 15 = 40-bit, the same in 9-bit, frames from bit 36; in 14 and 15 the bits of y and z that lie in the
              lower word are their high ones (S: within a few codes of the reference). Checked: every track's frames
              sum to the animation's - 1, and its first key equals the reference value

  tracks(d, i), keys(track, frames) -> animation i's tracks, a track's value at every frame
  build(anims) -> a new motion list from such values
  splice(dst, src, [(src index, dst index)]) -> dst with those animations of src appended (dst slots must be empty)
  grow(dst, n) -> dst rebuilt with n slots (the new ones empty), for a splice past its last slot
  with_tracks(dst, src, [(src index, dst index)]) -> dst rebuilt, those animations with src's tracks and dst's event block
  from_wiiu(d) -> MH3U's Wii U motion list (big-endian, already version 67) as a GU one. MH3U's 3DS lists are version
      66: the same animations, but rotation keys of types 11..13 without bounds, so the Wii U files are the source
"""
import struct

import numpy as np

ANIM, TRACK, BOUNDS, GROUP, GROUPS = 0x40, 0x24, 0x20, 0x48, 4
# bytes per swapped unit of a key buffer, by buffer type. Checked on em001 / em003 / em012 against the 3DS lists: types
# 4..7 are the same keys byte for byte, 11 / 12 the same rotations within the 3DS keys' rounding (0.0014)
KEY_UNIT = {4: 2, 5: 1, 6: 8, 7: 4, 11: 4, 12: 4, 13: 4}


def anims(d):
    assert d[:4] == b'LMT\0' and struct.unpack_from('<H', d, 4)[0] == 67, 'not an LMT v67'
    n = struct.unpack_from('<H', d, 6)[0]
    return list(struct.unpack_from('<%dI' % n, d, 8))


def blocks(d, o):
    """an animation's data: [(offset, size)] of its header, track table, buffers, bounds, event block and lists"""
    out = [(o, ANIM)]
    tr, tc = struct.unpack_from('<II', d, o)
    if tc:
        out.append((tr, TRACK * tc))
    for k in range(tc):
        t = tr + TRACK * k
        size, buf = struct.unpack_from('<II', d, t + 8)
        if buf: out.append((buf, size))
        bnd = struct.unpack_from('<I', d, t + 0x20)[0]
        if bnd: out.append((bnd, BOUNDS))
    ev = struct.unpack_from('<I', d, o + 0x34)[0]
    if ev:
        out.append((ev, GROUP * GROUPS))
        for g in range(GROUPS):
            cnt, ptr = struct.unpack_from('<II', d, ev + GROUP * g + 0x40)
            if ptr and cnt: out.append((ptr, 8 * cnt))
    for a, s in out:
        assert 0 < a and a + s <= len(d), 'pointer out of the file'
    return out


def _view(d, o):
    """the animation as offset-free content (for the copy check)"""
    tr, tc = struct.unpack_from('<II', d, o)
    head = bytearray(d[o:o + ANIM]); head[0:4] = bytes(4); head[0x34:0x38] = bytes(4)
    v = [bytes(head)]
    for k in range(tc):
        t = bytearray(d[tr + TRACK * k:tr + TRACK * (k + 1)])
        size, buf = struct.unpack_from('<II', t, 8)
        bnd = struct.unpack_from('<I', t, 0x20)[0]
        t[0xc:0x10] = bytes(4); t[0x20:0x24] = bytes(4)
        v += [bytes(t), d[buf:buf + size] if buf else b'-', d[bnd:bnd + BOUNDS] if bnd else b'-']
    ev = struct.unpack_from('<I', d, o + 0x34)[0]
    if ev:
        for g in range(GROUPS):
            grp = bytearray(d[ev + GROUP * g:ev + GROUP * (g + 1)])
            cnt, ptr = struct.unpack_from('<II', grp, 0x40)
            grp[0x44:0x48] = bytes(4)
            v += [bytes(grp), d[ptr:ptr + 8 * cnt] if ptr else b'-']
    return v


def track(d, b):
    """the track at offset b: type, usage, bone, buf, ref, bounds"""
    bt, us, _, bid, _, bs, bo = struct.unpack_from('<BBBBfII', d, b)
    bnd = struct.unpack_from('<I', d, b + 0x20)[0]
    return dict(type=bt, usage=us, bone=bid, buf=d[bo:bo + bs], ref=struct.unpack_from('<4f', d, b + 0x10),
                bounds=struct.unpack_from('<8f', d, bnd) if bnd else None)


def tracks(d, i):
    """(frames of animation i, its tracks)"""
    tr, tc, nf = struct.unpack_from('<IIi', d, anims(d)[i])
    return nf, [track(d, tr + TRACK * k) for k in range(tc)]


def keys(t, nframes):
    """a track's value at every frame (nframes x 4)"""
    bt, b, B, ref = t['type'], t['buf'], t['bounds'], t['ref']
    vals, fr = [], []
    if bt in (1, 2) or not b:
        return np.tile(ref, (nframes, 1))
    if bt == 4:
        for i in range(len(b) // 8):
            x = struct.unpack_from('<4H', b, 8 * i)
            vals.append([B[4 + j] + B[j] * x[j] / 65535 for j in range(3)] + [1.0]); fr.append(x[3])
    elif bt == 5:
        for i in range(len(b) // 4):
            x = b[4 * i:4 * i + 4]
            vals.append([B[4 + j] + B[j] * x[j] / 255 for j in range(3)] + [1.0]); fr.append(x[3])
    elif bt == 6:
        for i in range(len(b) // 8):
            v = struct.unpack_from('<Q', b, 8 * i)[0]
            c = [(v >> (42 - 14 * k)) & 0x3fff for k in range(4)]
            vals.append([(x - 0x4000 if x & 0x2000 else x) / 4095 for x in c]); fr.append(v >> 56)
    elif bt == 7:
        for i in range(len(b) // 4):
            v = struct.unpack_from('<I', b, 4 * i)[0]
            vals.append([B[4 + j] + B[j] * ((v >> (21 - 7 * j)) & 127) / 127 for j in range(4)]); fr.append(v >> 28)
    elif bt == 14:
        for i in range(len(b) // 6):
            k = int.from_bytes(b[6 * i:6 * i + 6], 'little')
            c = (k & 0x7ff, (k >> 11 & 0x1f) << 6 | k >> 16 & 0x3f, (k >> 22 & 0x3ff) << 1 | k >> 32 & 1,
                 k >> 33 & 0x7ff)
            vals.append([B[4 + j] + B[j] * c[j] / 2047 for j in range(4)]); fr.append(k >> 44)
    elif bt == 15:
        for i in range(len(b) // 5):
            x = b[5 * i:5 * i + 5]
            c = (x[0] << 1 | x[1] & 1, (x[1] & 0xfe) << 1 | x[2] & 3, (x[2] & 0xfc) << 1 | x[3] & 7,
                 (x[3] & 0xf8) << 1 | x[4] & 15)
            vals.append([B[4 + j] + B[j] * c[j] / 511 for j in range(4)]); fr.append(x[4] >> 4)
    elif bt in (11, 12, 13):
        c = bt - 11
        for i in range(len(b) // 4):
            v = struct.unpack_from('<I', b, 4 * i)[0]
            q = list(B[4:7]) + [B[7] + B[3] * ((v >> 14) & 0x3fff) / 16383]
            q[c] = B[4 + c] + B[c] * (v & 0x3fff) / 16383
            vals.append(q); fr.append(v >> 28)
    else:
        raise SystemExit('LMT buffer type %d not decoded' % bt)
    assert sum(fr) == nframes - 1, (bt, sum(fr), nframes)
    at = np.cumsum([0] + fr[:-1])
    V = np.array(vals)
    out = np.array([np.interp(np.arange(nframes), at, V[:, j]) for j in range(V.shape[1])]).T
    if bt not in (4, 5):
        out /= np.linalg.norm(out, axis=1, keepdims=True)
    return out


def _reduced(v, tol, longest):
    """the frames of v (frames x n) to keep so that a straight line between two of them misses none by more than tol"""
    keep = [0]
    while keep[-1] < len(v) - 1:
        a = keep[-1]
        b = a + 1
        while b + 1 < len(v) and b + 1 - a <= longest:
            s = np.arange(1, b + 1 - a)[:, None] / (b + 1 - a)
            if np.abs(v[a] + (v[b + 1] - v[a]) * s - v[a + 1:b + 1]).max() > tol: break
            b += 1
        keep.append(b)
    return keep


def places(v, tol=0.1):
    """places (frames x 3) as a key buffer of type 4, left out where a line stays within tol, and its bounds"""
    at = _reduced(v, tol, 65535)
    low, span = v.min(0), np.ptp(v, 0)
    codes = np.rint((v[at] - low) / np.where(span > 0, span, 1) * 65535).astype(int).tolist()
    return b''.join(struct.pack('<4H', *c, n) for n, c in zip(np.diff(at + [at[-1]]).tolist(), codes)), \
        struct.pack('<8f', *span, 0, *low, 0)


def build(anims_, turn_tol=0.0005, place_tol=0.1):
    """a motion list: for each slot None, or (frames, the path's end, {(usage, bone): values at every frame}), rotations
    as unit quaternions x y z w whose sign does not jump, the rest as x y z. No loop, no events. What stands still
    becomes a reference value (types 1 and 2), the rest keys of types 4 and 6, left out where a line between their
    neighbours stays within turn_tol (a quaternion's part) or place_tol."""
    out = bytearray(b'LMT\0' + struct.pack('<HH', 67, len(anims_)) + bytes(4 * len(anims_)))

    def put(data):
        out.extend(bytes(-len(out) % 16))
        out.extend(data)
        return len(out) - len(data)

    for i, a in enumerate(anims_):
        if not a: continue
        frames, end, values = a
        table = b''
        for (usage, bone), v in values.items():
            turn = usage in (0, 3)
            assert len(v) == frames, (i, usage, bone)
            tol = turn_tol if turn else place_tol
            kind, buf, size, bounds = 2 if turn else 1, 0, 0, 0
            if np.abs(v - v[0]).max() > tol:
                if turn:
                    kind = 6
                    at = _reduced(v, tol, 255)
                    codes = (np.rint(v[at] * 4095).astype(int) & 0x3FFF).tolist()
                    data = b''.join(struct.pack('<Q', n << 56 | x << 42 | y << 28 | z << 14 | w)
                                    for n, (x, y, z, w) in zip(np.diff(at + [at[-1]]).tolist(), codes))
                else:
                    kind = 4
                    data, limits = places(v, tol)
                    bounds = put(limits)
                buf, size = put(data), len(data)
            ref = list(v[0]) + ([] if turn else [1.0])
            table += struct.pack('<4Bf2I4fI', kind, usage, 0, bone, 1.0, size, buf, *ref, bounds)
        lists = [put(struct.pack('<2I', 0, frames)) for _ in range(GROUPS)]
        events = put(b''.join(bytes(64) + struct.pack('<2I', 1, p) for p in lists))
        at = put(table)
        head = struct.pack('<2I2i8f5I', at, len(values), frames, -1, *end, 0, 0, 0, 0, 1, 0x800000, events, 0, 0, 0)
        struct.pack_into('<I', out, 8 + 4 * i, put(head[:ANIM]))
    out.extend(bytes(-len(out) % 16))
    for i, a in enumerate(anims_):              # every track reads back as it was given
        if not a: continue
        blocks(out, anims(out)[i])
        n, back = tracks(out, i)
        for t, ((usage, bone), v) in zip(back, a[2].items()):
            off = np.abs(keys(t, n)[:, :v.shape[1]] - v).max()
            assert off < (4 * turn_tol if usage in (0, 3) else 2 * place_tol), (i, usage, bone, off)
    return bytes(out)


def splice(dst, src, pairs):
    out = bytearray(dst)
    sa, da = anims(src), anims(dst)
    for si, di in pairs:
        assert sa[si] and not da[di], (si, di, 'source empty or target slot used')
        reloc = {}
        for a, s in sorted(set(blocks(src, sa[si]))):
            out += bytes(-len(out) % 16)
            reloc[a] = len(out)
            out += src[a:a + s]
        o = reloc[sa[si]]
        tr, tc = struct.unpack_from('<II', src, sa[si])
        if tc: struct.pack_into('<I', out, o, reloc[tr])
        for k in range(tc):
            t = reloc[tr] + TRACK * k
            buf, bnd = struct.unpack_from('<I', out, t + 0xc)[0], struct.unpack_from('<I', out, t + 0x20)[0]
            if buf: struct.pack_into('<I', out, t + 0xc, reloc[buf])
            if bnd: struct.pack_into('<I', out, t + 0x20, reloc[bnd])
        ev = struct.unpack_from('<I', src, sa[si] + 0x34)[0]
        if ev:
            struct.pack_into('<I', out, o + 0x34, reloc[ev])
            for g in range(GROUPS):
                p = reloc[ev] + GROUP * g + 0x44
                ptr = struct.unpack_from('<I', out, p)[0]
                if ptr and struct.unpack_from('<I', out, p - 4)[0]: struct.pack_into('<I', out, p, reloc[ptr])
        struct.pack_into('<I', out, 8 + 4 * di, o)
    out += bytes(-len(out) % 16)
    res = bytes(out)
    for si, di in pairs:                       # every copied animation reads back the same through its new pointers
        assert _view(res, anims(res)[di]) == _view(src, sa[si]), (si, di)
        blocks(res, anims(res)[di])
    for i, o in enumerate(da):                 # the destination's own animations are untouched
        if o: assert _view(res, o) == _view(dst, o), i
    return res


def grow(dst, n):
    """dst rebuilt with n animation slots (n >= its count; the new ones empty), every animation's parts copied in order:
    a GU list that lacks a 4U list's last slots, before splice fills them (Red Khezu's bank 2: GU 76 slots, 4U 91)"""
    da = anims(dst)
    assert n >= len(da), (n, len(da))
    out = bytearray(dst[:4] + struct.pack('<HH', 67, n) + bytes(4 * n))

    def put(data):
        out.extend(bytes(-len(out) % 16))
        at = len(out)
        out.extend(data)
        return at

    for i, o in enumerate(da):
        if not o: continue
        a = put(dst[o:o + ANIM])
        struct.pack_into('<I', out, 8 + 4 * i, a)
        tr, tc = struct.unpack_from('<II', dst, o)
        if tc:
            t0 = put(dst[tr:tr + TRACK * tc])
            struct.pack_into('<I', out, a, t0)
            for k in range(tc):
                t = t0 + TRACK * k
                size, buf = struct.unpack_from('<II', out, t + 8)
                bnd = struct.unpack_from('<I', out, t + 0x20)[0]
                if buf: struct.pack_into('<I', out, t + 0xc, put(dst[buf:buf + size]))
                if bnd: struct.pack_into('<I', out, t + 0x20, put(dst[bnd:bnd + BOUNDS]))
        ev = struct.unpack_from('<I', dst, o + 0x34)[0]
        if ev:
            e0 = put(dst[ev:ev + GROUP * GROUPS])
            struct.pack_into('<I', out, a + 0x34, e0)
            for g in range(GROUPS):
                cnt, ptr = struct.unpack_from('<II', dst, ev + GROUP * g + 0x40)
                if ptr and cnt: struct.pack_into('<I', out, e0 + GROUP * g + 0x44, put(dst[ptr:ptr + 8 * cnt]))
    out.extend(bytes(-len(out) % 16))
    res = bytes(out)
    ra = anims(res)
    assert len(ra) == n and not any(ra[len(da):])
    for i, o in enumerate(da):                  # every animation reads back the same through its new pointers
        if not o: continue
        blocks(res, ra[i])
        assert _view(res, ra[i]) == _view(dst, o), i
    return res


def _track_keys(d, o):
    """an animation's tracks as (usage, joint type, bone)"""
    tr, tc = struct.unpack_from('<II', d, o)
    return [d[tr + TRACK * k + 1:tr + TRACK * k + 4] for k in range(tc)]


def with_tracks(dst, src, pairs):
    """dst rebuilt from its parts: the animations of pairs [(src index, dst index)] take src's tracks (table, buffers, bounds), everything else stays dst's, event blocks too.
    Nothing of the replaced tracks is left behind. The same motion in two forms: frames, loop and track keys must be equal (asserted). For a monster whose motions the other game
    stores finer, Capcom's conversion of the same animation (Tidal Najarala: 4U 7-bit quaternions, GU 11-bit)."""
    sa, da = anims(src), anims(dst)
    use = {}
    for si, di in pairs:
        assert sa[si] and da[di], (si, di, 'empty slot')
        assert src[sa[si] + 8:sa[si] + 16] == dst[da[di] + 8:da[di] + 16], (si, di, 'frames or loop differ')
        assert _track_keys(src, sa[si]) == _track_keys(dst, da[di]), (si, di, 'track keys differ')
        use[di] = si
    out = bytearray(dst[:8 + 4 * len(da)])

    def put(data):
        out.extend(bytes(-len(out) % 16))
        at = len(out)
        out.extend(data)
        return at

    for i, o in enumerate(da):
        if not o: continue
        tab, so = (src, sa[use[i]]) if i in use else (dst, o)
        a = put(dst[o:o + ANIM])
        struct.pack_into('<I', out, 8 + 4 * i, a)
        tr, tc = struct.unpack_from('<II', tab, so)
        if tc:
            t0 = put(tab[tr:tr + TRACK * tc])
            struct.pack_into('<I', out, a, t0)
            for k in range(tc):
                t = t0 + TRACK * k
                size, buf = struct.unpack_from('<II', out, t + 8)
                bnd = struct.unpack_from('<I', out, t + 0x20)[0]
                if buf: struct.pack_into('<I', out, t + 0xc, put(tab[buf:buf + size]))
                if bnd: struct.pack_into('<I', out, t + 0x20, put(tab[bnd:bnd + BOUNDS]))
        ev = struct.unpack_from('<I', dst, o + 0x34)[0]
        if ev:
            e0 = put(dst[ev:ev + GROUP * GROUPS])
            struct.pack_into('<I', out, a + 0x34, e0)
            for g in range(GROUPS):
                cnt, ptr = struct.unpack_from('<II', dst, ev + GROUP * g + 0x40)
                if ptr and cnt: struct.pack_into('<I', out, e0 + GROUP * g + 0x44, put(dst[ptr:ptr + 8 * cnt]))
    out.extend(bytes(-len(out) % 16))
    res = bytes(out)
    ra = anims(res)
    tracks = lambda v, n: v[1:1 + 3 * n]        # _view: header, 3 entries per track, then the event groups
    for i, o in enumerate(da):                  # every animation reads back through its new pointers
        if not o: continue
        blocks(res, ra[i])
        vr, vd = _view(res, ra[i]), _view(dst, o)
        n = struct.unpack_from('<I', dst, o + 4)[0]
        assert vr[0] == vd[0] and vr[1 + 3 * n:] == vd[1 + 3 * n:], (i, 'header or events changed')
        want = _view(src, sa[use[i]]) if i in use else vd
        assert tracks(vr, n) == tracks(want, n), (i, 'tracks')
    return res


def from_wiiu(d):
    ver, n = struct.unpack_from('>HH', d, 4)
    if d[:4] != b'\0TML' or ver != 67: raise SystemExit('not a Wii U LMT v67 (%r, version %d)' % (d[:4], ver))
    out, done = bytearray(d), bytearray(len(d))

    def swap(o, size, unit=4):
        assert o + size <= len(d) and size % unit == 0, 'LMT: %#x bytes at %#x' % (size, o)
        for a in range(o, o + size, unit): out[a:a + unit] = d[a:a + unit][::-1]
        done[o:o + size] = b'\1' * size

    u32 = lambda o: struct.unpack_from('>I', d, o)[0]
    swap(0, 4); swap(4, 4, 2); swap(8, 4 * n)
    for o in filter(None, struct.unpack_from('>%dI' % n, d, 8)):
        swap(o, ANIM)
        for t in range(u32(o), u32(o) + TRACK * u32(o + 4), TRACK):
            swap(t, TRACK)
            kind, size, buf, bounds = u32(t) & 0xFF, u32(t + 8), u32(t + 0xC), u32(t + 0x20)
            if buf:
                if kind not in KEY_UNIT: raise SystemExit('LMT: buffer type %d not supported' % kind)
                swap(buf, size, KEY_UNIT[kind])
            if bounds: swap(bounds, BOUNDS)
        ev = u32(o + 0x34)
        for g in range(ev, ev + GROUP * GROUPS if ev else 0, GROUP):
            swap(g, 0x40, 2); swap(g + 0x40, 8)
            if u32(g + 0x44): swap(u32(g + 0x44), 8 * u32(g + 0x40))
    assert not any(b for b, k in zip(d, done) if not k), 'LMT: bytes no structure names'
    return bytes(out)
