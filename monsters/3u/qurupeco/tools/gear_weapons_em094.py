"""gear_weapons_em094.py : Qurupeco's and Crimson Qurupeco's MH3U weapons (45, 11 lines, 7 classes) as records appended
to GU's loaded weapon tables -> data file sections TBLA / TXTA / PWLF / KIRX of the qurupeco entry (gen/*-weapons.sec,
tools/portdata.py; module/gear.c). The shared rules: tools/weapons4u.py; MH3U's records: tools/gear3u.py. C = read in
code / data.

  gear_weapons_em094.py          write the sections (and check module/gear_hooks.txt holds the weapon class hooks)
  gear_weapons_em094.py show     print the per-weapon summary, the tables and the hooks; write nothing

Lines (C; check_lines asserts them against MH3U's recipes and upgrade links): the weapons made of his materials, 3U 482
to 500. GU has none of these names in any language (check_names). Crimson's weapons are branches or later steps of
Qurupeco's, so both monsters' are in this package. The first weapon of a line is forged from its MH3U create recipe, or
where MH3U only has it as an upgrade of another monster's or GU's weapon, from the materials of that upgrade; no GU
weapon record is touched. A later weapon with a create recipe of its own keeps it.
  SnS     Bone Tomahawk (from Bone Kris+) .. Qurupeco Chopper; Qurupeco's Flight, Qurupeco's Blight
  Hammer  Plume Flint (from Iron Hammer+) .. Peco Igniter; Peco Lectro (from Plume Flint) .. Lectrocution;
          Numbingbird .. Fantasia
  HBG     Tropeco Gun .. Precision Pico Peco (Pecopious Thunder: its own recipe too)
  SA      Pecospander (from Arzuros Axe) .. Qurupexspander; Sparqlepeco (from Pecospander+) .. Peco Glitz
  GL      Peco Teepee .. Thunder Ark
  Bow     Peckish Peco .. Strong Heart (Broken Heart: its own recipe too)
  HH      Qurupeco Horn .. Imperilude
OTHERS: other monsters' weapons with one of his parts as a side ingredient, and two gunlances of his parts (Duke's
Blazon, Lightning Blaze) no MH3U player can get: no create recipe, no weapon upgrades into them (C). NEXT: the upgrades
of his weapons that hold none of his materials (other monsters' weapons), not ported.
Data: MH3U's, with the attack and element of the G Rank weapons raised to GU's (gear3u.on_gu); the sharpness through
KIRX, with the nearest GU row as the fallback.
Models: MH3U's number where GU has it free, else a free one whose pl_wNN record gives the same moving parts (build.py
WEAPONS). GL 7: GU has no motion set 4 of its class, PWL_FIX gives it set 0, as MH3U moves it. DEVIATION: on GL 61 the
vent's smoke sits 9 cm off (GU's record of that number has another vent offset than MH3U's 12).
SUBSTITUTES (GU lacks the item, listed for review). Same item under another English name (C: one name in the other
languages): Screamer, Sharpened Fang, Lrg Wyvern Stone, Zin Electrofur. DEVIATIONS: Gobul -> Volvidon, GU's paralysing
monster; Baleful Gigginox -> Zinogre's claw (thunder); Sand Barioth's tusk -> Barioth's; Gracium -> Fucium Ore, a rarity
6 ore; the pleurae -> GU's one of rarity 6, or the fire sac below that.
"""
import os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', '..', 'tools'))
import build, gear3u, gear4u, items_em094, portdata, weapons4u      # noqa: E402
from gear4u import RomFS, gmd, gu_arc                               # noqa: E402

NAME = 'qurupeco'
HIS = set(range(482, 501))
# GU class, GU stand-in, MH3U IDs, first weapon forged from its upgrade recipe, later weapons with their own recipe
LINES = [(1, 29, (54, 55, 56), True, ()), (1, 29, (105, 106), False, ()),
         (2, 8, (35, 36, 37), True, ()), (2, 8, (38, 39, 40), True, ()), (2, 8, (53, 54, 55, 56, 57, 58), False, ()),
         (4, 31, (27, 28, 29, 30, 31, 32), False, (30,)),
         (8, 7, (43, 44, 45), True, ()), (8, 7, (50, 51, 52), True, ()),
         (9, 30, (80, 81, 82, 83, 84, 85), False, ()),
         (10, 31, (1, 2, 3, 4, 5), False, (4,)),
         (12, 13, (15, 16, 17, 18, 19), False, ())]
