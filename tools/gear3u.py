"""gear3u.py : MH3U's armor and weapons: the game tools/gear4u.py armors(.., game=) and tools/weapons4u.py build() (spec
`game`) read; the model arcs tools/armor4u2gu.py and tools/weapon4u2gu.py convert; the weapons' sounds.

  python3 tools/gear3u.py armor OUT MODEL:GU_MODEL ...       pl_{m,f}_<part><GU_MODEL>.arc, both sexes, five parts
  python3 tools/gear3u.py weapon OUT CLASS MODEL ...         pl_<class><MODEL>.arc (CLASS = GU's number)
  python3 tools/gear3u.py sound CLASS MODEL GU_MODEL OUT.arc

Tables of the EUR 3DS code (quest3u.code(); C, 2026-12-31: voted on the 509 melee weapons, 32 heavy and 58 light
bowguns, 34 bows and the armor that 3U and GU or 4U name alike):
- armor, one table per part (ARMOR), 24 B: +0 defense, +2 / +3 model male / female, +5 colour (GU's equipBaseColorData
  index, as 4U's), +7 rarity - 1, +8 5 x s8 resist F W T I D, +13 slots, +14 5 x {u8 skill tree, s8 points}. The price
  is the u32 at +12 of a second table's 32 B (ARMOR_2). The sound type goes by model (ARMOR_SOUND male, female; read by
  0x322b64), GU's mSeType numbers.
- weapons, one pointer per class (WEAPONS, in GU's class order). Melee 28 B: +0 u16 model, +2 rarity - 1, +3 the
  horn's notes / the switch axe's phial / the gunlance's (level - 1) * 3 + type, +4 u32 price, +8 sharpness row, +9 its
  level, +10 u16 attack, +12 defense, +13 s8 affinity, +14 element, +15 s8 value / 10 (negative = hidden), +18 status,
  +19 s8 value, +20 slots. Bow and bowguns 100 B: +0 u16 model, +2 rarity - 1, +4 u16 attack, +6 defense, +7 the bow's
  charge levels / the gun's recoil, +8 reload, +12 u32 price, +16 deviation, +17 slots, +18 s8 affinity, +20 element,
  +21 value, +23 arc shot, +28 the bow's 4 x u32 charge shots / the heavy bowgun's 5 x s32 crouching fire (ammo, -1 =
  none), +48 the bow's u32 coatings / the gun's u64 loadable ammo, +56 44 clip sizes. Element, status, phial, shot and
  coating numbers and the gun's three scales are 4U's.
- sharpness (KIRE): 91 rows of 7 x u32, each colour's end, the last always 450. Rows 0..47 are the ones 4U cut to 400
  and GU raised to 450.
- recipes: CREATE and UPGRADE, one pointer per kind. Create rows 24 B {u16 listed from the start, u16 number, 4 x {u16
  item, u16 count}, u16 rank, u16 0}, some without items; a table ends where the next one starts. Upgrade rows 28 B by
  weapon number: {4 x {u16 item, u16 count}, 6 x u16 next weapon}.
- horn notes (NOTES): 50 x 3 colours, equal to GU's fueMusicData.
- a piece's name, description and record share one number.
The model files are the same on both consoles but for the textures' coding, 128 x 128 on both. The Wii U's are taken:
they are in BC blocks like GU's.

Weapon sounds: a weapon's sound number is its model number (0x8949c8). 3U's request n plays the wave that GU's request
n of the class plays, in all seven of Qurupeco's classes (C: 37 to 53 arcs each), so a sound arc is the class's own
banks and requests (wsnd4u2gu.class_template) with the Wii U's waves. GAIN: how much louder GU's waves of the class are
(median RMS; the classes within 1.5 dB stay).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arcpack, items3u, paths, snd3u2gu, snd4u2gu, wsnd4u2gu   # noqa: E402
from quest3u import BASE, code                                  # noqa: E402

ARMOR = dict(Head=0xBA6418, Body=0xBA87B8, Arm=0xBAAB88, Waist=0xBACD90, Leg=0xBAF058)
ARMOR_2 = dict(Head=0xBB14B8, Body=0xBB4438, Arm=0xBB73F8, Waist=0xBBA158, Leg=0xBBCFB8)
ARMOR_SOUND = 0xB03D50, 0xB040A4
WEAPONS, KIRE, NOTES = 0xBA353C, 0xBA3C50, 0xBA5454
CREATE, UPGRADE = 0xC06B4C, 0xC06BB4
CREATE_ARMOR = dict(Body=0, Arm=1, Waist=2, Leg=3, Head=4)  # CREATE's pointer of a part; of a weapon class: 6 + class
CREATE_WEAPON = 6
CREATE_END = 0xBE8844                                       # of the last table, the horns'
PART_TEXT = dict(Head='Helm', Body='Body', Arm='Arm', Waist='Waist', Leg='Leg')
CLASS_TEXT = {0: ('Lsword', 'Lsword'), 1: ('Sword', 'Sword'), 2: ('Hammer', 'Hammer'), 3: ('Lance', 'Lance'),
              4: ('Heavy', 'Hbg'), 6: ('Light', 'Lbg'), 7: ('Lsword2', 'Lsword2'), 8: ('Axe', 'Axe'),
              9: ('Lance2', 'Gunlance'), 10: ('Bow', 'Bow'), 11: ('Wsword', 'WSword'), 12: ('Hammer2', 'Pipe')}
# 3U ammo -> 4U's index; 34 / 35 (Sub S) only fly under water, 31, 33, 39, 40 are no ammo
AMMO = {**{k: k for k in range(20)}, 20: 29, 21: 30, 22: 21, 23: 22, 24: 23, 25: 24, 26: 25, 27: 26, 28: 34, 29: 33,
        30: 31, 32: 32, 36: 27, 37: 28, 38: 20, 41: 37, 42: 38}
SHELL_ITEM = {115: 131, 116: 134, 117: 1247, 120: 123, 121: 125}    # 4U's Slicing, Wyvernfire, Blast, Demon, Armor
KYOKU = {0: 2, 1: 0, 2: 1}                                  # arc shot Blast, Focus, Wide -> GU mKyoku
GAIN = {9: 3.4, 10: 2.5, 12: 3.5}                           # dB
# GU's last level / MH3U's value, medians over the G Rank weapons (rarity 8 to 10) both games have by name: 67 of all
# classes, 35 with an element. A class alone has 2 to 11 of them (attack 1.20 to 1.59). Below G Rank MH3U's values are
# GU's own (median attack at rarity 3 / 5 / 7: 130 180 210, GU's first level 130 170 180, High Rank limit 150 190 210),
# where MH4U's are lower and take one factor for every rank (weapons4u.gu_scale).
G_ATTACK, G_ELEMENT = 1.38, 1.17
GUN_ARCS = ('hbg/barrel/%03d/snd_wp_hbgB%03d', 'hbg/frame/%03d/snd_wp_hbgF%03d', 'hbg/stock/%03d/snd_wp_hbgS%03d')
T_TEX, T_PRELOAD = 0x241F5DEB, 0x254A0337                   # the second: the model's hash and size, 3U only


def on_gu(w):
    """weapon record w, a G Rank one with its attack, element and status raised to GU's"""
    if w['rare'] < 8: return w
    return dict(w, raw=10 * round(w['raw'] * G_ATTACK / 10),
                **{k: round(w[k] * G_ELEMENT) for k in ('elem_value', 'value') if k in w})


