"""Forest type on the map against the cover type of the government inventory.

Usage: python score_type.py <params.json> <plots.csv> <map.tif> <dev|test> <out.csv> <out_json>
Plots: Quebec fifth inventory sample plots as prepared in row 8 (`../row8_biomass/src/prep_plots.py`), same development/test blocks.
Record: cover type of the stand the plot lies in (type_couv): R = conifer, F = broadleaved, M = mixed.
Map: value of the 100 m cell that holds the plot. Needleleaf (1, 3) = R, broadleaf (2, 4) = F, mixed (5) = M; 0 = type unknown, 255 = no data.
Headline: share of plots where map type equals record type, among plots where the map gives a type.
Intervals: map-sheet blocks are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio


def rate(v, col, p, rng, ci=True):
    r = {'n': int(len(v)), 'yes': int(v[col].sum()), 'share': round(float(v[col].mean()), 4) if len(v) else None}
    if ci and len(v) and v.block.nunique() > 1:
        parts = [g[col].to_numpy() for _, g in v.groupby('block')]
        vals = [np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))]).mean() for _ in range(p['resamples'])]
        r['ci'] = [round(float(x), 4) for x in np.percentile(vals, [2.5, 97.5])]
    return r


def main(params_path, plots_csv, map_path, split, out_csv, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(plots_csv, dtype={'id_pe': str})
    d = d[d.split == split].copy()
    with rasterio.open(map_path) as s:
        b = s.bounds
        inside = (d.lon > b.left) & (d.lon < b.right) & (d.lat > b.bottom) & (d.lat < b.top)
        d['map_value'] = -1
        d.loc[inside, 'map_value'] = [int(x[0]) for x in s.sample(list(zip(d.lon[inside], d.lat[inside])))]
    d['map_type'] = d.map_value.astype(str).map(p['legend'])
    d.to_csv(out_csv, index=False)
    rng = np.random.default_rng(p['seed'])
    out = {'plots': int(len(d)), 'outside_window': int((d.map_value == -1).sum()), 'map_no_data': int((d.map_value == p['nodata']).sum()),
           'map_type_unknown': int((d.map_value == p['unknown']).sum()), 'blocks': int(d.block.nunique())}
    v = d[d.map_type.notna()].copy()
    v['agree'] = v.map_type == v.type_couv
    out['headline'] = rate(v, 'agree', p, rng)
    out['confusion_record_rows_map_cols'] = {r: {c: int(((v.type_couv == r) & (v.map_type == c)).sum()) for c in 'RFM'} for r in 'RFM'}
    out['by_record_type'] = {r: rate(v[v.type_couv == r], 'agree', p, rng) for r in 'RFM'}
    out['by_map_type'] = {c: rate(v[v.map_type == c], 'agree', p, rng, False) for c in 'RFM'}
    pure = v[v.type_couv.isin(['R', 'F']) & v.map_type.isin(['R', 'F'])]
    out['pure_vs_pure'] = rate(pure, 'agree', p, rng)
    opp = v[v.type_couv.isin(['R', 'F'])].copy()
    opp['opposite'] = opp.map_type.isin(['R', 'F']) & (opp.map_type != opp.type_couv)
    out['pure_record_called_opposite'] = rate(opp, 'opposite', p, rng)
    out['guess_most_common_record_type'] = round(float(v.type_couv.value_counts(normalize=True).max()), 4)
    out['record_mix'] = v.type_couv.value_counts(normalize=True).round(4).to_dict()
    out['map_mix'] = v.map_type.value_counts(normalize=True).round(4).to_dict()
    out['by_height_class'] = {str(k): rate(g, 'agree', p, rng, False) for k, g in v.groupby('cl_haut')}
    out['by_density_class'] = {str(k): rate(g, 'agree', p, rng, False) for k, g in v.groupby('cl_dens')}
    out['by_year'] = {str(k): rate(g, 'agree', p, rng, False) for k, g in v.groupby('year')}
    Path(out_json).write_text(json.dumps(out, indent=1))
    for k, x in out.items():
        print(k, x)


if __name__ == '__main__':
    main(*sys.argv[1:7])
