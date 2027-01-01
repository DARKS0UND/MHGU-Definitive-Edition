"""routes3u.py : a 3U monster's own area data on one map, in the shapes tools/routes4u.py and tools/patrol4u.py give
4U's, so that their GU writers take it. Addresses are the 3DS version's.

  routes3u.py EM MAP      print what the files say (3U monster and map numbers: 3 = Qurupeco, 2 = Sandy Plains)

3U keeps the lists of 4U's emd in the species row (tools/emdata3u.py species) and in files of the monster's arc:
  row +0x38 = word 14, the hops from area to area, one s8 per target area (-1 = no way)
  row +0x3c = word 15, the areas it may be sent to; flying monsters only, no list = every area with a hop row (0x84dd38)
  row +0x40 = word 16, ledges without a take-off
  row +0x44 = word 17, the stay times, one record per area it stays in (30 frames a second, where 4U counts 60)
  em_mappos00 (EMM 0x20110223) = word 18, its own points {f32 x, y, z, 0} per area, and the named ones {u32 point,
      f32 radius}. A script gives a point's number (0x84fd14), a patrol step the place in the named list (0x8425d8).
  em_arearoute00 (EAR 0x20110415) = word 7, its patrols: 3-byte steps {named point, script when it is 800 away or more,
      script when it is nearer} (0x845298, 0x84aa58)
  em_gmv00 (EMG 0x20110227) = word 19, the ways it walks out of an area by (_routes())
em_landing00 is loaded (0x82d6a0) and never read. The sleeping and eating areas are in the class's code (vtable slot 64:
0x852450 the limp move, 0x854b10 the hungry one with its chances, GU's area_eat).

GU's own files agree on Misty Peaks (3U map 12, GU map 4): Zinogre's map_info has 3U's areas and times, Duramboros'
area_link 3U's hops.

For a port (PORTS): area_files() = its GU area files, patrols() = its routes for section PT4U. The coordinates go over
as they are: every ground point of Qurupeco's lies on GU's ground too, the reshaped island included.
For a map of 3U's (maps/3u): map_files() and patrols() = the same for the monsters that come to it, GU's own and ports;
picks() = when each round is chosen, ways() = how they leave each area, spots() = where they sleep and eat.
"""
import copy, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alloc, arcpack, emc, emc3u, emdata3u, paths, routes4u, xfs      # noqa: E402
from routes4u import RADIUS_NONE                    # noqa: E402

# areas of each map, 0 included: the length of every monster's hop rows there
AREAS = {1: 13, 2: 12, 3: 11, 4: 10, 5: 11, 6: 3, 7: 4, 12: 10}
# the Deserted Island (3U map 1, GU map 6) has other area numbers in GU; 3U's 7 and 8 are gone. From the ground both
# games' collision files share, and the hop tables of the eight monsters both games have there (118 of 118 hops equal)
ISLAND = {1: 1, 2: 3, 3: 2, 4: 7, 5: 5, 6: 9, 9: 6, 10: 8, 11: 4, 12: 10}
# {3U map: {area number of its files: GU area}}. The other maps' files keep the numbers the game draws, but for these,
# whose GU areas take the drawn ones (3U's whole-map pictures), as Capcom's island does. The Flooded Forest (3) goes
# without its files 2 and 4, areas 3 and 5 as drawn: they lie under water, where nobody goes in GU
DRAWN = {1: ISLAND, 2: {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 8, 7: 9, 8: 10, 9: 7, 10: 11, 11: 6},
         3: {0: 0, 1: 1, 3: 4, 5: 2, 6: 8, 7: 7, 8: 6, 9: 9, 10: 10},
         5: {0: 0, 1: 2, 2: 1, 3: 3, 4: 5, 5: 6, 6: 4, 7: 7, 8: 8, 9: 10, 10: 9}}
