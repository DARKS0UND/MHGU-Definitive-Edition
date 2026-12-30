"""korean.py : the mod's text for the Korean fan patch (issue #128, module/korean.c), nativeNX/mhgu_de/*.ko, from
lang/ko.toml:

  <entry>.ko   <entry>.bin (portdata.py) with the Korean text in English's place; the module loads it instead
  quests.ko    u32 n, n x {u32 quest ID, u32 text[7]} by ID (translate.QUEST_FIELDS; 0 = none, the game's stays), strings

module/build.py install and tools/release.py write them from the data files they ship, each time: a change of
lang/ko.toml needs no repack, quest build or package version. Without lang/ko.toml there are none, and the module never
looks for Korean.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import alloc, paths, portdata, translate


def korean(table, key, en):
    return translate.text('ko', table, key) or en


def section(name, tag, b):
    """a data file's section with the Korean text in English's place (language 0)"""
    nl = len(portdata.TEXT_LANGS)
    if tag == 'TXTA':
        ts = portdata.decode(tag, b, nl)
        for t in ts:
            t['text'][0] = [korean('monsters', name, en) if t['gmd'] == 'monsterName' else   # portdata.name_section
                            korean('text', '%s.%d' % (t['gmd'], t['base'] + i), en) if en else en
                            for i, en in enumerate(t['text'][0])]
        return portdata.txta([(t['gmd'], t['base'], t['text']) for t in ts], portdata.TEXT_LANGS).bytes()
    s = portdata.Section(tag)
    if tag == 'NAME':
        d = portdata.decode(tag, b, nl)
        s.u32(d['entry'])
        for n in [korean('monsters', name, d['name'][0])] + d['name'][1:]: s.str(n)
        return s.bytes()
    if tag == 'ITEM':
        d = portdata.decode(tag, b, nl)
        n = len(d['items'])
        s.raw(b[:4 + portdata.ITEM_REC * n])
        for l, texts in enumerate(d['text']):
            for r, (nm, ds) in zip(d['items'], texts):
                s.str(nm if l else korean('items', '%d.name' % r[0], nm))
                s.str(ds if l else korean('items', '%d.desc' % r[0], ds))
        return s.bytes()
    return b


def quests():
    ids = {}
    for key in translate.load('ko')['quests']:
        qid, field = key.split('.')
        ids.setdefault(int(qid), {})[field] = translate.text('ko', 'quests', key)
    s = portdata.Section('QTXT')
    s.u32(len(ids))
    for qid in sorted(ids):
        s.u32(qid)
        for f in translate.QUEST_FIELDS:
            if ids[qid].get(f): s.str(ids[qid][f])
            else: s.u32(0)
    return s.bytes()


def build(out):
    """write the files to folder out; their names"""
    if not translate.load('ko'): return []
    files, pool = {'quests.ko': quests()}, 0
    for m in alloc.data_entries():
        hdr, secs = portdata.read(os.path.join(paths.gen(m['name']), m['name'] + '.bin'))
        d = portdata.container(m['name'], hdr['version'], hdr['em_id'],
                               [(tag.encode(), section(m['name'], tag, b)) for tag, b in secs])
        files[m['name'] + '.ko'] = d
        pool += (len(d) + 15) & ~15
    if pool > alloc.DATA_POOL + alloc.KOREAN_POOL:
        sys.exit('Korean data files: %d bytes do not fit the module\'s pool of %d + %d: raise tools/alloc.py KOREAN_POOL'
                 % (pool, alloc.DATA_POOL, alloc.KOREAN_POOL))
    for n, d in files.items():
        with open(os.path.join(out, n), 'wb') as f: f.write(d)
    print('Korean: %d data files, %d of %d bytes; quests.ko %d bytes' % (
        len(files) - 1, pool, alloc.DATA_POOL + alloc.KOREAN_POOL, len(files['quests.ko'])))
    return sorted(files)
