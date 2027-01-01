"""build_em094_arc.py : build Qurupeco's or Crimson Qurupeco's arc.

  build_em094_arc.py qurupeco|crimson_qurupeco

3U em003 -> em094_00 and em051 -> em094_01. The model comes from the 3DS's arc (the Wii U has the same mesh, bones and
materials), textures from the Wii U's (1024x1024, twice the 3DS's and GU's own size).
Writes the package's romfs/nativeNX/arc/enemy/<gu>.arc, tools/<gu>_manifest.json (what every file is) and the sections
FILE (his file IDs and the 51 files the game loads a monster by) and AATO (his scripts for the parts of an area move).
"""
import json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
import paths                                        # noqa: E402
sys.path.insert(0, paths.GU_PY)
sys.path.insert(0, os.path.join(ROOT, 'monsters', '4u', 'dalamadur', 'tools'))
sys.path.insert(0, HERE)
import ai4u, alloc, arcdiff, arcpack, efl3u2gu, efl4u2gu, emc, emdata3u, emdata4u, lmt, mod4u2gu   # noqa: E402
import mod as modlib, mrl_build, portdata, quest3u, routes3u, snd3u2gu, tex, tour4u, xfs    # noqa: E402
from snd4u2gu import TG                             # noqa: E402
import ai_em094, build_dalamadur_arc as DA, hagi_em094, mount_em094   # noqa: E402  (DA: GU's file and monster tables)

T = efl4u2gu.T
MONSTERS = {'qurupeco': ('em003', 'em094_00'), 'crimson_qurupeco': ('em051', 'em094_01')}
DONOR = 'em008_00'              # Yian Kut-Ku: the files 3U has no form of (camera, dt files, area files) start as his
# His materials' templates: GU materials that Capcom made of 3U ones with the same settings. Body and fan: Rathian's
# body (3U: specular mask 2, colour 1, reflection 3, as all four of his lit ones). The tail's scales: Rathian's wing (3U
# 'XfBAN__E0', alpha-tested). Eye: Volvidon's (same name, same constant 2.0). The pattern on the fan: Lagiacrus's glow
# (3U BSAddAlpha, RSMeshBias10, constant 1.0). The red throat is a second mesh over the pale one that 3U fades in while
# he sings (0x69d584: BSBlendAlpha, alpha by motion): Khezu's blended material.
mrl_build.TEMPLATES.update({
    '3u_wing': ('/nativeNX/arc/enemy/em001_00.arc', 'enemy\\em001\\em001_00\\mod\\em001_00', 0),
    '3u_eye': ('/nativeNX/arc/enemy/em062_00.arc', 'enemy\\em062\\em062_00\\mod\\em062_00', 1),
    '3u_ray': ('/nativeNX/arc/enemy/em046_00.arc', 'enemy\\em046\\em046_00\\mod\\em046_00', 2),
    '3u_throat': ('/nativeNX/arc/enemy/em003_00.arc', 'enemy\\em003\\em003_00\\mod\\em003_00', 1)})
MATERIALS = {'XfB__m00_eye': '3u_eye', 'XfB_N__E_m00_body': 'solid_nm', 'XfB_N__E_m02_bust': '3u_throat',
             'XfB_N__E_m03_tail_red': 'solid_nm', 'XfB__m04_tail_moyou': '3u_ray', 'XfBAN__E0__m00__tail': '3u_wing'}
# His four lit materials: the shine of Rathian's body, so that the two that lie on it in the same plane match it, and
# his colours at 0.8. GU's light on a monster is 1.8, 3U's about 1, and Capcom turns the brightest of its 3U monsters
# down with this constant: Lagombi 0.8, Barioth 0.8 and 0.9, Lagiacrus 0.85. In full light the skins of these three
# reflect 0.23..0.24 of white, both Qurupecos 0.24 with 0.8 and 0.30 without, more than all of GU's but Kirin and
# Blangonga (C)
LIT = {('$Globals', 'fSpecularColor'): (0.4, 0.4, 0.4), ('$Globals', 'fShininess'): (16.0,),
       ('CBMaterial', 'fReflectiveColor'): (0.2, 0.2, 0.2), ('CBMaterial', 'fDiffuseColor'): (0.8, 0.8, 0.8)}
