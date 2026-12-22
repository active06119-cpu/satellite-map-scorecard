"""Turn fires.csv + outside.json into the scorecard numbers, with bootstrap intervals.

Usage: python summarise.py <params.json> <score_dir> <out_json>
A fire counts as captured when the map marks more than `min_share` of the perimeter as burned in the fire year
(Hansen: loss year = fire year or the next one, where the next one exists in the product).
Intervals: fires are redrawn within year x size class (`resamples` times, fixed seed).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(params_path, score_dir, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(Path(score_dir) / 'fires.csv')
    edges = p['size_edges_ha']
    labels = [f'{a:g}-{b:g}' if b < 1e8 else f'{a:g}+' for a, b in zip(edges[:-1], edges[1:])]
    d['cls'] = pd.cut(d.ha, edges, right=False, labels=labels).astype(str)
    d['mcd'] = d.mcd_share > p['min_share']
    hcol = np.where(d.year < p['hansen_last_year'], d.hansen_share_y_y1, d.hansen_share_y)
    d['hansen'] = hcol > p['min_share']
    rng = np.random.default_rng(p['seed'])
    groups = [g.index.to_numpy() for _, g in d.groupby(['year', 'cls'])]
    draws = [np.concatenate([rng.choice(ix, len(ix)) for ix in groups]) for _ in range(p['resamples'])]

    def stat(mask, col):
        s = d[mask]
        if not len(s):
            return {'n': 0}
        vals = [d.loc[ix][mask.loc[ix].to_numpy()][col].mean() for ix in draws]
        lo, hi = np.nanpercentile(vals, [2.5, 97.5])
        return {'n': int(len(s)), 'captured': int(s[col].sum()), 'share': round(float(s[col].mean()), 4), 'ci': [round(float(lo), 4), round(float(hi), 4)]}

    out = {'params': p, 'fires': int(len(d)), 'arms': {}}
    head = d.ha >= p['headline_min_ha']
    for arm in ['mcd', 'hansen']:
        a = {'headline': stat(head, arm), 'by_size': {c: stat(d.cls == c, arm) for c in labels},
             'by_year': {str(y): stat(head & (d.year == y), arm) for y in sorted(d.year.unique())}}
        out['arms'][arm] = a
    out['diff_mcd_minus_hansen_headline'] = {
        'point': round(float(d[head].mcd.mean() - d[head].hansen.mean()), 4),
        'ci': [round(float(v), 4) for v in np.nanpercentile(
            [d.loc[ix][head.loc[ix].to_numpy()].mcd.mean() - d.loc[ix][head.loc[ix].to_numpy()].hansen.mean() for ix in draws], [2.5, 97.5])]}
    big = d[head]
    out['area_share_quartiles_headline'] = {'mcd': [round(float(v), 3) for v in big.mcd_share.quantile([.25, .5, .75])]}
    out['outside'] = json.loads((Path(score_dir) / 'outside.json').read_text())
    tot = sum(v['map_burned_ha'] for v in out['outside'].values())
    out['outside_share_all_years'] = round(sum(v['map_burned_outside_records_ha'] for v in out['outside'].values()) / max(tot, 1), 4)
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ['fires', 'diff_mcd_minus_hansen_headline', 'area_share_quartiles_headline', 'outside_share_all_years']}))
    for arm, a in out['arms'].items():
        print(arm, a['headline'], a['by_size'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
