"""stage3u.py : the map data of MH3U in the shapes the MH4U map tools read (tools/stage4u2gu.py and the builders on it).

  stage3u.py unpack MAP        dump/3u/mNN_unpacked, for stage4u2gu.set_source
  stage3u.py selftest          Misty Peaks (3U map 12 = GU map 4): our words and links against Capcom's own

3U's 3DS stage files have 4U's formats (MOD 0xe6, MRL 0x20, SDL 0x15, SBC), so unpack() only lays them out; the
textures are the Wii U version's where it has the same path (2 or 4 times the size). The rest is 3U's own:
  areas       the files number the areas otherwise than the map 3U draws; GU's area number is the drawn one, as in
              Capcom's Deserted Island (routes3u.DRAWN)
  collision   other group words: groups_gu()
  exits       in the code: the stage structs' lists, 52 bytes {target, f32 pos[3], radius, height, 0 x3, f32 arrival
              in the target area [3], angle}
  points      camp, fishing and gathering spots are loose files, pop/mNNN_00000R_{c,f,r}_pop.pop (R = 0 Low, 2 High,
              4 G; c the camp's, f fixed, r random), XFS version 15 with version 16's layout. Both games test a
              gathering point the same way (3U 0x54722c, GU 0x319278): a cylinder, half its height above the point
  fish        lists in the code by spot, rank and bait: fishing()
  sounds      placed ones in sound/call/map, their banks in arc/sound/se/map: sounds(), echoes(), BREAK_SOUND
"""
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack
import efl3u2gu
import paths
import quest3u
import sbc
import sis
import stage4u2gu as s4
import tex
import xfs

T_TEX, T_REVERB = 0x241f5deb, 0x232e228c
STAGES = 0x5aebf4                    # literals of the stage structs, 12 bytes apart, map 1 first
AMBIENCE = 0xbeb6ec                  # a map's areas -> requests {u8 above water, u8 under it}, map 1 first
THEME, JINGLE = 0xb02ed0, 0xb02eec   # a map's two requests in quest.stq, u8 by map
UNPACKED = os.path.join(paths.DUMP_3U, 'm%02d_unpacked')


def arcs(m):
    """[(arc name, its 3DS bytes, its Wii U bytes)] of map m"""
    out = []
    folder = os.path.join('arc', 'stage', 'm%02d' % m)
    wiiu = os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe', folder)
    for f in sorted(os.listdir(os.path.join(paths.DUMP_3DS, 'romfs', folder))):
        with open(os.path.join(paths.DUMP_3DS, 'romfs', folder, f), 'rb') as a, open(os.path.join(wiiu, f), 'rb') as b:
            out.append((f[:-4], a.read(), b.read()))
    return out


def unpack(m):
    """map m's entries as files <arc>/<path>.<type>; returns the folder. Textures and, as they are cut for them, effects
    (EFL, EAN) are the Wii U's, but for the cube maps and its few other texture formats"""
    root = UNPACKED % m
    for name, d3, dw in arcs(m):
        wiiu = {(p, t): d for p, t, d in arcpack.read(dw)[1] if t in (efl3u2gu.T_EFL, efl3u2gu.T_EAN) or
                t == T_TEX and d[12] == 1 and d[13] in tex.FMT_WIIU}
        for p, t, d in arcpack.read(d3)[1]:
            f = os.path.join(root, name, *p.split('\\')) + '.%08x' % t
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, 'wb') as out:
                out.write(wiiu.get((p, t), d))
    return root


# ------------------------------------------------------------------ collision

# Ground type (3U word 2 low byte -> GU word 1 low byte), dry and in shallow water. In both games it is the number of a
# footstep bank, whose name says what it is (C: the Wii U's arc/sound/se/map/map_NN.arc snd_FSnn_<name>, GU's
# arc/player/com/fs/NN.arc). Matched by name, as in GU's Misty Peaks and Deserted Island at the same spots (C); where
# Capcom chose per spot there (gravel, wet grass, dead leaves) the name decides. GU has no cracked soil (0x11: rock lies
# there in its Dunes, S), lotus leaf (0x17) or bog (0x14).
GROUND = {0x00: 0x00, 0x01: 0x0b, 0x02: 0x03, 0x03: 0x04, 0x04: 0x02, 0x05: 0x01, 0x07: 0x24, 0x0b: 0x08, 0x0c: 0x09,
          0x0d: 0x07, 0x0e: 0x0a, 0x0f: 0x0c, 0x11: 0x0a, 0x12: 0x2b, 0x13: 0x09, 0x14: 0x19, 0x15: 0x10, 0x16: 0x0f,
          0x17: 0x10, 0x18: 0x12, 0x19: 0x13, 0x20: 0x1a, 0x24: 0x1d, 0x28: 0x22, 0x2d: 0x09, 0x2e: 0x02}
