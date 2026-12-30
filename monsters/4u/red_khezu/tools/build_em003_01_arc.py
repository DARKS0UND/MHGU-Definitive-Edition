"""build_em003_01_arc.py : build nativeNX/arc/enemy/em003_01.arc (Red Khezu = GU Khezu variant 1, ID 0x103) + its data
file section FILE.

  build_em003_01_arc.py      build, verify, then write (paths in monsters/4u/red_khezu/):
      romfs/nativeNX/arc/enemy/em003_01.arc
      tools/em003_01_manifest.json         (51 manifest fields, file IDs, sources)
      gen/FILE.sec                         (data file section FILE: manifest + file table, tools/portdata.py)

Layout = GU's own variant arcs: the variant's own files under enemy\\em003\\em003_01\\..., the files it shares with
variant 0 under em003_00's paths and file IDs. GU's class uEm003_00 runs it (variant byte 1). 4U runs Red
Khezu on Khezu's class and files (C, 2026-11-29): em037.arc ships 85 of em036.arc's 92 files byte for byte (motions,
camera, Khezu's effects, sounds, AI table), and em037's attackdata, hitsize, bodydata, cambodydata and visibility rows
equal em036's. His own:
  own (model: GU Khezu's in his 4U colours, OWN_TEX / gu_model() below; the rest converted from MH4U em037.arc):
      mod\\em003_01 MOD + MRL              GU em003_00's (4U em037's model = em036's, C), texture paths his, with 4U
                                           em037's frenzy layer (frenzy_model(): his tint and the vein overlay) and
                                           his 4U charge look (own_look())
      mod\\em003_01_BM, _03_BM             his 4U colours on GU em003_00's albedo detail (recolour_em003_01.py)
      mod\\em003_01_02_BM, _BM+A, _NM_MIRROR   GU em003_00's blend, specular and normal maps under his paths
      mod\\em003_01 XFS                    GU em003_00's parts states (his 4U rows = em036's, C), the frenzy layer hidden
      dt_tune\\em003_01_dttune             GU em003_00's with 4U em037's values where 4U em036 and em037 differ
                                           (Tigerstripe's rule: GU's retunes of 4U Khezu sit at other bytes, C), also in
                                           the blocks dt_convert leaves as GU's (unconverted_blocks)
      dt_base\\em003_01_dtbase             GU em003_00's (4U em036's and em037's conversions are equal, C)
      hagi\\hagi_s0..s4_em003_01           carves: 4U High tables in s2, G in s4, GU's filler in s0 / s1 / s3
      effect\\pel\\em\\em003_01u            GU em003_00u + the code effects of his own shells (4U em036_011 / _018
                                           converted), list-2 records 90 / 92 / 93 and list-1 record 290 (7/65's
                                           drool) on his copies effect\\em\\em003\\em003_01_003 / _015 / _016
                                           (GU's, his kind-18 colour multiplied in), and (no manifest
                                           field) shell\\em\\em003_01_shell01 (the family his shells arm their 4U hits
                                           from) and shell\\em\\em003_01_shell00 (his copy of GU family 101 with his
                                           4U kinds 18 / 106): tools/shots_em003_01.py
      cmd_tbl\\em003_01_cmdtbl             GU em003_00's AI table with 4U's stage-2 case of g1 s87 (the way down from
                                           the Sunken Hollow's ledges) back as case 254 and 4U's g0 s1 (the no-target
                                           think) stage-2 / stage-4 cases as 254 / 14: tools/ai_em003_01.py
      area_select\\em003_01                GU em003_00's with the Frozen Seaway's (map 14) records from 4U em037's
                                           stage-4 routing (SELECT_PATH below, tools/routes4u.py select_file)
      sound\\se\\em\\em003_01\\snd_em003_01   GU em003_00's sound request + 4U's 215 (sound_request()); the bank and its
                                           waves stay GU's
  shared, GU em003_00 (original paths + file IDs): motion banks, camera, sounds, PEL c / u, PSLs, shells,
      attack / hit / body / cambody data, dtbparts, dou mou ka, area data but area_select.
Inputs besides the arcs: dump/converted/em037/dt_*/ (build.py step dt).
"""
import json, os, re, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MON = os.path.dirname(HERE)                         # monsters/4u/red_khezu
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(MON)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))     # core converters + paths.py
import paths
sys.path.insert(0, paths.GU_PY)
from romfs import RomFS
import alloc, arcpack, emc, emdata4u, frenzy_arc, lmt, mod as modlib, mrl, mrl_anim, mrl_build, portdata, snd4u2gu, tex

