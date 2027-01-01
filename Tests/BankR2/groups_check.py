from pathlib import Path
import math, collections, statistics as st, sys, re, json
d = Path(sys.argv[1])

def read(p):
    return p.read_text(errors='replace')
s = read(d / 'server.log')

def rows(s, k):
    for line in s.splitlines():
        if 'R2NET ' + k + ' ' in line:
            yield {a: float(b) for a, b in re.findall('(\\w+)=(-?[\\d.]+)', line)}
server = list(rows(s, 'POS'))
sets = list(rows(s, 'SET'))
ends = list(rows(s, 'END'))
players = sorted(set((int(a['id']) for a in sets)))
result = {'hash': read(d / 'map.txt'), 'connections': re.findall('R2NET CONNECTIONS (\\d+)', s), 'players': players, 'complete': 'R2NET DONE' in s, 'runs': []}

def point(r):
    return [r[k] for k in 'XYZ']

def med(a):
    return round(st.median(a), 1) if a else None
for i in range(4):
    for side in [1, -1]:
        group = [x for x in sets if x['r'] == i and x['Y'] * side > 0]
        ids = [int(x['id']) for x in group]
        times = {int(y['id']): y['time'] for y in ends if y['r'] == i and y['id'] in ids}
        result['runs'].append(dict(round=i, side=side, teams=[[int(x['id']) for x in group if x['group'] == g] for g in [0, 1]], east=[int(x['id']) for x in group if x['east']], times=times, median_ms=med([t for t in times.values() if t > 0]), blocked=[p for p in ids if times.get(p, -1) < 0]))
result['clients'] = {}
indexed = collections.defaultdict(list)
for p in server:
    indexed[p['r'], p['id']].append(p)
for f in sorted(d.glob('client*.log')):
    c = read(f)
    starts = list(rows(c, 'START'))
    obs = list(rows(c, 'OBS'))
    errors = []
    final = []
    for o in obs:
        path = indexed[o['r'], o['id']]
        if not path:
            continue
        nearest = min(path, key=lambda p: abs(p['t'] - o['t']))
        if abs(nearest['t'] - o['t']) > 100:
            continue
        delta = math.dist(point(o), point(nearest))
        if o['t'] < 3000:
            errors.append(delta)
        if o['t'] > 4500:
            final.append(delta)
    result['clients'][f.stem] = dict(starts=len(starts), id=starts[0]['id'] if starts else None, observed=len(set((o['id'] for o in obs))), max_start_ms=max((x['t'] for x in starts), default=None), median_movement_delta_cm=med(errors), max_settled_delta_cm=round(max(final), 2) if final else None)
(d / 'summary.json').write_text(json.dumps(result, indent=2))
for r in result['runs']:
    print(r)
print(result['clients'])
n = int(sys.argv[2])
assert result['complete'] and len(sets) == len(ends) == 4 * n and all((a['ok'] == 1 for a in sets))
assert len(players) == n and len(result['clients']) == n
assert {p['id'] for p in result['clients'].values()} == set(players)
assert all((p['starts'] == 4 and p['observed'] == n and (p['max_settled_delta_cm'] is not None) and (p['max_settled_delta_cm'] < 2) for p in result['clients'].values()))
assert all((not r['blocked'] and len(r['times']) == n // 2 and all((len(g) == n // 4 for g in r['teams'])) for r in result['runs']))