WATER = {0x02: 0x06, 0x03: 0x04, 0x06: 0x06, 0x08: 0x11, 0x09: 0x0e, 0x0a: 0x06, 0x0b: 0x2b, 0x0d: 0x06, 0x0f: 0x0e,
         0x12: 0x2b, 0x14: 0x1d, 0x15: 0x06, 0x16: 0x0f, 0x31: 0x06}
SURFACE = {0x00: 0x06, 0x06: 0x06}     # the surface of shallow water, over its floor
W0 = 0x02000000                      # bit 25 of every GU / 4U group word 0 (3U: bit 30)
EDGE = 0x40000437                    # 3U: the monsters' drop edge above a ledge


def _number(w):
    """bits 8.. of a 3U group's word 3 are one bit per number, GU's word 1 holds the number itself in bits 16.."""
    return (w[3] >> 8).bit_length() << 16


def ground_words(w):
    """GU's words 0..2 of a 3U ground group"""
    if w[2] & 0x8000 or w[1] not in (0, 2, 4):           # no standing; the sea bed, a deep fall
        return W0, 0, 0x2002 if w[1] == 2 else 0x2000
    kind, table = w[2] & 0xFF, {4: SURFACE, 2: WATER, 0: GROUND}[w[1]]
    if kind not in table:
        raise ValueError('3U ground type %#x, %s, has no GU type (stage3u.py GROUND / WATER)' % (
            kind, 'in water' if w[1] else 'dry'))
    return W0, (w[2] >> 8 & 7) + 1 << 24 | _number(w) | (w[3] & 3) << 8 | table[kind], w[1] or 1


def wall_words(w, ledge):
    """GU's words 0..2 of a 3U wall group. Word 0: who passes (bit 0 camera, 1 hunters, 2 monsters, 5 companions: the
    masks of 0x9578a4, 0x95777c, 0x957730; projectiles 3U bit 10, monster shell 0x9f4918, 4U and GU bit 6, 4U 0x9aad8c).
    3U's word 1: 8 = hunters climb it (0x959f00), 0x100 = a horn gets stuck in it (0x762b2c).
    `ledge`: hunters step up it (3U has no mark, GU word 2 = 0x400)"""
    if w[0] == EDGE:
        return W0 | 0x4F7, 0, 0x10001
    kind = 0x408 if w[1] & 8 else 0x400 if ledge else 0x10000000 if w[1] & 0x100 else 1
    return W0 | w[0] & 0x3F | (w[0] >> 10 & 1) << 6, _number(w) | (GROUND[w[2] & 0xFF] if w[1] & 8 else 0), kind


def groups_gu(groups, wall, ledges=()):
    """sbc's group records (32 bytes) with GU's words. `ledges`: the 3U words 0 that are ledges on this area"""
    b = bytearray(groups)
    for o in range(0, len(b), 32):
        w = struct.unpack_from('<4I', b, o)
        words = wall_words(w, w[0] in ledges) if wall else ground_words(w)
        struct.pack_into('<8I', b, o, *words, 0, 0, 0, sbc.GU_GROUP_W6, 0)
    return bytes(b)


# ------------------------------------------------------------------ links, camp

def _struct(m):
    exe = quest3u.code()
    word = lambda a: struct.unpack_from('<I', exe, a - 0x100000)[0]
    return exe, word, word(STAGES + 12 * (m - 1))


def exits(m):
    """{file area: [(target file area, pos, radius, height, arrival pos in the target, angle)]}"""
    exe, word, st = _struct(m)
    out = {}
    for a in range(word(st)):
        out[a], p = [], word(word(st + 0xC) + 4 * a)
        while p and word(p) != 0xFFFF00FF:
            v = struct.unpack_from('<I5f12x3fI', exe, p - 0x100000)
            out[a].append((v[0], v[1:4], v[4], v[5], v[6:9], v[9]))
            p += 52
    return out


