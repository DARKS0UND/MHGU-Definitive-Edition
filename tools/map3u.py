"""map3u.py : builds an MH3U map as an alias of a GU stage (module/stage_alias.c). A map package calls build(cfg, out)
with its settings (maps/3u/<map>/tools/build_<map>.py); the data comes from tools/stage3u.py, the rest are the MH4U map
builders' own rules (maps/4u/heavens_mount, sunken_hollow, dunes_night).

  arc/stage/mFFd/aNN.arc      GU's area arc of the host stage with 3U's model, sets and filter (lights, fog)
  arc/stage/mFFd/mFFd.arc     the host's stage arc with 3U's item model and the map's streams
  loc/arc/stage/map_com/mFF.arc   collision, links, camp, gathering points and lists, whole-map record, the area files
                              of the monsters that come here
  gen/FI3U.sec                its fish (module/fish3u.c)

FF = the package's `folder`. Our entries keep the host stage's internal paths, which GU asks for by path hash. Areas are
numbered as on 3U's map (routes3u.DRAWN), not as its files.
"""
import collections
import functools
import itertools
import json
import math
import os
import random
import re
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alloc
import arcpack
import efl3u2gu
import efl4u2gu
import items3u
import mod
import mrl
import paths
import portdata
import routes3u
import routes_hm
import routes_native
import sbc
import sdl
import sis
import snd3u2gu
import snd_area
import snd_bgm
import stage3u
import stagenav
import stage4u2gu as s4
import tour4u

MAPS_4U = os.path.join(paths.ROOT, 'maps', '4u')
sys.path.insert(0, paths.GU_PY)
for name in ('heavens_mount', 'dunes_night'):
    sys.path.insert(0, os.path.join(MAPS_4U, name, 'tools'))
from romfs import RomFS                              # noqa: E402
import build_dunes_night as dn                       # noqa: E402
import build_heavens_mount as hm                     # noqa: E402

T_MOD, T_MRL, T_TEX, T_SDL, T_SBC, T_SIS = s4.T_MOD, s4.T_MRL, s4.T_TEX, s4.T_SDL, s4.T_SBC, s4.T_SIS
T_STQR, T_REL, T_REVERB = s4.T_STQR, s4.T_REL, stage3u.T_REVERB
T_AREA_INFO = 0x2a8800ee                            # the moving sand of GU's Dunes
T_FOOTSTEPS = 0x58072136
T_AREA_FILES = 0x486b233a                           # 3U's list of an area's models, collision and schedulers
T_GEYSERS = 0x5812ac77                              # where lava bursts out of the ground in GU's volcanoes
# The filter every area takes: GU's own of Misty Peaks area 1, which Capcom converted from a 3U area (m12a01)
FILTER = 'arc/stage/m04d/a01.arc', 'stage\\m04d\\m04a01d\\sdl\\m04a01d-f'
# GU light: (3U light, its strength in GU, GU's direction kept). Strengths = GU's / 3U's values on the 18 areas Capcom
# converted (3U m01, m12 -> GU m06, m04): 3U's main light is 0.75 and its second 0.25 there, GU's monster lights 1.7
# and 0.6 (medians 2.3 and 2.4), its hunter lights 2.0 and 0.8, the sky light 0.25 for 3U's 0.15.
LIGHTS = {'EM01-InfiniteLight': ('MainLight', 1.7 / 0.75), 'EM02-InfiniteLight': ('SubLight', 0.6 / 0.25),
          'PL01-InfiniteLight': ('MainLight', 2.0 / 0.75), 'PL02-InfiniteLight': ('SubLight', 0.8 / 0.25),
          's2-InfiniteLight': ('MainLight', 2.0 / 0.75)}
# The most a body's side gets from both of its lights together (C): GU's second light shines from opposite the first,
# 3U's stands anywhere, and past this GU's bloom burns hunters and bright monsters white. Hunters: 191 of GU's 192
# areas. Monsters: 117 of the 120 areas with two lights like 3U's, 2.7 at most (the others have a spot light, which
# fades with the distance)
BODY_LIGHT = 2.0
SKY = {'EM03-HemiSphereLight': 0.25 / 0.15, 'PL03-HemiSphereLight': 0.3 / 0.15}
# 3U's groups of the gathering model -> the groups GU's icons draw (stage3u.ICONS)
ITEM_GROUPS = {1: 5, 2: 6, 3: 7, 4: 8, 5: 1, 6: 2, 7: 11, 8: 12, 9: 3, 10: 4, 15: 9, 16: 10}
OWN_ORE = {5: {19: 9}}                              # map 5's, in the place of the hive it does not have


def setup(cfg):
    """names every function below uses: the host stage's and 3U's"""
    pkg = paths.package_toml(cfg.name)
    cfg.stage, cfg.folder = pkg['gu_stage'], pkg['folder']
    cfg.g, cfg.s3 = 'm%02d' % cfg.stage, 'm%02d' % cfg.m
    cfg.files = {k: f for f, k in cfg.areas.items()}     # GU area -> 3U file area
    s4.set_source(stage3u.unpack(cfg.m), cfg.s3)
    starts = [[w, cfg.areas[f]] for w, f in stage3u.random_starts(cfg.m) if f in cfg.areas]
    if pkg['stage'].get('starts') != starts:
        raise ValueError('maps/3u/%s/package.toml: [stage] starts should be %s' % (cfg.name, starts))


def src(path, typ):
    return s4.u4_find(path, typ)


# 3U's classes of placed models -> GU's, as Capcom converted those of the Misty Peaks and the Deserted Island (C: the
# objects paired by their place): a moving model -> uModel, a card turned to the camera -> GU's class for those, a prop
# that fades before the camera keeps its own. The tracks each has in GU
U_STAGE, U_STAGE_SET, U_MODEL, U_CARD = 0x504d895e, 0x2516a76b, 0x45a468ee, 0x75bb7ae3
PLACE = {'mpModel', 'mPos', 'mScale', 'mLightGroup'}
TRACKS = {U_MODEL: PLACE | {'mAngle', 'mTransparency'}, U_CARD: PLACE | {'mTransparency'},
          U_STAGE_SET: PLACE | {'mAngle', 'mCameraCheck', 'mCameraDistance', 'mCameraClipping', 'mCameraCheckPosUse',
                                'mCameraCheckPos', 'mCheckCapsuleUse', 'mCheckCylinderUse', 'mCheckCylinderHeight'}}
# The passes a mesh is drawn in: 0x104 it takes shadows, 0x208 it casts them. 3U's meshes have every pass; GU's, by what
# they are. (A sky or a ground that casts puts everything under it in the shade.)
SCENERY, GROUND, STANDING = 0xE4C1, 0xE5C5, 0xE7CD
# a standing model's mDrawMode by light group: 1 drawn + 4 takes shadows + 8 casts them; Capcom's goes with the meshes'
# passes (1 E4C1, 5 E5C5, 13 E7CD)
DRAW_MODE = {4: 13, 8: 5}
NEAR = 200.0      # a mesh this near to where one stands takes shadows: Capcom's choice for 80 % of the 1,360 meshes of
#                   the two maps' areas, with more of the walls, as in 3U


@functools.cache
def card_tracks():
    """{track: GU's own entry for it} of a card: the form of every track added to 3U's objects"""
    sets = {p: d for p, t, d in arcpack.read(hm.gu_file(FILTER[0]))[1] if t == T_SDL}
    d = sets['stage\\m04d\\m04a01d\\sdl\\m04a01d-a00']
    return [tr for _, _, c, tr in sdl.objects(sdl.parse(d)) if c == U_CARD][0]


def light_group(model):
    """GU's group of the stage's lights for the few placed models light reaches in 3U. The others keep 3U's 8, which no
    light of GU's is in (a light reaches the models whose groups it shares, 0xbd25bc): GU's would blacken their far
    side. Capcom's Volcanic Hollow has such a one too (m12a03d-k01)"""
    return 4 if all(s4.constant_3u(m) is None for m in mrl.read(src(model, T_MRL))['mats']) else 8


