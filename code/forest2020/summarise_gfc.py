"""Forest map against the field survey: two headline numbers.

Usage: python summarise_gfc.py <params.json> <sampled.csv> <out_json>
Field forest = LUCAS plot land cover C (woodland), from the homogeneous-plot class. The map calls a plot forest when at least `map_forest_share` of its cells are forest.
  forest found      : of field-forest plots, the share the map calls forest.
  false forest      : of plots that are not forest in the field, the share the map calls forest.
Intervals: countries are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def rate(s, rng, p, ci=True):
    r = {'n': int(len(s)), 'map_forest': int(s.mf.sum()), 'share': round(float(s.mf.mean()), 4) if len(s) else None}
    if ci and len(s) and s.nuts0.nunique() > 1:
        parts = {k: g.mf.to_numpy() for k, g in s.groupby('nuts0')}
        keys = list(parts)
        vals = [np.concatenate([parts[k] for k in rng.choice(keys, len(keys))]).mean() for _ in range(p['resamples'])]
        r['ci'] = [round(float(v), 4) for v in np.percentile(vals, [2.5, 97.5])]
    return r


def group(lc, groups):
    for k in sorted(groups, key=len, reverse=True):
        if str(lc).startswith(k):
            return groups[k]
    return 'other'


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    rng = np.random.default_rng(p['seed'])
    out = {'params': p, 'plots': int(len(d)), 'not_read': int(d.cells.isna().sum())}
    d = d[d.cells.notna()].copy()
    d['mf'] = d.map_forest_share >= p['map_forest_share']
    d['forest'] = d.cprn.astype(str).str[0] == p['forest_letter']
    f, n = d[d.forest], d[~d.forest]
    out['forest_found'] = rate(f, rng, p)
    out['false_forest'] = rate(n, rng, p)
    out['agreement'] = round(float((d.mf == d.forest).mean()), 4)
    out['forest_by_type'] = {k: rate(g, rng, p, False) for k, g in f.groupby(f.cprn.astype(str).str[:2])}
    fa = f[f.lu.notna()]
    out['forest_with_point_attributes'] = int(len(fa))
    out['forest_by_use'] = {k: rate(g, rng, p, False) for k, g in fa.groupby(fa.lu.astype(str).where(fa.lu.astype(str).isin(['U120']), 'other use'))}
    out['forest_by_tree_height'] = {str(k): rate(g, rng, p, False) for k, g in fa.groupby(fa.tree_h.fillna(-1))}
    out['nonforest_by_group'] = {k: rate(g, rng, p, False) for k, g in n.groupby(n.cprn.map(lambda c: group(c, p['groups'])))}
    out['nonforest_codes_most_called_forest'] = {k: rate(g, rng, p, False) for k, g in n.groupby('cprn') if len(g) >= 20 and g.mf.mean() >= 0.1}
    out['countries'] = int(d.nuts0.nunique())
    out['by_country_forest_found'] = {k: rate(g, rng, p, False) for k, g in f.groupby('nuts0') if len(g) >= 30}
    out['map_share_split'] = {'forest_plots_share_quartiles': [round(float(v), 3) for v in f.map_forest_share.quantile([.25, .5, .75])],
                              'mixed_plots_10_to_90pct': int(((d.map_forest_share > .1) & (d.map_forest_share < .9)).sum())}
    Path(out_json).write_text(json.dumps(out, indent=1))
    for k in ('plots', 'not_read', 'forest_found', 'false_forest', 'agreement', 'forest_by_type', 'forest_by_use', 'forest_by_tree_height', 'map_share_split'):
        print(k, out[k])
    print('nonforest', {k: (v['map_forest'], v['n']) for k, v in out['nonforest_by_group'].items()})
    print('codes', {k: (v['map_forest'], v['n']) for k, v in out['nonforest_codes_most_called_forest'].items()})
    print('country', {k: (v['map_forest'], v['n']) for k, v in out['by_country_forest_found'].items()})


if __name__ == '__main__':
    main(*sys.argv[1:4])