# {data entry: (3U monster, {3U map: GU map})}: ports with 3U's areas on GU's own maps. Great Jaggi, a port of 4U's,
# is held back for Qurupeco's call on the Deserted Island, which 4U has not
PORTS = {'qurupeco': (3, {1: 6, 12: 4}), 'crimson_qurupeco': (51, {1: 6, 12: 4}), 'great_jaggi': (12, {1: 6})}
OWN_SCRIPTS = {3, 51}                               # who runs 3U's scripts in GU
# ... and where those with other scripts lie down (0) and eat (1): {data entry: {kind: (3U map, its area, own point)}}
SPOTS = {'great_jaggi': {0: (1, 9, 4), 1: (1, 9, 18)}}                  # em012 g0 s5
# scripts of a walking round that are not 3U's in the table a monster has in GU: {(3U monster, number in group 1)}.
# Capcom gave both Deviljho other odds of looking around (16), Rathian too (35), who lands first if she flies (34); 4U's
# Great Jaggi sets off with another motion (10)
CHANGED = {(7, 16), (71, 16), (12, 10), (1, 34), (1, 35), (62, 34), (62, 35)}
# ... and those whose number runs something else in GU: Rathian walks over to look at a spot (50, 10 and 80 % of the
# time), else 35. Stygian Zinogre runs 4U's table: there the turn to the next stop is 86, the look around 87
INSTEAD = {**{(em, n): 35 for em in (1, 62) for n in (69, 72, 73)}, (72, 23): 86, (72, 43): 87}
# what a script asks about the start point (its kind, W+0x10) before it picks the next area, with the answer for every
# start these monsters have on these maps: 0x63 the kind itself (Great Jaggi), Qurupeco's 6f 08 whether it is 2 or 3.
# No class answers 6f 00 (0x84d8e0), which Great Jaggi's scripts ask before they limp into a hole
CONST = {'6f:00': 0, '6f:08': 0, '63': 0}
# scripts of a route's step (group 2) that dig in, the way goes on under the ground: Diablos, both Deviljho
DIGS = {6: {0}, 7: {1}, 71: {1}}
# who walks a route through the stage's walls (C): 3U has no way graph, a walk heads straight for its step, and all in
# these monsters' step scripts call 0x83db24 each frame: W+0x259 = 1, so 0x83344c skips the stage's collision (4U's
# W+0x978). In GU only Volvidon's still do, and Great Jaggi's way from area 2 to 4 of the Sandy Plains crosses a wall at
# (347, -1069). Diablos' and Uragaan's keep it on in 3U too
THROUGH = {7, 12, 44, 46, 71, 72}
# ... and to its walking rounds (Deviljho's 2/0, 2/6 and 2/9, Great Jaggi's 2/4, Volvidon's 7/105, Duramboros' 2/24):
# it comes into an area outside the invisible wall around the ground one walks on. Stygian Zinogre's walk there, 2/21,
# keeps the collision on
ROUNDS_THROUGH = THROUGH - {72}
OWN_POINTS = 127                                # the area_patrol record `01 00 05 08 n` takes point n of (GU 0x69e664)


def _by_map(read, at):
    """{map: address} of a species row list {u8 map, 3 pad, u32 address}"""
    return {b[0]: struct.unpack_from('<I', b, 4)[0] for b in emdata3u.rows(read, at, 8, b'\xff')}


def emd_stage(em, stage):
    """routes4u.emd_stage of a 3U monster: {'dist', 'stay', 'timers', 'no_takeoff'}, the times in 4U's frames; 'stay'
    = the areas it may be sent to that it has a way to (GU's map_info test 0xb3120 knows no hops)"""
    read, row = emdata3u.species(em)
    dist, sent, takeoff, times = (emdata3u.read_ptr(read, row + o) for o in (0x38, 0x3C, 0x40, 0x44))
    dist, sent, times = (_by_map(read, at) for at in (dist, sent, times))
    out = {'dist': {}, 'stay': [], 'timers': {}, 'no_takeoff': []}
    if stage in dist:
        n = AREAS[stage]
        for area, at in enumerate(struct.unpack('<%dI' % n, read(dist[stage], 4 * n))):
            if at: out['dist'][area] = list(struct.unpack('<%db' % n, read(at, n)))
    out['stay'] = sorted(out['dist'])
    if stage in sent:
        out['stay'] = [b[0] for b in emdata3u.rows(read, sent[stage], 1, b'\xff') if b[0] in out['dist']]
    if stage in times:
        out['timers'] = {b[0]: tuple(2 * t for t in struct.unpack('<3H', b[2:]))
                         for b in emdata3u.rows(read, times[stage], 8, b'\xff')}
    out['no_takeoff'] = [b[1] for b in emdata3u.rows(read, takeoff, 3, b'\xff') if b[0] == stage]
    return out


