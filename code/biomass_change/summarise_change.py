"""How much of a recorded harvest does the biomass map show?

Usage: python summarise_change.py <params.json> <scored.csv> <out_json>
Relative change = (map mean after - map mean before) / map mean before, per harvest unit with a before value of at least `min_before`.
Headline: mean relative change in clearcut units. The same is computed for an equally long window just before the work (placebo).
Intervals: management units are redrawn `resamples` times with a fixed seed.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def boot(v, col, p, rng):
    parts = [g[col].to_numpy() for _, g in v.groupby('NO_UA')]
    if len(parts) < 2:
        return None
    vals = [np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))]).mean() for _ in range(p['resamples'])]
    return [round(float(x), 4) for x in np.percentile(vals, [2.5, 97.5])]


def block(v, p, rng, ci=True):
    r = {'units': int(len(v))}
    if not len(v):
        return r
    r.update(map_before=round(float(v.before.mean()), 1), map_after=round(float(v.after.mean()), 1),
             mean_change=round(float(v.rel.mean()), 4), median_change=round(float(v.rel.median()), 4),
             drop_shares={str(t): round(float((v.rel < t).mean()), 4) for t in p['drop_levels']})
    if ci:
        r['mean_change_ci'] = boot(v, 'rel', p, rng)
    q = v[v.earlier.notna() & (v.earlier >= p['min_before'])]
    r['placebo'] = {'units': int(len(q)), 'mean_change': round(float(q.prel.mean()), 4) if len(q) else None,
                    'drop_shares': {str(t): round(float((q.prel < t).mean()), 4) for t in p['drop_levels']} if len(q) else None}
    if ci and len(q):
        r['placebo']['mean_change_ci'] = boot(q, 'prel', p, rng)
    return r


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path, dtype={'NO_UA': str})
    rng = np.random.default_rng(p['seed'])
    out = {'params': p, 'units': int(len(d)), 'status': d.status.value_counts().to_dict()}
    d = d[d.status == 'ok'].copy()
    out['low_before'] = int((d.before < p['min_before']).sum())
    d = d[d.before >= p['min_before']]
    d['rel'] = (d.after - d.before) / d.before
    d['prel'] = (d.before - d.earlier) / d.earlier
    c, pa = d[d.family == 'clearcut'], d[d.family == 'partial']
    out['management_units'] = int(c.NO_UA.nunique())
    out['clearcut'] = block(c, p, rng)
    out['partial'] = block(pa, p, rng)
    e = p['size_edges_ha']
    out['clearcut_by_size_ha'] = {f'{e[i]}-{e[i + 1]}': block(c[(c.ha >= e[i]) & (c.ha < e[i + 1])], p, rng, False) for i in range(len(e) - 1)}
    out['clearcut_by_after_year'] = {int(k): block(g, p, rng, False) for k, g in c.groupby('after_year')}
    out['clearcut_by_before_level'] = {k: block(g, p, rng, False) for k, g in c.groupby(pd.cut(c.before, [0, 100, 150, 200, 1e9]).astype(str))}
    out['partial_by_code'] = {k: block(g, p, rng, False) for k, g in pa.groupby(pa.TY_TRAIT.str.split('_').str[0].str.split('-').str[0])}
    Path(out_json).write_text(json.dumps(out, indent=1))
    for k in ('units', 'status', 'low_before', 'management_units', 'clearcut', 'partial'):
        print(k, out[k])
    for k in ('clearcut_by_size_ha', 'clearcut_by_after_year', 'clearcut_by_before_level', 'partial_by_code'):
        print(k, {a: (b['units'], b.get('mean_change'), b.get('map_after')) for a, b in out[k].items()})


if __name__ == '__main__':
    main(*sys.argv[1:4])
