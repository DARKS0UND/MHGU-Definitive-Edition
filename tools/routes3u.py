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
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emdata3u                                     # noqa: E402
from routes4u import RADIUS_NONE                    # noqa: E402

# areas of each map, 0 included: the length of every monster's hop rows there
AREAS = {1: 13, 2: 12, 3: 11, 4: 10, 5: 11, 6: 3, 7: 4, 12: 10}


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


if __name__ == '__main__':
    em, stage = int(sys.argv[1]), int(sys.argv[2])
    e, points, patrols = emd_stage(em, stage), emd_points(em, stage), word7(em).get(stage, {})
    print('may be sent to %s, no take-off in %s' % (e['stay'], e['no_takeoff']))
    for a, r in sorted(e['dist'].items()):
        print('area %2d: next to %s, stays %s s, %d own points, patrols %s' % (
            a, [z for z, v in enumerate(r) if v == 1], tuple(t // 60 for t in e['timers'].get(a, ())),
            len(points.get(a, ())), patrols.get(a, [])))
