"""editor_export.py : the items and gear one PUBLISHED release adds, for MHGU_Editor's asset pack (its
tools/build_assets.py takes the output as 4th argument: names, icons, rarity of the added IDs).

  editor_export.py RELEASE [OUT [ZIPS]]   RELEASE like 3.1.1; OUT default dump/editor/mhgu-de-<RELEASE>.json; ZIPS a
                   folder with the release's zips, read instead of the published ones (every file is still checked
                   against the published manifest's sha256)

Only what players have: manifest.json (schema 3 or 4, 4.0.0 and later) of the release v<RELEASE> of release.REPO, and
core's data files read in place from the release's zip(s) by HTTP ranges (a draft's assets can't be downloaded
without signing in), each checked against that manifest's sha256. Nothing of this tree is read, so local builds and
unreleased packages never get in.
The output holds game text (4U names): it stays in dump/, never commit it.

Output (JSON):
  release, langs   the release; the text languages of the lists below (portdata.TEXT_LANGS)
  items            [{id, rarity, icon, colour, names: [per language]}]: the ITEM sections, GU's DUMMY slots the mod
                   fills (items.c: carry 99)
  tables           {GU table path: [[base, record size, hex records], ...]} by base: the TBLA blocks appended to the
                   tables the editor reads
  texts            {GMD name: [[base, [[string, ...] per language]], ...]} by base: the TXTA strings appended to
                   their texts
  quests           [[list index, quest ID], ...]: the quest list entries that are the mod's (the manifest's
                   save_format), which its save files split by
  quest_info       [{id, star, type, titles: [per language]}]: each of those quests' questData (.ext +0x12 star,
                   +0x10 type) and board title (its questData GMD's entry 0), from the packages' files (none for a
                   quest the mod dropped, whose list entry stays)
  monsters         [{file, name: {entry, names}, note: {list, unlock, after}}]: the data files' NAME and NOTE
                   sections (a ported monster's monsterName entry and Hunter's Notes record)
  fills            {GMD name: {string index: [per language, Western ones only]}}: GU's blank strings (DUMMY or @) the
                   mod fills in (TXTD: MHXX's collaboration items and gear, at GU's own IDs)
  events           [{id, titles: [per language, Western ones only]}]: the event quests the mod serves (EVTQ), at
                   GU's own quest list entries
"""
import hashlib, io, json, os, re, struct, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arcpack, paths, portdata, quest4u, release

DATA = 'romfs/nativeNX/mhgu_de/'
# the GU tables and texts MHGU_Editor's build_assets.py reads names, icons, rarity and slots from
TABLES = re.compile(r'table\\(itemData|armorSeriesData|decoData|weapon\d\d(BaseData|LevelData)|ot(Weapon|Armor)(Data|Create)'
                    r'|weaponCreateW\d\d|armorCreateA\d\d|decoCreate)')
TEXTS = re.compile(r'itemData|armorSeriesData|weapon\d\dMsgData|ot(Weapon|Armor)Data|monsterName')
QUEST_EXT = re.compile(r'romfs/nativeNX/loc/quest/questData/questData_(\d+)\.ext')


def url(rel, name):
    return 'https://github.com/%s/releases/download/v%s/%s' % (release.REPO, rel, name)


def fetch(u, rng=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'Range': 'bytes=%d-%d' % rng} if rng else {}),
                                    timeout=60) as r:
            d = r.read()
    except OSError as e:
        sys.exit('%s: %s (is the release published?)' % (u, e))
    if rng and (r.status != 206 or len(d) != rng[1] - rng[0] + 1):
        sys.exit('%s: no byte range %d-%d (HTTP %d, %d bytes)' % (u, *rng, r.status, len(d)))
    return d


class Remote(io.RawIOBase):
    """a release zip read in place by HTTP ranges: the export needs well under 1 MB of a zip of over 1 GB"""
    def __init__(self, u, size):
        self.u, self.size, self.pos = u, size, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = (off, self.pos + off, self.size + off)[whence]
        return self.pos

    def readinto(self, b):
        n = min(len(b), self.size - self.pos)
        if n <= 0:
            return 0
        b[:n] = fetch(self.u, (self.pos, self.pos + n - 1))
        self.pos += n
        return n


def sha(b):
    return hashlib.sha256(b).hexdigest()


def blocks(found, what):
    """found {key: [(base, ...)]} sorted by base; each block must start where the one before ends"""
    for k, v in found.items():
        v.sort(key=lambda b: b[0])
        for a, b in zip(v, v[1:]):
            assert b[0] == a[0] + a[1], '%s %s: block at %d after %d + %d' % (what, k, b[0], a[0], a[1])
    return found


