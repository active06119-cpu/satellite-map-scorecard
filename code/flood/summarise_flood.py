"""Turn the per-outline table from score_flood.py into scorecard numbers with bootstrap intervals.

Usage: python summarise_flood.py <params.json> <outlines.csv> <out_json>
Outlines whose window has no composite in the archive are left out (counted in no_composite_outlines); the control
numbers use only outlines whose control window has composites.
An outline counts as captured when the map marks more than `min_share` of it as flood water in the event window.
Intervals: whole events (record groups) are redrawn, `resamples` times with a fixed seed, because outlines of one event are not independent.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(params_path, csv_path, out_json):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(csv_path)
    d['cap'] = d.ev_flood_share > p['min_share']
    d['ctl'] = d.ctl_flood_share > p['min_share']
    d['cap_only'] = d.cap & ~d.ctl      # marked in the event window and not a year earlier
    d['blocked'] = d.ev_never_seen_share > p['blocked_share']
    edges = p['size_edges_ha']
    labels = [f'{a:g}-{b:g}' if b < 1e8 else f'{a:g}+' for a, b in zip(edges[:-1], edges[1:])]
    d['cls'] = pd.cut(d.ha, edges, right=False, labels=labels).astype(str)
    rng = np.random.default_rng(p['seed'])
    groups = {k: v.index.to_numpy() for k, v in d.groupby('group')}
    keys = list(groups)
    draws = [np.concatenate([groups[k] for k in rng.choice(keys, len(keys))]) for _ in range(p['resamples'])]

    def stat(mask, col):
        s = d[mask]
        if not len(s):
            return {'n': 0}
        vals = []
        for ix in draws:
            part = d.loc[ix][mask.loc[ix].to_numpy()]
            if len(part):
                vals.append(part[col].mean())
        lo, hi = np.percentile(vals, [2.5, 97.5])
        return {'n': int(len(s)), 'events': int(s.group.nunique()), 'yes': int(s[col].sum()), 'share': round(float(s[col].mean()), 4),
                'ci': [round(float(lo), 4), round(float(hi), 4)]}

    every = d.ev_composites > 0      # outlines with no composite in the archive for their window are left out and counted
    has_ctl = d.ctl_composites > 0
    out = {'params': p, 'outlines': int(len(d)), 'events': int(d.group.nunique()),
           'capture': stat(every, 'cap'), 'capture_where_not_blocked': stat(every & ~d.blocked, 'cap'), 'blocked': stat(every, 'blocked'),
           'control_flagged': stat(has_ctl, 'ctl'), 'capture_where_control_exists': stat(every & has_ctl, 'cap'),
           'event_only_where_control_exists': stat(every & has_ctl, 'cap_only'),
           'capture_by_size': {c: stat(every & (d.cls == c), 'cap') for c in labels},
           'capture_by_year': {str(y): stat(every & (d.year == y), 'cap') for y in sorted(d.year.unique())},
           'capture_by_source': {str(s): stat(every & (d.src == s), 'cap') for s in sorted(d.src.dropna().unique())},
           'flood_share_quartiles': [round(float(v), 3) for v in d.ev_flood_share.quantile([.25, .5, .75])],
           'never_seen_share_quartiles': [round(float(v), 3) for v in d.ev_never_seen_share.quantile([.25, .5, .75])],
           'no_composite_outlines': int((d.ev_composites == 0).sum())}
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ['outlines', 'events', 'capture', 'capture_where_not_blocked', 'blocked', 'control_flagged', 'capture_by_size', 'capture_by_year']}, indent=0))


if __name__ == '__main__':
    main(*sys.argv[1:4])
