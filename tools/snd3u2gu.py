"""snd3u2gu.py : MH3U monster and map sound effects -> MHGU, from the Wii U version (48 kHz waves; the 3DS's are the
same sounds at 8..22 kHz, cut shorter).

  import: snd3u2gu.monster_entries(spec), area_entries(..) -> [(arc path, type hash, data)] in GU arc order
          (tools/snd4u2gu.py's writers)

Formats, all big-endian. Every field's width was read off 58 monsters against the 3DS version's little-endian tables
(3170 bank entries, 5650 requests):

- wave: DSPW 0x617b0c47 (v1) -> GU 0x79c47b59, both mono Nintendo DSP-ADPCM: the data is copied. 'DSPW', 1, u32 file
  size, u32 0x20, 0, 0, u32 channels, u32 samples, then Nintendo's DSP header @0x20 (samples, nibbles, rate, u16 loop,
  u16 format, ..., s16 coef[16] @0x3c), data @0x80.
- bank: SBKR 0x15d782fb v2 -> GU's v4 of the same type, as 4U's but in GU's field order already. Group flags are the 4U
  word's fields from the top bit down (1 bit, count 10 bits, category 4 bits, the bit 4U and GU call 0x8000 / 0x800).
  The group's last word: 0, or the sum of its waves' weights (byte 4) where one of them is drawn each time (maps only).
- request: SRQR 0x1bcc4966 v5 = GU's version and entry; its header lacks GU's word 7. A request names its wave by the
  bank group (u16 at 30: right for 3012 of 3068 requests in 3U, 18531 of 19094 in GU) and the key (byte 2). w4's low
  half is 10 on most of a GU monster's own requests, 0 in all of 3U's.
- distance curves (w14 / w15) index a game-wide table (3U sound/initial.scsr, GU sound\\initial): CURVE.
- level: Rathian is about 5 dB louder in GU than in 3U (medians of wave + bank + request + curve: voices -13.2 / -18.8,
  the rest -13.9 / -17.8): LEVEL_DB.
- sound call: MSS 0x6e171a6e v0x20110404 -> GU 0x10ebe843. 3U: 2048-entry motion table, records numbered by motion
  (000, 100, 200 = the three motion lists); GU: 512 entries, record key = list * 1000 + motion. A command = u8[2] id, u8
  count, u8 0, count x u32 argument type, the arguments (ARG bytes each). (C, 0x424cb4) 0x160 = request, joint, a flag
  for a random second request; GU's 0x163 with mode 2 does the same without it.
- placed sounds of a map area: .mse v0x20110320 -> tools/snd_area.py's SES. A record starts its request again and again
  while the camera is inside its radius (0 = everywhere), after `period` ms and up to `extra` more (C, 3U 0x3b1894, GU
  0x4d4dbc). Its bank arc is arc/sound/se/map/NN/mNN_aAAd.arc, AA = the file's area number.
"""
import math, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arcpack, snd4u2gu as S, snd_area

T3 = dict(WAVE=0x617B0C47, BANK=0x15D782FB, REQ=0x1BCC4966, CALL=0x6E171A6E)
MSS_V3 = 0x20110404
LEVEL_DB = 5.0
# 3U curve set -> (GU set, dB): GU's closest curve over 0..25000 units among the sets its monsters use, and the gain
# that lines them up. Where they fade out, 3U / GU: 0x38 10000 / 10000, 0x39 15000 / 13000, 0x3a 9000 / 8000, 0x4d
# 20000 / 18000, 0x19f (the part break, one request) 12000 / 6000, 4 (small monsters) 15000 / 13000
CURVE = {4: (0x2F, 2.4), 0x38: (0x3F, -1.3), 0x39: (0x2F, -3.3), 0x3A: (0x2E, -1.3), 0x4D: (0x42, 1.2),
         0x19F: (0x2A, -0.6),
         # the maps': the same over 0..12000 units among the sets of GU's map sounds
         0x28: (0x47, -6.5), 0x29: (0x48, -4.1), 0x2A: (0x4F, -4.8), 0x2B: (0x4E, -5.5), 0x2C: (0x4B, -6.5),
         0x2D: (0x49, -5.6), 0x2E: (0x4B, -7.8), 0x190: (0x4A, 1.1)}