class MH3U:
    def __init__(self):
        self.m, self.item_names = code(), items3u.text_3u('eng')['Item00']
        self.table_ends = {*self._at('<19I', CREATE), *self._at('<13I', UPGRADE), CREATE_END}

    def _at(self, fmt, a):
        return struct.unpack_from(fmt, self.m, a - BASE)

    def text(self, lang):
        """4U's lists by 4U's names (items4u.msg4u)"""
        t = items3u.text_3u(lang)
        out = dict(itemName=t['Item00'], skillType=t['Skill_Type'])
        for four, three in [*PART_TEXT.items(), *CLASS_TEXT.values()]:
            out[four + 'Name'], out[four + 'Exp'] = t[three], t[three + '_Exp']
        return out

    # ---- armor
    def armor(self, part, k):
        r, = self._at('24s', ARMOR[part] + 24 * k)
        price, = self._at('<I', ARMOR_2[part] + 32 * k + 12)
        skills = [struct.unpack_from('<Bb', r, 14 + 2 * j) for j in range(5)]
        sound = tuple(self._at('B', table + model)[0] for table, model in zip(ARMOR_SOUND, r[2:4]))
        return dict(rare=r[7] + 1, defense=r[0], price=price, res=struct.unpack_from('5b', r, 8), slots=r[13],
                    colour=r[5], models=(r[2], r[3]), sound=sound, skills=[s for s in skills if s[0]])

    def armor_exp(self, part, k):
        return k

    def armor_recipe(self, part, k):
        return self._create(CREATE_ARMOR[part], k)

    # ---- weapons
    def weapon(self, nn, i):
        a, = self._at('<I', WEAPONS + 4 * nn)
        if nn not in (4, 6, 10):
            model, rare, extra, price, sharp, kire, raw, defense, aff, elem, elem_value, _, status, value, slots = \
                self._at('<HBBIBBHBbBbHBbB', a + 28 * i)
            return dict(model=model, rare=rare + 1, extra=extra, price=price, sharp=sharp, kire=kire, raw=raw,
                        defense=defense, aff=aff, elem=elem, elem_value=elem_value, status=status, value=value,
                        slots=slots)
        r, = self._at('100s', a + 100 * i)
        w = dict(zip(('model', 'rare', 'raw', 'defense'), struct.unpack_from('<HBxHB', r)), slots=r[17],
                 aff=struct.unpack_from('b', r, 18)[0], price=struct.unpack_from('<I', r, 12)[0])
        w['rare'] += 1
        if nn == 10:
            return dict(w, tame=r[7], elem=r[20], elem_value=struct.unpack_from('b', r, 21)[0], status=0, value=0,
                        kyoku=KYOKU[r[23]], charges=struct.unpack_from('<4I', r, 28),
                        coatings=struct.unpack_from('<I', r, 48)[0])
        can, = struct.unpack_from('<Q', r, 48)
        fire = [AMMO[k] for k in struct.unpack_from('<5i', r, 28) if k >= 0]
        return dict(w, recoil=r[7], reload=r[8], bure=r[16], fire=tuple(fire),
                    ammo=[{AMMO[k]: r[56 + k] for k in AMMO}.get(k, 0) for k in range(39)],
                    loadable=sum(1 << four for three, four in AMMO.items() if can >> three & 1))

    def exp(self, nn, i):
        return i

    def kire(self, i):
        return {'mSlash[%d]' % k: v for k, v in enumerate(self._at('<7I', KIRE + 28 * i))}

    def notes(self, n):
        return self._at('%ds' % n, NOTES)[0]

    def carry(self, item):
        return self._at('B', items3u.ITEMS + 20 * SHELL_ITEM[item] + 3)[0]

    # ---- recipes, [(item name, count)]
    def _items(self, v):
        return [(self.item_names[item], n) for item, n in zip(v[0::2], v[1::2]) if item]

    def _create(self, table, i):
        """the create recipe of piece i in CREATE's table; [] = it has none"""
        start, = self._at('<I', CREATE + 4 * table)
        rows = [self._at('<12H', a) for a in range(start, min(e for e in self.table_ends if e > start), 24)]
        hit = [r for r in rows if r[1] == i and any(r[2:10])]
        assert len(hit) < 2, (table, i, hit)
        return self._items(hit[0][2:10]) if hit else []

    def create(self, nn, i):
        return self._create(CREATE_WEAPON + nn, i)

    def _upgrade_row(self, nn, i):
        table, = self._at('<I', UPGRADE + 4 * nn)
        return self._at('<14H', table + 28 * i)

    def upgrade(self, nn, i):
        return self._items(self._upgrade_row(nn, i)[:8])

    def next(self, nn, i):
        """the weapons weapon i upgrades into"""
        return [k for k in self._upgrade_row(nn, i)[8:] if k]

    def recipes(self, nn, ids, first_upgrade=False):
        """as weapons4u.recipes_4u: the first weapon's create recipe (first_upgrade: it has none, its upgrade recipe),
        then the others' upgrade recipes"""
        first = self.create(nn, ids[0])
        assert bool(first) != first_upgrade, 'class %d weapon %d: create recipe %s' % (nn, ids[0], first)
        return [first or self.upgrade(nn, ids[0])] + [self.upgrade(nn, i) for i in ids[1:]]


