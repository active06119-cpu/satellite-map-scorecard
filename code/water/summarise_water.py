"""Recorded lakes against the surface water map.

Usage: python summarise_water.py <params.json> <scored.csv> <frame_counts.json> <split> <out_json>
captured: more than `capture_share` of the lake's cells have water in at least `occurrence_min` percent of observations.
Headline: lakes of `headline_min_ha` or more, size classes weighted by their number in the frame.
Intervals: watershed groups are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def weighted(v, w, col):
    m = v.groupby('size')[col].mean()
    ws = pd.Series(w).reindex(m.index)
    return float((m * ws).sum() / ws.sum())


def main(params_path, csv_path, frame_path, split, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    fr = {int(k): v for k, v in json.loads(Path(frame_path).read_text())['frame'][split].items()}
    edges = p['size_edges_ha']
    out = {'lakes': int(len(d)), 'status': d.status.value_counts().to_dict(), 'frame': fr}
    v = d[d.status == 'ok'].copy()
    v['captured'] = v.share > p['capture_share']
    v['half'] = v.share >= 0.5
    v['any'] = v.share_any > p['capture_share']
    v['ring_hit'] = v.ring_share > p['capture_share']
    out['by_size'] = {}
    for k, g in v.groupby('size'):
        out['by_size'][f'{edges[k]}-{edges[k + 1]} ha'] = {
            'n': int(len(g)), 'captured': int(g.captured.sum()), 'share_captured': round(float(g.captured.mean()), 4),
            'at_least_half_marked': round(float(g.half.mean()), 4), 'captured_any_water': round(float(g['any'].mean()), 4),
            'mean_area_share': round(float(g.share.mean()), 4), 'median_cells': float(g.cells.median()),
            'ring_mean_share': round(float(g.ring_share.mean()), 4), 'ring_captured': round(float(g.ring_hit.mean()), 4)}
    first = [i for i, e in enumerate(edges[:-1]) if e >= p['headline_min_ha']][0]
    h = v[v['size'] >= first]
    rng = np.random.default_rng(p['seed'])
    parts = [g for _, g in h.groupby('WATERSHED_GROUP_CODE')]
    res = {c: [] for c in ('captured', 'half', 'share', 'ring_share')}
    for _ in range(p['resamples']):
        b = pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])
        for c in res:
            res[c].append(weighted(b, fr, c))
    out['headline'] = {'lakes': int(len(h)), 'watershed_groups': len(parts)}
    for c in res:
        out['headline'][c] = {'value': round(weighted(h, fr, c), 4), 'ci': [round(float(x), 4) for x in np.nanpercentile(res[c], [2.5, 97.5])]}
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(json.dumps(out['status']), json.dumps(out['headline']))
    for k, x in out['by_size'].items():
        print(k, x)


if __name__ == '__main__':
    main(*sys.argv[1:6])
