"""mount_em094.py : what GU has on every monster that a hunter can mount, for both Qurupeco. MH3U has no mounting (MH4U
brought it), so this is Yian Kut-Ku's, GU's bird wyvern, made to fit him.

Most of Kut-Ku's reactions (list 3) and Qurupeco's (list 1) are the same animations, which Capcom keyed for both birds
(PAIRS: the same frames, the same falls). In them (C):

- a joint of Qurupeco is turned in the world as Kut-Ku's is, but for a constant turn of 0..8 degrees on his trunk, head,
  wings and tail and up to 90 on his legs, whose joints were built another way: turns()
- his hips and feet are where Kut-Ku's are, x SIZE

carry() does the same with the motions of a mount. Against Capcom's own versions of PAIRS it is 8..20 degrees off on the
mean of all joints, which includes what they changed by hand. The other buck is his own tail swipe, 0/50, which is
Kut-Ku's 2/12 in the mirror. Camera, shaking, sounds, dust and the hit of the rampage come from Kut-Ku with the motions.
The hunter sits elsewhere: Kut-Ku's place would be in Qurupeco's neck, before his crest.
"""
import struct

import numpy as np

import emdata3u, lmt, mod as modlib, snd3u2gu, snd4u2gu

LIST, SLOTS = 3, 30             # Kut-Ku's numbers stay
SIZE, HIPS, ANKLES = 0.567, 4.0, -4.0
# {Kut-Ku's slot in list 3: Qurupeco's in list 1}
PAIRS = {1: 0, 2: 1, 3: 2, 4: 3, 7: 6, 8: 7, 9: 8, 10: 12, 11: 13, 12: 14, 13: 15, 14: 16, 16: 24, 17: 25, 18: 27,
         19: 28, 20: 30}
# Qurupeco's joint: Kut-Ku's (joint, the next one, its share). His neck has one joint more; his root never turns
JOINTS = {j: (k, k, 0) for j, k in {
    13: 0, 1: 1, 2: 2, 100: 100, 103: 102, 3: 3, 4: 4, 5: 6, 6: 7, 7: 8, 8: 9, 9: 10, 10: 11, 11: 12, 12: 13,
    61: 61, 71: 71, 140: 140, 141: 141, 142: 142, 14: 15, 15: 16, 16: 17, 17: 18, 18: 80, 19: 19, 20: 20, 21: 21,
    22: 22, 23: 90}.items()} | {101: (100, 101, 0.5), 102: (101, 102, 0.33)}
# the joints that only he has and that move with the ones beside them: the flints, the skin of the neck
BESIDE = {60: (8, 61), 70: (12, 71), 132: (100, 101), 133: (100, 101, 102, 103)}
LEGS = (14, 15, 16, 17), (19, 20, 21, 22)       # hip, knee, hock, ankle
# the motions he gets: slot: the poses of his own (list, slot) it starts from and ends in, at their first frame. His
# stand is the tail swipe's, his other buck; None = it starts from whatever he was doing
STAND, LYING = (0, 50), (1, 5)
MOTIONS = {23: (None, None), 24: (None, STAND), 25: (LYING, STAND), 26: (STAND, STAND), 28: (None, STAND),
           29: (None, LYING)}
FADE = 24                       # frames over which a motion takes over from such a pose or comes to it
# Where the hunter is: their hands in his crest, a place of the chest joint (2), and their body towards a place of the
# waist joint (1). module/em094_fx.c seat() works it out in every frame. GU's motions for it have the hands 4 over the
# seat and 70 before it, and the middle of the body 32 over and 28 before it (measured in the game, C)
HANDS, LAP = (0.0, 97.0, -35.0), (0.0, 74.0, -45.0)
ARMS, BODY = (4.0, 70.0), (0.0, 32.0, 28.0)
THEIR_SEAT = (0.0, 70.0, 20.0)  # on Kut-Ku's chest joint, level with it (dttune +0xcc)
SWIPES = 0x20C, 0x032           # the buck that is a tail swipe: Kut-Ku's motion, his
# .. how each turns meanwhile (from frame, to frame, angle; Kut-Ku's 0xd4b040, his em094_act.c), and its camera shot,
# which follows the hunter: over how many frames either way their path is smoothed, how much further off it stands, and
# how many frames it waits: GU runs a shot two ticks ahead of the motion, which is 5 to 1 of this one's frames at 30 to
# 120 a second (C: the shot's frame, +0x20, beside his, +0x500)
TURNS, SWIPE_SHOT, FOLLOW, OFF, LATE = ((0, 120, 0x8000), (18, 56, -0x7333)), 0, 12, 1.1, 3
# .. and by how many degrees it is turned round the hunter, and how much its eye and the point it looks at are raised:
# from Kut-Ku's side Qurupeco's long neck swings through the picture and hides them
ROUND, LIFT = -70, (120, 30)
SHOTS = 0.72                    # Kut-Ku's scale in GU (dtbase); his is 1
# the ground dust of Kut-Ku's feet, falls and wings in these motions (his PSL em008_00_3, C), in the form of
# efl3u2gu.esq's second list: {3U motion number: [(frame, joint, kind)]}
DUST = {323: [(56, 1, 5), (98, 1, 5), (143, 1, 5)], 324: [(3, 1, 0)],
        326: [(21, 23, 1), (58, 18, 1), (159, 23, 3), (184, 23, 1), (214, 18, 1), (233, 23, 1), (239, 23, 3),
              (265, 18, 3), (280, 23, 1), (296, 18, 1), (365, 18, 1), (373, 23, 1)],
        328: [(59, 18, 1), (90, 23, 1)], 329: [(29, 1, 0)]}