def _areas(d):
    """{map: {area: its 16-byte entry}} of an EMM or EAR file"""
    out = {}
    for i in range(struct.unpack_from('<I', d, 8)[0] - 1):
        stage, n, at = struct.unpack_from('<3I', d, 16 + 16 * i)
        entries = [d[at + 16 * k:at + 16 * k + 16] for k in range(n - 1)]
        out[stage] = {struct.unpack_from('<I', e)[0]: e for e in entries}
    return out


def _named(d, entry):
    """[(point, radius)] of an EMM area entry"""
    n, at = struct.unpack_from('<H4xI', entry, 6)
    return [struct.unpack_from('<If', d, at + 8 * i) for i in range(n)]


def emd_points(em, stage):
    """routes4u.emd_points of a 3U monster: {area: [(x, y, z, radius)]}"""
    d = emdata3u.load(em)['em_mappos00'][1]
    out = {}
    for area, entry in _areas(d).get(stage, {}).items():
        n, at = struct.unpack_from('<HxxI', entry, 4)
        radius = dict(_named(d, entry))
        out[area] = [struct.unpack_from('<3f', d, at + 16 * i) + (radius.get(i, RADIUS_NONE),) for i in range(n)]
    return out


def word7(em):
    """patrol4u.word7 of a 3U monster: {map: {area: [route]}}, a route = [(own point, far script, near script)]"""
    files = emdata3u.load(em)
    points, d = files['em_mappos00'][1], files['em_arearoute00'][1]
    out = {}
    for stage, areas in _areas(d).items():
        out[stage] = {}
        for area, entry in areas.items():
            named = _named(points, _areas(points)[stage][area])
            n, at = struct.unpack_from('<2I', entry, 4)
            out[stage][area] = []
            for i in range(n - 1):
                steps, p = struct.unpack_from('<2I', d, at + 16 * i)
                out[stage][area].append([(named[d[p + 3 * k]][0], d[p + 3 * k + 1], d[p + 3 * k + 2])
                                         for k in range(steps)])
    return out


def _routes(em, stage):
    """{area: [(area it leads to, 252 = a walk inside this one; own point it comes out at; facing there; steps; True =
    over a ledge)]} of em_gmv00 (EMG 0x20110227), 4U's word 19: the ways of op 0x06 (0x84ffd0 picks one, 0x833390 ends
    it). A step = (own point, radius, script in group 2, start flag, branch), the last one to walk to first"""
    d, out = emdata3u.load(em)['em_gmv00'][1], {}
    for i in range(struct.unpack_from('<I', d, 8)[0] - 1):
        number, areas, n = struct.unpack_from('<3I', d, 16 + 16 * i)
        for k in range(n - 1 if number == stage else 0):
            area, count, first = struct.unpack_from('<3I', d, areas + 16 * k)
            out[area] = []
            for r in range(count):
                head, at, point, _, facing = struct.unpack_from('<2I2BH', d, first + 16 * r)
                steps, ledge = [], False
                while struct.unpack_from('<I', d, at)[0] != 0xFFFF:
                    step = struct.unpack_from('<If4B', d, at)
                    steps.append(step[:3] + step[4:])
                    ledge |= step[3] != 0
                    at += 12
                out[area].append((head, point, facing, steps, ledge))
    return out


def _gu_areas(stage):
    return DRAWN.get(stage) or {a: a for a in range(AREAS[stage])}


def _four(cases):
    """GU's record of a choice holds four next areas. 3U's Crimson Qurupeco takes one of five from the Flooded Forest's
    4, each as likely: split by where he came from, without turning straight back, they stay so. Come from elsewhere,
    the script's last one is out"""
    five = cases.get(None, ())
    return {b: [c for c in five if c[1] != b] for _, b in five} | {None: five[:4]} if len(five) > 4 else cases


def _plan(em, stage, gmap, scripts, sleep, eat):
    """one map in the shape the area-file writers of monsters/4u/desert_seltas/tools/routes_seltas.py take"""
    e, to = emd_stage(em, stage), _gu_areas(stage)
    where, route = routes4u.routing_scripts(scripts, stage, CONST, sorted(e['dist']))
    if not route:
        raise ValueError('em_cmd00 of monster %d chooses no next area on map %d' % (em, stage))
    hops = {to[a]: {to[b]: n for b, n in enumerate(row) if n >= 0 and b in to}
            for a, row in e['dist'].items() if a in to}
    links = {a: [b for b, n in row.items() if n == 1] for a, row in hops.items()}
    came = lambda b: b if b in (None, 0xFF) else to[b]
    return dict(map=gmap, areas=sorted(hops), stay=sorted(to[a] for a in e['stay']), hops=hops, links=links, adj=links,
                sleep=[to[sleep]], eat=[to[eat]], timers={to[a]: t for a, t in e['timers'].items()}, where=where,
                route={to[a]: _four({came(b): [(w, to[z]) for w, z in nxt] for b, nxt in cases.items()})
                       for a, cases in route.items()})