NAME = 'red_khezu'
ALLOC = alloc.monster(NAME)
FILE_ID_BASE, FILE_ID_LAST = ALLOC['file_ids']      # IDs served by the module (allocations.toml)
SRC_4U = os.path.join(ROOT, 'dump/4u/romfs/data/em037.arc')
SRC_4U_PARENT = os.path.join(ROOT, 'dump/4u/romfs/data/em036.arc')
GU_ARC = '/nativeNX/arc/enemy/em003_00.arc'
OUT_ARC = os.path.join(MON, 'romfs/nativeNX/arc/enemy/em003_01.arc')
OUT_JSON = os.path.join(HERE, 'em003_01_manifest.json')
FILES_TABLE = 0x1732A68          # registry index -> manifest (51 x s32 file IDs)
FILEID_TABLE = 0x15A0CE0         # file ID -> (path hash, type hash), 8 B, entry = ID
T = dict(MOD=0x58A15856, MRL=0x2749C8A8, TEX=0x241F5DEB, XFS=0x7CD0E77E, LMT=0x76820D81)
P4 = 'enemy\\em037\\'            # 4U Red Khezu's own paths
P0 = 'enemy\\em003\\em003_00\\'  # GU variant 0
P = 'enemy\\em003\\em003_01\\'   # ours
# manifest fields with our own file: IDs are given in this order (append only: IDs never move once shipped); 17 = his
# PEL u (GU's + his shells' code effects, shots_em003_01.py)
OWN_ORDER = [0, 3, 33, 32, 46, 47, 48, 49, 50, 6, 20, 17]
EXTRA_ORDER = ['shell01', 'shell00']    # own files without a manifest field, IDs after the fields' (append only):
                                         # his shells' family (module/em003_01_shots.c RK_SHELL_FILE), his copy of GU
                                         # family 101 (RK_SHELL00_FILE; shots_em003_01.py)
OWN_LATE = [37, 43, 13]                  # own manifest fields added after the extras, IDs after theirs (append only):
                                         # 37 = his AI table (tools/ai_em003_01.py), 43 = his area_select (below), 13 =
                                         # his sound request (sound_request)
# His next areas on GU's Frozen Seaway (map 14 = 4U stage 4; 842 / 10550 / 11259): GU
# em003_00's area_link hops, stay areas, eating / sleeping areas and stay timers there are 4U em037's (asserted,
# routes4u.gu_against_4u), its area_select is not (area 3 coming from 6: GU 6, 4U 4; area 4 with no area before: GU 5,
# 4U 3): his own copy with the map-14 records from 4U's routing (routes4u.select_file), GU's other maps untouched. On
# the Sunken Hollow the map's em003_00 copy serves this field too (its package.toml [port_routes]).
SELECT_PATH, SELECT_TYPE = 'enemy\\area_select\\em003_01', 0x15E98D21
ROUTE_MAP, ROUTE_4U, ROUTE_STAGE = 14, 'em037', 4       # GU map, 4U data class (em037 = em036 there, C), 4U stage
ROUTE_EAT, ROUTE_SLEEP = 5, 6                           # 4U uEm036 slot 66 0x7fd964 on stage 4
# His sound request: the bank it names (GU em003_00's) keeps its path, so the arc's order is bank, then this file
SOUND_PATH, SOUND_4U = 'sound\\se\\em\\em003_01\\snd_em003_01', 'sound\\se\\em\\em036\\snd_em036'
SOUND_CHARGE_END = 215
SHOTS_C = os.path.join(MON, 'module', 'em003_01_shots.c')
SHELL_TABLE_GOT = 0x48C404 + 0x13B1450   # GU shell table pointer (0x48c388: rows of 12 B {class, param DTI, file ID})
DTI_EMBASE01 = 0x188CB88                 # the core shell request's param class (module/shell.c DTI_PARAM)
DTI_EMBASE00 = 0x188CAE8                 # cSetupParamEmBase00 (GU family 101's param class, uShellEm003_sp_00)
DT_DIR = os.path.join(ROOT, 'dump/converted/em037')            # build.py step dt
# His look (2026-11-29: the method of Black Diablos and
# Blue Yian Kut-Ku). In 4U Red Khezu IS Khezu's model with other albedo maps (C: recolour_em003_01.py), so he is built as
# Capcom built him, on GU's Khezu: GU em003_00's MOD, MRL (lighting, normal and specular maps, the veins' blend map) and
# XFS under his paths, its body and vein albedo maps in his own 4U colours with GU's luminance detail
# (tools/recolour_gu.py). His 4U frenzy look (group 50, the tint) comes with frenzy_model(), as Purple Gypceros'.
# DEVIATION from his 4U textures (GU's resolution and painted detail) by choice; his colours stay 4U's.
OWN_TEX = ('em003_00_03_BM', 'em003_00_02_BM', 'em003_00_NM_MIRROR', 'em003_00_BM', 'em003_00_BM+A')   # GU's arc order