# the mesh group 3U shows only while the camera is under water, where group 1 is hidden (0x870b64, of the objects with
# mPartsChange): the lake bed's plants, mist, the surface from below. Nobody dives in GU
UNDER_WATER = 2


def mesh_groups(path):
    return {x['group'] for x in mod.parse(src(path, T_MOD))['mesh_list']}


def scenery(d3, sheets, wet):
    """one of 3U's sets of placed models with GU's classes and tracks. Models that flip through a picture sheet are
    added to sheets, {model: (across, down, pictures, pictures per frame)}: GU does it in the material. Those with
    parts for under water are added to wet; the ones there only under water are left out"""
    s = sdl.parse(d3)
    change = {n: mesh_groups(sdl.values(s, tr['mpModel'])[0]) for _, n, _, tr in sdl.objects(s) if 'mPartsChange' in tr}
    sdl.remove_objects(s, lambda c, n: change.get(n) == {UNDER_WATER})
    wet |= {sdl.values(s, tr['mpModel'])[0] for _, n, _, tr in sdl.objects(s) if UNDER_WATER in change.get(n, ())}
    objects = sdl.objects(s)
    for i, _, c, tr in objects:
        if c == U_STAGE: s['ents'][i]['x'] = U_MODEL
        if 'mBillboard' in tr: s['ents'][i]['x'] = U_CARD
        if 'mGridU' in tr: sheets[sdl.values(s, tr['mpModel'])[0]] = [
            sdl.values(s, tr[k])[0] for k in ('mGridU', 'mGridV', 'mMaxPat', 'mPatSpeed')]
    ns = sdl.parse(sdl.convert_4u(sdl.build(s), drop=lambda c, track: track not in TRACKS[c],
                                  drop_ctrl=s4.sdl_drop_ctrl, drop_keyless=True))
    for (_, _, _, tr3), (i, _, c, tr) in reversed(list(zip(objects, sdl.objects(ns), strict=True))):
        ns['ents'][i]['parent'] = 9                  # the category of every one in GU's maps (3U's: 0)
        group = light_group(sdl.values(s, tr3['mpModel'])[0]) if 'mLightGroup' in tr else 0
        if group: sdl.set_values(ns, tr['mLightGroup'], [group])
        add = dict(mVFCullLevel=2, mCacheMode=1, mDrawMode=DRAW_MODE[group] if 'mCameraCheck' in tr else 1)
        if c == U_CARD:
            tilt = sdl.values(s, tr3['mAngle'])[0] if 'mAngle' in tr3 else (0.0, 0.0, 0.0)
            add.update(RotX=math.degrees(tilt[0]) % 360, RotZ=math.degrees(tilt[2]) % 360, mDist=0.0, Type=0)
        for name, value in add.items():
            like = card_tracks()['mDist' if name in ('RotX', 'RotZ') else name]
            sdl.set_values(ns, sdl.insert_track(ns, i, dict(like, name=name, name_off=sdl.add_string(
                ns, name.encode('ascii') + b'\0'))), [value])
    return ns


def set_passes(d, passes):
    """a GU model with the passes of its meshes set: passes(mesh, material name) -> the word"""
    m, b = mod.parse(d), bytearray(d)
    for i, x in enumerate(m['mesh_list']):
        struct.pack_into('<H', b, m['offsets']['meshes'] + 48 * i, passes(x, m['material_names'][x['material']]))
    return bytes(b)


def materials(gmrl):
    """{material name hash: words} of a GU MRL"""
    return {m['name']: m['words'] for m in mrl.read(gmrl)['mats']}


def prop_passes(model, gmod, gmrl):
    """a prop's meshes take shadows but for the blended ones (w7 class 0x8f). Only a lit prop casts one, as Capcom's do:
    an unlit one's own shadow would blacken its far side. 3U draws every prop in the ground's passes (0xefdf)"""
    mats, solid = materials(gmrl), STANDING if light_group(model) == 4 else GROUND
    return set_passes(gmod, lambda x, name: SCENERY if mats[mrl.name_hash(name)][7] >> 24 == 0x8F else solid)


def stage_passes(cfg, k, gmod, gmrl):
    """the area's main model: the ground and what stands by it take shadows, the far scenery and the sky (w6 bit 29
    clear) do not, and nothing of it casts any"""
    floors = s4.collision_floors(collision(cfg, k, 'g00'))
    tri = np.concatenate([v.reshape(-1, 3, 3) for f, (v, _) in floors.items() if f])
    low, high = tri.min(1) - NEAR, tri.max(1) + NEAR
    m, mats = mod.parse(gmod), materials(gmrl)

    def passes(x, name):
        if not mats[mrl.name_hash(name)][6] >> 29 & 1: return SCENERY
        at = m['offsets']['vb'] + x['streamOff'] + x['vertexStart'] * x['stride']
        pos = np.frombuffer(gmod, np.uint8, x['numVertices'] * x['stride'], at).reshape(-1, x['stride'])[:, :12]
        pos = np.frombuffer(pos.tobytes(), '<f4').reshape(-1, 1, 3)
        return GROUND if ((pos >= low) & (pos <= high)).all(2).any() else SCENERY
    return set_passes(gmod, passes)


def collision(cfg, k, kind):
    """GU's collision of area k from 3U's: kind g00 / w00 (ground, walls) or the same for projectiles, g00-shell .."""
    f, wall = cfg.files[k], kind.startswith('w')
    d = src('stage\\%sd\\%sa%02dd\\collision\\%sa%02dd-a-%s00' % (cfg.s3, cfg.s3, f, cfg.s3, f, kind[0]), T_SBC)
    gu = sbc.convert_4u(d, groups=lambda b: stage3u.groups_gu(b, wall))
    if f in cfg.shore: gu = stage3u.close_water(gu, sbc.parse(d)['groups'], wall, cfg.shore[f])
    if wall: gu = stage3u.mark_edges(gu, collision(cfg, k, 'g00'), stage3u.ways(cfg.m, cfg.areas, cfg.moved)[f])
    return stage3u.split_parts(gu, cfg.slots.get(k, 1))


def repeated(s, n):
    """a scheduler whose loop is n of the old ones: the moving tracks' keys n times over"""
    loop = s['frames']
    for e in s['ents']:
        if len(e['times'] or ()) < 2: continue
        at = [t & 0xffffff for t in e['times']]
        if at[-1] > loop or at[-2] >= loop - 1:
            raise ValueError('%s: keys at %s in a loop of %d' % (e['name'], at, loop))
        # the key at the loop's end holds until the next one starts, one frame on
        e['times'] = [(t >> 24) << 24 | r * loop + min(t & 0xffffff, loop - (r < n - 1))
                      for r in range(n) for t in e['times']]
        e['values'] *= n
    s['frames'] = loop * n
    return s


def join(s, more):
    """the objects of scheduler `more` into s, each in its own category (sdl.copy_object gives them s's)"""
    for i, *_ in sdl.objects(more): s['ents'][sdl.copy_object(s, more, i)]['parent'] = more['ents'][i]['parent']


