"""Biomass map against field plots: mean absolute error in Mg/ha.

Usage: python summarise_agb.py <params.json> <sampled.csv> <out_json>
Headline: mean absolute difference between the map cell at the plot centre and the plot's woody above-ground biomass.
Intervals: map-sheet blocks are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def stats(v, m='map_agb', t='agb_woody'):
    e = v[m] - v[t]
    r = {'n': int(len(v))}
    if len(v):
        r.update(mae=round(float(e.abs().mean()), 2), bias=round(float(e.mean()), 2), rmse=round(float(np.sqrt((e ** 2).mean())), 2),
                 field_mean=round(float(v[t].mean()), 2), map_mean=round(float(v[m].mean()), 2))
        if len(v) > 2 and v[m].std() > 0 and v[t].std() > 0:
            r['r'] = round(float(np.corrcoef(v[m], v[t])[0, 1]), 3)
    return r


def boot(v, fn, p, rng):
    parts = [g for _, g in v.groupby('block')]
    vals = []
    for _ in range(p['resamples']):
        s = pd.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])
        vals.append(fn(s))
    return [round(float(x), 2) for x in np.percentile(vals, [2.5, 97.5])]


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path, dtype={'id_pe': str})
    rng = np.random.default_rng(p['seed'])
    out = {'params': p, 'plots': int(len(d)), 'not_read': int(d.map_agb.isna().sum())}
    d = d[d.map_agb.notna()].copy()
    out['blocks'] = int(d.block.nunique())
    out['headline'] = stats(d)
    out['headline']['mae_ci'] = boot(d, lambda s: (s.map_agb - s.agb_woody).abs().mean(), p, rng)
    out['headline']['bias_ci'] = boot(d, lambda s: (s.map_agb - s.agb_woody).mean(), p, rng)
    out['headline']['relative_mae'] = round(out['headline']['mae'] / out['headline']['field_mean'], 3)
    out['field_mean_as_guess_mae'] = round(float((d.agb_woody - d.agb_woody.mean()).abs().mean()), 2)
    out['against_total_biomass'] = stats(d, t='agb_total')
    out['mean_of_3x3_cells'] = stats(d, m='map_agb_3x3')
    e = p['agb_edges']
    out['by_field_biomass'] = {f'{e[i]}-{e[i + 1]}': stats(d[(d.agb_woody >= e[i]) & (d.agb_woody < e[i + 1])]) for i in range(len(e) - 1)}
    out['by_year'] = {int(k): stats(g) for k, g in d.groupby('year')}
    out['by_cover'] = {str(k): stats(g) for k, g in d.groupby(d.type_couv.fillna('none'))}
    out['by_plot_type'] = {str(k): stats(g) for k, g in d.groupby('type_pe')}
    out['map_zero_cells'] = int((d.map_agb == 0).sum())
    bm = d.groupby('block').agg(n=('agb_woody', 'size'), field=('agb_woody', 'mean'), map=('map_agb', 'mean'))
    bm = bm[bm.n >= 30]
    out['block_means'] = {'blocks_with_30_plots': int(len(bm)), 'mae_of_block_means': round(float((bm['map'] - bm.field).abs().mean()), 2) if len(bm) else None,
                          'r': round(float(np.corrcoef(bm['map'], bm.field)[0, 1]), 3) if len(bm) > 2 else None}
    Path(out_json).write_text(json.dumps(out, indent=1))
    for k in ('plots', 'not_read', 'blocks', 'headline', 'field_mean_as_guess_mae', 'against_total_biomass', 'mean_of_3x3_cells', 'map_zero_cells', 'block_means'):
        print(k, out[k])
    for k in ('by_field_biomass', 'by_cover', 'by_plot_type', 'by_year'):
        print(k, {a: (b['n'], b.get('mae'), b.get('bias')) for a, b in out[k].items()})


if __name__ == '__main__':
    main(*sys.argv[1:4])
