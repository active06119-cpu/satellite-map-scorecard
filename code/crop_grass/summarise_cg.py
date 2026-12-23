"""Cropland and grassland on the land cover map against farmers' declarations.

Usage: python summarise_cg.py <params.json> <sampled.csv> <out_json>
Declared classes (HCAT3 code):
  annual crop : arable crops (3301...) except plants harvested green other than silage maize, and except fallow.
  grassland   : pasture, meadow, grassland (3302...).
  set aside   : temporary forage (grass, clover, lucerne ...), fallow, permanent crops, everything else. Reported apart.
The map "calls" a parcel by its most frequent class.
Headline: of annual crop parcels, share called cropland; of grassland parcels, share called grassland.
Intervals: grid cells of `grid_deg` degrees are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NAMES = {10: 'tree cover', 20: 'shrubland', 30: 'grassland', 40: 'cropland', 50: 'built-up', 60: 'bare', 70: 'snow', 80: 'water', 90: 'wetland', 95: 'mangrove', 100: 'moss'}


def declared(code, p):
    c = str(code).split('.')[0]
    if c.startswith(p['grass_prefix']):
        return 'grassland'
    if c.startswith(p['annual_prefix']):
        if c in p['annual_include_codes'] or not any(c.startswith(x) for x in p['annual_exclude_prefixes']):
            return 'annual_crop'
    return 'set_aside'


def rate(v, hit, p, rng, ci=True):
    r = {'n': int(len(v)), 'yes': int(hit.sum()), 'share': round(float(hit.mean()), 4) if len(v) else None}
    if ci and len(v) and v.grid.nunique() > 1:
        parts = [h.to_numpy() for _, h in hit.groupby(v.grid)]
        vals = [np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))]).mean() for _ in range(p['resamples'])]
        r['ci'] = [round(float(x), 4) for x in np.percentile(vals, [2.5, 97.5])]
    return r


def called(v):
    return {NAMES[int(k)]: int(n) for k, n in v.top.value_counts().items()}


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    d['decl'] = [declared(c, p) for c in d.EC_hcat_c]
    d['grid'] = np.floor(d.lon / p['grid_deg']).astype(int).astype(str) + '_' + np.floor(d.lat / p['grid_deg']).astype(int).astype(str)
    v = d[d.cells > 0].copy()
    rng = np.random.default_rng(p['seed'])
    out = {'parcels': int(len(d)), 'read': int(len(v)), 'declared': v.decl.value_counts().to_dict()}
    for key, cls in (('annual_crop', p['map_cropland']), ('grassland', p['map_grassland'])):
        s = v[v.decl == key]
        hit = s.top == cls
        o = {'found': rate(s, hit, p, rng), 'map_calls': called(s), 'mean_share_of_cells_in_class': round(float(s[f'c{cls}'].mean()), 4),
             'by_file': {k: rate(g, g.top == cls, p, rng, False) for k, g in s.groupby('file')},
             'by_ha': {str(k): rate(g, g.top == cls, p, rng, False) for k, g in s.groupby(pd.cut(s.ha, p['ha_edges']))}}
        if key == 'annual_crop':
            o['by_declared_crop'] = {k: rate(g, g.top == cls, p, rng, False) for k, g in s.groupby('EC_hcat_n') if len(g) >= 100}
        out[key] = o
    sa = v[v.decl == 'set_aside']
    out['set_aside'] = {k: dict(n=int(len(g)), map_calls=called(g)) for k, g in sa.groupby('EC_hcat_n') if len(g) >= 60}
    both = v[v.decl.isin(['annual_crop', 'grassland'])]
    b2 = both[both.top.isin([p['map_cropland'], p['map_grassland']])]
    right = ((b2.decl == 'annual_crop') & (b2.top == p['map_cropland'])) | ((b2.decl == 'grassland') & (b2.top == p['map_grassland']))
    out['two_class_agreement'] = rate(b2, right, p, rng)
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(out['parcels'], out['read'], out['declared'])
    for key in ('annual_crop', 'grassland'):
        o = out[key]
        print(key, o['found'], o['map_calls'], o['mean_share_of_cells_in_class'])
        print('  by_file', {k: (x['yes'], x['n']) for k, x in o['by_file'].items()}, 'by_ha', {k: x['share'] for k, x in o['by_ha'].items()})
        if 'by_declared_crop' in o:
            print('  by_crop', {k: x['share'] for k, x in o['by_declared_crop'].items()})
    print('set_aside', out['set_aside'])
    print('two_class', out['two_class_agreement'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