def _scripts(em):
    """its em_cmd00 in GU's instructions, with 3U's map and area numbers"""
    with open(paths.GU_MAIN, 'rb') as f:
        f.seek(emc.LEN_TABLE)
        lens = f.read(emc.LEN_COUNT)
    same = {m: m for m in range(256)}
    return [[emc.em_only(emc3u.convert(s, emc3u.lens(), same, b'\x6f\0\x0c'), em, lens) for s in g]
            for g in emc3u.groups(em)]


def map_case(em, group, script, stage, number, lens):
    """what a script of its em_cmd00 does on 3U's map `stage`, as the case of GU's map `number`: for the table of a 4U
    port that comes there. Walking round n (0x36, 0x4d) is GU's 0x96, 0x97, Capcom's own change, without the flag for
    walking it backwards: _rounds() has written such a round the other way round"""
    maps = dict.fromkeys(range(256), 0) | {stage: number}
    s = emc3u.convert(emc3u.groups(em)[group][script], emc3u.lens(), maps, b'\x6f\0\x0c', {stage: DRAWN[stage]})
    toks = emc.tokens(emc.em_only(s, em, lens), lens)
    start = toks.index(bytes((0x2A, emc3u.CASE, number)))
    end = next(k for k in range(start + 1, len(toks)) if toks[k][0] == 0x2A)
    return b''.join(bytes((0x96, t[1], 0)) if t[0] == 0x36 else b'\x97' + t[1:] if t[0] == 0x4D else t
                    for t in toks[start:end])


def with_case(script, case, lens):
    """a script with one more case before the ELSE of its map switches"""
    return b''.join(case + t if t == bytes((0x2A, emc3u.ELSE)) else t for t in emc.tokens(script, lens))


# whose record of a GU map a monster without one starts from, where routes_native's, Rathian, does not go
DONORS = {12: ('/nativeNX/arc/enemy/em043_00.arc', 'em043_00', 'GU Deviljho\'s')}


def area_files(rom, em, places, sleep, eat, files, notes, host=False):
    """{kind: GU's area file} of a 3U monster on places = {3U map: GU map}. files = {kind: a GU monster's file}, whose
    records of other maps stay; sleep, eat = {3U map: area}, from the class's code (vtable entry 64); host: a 3U map
    runs in the place of the GU map, whose own walking points go"""
    import routes_native
    scripts = _scripts(em)
    plans = [_plan(em, stage, gmap, scripts, sleep[stage], eat[stage]) for stage, gmap in places.items()]
    out = {'area_patrol': _own_points(em, places, files['area_patrol'], host)}
    for kind, write in routes_native.FILES.items():
        if kind == 'map_info':
            out[kind] = write(files[kind], rom, [p | {'areas': p['stay']} for p in plans], notes)
        else:
            out[kind] = files[kind]
            for p in plans: out[kind] = write(out[kind], rom, [p], notes, DONORS.get(p['map'], routes_native.DONOR))
    return out


def _own_points(em, places, donor, host):
    """GU's area_patrol: the donor's records (host: but for these maps) and the monster's own points. One without any
    record (Diablos) stays so: no script of its GU table asks for a point"""
    bits = lambda v: struct.unpack('<I', struct.pack('<f', v))[0]
    root = xfs.parse(donor)
    table = root['RouteFindDataResource']
    theirs = table['mpArray']
    if not theirs: return donor
    if not isinstance(theirs, list): theirs = [theirs]                  # tools/xfs.py gives one record bare
    records = table['mpArray'] = [r for r in theirs if not host or r['mMapNo'] not in places.values()]
    for stage, gmap in places.items():
        for area, points in emd_points(em, stage).items():
            record = copy.deepcopy(theirs[0])
            record.update(mMapNo=gmap, mAreaNo=_gu_areas(stage)[area], mIndex=OWN_POINTS)
            shape = record['mAreaDataArray']['mpArray']
            shape = shape[0] if isinstance(shape, list) else shape
            record['mAreaDataArray']['mpArray'] = [
                dict(shape, mRadius=bits(r), mPointPos=bits(x) | bits(y) << 32 | bits(z) << 64)
                for x, y, z, r in points]
            records.append(record)
    return xfs.build(donor, root)