# Kut-Ku's sound requests in these motions: his own. Steps, falls, slides, wind and wings; a silent wave that cuts the
# voice short (100); the voices of his attacks (114 101), threats (106 115) and pain. 150 cuts a sound he has not
REQUESTS = {1: 3, 2: 1, 4: 6, 5: 2, 22: 10, 23: 10, 24: 9, 25: 8, 31: 15, 33: 14, 46: 18, 47: 17, 48: 18, 57: 15,
            58: 15, 77: 30, 100: 139, 114: 50, 101: 51, 129: 54, 106: 83, 115: 80, 107: 92, 116: 63, 121: 64, 122: 67,
            123: 65}
SOUND_JOINTS = {2: 2, 3: 3, 4: 3, 61: 60, 71: 70, 81: 17, 91: 22}
RAMPAGE = 0x31                  # Kut-Ku's attack record of 3/26: his trunk, head and tail hit from frame 170 on
HIT_JOINTS = {0: 13, 3: 3, 141: 141, 143: 142}


def matrices(q):
    """unit quaternions (n, 4) -> rotations (n, 3, 3), for row vectors"""
    x, y, z, w = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w),
                     2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w),
                     2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)


def quaternions(m):
    """the way back; the sign never jumps from one frame to the next"""
    t = np.stack([1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2],
                  1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2]], 1)
    a, b, c = m[:, 1, 2] - m[:, 2, 1], m[:, 2, 0] - m[:, 0, 2], m[:, 0, 1] - m[:, 1, 0]
    d, e, f = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    rows = np.stack([np.stack([t[:, 0], d, e, a], 1), np.stack([d, t[:, 1], f, b], 1),
                     np.stack([e, f, t[:, 2], c], 1), np.stack([a, b, c, t[:, 3]], 1)], 1)
    q = rows[np.arange(len(m)), t.argmax(1)]            # the row of the largest part is the exact one
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] = -q[i]
    return q


def between(a, b, share):
    """rotations from a (share 0) to b (share 1, one number or one per frame)"""
    p, q = quaternions(a), quaternions(b)
    share = np.broadcast_to(share, len(p))[:, None]
    v = p * (1 - share) + np.where((p * q).sum(1, keepdims=True) < 0, -q, q) * share
    return matrices(v / np.linalg.norm(v, axis=1, keepdims=True))


unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)


def level(a):
    """rotations (n, 3, 3) by the angles a round the vertical, for row vectors"""
    c, s, o = np.cos(a), np.sin(a), np.zeros(len(a))
    return np.stack([c, o, -s, o, o + 1, o, s, o, c], 1).reshape(-1, 3, 3)


def swung(m, a, b):
    """rotations m, turned in the world by the shortest turn that takes direction a to b"""
    a, b = unit(a), unit(b)
    x, y, z = np.cross(a, b).T
    o = np.zeros(len(a))
    k = np.stack([o, z, -y, -z, o, x, y, -x, o], 1).reshape(-1, 3, 3)
    return m @ (np.eye(3) + k + k @ k / (1 + (a * b).sum(1))[:, None, None])


class Skeleton:
    def __init__(self, mod_):
        m = modlib.parse(mod_)
        ids = [b['index'] for b in m['bone_list']]
        self.ids = ids                                  # parents first
        self.parent = {b['index']: None if b['parent'] == 255 else ids[b['parent']] for b in m['bone_list']}
        self.place = {i: np.array(x).reshape(4, 4)[3, :3] for i, x in zip(ids, m['local'])}


