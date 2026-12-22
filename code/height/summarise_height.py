"""Compare each map's plot height with the lidar plot height.

Usage: python summarise_height.py <params.json> <sampled.csv> <out_json>
Plot height = 95th percentile of the 1 m heights in a 30 m square (GLAD: the 30 m class height at the centre).
Scored plots: lidar valid on at least `min_valid_share` of the square, a listed lidar year that is not later than the sheet file, map read, and the map's year within `max_year_gap` years of the lidar year.
Headline: mean absolute error in metres on wooded plots (lidar height >= `wooded_m`).
Also: bias (map minus lidar), share within 5 m, correlation, by lidar height class, share of wooded plots the map calls unwooded,
share of unwooded plots the map calls wooded. Intervals: sheets are redrawn `resamples` times with a fixed seed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def stats(s, col, w):
    e = (s[col] - s.lidar_p95).to_numpy()
    out = {'n': int(len(s)), 'mae_m': round(float(np.abs(e).mean()), 2), 'bias_m': round(float(e.mean()), 2),
           'within_5m': round(float((np.abs(e) <= 5).mean()), 4), 'called_unwooded': round(float((s[col] < w).mean()), 4)}
    if len(s) > 2 and s[col].std() > 0:
        out['r'] = round(float(np.corrcoef(s[col], s.lidar_p95)[0, 1]), 3)
    return out


def boot(s, fn, p, rng):
    sheets = s.sheet.unique()
    parts = {k: g for k, g in s.groupby('sheet')}
    vals = []
    for _ in range(p['resamples']):
        pick = rng.choice(sheets, len(sheets))
        vals.append(fn(pd.concat([parts[k] for k in pick])))
    return [round(float(v), 3) for v in np.percentile(vals, [2.5, 97.5])]


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    rng = np.random.default_rng(p['seed'])
    w = p['wooded_m']
    d['meta_year'] = pd.to_datetime(d.meta_date, errors='coerce').dt.year
    base = d[(d.lidar_valid >= p['min_valid_share']) & (d.lidar_year > 0) & (d.file_year > 0) & (d.lidar_year <= d.file_year)]
    out = {'params': p, 'plots': int(len(d)), 'sheets': int(d.sheet.nunique()), 'lidar_usable': int(len(base)), 'no_lidar_year': int((d.lidar_year <= 0).sum()), 'listed_later_than_file': int((d.lidar_year > d.file_year).sum()),
           'lidar_wooded': int((base.lidar_p95 >= w).sum()), 'lidar_p95_quartiles': [round(float(v), 1) for v in base.lidar_p95.quantile([.25, .5, .75])], 'maps': {}}
    sel = {}
    for name, col, ok, gap in (('meta', 'meta_p95', base.meta_valid >= p['min_valid_share'], (base.meta_year - base.lidar_year).abs()),
                               ('glclu', 'glclu_m', base.glclu_m >= 0, (p['glclu_year'] - base.lidar_year).abs())):
        s_all = base[ok.fillna(False)]
        s = s_all[gap[s_all.index] <= p['max_year_gap']]
        sel[name] = s
        wd, un = s[s.lidar_p95 >= w], s[s.lidar_p95 < w]
        r = {'read': int(len(s_all)), 'within_year_gap': int(len(s)), 'sheets': int(s.sheet.nunique()), 'wooded': stats(wd, col, w)}
        r['wooded']['mae_ci'] = boot(wd, lambda x: np.abs(x[col] - x.lidar_p95).mean(), p, rng)
        r['wooded']['bias_ci'] = boot(wd, lambda x: (x[col] - x.lidar_p95).mean(), p, rng)
        r['unwooded'] = {'n': int(len(un)), 'called_wooded': round(float((un[col] >= w).mean()), 4) if len(un) else None}
        e = p['height_edges_m']
        r['by_height'] = {f'{a}-{b}': stats(wd[(wd.lidar_p95 >= a) & (wd.lidar_p95 < b)], col, w) for a, b in zip(e[:-1], e[1:]) if ((wd.lidar_p95 >= a) & (wd.lidar_p95 < b)).sum()}
        far = s_all[(gap[s_all.index] > p['max_year_gap']) & (s_all.lidar_p95 >= w)]
        r['outside_year_gap_wooded'] = stats(far, col, w) if len(far) else None
        r['by_leaf'] = {str(k): stats(g, col, w) for k, g in wd.groupby('leaf_on')}
        if name == 'meta':   # second measure for the 1 m map: mean height of the square instead of its 95th percentile
            e2 = (wd.meta_mean - wd.lidar_mean).to_numpy()
            r['wooded_mean_height'] = {'n': int(len(wd)), 'mae_m': round(float(np.abs(e2).mean()), 2), 'bias_m': round(float(e2.mean()), 2),
                                       'r': round(float(np.corrcoef(wd.meta_mean, wd.lidar_mean)[0, 1]), 3)}
        out['maps'][name] = r
    both = sel['meta'].index.intersection(sel['glclu'].index)
    s = base.loc[both]
    s = s[s.lidar_p95 >= w]
    if len(s):
        f = lambda x: np.abs(x.meta_p95 - x.lidar_p95).mean() - np.abs(x.glclu_m - x.lidar_p95).mean()  # noqa: E731
        out['meta_minus_glclu_mae'] = {'n': int(len(s)), 'meta': stats(s, 'meta_p95', w), 'glclu': stats(s, 'glclu_m', w), 'point': round(float(f(s)), 2), 'ci': boot(s, f, p, rng)}
    Path(out_json).write_text(json.dumps(out, indent=1))
    print({k: out[k] for k in ('plots', 'sheets', 'lidar_usable', 'lidar_wooded', 'lidar_p95_quartiles')})
    for k, r in out['maps'].items():
        print(k, r['read'], r['within_year_gap'], r['sheets'], r['wooded'], r['unwooded'])
        print('   by height', r['by_height'])
        print('   far', r['outside_year_gap_wooded'], '| leaf', r['by_leaf'], '| mean', r.get('wooded_mean_height'))
    print('meta - glclu', out.get('meta_minus_glclu_mae'))


if __name__ == '__main__':
    main(*sys.argv[1:4])
