import re, json, math, statistics as st, csv, datetime as dt
from pathlib import Path
import sys
base = Path(sys.argv[1])
results = {}
for d in [base / 'summary.json']:
    data = json.loads(d.read_text())
    d = d.parent
    if not data['complete']:
        continue
    s = (d / 'server.log').read_text(errors='replace')

    def millis(t):
        return int(dt.datetime.strptime(t, '%Y.%m.%d-%H.%M.%S:%f').replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    times = [millis(t) for t in re.findall('^\\[([^\\]]+)\\].*?R2NET (?:SET|DONE) ', s, re.M)]
    assert times
    rows = [r for r in csv.DictReader((d / 'delay.csv').open()) if min(times) <= int(r['unix_ms']) <= max(times)]
    n = len(data['players'])
    metrics = {'version': data['hash'], 'num': n, 'connections': data['connections'], 'joins': s.count('Join succeeded:'), 'rounds': len(data['runs']) // 2}
    for way in ['up', 'down']:
        sample = [r for r in rows if r['direction'] == way]
        ms = sorted((float(r['delay_ms']) for r in sample if r['discarded'] == '0'))
        assert len(set((r['client'] for r in sample))) == n
        metrics[way] = dict(count=len(sample), dropped=len(sample) - len(ms), loss_pct=round(100 * (1 - len(ms) / len(sample)), 3), median_ms=round(st.median(ms), 3), p95_ms=ms[int(0.95 * len(ms))])
    values = [t for r in data['runs'] for t in r['times'].values() if t > 0]
    metrics.update(crossings=len(values), blocked=[x for r in data['runs'] for x in r['blocked']], median_ms=st.median(values) if values else None, by_side=[st.median([t for r in data['runs'] if r['side'] == side for t in r['times'].values() if t > 0]) for side in [1, -1]])
    cs = list(data['clients'].values())
    metrics['observed'] = min((c['observed'] for c in cs))
    metrics['starts'] = sum((c['starts'] for c in cs))
    metrics['max_final_delta_cm'] = max((c['max_settled_delta_cm'] for c in cs))
    metrics['movement_medians_cm'] = [c['median_movement_delta_cm'] for c in cs]
    metrics['disconnect_events'] = [line[:140] for f in d.glob('*.log') for line in f.read_text(errors='replace').splitlines() if re.search('NetworkFailure:|Connection TIMED OUT|Connection lost|Join failure:', line, re.I)]
    gaps = []
    for i in range(4):
        samples = sorted(set(map(int, re.findall('R2NET POS r=' + str(i) + ' t=(\\d+)', s))))
        gaps.append(max((b - a for a, b in zip(samples, samples[1:]))))
    metrics['largest_sample_gap_ms_by_round'] = gaps
    results[d.name] = metrics
    print(d.name, metrics)
(base / 'metrics.json').write_text(json.dumps(results, indent=2))