# the Wii U's own bank groups: 200 = a subwoofer layer on the footsteps' keys, 100 = the roar's four surround channels
SPEAKER_GROUPS = (100, 200)
ARG = {1: 1, 2: 1, 3: 2, 6: 2, 7: 4, 0xB: 4}
GU_CALLS = {(0x63, 1), (0x5E, 1), (0x40, 1), (1, 0)}     # every command of GU's 139 enemy sound calls but one


def wave_parse(d):
    magic, ver, size, _, _, _, ch, samples = struct.unpack_from('>4s7I', d, 0)
    n, _, rate, loop, fmt = struct.unpack_from('>IIIHH', d, 0x20)
    if (magic, ver, size, ch, n, loop, fmt) != (b'DSPW', 1, len(d), 1, samples, 0, 0):
        raise SystemExit('DSPW: header not supported: %s' % d[:0x30].hex(' ', 4))
    data = d[0x80:0x80 + S.dsp_data_bytes(samples)]
    assert len(data) == S.dsp_data_bytes(samples), 'DSPW: data cut short'
    return dict(samples=samples, rate=rate, coefs=struct.unpack_from('>16h', d, 0x3C), data=data, flags=b'\1\0\0\1')


def _swap(a, fields):
    out = bytearray(a)
    for o, n in fields: out[o:o + n] = a[o:o + n][::-1]
    return bytes(out)


BANK_FIELDS = [(o, 2) for o in (12, 14, 16, 32, 34, 36, 38, 58, 60, 64, 66)] + [(24, 4), (28, 4)]
REQ_FIELDS = [(o, 2) for o in (0, 14, 16, 18, 28, 30, 32)] + [(4 * w, 4) for w in (1, 2, 6, 9, 10, 11, 12, 13, 14, 15,
                                                                                   16, 21)]


def bank_parse(d):
    """a v2 bank as snd4u2gu.bank_parse's dict, its entries' attributes already GU's"""
    magic, ver, nrec, nent, x = struct.unpack_from('>4s4I', d, 0)
    if (magic, ver) != (b'RKBS', 2): raise SystemExit('bank: %r version %d' % (magic, ver))
    recs = []
    for i in range(nrec):
        gid, f, start, v = struct.unpack_from('>HHII', d, 0x14 + 12 * i)
        assert not f >> 15 and not v >> 24, 'bank group flags'
        recs.append((gid, (f >> 5 & 0x3FF) << 1 | (0x0800 if f & 1 else 0), start, (f >> 1 & 0xF) << 24 | v))
    p = 0x14 + 12 * nrec
    ents = []
    for _ in range(nent):
        e = d.index(b'\0', p)
        a = _swap(d[e + 5:e + 81], BANK_FIELDS)
        assert struct.unpack_from('>I', d, e + 1)[0] == T3['WAVE'], a.hex()
        assert a[2] in (0, 2, 8, 10) and a[74:] == b'\0\0', a.hex()
        ents.append((d[p:e].decode('ascii'), a[:2] + b'\0' + a[3:])); p = e + 81
    assert p + 8 * x == len(d), 'bank: size'
    return dict(recs=recs, ents=ents, tail=[struct.unpack_from('>f', d, p + 8 * i)[0] for i in range(x)])


