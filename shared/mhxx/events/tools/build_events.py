"""build_events.py : the MHXX events package's data sections and models from ../events.toml.

  build_events.py data      gen/EVTQ.sec (the quests) and gen/TXTD.sec (the gear's and items' text)
  build_events.py models    the gear's archives and the Guild Card images, copied from MHXX's RomFS into romfs/

A quest is GU's own loc/arc/quest/q<ID>.arc with the Western text put in, packed as GU's downloads are: the zlib streams
right after the table, no 0x8000 alignment, so that it fits the 7 KB slot GU stores and sends (module/events.c). Its
text is lang/'s (tools/translate.py); what GU has (its Chinese, a few Italian lines) stays.
"""
import os, shutil, struct, sys, tomllib

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, '..', '..', '..', 'tools'))
import arcpack, modsave, paths, portdata, quest4u, translate        # noqa: E402
sys.path.insert(0, paths.GU_PY)
from gmd import gmd_strings                                         # noqa: E402
from romfs import RomFS                                             # noqa: E402

SLOT_ARC = 0x1C00 - 8 - 0x100      # a slot: u32 ID, u32 size, the archive, a 256-byte trailer (0x3aae8 copies 0x1c00)

ARC = os.path.join('nativeNX', 'arc')
BLANK = ('DUMMY', '@')             # what GU's Western text has for the content it leaves out
# events.toml's lists: their GMD and the strings of a record there (its names, then its descriptions)
GEAR = {'items': ('itemData', 2), 'armor': ('armorSeriesData', 10), 'palico_weapons': ('otWeaponData', 2),
        'palico_armor': ('otArmorData', 4), 'palico_skills': ('ot_skl', 2)}


def quest_slot(rom, qid):
    """(resource name, archive) of an event quest"""
    sid = '%07d' % qid
    ents = arcpack.read(rom.read('/nativeNX/loc/arc/quest/q%s.arc' % sid))[1]
    out, done = [], 0
    for path, th, data in ents:
        if th == quest4u.T_GMD and path[:3] in portdata.LANGS:
            name, old, unk = quest4u.gmd_unpack(data)
            if old[0] != b'DUMMY': sys.exit('q%s.arc: %s has a title already' % (sid, path))
            # three Italian files have an objective or a failure line: GU's own stays
            new = [translate.own(path[:3], 'quests', '%d.%s' % (qid, f)) for f in translate.QUEST_FIELDS]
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
    for key, cut in (('items', modsave.CUT_ITEMS), ('armor', modsave.CUT_ARMOR), ('weapons', modsave.CUT_WEAPONS),
                     ('palico_weapons', modsave.CUT_OT_WEAPON), ('palico_armor', modsave.CUT_OT_ARMOR)):
        ids = set(map(tuple, cfg[key])) if key == 'weapons' else set(cfg[key])
        named = set(cut) if key == 'weapons' else {i for a, b in cut for i in range(a, b + 1)}
        if ids != named: sys.exit('events.toml %s and tools/modsave.py differ: %s' % (key, sorted(ids ^ named)))


def data(cfg):
    check_split(cfg)
    rom = RomFS(paths.GU_ROMFS)
    quests = [(q, *quest_slot(rom, q)) for q in cfg['quests']]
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

    text = text_ids(cfg, rom)
    for gmd, ids in text.items():
        old = gu_text(rom, gmd)
        for k in ids:
            if old[k] not in BLANK: sys.exit('lang/en.toml: %s.%d is not blank in GU' % (gmd, k))
    portdata.write_section('events', portdata.txtd([
        (g, [{k: translate.own(l, 'text', '%s.%d' % (g, k)) for k in ids} for l in portdata.LANGS])
        for g, ids in text.items()]))
    print('text: %d strings' % sum(map(len, text.values())))


def gu_text(rom, gmd):
    """GU's English strings of a table: in resident_eng.arc, or a file of its own"""
    path = '/nativeNX/eng/table/%s_eng.gmd' % gmd
    for p, _, d in arcpack.read(rom.read('/nativeNX/eng/arc/resident_eng.arc'))[1]:
        if p.split('\\')[-1] == gmd + '_eng': return gmd_strings(d)
    return gmd_strings(rom.read(path))


def text_ids(cfg, rom):
    """{GMD: the string indexes of the package's records that lang/en.toml [text] fills}"""
    out = {}

    def put(gmd, ids):
        out.setdefault(gmd, []).extend(i for i in ids if translate.text('en', 'text', '%s.%d' % (gmd, i)))
    for key, (gmd, n) in GEAR.items():
        for x in cfg[key]: put(gmd, range(n * x, n * x + n))
    for c, x in cfg['weapons']:                  # three forms of {name, description}
        put('weapon%02dMsgData' % c, range(6 * x, 6 * x + 6))
    for key, gmd in (('card_titles', 'GC_Title_1'), ('card_backgrounds', 'GC_background')):
        half = len(gu_text(rom, gmd)) // 2       # the texts, then as many hints: how each is earned
        put(gmd, cfg[key] + [half + k for k in cfg[key]])
    return out


def models(cfg):
    m = cfg['models']
    copy(['player/com/%s/%d' % (sex, n) for sex in 'mf' for n in m['player']] + ['otomo/mod/' + n for n in m['palico']] +
         ['weapon/%s.arc' % n for n in m['weapon']])
    # the card images are files of GU's, all the same grey picture there
    images = ['ui/gc/%02d.arc' % (k + 1) for k in cfg['card_backgrounds']]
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
