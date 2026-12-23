"""Recorded wetlands against the land cover map.

Usage: python summarise_wet.py <params.json> <scored.csv> <frame_counts.json> <split> <out_json>
captured: more than `capture_share` of the wetland's cells are in the map's wetland class (the lenient rule of rows 1-3, 11, 12).
called  : the wetland class is the most frequent class.
Headline: share captured, size classes weighted by their number in the frame. Watershed groups are redrawn `resamples` times.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NAMES = {10: 'tree cover', 20: 'shrubland', 30: 'grassland', 40: 'cropland', 50: 'built-up', 60: 'bare', 70: 'snow', 80: 'water', 90: 'wetland', 95: 'mangrove', 100: 'moss'}


def weighted(v, w, col):
    m = v.groupby('size')[col].mean()
    ws = pd.Series(w).reindex(m.index)
    return float((m * ws).sum() / ws.sum())


def main(params_path, csv_path, frame_path, split, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    fr = {int(k): v for k, v in json.loads(Path(frame_path).read_text())['frame'][split].items()}
    e, wc = p['size_edges_ha'], f"c{p['wetland_class']}"
    v = d[d.cells > 0].copy()
    v['captured'] = v[wc] > p['capture_share']
    v['called'] = v.top == p['wetland_class']
    out = {'wetlands': int(len(d)), 'read': int(len(v)), 'frame': fr, 'by_size': {}}
    for k, g in v.groupby('size'):
        out['by_size'][f'{e[k]}-{e[k + 1]} ha'] = {'n': int(len(g)), 'captured': int(g.captured.sum()), 'share_captured': round(float(g.captured.mean()), 4),
                                                  'called_wetland': round(float(g.called.mean()), 4), 'mean_area_share': round(float(g[wc].mean()), 4),
                                                  'map_calls': {NAMES[int(c)]: int(n) for c, n in g.top.value_counts().items()}}
    rng = np.random.default_rng(p['seed'])
    parts = [g for _, g in v.groupby('WATERSHED_GROUP_CODE')]
    cols = ['captured', 'called', wc] + [f'c{c}' for c in p['classes'] if c != p['wetland_class']]
    res = {c: [] for c in ('captured', 'called', wc)}
    for _ in range(p['resamples']):
        b = pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])
        for c in res:
            res[c].append(weighted(b, fr, c))
    out['headline'] = {'watershed_groups': len(parts)}
    for c in res:
        out['headline'][c] = {'value': round(weighted(v, fr, c), 4), 'ci': [round(float(x), 4) for x in np.nanpercentile(res[c], [2.5, 97.5])]}
    out['mean_class_shares_weighted'] = {NAMES[c]: round(weighted(v, fr, f'c{c}'), 4) for c in p['classes']}
    for c in p['classes']:
        v[f't{c}'] = v.top == c
    out['called_weighted'] = {NAMES[c]: round(weighted(v, fr, f't{c}'), 4) for c in p['classes']}
    v['lat_band'] = pd.cut(v.lat, [0, 51, 54, 57, 90])
    out['by_latitude'] = {str(k): {'n': int(len(g)), 'share_captured': round(float(g.captured.mean()), 4)} for k, g in v.groupby('lat_band')}
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(out['wetlands'], out['read'], out['headline'])
    for k, x in out['by_size'].items():
        print(k, x)
    print('class shares', out['mean_class_shares_weighted'])
    print('called', out['called_weighted'])
    print('lat', out['by_latitude'])


if __name__ == '__main__':
    main(*sys.argv[1:6])
