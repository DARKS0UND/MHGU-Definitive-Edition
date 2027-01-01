"""quest3u2gu.py : MH3U quests as GU quests: build() for the 3U ports' quest builders, and a 3U map's Harvest Tours.

  python3 tools/quest3u2gu.py MAP     the map's tours (its package.toml [[tour]])

3U side (C, tools/quest3u.py): the quest file, its small monsters, its supply box, its extra monsters, the start points.
GU side: a GU quest of the star the quest goes to is the template (rank, money, small monsters' rows), then 3U's map,
targets, texts, monsters, rewards and supplies. A monster takes the stat rows a GU quest gives a monster of its place in
the game (`rows`), an intruder of a tour those of the template's own.
The monster Qurupeco calls is GU's own intruder, held back until his call by a first minute of 255
(monsters/3u/qurupeco/notes/call.md).
A port in a quest goes by its GU stand-in and spawns as itself when its allocations.toml entry has the quest in quests
or guest_in. [[tour]]: quest = the GU quest, from_3u = 3U's, template = GU's own tour of that board and rank.
"""
import argparse, collections, os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths                                        # noqa: E402
sys.path.insert(0, paths.GU_PY)
for p_ in ('brute_tigrex', 'desert_seltas'): sys.path.insert(0, os.path.join(paths.monster(p_), 'tools'))
import alloc, gmd, items3u, quest3u, quest4u, quest_gates, routes3u, stage3u, tour4u    # noqa: E402
import build_em032_01_quest as B, build_seltas_quest as DS      # noqa: E402  (GU readers of the 4U quest builders)
from romfs import RomFS                             # noqa: E402
from quest3u import GU_EM, PORTS, START_MAP         # noqa: E402

ICON_QUEST = {1: 409}                               # a GU quest that hunts this 3U em alone: its board icon
# 3U quest map -> GU stage, 3U -> GU areas (5 = the Dunes, whose place the Sandy Plains take: stage_alias; 13 = the
# Primal Forest, whose place the Flooded Forest takes; 12 = the Volcanic Hollow, whose place the Volcano takes)
# 8 = the Land Arena, for which GU has another arena: a quest there takes GU's own `starts`
MAPS = {1: (6, routes3u.ISLAND), 2: (5, routes3u.DRAWN[2]), 3: (13, routes3u.DRAWN[3]), 5: (12, routes3u.DRAWN[5]),
        8: (9, {1: 1}), 13: (4, {a: a for a in range(1, 10)})}
NOT_HERE = {(3, 'Plesioth')}        # extra monsters GU has and the map has no way for: it swims from lake to lake
LAKES = {3: {3, 6}}                    # 3U areas with small monsters that start in water our map closes
HR_GU = {1: 1, 2: 2, 3: 4, 4: 5, 5: 6, 6: 8, 7: 9, 8: 10}   # 3U hunter rank -> the GU one that opens the same stars
LANGS = ('eng', 'fre', 'ger', 'ita', 'spa')         # 3U's order of texts

# reward items: 3U names that GU writes another way, the ones another port brings, and those GU has nothing like
RENAMED = {91: 99, 92: 99,          # Bone Husk S, L -> Bone Husk
           184: 279,                # Cactus Flower -> Gloamgrass Root
           241: 349, 242: 350, 244: 352}            # Hrd / Hvy / Tru Armor Sphere -> Hard / Heavy / True
RENAMED.update((k, alloc.monster('pink_rathian')['items'][0] + i)
               for k, i in ((579, 1), (578, 2), (580, 3)))      # P.Rath Carapace, P.Rathian Shard, Cortex
RENAMED.update((k, alloc.monster('azure_rathalos')['items'][0] + i)
               for k, i in ((602, 0), (604, 1), (608, 3)))      # A.Rath Scale+, Carapace, A.Rathalos Wing
NO_GU = {226, 1366}                 # Bathycite Ore, the event quest's own ticket (no name in the game)
NO_GU_SUPPLY = {'Torch'}            # GU has no dark areas
SUPPLY_GU = dict(quest4u.SUPP_GU_NAME, **{'Recov S Lv1': 'Recover S Lv1'})


