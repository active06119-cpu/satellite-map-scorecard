"""Share of harvest units the loss map captures, by treatment family.

Usage: python summarise_loss.py <params.json> <scored.csv> <out_json>
Captured: the map dates loss on more than `min_share` of the unit between the start year of the work and the year after its end.
Headline: partial-cut units. Clearcut units are the reference. `before` applies the same rule to an equally long window just before the work.
Intervals: management units (UA) are redrawn `resamples` times with a fixed seed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def boot(s, fn, p, rng):
    parts = {k: g for k, g in s.groupby('NO_UA')}
    keys = list(parts)
    vals = [fn(pd.concat([parts[k] for k in rng.choice(keys, len(keys))])) for _ in range(p['resamples'])]
    return [round(float(v), 4) for v in np.percentile(vals, [2.5, 97.5])]


def block(s, p, rng, ci=True):
    cap = s.event_share > p['min_share']
    r = {'n': int(len(s)), 'captured': int(cap.sum()), 'share': round(float(cap.mean()), 4),
         'event_share_quartiles': [round(float(v), 3) for v in s.event_share.quantile([.25, .5, .75])],
         'before_flagged': int((s.before_share > p['min_share']).sum()), 'before_share': round(float((s.before_share > p['min_share']).mean()), 4),
         'area_marked_of_recorded': round(float((s.event_share * s.ha).sum() / s.ha.sum()), 4)}
    if ci and s.NO_UA.nunique() > 1:
        r['ci'] = boot(s, lambda x: (x.event_share > p['min_share']).mean(), p, rng)
    return r


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path, dtype={'NO_UA': str})
    rng = np.random.default_rng(p['seed'])
    out = {'params': p, 'units': int(len(d)), 'not_read': int(d.cells.isna().sum()), 'management_units': int(d.NO_UA.nunique()), 'families': {}}
    d = d[d.cells.notna()]
    e = p['size_edges_ha']
    for f in ('partial', 'clearcut'):
        s = d[d.family == f]
        r = block(s, p, rng)
        r['by_size'] = {f'{a}-{b}': block(s[(s.ha >= a) & (s.ha < b)], p, rng, False) for a, b in zip(e[:-1], e[1:]) if ((s.ha >= a) & (s.ha < b)).sum()}
        r['by_code'] = {c: block(g, p, rng, False) for c, g in s.groupby(s.TY_TRAIT.str.split('[_-]').str[0]) if len(g) >= 10}
        r['by_file'] = {c: block(g, p, rng, False) for c, g in s.groupby('file')}
        out['families'][f] = r
    fn = lambda x: (x[x.family == 'partial'].event_share > p['min_share']).mean() - (x[x.family == 'clearcut'].event_share > p['min_share']).mean()  # noqa: E731
    out['partial_minus_clearcut'] = {'point': round(float(fn(d)), 4), 'ci': boot(d, fn, p, rng)}
    Path(out_json).write_text(json.dumps(out, indent=1))
    print({k: out[k] for k in ('units', 'not_read', 'management_units')})
    for f, r in out['families'].items():
        print(f, {k: r[k] for k in ('n', 'captured', 'share', 'ci', 'event_share_quartiles', 'before_flagged', 'before_share', 'area_marked_of_recorded')})
        print('   size', {k: (v['captured'], v['n']) for k, v in r['by_size'].items()}, '| code', {k: (v['captured'], v['n']) for k, v in r['by_code'].items()}, '| file', {k: (v['captured'], v['n']) for k, v in r['by_file'].items()})
    print('partial - clearcut', out['partial_minus_clearcut'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
