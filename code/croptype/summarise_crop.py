"""Crop type map against farmers' declarations.

Usage: python summarise_crop.py <params.json> <sampled.csv> <out_json>
The map calls a parcel maize (or winter cereal) when at least `map_share` of its valid cells carry that crop.
  found : of parcels declared as the crop, the share the map calls the crop.
  false : of parcels declared as something else, the share the map calls the crop.
For winter cereals, parcels declared as spring cereals or other small grains (oats, triticale, spelt, season not stated, or 'cereals' with no species named) are left out of both and reported apart.
Intervals: grid cells of `grid_deg` degrees are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def rate(v, col, p, rng, ci=True):
    r = {'n': int(len(v)), 'map_yes': int(v[col].sum()), 'share': round(float(v[col].mean()), 4) if len(v) else None}
    if ci and len(v) and v.grid.nunique() > 1:
        parts = [g[col].to_numpy() for _, g in v.groupby('grid')]
        vals = [np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))]).mean() for _ in range(p['resamples'])]
        r['ci'] = [round(float(x), 4) for x in np.percentile(vals, [2.5, 97.5])]
    return r


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    # declarations that name no species ('winter_unspecified_cereals', 'cereal', ...) cannot be scored as cereal or non-cereal: set aside
    d.loc[(d.cls == 'other') & d.EC_hcat_n.astype(str).str.contains('cereal'), 'cls'] = 'other_small_grain'
    rng = np.random.default_rng(p['seed'])
    out = {'params': p, 'parcels': int(len(d)), 'by_file': d.file.value_counts().to_dict()}
    d['grid'] = (np.floor(d.lon / p['grid_deg'])).astype(int).astype(str) + '_' + (np.floor(d.lat / p['grid_deg'])).astype(int).astype(str)
    for key, crop in (('maize', ['maize']), ('wc', ['winter_cereal'])):
        v = d[d[f'{key}_cells'] > 0].copy()
        v['yes'] = v[f'{key}_share'] >= p['map_share']
        o = {'not_read': int(len(d) - len(v))}
        truth = v.cls.isin(crop)
        if key == 'wc':
            aside = v.cls.isin(['spring_cereal', 'other_small_grain'])
            o['spring_cereal_called_winter_cereal'] = rate(v[v.cls == 'spring_cereal'], 'yes', p, rng, False)
            o['other_small_grain_called_winter_cereal'] = rate(v[v.cls == 'other_small_grain'], 'yes', p, rng, False)
            o['other_small_grain_by_name'] = {k: rate(g, 'yes', p, rng, False) for k, g in v[v.cls == 'other_small_grain'].groupby('EC_hcat_n') if len(g) >= 20}
        else:
            aside = pd.Series(False, index=v.index)
        f, n = v[truth], v[~truth & ~aside]
        o['found'] = rate(f, 'yes', p, rng)
        o['false'] = rate(n, 'yes', p, rng)
        o['found_by_file'] = {k: rate(g, 'yes', p, rng, False) for k, g in f.groupby('file')}
        o['false_by_file'] = {k: rate(g, 'yes', p, rng, False) for k, g in n.groupby('file')}
        o['found_by_name'] = {k: rate(g, 'yes', p, rng, False) for k, g in f.groupby('EC_hcat_n')}
        o['found_by_ha'] = {str(k): rate(g, 'yes', p, rng, False) for k, g in f.groupby(pd.cut(f.ha, [0, 2, 5, 1e9]))}
        o['false_by_declared_crop'] = {k: rate(g, 'yes', p, rng, False) for k, g in n.groupby('EC_hcat_n') if g.yes.sum() >= 5}
        o['missed_parcels_map_says_not_cropland'] = int((f[~f.yes][f'{key}_notcrop'] >= 0.5).sum())
        o['missed_parcels'] = int((~f.yes).sum())
        out[key] = o
        print(key, {k: o[k] for k in ('not_read', 'found', 'false', 'missed_parcels', 'missed_parcels_map_says_not_cropland')})
        print('  found_by_file', {k: (x['map_yes'], x['n']) for k, x in o['found_by_file'].items()}, 'false_by_file', {k: (x['map_yes'], x['n']) for k, x in o['false_by_file'].items()})
        print('  by_name', {k: (x['map_yes'], x['n']) for k, x in o['found_by_name'].items()}, 'by_ha', {k: (x['map_yes'], x['n']) for k, x in o['found_by_ha'].items()})
        print('  false_by_crop', {k: (x['map_yes'], x['n']) for k, x in o['false_by_declared_crop'].items()})
        if key == 'wc':
            print('  spring', o['spring_cereal_called_winter_cereal'], 'other small grain', {k: (x['map_yes'], x['n']) for k, x in o['other_small_grain_by_name'].items()})
    Path(out_json).write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:4])
