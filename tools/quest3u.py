"""quest3u.py : MH3U's quests: the quest files, the small monsters of each and the extra monsters a quest can bring.

  python3 tools/quest3u.py EM [EM ...]    every quest that hunts or can bring one of these 3U monsters (by em number)

Field order from the game's loaders (EUR 3DS code, C): quest files 0x15bc4c, small monsters (quest/btl) 0x3cb888, extra
monsters 0x62b724 (they are not in the quest file: its `extra` byte picks a list in the code). The 38 event quests come
from the extdata of dump/3u/extdata (notes/3u-formats.md). They and the arena challenges (6xxxx) hold their small
monsters in the quest file, then the arena's five fixed equipment sets, which are not read here.
"""
import functools, glob, os, struct, sys

import unicorn
from unicorn import arm_const

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack, paths                               # noqa: E402

ROMFS = os.path.join(paths.DUMP_3U, '3ds', 'romfs')
CODE, BASE, MEMORY = os.path.join(paths.DUMP_3U, '3ds', 'exefs', 'mem.bin'), 0x100000, 0xF00000
CTORS, STACK = range(0xAFE2B8, 0xAFF5D0, 4), 0x8000000    # the constructors, each as its distance from the word
EXTRA_LISTS, STARTS = 0xC27900, 0xC38348
MAPS = {1: 'Deserted Island', 2: 'Sandy Plains', 3: 'Flooded Forest', 4: 'Tundra', 5: 'Volcano', 6: 'Great Desert',
        7: 'Ruins', 8: 'Land Arena', 9: 'Land Arena', 10: 'Water Arena', 11: 'Sacred Land', 12: 'Water Arena',
        13: 'Misty Peaks', 14: 'Tower', 15: 'Tainted Sea'}
GU_EM = {1: 0x1, 6: 0x7, 7: 0x2b, 41: 0x39, 42: 0x3c, 44: 0x3e, 46: 0x37, 59: 0x25, 71: 0x52b}     # 3U em -> GU's ID,
                                                    # those used so far
PORTS = {3: 'qurupeco', 12: 'great_jaggi', 51: 'crimson_qurupeco', 62: 'pink_rathian', 64: 'azure_rathalos',
         72: 'stygian_zinogre'}                     # 3U em -> the package that is it
START_MAP = {13: 12, 25: 24}                        # the start table holds these maps under another number (0x631014)


class _Stream:
    def __init__(self, d, p=0):
        self.d, self.p = d, p

    def get(self, fmt):
        v = struct.unpack_from('<' + fmt, self.d, self.p)
        self.p += struct.calcsize('<' + fmt)
        return v if len(v) > 1 else v[0]

    def texts(self):
        """one text in the five languages (English, French, German, Italian, Spanish)"""
        out = []
        for _ in range(5):
            n = self.get('I')
            out.append(self.d[self.p:self.p + n].decode('utf-8'))
            self.p += n
        return out


def parse(d):
    """a quest file: {field: value}. `monsters`: (em, start point, type, count, seven stat bytes); `extra`: the list of
    extra monsters, 0 = none; `extra_call`: 1 when the extra monster is held back for Qurupeco's call; `class`: 0 village
    Low, 1 hub Low, 2 village High, 3 hub High, 4 G (0x637870, 0x5c547c)"""
    s, q = _Stream(d), {}
    assert s.get('4s') == b'QTDS' and s.get('I') == 5, 'not a 3U quest file (QTDS, version 5)'
    q['title'], q['number'], q['client'] = s.texts(), s.get('H'), s.texts()
    q['stars'], q['map'] = s.get('2B')
    q['text30'], q['minutes'], q['text48'], q['h5c'] = s.texts(), s.get('H'), s.texts(), s.get('3H')
    q['text64'], q['text78'], q['b8c'], q['flags'] = s.texts(), s.texts(), s.get('2B'), s.get('2I')
    rows = [s.get('11B') for _ in range(5)]
    q['monsters'] = [(r[0], r[2], r[1]) + r[3:] for r in rows if r[0]]
    q['chance'], q['chance2'], q['b221'], q['extra_max'], q['extra'], q['extra_call'] = s.get('6B')
    pairs = [(s.get('HBB'), s.get('HBB')) for _ in range(32)]
    q['items1'], q['items2'] = [a for a, _ in pairs], [b for _, b in pairs]
    q['money'], (q['rank'], q['bf6'], q['class'], q['bf8']) = s.get('5i'), s.get('4B')
    q['hfa'], q['i10c'], q['h11c'] = s.get('8H'), s.get('4I'), s.get('6H')
    q['i124'], q['h12c'], q['goals'] = s.get('2I'), s.get('H'), [s.get('IHH') for _ in range(2)]
    q['tail'], q['end'] = s.get('2H4IB'), s.p
    return q


def small(d, p=0):
    """small monsters: [(em, count, link, area, a, b, (x, y, z), yaw)] of a quest_btl file or of an event quest from p; the
    four bytes are 4U's and GU's own (GU: link 0..11 or 255, a 1 / 3 / 5, b 0..2), count 255 = endless"""
    if d[p:p + 4] == b'QTDB':
        p += 8                                      # magic, version
    s = _Stream(d, p)
    out = []
    for _ in range(s.get('I')):
        em, count, _, _, b = s.get('i'), s.get('i'), s.get('b'), s.get('I'), s.get('8B')
        out.append((em, count) + b[:4] + (s.get('3f'), int(s.get('3f')[1]) & 0xffff))
    return out