class Motion:
    """a motion on its skeleton: turn and place of every joint in the monster's frame, and its path"""
    def __init__(self, bones, motion_list, slot):
        self.n, tracks = lmt.tracks(motion_list, slot)
        self.values = {(t['usage'], t['bone']): lmt.keys(t, self.n) for t in tracks}
        self.turn, self.at = {}, {}
        for i in bones.ids:
            turn = matrices(self.values.get((0, i), np.tile([0.0, 0, 0, 1], (self.n, 1))))
            at = self.values[(1, i)][:, :3] if (1, i) in self.values else np.tile(bones.place[i], (self.n, 1))
            p = bones.parent[i]
            self.turn[i] = turn if p is None else turn @ self.turn[p]
            self.at[i] = at if p is None else self.at[p] + np.einsum('nj,njk->nk', at, self.turn[p])
        self.path = self.values[(4, 255)][:, :3]


def turns(ku, qu):
    """{joint: the constant turn between the birds}, the best over every frame of PAIRS; ku, qu: their motions"""
    out = {}
    for j, (k, following, share) in JOINTS.items():
        a = np.concatenate([between(ku[x].turn[k], ku[x].turn[following], share) for x in PAIRS])
        b = np.concatenate([qu[1, y].turn[j] for y in PAIRS.values()])
        u, _, v = np.linalg.svd(np.einsum('nij,nkj->ik', b, a))
        out[j] = u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v
    return out


def beside(bones, motions):
    """{joint of BESIDE: (its turn, its place) as a linear fit of its neighbours' turns, over all his motions}"""
    out = {}
    for j, near in BESIDE.items():
        x = np.concatenate([near_turns({i: m.turn[i] for i in bones.ids}, bones, near) for m in motions])
        turn = np.concatenate([quaternions(m.turn[j] @ m.turn[bones.parent[j]].transpose(0, 2, 1)) for m in motions])
        turn *= np.where(turn[:, 3:] < 0, -1, 1)
        place = np.concatenate([m.values[(1, j)][:, :3] if (1, j) in m.values else np.tile(bones.place[j], (m.n, 1))
                                for m in motions])
        out[j] = [np.linalg.lstsq(x, y, rcond=1e-6)[0] for y in (turn, place)]
    return out


def near_turns(turn, bones, joints):
    """the joints' turns in their parents' frames, side by side, and a 1"""
    q = [quaternions(turn[j] @ turn[bones.parent[j]].transpose(0, 2, 1)) for j in joints]
    return np.hstack([x * np.where(x[:, 3:] < 0, -1, 1) for x in q] + [np.ones((len(q[0]), 1))])