def phash(path):
    return zlib.crc32(path.encode('ascii')) ^ 0xFFFFFFFF


def manifest_of(img, index):
    return list(struct.unpack_from('<51i', img, struct.unpack_from('<I', img, FILES_TABLE + 4 * index)[0]))


def fileid_entry(img, fid):
    return struct.unpack_from('<II', img, FILEID_TABLE + 8 * fid)


def shared_4u(S, notes):
    """assert what lets the other files stay GU Khezu's: em037.arc's other files equal em036.arc's, and the 4U attack /
    hit / body data and visibility rows of em036 and em037 are equal"""
    _, s6 = arcpack.read(open(SRC_4U_PARENT, 'rb').read())
    g6 = {(p, t): d for p, t, d in s6}
    own = sorted({p for p, t in S if p.startswith(P4) or 'em037' in p})
    shared = [(k, d) for k, d in S.items() if not k[0].startswith(P4) and 'em037' not in k[0]]
    assert shared and all(g6.get(k) == d for k, d in shared), 'em037.arc no longer ships em036.arc\'s files'
    d6, d7 = emdata4u.load_4u('em036'), emdata4u.load_4u('em037')
    for name, conv in (('attackdata', lambda d: emdata4u.attackdata(d['etd'])),
                       ('hitsize', lambda d: emdata4u.hitsize(d['etd'])),
                       ('bodydata', lambda d: emdata4u.bodydata(d['emd'], 8)),
                       ('cambodydata', lambda d: emdata4u.bodydata(d['emd'], 9)),
                       ('visibility rows', lambda d: emdata4u.part_rows(d['emd']))):
        assert conv(d6) == conv(d7), name + ' of em036 and em037 differ: convert it too'
    notes.append('4U em037.arc: %d files = em036.arc\'s (motions, camera, Khezu\'s effects, sounds, AI table), own: %s; '
                 'attackdata / hitsize / bodydata / cambodydata / visibility rows = em036\'s' % (len(shared), own))


def frenzy_model(rom, notes):
    """({(path, type): data} of GU em003_00's MOD / MRL with 4U em037's frenzy layer, {(path, type): data} of that
    layer's own textures), under GU's paths: tools/frenzy_arc.py build (the frenzy package's code for GU Khezu) run on
    his 4U em instead of em036, as Purple Gypceros'; his MEF is em036_0 (shipped in em037.arc, the same records, C)"""
    frenzy_arc.SPECIES['em003_00'], frenzy_arc.EFFECT_FAMILY[37] = 37, 36
    try:
        data, fnotes = frenzy_arc.build('em003_00')
    finally:
        frenzy_arc.SPECIES['em003_00'] = 36             # parent_files takes GU Khezu's own 4U em
    notes += ['frenzy model: ' + n for n in fnotes if not n.startswith('aura')]
    stem = P0 + 'mod\\em003_00'
    ents = arcpack.read(data)[1]
    out = {(p, t): d for p, t, d in ents if (p, t) in ((stem, T['MOD']), (stem, T['MRL']))}
    gu = {p for p, t, _ in arcpack.read(rom.read(GU_ARC))[1]}
    tex4 = {(p, t): d for p, t, d in ents if t == T['TEX'] and p.startswith(P0) and p not in gu}
    assert len(out) == 2
    return out, tex4