def whole_map(m):
    """(width of the drawn whole map, {file area: (x, z) of its centre on it})"""
    exe, word, st = _struct(m)
    n, table = word(st), word(st + 4)
    return struct.unpack_from('<f', exe, word(st + 8) - 0x100000)[0], {
        a: struct.unpack_from('<2f', exe, table + 4 * n + 24 * a - 0x100000) for a in range(n)}


def starts(m):
    """{file area: (pos, angle)}: where hunters start in it (0x647c70), the camp's at a quest's start, the others' when
    a random start picks the area"""
    exe, word, st = _struct(m)
    recs = [word(word(st + 4) + 4 * a) for a in range(word(st))]
    return {a: (struct.unpack_from('<3f', exe, r + 8 - 0x100000), word(r + 0x18)) for a, r in enumerate(recs)}


def _pop(m, rank, kind):
    """records of one pop file, [] when the map has none"""
    f = os.path.join(paths.DUMP_3DS, 'romfs', 'pop', 'm%03d_%06d_%s_pop.pop' % (m, rank, kind))
    if not os.path.exists(f): return []
    with open(f, 'rb') as h:
        d = bytearray(h.read())
    if struct.unpack_from('<H', d, 4)[0] != 15: raise ValueError('%s: XFS version is not 15' % f)
    struct.pack_into('<H', d, 4, 16)                     # the same layout as version 16, which xfs reads
    recs = xfs.parse(bytes(d))['PopEditData'].get('mpArray') or []
    return recs if isinstance(recs, list) else [recs]


_f32 = lambda u: struct.unpack('<f', struct.pack('<I', u))[0]
_pos = lambda o: struct.unpack('<3f', o['pos'].to_bytes(16, 'little')[:12])
_turn = lambda deg: round(deg / 360 * 65536) & 0xFFFF


# 3U's camp and hideout spots (0x5456a4) -> GU's SIS point kinds, by the places of both in the Misty Peaks: the supply
# box (1, blue on GU's camp pictures), the delivery box (2, red), the Melynx hideout (15). A spot to fish from (5) is
# two GU points: where the hunter stands and faces (10), and the water in front (11), where GU puts the fish (0x4fed98)
SPOTS = {6: 1, 10: 2, 7: 15}
BEDS, BED_SIZE = 0xc407a0, (130.0, 300.0)            # the beds' places by map (GU's kind 0, the tent on its pictures)
CAST, POOL_SIZE = 265.0, (300.0, 200.0)                  # GU's own fishing spots: distance to the water, its size


def sis_files(m, amap, water):
    """{GU area: its SIS}: hunters' start, camp spots, exits and arrivals. amap = {file area: GU area}, areas left out
    are closed; water = {file area: height of the water a hunter fishes in}"""
    exe = quest3u.code()
    start, links = starts(m), exits(m)
    sec = {a: ([], [], [], []) for a in amap}
    point = lambda pos, kind, angle, r, h: struct.pack('<4f2H2f', 0.0, *pos, kind, angle, r, h)
    arrival = lambda pos, source, angle: struct.pack('<4f2BH', 0.0, *pos, 0, source, angle)
    *bed, angle = struct.unpack_from('<3fI', exe, BEDS + 16 * (m - 1) - 0x100000)
    sec[0][0].append(point(bed, 0, angle, *BED_SIZE))
    sec[0][2].append(arrival(start[0][0], 0xFF, start[0][1]))
    for o in _pop(m, 0, 'c') + _pop(m, 0, 'f'):
        a, kind, pos, size = o['area'], o['param_flag'][0], _pos(o), (_f32(o['param_r']), _f32(o['param_height']))
        if a not in amap: continue
        if kind in SPOTS:
            sec[a][0].append(point(pos, SPOTS[kind], 0, *size))
        elif kind == 5:
            t = math.radians(_f32(o['vec_y']))
            sec[a][0].append(point(pos, 10, _turn(_f32(o['vec_y'])), *size))
            pool = pos[0] + CAST * math.sin(t), water[a], pos[2] + CAST * math.cos(t)
            sec[a][0].append(point(pool, 11, 0, *POOL_SIZE))
    for a in amap:
        for to, pos, r, h, there, angle in links[a]:
            if to not in amap: continue
            sec[a][1].append(struct.pack('<4f2BH2f', 0.0, pos[0], pos[1] + h / 2, pos[2], 0, amap[to], 0, r, h))
            sec[to][2].append(arrival(there, amap[a], angle))
    return {g: sis.write({'head': struct.pack('<3f2H', *start[a][0], 0, start[a][1]), 'sec': sec[a]})
            for a, g in amap.items()}