def rom_quests():
    for p in sorted(glob.glob(os.path.join(ROMFS, 'quest', 'eu', '*.quest'))):
        with open(p, 'rb') as f:
            yield os.path.basename(p)[2:7], f.read()


def event_quests():
    for k in (1, 2, 4):                             # quest3 holds none
        found = glob.glob(os.path.join(paths.DUMP_3U, 'extdata', '**', 'quest%d' % k), recursive=True)
        if not found: raise FileNotFoundError('dump/3u/extdata: no quest%d, 3U DLC extdata (CONTRIBUTING.md)' % k)
        with open(found[0], 'rb') as f:
            d = f.read()
        for o in range(0x28, len(d) - 0x200F, 0x2010):
            if d[o:o + 4] == b'QTDS':
                yield d[o + 0x2000:o + 0x2010].split(b'\0')[0].decode()[2:7], d[o:o + 0x2000]


@functools.cache
def code():
    """3U's exe and the memory behind it (byte 0 = BASE) as its static constructors leave them: they write values that
    are zero in the file, such as every start position and the offsets of the monsters' spheres. System calls are
    skipped, the tables need none"""
    with open(CODE, 'rb') as f:
        m = f.read()
    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_ARM)
    uc.mem_map(BASE, MEMORY)
    uc.mem_write(BASE, m)
    uc.mem_map(STACK, 0x10000)
    uc.reg_write(arm_const.UC_ARM_REG_C1_C0_2, 0xF << 20)          # VFP on
    uc.reg_write(arm_const.UC_ARM_REG_FPEXC, 1 << 30)
    uc.hook_add(unicorn.UC_HOOK_INTR, lambda *a: None)
    for at in CTORS:
        uc.reg_write(arm_const.UC_ARM_REG_SP, STACK + 0x10000)
        uc.reg_write(arm_const.UC_ARM_REG_LR, STACK)
        uc.emu_start(at + struct.unpack_from('<i', m, at - BASE)[0], STACK, count=2000000)
        if uc.reg_read(arm_const.UC_ARM_REG_PC) != STACK: raise ValueError('3U constructor %#x does not end' % at)
    return bytes(uc.mem_read(BASE, MEMORY))


def extras(m, n):
    """list n of the extra monsters: [(em, start point, type, weight, minimum hunter rank, stat bytes)]"""
    p, out = struct.unpack_from('<I', m, EXTRA_LISTS + 4 * n - BASE)[0], []
    while p and m[p - BASE]:
        r = struct.unpack_from('<15H', m, p - BASE)
        out.append((r[0], r[7], r[8], r[10], r[14], (r[1], r[2], r[3], r[5], r[4], r[6], r[9])))
        p += 30
    return out


def start_point(m, em, stage, point):
    """(area, (x, y, z)) of a large monster's start point on a map, None where the game has none"""
    p = struct.unpack_from('<I', m, STARTS + 4 * em - BASE)[0]
    while p and m[p - BASE] != 0xFF:
        if m[p - BASE] == START_MAP.get(stage, stage):
            r = struct.unpack_from('<I', m, p + 4 - BASE)[0] + 56 * point - BASE
            return m[r + 9], struct.unpack_from('<3f', m, r + 16)
        p += 8


def gmd_texts(d):
    """strings of a 3U GMD (tools/gulib/gmd.py reads GU's, whose header is longer), entry n = the game's text n"""
    count, _, size, _ = struct.unpack_from('<4I', d, 0x10)
    return [x.decode('utf-8') for x in d[len(d) - size:].split(b'\0')[:count]]


def monster_names():
    with open(os.path.join(ROMFS, 'arc', 'ID', 'ID_com_eng.arc'), 'rb') as f:
        ents = arcpack.read(f.read())[1]
    return gmd_texts(next(d for name, _, d in ents if name.endswith('Monster_eng')))


def main():
    try:
        want = {int(x, 0) for x in sys.argv[1:]}
    except ValueError:
        want = set()
    if not want:
        sys.exit(__doc__.strip())
    m, names = code(), monster_names()
    area = lambda *at: (start_point(m, *at) or [None])[0]
    for src in (rom_quests, event_quests):
        for no, d in src():
            q = parse(d)
            ex = extras(m, q['extra'])
            if not want & {r[0] for r in q['monsters'] + ex}:
                continue
            print('%s  stars %d  rank %d  %s  hunt: %s' % (no, q['stars'], q['rank'], MAPS[q['map']], ', '.join(
                '%s (%d) x%d, area %s' % (names[r[0]], r[0], r[3], area(r[0], q['map'], r[1]))
                for r in q['monsters'])))
            for em, point, _, weight, hr, _ in ex:
                print('       extra: %s (%d) %d %%, HR %d, area %s%s' % (
                    names[em], em, weight, hr, area(em, q['map'], point),
                    ', held for the call' if q['extra_call'] else ''))


if __name__ == '__main__':
    main()