def bank_build(b, rename):
    keep = [r for r in b['recs'] if r[0] not in SPEAKER_GROUPS]
    ents = []
    recs = []
    for gid, f, start, v in keep:
        recs.append((gid, f, len(ents), v))
        ents += b['ents'][start:start + (f & 0x7FF) // 2]
    # the tail: one level per category, the speaker groups' categories (10, 15) come last
    cats = sorted({v >> 24 for _, _, _, v in b['recs']})
    tail = [t for c, t in zip(cats, b['tail']) if c in {v >> 24 for _, _, _, v in keep}]
    assert len(cats) == len(b['tail']), 'bank: %d categories, %d levels' % (len(cats), len(b['tail']))
    out = [struct.pack('<4s4I', b'SBKR', 4, len(recs), len(ents), len(tail))] + [struct.pack('<HHII', *r) for r in recs]
    out += [rename(p).encode('ascii') + b'\0' + struct.pack('<I', S.TG['WAVE']) + a for p, a in ents]
    return b''.join(out + [struct.pack('<fI', t, i) for i, t in enumerate(tail)])


def req_parse(d):
    magic, ver, n = struct.unpack_from('>4s2I', d, 0)
    stab, end = struct.unpack_from('>II', d, 0x1C)
    if (magic, ver, stab) != (b'RQRS', 5, 0x30 + 132 * n): raise SystemExit('request: %r version %d' % (magic, ver))
    strs = []
    while True:
        o = struct.unpack_from('>I', d, stab + 4 * len(strs))[0]
        if not stab < o < end or (strs and o <= stab + 4 * len(strs)): break
        strs.append(d[o:d.index(b'\0', o)].decode('ascii'))
        if stab + 4 * len(strs) >= struct.unpack_from('>I', d, stab)[0]: break
    return dict(ents=[d[0x30 + 132 * i:0x30 + 132 * (i + 1)] for i in range(n)], strs=strs)


def req_words(e, db):
    """a request's first 22 words, with GU's distance curve and `db` louder"""
    w = list(struct.unpack('<22I', _swap(e, REQ_FIELDS)[:88]))
    assert w[17] == w[18] == w[19] == 0 and w[14] == w[15], e.hex(' ', 4)
    if w[14] != 0xFFFFFFFF:
        if w[14] not in CURVE: raise SystemExit('request %d: no GU curve for 3U set %#x' % (w[0] & 0xFFFF, w[14]))
        w[14], g = CURVE[w[14]]
        w[15] = w[14]
        db += g
    for j in (9, 10):
        if S.u2f(w[j]) > -96.0: w[j] = S.f2u(S.u2f(w[j]) + db)
    return w


def req_ent_gu(e):
    w = req_words(e, LEVEL_DB)
    assert w[4] & 0xFFFF == 0, e.hex(' ', 4)
    w[4] |= 10
    w[20] = 0                       # 1..3 on the Wii U, not in the 3DS file; 0 in GU's enemy requests but three
    return struct.pack('<22I', *w) + S.GU_TAIL


def call_parse(d):
    """[(motion, u16 +6, {frame: [command bytes, little-endian]})] of a Wii U sound call"""
    if d[:4] != b'\0SSM' or struct.unpack_from('>I', d, 4)[0] != MSS_V3:
        raise SystemExit('sound call: %s' % d[:8].hex())
    n = struct.unpack_from('>H', d, 8)[0]
    pairs = [struct.unpack_from('>II', d, 0x1010 + 8 * i) for i in range(n)]
    out = []
    for (k, o), end in zip(pairs, [x for _, x in pairs[1:]] + [len(d)]):
        r = d[o:end]
        rid, count, w6, w8, _ = struct.unpack_from('>IHHII', r, 0)
        assert (rid, w8) == (k, 0xFFFFFFFF), ('sound call record', k)
        frames = {}
        for frame, x in (struct.unpack_from('>II', r, 16 + 8 * i) for i in range(count)):
            m = struct.unpack_from('>H', r, x + 2)[0]
            for co in struct.unpack_from('>%dI' % m, r, x + 4):
                c = x + co
                types = struct.unpack_from('>%dI' % r[c + 2], r, c + 4)
                a, body = c + 4 + 4 * len(types), b''
                for t in types:
                    body += r[a:a + ARG[t]][::-1]; a += ARG[t]
                frames.setdefault(frame, []).append(r[c:c + 4] + struct.pack('<%dI' % len(types), *types) + body)
        out.append((k, w6, frames))
    return out


def command(cid, *args):
    """a sound call command: its id, (argument type, value) .."""
    return struct.pack('<HBB%dI' % len(args), cid, len(args), 0, *(t for t, _ in args)) + b''.join(
        v.to_bytes(ARG[t], 'little') for t, v in args)


def play(request, joint):
    return command(0x163, (3, request), (6, joint), (3, 2))


def when(var, value, n):
    """runs the next n - 1 commands when the monster's condition `var` (GU slot 282) is `value`, else skips them"""
    return command(0x140, (11, var), (11, value), (7, n))


def arguments(c):
    """(id, values) of a command"""
    out, a = [], 4 + 4 * c[2]
    for t in struct.unpack_from('<%dI' % c[2], c, 4):
        out.append(int.from_bytes(c[a:a + ARG[t]], 'little')); a += ARG[t]
    return c[0] | c[1] << 8, out


def call_build(recs):
    """3U records -> a GU sound call, and the commands GU has no handler for: [(motion, frame, command)]"""
    lost, out = [], []
    for k, w6, frames in recs:
        keep = {}
        for f, cmds in frames.items():
            for c in cmds:
                cid, a = arguments(c)
                if cid == 0x160 and not a[2]: c = play(a[0], a[1])
                if (c[0], c[1]) in GU_CALLS: keep.setdefault(f, []).append(c)
                else: lost.append((k, f, c))
        out.append((k // 100 * 1000 + k % 100, w6, keep))
    n = len(out)
    assert n <= 512
    head = struct.pack('<4sIHBBI', b'MSS\0', S.MSS_GU, n, 0, 1, 0)
    head += struct.pack('<512H', *range(n), *[0xFFFF] * (512 - n))
    return S.call_bytes(head, out), lost


def level(b, cat):
    """a bank's level for a category: they stand at its end, in the categories' order"""
    return b['tail'][sorted({v >> 24 for _, _, _, v in b['recs']}).index(cat)]


def lend(b, r, F, voices):
    """adds requests of other monsters' sound arcs to a parsed bank and request list, and their waves to F. The waves go
    into the bank's voices (category 1), the other bank's level into the request's volume.
    voices = {new request number: (sound arc, its request)}"""
    arcs, keys = {}, {}
    free = sorted({*range(128)} - {a[71] for _, a in b['ents']} - {e[2] for e in r['ents']})    # r names lost waves too
    j = next(i for i, g in enumerate(b['recs']) if g[3] >> 24 == 1)
    for new, (arc, rid) in sorted(voices.items()):
        if arc not in arcs:
            with open(arc, 'rb') as f: arcs[arc] = arcpack.read(f.read())[1]
        vb = bank_parse(next(d for _, t, d in arcs[arc] if t == T3['BANK']))
        vr = req_parse(next(d for _, t, d in arcs[arc] if t == T3['REQ']))
        e = bytearray(next(e for e in vr['ents'] if struct.unpack_from('>H', e, 0)[0] == rid))
        _, f, start, v = next(g for g in vb['recs'] if g[0] == struct.unpack_from('>H', e, 30)[0])
        path, a = next(x for x in vb['ents'][start:start + (f & 0x7FF) // 2] if x[1][71] == e[2])
        gid, n, first, own = b['recs'][j]
        if path not in keys:
            if not free: raise SystemExit('%s: no key left in the bank for %s' % (arc, path))
            key = keys[path] = free.pop(0)
            b['ents'].insert(first + (n & 0x7FF) // 2, (path, a[:71] + bytes([key] * 3) + a[74:]))
            b['recs'][j] = gid, n + 2, first, own
            b['recs'][j + 1:] = [(g, f, s + 1, v) for g, f, s, v in b['recs'][j + 1:]]
            F[path, T3['WAVE']] = next(d for p, t, d in arcs[arc] if (p, t) == (path, T3['WAVE']))
        struct.pack_into('>HB', e, 0, new, keys[path])
        struct.pack_into('>H', e, 30, gid)
        for o in (36, 40):
            db = struct.unpack_from('>f', e, o)[0]
            if db > -96.0: struct.pack_into('>f', e, o, db + 20 * math.log10(level(vb, v >> 24) / level(b, 1)))
        r['ents'].append(bytes(e))


def monster_entries(spec, log):
    """GU arc entries of a 3U monster's sounds: call, waves, bank, request. spec: name (log), snd (its Wii U sound arc),
    call (the records of its Wii U sound call, call_parse), bank (3U bank path the requests use), pg_wave / pg_bank /
    pg_call (GU paths), voices (`lend`, optional)."""
    src = arcpack.read(open(spec['snd'], 'rb').read())[1]
    F = {(p, t): d for p, t, d in src}
    rename = lambda p: spec['pg_wave'] + p.rsplit('\\', 1)[1]
    b = bank_parse(F[(spec['bank'], T3['BANK'])])
    req = [d for (p, t), d in F.items() if t == T3['REQ']]
    assert len(req) == 1, spec['snd']
    r = req_parse(req[0])
    lend(b, r, F, spec.get('voices', {}))
    bank = bank_build(b, rename)
    own = r['strs'].index(spec['bank'])
    parts = S.bank_parse(bank)
    keys = {(g, a[71]) for g, f, s, _ in parts['recs'] for _, _, a in parts['ents'][s:s + (f & 0x7FF) // 2]}
    ents, dropped = [], []
    for e in r['ents']:
        rid, idx = struct.unpack_from('>H', e, 0)[0], struct.unpack_from('>i', e, 84)[0]
        key = struct.unpack_from('>H', e, 30)[0], e[2]
        if key not in keys: dropped.append(rid); continue
        assert idx in (own, 0, -1), (rid, idx)
        g = bytearray(req_ent_gu(e))
        struct.pack_into('<I', g, 84, 0)        # GU string 0 = his own bank, whatever 3U bank the request named
        ents.append(bytes(g))
    strs = [spec['pg_bank'], S.PG_COMMON]
    call, lost = call_build(spec['call'])
    waves = []
    for p, _, _ in parts['ents']:
        if p not in waves: waves.append(p)
    W = {rename(p): d for (p, t), d in F.items() if t == T3['WAVE']}
    out = [(spec['pg_call'], S.TG['CALL'], call)] + [(p, S.TG['WAVE'], S.gu_wave(wave_parse(W[p]))) for p in waves]
    out += [(spec['pg_bank'], S.TG['BANK'], bank), (spec['pg_bank'], S.TG['REQ'], S.req_file(ents, strs))]
    log.append('%s sound: %d waves, %d requests (without a wave in 3U, left out: %s), %d sound call records; commands '
               'GU lacks, left out: %s' % (spec['name'], len(waves), len(ents), dropped, len(spec['call']),
                                           sorted({('%#x' % (c[0] | c[1] << 8), k) for k, _, c in lost})))
    return out


# GU's words of a map's requests which 3U's lack (C: the Dunes' and the Misty Peaks'): the low half of w4, the others.
# A placed sound's, and those of an object that breaks. w6 = how many play at once: 2 on 430 of the 525 placed sounds of
# GU's maps, 1 on most of the Wii U's, which starts its falls (1.3 to 3 s) again every second. G what GU does at the
# limit; with 2 there is no gap either way
PLACED = 0x1E, {1: 1, 5: 0x11E, 6: 2, 16: 0xA, 17: 0x10, 19: 0x10000, 20: 1, 27: 0xFFFF0003}
BROKEN = 0x23, {1: 0, 5: 0x164, 16: 0, 17: 0x60000000, 18: 0x20, 20: 0, 27: 0}
# The Misty Peaks in both games: ten placed sounds are 4.6 dB louder in GU, as its monsters (LEVEL_DB); its three
# areas with objects that break, 8.4 dB
BROKEN_DB = 8.4
MAP_LEVEL = 0.7943282                       # -2 dB, the one level of GU's map banks


def placed_parse(d):
    """a Wii U area's .mse: [(request, shape, type, radius, period, extra, points)]. Type 1 = a sound, 3 = a zone with
    the echo of that number. Bit 0 of the flag = off: older ones, where the Wii U plays better waves"""
    magic, ver, n = struct.unpack_from('>4s2I', d, 0)
    if (magic, ver) != (b'\0ESM', 0x20110320): raise SystemExit('placed sounds: %s' % d[:8].hex())
    out = []
    for i in range(n):
        o = struct.unpack_from('>I', d, 20 + 8 * i)[0]
        _, request, shape, count, kind, flag, radius, period, extra = struct.unpack_from('>HH4BfHH', d, o)
        if flag & 1: continue
        if kind not in (1, 3): raise SystemExit('placed sounds: record %d has type %d' % (i, kind))
        points = [struct.unpack_from('>4f', d, o + 84 + 16 * j) for j in range(count)]
        out.append((request, shape, kind, radius, period, extra, points))
    return out


def area_entries(arc, mse, broken, folder, area):
    """GU arc entries of a 3U area's sounds: waves, bank, requests, placed sounds. arc, mse = the area's Wii U files,
    broken = the requests of its objects that break, folder and area = the host's names (m05d, m05a07d), whose paths the
    stage's loader asks for. What nothing plays stays out; a quiet area gets the list of placed sounds alone, empty, as
    GU's m02 areas 8 and 12"""
    own, placed = 'sound\\se\\map\\%s\\%s\\' % (folder, area), placed_parse(mse)
    path = {1: own + 'snd_' + area, 3: 'sound\\se\\map\\%s\\snd_%s' % (folder, folder)}
    F = {(p, t): d for p, t, d in arcpack.read(arc)[1]}
    b, r = (f(next(d for (_, t), d in F.items() if t == T3[k])) for f, k in ((bank_parse, 'BANK'), (req_parse, 'REQ')))
    asked = {struct.unpack_from('>H', e, 0)[0]: e for e in r['ents']}
    key = lambda i: (struct.unpack_from('>H', asked[i], 30)[0], asked[i][2])
    waved = {(gid, a[71]) for gid, f, start, _ in b['recs'] for _, a in b['ents'][start:start + (f & 0x7FF) // 2]}
    for p in [p for p in placed if p[2] == 1 and p[0] in asked and key(p[0]) not in waved]:     # the Volcano's area 3
        print('%s: placed sound %d has no wave in MH3U either: left out' % (area, p[0]))
        placed.remove(p)
    used = {**{r[0]: (PLACED, LEVEL_DB) for r in placed if r[2] == 1}, **{r: (BROKEN, BROKEN_DB) for r in broken}}
    if set(used) - set(asked): raise SystemExit('%s: no request %s' % (area, sorted(set(used) - set(asked))))
    keys = {key(i) for i in used}
    recs, ents, gain = [], [], {}
    for gid, f, start, v in b['recs']:
        group = b['ents'][start:start + (f & 0x7FF) // 2]
        mine = [(p, a) for p, a in group if (gid, a[71]) in keys]
        if not mine: continue
        if v & 0xFFFFFF: mine = group           # it draws one of its waves, by weights that add up to this word
        recs.append((gid, f & 0x800 | 2 * len(mine), len(ents), v & 0xFFFFFF))
        for p, a in mine:       # the loudest wave of a key at full volume as GU's, the rest of the level in the request
            top = max(x[5] for _, x in mine if x[71] == a[71])
            gain[gid, a[71]] = 20 * math.log10(level(b, v >> 24) * top / 127 / MAP_LEVEL)
            ents.append((p, a[:5] + bytes([round(a[5] * 127 / top)]) + a[6:]))
    if keys - set(gain): raise SystemExit('%s: no wave for %s' % (area, sorted(keys - set(gain))))
    rename = lambda p: own + 'wav\\' + p.rsplit('\\', 1)[1]
    waves = {rename(p): F[p, T3['WAVE']] for p, _ in ents}
    assert len(waves) == len({p for p, _ in ents}), 'two waves of one name'
    reqs = []
    for i, ((low, words), db) in sorted(used.items()):
        e = asked[i]
        w = req_words(e, db + gain[struct.unpack_from('>H', e, 30)[0], e[2]]) + list(struct.unpack('<11I', S.GU_TAIL))
        for j, x in {**words, 4: i << 16 | low, 21: 0}.items(): w[j] = x
        reqs.append(struct.pack('<33I', *w))
    out = [(p, S.TG['WAVE'], S.gu_wave(wave_parse(d))) for p, d in waves.items()]
    if reqs:
        out += [(path[1], S.TG['BANK'], bank_build(dict(recs=recs, ents=ents, tail=[MAP_LEVEL]), rename)),
                (path[1], S.TG['REQ'], S.req_file(reqs, [path[1]]))]
    calls = [dict(index=i, path=path[kind], pts=points,
                  w=[request << 16 | i, shape | len(points) << 8 | kind << 16, S.f2u(radius), extra << 16 | period])
             for i, (request, shape, kind, radius, period, extra, points) in enumerate(placed)]
    return out + [('sound\\call\\map\\%s\\%s' % (folder, area), snd_area.T_SESG, snd_area.ses_build_gu(calls))]