def source(arc):
    """entries of a gear model arc: the 3DS's with the Wii U's textures"""
    read = lambda root: arcpack.read(open(os.path.join(root, 'arc', arc + '.arc'), 'rb').read())[1]
    wiiu = {(p, t): d for p, t, d in read(os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe')) if t == T_TEX}
    return [(p, t, wiiu.get((p, t), d)) for p, t, d in read(os.path.join(paths.DUMP_3DS, 'romfs')) if t != T_PRELOAD]


def armor_source(sex, part, model, gu_model):
    """the arc of one armor part under GU's model number, in its paths and in the materials' texture names"""
    old, new = rb'pl%03d\\([fm]_[a-z]+)%03d' % (model, model), rb'pl%03d\\\g<1>%03d' % (gu_model, gu_model)
    ents = source('player/mod/%s/pl%03d/%s_%s%03d' % (sex, model, sex, part, model))
    return arcpack.build([(re.sub(old, new, p.encode('ascii')).decode('ascii'), t,
                           d if t == T_TEX else re.sub(old, new, d)) for p, t, d in ents])


def louder(word, db):
    """a volume word (f32, dB) of a sound request, raised"""
    return struct.unpack('<I', struct.pack('<f', struct.unpack('<f', struct.pack('<I', word))[0] + db))[0]


def sound(nn, model, gu_model):
    """GU's sound arc of weapon model `model` of class nn under GU's model number, and the waves it plays"""
    pf, template = wsnd4u2gu.PFX[nn], wsnd4u2gu.class_template(nn)
    folder = 'sound\\se\\pl\\wp\\%s\\%03d\\' % (pf, gu_model)
    wave_path = lambda sfx: folder + 'wav\\%s%03d_%s' % (pf, gu_model, sfx)
    waves = dict(template['waves_gu'])
    for arc in GUN_ARCS if nn == 4 else (pf + '/%03d/snd_wp_' + pf + '%03d',):
        with open(os.path.join(paths.DUMP_WIIU, 'base', 'content', 'nativeCafe', 'arc', 'sound', 'se', 'pl', 'wp',
                               arc % (model, model) + '.arc'), 'rb') as f:
            for p, t, d in arcpack.read(f.read())[1]:
                if t == snd3u2gu.T3['WAVE']:
                    sfx = wsnd4u2gu.suffix_of(p.split('\\')[-1])        # the bowguns' 3b: GU's 03b
                    waves[re.sub(r'^(\d)(?!\d)', r'0\1', sfx)] = snd4u2gu.gu_wave(snd3u2gu.wave_parse(d))
    played, rest = set(), []
    for kind, bank in template['banks'].items():
        name, req = folder + kind + '%03d' % gu_model, template['reqs'][kind]
        plays = {key: sfx for key, sfx in bank['sfx'].items() if sfx in waves}
        played |= set(plays.values())
        if nn in GAIN:                              # words 9 and 10: a request's two volumes, dB
            req = dict(req, ent={n: e[:9] + [louder(w, GAIN[nn]) for w in e[9:11]] + e[11:]
                                 for n, e in req['ent'].items()})
        b4 = [(wave_path(sfx), wsnd4u2gu.T4['WAVE'], bytes(12) + bytes([key]) + bytes(63))
              for key, sfx in plays.items()]
        rest += [(name, wsnd4u2gu.TG['BANK'], wsnd4u2gu.bank_build_w(dict(ents=b4), bank, wave_path, [])),
                 (name, wsnd4u2gu.TG['REQ'], wsnd4u2gu.req_build_w(dict(ents=[]), req, name, []))]
    assert played == set(waves), 'class %d model %d: no request plays %s' % (nn, model, set(waves) - played)
    played = sorted(played)
    return arcpack.build([(wave_path(sfx), wsnd4u2gu.TG['WAVE'], waves[sfx]) for sfx in played] + rest), played


def main():
    what, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ('', [])
    if what == 'armor':
        os.makedirs(args[0], exist_ok=True)
        for model, gu_model in (map(int, a.split(':')) for a in args[1:]):
            for sex in 'mf':
                for part in ('helm', 'arm', 'wst', 'leg', 'body'):
                    with open(os.path.join(args[0], 'pl_%s_%s%03d.arc' % (sex, part, gu_model)), 'wb') as f:
                        f.write(armor_source(sex, part, model, gu_model))
    elif what == 'weapon':
        os.makedirs(args[0], exist_ok=True)
        nn = int(args[1])
        for model in map(int, args[2:]):
            with open(os.path.join(args[0], 'pl_%s%03d.arc' % (wsnd4u2gu.PFX[nn], model)), 'wb') as f:
                f.write(arcpack.build(source('weapon/mod/w%02d/w%02d_%02d' % (nn, nn, model))))
    elif what == 'sound':
        data, played = sound(*map(int, args[:3]))
        print('waves', *played)
        os.makedirs(os.path.dirname(args[3]), exist_ok=True)
        with open(args[3], 'wb') as f: f.write(data)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