def _map_toml(name):
    """the package.toml of a data entry that is a 3U map, or None"""
    t = paths.package_toml(name) if name in paths.maps() else {}
    return t if 'stage_3u' in t else None


def _gu_id(gu):
    return int(gu[2:5]) | int(gu[6:8]) << 8


def _visits(name):
    """[(ID in GU, number in 3U, 3U map, GU map or a ported map's folder)] of a data entry: a port on GU's maps, or all
    who come to a 3U map; [] for any other"""
    if name in PORTS:
        em, places = PORTS[name]
        return [(alloc.monster(name)['em_id'], em, stage, where) for stage, where in places.items()]
    t = _map_toml(name)
    if not t: return []
    return [(_gu_id(gu), em, t['stage_3u'], t['folder']) for gu, (em, _, _, _) in map_monsters(name).items()]


NEAR = 0xff                         # module/patrol4u.c: a round for a monster near a point, its last step


def _rounds(em, stage):
    """{area: [(a round of word7, area it must have come from, chance in percent)]}: what its scripts ask for (op 0x36)
    under `22` (0 = any the area's other rounds do not name) and `02`. 0, 0 for one that runs these scripts in GU.
    (NEAR, p), n for one under `18`: walked while it is within n x 100 of its own point p"""
    routes, out = word7(em)[stage], {}
    if em in OWN_SCRIPTS: return {area: [(r, 0, 0) for r in rounds] for area, rounds in routes.items()}

    def walk(items, area=None, came=0, chance=100):
        for op, *it in items:
            if op == 0x36 and area is not None:
                n, backwards = it[0][:2]                        # its flags, 0x845298
                if backwards > 1: raise ValueError('monster %d asks for a round on map %d with flags %d' % (
                    em, stage, backwards))
                row = routes[area][n][::-1] if backwards else routes[area][n], came, chance
                if row not in out.setdefault(area, []): out[area].append(row)
            for label, inner in it[2] if op == 'BLOCK' else ():
                asks, n = it[0], int(label[5:]) if label[:4] == 'CASE' else 0
                if asks == 0x2a:
                    if n == stage: walk(inner, 0)
                else:
                    near = asks == 0x18 and n
                    walk(inner, n if asks == 0x07 else area,
                         (NEAR, it[1][0]) if near else n if asks == 0x22 else came,
                         n if near or asks == 0x02 else chance)
    for group in _scripts(em):
        for script in group: walk(routes4u.tree(routes4u.tokens(script)))
    for area, rounds in out.items():
        for came in {c for _, c, _ in rounds}:
            if not isinstance(came, tuple) and sum(n for _, c, n in rounds if c == came) != 100:
                raise ValueError('monster %d, map %d area %d: its rounds\' chances are not 100 %%' % (em, stage, area))
    return out


def patrols(name):
    """tools/patrol4u.py records of a data entry's walking rounds: per monster and map a mark, then its rounds. Both
    engines call a step's script 800 before the point (0x84aa58), one of group 1, whose numbers GU's tables keep"""
    import patrol4u
    out = []
    for em_id, em, stage, where in _visits(name):
        points, own = emd_points(em, stage), _scripts(em)[1]
        theirs = own if em in OWN_SCRIPTS else patrol4u.built_groups(em_id)[1]
        out.append(((em_id, where, 0xFF, 0), [], 'mark'))
        for area, rounds in sorted(_rounds(em, stage).items()):
            for i, (route, came, _) in enumerate(rounds):
                for n in {n for step in route for n in step[1:]}:
                    if own[n] != theirs[n] and (em, n) not in CHANGED and (em, n) not in INSTEAD:
                        raise ValueError('monster %d on %s: GU has another script %d in its rounds' % (em, name, n))
                route = [(p, *(INSTEAD.get((em, n), n) for n in scripts)) for p, *scripts in route]
                steps = [points[area][p] + (far, near, p, em in ROUNDS_THROUGH) for p, far, near in route]
                if isinstance(came, tuple): steps.append(points[area][came[1]] + (0, 0, came[1], 0))
                out.append(((em_id, where, _gu_areas(stage)[area], i), steps, ['its own scripts']))
    return out