def own_look(d, d4, notes):
    """his 4U charge look (d4: 4U em037's MRL) on GU Khezu's MRL d, whose animations are white Khezu's (issue #88):
    - the flash of Body_ / Alpha_Taiden_Repeat = 4U em037's emission keys (peak .86 / .88 / .94; em036's and GU's peak
      is .45 / .54 / .76, C);
    - no reflection: his 4U materials name no reflection map (iMaterialStdReflectionType 0, C). GU's body and wings
      reflect the map's cube map, white during the charge (silver wings), and the body keeps twice its rest value for
      the rest of the hunt (an animation's last value stays in the material, 0xb12948, C);
    - the body's specular after the charge = its rest value, as 4U's keys (GU's end at 40 % of it);
    - Death, GU's brown tint on a dead Khezu's veins (slot 132 d216a4 state 11; 4U's twin 0x7fc36c has none, C) = his
      Nomal_Repeat, what 4U goes on playing."""
    names = {mrl.name_hash(n): n for n in ('Body_Taiden_Repeat', 'Alpha_Taiden_Repeat', 'Body_Taiden_End',
                                           'Nomal_Repeat', 'Death')}
    r, anims4 = mrl.read(d), mrl_anim.material_anims(d4)[1]
    anims, done = {}, []
    for i, m in enumerate(r['mats']):
        cbs = {n: v for n, k, v in m['params'] if k == 1}
        if 'CBMaterial' in cbs:
            block = bytearray(m['block'])
            mrl_build.set_constant(m['words'], block, 'CBMaterial', 'fReflectiveColor', (0.0, 0.0, 0.0))
            m['block'] = bytes(block)
        if not m['anim']: continue
        entries = mrl_anim.parse(m['anim'])
        by_name = {names[e['name']]: e for e in entries if e['name'] in names}
        track = lambda e, ver, var: next(t for t in e['tracks'] if mrl_anim.var_name(ver, t['cb'], t['var'])[1] == var)
        for e in entries:
            for t in e['tracks']:
                if mrl_anim.var_name(0x22, t['cb'], t['var'])[1] == 'fReflectiveColor':
                    t['keys'] = [(k[0], 0.0, 0.0, 0.0, k[4]) for k in t['keys']]
        for n in ('Body_Taiden_Repeat', 'Alpha_Taiden_Repeat'):
            if n not in by_name: continue
            e4 = next(e for e in anims4[m['name']] if e['name'] == mrl.name_hash(n))
            gu, his = track(by_name[n], 0x22, 'fEmissionColor'), track(e4, 0x20, 'fMaterialStdEmission')
            assert [k[0] for k in gu['keys']] == [k[0] for k in his['keys']], (n, 'emission keys at other frames')
            gu['keys'] = his['keys']
            done.append('%s peak %s' % (n, tuple(round(x, 2) for x in max(his['keys'], key=lambda k: k[1])[1:4])))
        if 'Body_Taiden_End' in by_name:
            fo, rows, cols = mrl.cb_layout(0x22, '$Globals')['fSpecularColor']
            rest = struct.unpack_from('<3f', m['block'], cbs['$Globals'] + 4 * fo)
            t = track(by_name['Body_Taiden_End'], 0x22, 'fSpecularColor')
            t['keys'][-1] = (t['keys'][-1][0],) + rest + t['keys'][-1][4:]
        if 'Death' in by_name:
            by_name['Death'].update({k: by_name['Nomal_Repeat'][k] for k in ('frames', 'flags', 'tracks')})
            done.append('Death = Nomal_Repeat')
        anims[i] = mrl_anim.build(entries)
    assert len(done) == 3, ('GU em003_00 material animations changed', done)
    notes.append('look: no reflection (4U has no reflection map), %s, specular back to rest after the charge' %
                 ', '.join(done))
    return frenzy_arc.gu_mrl(d, r, anims=anims)


def gu_model(G, rom, notes, tex4, mrl4):
    """GU em003_00's model files under his paths (P), in GU's arc order (textures before MRL and MOD: a model fetches
    them by path while it loads; Black Diablos 0.2.3 was drawn white without it), the body and vein albedo maps in his
    4U colours (recolour_em003_01.py). The MRL names textures by path; ours swaps em003_00 for em003_01 (same length).
    G: GU's files, the MOD / MRL with the frenzy layer; tex4: that layer's own textures (frenzy_model); mrl4: 4U em037's
    MRL (own_look)."""
    sys.path.insert(0, HERE)
    import recolour_em003_01
    recoloured = recolour_em003_01.build(rom, notes)
    old, new = (P0 + 'mod\\em003_00').encode('ascii'), (P + 'mod\\em003_01').encode('ascii')
    out = []
    for p, t, _ in arcpack.read(rom.read(GU_ARC))[1]:
        if not p.startswith(P0 + 'mod\\') or t not in (T['TEX'], T['MRL'], T['MOD']): continue
        d = G[(p, t)]
        name = p.split('\\')[-1]
        if t == T['TEX']:
            assert name in OWN_TEX, ('GU em003_00 has another model texture', name)
            if name in recoloured:
                h = tex.parse(d)
                d = tex.encode_gu(recoloured[name], {0x17: 'bc3'}[h['fmt']])
                assert tex.parse(d)['width'] == h['width'] and tex.parse(d)['mips'] == h['mips'], name
        elif t == T['MRL']:
            r = mrl.read(d)
            assert {q.split('\\')[-1] for th, q in r['textures'] if q} <= set(OWN_TEX) | {
                q.split('\\')[-1] for q, _ in tex4}, r['textures']
            out += [(q.replace(P0, P).replace('em003_00', 'em003_01'), u, tex4[(q, u)]) for q, u in sorted(tex4)]
            d = d.replace(old, new)
            assert b'em003_00' not in d and [q for th, q in mrl.read(d)['textures']] == [
                q.replace('em003_00', 'em003_01') for th, q in r['textures']]
            d = own_look(d, mrl4, notes)
        else:
            assert b'em003_00' not in d, 'a GU MOD names a path'
        out.append((p.replace(P0, P).replace('em003_00', 'em003_01'), t, d))
    kinds = [t for _, t, _ in out]
    assert len(out) == len(OWN_TEX) + len(tex4) + 2 and \
        kinds.index(T['MRL']) > max(i for i, t in enumerate(kinds) if t == T['TEX'])
    assert set(recoloured) == {'em003_00_BM', 'em003_00_03_BM'}, sorted(recoloured)
    notes.append('model: GU em003_00 MOD / MRL / textures under em003_01 paths (GU\'s entry order), albedo maps %s in '
                 'his 4U colours' % sorted(recoloured))
    return out


