"""items3u.py : MH3U's items, their text, and a monster's carves and rewards, for the monsters' item and carve tools
(tools/items4u.py makes the data file sections, tools/hagi4u.py the carve files).

  python3 tools/items3u.py EM [EM ...]    the carves, shiny drops and rewards of these 3U monsters (by em number)

Tables of the EUR 3DS code (C, 2026-12-31):
- items: 20-byte records {u8 type, rarity - 1, ?, carry limit, icon, colour, u16 sort, u32 0, buy, sell}. Of the 616
  items that 3U and GU name alike, 556 have both prices equal; the colour numbers are the same, the icons are not
  (ICONS: what those items show in GU).
- carves and shiny drops: one pointer list per rank, a table = {u8 chance %, u8 count (0 = 1), u16 item} closed by
  0xffff. A monster's carve points name their base in the list (CARVE_POINTS: 16-byte records, u16 +0); its shiny drop
  is SHINY entries further, as Rathian's, Rathalos' and his (S).
- rewards: one pointer list per rank, a table = {u16 item, u8 count, u8 chance %} closed by item 0. CAPTURE [em] is the
  index of the monster's capture reward (0x631510), the part breaks follow by their group; EXTRA [em] is the last one,
  paid for a monster that came into the quest (0x62eee0).
"""
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arcpack, items4u, quest3u                    # noqa: E402
from quest3u import BASE, code                      # noqa: E402,F401

ITEMS = 0xB92A78
CARVES = (0xC1F610, 0xC1FDF8, 0xC205E0)             # Low, High, G Rank
CARVE_POINTS, SHINY = 0xC21D98, 202
REWARDS = (0xC21F9C, 0xC222C8, 0xC225F4)
CAPTURE, EXTRA = 0xB0544A, 0xB054F6
RANKS = ('low', 'high', 'G')
ICONS = {10: 13, 11: 14, 24: 12, 28: 9}             # feather, beak, scale, stone


def text_3u(lang):
    """{list: strings} of one language, line breaks as 4U's readers give them: Item00 (names), ItemDetail by item
    number, Monster by em number, the gear's by its number"""
    with open(os.path.join(quest3u.ROMFS, 'arc', 'ID', 'ID_res_%s.arc' % lang), 'rb') as f:
        ents = arcpack.read(f.read())[1]
    return {n.split('\\')[-1][:-len(lang) - 1]: [x.replace('\r\n', '\n') for x in quest3u.gmd_texts(d)]
            for n, _, d in ents if d[:4] == b'GMD\0' and n.endswith('_' + lang)}


def item_3u(m, k, kind=0):
    """3U item k as items4u.item_4u gives 4U's: (rarity, GU icon, colour, sell, buy)"""
    t, rare, _, carry, icon, col, _, _, buy, sell = struct.unpack_from('<6BHIII', m, ITEMS + 20 * k - BASE)
    assert t == kind and carry == 99, 'unexpected 3U item record %d' % k
    return rare + 1, ICONS[icon], col, sell, buy


def _carve(m, rank, i):
    a, out = struct.unpack_from('<I', m, CARVES[rank] + 4 * i - BASE)[0], []
    while a:
        x, item = struct.unpack_from('<HH', m, a - BASE)
        if x == 0xFFFF: break
        out.append((x >> 8 or 1, x & 0xFF, item))
        a += 4
    return out


def carves(m, em, point=0):
    """({rank: rows} of a carve point, {rank: rows} of the shiny drop), a row = (count, chance %, 3U item)"""
    points, = struct.unpack_from('<I', m, CARVE_POINTS + 4 * em - BASE)
    base, = struct.unpack_from('<H', m, points + 16 * point - BASE)
    return tuple({r: _carve(m, k, base + shift) for k, r in enumerate(RANKS)} for shift in (0, SHINY))


def rewards(m, em, rank):
    """the monster's reward tables at a rank (0 Low, 1 High, 2 G): [capture, break group 1, .., extra monster], rows as
    the carves'"""
    first, last = (struct.unpack_from('<h', m, t + 2 * em - BASE)[0] for t in (CAPTURE, EXTRA))
    assert 0 <= first < last, '3U monster %d has no rewards' % em
    out = []
    for i in range(first, last + 1):
        a, rows = struct.unpack_from('<I', m, REWARDS[rank] + 4 * i - BASE)[0], []
        while struct.unpack_from('<H', m, a - BASE)[0]:
            item, n, c = struct.unpack_from('<HBB', m, a - BASE)
            rows.append((n, c, item))
            a += 4
        assert sum(r[1] for r in rows) == 100, (em, rank, i, rows)
        out.append(rows)
    return out


class Materials(items4u.Materials):
    """items4u.Materials with 3U item numbers. A port of a 3U monster has its Low Rank materials too: GU's rank of a
    material by its rarity (Rathalos Scale 4 Low, Scale+ 6 High, Shard 8 G)"""
    game, record = '3U', staticmethod(item_3u)
    rank = staticmethod(lambda rare: 2 if rare >= 7 else 1 if rare >= 5 else 0)


def main():
    m, name = code(), text_3u('eng')['Item00']
    if not sys.argv[1:]: sys.exit(__doc__)
    show = lambda rows: ', '.join('%s x%d %d%%' % (name[item], n, c) for n, c, item in rows)
    for em in map(int, sys.argv[1:]):
        for what, by_rank in zip(('carve', 'shiny'), carves(m, em)):
            for r, rows in by_rank.items(): print(em, what, r, show(rows))
        for k, r in enumerate(RANKS):
            for g, rows in enumerate(rewards(m, em, k)): print(em, 'reward %d' % g, r, show(rows))


if __name__ == '__main__':
    main()