GATHER = {0: 0, 3: 2, 4: 3}                          # kinds of gathering points, 3U -> GU: by hand, mining, bugs
RANKS = (0, 2, 4)
LISTS_FIXED, LISTS_RANDOM = 0xc17a18, 0xc17a54       # per map: the item lists {u16 %, u16 item} .. 0xffff
# GU's icon = the look: 1..12 the groups of the item model, 21 / 22 a common / a rare bug, 0 nothing. 3U's model id + 1
# is that number for the plants, bones and ore (0..9); 14 / 15 = the hive
ICONS = {**{i: i + 1 for i in range(10)}, 12: 21, 13: 21, 14: 11, 15: 12, 16: 22, 17: 22, 255: 0}


def gathering(m, amap, n):
    """(GU's IPS for n areas, its item lists of (fixed, random) points: [[Low, High, G] each as (%, 3U item)]). GU has
    one set of points for all ranks, the item lists alone change. 3U's places are the same at every rank too, but Low
    lacks a few (they take High's list there, as GU's own hidden areas do), and some looks and pick counts of Low
    differ: they are High's"""
    exe = quest3u.code()
    word = lambda a: struct.unpack_from('<I', exe, a - 0x100000)[0]

    def items(table, i):
        o, out = word(word(table + 4 * m) + 4 * i) - 0x100000, []
        while exe[o:o + 2] != b'\xff\xff':
            out.append(struct.unpack_from('<2H', exe, o))
            o += 4
        return out

    lists = [], []

    def index(k, table, nums):
        row = [items(table, i) for i in nums]
        if row not in lists[k]: lists[k].append(row)
        return lists[k].index(row)

    limit = lambda c: 255 if c == 65535 else c
    byte = lambda o: (limit(o['param_pick_cnt']), limit(o['param_abs_cnt']), GATHER[o['param_flag'][0]])
    fixed, sets, found = [[] for _ in range(n)], [[] for _ in range(n)], {}
    for k, rank in enumerate(RANKS):
        for o in _pop(m, rank, 'f'):
            if o['param_flag'][0] in GATHER and o['area'] in amap:
                found.setdefault((o['area'], _pos(o)), {})[k] = o
    for (a, pos), ranks in found.items():
        o = ranks[1]
        i = index(0, LISTS_FIXED, [ranks.get(k, o)['param_pick_type'][0] for k in range(3)])
        fixed[amap[a]].append(struct.pack('<B3x5f2H4BI', i, *pos, _f32(o['param_r']), _f32(o['param_height']), 0,
                                          _turn(_f32(o['vec_y'])), *byte(o), ICONS[o['param_model_id']], 0))
    for low, high, g in zip(*(_pop(m, rank, 'r') for rank in RANKS), strict=True):
        if high['area'] not in amap: continue
        spots = [struct.pack('<5f8x', *_pos(p), _f32(p['r']), _f32(p['h'])) for p in high['point'] if p['flag']]
        pops = [struct.pack('<6B', p['num'], index(1, LISTS_RANDOM, [r['data_no'] for r in rs]), limit(p['pick_cnt']),
                            limit(p['abs_cnt']), GATHER[p['pick_type']], ICONS[p['model_type']])
                for p, *rs in ((h, l, h, x) for l, h, x in zip(low['pop'], high['pop'], g['pop'])) if p['flag']]
        sets[amap[high['area']]].append((spots, pops))
    return s4.ips_build(n, (s4.ips_pack_points(fixed), _nested([[x for x, _ in a] for a in sets]),
                            _nested([[y for _, y in a] for a in sets]))), lists