HIDDEN_GROUPS = (50,)            # 4U's frenzy look (frenzy_model): GU has no frenzy, hidden at spawn, as Purple Gypceros'


def parts_xfs(gu_xfs, groups, notes):
    """GU em003_00's parts states for its own model's mesh groups (his 4U rows = em036's, asserted in shared_4u)"""
    r, states = emdata4u.parse_xfs_states(gu_xfs)
    data, nobj = emdata4u.xfs_states(states)
    assert data == gu_xfs[r:], 'XFS round trip differs: emdata4u.xfs_states no longer matches GU files'
    unnamed = sorted(set(groups) - {g for st in states for g, _ in st} - set(HIDDEN_GROUPS))
    assert not unnamed, 'em003_00 groups without a GU state: %s' % unnamed
    states[0] += [(g, 0) for g in HIDDEN_GROUPS if g in groups]
    data, nobj = emdata4u.xfs_states(states)
    head = bytearray(gu_xfs[:r])
    struct.pack_into('<I', head, 8, nobj)
    notes.append('parts states: %d (GU em003_00\'s, its model\'s groups %s), hidden at spawn: %s' % (
        len(states), groups, [g for g in HIDDEN_GROUPS if g in groups]))
    return bytes(head) + data


def dt_merge(gu, c6, c7, kind, notes):
    """GU's file with 4U em037's value at every byte where the conversions of 4U em036 and em037 differ (Tigerstripe's
    rule; Black Gravios' dttune): GU retuned 4U Khezu at other bytes only (asserted), so his values sit on GU's balance"""
    assert len(gu) == len(c6) == len(c7), (kind, 'sizes differ: convert both with --keep-ranges')
    delta = [i for i in range(len(gu)) if c6[i] != c7[i]]
    retuned = [i for i in range(len(gu)) if gu[i] != c6[i]]
    assert not set(delta) & set(retuned), (kind, 'GU retuned a byte where em036 and em037 differ: scale it',
                                           sorted(set(delta) & set(retuned)))
    out = bytearray(gu)
    for i in delta: out[i] = c7[i]
    notes.append('%s: GU em003_00 + %d bytes of 4U em036 -> em037 differences %s; GU\'s retunes of 4U Khezu kept (%d '
                 'bytes)' % (kind, len(delta), [hex(i) for i in delta][:40], len(retuned)))
    return bytes(out), delta


def sound_request(gu, req4, notes):
    """GU em003_00's sound request + 4U's 215, the end of his charge (4U 0x7fd874; module/em003_01.c point 8), which GU
    left out with the posts; its wave is in GU's bank (group 20 note 12, GU's 212..214 play it, C)"""
    n = struct.unpack_from('<I', gu, 8)[0]
    ents = [gu[0x34 + 132 * i:0x34 + 132 * (i + 1)] for i in range(n)]
    build = lambda e: snd4u2gu.req_build({'ents': []}, {}, snd4u2gu.reqgu_strings(gu), extra=e)[0]
    assert build(ents) == gu, 'GU em003_00\'s sound request does not round-trip'
    ids = [struct.unpack_from('<H', e)[0] for e in ents]
    w = next(w for w in snd4u2gu.req4_parse(req4)['ents'] if w[0] & 0xFFFF == SOUND_CHARGE_END)
    gu214 = struct.unpack('<33I', ents[ids.index(214)])
    assert SOUND_CHARGE_END not in ids and (w[0] >> 16, w[7]) == (gu214[0] >> 16, gu214[7]), \
        'request 215 is no longer missing in GU, or not on the wave of GU\'s 214'
    ents.insert(sum(i < SOUND_CHARGE_END for i in ids), snd4u2gu.req_ent_gu(w))
    notes.append('sound request: GU em003_00\'s %d + 4U\'s 215 (the end of his charge)' % n)
    return build(ents)


