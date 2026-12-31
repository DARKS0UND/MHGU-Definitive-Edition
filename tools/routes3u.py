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
em_landing00 is loaded (0x82d6a0) and never read. The sleeping and eating areas are in the class's code (vtable slot 67:
0x852450 the limp move, 0x854b10 the hungry one with its chances, GU's area_eat).

GU's own files agree on Misty Peaks (3U map 12, GU map 4): Zinogre's map_info has 3U's areas and times, Duramboros'
area_link 3U's hops.

For a port (PORTS): area_files() = its GU area files, patrols() = its routes for section PT4U. The coordinates go over
as they are: every ground point of Qurupeco's lies on GU's ground too, the reshaped island included.
"""
import copy, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alloc, emdata3u, routes4u, xfs               # noqa: E402
from routes4u import RADIUS_NONE                    # noqa: E402

# areas of each map, 0 included: the length of every monster's hop rows there
AREAS = {1: 13, 2: 12, 3: 11, 4: 10, 5: 11, 6: 3, 7: 4, 12: 10}
# the Deserted Island (3U map 1, GU map 6) has other area numbers in GU; 3U's 7 and 8 are gone. From the ground both
# games' collision files share, and the hop tables of the eight monsters both games have there (118 of 118 hops equal)
ISLAND = {1: 1, 2: 3, 3: 2, 4: 7, 5: 5, 6: 9, 9: 6, 10: 8, 11: 4, 12: 10}
# {data entry: (3U monster, {3U map: GU map})}
PORTS = {'qurupeco': (3, {1: 6, 12: 4}), 'crimson_qurupeco': (51, {1: 6, 12: 4})}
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


def _gu_areas(stage):
    return ISLAND if stage == 1 else {a: a for a in range(AREAS[stage])}


def _plan(em, stage, gmap, scripts, const, sleep, eat):
    """one map in the shape the area-file writers of monsters/4u/desert_seltas/tools/routes_seltas.py take"""
    e, to = emd_stage(em, stage), _gu_areas(stage)
    where, route = routes4u.routing_scripts(scripts, stage, const, sorted(e['dist']))
    if not route:
        raise ValueError('em_cmd00 of monster %d chooses no next area on map %d' % (em, stage))
    hops = {to[a]: {to[b]: n for b, n in enumerate(row) if n >= 0 and b in to} for a, row in e['dist'].items()}
    links = {a: [b for b, n in row.items() if n == 1] for a, row in hops.items()}
    came = lambda b: b if b in (None, 0xFF) else to[b]
    return dict(map=gmap, areas=sorted(hops), stay=sorted(to[a] for a in e['stay']), hops=hops, links=links, adj=links,
                sleep=[to[sleep]], eat=[to[eat]], timers={to[a]: t for a, t in e['timers'].items()}, where=where,
                route={to[a]: {came(b): [(w, to[z]) for w, z in nxt] for b, nxt in cases.items()}
                       for a, cases in route.items()})


def area_files(rom, name, scripts, const, sleep, eat, files, notes):
    """{kind: GU's area file} of a port. files = {kind: its GU donor's file}, whose records of other maps stay;
    scripts = its em_cmd00 in GU's instructions with 3U's map and area numbers, const = the questions a script puts to
    the class whose answer is fixed (routes4u.resolve); sleep, eat = {3U map: area}, from the class's code"""
    import routes_native
    em, places = PORTS[name]
    plans = [_plan(em, stage, gmap, scripts, const, sleep[stage], eat[stage]) for stage, gmap in places.items()]
    out = {'area_patrol': _own_points(em, places, files['area_patrol'])}
    for kind, write in routes_native.FILES.items():
        if kind == 'map_info':
            out[kind] = write(files[kind], rom, [p | {'areas': p['stay']} for p in plans], notes)
        else:
            out[kind] = write(files[kind], rom, plans, notes, routes_native.DONOR)
    return out


def _own_points(em, places, donor):
    """GU's area_patrol: the donor's records and the monster's own points"""
    bits = lambda v: struct.unpack('<I', struct.pack('<f', v))[0]
    root = xfs.parse(donor)
    records = root['RouteFindDataResource']['mpArray']
    for stage, gmap in places.items():
        for area, points in emd_points(em, stage).items():
            record = copy.deepcopy(records[0])
            record.update(mMapNo=gmap, mAreaNo=_gu_areas(stage)[area], mIndex=OWN_POINTS)
            shape = record['mAreaDataArray']['mpArray']
            shape = shape[0] if isinstance(shape, list) else shape
            record['mAreaDataArray']['mpArray'] = [
                dict(shape, mRadius=bits(r), mPointPos=bits(x) | bits(y) << 32 | bits(z) << 64)
                for x, y, z, r in points]
            records.append(record)
    return xfs.build(donor, root)


def patrols(name):
    """tools/patrol4u.py records of a port ([] for any other entry): per map a mark, then its routes. The steps run its
    own scripts of group 1, whose numbers GU's table keeps; both engines call one 800 before the point (0x84aa58)"""
    if name not in PORTS: return []
    em, places = PORTS[name]
    em_id, out = alloc.monster(name)['em_id'], []
    for stage, gmap in places.items():
        points = emd_points(em, stage)
        out.append(((em_id, gmap, 0xFF, 0), [], 'mark'))
        for area, routes in sorted(word7(em)[stage].items()):
            for i, route in enumerate(routes):
                steps = [points[area][p] + (far, near, p) for p, far, near in route]
                out.append(((em_id, gmap, _gu_areas(stage)[area], i), steps, 'its own scripts'))
    return out


if __name__ == '__main__':
    em, stage = int(sys.argv[1]), int(sys.argv[2])
    e, points, patrols = emd_stage(em, stage), emd_points(em, stage), word7(em).get(stage, {})
    print('may be sent to %s, no take-off in %s' % (e['stay'], e['no_takeoff']))
    for a, r in sorted(e['dist'].items()):
        print('area %2d: next to %s, stays %s s, %d own points, patrols %s' % (
            a, [z for z, v in enumerate(r) if v == 1], tuple(t // 60 for t in e['timers'].get(a, ())),
            len(points.get(a, ())), patrols.get(a, [])))