def box(n):
    """a 3U supply box: [(3U item, count)] by slot, item 0 = an empty one"""
    with open(os.path.join(quest3u.ROMFS, 'quest', 'support', 'supp%03d.supp' % n), 'rb') as f:
        w = struct.unpack('<118I', f.read())
    if w[36] != 40 or w[77] != 40: raise ValueError('supp%03d.supp: not two lists of 40' % n)
    return list(zip(w[37:77], w[78:118]))


def supplies(q, names, gu_ids):
    """3U's box -> (GU supp, questData +0x58 groups). 3U's delivery (C): kind 0 = everything at the start; 1 = slots
    0..7 (maps, torches) at the start in High Rank, the rest at a timed roll (GU's type 1); 2 = the rest after two
    minutes, a tour's Paw Pass Ticket, which GU's tours have at the start; 3 = the rest after n kills of em (GU's type
    2). In G Rank 3U gives nothing at the start: no GU box starts empty, so the maps are there (deviation)"""
    n, kind, em, kills = q['hfa'][1:5]
    if kind > 3: raise ValueError('supply delivery kind %d' % kind)
    rows, label = [], (0, 1, 0, 2)[kind]
    late = False
    for s, (item, count) in enumerate(box(n)):
        if not item or names[item] in NO_GU_SUPPLY: continue
        first = label and s >= 8 and not late                   # the group's label is on its first item only
        late |= bool(first)
        name = SUPPLY_GU.get(names[item], names[item])
        rows.append(struct.pack('<HBB', gu_ids[name][0], count, label if first else 0))
    groups = (b'', bytes([1, 1]), b'', struct.pack('<BBHH', 2, 2, gu_id(em)[1] if em else 0, kills))[kind]
    return (struct.pack('<fI', 1.0, 1) + b''.join(rows)).ljust(168, b'\0'), groups.ljust(12, b'\0')


def gu_id(em, qid=None):
    """3U em -> (the GU ID a quest names, the monster's own ID): a port goes by its stand-in (module/main.c)"""
    if em not in PORTS: return GU_EM[em], GU_EM[em]
    m = alloc.monster(PORTS[em])
    return dict(m.get('alt_in', [])).get(qid, m['standin_id']), m['em_id']


def rem(rows):
    """a 3U reward row [(GU item, count, chance)] -> GU's: one group whose first entry is fixed (condition 1), or all by
    chance (2). 3U writes the entry that is always given with chance 0 and mostly lists it again with its chance. GU's
    draw (0x38211c) finds the fixed one with a roll of 0, so it needs a chance itself: the listed one, else 1 from the
    likeliest"""
    if not rows: return quest4u.EMPTY_REM
    rows, always = list(rows), rows[0][2] == 0
    if always:
        same = next((e for e in rows[1:] if e[:2] == rows[0][:2]), None)
        if same:
            rows.remove(same); rows[0] = same
        else:
            k = max(range(len(rows)), key=lambda i: rows[i][2])
            rows[k] = rows[k][:2] + (rows[k][2] - 1,); rows[0] = rows[0][:2] + (1,)
    if sum(e[2] for e in rows) != 100 or not all(e[2] for e in rows): raise ValueError('reward row %r' % rows)
    d = struct.pack('<fI', 1.0, 1) + bytes([1 if always else 2, len(rows)]) + bytes(14)
    d += b''.join(struct.pack('<HBB', *e) for e in rows) + struct.pack('<HBB', 0, 0, 0xFF)
    return d.ljust(184, b'\0')


def reward_rows(q, gu_item):
    """3U's two reward rows as GU items: [A, B]. An item GU lacks gives its chance to its row's likeliest one. A second
    entry that is always given (20202) opens the other row, as GU fixes one entry a row"""
    out = []
    for key in ('items1', 'items2'):
        rows, lost = [], 0
        for item, n, chance in q[key]:
            if not item: continue
            gu = gu_item(item)
            if gu is None: lost += chance
            else: rows.append((gu, n, chance))
        if lost:
            k = max(range(len(rows)), key=lambda i: rows[i][2])
            rows[k] = rows[k][:2] + (rows[k][2] + lost,)
        out.append(rows)
    fixed = [e for e in out[0] if not e[2]]
    if len(fixed) == 2 and all(e[2] for e in out[1]):
        out[0].remove(fixed[1]); out[1].insert(0, fixed[1])
    return out