def picks(name):
    """{head of a patrols() record: (GU area it must have come from or NEAR, chance)}, for module/patrol4u.c chosen()"""
    return {(em_id, where, _gu_areas(stage)[area], i):
            (NEAR if isinstance(came, tuple) else came and _gu_areas(stage)[came], chance)
            for em_id, em, stage, where in _visits(name) for area, rounds in _rounds(em, stage).items()
            for i, (_, came, chance) in enumerate(rounds)}


def _traced(em):
    """the name tools/leave4u.py's script tracer knows 3U monster em by, its scripts handed over"""
    import leave4u
    key = '3u%03d' % em
    if key not in leave4u._G:
        leave4u._G[key] = [[routes4u.tree(routes4u.tokens(s)) for s in g] for g in _scripts(em)]
        leave4u.CLASS_CONST[key] = CONST
    return key


def _walked(trace, routes, b):
    """the numbers of the routes a trace of leave4u's walks one after the other until it is in area b; None: it goes to
    another area, or not by routes alone, or jumps up a ledge, which no move of a walker does in GU"""
    out = []
    for event in trace:
        if event[0] == 'point' or event[0] == 'dest' and event[1] == 1 and event[2] not in (b, 0xFD): return None
        if event[0] != 'route': continue
        n = event[1]
        if n == 0xFF: n = next((i for i, r in enumerate(routes) if r[0] == b), None)
        if n is None or routes[n][4]: return None
        out.append(n)
        if routes[n][0] < 250: return tuple(out) if routes[n][0] == b else None
    return None


def ways(name):
    """(AR4U entries, AR4W records, AR4S records) of tools/leave4u.py for a data entry: the routes its 3U monsters leave
    each area by, for every reason to go and when they only pass, and the moves that end in the first area on the way
    (`03 02`, 0x841a4c). Its tracer runs 3U's scripts: the instructions it follows mean the same there"""
    import leave4u
    hole = {12: leave4u.STEP_KIND1['em015']}                    # Great Jaggi's walk through a hole is 4U's
    recs, walks, stops = [], [], []
    for em_id, em, stage, where in _visits(name):
        key, to = _traced(em), _gu_areas(stage)
        traces = lambda a, b, reason, phase: leave4u._traces(
            key, dict(stage=stage, area=a, next=b, reason=reason, phase=phase, posture=0))
        # one without `61` (a move runs) in its first script starts the wanted move anew in each area (Volvidon)
        run = 'run' if leave4u._gates(key, 'run')[id(leave4u._G[key][0][0])][0] else 'start'
        e, points, routes = emd_stage(em, stage), emd_points(em, stage), _routes(em, stage)
        hops = {a: [b for b, n in enumerate(row) if n == 1 and b in to] for a, row in sorted(e['dist'].items())}
        for a, b in [(a, b) for a in hops for b in hops[a]] if routes else ():
            found = {}
            for state, reason in ((1, 0), (2, 1), (leave4u.STATE_HUNGER, 3), (leave4u.STATE_CALLED, 6)):
                passing, = {_walked(t, routes[a], b) for t in traces(a, b, reason, run)} - {None}
                start = {_walked(t, routes[a], b) for t in traces(a, b, reason, 'start')} - {None}
                # no script starts there for this reason: as when it passes
                way, = start or {passing}
                found[way] = found.get(way, 0) | state
                found[passing] = found.get(passing, 0) | state << 2
            for way, states in found.items():
                last = routes[a][way[-1]]
                digs = any(step[2] in DIGS.get(em, ()) for step in last[3])
                walk = [(points[a][p][:3], radius, flag if n == way[0] else 1, branch,
                         hole.get(em, {}).get(script, 0), em in THROUGH)
                        for n in reversed(way[:-1] if digs else way)
                        for p, radius, script, flag, branch in routes[a][n][3]]
                how = leave4u.WAY_GU if not digs else leave4u.WAY_DIG_AT if walk else leave4u.WAY_DIG_START
                head = (em_id, where, to[a], to[b], states)
                recs.append(head + (
                    leave4u.KIND_ROUTE | leave4u.FLAG_ENTRY, len(walk or last[3]), leave4u.NO_COND, 0,
                    walk[0][0] if walk else points[a][last[3][0][0]][:3], points[b][last[1]][:3], how, last[2]))
                if walk: walks.append((head + (leave4u.NO_COND, len(walk), 0, how, 0, 0), walk))
        for reason in leave4u.STOP_REASONS:
            # how each area's scripts set where to: `03 02` or `03 01` with an area next to it end there
            sets = {a: {tuple(d[1:]) for t in traces(a, hops[a][0], reason, 'start')
                        for d in [x for x in t if x[0] == 'dest'][-1:]} for a in hops}
            early = {a: {kind == 2 or b in hops[a] for kind, b in v} for a, v in sets.items()}
            if not any(kind == 2 for v in sets.values() for kind, _ in v): continue
            if any(len(v) > 1 for v in early.values()):
                raise ValueError('monster %d on map %d: a condition ends its moves early (%s)' % (em, stage, sets))
            stops.append((em_id, where, reason, sorted(to[a] for a in early if early[a] == {True}), leave4u.NO_COND, 0,
                          sorted(to[a] for a in e['stay'])))
    return recs, walks, stops