def carry(k, bones, turn, fits, stand, start, end):
    """Kut-Ku's motion k on Qurupeco's bones, as lmt.build's values. turn, fits: turns(), beside(); stand, start, end:
    his own poses (Motion); start and end may be None"""
    n = k.n
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    # what parts the motion from the pose at that end is taken away over FADE frames
    fades = [(pose, i, ease(1 - t / FADE)) for pose, i, t in ((start, 0, np.arange(n)), (end, -1, n - 1 - np.arange(n)))
             if pose]
    still = lambda v: np.repeat(np.asarray(v)[None], n, 0)

    def placed(v, own):
        for pose, i, w in fades: v = v + (own(pose) - v[i]) * w[:, None]
        return v

    def turned(m, own):
        for pose, i, w in fades: m = between(still(np.eye(3)), still(own(pose) @ m[i].T), w) @ m
        return m
    local = lambda m, j: m.turn[j][0] @ m.turn[bones.parent[j]][0].T
    want = {j: turned(turn[j] @ between(k.turn[a], k.turn[b], share), lambda m: m.turn[j][0])
            for j, (a, b, share) in JOINTS.items()}
    want[0] = still(np.eye(3))
    at = {0: placed(k.at[0] * SIZE + [0, HIPS, 0], lambda m: m.at[0][0])}
    values = {(4, 255): k.path * SIZE, (1, 0): at[0]}
    for j in bones.ids[1:]:
        p = bones.parent[j]
        at[j] = at[p] + np.einsum('j,njk->nk', bones.place[j], want[p])
        for leg in LEGS:
            if j != leg[0]: continue
            # the foot stands where Kut-Ku's does, the knee points where his points
            hip, knee, hock, ankle = leg
            his = [k.at[JOINTS[x][0]] for x in leg]
            bone = lambda x: np.einsum('j,njk->nk', bones.place[x], want[bones.parent[x]])
            foot = placed(his[3] * SIZE + [0, ANKLES, 0], lambda m: m.at[ankle][0])
            reach = foot - bone(ankle) - at[hip]
            a, b = (np.linalg.norm(bones.place[x]) for x in (knee, hock))
            far = np.minimum(np.linalg.norm(reach, axis=1), 0.995 * (a + b))[:, None]
            reach = unit(reach)
            across = lambda v, line: unit(v - (v * line).sum(-1, keepdims=True) * line)
            out = placed(across(his[1] - his[0], unit(his[2] - his[0])),
                         lambda m: across(m.at[knee][0] - m.at[hip][0], unit(m.at[hock][0] - m.at[hip][0])))
            along = (a * a - b * b + far * far) / (2 * far)
            to_knee = reach * along + across(out, reach) * np.sqrt(np.maximum(a * a - along * along, 0))
            want[hip] = swung(want[hip], bone(knee), to_knee)
            want[knee] = swung(want[knee], bone(hock), reach * far - to_knee)
        if j not in JOINTS:
            own = still(local(stand, j))
            if j in fits:
                x = near_turns(want, bones, BESIDE[j])
                own = matrices(unit(x @ fits[j][0]))
                if (1, j) in stand.values: values[(1, j)] = placed(x @ fits[j][1], lambda m: m.values[(1, j)][0, :3])
            want[j] = turned(own, lambda m: local(m, j)) @ want[p]
        values[(0, j)] = quaternions(want[j] @ want[p].transpose(0, 2, 1))
    for (usage, j), v in stand.values.items():
        if usage and (usage, j) not in values:
            values[(usage, j)] = placed(still(v[0, :3]), lambda m: m.values[(usage, j)][0, :3])
    return n, tuple(values[(4, 255)][-1]), values


def motion_list(their_mod, theirs, his_mod, his):
    """his list 3, from Kut-Ku's; his: his own lists {number: data}"""
    ku, qu = Skeleton(their_mod), Skeleton(his_mod)
    k = {m: Motion(ku, theirs, m) for m in {*PAIRS, *MOTIONS}}
    q = {(b, i): Motion(qu, d, i) for b, d in his.items() for i, o in enumerate(lmt.anims(d)) if o}
    turn, fits = turns(k, q), beside(qu, q.values())
    return lmt.build([carry(k[m], qu, turn, fits, q[STAND], *(q.get(p) for p in MOTIONS[m])) if m in MOTIONS else None
                      for m in range(SLOTS)])


def seat(m):
    """(place, turn) of the hunter against his chest joint in every frame of motion m (module/em094_fx.c seat())"""
    chest = lambda v: np.einsum('nj,nkj->nk', v, m.turn[2])
    ahead = unit(HANDS - chest(m.at[1] + np.einsum('j,njk->nk', LAP, m.turn[1]) - m.at[2]))
    side = unit(np.cross(chest(m.turn[1][:, 1]), ahead))
    up = np.cross(ahead, side)
    return HANDS - ARMS[0] * up - ARMS[1] * ahead, np.stack([side, up, ahead], 1)


def ridden_path(m, size, place, lean, turn):
    """where the middle of the hunter's body is in motion m, against where the bird stood and faced as it began, and
    smoothed. place, lean: of the hunter against the chest joint; turn: the bird's own"""
    at = m.at[2] * size + np.einsum('nj,njk->nk', place + np.einsum('j,njk->nk', BODY, lean), m.turn[2])
    first, last, angle = turn
    a = np.clip((np.arange(m.n) - first) / (last - first), 0, 1) * angle * np.pi / 0x8000
    at = np.einsum('nj,njk->nk', at, level(a))
    w = np.exp(-0.5 * (np.arange(-FOLLOW, FOLLOW + 1) / (FOLLOW / 2)) ** 2)
    return np.stack([np.convolve(np.pad(v, FOLLOW, 'edge'), w / w.sum(), 'valid') for v in at.T], 1)