def esl(small, ids, names, areas, lakes):
    """3U's small monsters -> (GU's emSetList, Counter of the names in it, names left out): the same record in both
    games (link = the herd's number); 255 = endless is GU's 99, the byte `a` is 1, 3 or 5 in GU (0 -> 1)"""
    blocks, kept, out = {}, collections.Counter(), set()
    for em, n, link, area, a, b, pos, ang in small:
        if names[em] not in ids or area not in areas or area in lakes and pos[1] < stage3u.SEA_BED:
            out.add(names[em] + (' (area %d)' % area if names[em] in ids else '')); continue
        if b > 2 or 11 < link < 255: raise ValueError('small monster %s: b %d link %d' % (names[em], b, link))
        blocks.setdefault(areas[area], []).append((ids[names[em]], 99 if n == 255 else n, link, a or 1, b, pos, ang))
        kept[names[em]] += 1
    head, body = bytearray(b'esl\0' + struct.pack('<I', 2) + bytes(56)), bytearray()
    for area in sorted(blocks):
        struct.pack_into('<I', head, 8 + 4 * (area - 1), 64 + len(body))
        body += b'ESD\0' + struct.pack('<IH', 0x20151214, len(blocks[area]))
        for em, n, link, a, b, pos, ang in blocks[area]:
            body += struct.pack('<HBBBBBBBBBB3fIHHI', em, n, 0xcd, link, area, a, b, 0, 0, 0xcd, 0xcd, *pos, 0, ang,
                                0, 0)
    return bytes(head + body), kept, sorted(out)


def others_line(kept, names):
    """GU's "other monsters" line, which 3U does not have: like GU's, a grazer and a hunter of the quest's own"""
    pick = lambda group: max((n for n in group if kept[n]), key=lambda n: kept[n], default=None)
    two = pick(('Kelbi', 'Aptonoth', 'Gargwa', 'Rhenoplos')), pick(('Jaggi', 'Jaggia', 'Ludroth', 'Bullfango'))
    k = [names['eng'].index(n) for n in two if n]
    return {lang: '\r\n'.join(names[lang][i] for i in k) for lang in names}


def quests_3u(want):
    """{quest number: (parsed quest, its small monsters)}: the game's files and the event quests"""
    out = {}
    for no, d in quest3u.rom_quests():
        if no in want:
            with open(os.path.join(quest3u.ROMFS, 'quest', 'btl', 'q_%s.quest_btl' % no), 'rb') as f:
                out[no] = quest3u.parse(d), quest3u.small(f.read())
    for no, d in quest3u.event_quests():
        if no in want:
            q = quest3u.parse(d)
            out[no] = q, quest3u.small(d, q['end'])
    return out


def objective(q):
    """(questData +0x10 type, +0x1D, the objectives at +0x1F) of the 3U goals"""
    goals = [g for g in q['goals'] if g[0]]
    kinds = [g[0] for g in goals]
    own = lambda g: gu_id(g[1])[1]
    if kinds == [2]: return 3, 0, struct.pack('<BHH5x', 7, 0, 1)            # a tour: as GU's
    if kinds == [1]: return 0, 0, struct.pack('<BHH5x', 1, own(goals[0]), goals[0][2])
    if kinds == [0x81]: return 2, 0, struct.pack('<BHH5x', 2, own(goals[0]), goals[0][2])
    if kinds == [0x20001]:                          # n in succession, as GU's q10623
        return 4, 0, struct.pack('<BHH5x', 1, own(goals[0]), goals[0][2])
    if kinds == [0x20001, 2]:                       # until the time is up, or a Paw Pass Ticket, as GU's q514
        return 4, 2, struct.pack('<BHHBHH', 7, 0, 1, 1, own(goals[0]), goals[0][2])
    if len(q['monsters']) > 2: return 5, 0, struct.pack('<B9x', 3)      # all large monsters, as GU's q10542
    if kinds == [0x40001] * 2:                      # both of two that are there at once, as GU's q11306
        return 0, 1, struct.pack('<BHHBHH', *(v for g in goals for v in (1, own(g), g[2])))
    raise ValueError('goals %r' % goals)


