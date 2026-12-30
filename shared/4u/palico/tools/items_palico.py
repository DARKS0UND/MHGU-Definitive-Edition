"""items_palico.py : the palico entry's appended items (allocations.toml [[shared]] palico items): the scraps the
ported weapons give (GU's rule: notes/gear-weapons.md "Scraps", tools/weapons4u.py scrap families) -> data file
sections TBLA + TXTA of shared/4u/palico/gen/palico.bin (tools/portdata.py, notes/items-append.md).
  items_palico.py          write the sections
  items_palico.py show     print them only
First 4U 1696 Monoblos Scrap+ (items4u.Materials: 4U's record values and text, GU's scrap category value 1), then the
families of the mod's own (SCRAPS): GU has no family for a subspecies and 4U no G-rank ("Heavy") tier, so each port gets
its own (the maintainer's decision, 2026-12-14). Record: GU's scrap of that tier of the base family (the row's template:
type, rarity, carry, flags, category value, price, icon; the Desert Seltas: the Seltas Queen's, GU's only Seltas family;
Monoblos, Dalamadur, Gogmazios, without a GU family: Diablos') with the family's own colour, as GU gives its variant
families (Dreadking 14 against Rathalos 1, C.Fatalis 1 against Fatalis 10): the colour of 4U's scrap of that monster
where 4U has one (Monoblos 0, Dalamadur 10, Gogmazios 3), else the one most of the port's 4U materials have (4U's
Dalamadur and Gogmazios scraps follow that rule); its categories (+0x1c) the port's at the tier's rank, + High and Heavy
G (items4u.category_types: a base species' without its family category, as GU's scraps; Shah's Dalamadur's).
Shah Dalamadur's family: the Dalamadur weapons whose recipe holds a Shah material give it (tools/weapons4u.py
SCRAP_VARIANT; the maintainer's decision, 2026-12-14).
Names (lang/ [text] itemData.<2 x id>): GU's base-family pattern with the port's 4U name; where longer than GU's longest
scrap name in that language (English: 22 characters, the maintainer's rule), shortened as GU shortens its own:
English 4U's short form (B.Gravios) and Hvy (GU's Hvy Great Jaggi Scrap); French a cut qualifier (GU: Fatalis anc);
German the words run together, then the qualifier's initial (GU: SchwerSeltasKöniginRest, Schwerer K. Fatalis-Rest);
Italian pes. / p., then a cut qualifier (GU: Scarto Seltas regina p.); Spanish a cut qualifier (GU: Fatalis Carm.).
Descriptions: the template's, every language. Chinese from lang/zh_*.toml (itemData.<2 x id>, .<2 x id + 1>).
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import paths
sys.path.insert(0, paths.GU_PY)
import alloc, gear4u, items4u, portdata, translate
from items4u import EXE, text_4u
from romfs import RomFS

NAME = 'palico'
MONOBLOS_PLUS_4U, SCRAP_CATEGORY = 1696, 1
LIMIT = dict(eng=22, fre=26, ger=25, ita=25, spa=24)
# (entry, tier: '+' GU rarity 4..7 / 'H' 8..10, template GU item, colour), registry order
SCRAPS = (
    ('gogmazios', 'H', 2442, 3),
    ('tigerstripe_zamtrios', 'H', 2295, 4),
    ('dalamadur', 'H', 2442, 10),
    ('shah_dalamadur', 'H', 2442, 1),
    ('stygian_zinogre', '+', 2389, 10),
    ('stygian_zinogre', 'H', 2390, 10),
    ('black_gravios', '+', 2367, 10),
    ('black_gravios', 'H', 2368, 10),
    ('monoblos', 'H', 2442, 0),
    ('tidal_najarala', 'H', 2300, 6),
    ('shrouded_nerscylla', 'H', 2320, 5),
    ('desert_seltas', 'H', 2323, 9),
    ('desert_seltas_queen', 'H', 2323, 2),
    ('black_diablos', 'H', 2442, 10),
    ('blue_yian_kut_ku', '+', 2215, 3),
    ('blue_yian_kut_ku', 'H', 2216, 3),
    ('red_khezu', '+', 2348, 8),
    ('red_khezu', 'H', 2349, 8),
    ('purple_gypceros', '+', 2220, 5),
    ('purple_gypceros', 'H', 2221, 5),
    ('pink_rathian', '+', 2371, 8),
    ('pink_rathian', 'H', 2372, 8),
    ('azure_rathalos', '+', 2380, 3),
    ('azure_rathalos', 'H', 2381, 3),
    # issue #82's ports (2026-12-15), the same rules; the tiers their gear needs (Dah'ren Mohran's plain and "+": 4U's
    # own, its package's; Great Jaggi: GU's family, tools/weapons4u.py SCRAP_FAMILY)
    ('emerald_congalala', '+', 2243, 2),
    ('emerald_congalala', 'H', 2244, 2),
    ('berserk_tetsucabra', 'H', 2287, 2),
    ('ash_kecha_wacha', 'H', 2252, 0),
    ('plum_daimyo_hermitaur', 'H', 2305, 5),
    ('rusted_kushala_daora', 'H', 2468, 10),
    ('dahren_mohran', 'H', 2442, 1),
    ('oroshi_kirin', '+', 2464, 5),
    ('oroshi_kirin', 'H', 2465, 5),
    ('white_monoblos', 'H', 2442, 0),
    ('brute_tigrex', '+', 2428, 10),
    ('brute_tigrex', 'H', 2429, 10),
    ('molten_tigrex', '+', 2428, 1),
    ('molten_tigrex', 'H', 2429, 1),
)
TIER_RARITY = {'+': 6, 'H': 8}                  # GU's scrap rarity of each tier (its templates', checked)


def families():
    """{entry: {tier: GU item ID}} of the palico items (tools/weapons4u.py scrap_family): Monoblos Scrap+ and SCRAPS"""
    first = alloc.data_entry(NAME)['items'][0]
    out = {'monoblos': {'+': first}}
    for k, (entry, tier, _, _) in enumerate(SCRAPS):
        out.setdefault(entry, {})[tier] = first + 1 + k
    return out


def scraps(R, first):
    """SCRAPS' records from item `first` on and their [name, description] strings per language (items4u.LANGS)"""
    d = gear4u.gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))['table\\itemData']
    desc = {lang: gear4u.gmd(gear4u.gu_arc(R.read('/nativeNX/%s/arc/resident_%s.arc' % (lang, lang)))[
        '%s\\table\\itemData_%s' % (lang, lang)]) for lang in items4u.LANGS}
    recs, strs = bytearray(), [[] for _ in items4u.LANGS]
    for k, (entry, tier, tpl, col) in enumerate(SCRAPS):
        names = [translate.own(lang, 'text', 'itemData.%d' % (2 * (first + k))) for lang in items4u.LANGS]
        r = bytearray(d[8 + items4u.ITEM_FILE_REC * tpl:8 + items4u.ITEM_FILE_REC * (tpl + 1)])
        assert struct.unpack_from('<I', r, 0)[0] == tpl and r[0x10] == 49 and r[5] + 1 == TIER_RARITY[tier], \
            '%s %s: GU %d is no scrap of that tier' % (entry, tier, tpl)
        for lang, nm in zip(items4u.LANGS, names):
            assert len(nm) <= LIMIT[lang], '%s %s %s: %r longer than %d' % (entry, tier, lang, nm, LIMIT[lang])
        struct.pack_into('<I', r, 0, first + k)
        struct.pack_into('<H', r, 7, first + k + 1)     # u16 sort (= id + 1, as GU's)
        r[0x11] = col
        struct.pack_into('<8H', r, 0x1c, *items4u.category_types(entry, 1 if tier == '+' else 2, True))
        recs += r
        for l, lang in enumerate(items4u.LANGS):
            strs[l] += [names[l], desc[lang][2 * tpl + 1]]
        print('item %d (appended) %s %s <- GU %d %s, colour %d' % (first + k, entry, tier, tpl, desc['eng'][2 * tpl],
                                                                 col))
    return bytes(recs), strs


