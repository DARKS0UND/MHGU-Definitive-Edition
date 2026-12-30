"""build_em094_arc.py : build Qurupeco's or Crimson Qurupeco's arc.

  build_em094_arc.py qurupeco|crimson_qurupeco

3U em003 -> em094_00 and em051 -> em094_01. The model comes from the 3DS's arc (the Wii U has the same mesh, bones and
materials), textures from the Wii U's (1024x1024, twice the 3DS's and GU's own size).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
import paths
sys.path.insert(0, paths.GU_PY)
import arcpack, efl3u2gu, efl4u2gu, lmt, mod as modlib, mod4u2gu, mrl_build, snd3u2gu, tex

T = efl4u2gu.T
MONSTERS = {'qurupeco': ('em003', 'em094_00'), 'crimson_qurupeco': ('em051', 'em094_01')}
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
# the body's own (solid_nm), for the two materials that lie on it in the same plane
AS_BODY = {('$Globals', 'fSpecularColor'): (0.4, 0.4, 0.4), ('$Globals', 'fShininess'): (16.0,),
           ('CBMaterial', 'fReflectiveColor'): (0.2, 0.2, 0.2)}
T_ESQ = 0x525BBF16
DUST_OF = 'em008_00'            # Yian Kut-Ku, GU's bird wyvern of about his size: the ground dust is his
STEP_SCALE = 0.8                # both Qurupeco's in 3U (0x1635a8)
THROAT_BIAS = 6     # Qurupeco's in 3U (RSMeshBias6); Crimson's has none there, the same mesh in the same place


def sources(em):
    """{(path, type): data} of 3U's arc of a monster, 3DS and Wii U"""
    out = []
    for root in (os.path.join(paths.DUMP_3DS, 'romfs'),
                 os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe')):
        with open(os.path.join(root, 'arc', 'enemy', em + '.arc'), 'rb') as f:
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
                     AS_BODY if key in ('3u_throat', '3u_wing') else {}, extra))
    paths_ = [dst + x for x in texs]
    return [(p, T['TEX'], t) for p, t in zip(paths_, texs.values())] + [
        (dst, T['MRL'], mrl_build.build(rom, mats, paths_)), (dst, T['MOD'], mod4u2gu.convert(mod3))]


def motions(em, gu, wiiu):
    """{motion list: (path, type, data)}: 3U's lists 000, 100 and 200 as 0, 1 and 2"""
    return {b: ('enemy\\%s\\%s\\mot\\%s_%d' % (gu[:5], gu, gu, b), T['LMT'],
                lmt.from_wiiu(wiiu[('enemy\\%s\\mot\\mot_%s_%d00' % (em, em, b), T['LMT'])])) for b in range(3)}


def effects(em, gu, n3ds, wiiu, lists):
    """(the arc entries of the effects: textures, animations, models, EFLs; {motion list: PSL}, PEL list-1 records,
    {file number: its record} of the ones his class starts itself). His own effects are 3U's files under 3U's names,
    ground dust is GU's."""
    out, grounded = [], set()
    for (p, t), d in wiiu.items():
        if not p.startswith('effect\\') or t in (T_ESQ, T['MRL']): continue
        if t == T['TEX']: out.append((p, t, tex.wiiu_to_gu(d)))
        elif t == T['EAN']: out.append((p, t, efl3u2gu.ean(d)))
        elif t == T['MOD']:
            mod_, mrl_, _ = efl4u2gu.convert_model(p, n3ds[(p, t)], n3ds[(p, T['MRL'])])
            out += [(p, T['MRL'], mrl_), (p, t, mod_)]
        else:
            assert t == T['EFL'], (p, hex(t))
            d = efl3u2gu.efl(d)
            tinted = efl3u2gu.ground_colour(d)
            if tinted: grounded.add(p)
            out.append((p, t, tinted or d))
    sequence, feet = efl3u2gu.esq(wiiu[('effect\\esq\\em\\' + em, T_ESQ)])
    for motion, steps in feet.items():
        sequence.setdefault(motion, []).extend(
            dict(frame=f, ground=0, group=36, file=efl3u2gu.FEET[kind], joint=j, mode=1, part=0, flags=3, code=0,
                 pos=(0.0,) * 3, rot=(0.0,) * 3, scl=(STEP_SCALE,) * 3) for f, j, kind in steps)
    dust, coded = efl3u2gu.dust(DUST_OF, STEP_SCALE), {}

    def gu_of(r):
        if r['group'] == 36 and not r['code']:
            if r['ground']: return None         # GU has one record for every ground
            path, scale, tail = dust[r['file']]
            return path, [scale * s for s in r['scl']], efl3u2gu.placed_as_3u(r, tail)
        if r['group'] != 3 or r['code'] or r['ground'] is not None:
            coded.setdefault((r['group'], r['file']), []).append(r)
            return None
        path = 'effect\\efl\\em\\%s\\%s_%03x' % (em, em, r['file'])
        assert path not in grounded, path
        return path, r['scl'], efl3u2gu.placed_as_3u(r)

    frames = {b: [struct.unpack_from('<i', d, o + 8)[0] if o else 0 for o in lmt.anims(d)]
              for b, (_, _, d) in lists.items()}
    return (out, *efl3u2gu.motion_effects(sequence, frames, gu_of), coded)


def sound(em, gu, wiiu, log):
    """the arc entries of the sounds. Crimson's own bank holds all of Qurupeco's he uses."""
    return snd3u2gu.monster_entries(dict(
        name=em, snd=os.path.join(paths.DUMP_WIIU, 'base/content/nativeCafe/arc/sound/se/em/em003/snd_%s.arc' % em),
        call=wiiu[('sound\\call\\em\\em003', snd3u2gu.T3['CALL'])], bank='sound\\se\\em\\em003\\snd_' + em,
        pg_wave='sound\\se\\em\\%s\\wav\\' % gu, pg_bank='sound\\se\\em\\%s\\snd_%s' % (gu, gu),
        pg_call='sound\\call\\em\\' + gu), log)


if __name__ == '__main__':
    em, gu = MONSTERS[sys.argv[1]]
    n3ds, wiiu = sources(em)
    lists, log = motions(em, gu, wiiu), []
    files, tracks, records, coded = effects(em, gu, n3ds, wiiu, lists)
    ents = model(em, gu, efl4u2gu.gu_rom(), n3ds, wiiu) + list(lists.values()) + files + sound(em, gu, wiiu, log)
    print('%s: %d files, %.1f MB, %d effect records, started by his class: %s' % (
        gu, len(ents), sum(len(d) for _, _, d in ents) / 1e6, len(records),
        ' '.join('%d/%03x' % k for k in sorted(coded))))
    for x in log: print('  ', x)