def shots_check(img, shell_fid, shell00_fid):
    """module/em003_01_shots.c names his families by file ID and GU row, his kinds of the family-101 copy, its HDS
    entries and the PEL list-2 records by number: they must be this build's"""
    import shots_em003_01
    src = open(SHOTS_C, encoding='utf-8').read()
    num = lambda name: int(re.search(r'#define %s\s+(0x[0-9a-f]+|\d+)u' % name, src).group(1), 0)
    assert num('RK_SHELL_FILE') == shell_fid, 'em003_01_shots.c RK_SHELL_FILE != the shell01 file ID 0x%x' % shell_fid
    assert num('RK_SHELL00_FILE') == shell00_fid, 'em003_01_shots.c RK_SHELL00_FILE != the shell00 file ID 0x%x' % \
        shell00_fid
    tab = struct.unpack_from('<I', img, SHELL_TABLE_GOT)[0]
    row = num('RK_SHELL_ROW')
    _, dti, fid = struct.unpack_from('<3I', img, tab + 12 * row)
    assert dti == DTI_EMBASE01 and fileid_entry(img, fid)[0] == phash(shots_em003_01.SHELL_SRC), \
        ('GU shell table row %d is not %s on EmBase01' % (row, shots_em003_01.SHELL_SRC))
    row = num('RK_FAM00_ID')
    _, dti, fid = struct.unpack_from('<3I', img, tab + 12 * row)
    assert dti == DTI_EMBASE00 and fileid_entry(img, fid)[0] == phash(shots_em003_01.FAM00_SRC), \
        ('GU shell table row %d is not %s on EmBase00' % (row, shots_em003_01.FAM00_SRC))
    kinds = {int(k): int(v) for k, v in re.findall(r'RK_K(\d+)\s+(\d+)u', src)}     # RK_K<4U kind> <copy kind>u
    assert kinds == {v[0]: k for k, v in shots_em003_01.FAM00_KINDS.items()}, ('RK_K* != FAM00_KINDS', kinds)
    assert [int(x) for x in re.findall(r'RK_HDS_\w+ = (\d+)', src)] == list(range(len(shots_em003_01.SHELL_HDS))), \
        'em003_01_shots.c RK_HDS_* != SHELL_HDS'
    assert [int(x) for x in re.findall(r'RK_EFX_\w+ = (\d+)', src)] == \
        [shots_em003_01.BALL_FX] + [r[0] for r in shots_em003_01.CODE_FX], 'em003_01_shots.c RK_EFX_* != CODE_FX'