STANDINS = {1: 'Bone Kris', 2: 'Iron Hammer', 4: 'Bone Shooter', 8: 'Arzuros Axe', 9: 'Bone Gunlance',
            10: 'Kut-Ku Stave', 12: 'Metal Bagpipe'}
OTHERS = {(0, 28), (1, 124), (2, 41), (3, 69), (6, 49), (7, 6), (7, 28), (8, 20), (9, 3), (9, 117), (9, 118), (10, 24),
          (11, 24), (11, 48), (12, 5)}
NEXT = {(1, 55): [67], (1, 56): [57], (2, 35): [41], (2, 55): [59], (4, 29): [33], (8, 45): [46], (9, 81): [86],
        (12, 16): [20]}     # Lagiacrus', Rathalos' (two), Zinogre's, Brachydios', Uragaan's, Plesioth's, Nibelsnarf's
STATUS = {1: 6, 2: 7, 3: 8}             # poison, paralysis, sleep -> GU mElement
PWL_FIX = [('pl_w09', 7, 4, 0)]
SUBSTITUTES = {'Screamer': 'Screamer Sac', 'Sharpened Fang': 'Sharp Fang', 'Lrg Wyvern Stone': 'Lrg Wyvern Gem',
               'Zin Electrofur': 'Zinogre Electrofur',
               'Gobul Spike': 'Volvidon Claw', 'Gobul Spike+': 'Volvidon Claw+', 'Gobul Surspike': 'Volvidon Talon',
               'Gobul Lantern': 'Volvi Rickrack', 'Gobul Lantern+': 'Volvidon Carapace',
               'Gobul Beacon': 'Large Volvi Rickrack', 'Gobul Piel': 'Volvidon Cortex',
               'Fine Gobul Fin': 'Volvidon Cortex', 'B.Giggi Talon': 'Zinogre Hardclaw', 'Indigo Tusks+': 'Amber Fang+',
               'Gracium': 'Fucium Ore',
               'Rugged Pleura': 'Scalding Pleura+', 'Scalding Pleura': 'Flame Sac'}


class Game(gear3u.MH3U):
    def weapon(self, nn, i):
        """his weapons on GU's balance, under GU's model numbers"""
        w = gear3u.on_gu(super().weapon(nn, i))
        return dict(w, model=build.WEAPONS.get(nn, {}).get(w['model'], w['model']))


def check_lines(game):
    names, found, wrong = game.item_names, set(), []
    his = {names[k] for k in HIS}
    count = {nn: len(game.text('eng')[weapons4u.CLASS_INFO[nn][1] + 'Name']) for nn in gear3u.CLASS_TEXT}
    for nn, n in count.items():
        for i in range(1, n):
            if his & {item for item, _ in game.upgrade(nn, i) + game.create(nn, i)}: found.add((nn, i))
    ours = {(nn, i) for nn, _, ids, _, _ in LINES for i in ids}
    assert found == ours | OTHERS, (sorted(found - ours - OTHERS), sorted((ours | OTHERS) - found))
    for nn, _, ids, first_upgrade, too in LINES:
        for a, b in zip(ids, ids[1:] + (None,)):
            left = [i for i in game.next(nn, a) if i != b and (nn, i) not in ours]
            assert b is None or b in game.next(nn, a), (nn, a, b)
            if left != NEXT.get((nn, a), []): wrong.append(((nn, a), left))
        assert {i for i in ids if game.create(nn, i)} == set(too) | (set() if first_upgrade else {ids[0]}), (nn, ids)
    assert not wrong, 'NEXT: %s' % wrong