def main(rel, out, local=None):
    m = json.loads(fetch(url(rel, 'manifest.json')))
    if m.get('schema') not in (3, 4):     # 4 adds only the core's mod.json
        sys.exit('manifest.json of v%s: schema %s, not 3 or 4 (release 4.0.0 and later)' % (rel, m.get('schema')))
    if m.get('release') != rel:
        sys.exit('manifest.json of v%s is release %s' % (rel, m.get('release')))
    fmt = m.get('save_format') or {}
    if fmt.get('version') != 1:
        sys.exit('v%s: save_format %s, not 1 (core 3.0.0 and later)' % (rel, fmt.get('version')))
    core = next(p for p in m['packages'] if p['kind'] == 'core')
    zips = [zipfile.ZipFile(os.path.join(local, z['name']) if local else
                            io.BufferedReader(Remote(url(rel, z['name']), z['size']), 1 << 16)) for z in m['zips']]

    def zread(f):
        name = release.MOD_NAME + '/' + f['path']
        d = next(z for z in zips if name in z.NameToInfo).read(name)
        if sha(d) != f['sha256']:
            sys.exit('%s: sha256 differs from the manifest' % f['path'])
        return d

    items, tables, texts, monsters, fills, events = [], {}, {}, [], {}, []
    for f in (f for f in core['files'] if f['path'].startswith(DATA) and f['path'].endswith('.bin')):
        d = zread(f)
        # portdata reads a path: the release's data files are kept beside the output
        p = os.path.join(os.path.dirname(out), 'v' + rel, os.path.basename(f['path']))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as t:
            t.write(d)
        h, secs = portdata.read(p)
        nl = portdata.nlangs(h)
        assert nl == len(portdata.TEXT_LANGS), '%s: data file format %d' % (f['path'], h['format'])
        mon = {}
        for tag, b in secs:
            if tag in ('NAME', 'NOTE'):
                mon[tag.lower()] = portdata.decode(tag, b, nl)
            elif tag == 'ITEM':
                s = portdata.decode(tag, b, nl)
                items += [dict(id=r[0], rarity=r[1], icon=r[2], colour=r[3], names=[s['text'][l][i][0] for l in range(nl)])
                          for i, r in enumerate(s['items'])]
            elif tag == 'TBLA':
                for t in portdata.decode(tag, b, nl):
                    if TABLES.fullmatch(t['path']):
                        # level rows wait for their sharpness / rapid-fire rows, which a working install appends
                        ok = portdata.TBL_NEEDS_KIREAJI | portdata.TBL_NEEDS_RAPIDSHOT
                        assert not t['flags'] & ~ok, '%s: %s flags %d' % (f['path'], t['path'], t['flags'])
                        tables.setdefault(t['path'], []).append((t['base'], t['count'], t['rec_bytes'], t['records']))
            elif tag == 'TXTD':
                for t in portdata.decode(tag, b, nl):
                    fills.setdefault(t['gmd'], {}).update(
                        {i: [t['text'][l][k] for l in range(len(portdata.LANGS))] for k, i in enumerate(t['index'])})
            elif tag == 'EVTQ':
                for q in portdata.decode(tag, b, nl):
                    ents = {p: x for p, _, x in arcpack.read(q['arc'])[1]}
                    events.append(dict(id=q['quest'], titles=[
                        quest4u.gmd_unpack(ents['%s\\quest\\questData\\questData_%07d_%s' % (l, q['quest'], l)])[1][0].decode()
                        for l in portdata.LANGS]))
            elif tag == 'TXTA':
                for t in portdata.decode(tag, b, nl):
                    if TEXTS.fullmatch(t['gmd']):
                        texts.setdefault(t['gmd'], []).append((t['base'], len(t['text'][0]), t['text']))
        if mon:
            monsters.append(dict(file=os.path.basename(f['path']), **mon))
    # the mod's quests: star and type from questData, the board title from its GMD, per text language
    files = {f['path']: f for pk in m['packages'] for f in pk['files']}
    quest_info = []
    for path in sorted(files):
        q = QUEST_EXT.fullmatch(path)
        if not q:
            continue
        e, qid = zread(files[path]), int(q.group(1))
        assert struct.unpack_from('<I', e, 0xC)[0] == qid, path
        gmds = ['romfs/nativeNX/%s/quest/questData/questData_%07d_%s.gmd' % (l, qid, l) for l in portdata.TEXT_LANGS]
        titles = [quest4u.gmd_unpack(zread(files[g]))[1][0].decode() for g in gmds]
        quest_info.append(dict(id=qid, star=e[0x12], type=e[0x10], titles=titles))
    # a quest of the list without files is one the mod dropped after shipping it: a placeholder keeps its index
    assert {q['id'] for q in quest_info} <= {i for _, i in fmt['quests']}, 'quest files not in save_format'
    ids = [i['id'] for i in items]
    assert len(ids) == len(set(ids)), 'an item slot filled twice'
    blocks(tables, 'table')
    blocks(texts, 'text')
    res = dict(release=rel, langs=list(portdata.TEXT_LANGS), items=sorted(items, key=lambda i: i['id']),
               tables={k: [[b, r, h] for b, _, r, h in v] for k, v in tables.items()},
               texts={k: [[b, t] for b, _, t in v] for k, v in texts.items()}, quests=fmt['quests'],
               quest_info=quest_info, monsters=monsters,
               fills=fills, events=events)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    print('v%s: %d item slots, %d tables, %d texts, %d quests, %d monsters -> %s'
          % (rel, len(items), len(tables), len(texts), len(fmt['quests']), len(monsters), out))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not 1 <= len(a) <= 3 or not re.fullmatch(r'\d+\.\d+\.\d+(-pre\.\d+)?', a[0]):
        sys.exit(__doc__)
    main(a[0], a[1] if len(a) > 1 else os.path.join(paths.DUMP, 'editor', 'mhgu-de-%s.json' % a[0]),
         a[2] if len(a) > 2 else None)