T_ESQ, T_PTS = 0x525BBF16, 0x4541367C
DUST_OF = 'em008_00'            # Yian Kut-Ku, GU's bird wyvern of about his size: the ground dust is his
ROAR_OF = 'em007_00'            # Diablos: a roar's blur on the head's joint, as his
FISH_LIKE = 'em083_00', 'effect\\cm\\cm200_014'       # GU's own thing held in a monster's mouth
PEL = 'effect\\pel\\em\\%s%s'
STEP_SCALE = 0.8                # both Qurupeco's in 3U (0x1635a8)
THROAT_BIAS = 6     # Qurupeco's in 3U (RSMeshBias6); Crimson's has none there, the same mesh in the same place
# Crimson's roar in GU's way (efl4u2gu.ROAR_4U): the blur runs from 3U's burst to its last ring. GU's Diablos and
# Agnaktor have it at 1.8 and 1.9 for rings of 1.1 and 1.3 in 3U; his are 0.7
ROAR_BURST, ROAR_RING, ROAR_SCALE = (36, 0x81), (36, 0x82), 1.1
# what a song shows: its notes' colour (3U 0xb0b380, the last of each ramp) and, on a monster, the colours of the three
# parts of its mark, by kind (0xb0a790: element masks 1, 2, 4)
NOTES = (0x00FF66, 0xFF6633, 0xFF0000, 0xFFCC33, 0x8CDCFF, 0x8CDCFF)
MARKS = {0: (0x64D664, 0x5FFFBF, 0x5FFFBF), 3: (0x3F9FFF, 0x5F9FFF, 0x5F9FFF), 5: (0xFFEB96, 0xFFC882, 0xFFC882)}
MARK, LIGHT, FISH = ('effect\\efl\\qe\\qe000\\qe000_102', 'effect\\efl\\qe\\qe000\\qe000_151',
                     'effect\\efl\\qe\\qe000\\qe000_fish')
FISH_MODEL = 'effect\\mod\\qe\\qe000\\qe000_015'
PTS = 'sound\\pts\\em\\%su'
HIDDEN = (2, 3, 5, 7, 9)        # mesh groups that do not show at first: broken beak, eyelids, red throat, broken flints
# his 8 parts to a Kinsect (new in 4U): Yian Kut-Ku's extracts, whose parts are the same (body, wings, legs, throat,
# head, tail), and the blastblight row GU gives the monsters it has from 3U (Lagiacrus, Royal Ludroth, Agnaktor,
# Duramboros, Arzuros, Volvidon)
EXTRACTS, BLAST = (2, 3, 3, 2, 2, 1, 1, 4), (70, 0, 0, 0, 30, 500, 100)
# where a hit from a jump builds no mount up, by joint: his shins, feet and the end of his tail, as on GU's bird wyverns
NOT_MOUNTED = {16, 18, 21, 23, 143}
# what he shoots: 3U's shell records {class, number}, in the order of module/em094_shell.c
SHELLS = [(5, 7), (5, 0x23), (1, 0xE), (10, 0), (10, 1), (3, 7), (3, 2)]
STRONG = 0x5E                   # module/em094.h QP_STRONG
# the sounds 3U's class gives the effects of his motions (0x69c410), by file: a request of his own bank (1, 0), or of
# the quest's shared one (0, 0): GU's ef_water_boss, ef_water_s2, ef_water_s and ef_yougan for 3U's common 0x18
# (ef_water_l3), 0x10d (ef_water_em_s2), 0x16 (ef_water_s) and 0x104 (com_yougan)
SOUNDS = {0x15: (1, 0, 0x19), 0x12: (0, 0, 167), 0x13: (0, 0, 223), 0x16: (0, 0, 223), 0x14: (0, 0, 225),
          0x27: (0, 0, 311)}
SLEEP = {1: 10, 2: 9, 3: 10, 5: 3, 12: 9}           # 3U map -> the area he sleeps in, the one he eats in (his g0 s4)
EAT = {1: 12, 2: 9, 3: 3, 5: 3, 12: 7}
AREA_FILES = {40: 'area_link', 41: 'area_eat', 42: 'map_info', 43: 'area_select', 44: 'area_patrol'}
# his first walk to the opening of a cave, where he may not take off (3U g1 s77, s78): GU's engine takes him there
GU_WALKS = {(2, 0): 'the walk to the opening of a cave', (7, 3): 'the turn at its end'}


