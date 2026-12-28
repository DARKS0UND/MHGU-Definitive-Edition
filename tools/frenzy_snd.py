"""frenzy_snd.py : MH4U's frenzied and Apex voices and fake-sleep sounds in GU's sound files (notes/frenzy-apex.md; issue
#100).

  add(ents) -> (ents, notes)               the arc entries with their request, bank and sound call replaced
  apex(ents, em, path) -> (ents, notes)    an Apex monster's own request, bank and voices (4U em) at path

4U plays request id + 500 for a frenzied monster when request id has attribute 5 or 12 (0x306c60, C): mostly the same
voice, pitched. GU converted the voices, not these requests (C: no GU file has one), so they are added from 4U with
their bank groups, on GU's own waves; module/frenzy.c frenzy_voice asks for them. A request that asks for 4U's common
bank is left out (Tigrex 700..706, his rocks').
Waking up or feigning sleep, 4U's sound call asks condition 96 (class pose 1 or 6) and plays request 190 and a
struggle / death voice instead of the yawn; 190 chains to 191 and 192, a quieter growl 150 and 200 later. GU dropped
the three everywhere and the condition from most calls (C).
An Apex monster (pose 9) plays request id + 700 for attributes 7 and 12 (0x306c60, C): recordings of its own, which only
the Apex ems' arcs hold. GU's files use 800..827 for something else, so they are id + APEX here, in a file of its own
beside the one it shares with its parent.
Only GU's files of the monsters 4U can frenzy change (_em4), the same way in every arc that ships them: one resource per
path is resident, the first one loaded."""
import os, re, struct

import arcpack, frenzy_arc, paths, snd4u2gu as S
from romfs import RomFS

COND_FAKE = struct.pack('<3I', 96, 0, 3)            # condition 96 is 0: skip 3 commands
FAKE_REQ = 190
APEX = 5000                                         # = module/frenzy.c APEX_VOICE
OWN = {'snd_em065_01': 90, 'em008_01': 7}           # Ash Kecha Wacha's request, Blue Yian Kut-Ku's call: 4U em


def _em4(path):
    """the 4U em whose sounds the file at path holds, or None"""
    stem = path.split('\\')[-1]
    m = re.fullmatch(r'(?:snd_)?(em\d{3})(?:_00)?', stem)
    return OWN.get(stem) or (m and frenzy_arc.SPECIES.get(m[1] + '_00'))


def _wave(path):
    """a wave's name without its monster and separators: GU renamed the files, not the sounds (Brachydios' vo_dai is
    the one it respelt)"""
    return re.sub('[_ ]', '', re.sub(r'^em\d+(_\d\d)?(_ep)?_?', '', path.split('\\')[-1].lower())).replace('vodai', 'vodie')