def icon(R, em):
    """the board icon of a target"""
    if em in PORTS: return alloc.board_byte(alloc.monster(PORTS[em])['ui_icon'])
    d = DS.quest_data(R, ICON_QUEST[em])
    if struct.unpack_from('<H', d, 0x64)[0] != GU_EM[em]: raise ValueError('ICON_QUEST %d' % ICON_QUEST[em])
    return d[0xD6]


def build(entry, folder, quests, items={}, raised={}):
    """writes the quest arcs of an allocations.toml entry whose package is `folder`; returns {village quest: gate
    conditions} and {quest that holds its extra monsters back for the call: [the areas each may come to, a bit an
    area]}. quests = {3U quest: dict(id = GU's, tpl = its template, set = its first setEmMain number (+ 1 for a
    second monster of a species), rows = {3U em: (GU quest, boss slot) whose stat rows it takes}, starts = {3U em: (GU
    quest, boss slot) whose start it takes} where GU's map is another place)}, items = {3U item: GU item} that GU's
    names don't give, raised = {(GU stage, area): height} where GU's ground lies above 3U's"""
    R, exe, q3 = RomFS(paths.GU_ROMFS), quest3u.code(), quests_3u(quests)
    out = os.path.join(folder, 'romfs')
    names3, gu_ids = items3u.text_3u('eng')['Item00'], DS.gu_names(R)
    em_names = quest3u.monster_names()
    ems = dict(tour4u.gu_ems(R), Delex=alloc.monster('delex')['em_id'])         # Delex: the mod's own port
    names_gu = {lang: gmd.gmd_strings(R.read('/nativeNX/%s/GUI/06_msg/monsterName_%s.gmd' % (lang, lang)))
                for lang in LANGS}
    base = quest4u.arc_files(R.read('/nativeNX/loc/arc/quest/q0000514.arc'))    # no subquest, one boss: "None", empties
    none = {lang: quest4u.gmd_unpack(base['%s\\quest\\questData\\questData_0000514_%s' % (lang, lang)][1])[1][6]
            .decode() for lang in LANGS}
    empty = [(p, *base[p]) for p in ('quest\\boss\\setEmMain\\b_m00em000_00', 'quest\\zako\\emSetList\\z_m00d_000')]

    def gu_item(k):
        if k in NO_GU: return None
        if k in RENAMED: return RENAMED[k]
        if k in items: return items[k]
        return gu_ids[names3[k].strip()][0]

    B.MON = folder                                              # other_sets() leaves out this package's last build
    others, gates, held, ref = B.other_sets(R), {}, {}, quest4u.ref
    for no, spec in quests.items():
        (q, small), qid, tpl_id, sid = q3[no], spec['id'], spec['tpl'], '%07d' % spec['id']
        village = qid < 10000
        if qid not in entry['quests']: raise ValueError('allocations.toml: %s lacks %d' % (entry['name'], qid))
        stage, areas = MAPS[q['map']]
        tpl = quest4u.arc_files(R.read('/nativeNX/loc/arc/quest/q%07d.arc' % tpl_id))
        qd = bytearray(DS.quest_data(R, tpl_id))
        if (tpl_id < 10000) != village: raise ValueError('%s: template of the other counter' % no)
        struct.pack_into('<I', qd, 0x0C, qid)
        # 10 = every counter; hfa[5] = the start, 0 at the camp, 1 random (C: 0x631198, as GU's +0x15 in 0x3ad988)
        qd[0x11], qd[0x14:0x17] = 10, bytes((stage, q['hfa'][5], q['minutes']))
        qd[0x10], qd[0x1D], qd[0x1F:0x29] = objective(q)
        qd[0x29:0x2E] = bytes(5)                                    # 3U has no subquest: nor its three rewards
        for o in (0x3D, 0x49, 0x51): qd[o:o + 4] = bytes(4)
        supp, qd[0x58:0x64] = supplies(q, names3, gu_ids)
        qd[0x55:0x58], qd[0xA8:0xD5] = bytes(3), bytes(45)

        # the bosses, then the extra monster's candidates in GU's three intruder slots
        extra = quest3u.extras(exe, q['extra']) if q['extra'] else []
        gone = [em_names[e[0]] for e in extra if e[0] not in GU_EM and e[0] not in PORTS]
        if any(n in ems and (q['map'], n) not in NOT_HERE for n in gone):
            raise ValueError('%s: tools/quest3u.py GU_EM lacks one of %s' % (no, gone))
        later = [e for e in extra if em_names[e[0]] in gone and (q['map'], em_names[e[0]]) not in NOT_HERE]
        extra = [e for e in extra if em_names[e[0]] not in gone]
        rows = [(slot, r[0], r[1], r[3], r[8]) for slot, r in enumerate(q['monsters'])]
        rows += [(slot, e[0], e[1], 1, 100) for slot, e in zip(quest4u.INTRUDER_SLOTS, extra)]
        if len({r[0] for r in rows}) != len(q['monsters']) + len(extra): raise ValueError('%s: too many monsters' % no)
        waves = [r[10] for r in q['monsters']]
        recs, refs, res = [bytes(13)] * 5, ['b_m00em000_00'] * 5, []
        for slot, em, point, count, size in rows:
            port = PORTS.get(em, entry['name'])         # another port than the owner comes in as the quest's guest only
            if port != entry['name'] and qid not in alloc.monster(port).get('guest_in', []):
                raise ValueError('allocations.toml: guest_in of %s lacks %d' % (port, qid))
            named = gu_id(em, qid)[0]
            role, nth = spec.get('rows', {}).get(em, (tpl_id, 2))       # 2: a tour's intruder
            b = DS.boss_records(DS.quest_data(R, role))[nth]
            table, stamina = B.species_bytes(R, named, not village, qd[0x13])
            if size != 100: table = 0                   # with a size table GU ignores the size % (0x684b4)
            recs[slot] = struct.pack('<HBBBBBBBHBB', named, 0, 0, count, b[4], b[5], b[6], b[7], size, table, stamina)
            if 'starts' in spec:
                gq, nth = spec['starts'][em]
                files = quest4u.arc_files(R.read('/nativeNX/loc/arc/quest/q%07d.arc' % gq))
                data = files['quest\\boss\\setEmMain\\' + DS.link_names(files, gq)[1][nth]][1]
            else:
                area, (x, y, z) = quest3u.start_point(exe, em, q['map'], point)
                area = areas[area]
                wave = waves[slot] - waves[0] if len(waves) > 2 else 0
                data = struct.pack('<fIII4f', 1.0, 1, wave, area, 0.0, x, raised.get((stage, area), y), z)
            twin = any(r[0] < slot and r[1] == em for r in rows)
            refs[slot] = 'b_m%02dem%03d_%02d' % (stage, named & 0xff, spec['set'] + twin)
            path = 'quest\\boss\\setEmMain\\' + refs[slot]
            if others.setdefault(path, {data}) != {data}: raise ValueError('%s: %s is taken' % (no, refs[slot]))
            res.append((path, quest4u.T_SET, data))
        qd[0x64:0xA5] = b''.join(recs)
        if qd[0x10] == 5: qd[0xB2] = quest4u.spawn_type([waves.count(w) for w in sorted(set(waves))])
        flags = struct.unpack_from('<H', qd, 0x16F)[0] & ~quest4u.INTRUDER_FLAG
        if extra:
            star_hr = qd[0x12] - 3 if qd[0x12] > 10 else qd[0x12]   # G1 (11) opens at hunter rank 8
            gate = [0 if village or HR_GU[e[4]] <= star_hr else HR_GU[e[4]] - 1 for e in extra]
            when = (100, 255, 100) if q['extra_call'] else (q['chance'], 2, 100)
            pad = [0] * (3 - len(extra))
            qd[0xCC:0xD5] = bytes([*when, *gate, *pad, *(e[3] for e in extra), *pad])
            flags |= quest4u.INTRUDER_FLAG
            if q['extra_call']:
                its = START_MAP.get(q['map'], q['map'])     # and of those a later port puts in the free slots
                held[qid] = [sum(1 << areas[a] for a in routes3u.emd_stage(e[0], its)['stay'] if a in areas)
                             for e in extra + later]
        struct.pack_into('<H', qd, 0x16F, flags)
        icons = ([icon(R, r[0]) for r in q['monsters']] or [qd[0xD6]]) + [quest4u.INTRUDER_ICON] * bool(extra)
        qd[0xD6:0xDB] = bytes(icons[:5]).ljust(5, b'\0')
        for i, lang in enumerate(quest4u.QLANGS):
            qd[0xDF + 20 * i:0xDF + 20 * (i + 1)] = ref(quest4u.T_GMD, '%s_%s' % (sid, lang))

        esl_data, kept, no_gu = esl(small, ems, em_names, areas, LAKES.get(q['map'], ()))
        esls = ['z_m%02dd_%d' % (stage, qid) if small else 'z_m00d_000', 'z_m00d_000', 'z_m00d_000']
        rems = ['rem_u%sa' % no, 'rem_u%sb' % no, 'rem_000000', 'rem_000000', 'rem_000000']
        tlink, tnames = DS.link_names(tpl, tpl_id)
        plus = 'quest\\plus\\questPlus_' + tnames[14]
        if small: res += [('quest\\zako\\emSetList\\' + esls[0], quest4u.T_ESL, esl_data)]
        res += [('quest\\rem\\' + n, quest4u.T_REM, d) for n, d in zip(
            rems, [rem(r) for r in reward_rows(q, gu_item)] + [quest4u.EMPTY_REM])]
        res += [('quest\\supp\\supp_' + sid, quest4u.T_SUPP, supp), (plus, *tpl[plus])] + empty
        link = tlink[:8] + b''.join(
            [ref(quest4u.T_SET, n) for n in refs] + [ref(quest4u.T_ESL, n) for n in esls]
            + [ref(quest4u.T_REM, n) for n in rems]
            + [ref(quest4u.T_SUPP, 'supp_' + sid), ref(quest4u.T_PLUS, tnames[14])])
        line = others_line(kept, names_gu) if small else none
        texts = {lang: [q['title'][i], q['client'][i], q['text48'][i], q['text78'][i], line[lang], q['text64'][i],
                        none[lang]] for i, lang in enumerate(LANGS)}
        gmds = quest4u.quest_gmds(tpl, tpl_id, sid, texts)
        quest4u.write(out, quest4u.assemble(res, link, gmds, bytes(qd), sid))
        print('quest %d = 3U %s "%s": star %d class %d type %d stage %d; bosses %s (left out: %s); small monsters %d '
              '(left out: %s); icons %s; intruders %s; supplies %s' % (
                  qid, no, q['title'][0], qd[0x12], qd[0x13], qd[0x10], stage,
                  [(hex(r[0]),) + r[3:7] + (r[8],) for r in DS.boss_records(qd) if r[0]], ', '.join(gone),
                  sum(kept.values()), ', '.join(no_gu), list(qd[0xD6:0xDB]), list(qd[0xCC:0xD5]),
                  qd[0x58:0x64].hex(' ')))
        if village and q['monsters']:               # without the port's package its stand-in plays: gated by that one
            gates[qid] = quest_gates.gates([gu_id(r[1], qid)[0] for r in rows
                                            if PORTS.get(r[1]) != entry['name'] and GU_EM.get(r[1]) not in B.GATE_SKIP])
            print('quest %d opens after: %s' % (qid, [quest_gates.describe(c) for c in gates[qid]]))
    return gates, held


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('map', help='a map package with [[tour]] tables that say from_3u')
    name = ap.parse_args().map
    tours = paths.package_toml(name)['tour']
    build(alloc.map_entry(name), paths.package_dir(name),
          {t['from_3u']: dict(id=t['quest'], tpl=t['template'], set=90 + k) for k, t in enumerate(tours)})


if __name__ == '__main__':
    main()