def area_sets(cfg, a3, sheets, wet, posts):
    """([GU's schedulers -a00 .. of an area], [3U's names]) from 3U's sets (-a.., -s.., -c..: far scenery, plants that
    sway, props that fade before the camera) and the given ones. 3U has up to ten, each with a loop of its own
    length, GU five slots: those of one length go together, and past five two lengths take their common multiple, as
    Capcom did (m12a00d-a02 .. -a04 -> GU m04a00d-a00, loops of 96, 128 and 120 frames -> 4096)"""
    folder = os.path.join(s4.U4, a3[:-1], 'stage', cfg.s3 + 'd', a3, 'sdl')
    names = sorted(f.split('.')[0] for f in os.listdir(folder) if re.match(re.escape(a3) + r'[-_][acs]\d\d\.', f))
    loops = {}                                       # length (0: nothing moves): schedulers
    for s in [scenery(src('stage\\%sd\\%s\\sdl\\%s' % (cfg.s3, a3, n), T_SDL), sheets, wet) for n in names] + posts:
        moves = any(len(e['times'] or ()) > 1 for e in s['ents'])
        loops.setdefault(s['frames'] if moves else 0, []).append(s)
    if len(loops) > 1 and 0 in loops:
        still = loops.pop(0)
        loops[min(loops)] += still
    keys = lambda a, loop: loop // a * sum(len(e['times'] or ()) for s in loops[a] for e in s['ents'])
    while len(loops) > 5:
        a, b = min(itertools.combinations(sorted(loops), 2),
                   key=lambda pair: sum(keys(x, math.lcm(*pair)) for x in pair))
        both = [repeated(s, math.lcm(a, b) // x) for x in (a, b) for s in loops.pop(x)]
        loops.setdefault(math.lcm(a, b), []).extend(both)
    out = []
    for loop, (first, *others) in sorted(loops.items()):
        for s in others: join(first, s)
        if loop: first['frames'] = loop
        out.append(first)
    return out, names


def brightest(way1, colour1, way2, colour2):
    """the most a surface gets from two lights in any of the three colours, whatever side it turns to them"""
    turn = sum(a * b for a, b in zip(way1, way2))
    return max((a * a + b * b + 2 * a * b * turn) ** 0.5 if a + b * turn > 0 and b + a * turn > 0 else max(a, b)
               for a, b in zip(colour1, colour2))


def filter_3u(d3):
    """GU's filter (FILTER) with the lights, the fog and the haze of a 3U area's: 3U has the same nine objects in every
    area, and heat haze in some. What 3U has no counterpart for is off. The bloom is 3U's, a blur of the whole picture
    over the picture (threshold 0), at a third of its colour: GU's adds more, and to linear light. With that the dark
    rock and the ground beside the lava of the Volcano's areas 7, 8 and 10 come out as in pictures of MH3U (C, within
    10 of 255)"""
    u, g = sdl.parse(sdl.convert_4u(d3)), sdl.parse(dict(((p, t), d) for p, t, d in
                                                         arcpack.read(hm.gu_file(FILTER[0]))[1])[FILTER[1], T_SDL])
    src3 = {}
    for _, name, _, tracks in sdl.objects(u):
        for k, t in tracks.items():
            if t['values'] is None: continue
            v = sdl.values(u, t)
            if any(x != v[0] for x in v): raise ValueError('3U filter: %s.%s changes over time' % (name, k))
            src3[name, k] = v[0]
    go = {n: tr for _, n, _, tr in sdl.objects(g)}

    def put(name, track, value):
        t = go[name][track]
        sdl.set_values(g, t, [value] * len(t['times']))

    def scaled(name, track, k):
        return tuple(k * c for c in src3[name, track][:3]) + (0.0,)

    def way(light):                                      # towards the light, as GU's mDir
        v = src3[light, 'mPos'][:3]
        n = sum(x * x for x in v) ** 0.5
        return tuple(x / n for x in v)

    def cap(who):
        (main, k1), (sub, k2) = LIGHTS[who + '01-InfiniteLight'], LIGHTS[who + '02-InfiniteLight']
        return min(1.0, BODY_LIGHT / brightest(way(main), scaled(main, 'mColor', k1)[:3],
                                               way(sub), scaled(sub, 'mColor', k2)[:3]))

    caps = {who: cap(who) for who in ('EM', 'PL')}
    for name, (light, k) in LIGHTS.items():
        put(name, 'mColor', scaled(light, 'mColor', k * caps.get(name[:2], 1.0)))
        put(name, 'mDir', way(light) + (0.0,))
    for name, k in SKY.items():
        put(name, 'mColor', scaled('HemiSphereLight', 'mColor', k))
        put(name, 'mRevColor', scaled('HemiSphereLight', 'mRevColor', k))
        put(name, 'mDir', (0.0, 1.0, 0.0, 0.0))
    for light in ('light1', 'light2'):                   # GU's other light sets of a map: 3U has the one
        for track, name, own in (('inf1', 'PL01-InfiniteLight', 'mColor'), ('inf2', 'PL02-InfiniteLight', 'mColor'),
                                 ('hemi', 'PL03-HemiSphereLight', 'mColor')):
            put('StageDataSet', '%s-%s-Color' % (light, track), sdl.values(g, go[name][own])[0])
        put('StageDataSet', light + '-hemi-RevColor', sdl.values(g, go['PL03-HemiSphereLight']['mRevColor'])[0])
    # the few lit props: what reaches them from every side in 3U (its ambient and camera light, the sky's average)
    sky = [(a + b) / 2 for a, b in zip(src3['HemiSphereLight', 'mColor'], src3['HemiSphereLight', 'mRevColor'])]
    put('AmbientLight', 'mColor', tuple(a + b + c for a, b, c in zip(
        src3['AmbientLight', 'mColor'][:3], src3['CameraLight', 'mColorList'][:3], sky)) + (0.0,))

    put('BloomFilter', 'mThrethold', src3['AppBloomFilter', 'mThrethold'])
    put('BloomFilter', 'mBloomColor', scaled('AppBloomFilter', 'mBloomColor', 1 / 3))
    for track in ('Draw', 'mType', 'mFactor'): put('ColorCorrectFilter', track, src3['ColorCorrectFilter', track])
    if src3['AppColorFog', 'mFogType'] != 1: raise ValueError('3U fog type %s' % src3['AppColorFog', 'mFogType'])
    put('ColorFog', 'mDistanceType', 1)
    for track in ('mColor', 'mDensity', 'mStart', 'mEnd'): put('ColorFog', track, src3['AppColorFog', track])
    t = go['ColorFog'].get('mCurve')
    if t: sdl.set_values(g, t, [b[:32] + b[:32] + b[64:] for b in sdl.values(g, t)], times=t['times'])  # straight line

    # 3U's haze is one strip of three rows of colours, by the camera's heading against the sun (0x1f7258, 0x1f68ac: the
    # middle row at mMiddleRate of the screen's height, mUseBottom 0 = a bottom row of nothing): GU's two gradients
    mid = round(256 * src3['SunFilter', 'mMiddleRate'])
    bottom = 'mBtm' if src3['SunFilter', 'mUseBottom'] else None
    for name, rows, top, end in (('MhFilter', ('mTop', 'mMid'), 0, mid),
                                 ('MhFilter_bottom', ('mMid', bottom), mid, 256)):
        put(name, 'mTopPos', top), put(name, 'mBottomPos', end)
        put(name, 'mBreandState', 0)                     # 3U's own blend (0x1f68ac), GU's and MH4U's value for it
        put(name, 'mSunPos', src3['SunFilter', 'mSunPos'])
        for gu, row in zip(('Top', 'Btm'), rows):
            for side in ('Front', 'Back', 'Near', 'Far'):
                put(name, '%s %s' % (gu, side), src3['SunFilter', row + side] if row else (0.0,) * 4)
        put(name, 'Draw', int(end > top))
    sdl.remove_objects(g, lambda c, n: n == 'GodRaysFilter')
    sdl.remove_objects(u, lambda c, n: n != 'HazeFilter')       # the same class in both games (0x70cc7783)
    join(g, u)
    return sdl.build(g)


def build_area(cfg, k, rep):
    g, a3 = '%sa%02dd' % (cfg.g, k), '%sa%02dd' % (cfg.s3, cfg.files[k])
    _, ents = arcpack.read(hm.gu_file('arc/stage/%sd/a%02d.arc' % (cfg.g, k)))
    main3, gmain = 'stage\\%sd\\%s\\%s' % (cfg.s3, a3, a3), 'stage\\%sd\\%s\\%s' % (cfg.g, g, g)
    # the ground and, where the area's list of files names one, the model of the water's surface: Capcom's areas have
    # both in one model (m04a07d, m06a02d)
    parts = [main3] + [w.decode() for w in re.findall(rb'stage[^\0]+suimen', src(main3, T_AREA_FILES))]
    d3, mrl3 = [src(p, T_MOD) for p in parts], [src(p, T_MRL) for p in parts]
    # where the surface has a side seen from below, so has the ground: its group 2 is the plants on the lake's bed
    under = (UNDER_WATER,) if any(UNDER_WATER in mesh_groups(p) for p in parts[1:]) else ()
    gmod, mats = s4.convert_models([(d, '_w' * i) for i, d in enumerate(d3)], under,
                                   solid_alpha=s4.alpha_tested_4u(mrl3[0]), added=[s4.added_3u(m) for m in mrl3])
    s4.check_model(gmod, d3, under)
    gmrl, texs, _ = s4.build_mrl(mats, dict(enumerate(mrl3)))
    models, tail, drop = [(gmain, gmrl, stage_passes(cfg, k, gmod, gmrl), texs)], [], {gmain}
    r = rep['a%02d' % k] = dict(source=main3, meshes=len(mats))
    for p, t, d in ents:
        if t == T_SDL and re.search(r'-a0\d$', p): drop |= set(sdl.resource_paths(sdl.parse(d)))
    ents = [e for e in ents if not (e[1] == T_SDL and re.search(r'-a0\d$', e[0]))]
    ents = area_sounds(cfg, k, ents)
    files, posts = area_effects(cfg, k, r)
    sheets, wet, seen = {}, set(), {gmain}
    sets, r['sets'] = area_sets(cfg, a3, sheets, wet, posts)
    r['loops'] = [s['frames'] for s in sets]
    for i, ns in enumerate(sets):
        ms, cols = hm.props_of(ns, r)
        if cols: raise ValueError('%s: a set with collision: %s' % (a3, cols))
        standing = {sdl.values(ns, tr['mpModel'])[0] for _, _, _, tr in sdl.objects(ns) if 'mCameraCheck' in tr}
        for path, pr, pm, pt in ms:
            if path in sheets or path in wet:
                pm, pr, pt, _ = s4.convert_prop(path, solid_alpha=True, sheet=sheets.get(path),
                                                drop_groups=(UNDER_WATER,) if path in wet else ())
            pm = prop_passes(path, pm, pr) if path in standing else set_passes(pm, lambda x, name: SCENERY)
            if path not in seen: models.append((path, pr, pm, pt))
            seen.add(path)
        tail.append(('stage\\%sd\\%s\\sdl\\%s-a%02d' % (cfg.g, g, g, i), T_SDL, sdl.build(ns)))
    fpath = 'stage\\%sd\\%s\\sdl\\%s-f' % (cfg.g, g, g)
    at = [i for i, e in enumerate(ents) if e[0] == fpath and e[1] == T_SDL][0]
    ents[at] = (fpath, T_SDL, filter_3u(src('stage\\%sd\\%s\\sdl\\%s-f' % (cfg.s3, a3, a3), T_SDL)))
    out, r['dropped_textures'] = hm.ordered(ents, drop, hm.models_textures(models), models, tail)
    return keep_alpha(files + out)


def area_sounds(cfg, k, ents):
    """the area's entries with 3U's own sounds for the host's: the placed ones and its breakables'"""
    f, folder = cfg.files[k], cfg.g + 'd'
    host = tuple('sound\\%s\\map\\%s\\' % (x, folder) for x in ('se', 'call'))
    new = snd3u2gu.area_entries(*stage3u.sounds(cfg.m, f), stage3u.BREAK_SOUND.get((cfg.m, f), ()), folder,
                                '%sa%02dd' % (cfg.g, k))
    zones = {r['path'] for r in snd_area.ses_parse(new[-1][2], True) if r['type'] == 3}
    return [e for e in ents if not e[0].startswith(host)] + [(p, T_REVERB, echoes(cfg)) for p in zones] + new


def echoes(cfg):
    """the reverb preset of each area: its number, in both games (stage3u.echoes; GU 0x4ddbb8). Their reverbs take
    different values, so an area gets GU's own from the Misty Peaks, of the area whose 3U preset is the closest: how
    much of it is heard, then how long it lasts"""
    like, = [d for _, t, d in arcpack.read(hm.gu_file('arc/stage/m04d/m04d.arc'))[1] if t == T_REVERB]
    gu = {struct.unpack_from('<I', like, o)[0]: like[o + 4:o + 64] for o in range(12, len(like), 64)}
    theirs, out = stage3u.echoes(12), []
    for a, (wet, secs) in enumerate(stage3u.echoes(cfg.m)):
        near = min(sorted(gu), key=lambda i: (round(abs(theirs[i][0] - wet), 2), abs(theirs[i][1] - secs)))
        out.append(struct.pack('<I', a) + gu[near])
    return like[:6] + struct.pack('<H', len(out)) + like[8:12] + b''.join(out)


def keep_alpha(ents):
    """dn.keep_alpha (what the texture converter made opaque) for the 3DS's textures; the Wii U's move over as they
    are"""
    idx = s4.tex4_index()
    return [dn.keep_alpha([e])[0][0] if e[1] == T_TEX and e[0] in idx and open(idx[e[0]], 'rb').read(4) != b'\0XET'
            else e for e in ents]


# 3U places an area's own effects (swarms, falling sand) in one more scheduler, as objects of STAGE_EFFECT. GU has a
# class for that too, uFestActorModel (EFFECT_LIKE is the one Capcom placed): when its flag is set it posts the record
# with its key of its effect list in the area on screen (0x53c344), and the effect ends with the object (0x43224). A
# set's scheduler plays and begins again (0x966164); one for the effects that go on never comes to its end (FOREVER).
# The filter's stays in one of 13 sections the stage gives it (0x4fe75c, 0x5187f8), at its first frame in an ordinary
# area: what it should post never starts (C, film).
STAGE_EFFECT, U_POST = 0x6e8b3bd3, 0x7d914bd3
RUMBLE = 3                    # an eruption: 85 frames after each start 3U also plays request 15 of
                              # the area's bank and shakes the camera (0x2C3F80)
EFFECT_LIKE = 'arc/stage/m27d/a01.arc', 'stage\\m27d\\m27a01d\\sdl\\m27a01d-f'
ONCE = 2 << 24                                      # key mode: set as its frame passes
FOREVER = 0x7FFFFF                                  # 38 hours at 60 a second
PEL_POS, PEL_SCALE, PEL_KEY, PEL_SIZE = 2, 34, 50, 162
# the rest of a posted effect's record, as in the one Capcom's own scheduler posts (effect\pel\em\em088_00u, key 600):
# at its own place and turn, and all the elements of the file (+0x48; the eruptions' answer to 2 only)
POSTED = bytearray(bytes(0x34) + efl4u2gu.PEL_TAIL_WORLD)
POSTED[0x34], POSTED[0x38:0x3a], POSTED[0x48:0x4c] = 0, bytes(2), b'\xff' * 4


def restarts(n, low, high):
    """[frames] between the starts of effect n, which 3U starts anew after a time between low and high: a round of
    sixteen for the random ones, each time and its mirror image, so that all of one range last as long"""
    low, high = round(low), round(high)
    if low == high: return [low]
    draw, out = random.Random(n), []
    for _ in range(8):
        d = draw.randint(0, high - low)
        out += [low + d, high - d]
    draw.shuffle(out)
    return out


def post_scheduler(pel, key, waits):
    """a scheduler with one object, which posts the record `key` of the effect list `pel` at the start of each of
    `waits`"""
    s = sdl.parse([d for p, t, d in arcpack.read(hm.gu_file(EFFECT_LIKE[0]))[1]
                   if (p, t) == (EFFECT_LIKE[1], T_SDL)][0])
    sdl.remove_objects(s, lambda c, name: c != U_POST)
    (_, _, _, tr), = sdl.objects(s)
    sdl.set_values(s, tr['ProofEffectList'], [sdl.add_string(
        s, struct.pack('<I', hm.T_PEL) + pel.encode('ascii') + b'\0')], [0])
    sdl.set_values(s, tr['EffectUniqueID'], [key], [0])
    *starts, loop = itertools.accumulate(waits, initial=0)
    sdl.set_values(s, tr['EffectCreateFlag'], [0] + [1, 0] * len(starts),
                   [0] + [ONCE | t + d for t in starts for d in (1, 3)])
    s['frames'] = loop
    return s


def area_effects(cfg, k, rep):
    """(the entries of the effects 3U places in the area, [a scheduler posting each]). GU looks up what an effect draws
    while it loads the effect: its pictures and cuts come before it, as in Capcom's stage arcs, or nothing shows (C,
    films of the Volcano's eruptions)"""
    a3, pel = '%sa%02dd' % (cfg.s3, cfg.files[k]), 'effect\\pel\\st\\m%02d\\a%02d' % (cfg.folder, k)
    s = sdl.parse(src('effect\\sdl\\st\\%sd\\%s\\%s_000' % (cfg.s3, a3, a3), T_SDL))
    records, files, posts = [], {}, []
    for n, (_, name, cls, tr) in enumerate(sdl.objects(s), 1):
        track = {x: sdl.values(s, t)[0] for x, t in tr.items()}
        more = set(track) - {'mpEffectList', 'mPos', 'mAngle', 'mScale', 'mLoopFrame', 'mIsOnlinePause',
                             'mLimitMinTime', 'mLimitMaxTime', 'mForceRestart', 'mSpecialFlag'}
        if cls != STAGE_EFFECT or more or track.get('mSpecialFlag', 0) not in (0, RUMBLE):
            raise ValueError('%s_000: %s, class %08x: %s' % (a3, name, cls, track))
        path, period = track['mpEffectList'], [track.get(x, 0) for x in ('mLimitMinTime', 'mLimitMaxTime')]
        turn = tuple(math.degrees(x) for x in track.get('mAngle', (0.0,) * 3)[:3])
        records.append(efl4u2gu.pel_record(path, dict(
            id=n, joint=-1, pos=track['mPos'][:3], rot=turn, scl=track.get('mScale', (1.0,) * 3)[:3],
            gu=POSTED)))
        posts.append(post_scheduler(pel, n, restarts(n, *period) if period[1] else [FOREVER]))
        rep.setdefault('effects', []).append('%s at %s%s' % (
            path, [round(x) for x in track['mPos'][:3]], ', every %d to %d frames' % (*period,) if period[1] else '')
            + ' without its rumble' * ('mSpecialFlag' in track))
        files[path, efl3u2gu.T_EFL] = efl = efl3u2gu.efl(src(path, efl3u2gu.T_EFL))
        for name in sorted(set(re.findall(rb'effect\\tex[\w\\]+', efl))):           # its pictures and their cuts
            p = name.decode('ascii')
            if p in s4.tex4_index(): files[p, T_TEX] = s4.convert_texture(p)
            else: files[p, efl3u2gu.T_EAN] = efl3u2gu.ean(src(p, efl3u2gu.T_EAN))
    if records: files[pel, hm.T_PEL] = b'PEL\0' + struct.pack('<4I', 15, 0, 0, len(records)) + b''.join(records)
    order = {efl3u2gu.T_EFL: 1, hm.T_PEL: 2}
    return sorted(((p, t, d) for (p, t), d in files.items()), key=lambda e: order.get(e[1], 0)), posts


def sun_list(cfg, gu_list, rep):
    """GU's sun of the host (a flare and a disc: keys area x 100 and + 1, uLensFlareCtrl 0x517218, where the filter's
    fourth object is: 0x501f24), in the areas 3U has one in: those with a flare file (effect\\lfp)"""
    count, d = efl4u2gu.pel_lists(gu_list)[2]
    records = []
    for k, f in sorted(cfg.files.items()):
        if not os.path.isdir(os.path.join(s4.U4, '%sa%02d' % (cfg.s3, f), 'effect', 'lfp')): continue
        rep.setdefault('sun', []).append(k)
        step = 1 + d[0] + PEL_SIZE
        for n in (0, 1):
            r = bytearray(d[n * step:(n + 1) * step])
            struct.pack_into('<3f', r, step - PEL_SIZE + PEL_SCALE, 1.0, 1.0, 1.0)
            struct.pack_into('<H', r, step - PEL_SIZE + PEL_KEY, 100 * k + n)
            records.append(bytes(r))
    return b'PEL\0' + struct.pack('<4I', 15, 0, 0, len(records)) + b''.join(records)


# ------------------------------------------------------------------ breakables

# 3U's scheduler of a breakable: its pieces, in place until they fall (uStageKoware), props that fade (uStageSet) and
# its dust. GU's has a uKowareObj, which holds what 3U keeps in code (stage3u.breakables), and a chain of uKowareModel.
# C: 3U's eight on the Misty Peaks against the eight Capcom made of them (m04d.arc).
PIECE, PROP, KOWARE = 0x0f54a316, 0x2516a76b, 0x3dfe3bc2
SET_LIKE = 'arc/stage/m04d/m04d.arc', 'stage\\m04d\\m04a04d\\sdl\\m04a04d-k01'
FADE_LIKE = 'arc/stage/m19d/m19d.arc', 'stage\\m19d\\m19a01d\\sdl\\m19a01d-k03'
LINEAR = 3 << 24                                    # key mode, over its frame
STEP = 6                                            # a piece's keys, in frames of 1/60 s
SLOWED = 0, 6, 8, 10, 16, 20, 30, 40, 71, 159       # 3U 0xc9f1f8: ticks to top speed by a piece's damping x 10
DUST = 'effect\\st\\st000_000', 1.6                 # GU's own; Capcom's scales are 1.3 to 2.2 times 3U's


def fallen(v0, a, r, t):
    """how far a piece has gone along one axis after t ticks of 1/30 s (3U 0x2c4400): speed, acceleration, damping"""
    if 0.01 <= r < 1:
        top, end = a / (1 - r), SLOWED[min(max(int(r * 10), 1), 9)]
        if t >= end: return (t - end) * top + end * (v0 + a + top) / 2
        return ((v0 + a) * (2 - t / end) + top * t / end) * t / 2
    return v0 * t + a * t * t / 2 + (r - 1) * a * t ** 3 / 3 if r >= 1 else a * t


def piece_keys(tr, ns):
    """[(frame, position, rotation in radians)] of a falling piece until 3U takes it away, below mJimen"""
    v = {k: sdl.values(ns, t)[0] for k, t in tr.items() if t['values'] is not None}
    wait, out, frame = v['mWait'], [], 0
    while True:
        t = max(frame / 2 - wait, 0)
        pos = [v['mInitPos'][i] + fallen(v['mInitVel'][i], v['mVel'][i], v['mRes'][i], t) for i in range(3)]
        rot = [math.radians(v['mInitRot'][i] + (2 * v['mRotVel'][i] + v['mRotVel'][i] * (v['mRotRes'][i] - 1) * t)
                            * t / 2) for i in range(3)]
        out.append((frame, pos, rot))
        if pos[1] < v['mJimen']: return out
        if frame > 1800: raise ValueError('a piece that never lands: %s' % v)
        frame += STEP


def one_shape(shapes):
    """(capsule, radius, p0, p1 - p0) for a breakable's one or two shapes: GU has room for one, so two become the
    capsule through their far ends"""
    ends = [p for cap, _, p0, p1 in shapes for p in ((p0, p1) if cap else (p0,))]
    a, b = ends[0], ends[-1]
    if len(ends) > 2: r = max(r for _, r, _, _ in shapes) + max(off_line(p, a, b) for p in ends) / 2
    else: r = max(r for _, r, _, _ in shapes)
    return int(a != b), r, a, [y - x for x, y in zip(a, b)]


def off_line(p, a, b):
    """distance of p from the line a b, on the ground"""
    dx, dz = b[0] - a[0], b[2] - a[2]
    return abs((p[0] - a[0]) * dz - (p[2] - a[2]) * dx) / math.hypot(dx, dz) if dx or dz else 0.0


def koware_set(cfg, k, slot, d3, record, request):
    """GU scheduler of breakable `slot` (1..4) of area k <- 3U's bytes d3, its code record and the request it plays"""
    path, name = SET_LIKE
    s = sdl.parse([d for p, t, d in arcpack.read(hm.gu_file(path))[1] if (p, t) == (name, T_SDL)][0])
    fade = sdl.parse([d for p, t, d in arcpack.read(hm.gu_file(FADE_LIKE[0]))[1] if (p, t) == (FADE_LIKE[1], T_SDL)][0])
    fade = [e for e in fade['ents'] if e['name'] == 'mTransparency'][0]
    ns, models, dust = sdl.parse(sdl.convert_4u(d3)), [], 1
    for _, name, cls, tr in sdl.objects(ns):
        one = lambda t: sdl.values(ns, tr[t])
        if cls == PIECE:
            models.append((name, one('mpModel')[0], piece_keys(tr, ns), [(0, 1.0)]))
        elif cls == PROP:
            shown = [(t & 0xffffff, v) for t, v in zip(tr['mTransparency']['times'], one('mTransparency'))]
            models.append((name, one('mpModel')[0], [(0, (0, 0, 0), (0, 0, 0))], shown))
        elif cls == STAGE_EFFECT: dust = tr['mpEffectList']['times'][-1] & 0xffffff
        else: raise ValueError('%sa%02d breakable %d: %s of class %08x' % (cfg.s3, cfg.files[k], slot, name, cls))
    ents, frames = s['ents'], 1 + max(max(keys[-1][0], shown[-1][0]) for _, _, keys, shown in models)
    first, second = [i for i, e in enumerate(ents) if e['kind'] == 2 and e['x'] == s4.KOWARE_MODEL][:2]
    size, end = second - first, [i for i, e in enumerate(ents) if e['kind'] == 4][0]
    head, block, tail = ents[:first], ents[first:second], ents[end:]
    s['ents'], s['frames'] = head, frames
    for n, (name, model, keys, shown) in enumerate(models):
        at, new = len(head), []
        for e in block + [dict(fade, parent=first, name_off=sdl.add_string(s, b'mTransparency\0'))]:
            e = dict(e, times=list(e['times']) if e['times'] is not None else None)
            if e['kind'] != 2: e['parent'] += at - first
            new.append(e)
        head += new
        new[0]['name'], new[0]['name_off'] = name, sdl.add_string(s, name.encode('ascii') + b'\0')
        tr = {e['name']: e for e in new[1:]}
        sdl.set_values(s, tr['mOffset'], [p for _, p, _ in keys], [LINEAR | f for f, _, _ in keys])
        sdl.set_values(s, tr['mRot'], [r for _, _, r in keys], [LINEAR | f for f, _, _ in keys])
        sdl.set_values(s, tr['mTransparency'], [v for _, v in shown], [LINEAR | f for f, _ in shown])
        ref = sdl.add_string(s, struct.pack('<I', T_MOD) + model.encode('ascii') + b'\0')
        tr['mpModel']['values'], tr['mpModel']['times'] = struct.pack('<I', ref), [0]
        tr['mpNext']['values'] = struct.pack('<I', at + size + 1 if n + 1 < len(models) else 0)
        sdl.set_values(s, tr['mCameraCheck'], [0])
        sdl.set_values(s, tr['mLightGroup'], [light_group(model)])
        sdl.set_values(s, tr['mDrawMode'], [DRAW_MODE[light_group(model)]])
    head += tail
    vital, at, scale, shapes = record
    capsule, radius, p0, p1 = one_shape(shapes)
    top = [tr for _, _, c, tr in sdl.objects(s) if c == KOWARE][0]
    for name, v in dict(mId=slot, mAtType=capsule, mAtRadius=radius, mAtPos0=p0, mAtPos1=p1, moveFrame=frames,
                        quakeType=255, reactType=0, mEffectUniqueId=100 * k + 10 * slot).items():
        sdl.set_values(s, top[name], [v])
    sound = {e['name']: e for e in tail if e['times'] is not None}
    sdl.set_values(s, sound['mKowareSeReqId'], [request])
    sdl.set_values(s, sound['mKowareSeReqPos'], [at])
    sdl.set_values(s, sound['mKowareSeReqArea'], [k])
    sound['Koware Request']['times'] = [t & 0xff000000 | dust + 1 for t in sound['Koware Request']['times']]
    return sdl.build(s)


def footsteps(cfg):
    """GU's list of the footstep sounds each area loads (C: 0x4e98ac): five {ground type, its bank}, the first one also
    for a type left out. Here the area's grounds by their surface; a wall to climb counts with the first ones"""
    out = struct.pack('<fI', 8.0, host_areas(cfg))
    for a in range(host_areas(cfg)):
        size = collections.Counter()
        for kind in ('g00', 'w00') if a in cfg.files else ():
            s = sbc.parse(collision(cfg, a, kind))
            verts, tris, groups = (np.frombuffer(s[k], t).reshape(-1, n) for k, t, n in (
                ('verts', '<f4', 4), ('tris', '<u2', 16), ('groups', '<u4', 8)))
            for p in s['parts']:
                _, _, t0, n, v0, _ = p['pairs']
                x, y, z = (verts[v0 + tris[t0:t0 + n, i], :3] for i in (6, 7, 8))
                types = groups[tris[t0:t0 + n, 9], 1] & 0xFF
                for k, surface in zip(types.tolist(), abs(np.cross(y - x, z - x)[:, 1])):
                    size[k] += surface if kind == 'g00' else math.inf
        kinds = [k for k, _ in size.most_common() if k]
        out += b''.join(struct.pack('<BI', k, k) for k in (kinds + [0] * 5)[:5])
    return out


def build_stage_arc(cfg, streams, rep):
    """entries of the stage's own arc: the host's with 3U's breakables, gathering points (drawn from one model by mesh
    group), ground colours and the given stream list"""
    g, r = cfg.g, rep.setdefault('stage_arc', {})
    _, ents = arcpack.read(hm.gu_file('arc/stage/%sd/%sd.arc' % (g, g)))
    is_set = lambda p, t: t == T_SDL and re.search(r'-k0\d$', p)
    item = 'stage\\%sd\\%sd-item\\%sd-item' % (g, g, g)
    drop, models, sets = {item}, [], []
    for p, t, d in ents:
        if is_set(p, t): drop |= set(sdl.resource_paths(sdl.parse(d)))
    ents = [e for e in ents if not is_set(e[0], e[1]) and not (e[1] == T_SBC and e[0] in drop)]
    for f, k, area, slot, record in breakables(cfg):
        a3, a = '%sa%02dd' % (cfg.s3, f), '%sa%02dd' % (g, area)
        d = koware_set(cfg, area, slot, src('stage\\%sd\\%s\\sdl\\%s-k%02d' % (cfg.s3, a3, a3, k), T_SDL), record,
                       stage3u.BREAK_SOUND[cfg.m, f][k])
        ms, cols = hm.props_of(sdl.parse(d), r)
        if cols: raise ValueError('%s breakable %d has collision: %s' % (a3, k, cols))
        models += [(path, pr, prop_passes(path, pm, pr), pt) for path, pr, pm, pt in ms
                   if path not in {x[0] for x in models}]
        sets.append(('stage\\%sd\\%s\\sdl\\%s-k%02d' % (g, a, a, slot), T_SDL, d))
        r.setdefault('breakables', []).append('%s-k%02d -> area %d slot %d' % (a3, k, area, slot))
    pm, pr, pt, _ = s4.convert_prop('stage\\%sd\\%s-item\\%s-item' % ((cfg.s3,) * 3), solid_alpha=True)
    pm = s4.regroup_model(pm, ITEM_GROUPS | OWN_ORE.get(cfg.m, {}))
    models.append((item, pr, set_passes(pm, lambda x, name: SCENERY), pt))
    colours = {cfg.areas[f]: c for f, c in stage3u.ground_colours(cfg.m).items() if f in cfg.areas}
    ents = [(p, t, streams if t == T_STQR else echoes(cfg) if t == T_REVERB else footsteps(cfg) if t == T_FOOTSTEPS else
             efl4u2gu.soil_palette(d, colours) if t == efl4u2gu.T_PEC else d) for p, t, d in ents]
    out, r['dropped_textures'] = hm.ordered(ents, drop, hm.models_textures(models), models, sets)
    return keep_alpha(out)


def breakables(cfg):
    """[(file area, k, GU area, slot 1..4, record of stage3u.breakables)]. cfg.slots = {GU area: its first slot} where
    the host's code keeps the others for objects of its own"""
    return [(f, k, cfg.areas[f], cfg.slots.get(cfg.areas[f], 1) + k, record)
            for f, records in stage3u.breakables(cfg.m).items() if f in cfg.areas for k, record in enumerate(records)]


def build_kod(cfg, gu_kod):
    """GU's durability list with our breakables: {area, slot, its bit in the quest's record, 0, durability}"""
    rows = sorted((a, slot, record[0]) for _, _, a, slot, record in breakables(cfg))
    return struct.pack('<fI', struct.unpack_from('<f', gu_kod)[0], len(rows)) + b''.join(
        struct.pack('<4BH', a, slot, bit, 0, vital) for bit, (a, slot, vital) in enumerate(rows))


def dust_list(cfg, gu_list):
    """effect\\pel\\st\\mNN_000: the dust each breakable raises, found by its mEffectUniqueId (GU 0x512b20)"""
    count, d = efl4u2gu.pel_lists(gu_list)[2]
    like, records, (path, size) = d[1 + d[0]:1 + d[0] + PEL_SIZE], [], DUST
    for _, _, a, slot, (_, at, scale, _) in breakables(cfg):
        r = bytearray(like)
        struct.pack_into('<3f', r, PEL_POS, *at)
        struct.pack_into('<3f', r, PEL_SCALE, *(scale * size,) * 3)
        struct.pack_into('<H', r, PEL_KEY, 100 * a + 10 * slot)
        records.append(bytes([len(path)]) + path.encode('ascii') + bytes(r))
    return b'PEL\0' + struct.pack('<4I', 15, 0, 0, len(records)) + b''.join(records)


# ------------------------------------------------------------------ music

def build_streams(cfg, out, rep):
    """(the stage's stream list, the list with its battle theme), their .opus files written into out. GU's sequence of
    an area's sound is the area's number, 0x32 is the jingle that opens a quest; module/bgm.c plays the theme where GU
    picks the host's"""
    log = rep.setdefault('streams', [])
    level, (areas, jingle, theme), rows = snd_bgm.levels_3u(log)[0], stage3u.music(cfg.m), {}

    def stream(mca, path):
        if path not in rows:
            log.append('%s <- %s' % (path, os.path.basename(mca)))
            with open(mca, 'rb') as f: opus, n, start, end, _ = snd_bgm.convert_track(f.read(), log)
            to = os.path.join(out, 'nativeNX', path.replace('\\', '/') + '.opus')
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to, 'wb') as f: f.write(opus)
            rows[path] = [path, len(opus), n, 2, snd_bgm.RATE, start, end, snd_bgm.STREAM_HASH, 0]
        return rows[path]

    own = 'sound\\bgm\\map\\m%02dd\\wav\\m%02d' % (cfg.folder, cfg.folder)
    play = {cfg.areas[f]: (stream(mca, own + os.path.basename(mca)[3:-4]), db) for f, (mca, db) in areas.items()
            if f in cfg.areas}
    play[0x32] = stream(jingle[0], own + 'cmpd'), jingle[1]
    base, = [d for p, t, d in arcpack.read(hm.gu_file('arc/stage/%sd/%sd.arc' % (cfg.g, cfg.g)))[1] if t == T_STQR]
    s = snd_bgm.stqr_parse(base)
    s['streams'] = list(rows.values())
    for i, q in enumerate(s['seqs']):
        number, index = struct.unpack_from('<I', q)[0], struct.unpack_from('<I', q, 92)[0]
        if index == 0xffffffff or number not in play: continue
        q, (row, db) = bytearray(q), play[number]
        struct.pack_into('<f', q, 36, db + level)
        struct.pack_into('<I', q, 92, s['streams'].index(row))
        s['seqs'][i] = bytes(q)
    path = 'sound\\bgm\\battle\\wav\\bgm_stage_m%02d' % cfg.folder
    _, size, n, _, _, start, end, _, _ = stream(theme[0], path)
    if start == 0xffffffff: raise ValueError('%s does not loop' % theme[0])
    battle = os.path.join(paths.ROOT, 'dump', 'converted', cfg.name, 'bgm_m%02d.stqr' % cfg.folder)
    os.makedirs(os.path.dirname(battle), exist_ok=True)
    return snd_bgm.stqr_build(s), snd_bgm.build_battle_stqr(
        [(path, size, n, start, end, alloc.map_entry(cfg.name)['bgm_ids'][0], theme[1] + level)], log, battle, cfg.name)


# ------------------------------------------------------------------ the map's tables

# 3U items found on its maps -> GU's: the first four are the same item under GU's name, the others the item of the same
# kind, look and nearest rarity for one GU lacks
ITEMS = {'Killer Beetle': 'Shiny Beetle', 'Cactus Flower': 'Gloamgrass Root', 'Hrd Armor Sphere': 'Hard Armor Sphere',
         'Hvy Armor Sphere': 'Heavy Armor Sphere', 'Tru Armor Sphere': 'True Armor Sphere', 'Bughopper': 'Stinkhopper',
         'Airweed': 'Antidote Herb', 'Pelagicite Ore': 'Bealite Ore', 'Bathycite Ore': 'Fucium Ore',
         'Bone': 'Mystery Bone', 'Golden Bone': 'Auristone Piece'}


def gathering(cfg, gu_ipl, rep):
    """(GU's gathering points, {rank name: its item lists}) from 3U's"""
    ids, names = tour4u.gu_item_ids(RomFS(paths.GU_ROMFS)), items3u.text_3u('eng')['Item00']
    ips, lists = stage3u.gathering(cfg.m, cfg.areas, host_areas(cfg), cfg.shore)
    gu = {}
    for i in sorted({i for part in lists for row in part for rank in row for _, i in rank}):
        name = names[i].strip()
        gu[i] = ids[ITEMS.get(name, name)][0]
        if name in ITEMS: rep.setdefault('items', []).append('%s -> %s' % (name, ITEMS[name]))
    head = hm.ipl_sections(gu_ipl)[0]
    return ips, {rank: hm.ipl_build(head, [[[(chance, 1, gu[i]) for chance, i in row[k]] for row in part]
                                           for part in lists]) for k, rank in enumerate(('low', 'high', 'g'))}


def fish(cfg):
    """writes section FI3U of the map's data file: the fish of its fishing spots (module/fish3u.c)"""
    ids, names = tour4u.gu_item_ids(RomFS(paths.GU_ROMFS)), items3u.text_3u('eng')['Item00']
    rows = stage3u.fishing(cfg.m, cfg.areas)
    sec = portdata.Section('FI3U')
    sec.u32(len(rows))
    for area, bait, ranks, found in rows:
        sec.raw(struct.pack('<4B', cfg.folder, area, bait, ranks) + b''.join(
            struct.pack('<2BH', chance, 1, ids[names[i].strip()][0] if i else 0) for chance, i in found
        ).ljust(32, b'\xff'))
    portdata.write_section(cfg.name, sec)


def host_areas(cfg):
    """the host's number of areas"""
    with open(paths.GU_MAIN, 'rb') as f:
        f.seek(0x162bbe8 + cfg.stage)
        return f.read(1)[0]


# how far inside an exit's circle Capcom has a monster leave: its middle value on the two maps of 3U's in GU
INSIDE = 600


def points(info, links, ground):
    """GU's named points of an area for its monsters: where they leave to and come from each area of `links`, one to
    stand on. From the area's own exits and arrivals (build_everwood.point_pos: far = the exit, edge = the arrival).
    They walk all the way to the far point, so it is not the middle of the exit's circle (the Sandy Plains' area 4 has
    one 30000 behind its border) but INSIDE its border, on the ground, as Capcom's (GU m04, m06)"""
    _, exits, arrivals, _ = sis.parse(info)['sec']
    out = {r[17]: struct.unpack_from('<3f', r, 4) + struct.unpack_from('<f', r, 20) for r in exits}
    here = {r[17]: (struct.unpack_from('<3f', r, 4), struct.unpack_from('<H', r, 18)[0] * 360 // 65536)
            for r in arrivals}
    record = lambda pos, flags, var, angle, other, mask: struct.pack(
        '<3f4HfhBBI', *pos, flags, 0, 0, var, 500.0, (angle + 180) % 360 - 180, other, 0, mask)
    floors, recs = stagenav.sbc_tris(ground), []
    for b in links:
        (*middle, r), (edge, angle) = out[b], here[b]
        part = 1 - (r - min(INSIDE, r)) / math.dist(middle[::2], edge[::2])
        x, z = (edge[i] + (middle[i] - edge[i]) * part for i in (0, 2))
        heights = [y for y in (stagenav._height(*t, x, z) for t in floors) if y is not None]
        far = x, min(heights, key=lambda y: abs(y - edge[1]), default=edge[1]), z
        recs += [record(far, 1, 0, angle, b, 0xffffffff), record(edge, 1, 2, angle, b, 0xffffffff),
                 record(edge, 2, 0, angle + 180, b, 0xffffffff), record(far, 2, 2, angle + 180, b, 0xffffffff)]
    middle = [sum(p[i] for p, _ in here.values()) / len(here) for i in range(3)]
    stand, angle = min(here.values(), key=lambda p: math.dist(p[0], middle))
    recs.append(record(stand, 0x34, 2, angle, 0, 0xffffffff))
    return hm.PP_HEAD + struct.pack('<I', len(recs)) + b''.join(recs)


def build_map_com(cfg, rep):
    """entries of the map's table arc: the host's, its geometry, points and lists replaced by 3U's"""
    g, r = cfg.g, rep.setdefault('map_com', {})
    _, ents = arcpack.read(hm.gu_file('loc/arc/stage/map_com/%s.arc' % g))
    host = {(p, t): d for p, t, d in ents}
    table = 'stage\\%sd\\%sd' % (g, g)
    info = stage3u.sis_files(cfg.m, cfg.areas, cfg.water, cfg.moved)
    ips, ipl = gathering(cfg, host[table + '_low', hm.T_IPL], r)
    links = {a: sorted({x[17] for x in sis.parse(d)['sec'][1]} & {x[17] for x in sis.parse(d)['sec'][2]} - {0})
             for a, d in info.items()}
    # the camera's own floor, which 3U does not have: Capcom put this plane under the areas it converted, at y -2000
    under = {p: d for p, t, d in arcpack.read(hm.gu_file('loc/arc/stage/map_com/m04.arc'))[1]
             if t == T_SBC}['stage\\m04d\\m04a00d\\collision\\m04a00d-a-cam']
    ground, out = {}, []

    for p, t, d in ents:
        name = p.split('\\')[-1]
        m = re.match(r'%sa(\d\d)' % g, name)
        k = int(m.group(1)) if m else None
        if k is not None and k not in cfg.files: pass           # a closed area keeps the host's files
        elif t == T_SBC and name.endswith('-cam'): d = under
        elif t == T_SBC:
            d = collision(cfg, k, name.split('-a-')[1])
            if name.endswith('-g00'): ground[k] = d
        elif t == T_SIS: d = info[k]
        elif t == hm.T_IPS: d = ips
        elif t == hm.T_IPL and '_clct' in name: continue        # only GU's delivery quests ask for them (0x3A8CCC)
        elif t == hm.T_IPL: d = ipl[name.split('_')[1]]
        elif t == hm.T_KOD: d = build_kod(cfg, d)
        elif t == hm.T_PEL and name == g + '_000': d = dust_list(cfg, d)
        elif t == hm.T_PEL and name == g + '_100': d = sun_list(cfg, d, r)
        elif t == hm.T_PP: d = points(info[k], links[k], collision(cfg, k, 'g00')) if links[k] else host[
            'stage\\_point_pos\\map%02d\\%sa00' % (cfg.stage, g), t]
        elif t == hm.T_WP: d = host['stage\\_way_point\\map%02d\\%sa00' % (cfg.stage, g), t]
        elif t == hm.T_PATROL: d, r['patrols_removed'] = hm.empty_xfs_array(d)
        elif t == T_GEYSERS: d = d[:4] + bytes(4)               # none in 3U; GU 0x50362C accepts a count of 0
        elif t in (hm.T_CAMX, T_REL, T_AREA_INFO): continue
        out.append((p, t, d))
    form = [d for p, t, d in ents if t == T_REL][0]
    for a, d in sorted(ground.items()):
        if len([f for f in s4.collision_floors(d) if f]) < 2: continue
        d, r.setdefault('floors', {})[a] = s4.relation_for(d, form)
        out.append(('relation\\%s\\%sa%02d' % (g, g, a), T_REL, d))
    rockets = {a: s4.rocket_spot(d, info[a]) or s4.rocket_spot(d, info[a], up=100) for a, d in ground.items()}
    if not all(rockets.values()): raise ValueError('no place for the supply rocket: %s' % rockets)
    out += [(p, t, d) for p, t, d in routes3u.map_files(RomFS(paths.GU_ROMFS), cfg.name, r.setdefault('routes', []))]
    check_moves(cfg, out)
    return [(p, t, whole_map(cfg, s4.rocket_spots(d, rockets)) if t == s4.T_WMAP else d) for p, t, d in out]


def check_moves(cfg, ents):
    """stops at a move from area to area that a visitor's 3U data have and GU could not make here: neither the named
    points its kind of move needs, nor 3U's own way (tools/routes3u.py ways)"""
    rom, links, own = RomFS(paths.GU_ROMFS), {}, routes3u.ways(cfg.name)[0]
    named = routes_native._points(rom, cfg.stage, ents)
    for a, b in paths.package_toml(cfg.name)['stage']['links']:
        links.setdefault(a, set()).add(b)
        links.setdefault(b, set()).add(a)
    for gu, (em, _, _, source) in routes3u.map_monsters(cfg.name).items():
        mine = [w for w in own if w[0] == int(gu[2:5]) | int(gu[6:8]) << 8]
        for f, row in routes3u.emd_stage(em, cfg.m)['dist'].items():
            for a, b in [(cfg.areas[f], cfg.areas[g]) for g, n in enumerate(row)
                         if n == 1 and {f, g} <= set(cfg.areas)]:
                kinds = routes_native.move_types(rom, cfg.stage, source, a, b, links)
                group = routes_hm.gu_move(source)[1]
                if not all(routes_native.need(t, named, a, b, group) for t in kinds) and not routes_native.covered(
                        mine, a, b, kinds):
                    raise ValueError('%s has no way from area %d to %d (GU move types %s)' % (gu, a, b, kinds))


def whole_map(cfg, d):
    """GU's area records with 3U's place of each area on the whole map (C: Misty Peaks' ten are equal) and its heat"""
    b, places, heat = bytearray(d), stage3u.whole_map(cfg.m)[1], stage3u.temperatures(cfg.m)
    for f, a in cfg.areas.items():
        struct.pack_into('<2iHB', b, 8 + 20 * a, *map(round, places[f]), 10000, heat[f])
    return bytes(b)


# ------------------------------------------------------------------ all of it

def build(cfg, out):
    """builds the map into the RomFS folder out. cfg: name (its package), m (3U's map), areas {3U's file area: GU's},
    water {file area: its height where one fishes}, slots (breakables), shore {file area with deep water: more of 3U's
    wall words that close it, stage3u.close_water}, moved (its ways that are closed or arrive elsewhere,
    stage3u.sis_files)"""
    setup(cfg)
    s4.VCOL_3U = True
    rep, folder = {}, 'm%02d' % cfg.folder

    def write(path, ents):
        path = os.path.join(out, 'nativeNX', path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f: f.write(arcpack.build(ents))
        print('built %s: %d entries' % (os.path.relpath(path, out), len(ents)), flush=True)

    for k in sorted(cfg.files):
        write('arc/stage/%sd/a%02d.arc' % (folder, k), build_area(cfg, k, rep))
    streams, battle = build_streams(cfg, out, rep)
    write('arc/stage/%sd/%sd.arc' % (folder, folder),
          build_stage_arc(cfg, streams, rep) + [(alloc.battle_stqr_path(cfg.folder), T_STQR, battle)])
    write('loc/arc/stage/map_com/%s.arc' % folder, build_map_com(cfg, rep))
    fish(cfg)
    path = os.path.join(paths.ROOT, 'dump', 'converted', cfg.name, 'report.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(rep, f, indent=1, default=str)
    print('report:', os.path.relpath(path, paths.ROOT))