def _voices(req, bank, src, notes, own=None):
    """GU's request and bank with 4U's frenzied variants and fake-sleep requests; own (4U em, new path): with its Apex
    variants instead, for that path. Returns them and own's new waves {4U path: GU path}"""
    step, attrs = (700, (7, 12)) if own else (500, (5, 12))
    num = lambda i: i - step + APEX if own and step <= i < 1000 else i          # 4U request -> its number here
    new_wave = lambda p: own and p.split('\\')[3] == 'em%03d' % own[0]
    key = lambda p: p if new_wave(p) else _wave(p)
    r4 = {w[0] & 0xFFFF: w for w in S.req4_parse(src['REQ'])['ents']}
    b4, b = S.bank_parse(src['BANK']), S.bank_parse(bank)
    split = lambda x: [(r, x['ents'][r[2]:r[2] + (r[1] & 0x7FF) // 2]) for r in x['recs']]
    groups, groups4 = split(b), {r[0]: (r, es) for r, es in split(b4)}
    raw = [req[0x34 + 132 * i:0x34 + 132 * (i + 1)] for i in range(struct.unpack_from('<I', req, 8)[0])]
    gu = {struct.unpack_from('<H', e)[0]: e for e in raw}

    def build(groups):
        recs, ents = [], []
        for r, es in groups:
            recs.append(struct.pack('<HHII', r[0], r[1], len(ents), r[3]))
            ents += [p.encode('ascii') + b'\0' + struct.pack('<I', t) + a for p, t, a in es]
        return struct.pack('<4s4I', b['magic'], b['ver'], len(recs), len(ents), b['x']) + b''.join(
            recs + ents) + b['tail_raw']
    assert build(groups) == bank, 'GU bank rebuild'

    ids = [i for i in r4 if step <= i < 1000 and i - step in r4 and i - step in gu and
           (r4[i - step][17] >> 8) & 15 in attrs and r4[i][21] == 0]
    if FAKE_REQ not in gu: ids.insert(0, FAKE_REQ)      # Tidal Najarala's port has all of 4U's
    for i in ids:                       # and what they chain to
        nxt = r4[i][7] & 0xFFFF
        if nxt in r4 and num(nxt) not in gu and nxt not in ids: ids.append(nxt)
    assert not set(map(num, ids)) & set(gu), 'GU has one of the ids'
    waves = {_wave(p): p for p, _, _ in b['ents']}
    mine = {p: own[1].rsplit('\\', 1)[0] + '\\wav\\' + p.split('\\')[-1] for p, _, _ in b4['ents'] if new_wave(p)}
    waves.update(mine)
    have = {r[0]: es for r, es in groups}
    played = lambda es, i, k: [e for e in es if e[2][k] <= (r4[i][0] >> 16) & 0xFF <= e[2][k + 1]]
    names = lambda es: [key(p) for p, _, _ in es]
    group = {}                          # 4U group -> ours: its own ID, or a free one where GU's group differs
    for i in ids:
        g = r4[i][7] >> 16
        if g not in group and names(played(groups4[g][1], i, 12)) != names(played(have.get(g, []), i, 72)):
            group[g] = g if g not in have else max([*have, *groups4, *group.values()]) + 1
    new = []
    for g in group:
        r, es = groups4[g]
        es = [e for e in es if any(e in played(es, i, 12) for i in ids if r4[i][7] >> 16 == g)]
        _, f, _, x = S.bank_rec_gu(r)
        x = x & 0xFF000000 | sum(e[2][4] for e in es)        # low 24 bits: the entries' random weights (0x876b28)
        new.append(((group[g], f & ~0x7FF | 2 * len(es), 0, x),
                    [(waves[key(p)], S.TG['WAVE'], S.bank_ent_gu(a)) for p, _, a in es]))
    groups = sorted(groups + new, key=lambda x: x[0][0])

    for i in ids:
        w = r4[i]
        e = list(struct.unpack('<33I', S.req_ent_gu(w)))
        if i - step in gu:              # GU's base entry (Capcom re-levelled many) with 4U's changes on it
            c0, base = struct.unpack('<33I', S.req_ent_gu(r4[i - step])), list(struct.unpack('<33I', gu[i - step]))
            for k in range(33):
                if k in (9, 10) and min(map(S.u2f, (e[k], c0[k], base[k]))) > -90:
                    base[k] = S.f2u(S.u2f(base[k]) + S.u2f(e[k]) - S.u2f(c0[k]))
                elif k in (0, 7) or e[k] != c0[k]:
                    base[k] = e[k]
            e = base
        nxt = w[7] & 0xFFFF             # 4U Zinogre's 655 names a request 4U lacks
        e[7] = group.get(w[7] >> 16, w[7] >> 16) << 16 | (num(nxt) if num(nxt) in gu or nxt in ids else 0xFFFF)
        e[0] = e[0] & ~0xFFFF | num(i)
        gu[num(i)] = struct.pack('<33I', *e)
    raw += [gu[num(i)] for i in ids]
    n = len(raw)
    strs = S.reqgu_strings(req)
    if own: strs[0] = own[1]
    stab = 0x34 + 132 * n
    blob = b''.join(x.encode('ascii') + b'\0' for x in strs)
    offs = [stab + 4 * len(strs) + sum(len(x) + 1 for x in strs[:k]) for k in range(len(strs))]
    end = (stab + 4 * len(strs) + len(blob) + 15) // 16 * 16
    out = req[:8] + struct.pack('<I', n) + req[12:0x20] + struct.pack('<5I', stab, end, end, end, end) + b''.join(
        raw) + struct.pack('<%dI' % len(strs), *offs) + blob
    notes.append('sound: + 4U requests %s, bank groups %s (4U\'s %s, %d entries)' % (
        ids, sorted(group.values()), sorted(group), sum(len(es) for _, es in new)))
    used = {p for _, es in new for p, _, _ in es}
    return out + bytes(end - len(out)), build(groups), {p: g for p, g in mine.items() if g in used}


def _call(call, call4, notes):
    """GU's sound call with 4U's condition 96 back at 4U's frames, in front of the sound GU kept"""
    recs = S.call_records(call)
    assert S.call_bytes(call, recs) == call, 'GU sound call rebuild'
    at = {}
    for k, _, frames in recs: at.setdefault(k, frames)
    done = []
    for k, _, frames in S.call_records(call4):
        for frame, cmds in frames.items():
            i = [j for j, c in enumerate(cmds) if c[:1] == b'\x40' and c.endswith(COND_FAKE)]
            if not i or any(c.endswith(COND_FAKE) for c in at[k][frame]): continue
            cond, normal, end, fake = cmds[i[0]:]
            gu = at[k][frame][-1]               # its play command, GU's own parameters (Rathalos 18 / 6)
            assert gu[:18] == normal[:18], ('GU sound call record %d frame %d' % (k, frame))
            at[k][frame] = at[k][frame][:-1] + [cond, gu, end, fake]
            done.append((k, frame))
    if done: notes.append('sound: 4U\'s fake-sleep condition back in the call at %s' % done)
    return S.call_bytes(call, recs)


def _src(em):
    """4U's sound files of em: (kind, path or None) -> (path, data)"""
    ents4 = arcpack.read(open(os.path.join(paths.DUMP_4U, 'romfs', 'data', 'em%03d.arc' % em), 'rb').read())[1]
    return lambda kind, path=None: next((q, x) for q, u, x in ents4 if u == S.T4[kind] and path in (None, q))


def apex(ents, em, path):
    """ents: its parent's own arc entries (without add's variants, which an Apex does not play)"""
    notes = []
    first = _src(em)
    q, req4 = first('REQ')
    have = {(p, t): d for p, t, d in ents}
    (base, req), = [(p, d) for (p, t), d in have.items() if t == S.TG['REQ'] and p.startswith('sound\\')]
    req, bank, waves = _voices(req, have[base, S.TG['BANK']], dict(REQ=req4, BANK=first('BANK', q)[1]), notes, (em, path))
    return [(g, S.TG['WAVE'], S.gu_wave(S.madp_parse(first('WAVE', p)[1]))) for p, g in waves.items()] + [
        (path, S.TG['BANK'], bank), (path, S.TG['REQ'], req)], notes


def add(ents):
    notes, out = [], {}
    have = {(p, t): d for p, t, d in ents}
    for p, t, d in ents:
        em = _em4(p) if t in (S.TG['BANK'], S.TG['CALL']) else None
        if not em: continue
        first = _src(em)
        if t == S.TG['CALL']:
            out[p, t] = _call(d, first('CALL')[1], notes)
            continue
        k = p, S.TG['REQ']              # same path. A port on its own sounds keeps its parent's bank alone
        req = have.get(k) or next(x for q, u, x in arcpack.read(RomFS(paths.GU_ROMFS).read(
            '/nativeNX/arc/enemy/%s.arc' % p[-8:]))[1] if (q, u) == k)
        q, req4 = first('REQ')
        out[k], out[p, t], _ = _voices(req, d, dict(REQ=req4, BANK=first('BANK', q)[1]), notes)
    return [(p, t, out.get((p, t), d)) for p, t, d in ents], notes
