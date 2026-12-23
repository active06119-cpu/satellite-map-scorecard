"""Frame and sample of recorded wetlands (BC Freshwater Atlas wetlands, attribute table only).

Usage: python frame_wet.py <params.json> <attr_dir> <row11_frame_counts.json> <out_dir>
The development watershed groups are those of row 11 (`../row11_water/freeze/frame_counts.json`); all others are test.
Wetlands of `size_edges_ha[0]` or more are sampled at random per size class.
"""
import glob
import json
import sys
from pathlib import Path

import pandas as pd


def main(params_path, attr_dir, row11_frame, out_dir):
    p = json.loads(Path(params_path).read_text())
    dev_groups = set(json.loads(Path(row11_frame).read_text())['groups']['dev'])
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(Path(attr_dir) / 'attr_*.csv')))], ignore_index=True).drop_duplicates('WATERBODY_POLY_ID')
    counts = {'rows': int(len(d)), 'by_type': d.WATERBODY_TYPE.value_counts().to_dict(), 'under_min_ha': int((d.AREA_HA < p['size_edges_ha'][0]).sum())}
    d = d[d.AREA_HA >= p['size_edges_ha'][0]].copy()
    d['size'] = pd.cut(d.AREA_HA, p['size_edges_ha'], right=False, labels=False)
    d['split'] = d.WATERSHED_GROUP_CODE.isin(dev_groups).map({True: 'dev', False: 'test'})
    counts['frame'] = {s: {str(k): int(v) for k, v in g['size'].value_counts().sort_index().items()} for s, g in d.groupby('split')}
    for s, g in d.groupby('split'):
        out = pd.concat([c.sample(min(len(c), p['per_class'][s]), random_state=p['sample_seed']) for _, c in g.groupby('size')]).sort_values('WATERBODY_POLY_ID')
        out[['WATERBODY_POLY_ID', 'WATERSHED_GROUP_CODE', 'AREA_HA', 'size', 'split']].to_csv(Path(out_dir) / f'{s}_sample.csv', index=False)
        counts[f'{s}_sample'] = int(len(out))
    (Path(out_dir) / 'frame_counts.json').write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts))


if __name__ == '__main__':
    main(*sys.argv[1:5])
