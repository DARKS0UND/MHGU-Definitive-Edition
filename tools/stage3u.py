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

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack
import efl3u2gu
import paths
import quest3u
import sbc
import sdl
import sis
import stagenav
import walk4u2gu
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
    (EFL, EAN) are the Wii U's, but for the cube maps. A few of its textures have another ending, in the same slots of
    the same materials (C): _GSM_HQ, not compressed, for the 3DS's _BM (mist, smoke, light) and _BM for _BM_MQ. Those
    are here under both names, as its effects use its own. A path has the same contents in all arcs of a map (C), and
    the 3DS's have some the Wii U's lack (the Volcano's areas 4 to 7: effects that nothing there plays). An area's
    filter (-f) is the Wii U's too: it has a colour correction and heat haze the 3DS lacks, and fog of its own (C)"""
    root, wiiu, theirs = UNPACKED % m, {}, {}
    for name, _, dw in arcs(m):
        ents = arcpack.read(dw)[1]
        theirs[name] = {(p, t): d for p, t, d in ents if t in (efl3u2gu.T_EFL, efl3u2gu.T_EAN) or
                        t == T_TEX and d[12] == 1 and d[13] in tex.FMT_WIIU}
        theirs[name].update({(p, t): sdl.from_wiiu(d) for p, t, d in ents if t == sdl.T_SDL and p.endswith('-f')})
        wiiu.update(theirs[name])
    for name, d3, _ in arcs(m):
        ents = theirs[name]
        for p, t, d in arcpack.read(d3)[1]:
            names = (p, p.removesuffix('_BM') + '_GSM_HQ', p.removesuffix('_MQ'))
            ents[p, t] = next((wiiu[q, t] for q in names if (q, t) in wiiu), d)
        for (p, t), d in ents.items():
            f = os.path.join(root, name, *p.split('\\')) + '.%08x' % t
            os.makedirs(os.path.dirname(f), exist_ok=True)
            with open(f, 'wb') as out:
                out.write(d)
    return root


# ------------------------------------------------------------------ collision

# Ground type (3U word 2 low byte -> GU word 1 low byte), dry and in shallow water. In both games it is the number of a
# footstep bank, whose name says what it is (C: the Wii U's arc/sound/se/map/map_NN.arc snd_FSnn_<name>, GU's
# arc/player/com/fs/NN.arc). Matched by name, as in GU's Misty Peaks and Deserted Island at the same spots (C); where
# Capcom chose per spot there (gravel, wet grass, dead leaves) the name decides. GU has no cracked soil (0x11: rock lies
# there in its Dunes, S), lotus leaf (0x17) or bog (0x14).
GROUND = {0x00: 0x00, 0x01: 0x0b, 0x02: 0x03, 0x03: 0x04, 0x04: 0x02, 0x05: 0x01, 0x07: 0x24, 0x0b: 0x08, 0x0c: 0x09,
          0x0d: 0x07, 0x0e: 0x0a, 0x0f: 0x0c, 0x11: 0x0a, 0x12: 0x2b, 0x13: 0x09, 0x14: 0x19, 0x15: 0x10, 0x16: 0x0f,
          0x17: 0x10, 0x18: 0x12, 0x19: 0x13, 0x1f: 0x01, 0x20: 0x1a, 0x21: 0x1b, 0x24: 0x1d, 0x28: 0x22, 0x2d: 0x09,
          0x2e: 0x02}
WATER = {0x02: 0x06, 0x03: 0x04, 0x06: 0x06, 0x08: 0x11, 0x09: 0x0e, 0x0a: 0x06, 0x0b: 0x2b, 0x0d: 0x06, 0x0f: 0x0e,
         0x12: 0x2b, 0x14: 0x1d, 0x15: 0x06, 0x16: 0x0f, 0x31: 0x06}
SURFACE = {0x00: 0x06, 0x06: 0x06}     # the surface of shallow water, over its floor
# lava, 3U's word 1 -> GU's word 2: ground a monster splashes on (3U tests 0x2080 for its effects, 0x69CEDC; 4U and GU
# 0x1040); ground that burns a hunter (3U 0x8F7D68; in GU the kind of its ground type "lava_damage"); the height of the
# lava for a monster in it (3U 0x95A468)
LAVA = {0x80: 0x40, 0x200: 0x100, 0x2000: 0x1000}
ROOF = 0x10                          # both games: the roof over a monster (3U 0x95A468 looks for it up to 5000 above)
W0 = 0x02000000                      # bit 25 of every GU / 4U group word 0 (3U: bit 30)
EDGE = 0x40000437                    # 3U: the monsters' drop edge above a ledge
CLIMB, RIM = (60, 400), 200          # see mark_edges: heights of a step, of GU's walls one jumps off
# 3U's walls where a ground drops off into deep water: one turns back who walks (it faces the land), one who swims
SHORE, SWIMMERS = 0x40000491, 0x40000451
# beside the vines, 50 in front of them: it holds only a hunter who climbs (bit 8 of 3U's hunter masks, 0x8b24a0)
CLIMBERS = 0x4000053D


def _number(w):
    """the breakable a group belongs to, see split_parts: one bit each from bit 8 of 3U's word 3, GU's word 1 holds its
    number in bits 16.."""
    return (w[3] >> 8).bit_length() << 16


def ground_words(w):
    """GU's words 0..2 of a 3U ground group. Word 0: who falls through it, as for a wall (GU's own maps have 0x2000004,
    the hunters' steps, over 0x200007B, the monsters' slope), but not a floor for all but the camera (bit 0), and a
    breakable's has word 2 = 0x40000000 (C, both: the Misty Peaks)"""
    number = _number(w) if w[1] != 1 else 0              # the sea bed holds something else there
    who = W0 | (w[0] & 0x3F if w[0] >> 30 and w[0] & 0x3E else 0)
    if w[1] == ROOF: return W0, 0, ROOF
    lava = LAVA.get(w[1], 0)
    if w[2] & 0x8000 or not lava and w[1] not in (0, 2, 4):     # no standing; the sea bed, a deep fall
        return who, number, 0x2000 | (2 if w[1] == 2 else lava)
    kind, table = w[2] & 0xFF, {4: SURFACE, 2: WATER}.get(w[1], GROUND)
    if kind not in table:
        raise ValueError('3U ground type %#x, %s, has no GU type (stage3u.py GROUND / WATER)' % (
            kind, 'in water' if w[1] else 'dry'))
    return (who, (w[2] >> 8 & 7) + 1 << 24 | number | (w[3] & 3) << 8 | table[kind],
            0x40000000 if number and w[0] & 1 else lava or w[1] or 1)


def wall_words(w):
    """GU's words 0..2 of a 3U wall group. Word 0: who passes (bit 0 camera, 1 hunters, 2 large and 3 small monsters,
    5 companions: the masks of 0x9578a4, 0x95777c, 0x957730; projectiles 3U bit 10, monster shell 0x9f4918, 4U and GU
    bit 6, 4U 0x9aad8c; large monsters, not in actions of category 11, 3U bit 12, GU 9: a monster's mask is made in 3U
    0x846878, GU 0xaa29c and 0xbd814).
    3U's bit 11 opens a wall to every monster but Gobul in posture 4. GU's masks have the same monsters in bit 18, but
    its bits 16 to 19 close a wall (the tests: 3U 0x16e66c, GU 0x181358), so they get bits 2 and 3, Gobul with them.
    3U's word 1: 8 = hunters climb it (0x959f00), 0x100 = a horn gets stuck in it (0x762b2c)"""
    if w[0] == EDGE:
        return W0 | 0x4F7, 0, 0x10001
    if w[0] == SWIMMERS:                                 # nobody swims in GU: it holds no one
        return W0 | 0x7F, 0, 1
    if w[0] == CLIMBERS:                                 # Capcom's word there (C: m01a11, GU's Deserted Island m06a04)
        return W0 | 0x1007F, 0, 1
    kind = 0x408 if w[1] & 8 else 0x10000000 if w[1] & 0x100 else 1
    who = w[0] & 0x3F | (w[0] >> 10 & 1) << 6 | (w[0] >> 11 & 1) * 0xC | (w[0] >> 12 & 1) << 9
    return W0 | who, _number(w) | (GROUND[w[2] & 0xFF] if w[1] & 8 else 0), kind


def groups_gu(groups, wall):
    """sbc's group records (32 bytes) with GU's words"""
    b = bytearray(groups)
    for o in range(0, len(b), 32):
        w = struct.unpack_from('<4I', b, o)
        words = wall_words(w) if wall else ground_words(w)
        struct.pack_into('<8I', b, o, *words, 0, 0, 0, sbc.GU_GROUP_W6, 0)
    return bytes(b)


def close_water(d, groups, wall, rims):
    """the collision d (GU's, of a 3U area with the group records `groups`) with its deep water closed, as Capcom closed
    it on the Deserted Island (C: GU m06a10): the bed comes up to just under the surface, so that the camera stays above
    it, and a high wall for all but the camera and projectiles stands where the ground drops off. The wall is 3U's own
    for whoever walks (SHORE), or one of `rims`, 3U's words 0"""
    w = np.frombuffer(groups, '<u4').reshape(-1, 8)
    closed = np.isin(w[:, 0], [SHORE, *rims]) if wall else w[:, 1] == 1
    s = sbc.parse(d)
    part, = s['parts']                                   # as every collision file of 3U's maps
    pos, tris = (np.frombuffer(s[k], t).reshape(-1, n).copy() for k, t, n in (('verts', '<f4', 4), ('tris', '<u2', 16)))
    hit = closed[tris[:, 9]]
    at = tris[hit][:, 6:9]
    if wall:
        y = pos[at, 1]
        pos[at, 1] = np.where(y > y.mean(1, keepdims=True), 8000.0, -1000.0)
    else:
        own = np.setdiff1d(at, tris[~hit][:, 6:9])
        pos[own, 1] = np.maximum(pos[own, 1], -50.0)
    group = bytearray(s['groups'])
    for g in np.nonzero(closed)[0] if wall else (): struct.pack_into('<3I', group, 32 * g, W0 | 0x51, 0, 1)
    return _remade(s, pos, tris, group, hit)


def _remade(s, pos, tris, groups, moved):
    """the collision s (one part, as every file of 3U's maps) with these vertices, triangles and groups: the normals of
    the triangles `moved`, the polygons' groups (their triangles') and the tables that follow from the geometry are made
    anew"""
    a, b, c = (pos[tris[moved, i], :3].astype(float) for i in (6, 7, 8))
    normal = np.cross(b - a, c - a)
    size = np.linalg.norm(normal, axis=1, keepdims=True)
    normal = np.where(size > 1e-3, normal / np.maximum(size, 1e-3), (0.0, 1.0, 0.0))    # a steep bed is flat now
    tris[moved, :6] = np.frombuffer(normal.astype('<f4').tobytes(), '<u2').reshape(-1, 6)
    polys = np.frombuffer(s['polys'], '<u2').reshape(-1, 5).copy()
    polys[:, 4] = tris[polys[:, 0], 9]
    part, = s['parts']
    box = struct.pack('<8f', *pos.min(0), *pos.max(0))
    s = dict(s, verts=pos.tobytes(), tris=tris.tobytes(), polys=polys.tobytes(), groups=bytes(groups),
             nG=len(groups) // 32, nC=len(pos), bbox=box, bvh=walk4u2gu.bvh(box, [box]),
             parts=[dict(part, bbox=box, pairs=(*part['pairs'][:5], len(pos)))])
    s['aabb'] = sbc.build_aabbs(s)
    s['grids'] = [sbc.build_grid(s, 0, g['nx'], g['nz']) for g in s['grids']]
    return sbc.write_gu(s)


def split_parts(d, first):
    """GU's file d of a 3U area with the walls and ground of its breakables in parts of their own, `first` the slot of
    the first one. In 3U they carry the breakable's number, one bit each (C: 0x644e4c sets that bit when it goes); GU
    switches part 2 n - 1 off (C, 0x4ffdc4), and in Capcom's versions of the Misty Peaks and the Deserted Island that
    part holds what has the number n in 3U"""
    s = sbc.parse(d)
    group = np.frombuffer(s['groups'], '<u4').reshape(-1, 8).copy()
    number = group[:, 1] >> 16 & 0xFF
    if not number.any(): return d
    group[number > 0, 1] += first - 1 << 16
    polys, tris, pos = (np.frombuffer(s[k], t).reshape(-1, n) for k, t, n in (
        ('polys', '<u2', 5), ('tris', '<u2', 16), ('verts', '<f4', 4)))
    owner, parts, n = number[tris[polys[:, 0], 9]], [], [0, 0, 0]
    blocks = [], [], []
    for k in np.unique(owner):                           # 0 first: what stays
        poly = polys[owner == k].copy()
        real = np.stack([poly[:, 0], poly[:, 1]], 1) != 0xFFFF
        kept, poly[:, :2][real] = np.unique(poly[:, :2][real], return_inverse=True)     # indices are the part's own
        tri = tris[kept].copy()
        corners, at = np.unique(tri[:, 6:9], return_inverse=True)
        tri[:, 6:9] = at.reshape(-1, 3)
        own = poly, tri, pos[corners]
        parts.append(dict(s['parts'][0], id=2 * (int(k) + first - 1) - 1 if k else 0,
                          bbox=struct.pack('<8f', *own[2].min(0), *own[2].max(0)),
                          pairs=tuple(v for i in range(3) for v in (n[i], len(own[i])))))
        for i in range(3):
            blocks[i].append(own[i].tobytes())
            n[i] += len(own[i])
    s = dict(s, groups=group.tobytes(), parts=parts, bvh=walk4u2gu.bvh(s['bbox'], [p['bbox'] for p in parts]),
             nC=n[2], **{k: b''.join(b) for k, b in zip(('polys', 'tris', 'verts'), blocks)})
    s['aabb'] = sbc.build_aabbs(s)
    cells = [(g['nx'], g['nz']) for g in s['grids']] + [sbc.grid_dims(p['bbox'], 600) for p in parts[1:]]
    s['grids'] = [sbc.build_grid(s, i, *n) for i, n in enumerate(cells)]
    return sbc.write_gu(s)


def mark_edges(d, ground, ways):
    """GU's wall file d of a 3U area with the walls marked that a hunter climbs or jumps off. 3U's files have no mark
    for them (C); here they are the walls that stop hunters and
      steps: have a floor at their top and another CLIMB lower at their foot (word 2 = 0x400). On the Misty Peaks and
        the Deserted Island Capcom marked 138 of the 186 walls this finds, and 4 of the 89 higher ones (C). Invisible
        ones are none: they stand beside the climbs, and Capcom marked not one on GU's maps (C)
      rims: stand up to 80 above a floor with nothing behind it, over a way out that lies below. Capcom's are RIM high
        with word 2 = 0x30000: 55 of the 64 on those two maps are beside the ones this finds, which are in the same two
        areas and no others (C)
    ground: the area's, GU's too; ways: its exits, as exits()"""
    s, g = sbc.parse(d), sbc.parse(ground)
    words = np.frombuffer(g['groups'], '<u4').reshape(-1, 8)[np.frombuffer(g['tris'], '<u2').reshape(-1, 16)[:, 9]]
    floors = stagenav.sbc_tris(ground)[(words[:, 1] >> 24 != 0) & (words[:, 2] != 4)]      # 4: shallow water's surface
    low, high = floors[:, :, ::2].min(1), floors[:, :, ::2].max(1)

    def heights(x, z):
        over = ((low <= (x, z)) & (high >= (x, z))).all(1)
        return [y for y in (stagenav._height(*t, x, z) for t in floors[over]) if y is not None]

    pos, tris = (np.frombuffer(s[k], t).reshape(-1, n).copy() for k, t, n in (('verts', '<f4', 4), ('tris', '<u2', 16)))
    pos, groups, marked, moved = list(pos), bytearray(s['groups']), {}, []
    shape = stagenav.sbc_tris(d)

    def mark(pair, words0, kind):
        g = int(tris[pair[0], 9])
        if (g, kind) not in marked:
            marked[g, kind] = len(groups) // 32
            groups.extend(struct.pack('<3I', words0, *struct.unpack_from('<I', groups, 32 * g + 4), kind))
            groups.extend(groups[32 * g + 12:32 * g + 32])
        tris[pair, 9] = marked[g, kind]

    for pair in np.frombuffer(s['polys'], '<u2').reshape(-1, 5)[:, :2]:
        pair = pair[pair != 0xFFFF]                      # a polygon is one or two triangles of one group
        word0, _, kind = struct.unpack_from('<3I', groups, 32 * int(tris[pair[0], 9]))
        if word0 & 2 or kind & 8: continue               # hunters pass; ivy
        seen, rim = word0 & 0x41 != 0x41, None           # the camera and shots both pass an invisible wall
        for v in shape[pair]:
            n = np.cross(v[1] - v[0], v[2] - v[0])
            x, _, z = v.mean(0)
            dx, dz = 60 * n[::2] / max(np.hypot(*n[::2]), 1e-6)
            sides, top = [heights(x + dx, z + dz), heights(x - dx, z - dz)], v[:, 1].max()
            for a, b in (sides, sides[::-1]):
                for u in a:
                    foot = max((y for y in b if y < u - 40), default=u)
                    if seen and -40 <= u - top <= 100 and CLIMB[0] <= u - foot <= CLIMB[1]: mark(pair, word0, 0x400)
                    if not b and 0 < top - u <= 80 and any(
                            math.hypot(x - p[0], z - p[2]) < r and p[1] + h < u for _, p, r, h, *_ in ways):
                        rim = u
        if rim is not None:
            mark(pair, W0 | 0x47D, 0x30000)
            for t in pair:                               # its top, on corners of its own
                y = [pos[i][1] for i in tris[t, 6:9]]
                for n, i in enumerate(tris[t, 6:9]):
                    if y[n] > sum(y) / 3:
                        pos.append(np.array([pos[i][0], rim + RIM, *pos[i][2:]], '<f4'))
                        tris[t, 6 + n] = len(pos) - 1
                moved.append(t)
    return _remade(s, np.array(pos), tris, groups, moved) if marked else d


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


def ways(m, amap, moved):
    """exits(m) of the areas in amap = {file area: GU area}, with `moved` = {(from, to): None = that way is closed, or
    the file area whose arrivals it shares}"""
    links = exits(m)
    return {a: [e if (a, e[0]) not in moved else e[:4] + next(q[4:] for q in links[moved[a, e[0]]] if q[0] == e[0])
                for e in links[a] if e[0] in amap and moved.get((a, e[0]), a) is not None] for a in amap}


def starts(m):
    """{file area: (pos, angle)}: where hunters start in it (0x647c70), the camp's at a quest's start, the others' when
    a random start picks the area"""
    exe, word, st = _struct(m)
    recs = [word(word(st + 4) + 4 * a) for a in range(word(st))]
    return {a: (struct.unpack_from('<3f', exe, r + 8 - 0x100000), word(r + 0x18)) for a, r in enumerate(recs)}


def random_starts(m):
    """[(weight, file area)]: where a High or G Rank quest may start (C: 0x631220, the second list of the map's three at
    0xbeb110), last the hidden start, the rarest, which a hunter with skill 26 always gets (0x6464c8)"""
    exe, word, _ = _struct(m)
    p, out = word(word(0xbeb110 + 4 * m) + 4) - 0x100000, []
    while exe[p] != 0xFF:
        out.append((exe[p], exe[p + 1]))
        p += 2
    return sorted(out, key=lambda s: s[0] == 5)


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


def sis_files(m, amap, water, moved):
    """{GU area: its SIS}: hunters' start, camp spots, exits and arrivals. amap = {file area: GU area}, areas left out
    are closed; water = {file area: height of the water a hunter fishes in}; moved: see ways()"""
    exe = quest3u.code()
    start, links = starts(m), ways(m, amap, moved)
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
            sec[a][1].append(struct.pack('<4f2BH2f', 0.0, pos[0], pos[1] + h / 2, pos[2], 0, amap[to], 0, r, h))
            sec[to][2].append(arrival(there, amap[a], angle))
    return {g: sis.write({'head': struct.pack('<3f2H', *start[a][0], 0, start[a][1]), 'sec': sec[a]})
            for a, g in amap.items()}


GATHER = {0: 0, 3: 2, 4: 3}                          # kinds of gathering points, 3U -> GU: by hand, mining, bugs
RANKS = (0, 2, 4)
LISTS_FIXED, LISTS_RANDOM = 0xc17a18, 0xc17a54       # per map: the item lists {u16 %, u16 item} .. 0xffff
# GU's icon = the look: 1..12 the groups of the item model, 21 / 22 a common / a rare bug, 0 nothing. 3U's model id + 1
# is that number for the plants, bones and ore (0..9); 14 / 15 = the hive. 18 = the Volcano's own ore, which takes the
# place of the hive that map does not have (map3u.build_stage_arc)
ICONS = {**{i: i + 1 for i in range(10)}, 12: 21, 13: 21, 14: 11, 15: 12, 16: 22, 17: 22, 18: 11, 255: 0}


SEA_BED = -150.0                     # lower than this, a point of an area with deep water is in it


def gathering(m, amap, n, wet):
    """(GU's IPS for n areas, its item lists of (fixed, random) points: [[Low, High, G] each as (%, 3U item)]). GU has
    one set of points for all ranks, the item lists alone change. 3U's places are the same at every rank too, but Low
    lacks a few (they take High's list there, as GU's own hidden areas do), and some looks and pick counts of Low
    differ: they are High's. wet = the file areas whose deep water is closed: its points are left out"""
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
    here = lambda a, o: a in amap and not (a in wet and _pos(o)[1] < SEA_BED)
    fixed, sets, found = [[] for _ in range(n)], [[] for _ in range(n)], {}
    for k, rank in enumerate(RANKS):
        for o in _pop(m, rank, 'f'):
            if o['param_flag'][0] in GATHER and here(o['area'], o):
                # rounded: one of the Volcano's is 0.000001 higher at Low
                found.setdefault((o['area'], *(round(v, 2) for v in _pos(o))), {})[k] = o
    for (a, *_), ranks in found.items():
        o = ranks[1]
        i = index(0, LISTS_FIXED, [ranks.get(k, o)['param_pick_type'][0] for k in range(3)])
        fixed[amap[a]].append(struct.pack('<B3x5f2H4BI', i, *_pos(o), _f32(o['param_r']), _f32(o['param_height']), 0,
                                          _turn(_f32(o['vec_y'])), *byte(o), ICONS[o['param_model_id']], 0))
    for low, high, g in zip(*(_pop(m, rank, 'r') for rank in RANKS), strict=True):
        spots = [struct.pack('<5f8x', *_pos(p), _f32(p['r']), _f32(p['h'])) for p in high['point']
                 if p['flag'] and here(high['area'], p)]
        if not spots: continue
        pops = [struct.pack('<6B', p['num'], index(1, LISTS_RANDOM, [r['data_no'] for r in rs]), limit(p['pick_cnt']),
                            limit(p['abs_cnt']), GATHER[p['pick_type']], ICONS[p['model_type']])
                for p, *rs in ((h, l, h, x) for l, h, x in zip(low['pop'], high['pop'], g['pop'])) if p['flag']]
        sets[amap[high['area']]].append((spots, pops))
    return s4.ips_build(n, (s4.ips_pack_points(fixed), _nested([[x for x, _ in a] for a in sets]),
                            _nested([[y for _, y in a] for a in sets]))), lists


# where one fishes: {(map, file area): (its lists Low, High, G, {GU's bait: 3U's list for it})}. In 3U 0x1e2230 puts
# five fish in the water, each drawn from the spot's list, and 0x1dfc50 draws anew by the bait. GU's baits are 1
# Goldenfish, 2 Burst and 3 Sushifish Bait (0x48d930); it has no Whetfish or Tuna Bait
FISH = {(2, 9): (0xc4bff4, {1: 0xc4bf5c, 2: 0xc4bf68, 3: 0xc4bf48}),
        (3, 0): (0xc4c000, {1: 0xc4bf00, 2: 0xc4bf90, 3: 0xc4bf48}),
        (3, 3): (0xc4c00c, {1: 0xc4bf5c, 2: 0xc4bfc0, 3: 0xc4bf48}),
        (5, 6): (0xc4c024, {1: 0xc4bf00, 2: 0xc4bfac, 3: 0xc4bf48})}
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
               (3, 5): (4,), (3, 6): (3, 3), (3, 9): (3,), (3, 10): (4, 5), (5, 2): (3,), (5, 4): (3, 3)}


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
    for a, d in sorted(sis_files(12, {a: a for a in range(10)}, {a: 0.0 for a in range(10)}, {}).items()):
        ours, gu = sis.parse(d)['sec'], theirs['m04a%02d' % a]['sec']
        print('area %d, same area and place within 100 units: ' % a + ', '.join(
            '%s %d of %d' % (name, sum(any(near(r, q) for q in ours[k]) for r in gu[k]), len(gu[k]))
            for k, name in ((1, 'exits'), (2, 'arrivals'))))


if __name__ == '__main__':
    if sys.argv[1:] == ['selftest']: selftest()
    elif len(sys.argv) == 3 and sys.argv[1] == 'unpack': print(unpack(int(sys.argv[2])))
    else: sys.exit(__doc__.strip())
