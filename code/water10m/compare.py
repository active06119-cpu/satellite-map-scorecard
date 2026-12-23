"""Pair the 30 m result (row 11) with the 10 m result (row 12) lake by lake.

Usage: python compare.py <params.json> <row11_scored.csv> <row12_scored.csv> <out_json>
Only lakes read in both. Captured = share of cells marked as water above `capture_share`.
"""
import json
import sys
from pathlib import Path

import pandas as pd


def main(params_path, a_path, b_path, out_json):
    p = json.loads(Path(params_path).read_text())
    m = pd.read_csv(a_path).merge(pd.read_csv(b_path), on='WATERBODY_POLY_ID', suffixes=('_30', '_10'))
    m = m[(m.status_30 == 'ok') & (m.status_10 == 'ok')]
    c30, c10 = m.share_30 > p['capture_share'], m.share_10 > p['capture_share']
    e = p['size_edges_ha']
    out = {'lakes_in_both': int(len(m)), 'by_size': {}}
    for k in sorted(m.size_30.unique()):
        s = m.size_30 == k
        out['by_size'][f'{e[k]}-{e[k + 1]} ha'] = {'n': int(s.sum()), 'both': int((c30 & c10 & s).sum()), 'only_30m': int((c30 & ~c10 & s).sum()),
                                                  'only_10m': int((~c30 & c10 & s).sum()), 'neither': int((~c30 & ~c10 & s).sum())}
    Path(out_json).write_text(json.dumps(out, indent=1))
    print(json.dumps(out))


if __name__ == '__main__':
    main(*sys.argv[1:5])
