"""build_events.py : the MHXX events package's data sections and models from ../events.toml.

  build_events.py data      gen/EVTQ.sec (the quests) and gen/TXTD.sec (the gear's and items' text)
  build_events.py models    the gear's archives and the Guild Card images, copied from MHXX's RomFS into romfs/

A quest is GU's own loc/arc/quest/q<ID>.arc with the English text put in, packed as GU's downloads are: the zlib streams
right after the table, no 0x8000 alignment, so that it fits the 7 KB slot GU stores and sends (module/events.c). French,
German, Italian and Spanish come from lang/ (tools/translate.py); the text GU has (its Chinese, a few Italian lines) stays.
"""
import os, re, shutil, struct, sys, tomllib

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, '..', '..', '..', 'tools'))
import arcpack, modsave, paths, portdata, quest4u, translate        # noqa: E402
sys.path.insert(0, paths.GU_PY)
from gmd import gmd_strings                                         # noqa: E402
from romfs import RomFS                                             # noqa: E402

SLOT_ARC = 0x1C00 - 8 - 0x100      # a slot: u32 ID, u32 size, the archive, a 256-byte trailer (0x3aae8 copies 0x1c00)

ARC = os.path.join('nativeNX', 'arc')
BLANK = ('DUMMY', '@')             # what GU's Western text has for the content it leaves out
ULTIMATE = ('<CNTR><COL FF0000FF>== Ultimate Form ==</COL>/The coveted Ultimate Form of the/'
            '<COL FF0000FF>%s</COL>.')            # GU's sentence


def lines(s):
    return re.sub('(?<!<)/', '\r\n', s)        # not the slash of a </COL>


def in_lang(lang, table, key, en):
    """a string in a language of portdata.LANGS (English without a translation: translate.py check names it)"""
    code = {v: k for k, v in translate.LATIN.items()}.get(lang)
    return code and translate.text(code, table, key) or en


def quest_slot(rom, q):
    """(resource name, archive) of an event quest"""
    sid = '%07d' % q['id']
    ents = arcpack.read(rom.read('/nativeNX/loc/arc/quest/q%s.arc' % sid))[1]
    strs = [lines(q[k]) for k in ('title', 'client', 'description', 'other', 'objective', 'failure', 'subquest')]
    out, done = [], 0
    for path, th, data in ents:
        if th == quest4u.T_GMD and path[:3] in portdata.LANGS:
            name, old, unk = quest4u.gmd_unpack(data)
            if old[0] != b'DUMMY': sys.exit('q%s.arc: %s has a title already' % (sid, path))
            # three Italian files have an objective or a failure line: GU's own stays
            new = [in_lang(path[:3], 'quests', '%d.%s' % (q['id'], f), en) for f, en in zip(translate.QUEST_FIELDS, strs)]
            text = [n if o == b'DUMMY' else o.decode() for o, n in zip(old, new)]
            data, done = quest4u.gmd(name, text, unk), done + 1
        out.append((path, th, data))
    if done != len(portdata.LANGS): sys.exit('q%s.arc: %d Western texts, expected %d' % (sid, done, len(portdata.LANGS)))
    arc = compact(arcpack.build(out))
    if arcpack.read(arc)[1] != out: sys.exit('q%s: the packed archive does not read back' % sid)
    if len(arc) > SLOT_ARC: sys.exit('q%s: %d bytes, a slot holds %d' % (sid, len(arc), SLOT_ARC))
    return 'nativeNX\\arc\\quest\\q' + sid, arc


def compact(arc):
    """an arcpack.build archive without the padding between its table and its data"""
    n = struct.unpack_from('<H', arc, 6)[0]
    end = 0xC + 0x50 * n
    cut = struct.unpack_from('<I', arc, 0xC + 0x4C)[0] - end
    b = bytearray(arc[:end])
    for i in range(n):
        at = 0xC + 0x50 * i + 0x4C
        struct.pack_into('<I', b, at, struct.unpack_from('<I', b, at)[0] - cut)
    return bytes(b) + arc[end + cut:]


def check_split(cfg):
    """every ID here is one the save split moves out of GU's file (tools/modsave.py CUT_*): they are below GU's counts,
    so one it does not name would stay in the player's save without the mod"""
    for key, cut in (('item', modsave.CUT_ITEMS), ('armor', modsave.CUT_ARMOR), ('palico_weapon', modsave.CUT_OT_WEAPON),
                     ('palico_armor', modsave.CUT_OT_ARMOR), ('weapon', modsave.CUT_WEAPONS)):
        ids = {(e['class'], e['id']) if key == 'weapon' else e['id'] for e in cfg[key]}
        named = set(cut) if key == 'weapon' else {i for a, b in cut for i in range(a, b + 1)}
        if ids != named: sys.exit('events.toml [[%s]] and tools/modsave.py differ: %s' % (key, sorted(ids ^ named)))


