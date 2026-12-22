"""Agreement between the LUCAS field class and each map's class at the sample points.

Usage: python summarise_lc.py <params.json> <sampled.csv> <out_json>
All classes are first put on one common legend (params: lucas_to_common, wc_to_common, io_to_common).
The headline is the share of points where the map's class at the point's pixel equals the field class.
Recall of class X: of points the survey calls X, the share the map calls X. Precision: of points the map calls X, the share the survey calls X.
Intervals: points are redrawn `resamples` times with a fixed seed. The sample is not area-weighted, so these are not map-wide area accuracies.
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
    d['truth'] = d.lc.map(p['lucas_to_common'])
    rng = np.random.default_rng(p['seed'])
    out = {'params': p, 'points': int(len(d)), 'truth_counts': d.truth.value_counts().to_dict(), 'maps': {}}
    for m in ('wc', 'io'):
        table = {int(k): v for k, v in p[f'{m}_to_common'].items()}
        res = {}
        for col, label in ((m, 'pixel'), (f'{m}_mode', 'mode3x3')):
            cls = d[col].map(table)
            ok = cls.notna()
            s = d[ok].assign(pred=cls[ok])
            hit = (s.pred == s.truth).to_numpy()
            n = len(s)
            idx = rng.integers(0, n, (p['resamples'], n))
            lo, hi = np.percentile(hit[idx].mean(axis=1), [2.5, 97.5])
            r = {'n': int(n), 'not_read_or_no_class': int((~ok).sum()), 'agree': int(hit.sum()), 'share': round(float(hit.mean()), 4),
                 'ci': [round(float(lo), 4), round(float(hi), 4)]}
            if label == 'pixel':
                r['by_class'] = {}
                for c in p['classes']:
                    t, q = s.truth == c, s.pred == c
                    r['by_class'][c] = {'field_n': int(t.sum()), 'recall': round(float((t & q).sum() / max(t.sum(), 1)), 4),
                                        'map_n': int(q.sum()), 'precision': round(float((t & q).sum() / max(q.sum(), 1)), 4)}
                r['confusion_field_rows_map_cols'] = pd.crosstab(s.truth, s.pred).reindex(index=p['classes'], columns=p['classes'], fill_value=0).values.tolist()
            res[label] = r
        out['maps'][m] = res
    both = d.wc.map({int(k): v for k, v in p['wc_to_common'].items()}).notna() & d.io.map({int(k): v for k, v in p['io_to_common'].items()}).notna()
    s = d[both]
    a = (s.wc.map({int(k): v for k, v in p['wc_to_common'].items()}) == s.truth).to_numpy()
    b = (s.io.map({int(k): v for k, v in p['io_to_common'].items()}) == s.truth).to_numpy()
    idx = rng.integers(0, len(s), (p['resamples'], len(s)))
    diff = a[idx].mean(axis=1) - b[idx].mean(axis=1)
    out['wc_minus_io'] = {'n': int(len(s)), 'point': round(float(a.mean() - b.mean()), 4), 'ci': [round(float(v), 4) for v in np.percentile(diff, [2.5, 97.5])],
                          'both_right': int((a & b).sum()), 'only_wc': int((a & ~b).sum()), 'only_io': int((~a & b).sum()), 'neither': int((~a & ~b).sum())}
    Path(out_json).write_text(json.dumps(out, indent=1))
    for m, r in out['maps'].items():
        print(m, {k: (v['agree'], v['n'], v['share'], v['ci']) for k, v in r.items()})
        print('  ', {c: (v['field_n'], v['recall'], v['map_n'], v['precision']) for c, v in r['pixel']['by_class'].items()})
    print('wc - io', out['wc_minus_io'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
