"""Satellite elevation model against lidar ground elevation.

Usage: python summarise_dem.py <params.json> <sampled.csv> <out_json>
error = map elevation - lidar ground elevation (m), for plots where both lidar layers are at least `min_valid_share` valid.
wooded: lidar canopy height (95th percentile) of `wooded_m` or more.  open: below `open_m`.
Headline: mean error on wooded plots, and on open plots. Intervals: lidar sheets are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def stats(v, p, rng, ci=True):
    r = {'n': int(len(v))}
    if not len(v):
        return r
    r.update(mean=round(float(v.e.mean()), 2), median=round(float(v.e.median()), 2), mae=round(float(v.e.abs().mean()), 2),
             sd=round(float(v.e.std()), 2), share_above_5m=round(float((v.e > 5).mean()), 4))
    if ci and v.sheet.nunique() > 1:
        parts = [g.e.to_numpy() for _, g in v.groupby('sheet')]
        b = [np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))]) for _ in range(p['resamples'])]
        r['mean_ci'] = [round(float(x), 2) for x in np.percentile([x.mean() for x in b], [2.5, 97.5])]
        r['mae_ci'] = [round(float(x), 2) for x in np.percentile([np.abs(x).mean() for x in b], [2.5, 97.5])]
    return r


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    d['e'] = d['cop'] - d.ground
    v = d[(d.ground_valid >= p['min_valid_share']) & (d.lidar_valid >= p['min_valid_share']) & d.e.notna() & d.lidar_p95.notna()].copy()
    rng = np.random.default_rng(p['seed'])
    wooded, opened = v[v.lidar_p95 >= p['wooded_m']], v[v.lidar_p95 < p['open_m']]
    out = {'plots': int(len(d)), 'scored': int(len(v)), 'sheets': int(v.sheet.nunique()),
           'wooded': stats(wooded, p, rng), 'open': stats(opened, p, rng), 'all': stats(v, p, rng)}
    out['wooded_minus_open'] = round(out['wooded']['mean'] - out['open']['mean'], 2) if len(opened) else None
    he, se = p['height_edges_m'], p['slope_edges_deg']
    out['by_canopy_height'] = {f'{he[i]}-{he[i + 1]} m': stats(wooded[(wooded.lidar_p95 >= he[i]) & (wooded.lidar_p95 < he[i + 1])], p, rng, False) for i in range(len(he) - 1)}
    out['wooded_by_slope'] = {f'{se[i]}-{se[i + 1]} deg': stats(wooded[(wooded.slope_deg >= se[i]) & (wooded.slope_deg < se[i + 1])], p, rng, False) for i in range(len(se) - 1)}
    out['open_by_slope'] = {f'{se[i]}-{se[i + 1]} deg': stats(opened[(opened.slope_deg >= se[i]) & (opened.slope_deg < se[i + 1])], p, rng, False) for i in range(len(se) - 1)}
    out['wooded_by_lidar_year'] = {str(k): stats(g, p, rng, False) for k, g in wooded.groupby('lidar_year') if len(g) >= 20}
    if len(wooded) > 2:
        out['wooded_r_error_vs_canopy_mean'] = round(float(np.corrcoef(wooded.e, wooded.lidar_mean)[0, 1]), 3)
        out['wooded_error_per_m_of_mean_canopy'] = round(float(np.polyfit(wooded.lidar_mean, wooded.e, 1)[0]), 3)
        out['wooded_mean_canopy_p95'] = round(float(wooded.lidar_p95.mean()), 2)
        out['wooded_mean_canopy_mean'] = round(float(wooded.lidar_mean.mean()), 2)
    Path(out_json).write_text(json.dumps(out, indent=1))
    for k in ('plots', 'scored', 'sheets', 'wooded', 'open', 'wooded_minus_open', 'by_canopy_height', 'wooded_by_slope', 'open_by_slope', 'wooded_by_lidar_year',
              'wooded_r_error_vs_canopy_mean', 'wooded_error_per_m_of_mean_canopy', 'wooded_mean_canopy_p95', 'wooded_mean_canopy_mean'):
        print(k, out.get(k))


if __name__ == '__main__':
    main(*sys.argv[1:4])