def main():
    R = RomFS(paths.GU_ROMFS)
    exe = open(EXE, 'rb').read()
    text = {lang: text_4u(lang) for lang in items4u.LANGS}
    first, last = alloc.data_entry(NAME)['items']
    assert last - first == len(SCRAPS), 'allocations.toml palico items != Monoblos Scrap+ + SCRAPS'
    m = items4u.Materials.__new__(items4u.Materials)   # its __init__ wants the whole range for its list: one item
    m.items, m.decos, m.gu_first = [(MONOBLOS_PLUS_4U, SCRAP_CATEGORY)], [], first
    m.name = 'monoblos'                                 # its categories' (items4u.category_types)
    tbla, txta = m.append_sections(exe, text, R)
    t, x = portdata.decode('TBLA', tbla.bytes())[0], portdata.decode('TXTA', txta.bytes())[0]
    recs, strs = scraps(R, first + 1)
    t['records'] = bytes.fromhex(t['records']) + recs
    t['cls'] = tuple(t['cls'])
    out = [portdata.tbla([t]), portdata.txta([(x['gmd'], x['base'], [a + b for a, b in zip(x['text'], strs)])])]
    if sys.argv[1:] == ['show']:
        for s in out: print(s.tag, portdata.decode(s.tag, s.bytes()))
        return
    for s in out: print('wrote', portdata.write_section(NAME, s))


if __name__ == '__main__':
    main()