def main():
    img = open(paths.GU_MAIN, 'rb').read()
    rom = RomFS(paths.GU_ROMFS)
    _, src = arcpack.read(open(SRC_4U, 'rb').read())
    S = {(p, t): d for p, t, d in src}
    _, gents = arcpack.read(rom.read(GU_ARC))
    notes = []
    ghash = {(phash(p), t): (p, t) for p, t, _ in gents}
    gman = manifest_of(img, ALLOC['donor_index'])
    G = {(p, t): d for p, t, d in gents}
    gfile = lambda k: G[ghash[fileid_entry(img, gman[k])]]          # GU em003_00's file of manifest field k
    shared_4u(S, notes)

    # ---- our own files
    own, ents = {}, []
    sys.path.insert(0, HERE)
    fm, tex4 = frenzy_model(rom, notes)
    G.update(fm)
    ents += gu_model(G, rom, notes, tex4, S[(P4 + 'mod\\em037', T['MRL'])])
    own[0] = (P + 'mod\\em003_01', T['MOD'])
    m0 = modlib.parse(G[(P0 + 'mod\\em003_00', T['MOD'])])
    groups = sorted({x['group'] for x in m0['mesh_list']})
    ents.append((P + 'mod\\em003_01', T['XFS'], parts_xfs(gfile(3), groups, notes)))
    own[3] = (P + 'mod\\em003_01', T['XFS'])
    conv = lambda d, f: open(os.path.join(DT_DIR, d, f), 'rb').read()
    import effects_em003_01, tune_em003_01
    for k, f, kind in ((33, 'dttune.bin', 'dt_tune'), (32, 'dtbase.bin', 'dt_base')):
        typ = ghash[fileid_entry(img, gman[k])][1]
        data, delta = dt_merge(gfile(k), conv('dt_em036_gu_ranges', f), conv('dt_em037_gu_ranges', f), kind, notes)
        if k == 33: data = tune_em003_01.unconverted_blocks(data, notes)
        if k == 32: data = tune_em003_01.dtbase(data, notes)
        ents.append(('enemy\\%s\\em003_01_%s' % (kind, kind.replace('_', '')), typ, data))
        own[k] = ('enemy\\%s\\em003_01_%s' % (kind, kind.replace('_', '')), typ)
    files, fields = effects_em003_01.effects(G, gfile, gman, notes)
    ents += files
    own.update(fields)
    import hagi_em003_01                 # carves: 4U High tables in s2, G in s4, GU's filler in s0 / s1 / s3
    for k, data in hagi_em003_01.files().items():
        path, typ = 'enemy\\hagi\\hagi_s%d_em003_01' % (k - 46), ghash[fileid_entry(img, gman[k])][1]
        ents.append((path, typ, data))
        own[k] = (path, typ)
    notes.append('carves: 4U em037 High / G tables in hagi s2 / s4 (tools/hagi_em003_01.py)')
    import shots_em003_01                # his own shots: PEL u (field 17) and the shell family (module/em003_01_shots.c)
    code4 = shots_em003_01.code_4u()
    shot_files, fields = shots_em003_01.effects(gfile(shots_em003_01.PEL_FIELD), code4, notes, gents)
    own.update(fields)
    import ai_em003_01                   # his AI table: GU's with 4U's g1 s87 (ledges) and g0 s1 (no target) cases
    assert ghash[fileid_entry(img, gman[37])] == ('enemy\\cmd_tbl\\em003_00_cmdtbl', ai_em003_01.EMC_TYPE)
    ents.append((ai_em003_01.PATH, ai_em003_01.EMC_TYPE, ai_em003_01.cmdtbl(
        gfile(37), S[(ai_em003_01.PATH_4U, ai_em003_01.EMC_TYPE)], img[emc.LEN_TABLE:emc.LEN_TABLE + emc.LEN_COUNT],
        notes)))
    own[37] = (ai_em003_01.PATH, ai_em003_01.EMC_TYPE)
    import routes4u                      # his next areas on the Frozen Seaway: 4U em037's stage-4 routing (map 14)
    assert ghash[fileid_entry(img, gman[43])] == ('enemy\\area_select\\em003_00', SELECT_TYPE)
    other = routes4u.gu_against_4u(gfile(40), gfile(42), ROUTE_MAP, ROUTE_4U, ROUTE_STAGE, ROUTE_EAT, ROUTE_SLEEP)
    assert not other, ('GU em003_00 map %d differs from 4U %s beyond area_select' % (ROUTE_MAP, ROUTE_4U), other)
    sel, where, diff = routes4u.select_file(gfile(43), ROUTE_MAP, ROUTE_4U, ROUTE_STAGE, gfile(40))
    ents.append((SELECT_PATH, SELECT_TYPE, sel))
    own[43] = (SELECT_PATH, SELECT_TYPE)
    notes.append('area_select: map %d from 4U %s stage %d routing %s (GU area_link / map_info there = 4U\'s); where '
                 'GU\'s pick differed: %s' % (ROUTE_MAP, ROUTE_4U, ROUTE_STAGE, where, '; '.join(
                     'area %d came from %d: GU %s, 4U %s' % d for d in diff)))

    assert ghash[fileid_entry(img, gman[13])] == ('sound\\se\\em\\em003_00\\snd_em003_00', snd4u2gu.TG['REQ'])
    sound = (SOUND_PATH, snd4u2gu.TG['REQ'], sound_request(gfile(13), S[(SOUND_4U, snd4u2gu.T4['REQ'])], notes))
    own[13] = sound[:2]

    # ---- the shared GU em003_00 files: everything but what ours replace and em003_00's model (MOD, MRL, textures)
    replaced = {ghash[fileid_entry(img, gman[k])] for k in own if gman[k] != -1}
    drop = replaced | {(p, t) for p, t, _ in gents if p.startswith(P0 + 'mod\\')}
    while True:                                  # a file a kept one names by path stays
        kept = [(p, t, d) for p, t, d in gents if (p, t) not in drop]
        named = {(p, t) for p, t in drop if any(p.encode('ascii') in kd for _, _, kd in kept)}
        if not named: break
        for p, t in sorted(named):
            notes.append('kept %s although replaced: named by %s' % (p, [kp for kp, _, kd in kept
                                                                         if p.encode('ascii') in kd][:4]))
        drop -= named
    ents += kept
    notes.append('shared from em003_00: %d files kept, %d dropped (replaced or its model)' % (len(kept), len(drop)))
    # ---- his shells (shots_em003_01.py): the converted 4U effects and his PEL u after GU's kept files (a PEL record
    # finds its EFL by path among what the arc has loaded, S: Tidal Najarala's lesson), then the family (its def names
    # that PEL); extras = own files without a manifest field
    ents += shot_files
    ents.append(sound)                   # after the bank it names, one of the kept files
    # the frenzy aura and start effects (module/frenzy.c) in his PEL u, their files just before it (4U MEF em036_0,
    # shipped in em037.arc)
    ents, aura_notes = frenzy_arc.add_aura('em003_01', 36, SRC_4U, ents)
    notes += aura_notes
    ents += shots_em003_01.shell_family(gents, code4, notes)
    ents += shots_em003_01.fam00(gents, code4, notes)
    extras = {'shell01': (shots_em003_01.SHELL_DST, shots_em003_01.T_SHELL),
              'shell00': (shots_em003_01.FAM00_DST, shots_em003_01.T_SHELL)}

    # ---- manifest: own fields -> our IDs (field order: IDs only ever grow), the rest = em003_00's IDs
    new_files, manifest, src_of = [], list(gman), {}
    assert set(own) <= set(OWN_ORDER) | set(OWN_LATE), 'add new own fields at the end of OWN_LATE: %s' % (
        set(own) - set(OWN_ORDER) - set(OWN_LATE))

    def own_field(k):
        fid = FILE_ID_BASE + len(new_files)
        assert fid <= FILE_ID_LAST, 'file IDs past the allocations.toml range: widen file_ids'
        new_files.append((fid,) + own[k])
        manifest[k] = fid
        src_of[k] = 'GU em003_00 model, albedo in his 4U colours' if k == 0 else \
                    'GU em003_00 parts states' if k == 3 else \
                    'GU em003_00u + his shells\' code effects (4U em036_011 / _018)' if k == 17 else \
                    'GU em003_00_cmdtbl + 4U em036_cmd g1 s87\'s stage-2 case, g0 s1\'s stage-2 / 4 cases' \
                    if k == 37 else \
                    'GU em003_00 area_select, map 14 from 4U em037\'s stage-4 routing' if k == 43 else \
                    'GU em003_00 sound request + 4U\'s 215' if k == 13 else \
                    'converted (4U em037)'
    for k in [k for k in OWN_ORDER if k in own]:
        own_field(k)
    extra_ids = {}
    for name in EXTRA_ORDER:
        fid = FILE_ID_BASE + len(new_files)
        assert fid <= FILE_ID_LAST, 'file IDs past the allocations.toml range: widen file_ids'
        new_files.append((fid,) + extras[name])
        extra_ids[name] = fid
    for k in [k for k in OWN_LATE if k in own]:
        own_field(k)
    shots_check(img, extra_ids['shell01'], extra_ids['shell00'])
    for k in range(51):
        if k not in own and manifest[k] != -1: src_of[k] = 'shared (GU em003_00, its file ID)'

    # ---- verify before writing anything
    ents, fnotes = frenzy_arc.parent_files('em003_01', ents)      # last: the asserts above compare with GU's files
    notes += fnotes
    arc = arcpack.build(ents)
    ver, back = arcpack.read(arc)
    assert ver == 0x11 and len(back) == len(ents)
    assert len({(p, t) for p, t, _ in back}) == len(back), 'duplicate entries'
    present = {(phash(p), t) for p, t, _ in back}
    for fid, p, t in new_files:
        assert (phash(p), t) in present, p
    for k in range(51):
        if manifest[k] != -1 and manifest[k] < FILE_ID_BASE:
            assert fileid_entry(img, manifest[k]) in present, (k, hex(manifest[k]))
    for p, t, d in back:
        if p.startswith(P) and t == T['MOD']: modlib.parse(d)
        if p.startswith(P) and t == T['TEX']: tex.decode(d)
        if p.startswith(P) and t == T['LMT']:
            for o in lmt.anims(d):
                if o: lmt.blocks(d, o)

    # ---- write
    os.makedirs(os.path.dirname(OUT_ARC), exist_ok=True)
    open(OUT_ARC, 'wb').write(arc)
    fields = []
    for k in range(51):
        fid = manifest[k]
        if fid == -1:
            fields.append(dict(field=k, file_id=-1)); continue
        p, t = new_files[fid - FILE_ID_BASE][1:] if fid >= FILE_ID_BASE else ghash[fileid_entry(img, fid)]
        fields.append(dict(field=k, file_id='0x%x' % fid, path=p, type='0x%08x' % t, source=src_of[k]))
    json.dump(dict(monster='em003_01 (Red Khezu)', id='0x%x' % ALLOC['em_id'],
                   registry_index=ALLOC['registry_index'], file_id_base='0x%x' % FILE_ID_BASE,
                   file_count=len(new_files), manifest=fields,
                   files=[dict(file_id='0x%x' % f, path=p, type='0x%08x' % t, path_hash='0x%08x' % phash(p))
                          for f, p, t in new_files], notes=notes),
              open(OUT_JSON, 'w', encoding='utf-8', newline='\n'), indent=1)    # LF on every OS (.gitattributes)
    sec = portdata.Section('FILE')
    sec.u32(FILE_ID_BASE, len(new_files), *[x & 0xFFFFFFFF for x in manifest])
    for fid, p, t in new_files:
        sec.u32(phash(p), t)
    print('wrote', portdata.write_section(NAME, sec))
    print('arc: %d entries, %.1f MB -> %s' % (len(ents), len(arc) / 1e6, OUT_ARC))
    print('own file IDs 0x%x..0x%x (%d)' % (FILE_ID_BASE, FILE_ID_BASE + len(new_files) - 1, len(new_files)))
    for n in notes: print(' ', n)


if __name__ == '__main__':
    main()