# where one fishes: {(map, file area): (its lists Low, High, G, {GU's bait: 3U's list for it})}. In 3U 0x1e2230 puts
# five fish in the water, each drawn from the spot's list, and 0x1dfc50 draws anew by the bait. GU's baits are 1
# Goldenfish, 2 Burst and 3 Sushifish Bait (0x48d930); it has no Whetfish or Tuna Bait
FISH = {(2, 9): (0xc4bff4, {1: 0xc4bf5c, 2: 0xc4bf68, 3: 0xc4bf48})}
FISH_RANKS = 0b01011, 0b00100, 0b10000       # GU's fish ranks (quest file +0x2e: 0, 1, 3 Low, 2 High, 4 G) as bits
GOLD_FISH = 254, 1037, 1040                  # Small Goldenfish, Silverfish, Goldenfish


def fishing(m, amap):
    """[(GU area, bait, ranks as bits, [(%, 3U item, 0 = no fish)])] of map m's fishing spots. Bait 4 = GU's Palicoes
    that only catch golden fish, which 3U has not: the golden ones of the spot"""
    exe, out = quest3u.code(), []

    def fish(at):
        at, got = at - 0x100000, []
        while exe[at] != 255:
            got.append(struct.unpack_from('<2I', exe, at))
            at += 8
        return got

    for (stage, a), (lists, baits) in FISH.items():
        if stage != m: continue
        for ranks, at in zip(FISH_RANKS, struct.unpack_from('<3I', exe, lists - 0x100000)):
            out += [(amap[a], 0, ranks, fish(at)), (amap[a], 4, ranks, [f for f in fish(at) if f[1] in GOLD_FISH])]
        out += [(amap[a], bait, 0b11111, fish(at)) for bait, at in baits.items()]
    return out


def _nested(areas):
    """an IPS section 2 / 3: per area a table of its sets, each {offset, count} from the section's start"""
    tab, body, base = b'', b'', 8 * len(areas)
    for sets in areas:
        tab += struct.pack('<2I', base + len(body), len(sets))
        at, sub, recs = base + len(body) + 8 * len(sets), b'', b''
        for s in sets:
            sub += struct.pack('<2I', at + len(recs), len(s))
            recs += b''.join(s)
        body += sub + recs
    return tab + body


def ground_colours(m):
    """{file area: RGB bytes of its ground}, which 3U multiplies into its dust (C: 0x648188 reads area record +0x20)"""
    exe, word, s = _struct(m)
    return {a: struct.pack('>I', word(word(word(s + 4) + 4 * a) + 0x20))[:3] for a in range(word(s))}


def temperatures(m):
    """{file area: GU's number for its heat or cold}: area record +0x2c counts 1 hot, 2 cold, 3 very hot, 4 very cold
    (C: the Tundra has 2 and 4, the Volcano 1 and 3), GU 1 hot, 2 very hot, 3 cold, 4 very cold"""
    exe, word, s = _struct(m)
    return {a: (0, 1, 3, 2, 4)[word(word(word(s + 4) + 4 * a) + 0x2c)] for a in range(word(s))}


def _streams(path):
    """{request: (.mca path, dB)} of a 3U stream list (STRQ; a request's number is the low half of its first word)"""
    folder = os.path.join(paths.DUMP_3DS, 'romfs', 'sound', 'bgm')
    with open(os.path.join(folder, path), 'rb') as f:
        d = f.read()
    n, requests = struct.unpack_from('<II', d, 8)
    names, out = [struct.unpack_from('<I', d, 0x18 + 36 * i)[0] for i in range(n)], {}
    for o in range(0x18 + 36 * n, 0x18 + 36 * n + 100 * requests, 100):
        stream = struct.unpack_from('<I', d, o + 92)[0]
        if stream == 0xffffffff: continue
        name = d[names[stream]:d.index(b'\0', names[stream])].decode('ascii').replace('\\', '/')
        out[struct.unpack_from('<H', d, o)[0]] = (os.path.join(paths.DUMP_3DS, 'romfs', name + '.mca'),
                                                  struct.unpack_from('<f', d, o + 36)[0])
    return out


def music(m):
    """({file area: its sound}, the jingle that opens a quest, the theme of a fight), each as (.mca path, dB). The 3DS's
    files: Capcom's own two channels of the Wii U's six, at the same rate. An area has a second sound for under water"""
    exe, word, s = _struct(m)
    area, quest = _streams('ambient/m%02d_d/amb_map%02d_d.stq' % (m, m)), _streams('quest/quest.stq')
    row = word(AMBIENCE + 4 * (m - 1)) - quest3u.BASE
    return ({a: area[exe[row + 2 * a]] for a in range(word(s))}, quest[exe[JINGLE + m - quest3u.BASE]],
            quest[exe[THEME + m - quest3u.BASE]])