def check_models(R, game):
    """GU has a pl_wNN record, its motion set's arc and no model, sound or weapon of its own at our numbers"""
    resident = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    for nn, model in sorted({(nn, game.weapon(nn, i)['model']) for nn, _, ids, _, _ in LINES for i in ids}):
        folder, pwl = '/nativeNX/arc/weapon/w%02d/' % nn, resident['weapon\\w%02d\\pwl\\pl_w%02d' % (nn, nn)]
        assert model < struct.unpack_from('<I', pwl, 4)[0], (nn, model)
        motion = struct.unpack_from('<I', pwl, 8 + 16 * model)[0]
        motion = dict((m, to) for w, m, _, to in PWL_FIX if w == 'pl_w%02d' % nn).get(model, motion)
        assert folder + 'g%02d.arc' % motion in R.files, (nn, model, motion)
        for own in (folder + '%03d.arc' % model, folder + 'snd/%03d.arc' % model): assert own not in R.files, own
        base = weapons4u.table(resident['table\\weapon%02dBaseData' % nn], weapons4u.base_layout(nn))[1]
        assert model not in {r['mModelID'] for r in base}, (nn, model)


def check_names(R, game):
    for lang in gear4u.LANGS:
        arc, text = gu_arc(R.read('/nativeNX/%s/arc/resident_%s.arc' % (lang, lang))), game.text(lang)
        for nn, standin, ids, _, _ in LINES:
            gu = gmd(arc['%s\\table\\weapon%02dMsgData_%s' % (lang, nn, lang)])
            mine = {text[weapons4u.CLASS_INFO[nn][1] + 'Name'][i] for i in ids}
            assert len(mine) == len(ids) and not mine & set(gu), (lang, nn, mine & set(gu))
            assert lang != 'eng' or gu[6 * standin] == STANDINS[nn], (nn, standin, gu[6 * standin])


def kire_near(resident, game, rows):
    """{MH3U sharpness row: the nearest GU row} of the rows GU has none equal to"""
    gu = weapons4u.table(resident['table\\kireajiData'], weapons4u.KIRE)[1]
    near = lambda v: min(range(len(gu)), key=lambda r: (sum(abs(gu[r][k] - v[k]) for k in v), r))
    return {i: near(game.kire(i)) for i in rows if game.kire(i) not in gu}


def spec(R):
    game = Game()
    check_lines(game)
    check_models(R, game)
    check_names(R, game)
    resident = gu_arc(R.read('/nativeNX/loc/arc/resident.arc'))
    classes, rows = [], []
    for nn, standin, ids, first_upgrade, too in LINES:
        weapons = [game.weapon(nn, i) for i in ids]
        c = dict(nn=nn, standin=standin, ids4u=ids, first_upgrade=first_upgrade, create_too=too)
        if nn == 10:
            kyoku, = {w['kyoku'] for w in weapons}
            c['bow'] = dict(kyoku=kyoku)
        classes.append(c)
        rows += [w['sharp'] for w in weapons if 'sharp' in w and w['sharp'] not in rows]
    return dict(name=NAME, game=game, materials=[items_em094.materials(m) for m in ('qurupeco', 'crimson_qurupeco')],
                classes=classes, status=STATUS, kire_4u=list(dict.fromkeys(rows)), kire_reuse=True,
                kire_near=kire_near(resident, game, rows), pwl_fix=PWL_FIX, substitutes=SUBSTITUTES)


def main():
    s, exact = spec(RomFS(gear4u.GU_ROMFS)), []
    tables, texts, hooks, summary, log, kire = weapons4u.build(s, exact)
    sections, hook_lines = weapons4u.sections(tables, texts, hooks, s['pwl_fix'], exact)
    with open(weapons4u.OUT_HOOKS, encoding='utf-8') as f:
        lacks = set(hook_lines.splitlines()) - set(f.read().splitlines())
    weapons4u.show(summary, log, kire, tables, hooks, s['status'])
    assert not lacks, 'module/gear_hooks.txt lacks %s' % lacks
    if sys.argv[1:] == ['show']: return
    for sec in sections: print('wrote', portdata.write_section(NAME, sec, 'weapons'))


if __name__ == '__main__':
    main()