def camera(d, their_mod, theirs, his_mod, his):
    """Kut-Ku's camera list (LCM v5), as far from him as from Kut-Ku: the hunter is as large and sits about as high up.
    A shot stands where he stood and faced when it began, times his size (0x1e1dc), and runs as fast as his motion
    (0x1df60). Its record has tracks like an LMT's of the eye's place, of what it looks at and of its turn.

    The swipe's is mirrored, as his swipe is, and it is a close shot: on Kut-Ku, who turns evenly, the hunter stays in
    its middle. Qurupeco winds up first and turns further, and his back goes up and down three times as far, so here
    the shot has Kut-Ku's place against the hunter, but for ROUND and LIFT, and goes where they go. theirs, his: the
    motion lists of SWIPES"""
    out = bytearray(d)
    for shot, o in enumerate(struct.unpack_from('<256I', d, 8)):
        if not o: continue
        side = -1 if shot == SWIPE_SHOT else 1
        place, turn = (side * SHOTS, SHOTS, SHOTS, 0), (1, side, side, 1)
        for track, kinds, by in (o + 0x2C, (4,), place), (o + 0x50, (4,), place), (o + 0x74, (6, 14, 15), turn):
            if d[track] not in kinds: raise ValueError('camera list: a track of type %d at %#x' % (d[track], track))
            bounds, = struct.unpack_from('<I', d, track + 0x20)
            for at, n in ((track + 0x10, 4), (bounds, 8)) if bounds else ((track + 0x10, 4),):
                struct.pack_into('<%df' % n, out, at, *np.multiply(struct.unpack_from('<%df' % n, d, at), (by * 2)[:n]))

    k, q = Motion(Skeleton(their_mod), theirs, SWIPES[0] & 0xFF), Motion(Skeleton(his_mod), his, SWIPES[1] & 0xFF)
    there = ridden_path(k, SHOTS, np.multiply(THEIR_SEAT, SHOTS), level(np.zeros(k.n)), TURNS[0]) * (-1, 1, 1)
    here = ridden_path(q, 1, *seat(q), TURNS[1])
    late = np.maximum(np.arange(k.n) - LATE, 0)
    o, = struct.unpack_from('<I', d, 8 + 4 * SWIPE_SHOT)
    for track, lift in zip((o + 0x2C, o + 0x50), LIFT):
        v = (lmt.keys(lmt.track(out, track), k.n)[:, :3] - there) * OFF @ level(np.radians([ROUND]))[0]
        v = (v + here + [0, lift, 0])[late]
        keys, bounds = lmt.places(v)
        out += bytes(-len(out) % 16)
        struct.pack_into('<2I4fI', out, track + 8, len(keys), len(out) + len(bounds), *v[0], 0, len(out))
        out += bounds + keys
    return bytes(out + bytes(-len(out) % 16))


def windows(old):
    """when he shakes the hunter and how much, by motion and frame (dttune +0xc8: 24 bytes a row), Kut-Ku's"""
    rows = [old[o:o + 24] for o in range(0, len(old), 24)]
    return b''.join(struct.pack('<i', SWIPES[1]) + r[4:] if r[:4] == struct.pack('<i', SWIPES[0]) else r for r in rows)


def hits(attack, sizes, their_attack, their_sizes):
    """his attack records and hit volumes, with Kut-Ku's of the rampage as the last (module/em094.h QP_RAMPAGE)"""
    groups = lambda d: [d[o:o + 48 * n] for n, o in struct.iter_unpack('<2I', d[16:16 + 8 * struct.unpack_from(
        '<I', d, 8)[0]])]
    record = bytearray(their_attack[16 + 32 * RAMPAGE:48 + 32 * RAMPAGE])
    *own, closing = groups(sizes)
    volumes = b''.join(struct.pack('<H', HIT_JOINTS[struct.unpack_from('<H', r)[0]]) + r[2:12] + struct.pack(
        '<9f', *(SIZE * x for x in struct.unpack_from('<9f', r, 12)))
        for (r,) in struct.iter_unpack('48s', groups(their_sizes)[record[25]]))
    record[25] = len(own)
    n, = struct.unpack_from('<I', attack, 8)
    return attack[:8] + struct.pack('<I', n + 1) + attack[12:] + bytes(record), emdata3u.hts(own + [volumes, closing])


def sounds(call):
    """the lines of his sound call for these motions, from Kut-Ku's call, as snd3u2gu.call_parse gives 3U's"""
    out = []
    for k, last, frames in snd4u2gu.call_records(call):
        if k // 1000 != LIST or k % 1000 not in MOTIONS: continue
        new = {}
        for frame, commands in frames.items():
            for cid, (request, joint, mode) in map(snd3u2gu.arguments, commands):
                if request == 150: continue
                new.setdefault(frame, []).append(snd3u2gu.command(cid, (3, REQUESTS[request]), (6, SOUND_JOINTS[joint]),
                                                                  (3, mode)))
        out.append((100 * LIST + k % 1000, last, new))
    return out