def sources(arc):
    """{(path, type): data} of one of 3U's arcs, 3DS and Wii U"""
    out = []
    for root in (os.path.join(paths.DUMP_3DS, 'romfs'),
                 os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe')):
        with open(os.path.join(root, 'arc', arc + '.arc'), 'rb') as f:
            out.append({(p, t): d for p, t, d in arcpack.read(f.read())[1]})
    return out


def textures(em, wiiu):
    """{suffix: TEX} from the Wii U's colour map and normal map. _BM: its blocks as they are; the tail's scales are cut
    out by its alpha. _BM_op: alpha 255 for the opaque materials (GU draws their alpha-0 texels black, and the fan's lie
    under the scales'). _BM+A: the specular mask, the normal map's alpha (3U mask type 2). _NM_MIRROR: green inverted,
    as in GU's own Rathalos, Duramboros, Lagombi, Volvidon and Lagiacrus (against the Wii U's: red r +0.65..+0.95,
    green -0.69..-0.96)."""
    bm, nm = (wiiu[('enemy\\%s\\mod\\%s%s' % (em, em, x), T['TEX'])] for x in ('_BM', '_NM_MIRROR'))
    solid, normal = tex.decode(bm).copy(), tex.decode(nm).copy()
    mask = normal[..., [3, 3, 3, 3]]
    solid[..., 3] = mask[..., 3] = 255
    normal[..., 1] = 255 - normal[..., 1]
    return {'_BM': tex.wiiu_to_gu(bm), '_BM_op': tex.encode_gu(solid, 'bc3'), '_BM+A': tex.encode_gu(mask, 'bc3'),
            '_NM_MIRROR': tex.encode_gu(normal, 'bc5')}


def model(em, gu, rom, n3ds, wiiu):
    """the arc entries [(path, type, data)] of the model: textures, MRL, MOD"""
    dst = 'enemy\\%s\\%s\\mod\\%s' % (gu[:5], gu, gu)
    mod3 = n3ds[('enemy\\%s\\mod\\%s' % (em, em), T['MOD'])]
    texs = textures(em, wiiu)
    at = {x: i + 1 for i, x in enumerate(texs)}
    mats = []
    for name in modlib.parse(mod3)['material_names']:
        key = MATERIALS[name]
        slots = {'tAlbedoMap': at['_BM_op' if key == 'solid_nm' else '_BM'], 'tSpecularMap': at['_BM+A'],
                 'tNormalMap': at['_NM_MIRROR']}
        extra = {'mtype': int(re.search(r'_m(\d\d)_', name).group(1))}
        if key == '3u_throat': extra['bias'] = THROAT_BIAS
        if key == '3u_wing': extra['alpha_ref'] = 0x80      # 3U's (word 7)
        mats.append((name, key, slots, ['RSMeshBias%d' % THROAT_BIAS] if key == '3u_throat' else [],
                     {} if key in ('3u_eye', '3u_ray') else LIT, extra))
    paths_ = [dst + x for x in texs]
    return [(p, T['TEX'], t) for p, t in zip(paths_, texs.values())] + [
        (dst, T['MRL'], mrl_build.build(rom, mats, paths_)), (dst, T['MOD'], mod4u2gu.convert(mod3))]


def motions(em, gu, wiiu, mod_, donor):
    """{motion list: (path, type, data)}: 3U's lists 000, 100 and 200 as 0, 1 and 2, and what he does with a hunter on
    his back, new in GU, as 3; donor: Yian Kut-Ku's files"""
    own = {b: lmt.from_wiiu(wiiu[('enemy\\%s\\mot\\mot_%s_%d00' % (em, em, b), T['LMT'])]) for b in range(3)}
    own[mount_em094.LIST] = mount_em094.motion_list(donor[0], donor[4 + mount_em094.LIST], mod_, own)
    return {b: ('enemy\\%s\\%s\\mot\\%s_%d' % (gu[:5], gu, gu, b), T['LMT'], d) for b, d in own.items()}


def named(d):
    return [x.decode() for x in re.findall(rb'effect\\[\w\\]+', d)]


def gu_files(rom, gu, names):
    """{(path, type): data}: GU's effects `names` and every file they name, from the arc of monster `gu`"""
    ents, out = {}, {}
    for p, t, d in arcpack.read(rom.read('/nativeNX/arc/enemy/%s.arc' % gu))[1]: ents.setdefault(p, []).append((t, d))

    def add(p):
        for t, d in ents.pop(p, ()):
            out[(p, t)] = d
            for x in named(d): add(x)
    for p in names: add(p)
    return out


def gu_effect(p, t, d, n3ds):
    """{(path, type): GU's data} of one of the Wii U's effect files; a model is the 3DS's, with its materials"""
    if t == T['TEX']: return {(p, t): tex.wiiu_to_gu(d)}
    if t == T['EAN']: return {(p, t): efl3u2gu.ean(d)}
    if t == T['EFL']: return {(p, t): efl3u2gu.efl(d)}
    assert t == T['MOD'], (p, hex(t))
    keep = None
    if p == FISH_MODEL: keep = {i for i, x in enumerate(modlib.parse(n3ds[(p, t)])['mesh_list']) if x['group'] == 0}
    mod_, mrl_, _ = efl4u2gu.convert_model(p, n3ds[(p, t)], n3ds[(p, T['MRL'])], keep=keep)
    return {(p, T['MRL']): mrl_, (p, t): mod_}


def common_effects():
    """{(path, type): data} of what his class takes from 3U's common effects: the mark of a song, the light of his flash
    and the fish he eats, a model that 3U hangs in his beak (unit 0x1dcc30 kind 6, its mesh group 0)"""
    n3ds, wiiu = sources('eft/qe')
    out, todo = {}, [MARK, LIGHT, FISH_MODEL]
    for p in todo:
        for t in (T['EFL'], T['EAN'], T['TEX'], T['MOD']):
            if (p, t) not in wiiu: continue
            new = gu_effect(p, t, wiiu[(p, t)], n3ds)
            out.update(new)
            todo += [x for d in new.values() for x in named(d) if x not in todo]
    return out


def post(path, rid, tail, joint=-1, pos=(0.0,) * 3, rot=(0.0,) * 3, scl=1.0, mask=0xFFFFFFFF, colour=None):
    """a PEL record for an effect that code starts; colour: what its units are multiplied by"""
    t = bytearray(0x34) + tail
    struct.pack_into('<I', t, 0x48, mask)
    if colour is not None:
        t[efl4u2gu.PEL_COLOUR_RGBA:efl4u2gu.PEL_COLOUR_RGBA + 4] = struct.pack('>I', colour << 8 | 0xFF)
        t[efl4u2gu.PEL_COLOUR_ON], t[efl4u2gu.PEL_COLOUR_MODE] = 1, efl4u2gu.PEL_COLOUR_MUL
    return efl4u2gu.pel_record(path, dict(id=rid, joint=joint, pos=pos, rot=rot, scl=(scl,) * 3, gu=bytes(t)))


def posts(em, coded, rom):
    """the PEL list-2 records: module/em094.h's QP_* ids, then those GU's engine asks every monster for: the breath of
    rage (1120, 1121) and the break of a part (1000 + 5 * part + breaks - 1), both as Yian Kut-Ku has them"""
    own = 'effect\\efl\\em\\%s\\%s_%%03x' % (em, em)
    world, on = efl4u2gu.PEL_TAIL_WORLD, efl4u2gu.PEL_TAIL_PREV
    crimson = em == 'em051'
    out = [post(own % f, 5000 + f, world) for f in (0, 1, 5, 7, 8) + (0x25,) * crimson]
    out.append(post(own % 3, 5003, on))
    for f in (7, 0x11, 0x12) + (0x21, 0x22, 0x26, 0x27) * crimson:
        r, = coded[(3, 0x21 if f in (0x22, 0x26) else f)]           # one record, whose file the ground chooses
        tail = efl3u2gu.placed_as_3u(r)
        if f in (0x11, 0x21): tail = efl3u2gu.ground_palette(tail)
        out.append(post(own % f, 5100 + f, tail, r['joint'], r['pos'], r['rot'], r['scl'][0]))
    r, = coded[(3, 0x10)]
    out += [post(own % 0x10, 5200 + i, efl3u2gu.placed_as_3u(r), r['joint'], r['pos'], colour=c)
            for i, c in enumerate(NOTES)]
    out += [post(MARK, 5300 + 4 * kind + i, on, 2, mask=1 << i, colour=c)
            for kind, colours in MARKS.items() for i, c in enumerate(colours)]
    out.append(post(MARK, 5308, on, 2, mask=0x10))
    out.append(post(LIGHT, 5222, world, mask=2))
    out.append(post(FISH, 5220, on, 4, (0.0, -20.0, 20.0), (-45.0, 180.0, 90.0), 1.8))
    pel = {p: d for p, t, d in arcpack.read(rom.read('/nativeNX/arc/enemy/%s.arc' % DUST_OF))[1] if t == T['PEL']}
    n, body = efl4u2gu.pel_lists(pel['effect\\pel\\em\\%su' % DUST_OF])[2]
    theirs = {struct.unpack_from('<H', r, 0x30)[0]: (p, r[0x34:]) for p, _, r in arcdiff.pel_records(body, n)}
    for rid, like, joint, pos, scl in ((1120, 1120, 3, (0.0, 30.0, 160.0), 0.8),
                                       (1121, 1120, 3, (0.0, 30.0, 160.0), 0.56),
                                       (1005, 1031, 60, (60.0, -10.0, 30.0), 1.0),
                                       (1010, 1031, 70, (-60.0, -10.0, 30.0), 1.0),
                                       (1032, 1031, 3, (0.0, 20.0, 80.0), 0.8)):
        path, tail = theirs[like]
        out.append(post(path, rid, tail, joint, pos, scl=scl, mask=struct.unpack_from('<I', tail, 0x48 - 0x34)[0]))
    return out


def pel_c(rom):
    """Yian Kut-Ku's records of GU's common effects (ailments, exhaustion), the drool (1104) in his own beak: where 3U
    hangs it when he appears (0x69bfd4)"""
    d = {p: d for p, t, d in arcpack.read(rom.read('/nativeNX/arc/enemy/%s.arc' % DUST_OF))[1] if t == T['PEL']}[
        PEL % (DUST_OF, 'c')]
    out = b'PEL\0' + struct.pack('<I', 15)
    for n, body in efl4u2gu.pel_lists(d):
        records = [x for x in arcdiff.pel_records(body, n) if x[0].startswith('effect\\cm\\')]
        out += struct.pack('<I', len(records))
        for p, two, r in records:
            r = bytearray(r)
            if struct.unpack_from('<H', r, 0x30)[0] == 1104:
                struct.pack_into('<3f', r, 0, 0.0, -70.0, 50.0)
                struct.pack_into('<3f', r, 0x10, 40.0, 0.0, 0.0)
                struct.pack_into('<H', r, 0x32, 4)
            out += bytes([len(p)]) + p.encode() + two + r
    return out


def effect_sounds(rom, pel):
    """GU's list of the sounds its effects make: Yian Kut-Ku's of the shared monster bank (a part that breaks, ailments)
    and SOUNDS on the records of his PEL. Motion records come first, then those of code, each by their number."""
    d = {p: d for p, _, d in arcpack.read(rom.read('/nativeNX/arc/enemy/%s.arc' % DUST_OF))[1]}[PTS % DUST_OF]
    root = xfs.parse(d)
    shared = [o for o in root['mData']['mpArray'] if o['mSrqrIndexInParent'] == 1]
    out = {(o['mEffectType'], o['mUniqueID']): o for o in shared}
    for kind, (n, body) in enumerate(efl4u2gu.pel_lists(pel)):
        for path, _, r in arcdiff.pel_records(body, n):
            sound = path.startswith('effect\\efl\\em\\') and SOUNDS.get(int(path[-3:], 16))
            if not sound: continue
            rid = struct.unpack_from('<H', r, 0x30)[0]
            out[(kind, rid)] = dict(shared[0], mEffectType=kind, mUniqueID=rid, mSrqrParentSubclassType=sound[0],
                                    mSrqrIndexInParent=sound[1], mReqNo=sound[2], mSeCallType=sound[0])
    root['mData']['mpArray'] = [out[k] for k in sorted(out)]
    root['mFirstUniqueTypeIndex'] = sum(kind == 1 for kind, _ in out)
    return xfs.build(d, root)


def effects(em, gu, rom, n3ds, wiiu, lists):
    """{(path, type): data} of the effects and their records (PEL, PSL). His own are 3U's files under 3U's names, ground
    dust is GU's."""
    files, grounded = common_effects(), set()
    for (p, t), d in wiiu.items():
        if not p.startswith('effect\\') or t in (T_ESQ, T['MRL']): continue
        files.update(gu_effect(p, t, d, n3ds))
        tinted = t == T['EFL'] and efl3u2gu.ground_colour(files[(p, t)])
        if tinted:
            grounded.add(p)
            files[(p, t)] = tinted
    sequence, feet = efl3u2gu.esq(wiiu[('effect\\esq\\em\\' + em, T_ESQ)])
    for motion, steps in (feet | mount_em094.DUST).items():
        sequence.setdefault(motion, []).extend(
            dict(frame=f, ground=0, group=36, file=efl3u2gu.FEET[kind], joint=j, mode=1, part=0, flags=3, code=0,
                 pos=(0.0,) * 3, rot=(0.0,) * 3, scl=(STEP_SCALE,) * 3) for f, j, kind in steps)
    for steps in sequence.values():         # his roar's burst and rings, one GU effect
        rings = [r for r in steps if (r['group'], r['file']) in (ROAR_BURST, ROAR_RING)]
        for r in rings: steps.remove(r)
        if rings: steps.append(dict(rings[0], last=max(r['frame'] for r in rings), scl=(1.0,) * 3))
    dust, coded = efl3u2gu.dust(DUST_OF, STEP_SCALE), {}
    air = next(iter(efl4u2gu.gu_roar(ROAR_OF)[0].values()))

    def gu_of(r):
        if 'last' in r: return efl4u2gu.ROAR_AIR, (ROAR_SCALE,) * 3, air[0x34:]
        if r['group'] == 36 and not r['code']:
            if r['ground']: return None         # GU has one record for every ground
            path, scale, tail = dust[r['file']]
            return path, [scale * s for s in r['scl']], efl3u2gu.placed_as_3u(r, tail)
        # 004's place is his class's because 3U scales it by his size (0x69ccd8), which GU's model matrix does
        if r['group'] != 3 or r['code'] and r['file'] != 4 or r['ground'] is not None:
            coded.setdefault((r['group'], r['file']), []).append(r)
            return None
        path = 'effect\\efl\\em\\%s\\%s_%03x' % (em, em, r['file'])
        assert path not in grounded, path
        return path, r['scl'], efl3u2gu.placed_as_3u(r)

    frames = {b: [struct.unpack_from('<i', d, o + 8)[0] if o else 0 for o in lmt.anims(d)]
              for b, (_, _, d) in lists.items()}
    tracks, records = efl3u2gu.motion_effects(sequence, frames, gu_of)
    fish = bytearray(gu_files(rom, FISH_LIKE[0], [FISH_LIKE[1]])[(FISH_LIKE[1], T['EFL'])])
    at = fish.index(b'effect\\')
    fish[at:at + 64] = FISH_MODEL.encode().ljust(64, b'\0')
    files[(FISH, T['EFL'])] = bytes(fish)
    code = posts(em, coded, rom)
    files[(PEL % (gu, 'u'), T['PEL'])] = b'PEL\0' + struct.pack('<3I', 15, 0, len(records)) + b''.join(records) + \
        struct.pack('<I', len(code)) + b''.join(code)
    files[(PEL % (gu, 'c'), T['PEL'])] = pel_c(rom)
    files[(PTS % gu, T_PTS)] = effect_sounds(rom, files[(PEL % (gu, 'u'), T['PEL'])])
    for b, d in tracks.items(): files[('effect\\psl\\enemy\\%s\\%s\\mot\\%s_%d' % (gu[:5], gu, gu, b), T['PSL'])] = d
    theirs = {x.decode() for (_, t), d in files.items() if t == T['PEL'] for x in re.findall(rb'effect\\cm\\\w+', d)}
    roar = {efl4u2gu.ROAR_AIR} & theirs
    for names, arc in ((roar, ROAR_OF), (theirs - roar, DUST_OF)): files.update(gu_files(rom, arc, sorted(names)))
    missing = {x for (_, t), d in files.items() if t in (T['PEL'], T['EFL'], T['MRL']) for x in named(d)} - {
        p for p, _ in files}
    if missing: raise ValueError('%s: no file for the effects or textures %s' % (gu, sorted(missing)))
    return files, len(records), len(code)


def mesh_states(donor, mod_):
    """GU's list of mesh states: 0 all he shows when he appears, 1 and 2 his eyes shut and open (em094.c spawn_setup).
    Group 100, his shadow, is on as on GU's own monsters."""
    groups = sorted({x['group'] for x in modlib.parse(mod_)['mesh_list']})
    data, count = emdata4u.xfs_states([[(g, g not in HIDDEN) for g in groups], [(3, True)], [(3, False)]])
    head = bytearray(donor[:emdata4u.parse_xfs_states(donor)[0]])
    struct.pack_into('<I', head, 8, count)
    return bytes(head) + data


def shells(gu, rom):
    """his shell family. The spit takes 30 off a hunter's resistances and its splash 10: GU's hit code knows the second
    state only (low status bit 15), so the spit's two records say which they are by its power."""
    out = emdata3u.shell_family(rom, gu, SHELLS)
    i, = (i for i, (_, t, _) in enumerate(out) if t == emdata3u.T_HDS)
    hds = bytearray(out[i][2])
    for o in (16, 16 + 56):
        struct.pack_into('<I', hds, o + 0x10, struct.unpack_from('<I', hds, o + 0x10)[0] | 0x8000)
        hds[o + 0x18] = STRONG
    out[i] = out[i][:2] + (bytes(hds),)
    return out


def numbers(em, donor):
    """{manifest field: data} of his hits, hit volumes, health, reactions and parts; donor: Yian Kut-Ku's"""
    n = int(em[2:])
    src = emdata3u.load(n)
    attack, sizes = mount_em094.hits(emdata3u.attackdata(src['em_hitdata00'][1]),
                                     emdata3u.hitsize(src['em_hitsize00'][1]), donor[26], donor[28])
    mount = {0xC8: mount_em094.windows}
    return {26: attack, 28: sizes,
            30: emdata3u.bodydata(src['em_body00'][1], NOT_MOUNTED), 31: emdata3u.bodydata(src['em_cambody00'][1]),
            32: emdata3u.base(n, donor[32], 0x66, (0x5E, 0x15E), 160.0, 200.0),
            33: emdata3u.tune(n, donor[33], EXTRACTS, BLAST, mount), 34: emdata3u.parts(n, donor[34], {1: 1, 2: 2}, 1)}


# the monsters of his quests he can call, large and small, by 3U em (notes/quests.md): he cries with their voices
CALLED = {'em003': ((1, 7, 12, 41, 42, 59, 62, 64, 71), (10, 11, 17, 22, 29, 31, 76)),
          'em051': ((7, 46, 62, 72), (17, 21, 29, 31, 76))}


def voice_arc(em):
    """the sound arc 3U plays monster em from (C, 0x2cf428: rows em, base, 1 = the base's own | 2 = in its folder)"""
    m, folder, p = quest3u.code(), em, 0xB02F08 - quest3u.BASE
    while (row := struct.unpack_from('<3i', m, p))[0] >= 0:
        if row[0] == em and row[2]: folder, em = row[1], row[1] if row[2] == 1 else em
        p += 12
    return os.path.join(paths.DUMP_WIIU, 'base/content/nativeCafe/arc/sound/se/em/em%03d/snd_em%03d.arc' % (folder, em))


def voice_calls(recs, em, rom):
    """(his sound call, the requests it borrows: {number: (sound arc, 3U request)}). In 3U the command 0x161 plays from
    the bank of the monster he calls (0x8580e0). In GU that monster is not loaded yet, so his own bank gets its waves,
    and each 0x161 a line per monster; em094_song.c qp_sound_cond knows whom he calls. 3U's conditions: 8 a small one,
    10 and 11 a large one in a long and a normal song, 9 a large one without a voice (one that is not in CALLED)"""
    ems, names, lent, out = tour4u.gu_ems(rom), quest3u.monster_names(), {}, []
    large = [(quest3u.GU_EM.get(k) or alloc.monster(quest3u.PORTS[k])['em_id'], voice_arc(k)) for k in CALLED[em][0]]
    small = [(ems.get(names[k]) or alloc.monster(names[k].lower())['em_id'], voice_arc(k)) for k in CALLED[em][1]]
    number = {}
    for motion, w6, frames in recs:
        new = {}
        for frame, cmds in frames.items():
            todo, done = list(cmds), new.setdefault(frame, [])
            while todo:
                cid, a = snd3u2gu.arguments(todo[0])
                if cid == 0x140 and a[0] in (8, 10, 11) and snd3u2gu.arguments(todo[1])[0] == 0x161:
                    request, joint = snd3u2gu.arguments(todo[1])[1][:2]
                    for gu_id, arc in small if a[0] == 8 else large:
                        n = number.setdefault((arc, request), 600 + len(number))
                        lent[n] = arc, request
                        done += [snd3u2gu.when({10: 1, 11: 2, 8: 3}[a[0]] << 16 | gu_id, 1, 2), snd3u2gu.play(n, joint)]
                    todo = todo[3 if a[0] == 10 else 2:]        # 10 is followed by an "else", command 1
                elif cid == 0x140 and a[0] == 9:
                    done += [snd3u2gu.when(4 << 16 | g, 0, len(large) - i + 1) for i, (g, _) in enumerate(large)]
                    todo = todo[1:]
                else: done.append(todo.pop(0))
        out.append((motion, w6, new))
    return out, lent


def sound(em, gu, wiiu, rom, donor, log):
    """the arc entries of the sounds. Crimson's own bank holds all of Qurupeco's he uses. donor: Yian Kut-Ku's files"""
    call, lent = voice_calls(snd3u2gu.call_parse(wiiu[('sound\\call\\em\\em003', snd3u2gu.T3['CALL'])]), em, rom)
    return snd3u2gu.monster_entries(dict(
        name=em, snd=os.path.join(paths.DUMP_WIIU, 'base/content/nativeCafe/arc/sound/se/em/em003/snd_%s.arc' % em),
        call=call + mount_em094.sounds(donor[12]), voices=lent, bank='sound\\se\\em\\em003\\snd_' + em,
        pg_wave='sound\\se\\em\\%s\\wav\\' % gu, pg_bank='sound\\se\\em\\%s\\snd_%s' % (gu, gu),
        pg_call='sound\\call\\em\\' + gu), log)


with open(paths.GU_MAIN, 'rb') as f_:
    GU_IMG = f_.read()


def scripts(em, gu, a, notes):
    """(his AI table, section AATO)"""
    lens = GU_IMG[emc.LEN_TABLE:emc.LEN_TABLE + emc.LEN_COUNT]
    before, groups, kinds = ai_em094.table(int(em[2:]), lens)
    ai4u.check_reach(before, groups, lens, [(s, s) for s in ai_em094.MAPS.values()], sorted(set(kinds.values())),
                     GU_WALKS, notes, label=gu)
    return emc.build(groups), ai4u.aato_section(a['em_id'], kinds)


def areas(name, rom, donor, notes):
    """{manifest field: data} of where he goes: his 3U scripts and points on GU's maps"""
    donor = {k: donor[f] for f, k in AREA_FILES.items()}
    out = routes3u.area_files(rom, *routes3u.PORTS[name], SLEEP, EAT, donor, notes)
    return {f: out[k] for f, k in AREA_FILES.items()}


def main(name):
    em, gu = MONSTERS[name]
    a, notes, rom = alloc.monster(name), [], efl4u2gu.gu_rom()
    dents = arcpack.read(rom.read('/nativeNX/arc/enemy/%s.arc' % DONOR))[1]
    by_hash = {(DA.phash(p), t): (p, t, d) for p, t, d in dents}
    theirs = {k: (fid,) + by_hash[DA.fileid_entry(GU_IMG, fid)]
              for k, fid in enumerate(DA.manifest_of(GU_IMG, a['donor_index'])) if fid >= 0}
    donor = {k: d for k, (_, _, _, d) in theirs.items()}
    n3ds, wiiu = sources('enemy/' + em)

    # his files, and which of them the game loads him by (manifest field: (path, type))
    stem = 'enemy\\%s\\%s\\' % (gu[:5], gu)
    body = model(em, gu, rom, n3ds, wiiu)
    mod_ = body[-1][2]
    lists = motions(em, gu, wiiu, mod_, donor)
    files, records, code = effects(em, gu, rom, n3ds, wiiu, lists)
    ents = body + list(lists.values()) + [k + (d,) for k, d in files.items()] + sound(em, gu, wiiu, rom, donor, notes)
    own = {0: (stem + 'mod\\' + gu, T['MOD']), 12: ('sound\\call\\em\\' + gu, TG['CALL']),
           13: ('sound\\se\\em\\%s\\snd_%s' % (gu, gu), TG['REQ']), 15: (PTS % gu, T_PTS),
           16: (PEL % (gu, 'c'), T['PEL']), 17: (PEL % (gu, 'u'), T['PEL'])}
    for b in lists:
        own[4 + b] = lists[b][:2]
        own[18 + b] = ('effect\\psl\\enemy\\%s\\%s\\mot\\%s_%d' % (gu[:5], gu, gu, b), T['PSL'])
    table, kinds = scripts(em, gu, a, notes)
    shots = mount_em094.camera(donor[11], donor[0], donor[4 + 2], mod_, lists[0][2])
    data = {3: mesh_states(donor[3], mod_), 11: shots, 37: table} | numbers(em, donor) | \
        areas(name, rom, donor, notes) | hagi_em094.files(name)
    for k, d in data.items():
        own[k] = (theirs[k][1].replace(DONOR, gu).replace(DONOR[:5], gu[:5]), theirs[k][2])
        ents.append(own[k] + (d,))
    family = shells(gu, rom)
    definition = family[-1][:2]
    assert definition[1] == emdata3u.T_SHELL
    ents += family
    # from Yian Kut-Ku's arc: the quest's shared sound bank, as in every monster's arc, and his list of the sounds of
    # the effects all monsters share
    ents += [e for e in dents if e[0].startswith('sound\\se\\com\\')] + [theirs[14][1:]]

    # file IDs: the shells' definition first (module/em094.h QP_SHELL_FILE), then the manifest's own files
    base, last = a['file_ids']
    order = [definition] + [own[k] for k in sorted(own)]
    assert base + len(order) - 1 <= last and len(set(order)) == len(order), 'file_ids of %s do not fit' % name
    manifest = [base + order.index(own[k]) if k in own else theirs[14][0] if k == 14 else -1 for k in range(51)]

    held = {}
    for p, t, d in ents:
        assert held.setdefault((p, t), d) == d, 'two different files at %s' % p
    # what a file names comes before it, as in most of Capcom's arcs: GU looks up what an effect draws while it loads
    # the effect, and a cut (EAN) that comes later leaves its elements out
    rank = {T['TEX']: 0, T['MRL']: 1, T['MOD']: 2, T['EAN']: 3, T['EFL']: 4, T['PEL']: 5, TG['WAVE']: 7, TG['BANK']: 8,
            TG['REQ']: 9}
    out = sorted((k + (d,) for k, d in held.items()), key=lambda e: rank.get(e[1], 6))
    assert set(order) <= set(held), sorted(set(order) - set(held))
    arc = arcpack.build(out)
    ver, back = arcpack.read(arc)
    assert ver == 0x11 and back == out
    for p, t, d in back:
        if t == T['MOD']: modlib.parse(d)
        if t == T['TEX']: tex.decode(d)

    path = os.path.join(paths.monster(name), 'romfs', 'nativeNX', 'arc', 'enemy', gu + '.arc')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f: f.write(arc)
    entry = lambda i, k: dict(file_id='0x%x' % (base + i), path=k[0], type='0x%08x' % k[1])
    fields = {k: '0x%x' % fid for k, fid in enumerate(manifest) if fid >= 0}
    with open(os.path.join(paths.monster(name), 'tools', gu + '_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(monster=gu, entry=name, donor=DONOR, manifest=fields,
                       files=[entry(i, k) for i, k in enumerate(order)], notes=notes), f, indent=1)
    sec = portdata.Section('FILE')
    sec.u32(base, len(order), *[x & 0xFFFFFFFF for x in manifest])
    for p, t in order: sec.u32(DA.phash(p), t)
    print('wrote', portdata.write_section(name, sec))
    print('wrote', portdata.write_section(name, kinds))
    print('%s: %d files, %.1f MB, %d file IDs from 0x%x; effect records: %d of his motions, %d of his class' % (
        gu, len(out), len(arc) / 1e6, len(order), base, records, code))
    for n in notes: print('  ', n)


if __name__ == '__main__':
    main(sys.argv[1])