def data(cfg):
    check_split(cfg)
    rom = RomFS(paths.GU_ROMFS)
    quests = [(q['id'], *quest_slot(rom, q)) for q in cfg['quest']]
    s = portdata.Section('EVTQ')
    off = 4 + 16 * len(quests)
    s.u32(len(quests))
    for qid, name, arc in quests:
        s.u32(qid, len(arc), off)
        s.str(name)
        off += (len(arc) + 3) // 4 * 4
        print('quest %d: %d bytes' % (qid, len(arc)))
    for _, _, arc in quests:
        s.raw(arc)
        s.align()
    portdata.write_section('events', s)

    text = gear_text(cfg)                        # GMD -> {string index: English}
    for gmd, strs in text.items():
        old = gu_text(rom, gmd)
        for k in strs:
            if old[k] not in BLANK: sys.exit('events.toml: %s string %d is not blank in GU' % (gmd, k))
    for key, gmd in (('card_titles', 'GC_Title_1'), ('card_backgrounds', 'GC_background')):
        old = gu_text(rom, gmd)                  # the texts, then as many hints: how each is earned
        text[gmd].update({k + len(old) // 2: 'Collaboration bonus.' for k in list(text[gmd])
                          if old[k + len(old) // 2] in BLANK})
    portdata.write_section('events', portdata.txtd([
        (g, [{k: in_lang(l, 'text', '%s.%d' % (g, k), lines(x)) for k, x in t.items()} for l in portdata.LANGS])
        for g, t in text.items()]))
    print('text: %d strings' % sum(map(len, text.values())))


def gu_text(rom, gmd):
    """GU's English strings of a table: in resident_eng.arc, or a file of its own"""
    path = '/nativeNX/eng/table/%s_eng.gmd' % gmd
    for p, _, d in arcpack.read(rom.read('/nativeNX/eng/arc/resident_eng.arc'))[1]:
        if p.split('\\')[-1] == gmd + '_eng': return gmd_strings(d)
    return gmd_strings(rom.read(path))


def resolved(entries):
    """the entries of one kind; one with same_as takes that entry's text, its names with a suffix"""
    by_id = {e['id']: e for e in entries}
    for e in entries:
        src = by_id[e.get('same_as', e['id'])]
        names, descs = (src.get('names') or [src['name']]), (src.get('descriptions') or [src['description']])
        yield e, [n + e.get('suffix', '') if n not in ('', '(None)') else n for n in names], descs


def gear_text(cfg):
    out = {}

    def put(gmd, base, strs):                    # '' = GU's own string stays
        out.setdefault(gmd, {}).update({base + i: x for i, x in enumerate(strs) if x})
    for key, gmd in (('item', 'itemData'), ('armor', 'armorSeriesData'), ('palico_weapon', 'otWeaponData'),
                     ('palico_armor', 'otArmorData'), ('palico_skill', 'ot_skl')):
        for e, names, descs in resolved(cfg[key]): put(gmd, 2 * len(names) * e['id'], names + descs)
    for e in cfg['weapon']:                      # three forms of {name, description}
        (a, b, c), (da, db) = e['names'], e['descriptions']
        put('weapon%02dMsgData' % e['class'], 6 * e['id'], [a, da, b, db, c, ULTIMATE % a])
    for key, gmd in (('card_titles', 'GC_Title_1'), ('card_backgrounds', 'GC_background')):
        out[gmd] = {int(k): x for k, x in cfg[key].items()}
    return out


def models(cfg):
    m = cfg['models']
    copy(['player/com/%s/%d' % (sex, n) for sex in 'mf' for n in m['player']] + ['otomo/mod/' + n for n in m['palico']] +
         ['weapon/%s.arc' % n for n in m['weapon']])
    # the card images are files of GU's, all the same grey picture there
    images = ['ui/gc/%02d.arc' % (int(k) + 1) for k in cfg['card_backgrounds']]
    grey = {arcpack.read(open(os.path.join(paths.GU_ROMFS, ARC, *f.split('/')), 'rb').read())[1][0][2] for f in images}
    if len(grey) != 1: sys.exit('events.toml: a card background of GU\'s is not the grey placeholder')
    copy(images, blank=True)


def copy(names, blank=False):
    """MHXX's files or folders -> romfs, as they are"""
    for f in names:
        src, dst = (os.path.join(d, ARC, *f.split('/')) for d in (paths.MHXX_ROMFS, os.path.join(PKG, 'romfs')))
        if not os.path.exists(src): sys.exit('%s: not found (an extracted MHXX 1.5.1 RomFS is needed)' % src)
        if not blank and os.path.exists(os.path.join(paths.GU_ROMFS, ARC, *f.split('/'))):
            sys.exit('%s: GU has it, nothing of GU\'s is replaced' % f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src): shutil.copytree(src, dst, dirs_exist_ok=True)
        else: shutil.copyfile(src, dst)
        print(f)


if __name__ == '__main__':
    with open(os.path.join(PKG, 'events.toml'), 'rb') as f:
        cfg = tomllib.load(f)
    {'data': data, 'models': models}[sys.argv[1]](cfg)