def breakables(m):
    """{file area: [(durability, dust position, dust scale, [(capsule, radius, p0, p1)])]} in the order of the area's
    -k00.. schedulers. Struct +0x14 = four pointers per area to 48-byte records: +8 the shapes, +0xe u16 durability
    (C: GU's kowareObjData of the Misty Peaks has 7 of its 8 values), +0x18 dust position, +0x28 its scale. A shape is
    44 bytes: +4 1 = capsule, +0x10 radius, +0x14 and +0x20 its two ends"""
    (exe, word, s), out = _struct(m), {}
    floats = lambda a, n: struct.unpack_from('<%df' % n, exe, a - quest3u.BASE)
    for a in range(word(s)):
        for q in filter(None, (word(word(s + 0x14) + 16 * a + 4 * k) for k in range(4))):
            shapes, at = [], word(q + 8)
            while word(at) != 0xffff:
                shapes.append((word(at + 4), floats(at + 0x10, 1)[0], floats(at + 0x14, 3), floats(at + 0x20, 3)))
                at += 44
            out.setdefault(a, []).append((word(q + 0xc) >> 16, floats(q + 0x18, 3), floats(q + 0x28, 1)[0], shapes))
    return out


# The request of its area's sound bank a breakable plays, by its index there (C, 3U 0x2d3894: a switch by map and file
# area)
BREAK_SOUND = {(2, 1): (10,), (2, 4): (10, 10, 10), (2, 6): (4, 3, 3, 4), (2, 9): (60,),
               (3, 5): (4,), (3, 6): (3, 3), (3, 9): (3,), (3, 10): (4, 5)}


def sounds(m, a):
    """the Wii U's sound arc and list of placed sounds (.mse) of file area a. The 3DS has fewer of both"""
    out = []
    for path in ('arc/sound/se/map/%02d/m%02d_a%02dd.arc', 'sound/call/map/%02d/m%02d_a%02dd.mse'):
        with open(os.path.join(paths.DUMP_WIIU, 'base/content/nativeCafe', path % (m, m, a)), 'rb') as f:
            out.append(f.read())
    return out


def echoes(m):
    """[(how much of it is heard, seconds it lasts)] of the Wii U's reverb presets of map m. An area takes the preset of
    its number on the map (C, 0xbeb900 and 0x88bdbc)"""
    with open(os.path.join(paths.DUMP_WIIU, 'base/content/nativeCafe/arc/sound/se/map/map_%02d.arc' % m), 'rb') as f:
        d, = [d for _, t, d in arcpack.read(f.read())[1] if t == T_REVERB]
    if d[:4] != b'RVER': raise ValueError('map %d: reverb presets %r' % (m, d[:4]))
    at = range(12, 12 + 164 * struct.unpack_from('>H', d, 6)[0], 164)
    return [(struct.unpack_from('>f', d, o + 160)[0], struct.unpack_from('>f', d, o + 140)[0]) for o in at]


def selftest():
    """the Misty Peaks, 3U map 12 = GU map 4 with the same area numbers: the links and camp of our SIS against GU's"""
    sys.path.insert(0, paths.GU_PY)
    from romfs import RomFS
    d = RomFS(paths.GU_ROMFS).read('/nativeNX/loc/arc/stage/map_com/m04.arc')
    theirs = {p.split('\\')[-1][:6]: sis.parse(b) for p, _, b in arcpack.read(d)[1]
              if b[:4] == b'SIS\0' and p.endswith('-info')}
    near = lambda a, b: a[17] == b[17] and all(abs(x - y) < 100 for x, y in zip(sis.pos(a)[::2], sis.pos(b)[::2]))
    for a, d in sorted(sis_files(12, {a: a for a in range(10)}, {a: 0.0 for a in range(10)}).items()):
        ours, gu = sis.parse(d)['sec'], theirs['m04a%02d' % a]['sec']
        print('area %d, same area and place within 100 units: ' % a + ', '.join(
            '%s %d of %d' % (name, sum(any(near(r, q) for q in ours[k]) for r in gu[k]), len(gu[k]))
            for k, name in ((1, 'exits'), (2, 'arrivals'))))


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']: selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == 'unpack': print(unpack(int(sys.argv[2])))
    else: sys.exit(__doc__.strip())