def spots(name):
    """tools/spots4u.py records of SPOTS, or of a 3U map: where its visitors lie down and eat (sleep_at, eat_at of its
    package.toml)"""
    import spots4u
    t, out = _map_toml(name), []
    for kind, (stage, area, n) in SPOTS.get(name, {}).items():
        em, places = PORTS[name]
        out.append((alloc.monster(name)['em_id'], places[stage], _gu_areas(stage)[area], kind, 0, spots4u.KEEP_FACING)
                   + emd_points(em, stage)[area][n][:3])
    if not t: return out
    number = {b: a for a, b in _gu_areas(t['stage_3u']).items()}
    for gu, who in {**t['behaviour'], **t['port_routes']}.items():
        points = emd_points(map_monsters(name)[gu][0], t['stage_3u'])
        for kind, word in spots4u.KINDS.items():
            if word + '_at' not in who: continue
            area, = who[word]
            at, *other = (points[number[area]][n][:3] for n in who[word + '_at'])
            yaw = spots4u.yaw_of(at, other[0]) if other else who.get(word + '_toward', 0) << 8 or spots4u.KEEP_FACING
            out.append((_gu_id(gu), t['folder'], area, kind, 0, yaw) + at)
    return out


def map_monsters(name):
    """{GU arc: (its number in 3U, [area it sleeps in], [area it eats in], the GU arc its files start from)}: who comes
    to a 3U map (its package.toml): GU's own monsters ([routes]) and ported ones ([port_routes])"""
    t = paths.package_toml(name)
    out = {em: (t['monsters_3u'][em], b['sleep'], b['eat'], em) for em, b in t['behaviour'].items()}
    out.update({em: (p['monster_3u'], p['sleep'], p['eat'], p['donor']) for em, p in t['port_routes'].items()})
    return out


def map_files(rom, name, notes):
    """[(path, type, data)] for a 3U map's table arc: the area files of its monsters, 3U's data in the place of the host
    map's (module/port.c route_c hands them out while a quest on the map runs)"""
    t, out = paths.package_toml(name), []
    stage, gmap = t['stage_3u'], t['gu_stage']
    number = {b: a for a, b in _gu_areas(stage).items()}
    for gu, (em, sleep, eat, source) in map_monsters(name).items():
        kinds = t['routes'][gu if gu in t['routes'] else t['port_routes'][gu]['routes']]
        ents = {p: (typ, d) for p, typ, d in arcpack.read(rom.read('/nativeNX/arc/enemy/%s.arc' % source))[1]}
        theirs = {k: ents['enemy\\%s\\%s' % (k, source)] for k in alloc.ROUTE_FIELDS}
        files = {k: d for k, (_, d) in theirs.items()}
        new = area_files(rom, em, {stage: gmap}, {stage: number[sleep[0]]}, {stage: number[eat[0]]}, files, notes, True)
        out += [(alloc.route_path(gu, k, t['folder']), theirs[k][0], new[k]) for k in kinds]
    return out


if __name__ == '__main__':
    em, stage = int(sys.argv[1]), int(sys.argv[2])
    e, points, patrols = emd_stage(em, stage), emd_points(em, stage), word7(em).get(stage, {})
    print('may be sent to %s, no take-off in %s' % (e['stay'], e['no_takeoff']))
    for a, r in sorted(e['dist'].items()):
        print('area %2d: next to %s, stays %s s, %d own points, patrols %s' % (
            a, [z for z, v in enumerate(r) if v == 1], tuple(t // 60 for t in e['timers'].get(a, ())),
            len(points.get(a, ())), patrols.get(a, [])))
