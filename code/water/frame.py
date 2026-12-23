"""Frame and sample of recorded lakes (BC Freshwater Atlas lakes, attribute table only).

Usage: python frame.py <params.json> <attr_dir> <out_dir>
Watershed groups are split at random (fixed seed) into development and test. Within each split, lakes of type 'L'
are sampled at random per size class. Writes dev_sample.csv, test_sample.csv, frame_counts.json.
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(params_path, attr_dir, out_dir):
    p = json.loads(Path(params_path).read_text())
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(Path(attr_dir) / 'attr_*.csv')))], ignore_index=True)
    d = d.drop_duplicates('WATERBODY_POLY_ID')
    counts = {'rows': int(len(d)), 'by_type': d.WATERBODY_TYPE.value_counts().to_dict()}
    d = d[(d.WATERBODY_TYPE == 'L') & (d.AREA_HA >= p['size_edges_ha'][0])].copy()
    d['size'] = pd.cut(d.AREA_HA, p['size_edges_ha'], right=False, labels=False)
    groups = np.array(sorted(d.WATERSHED_GROUP_CODE.unique()))
    rng = np.random.default_rng(p['split_seed'])
    dev_groups = set(rng.choice(groups, int(round(len(groups) * p['dev_group_share'])), replace=False))
    d['split'] = np.where(d.WATERSHED_GROUP_CODE.isin(dev_groups), 'dev', 'test')
    counts['groups'] = {'all': int(len(groups)), 'dev': sorted(dev_groups)}
    counts['frame'] = {s: {str(k): int(v) for k, v in g['size'].value_counts().sort_index().items()} for s, g in d.groupby('split')}
    for s, g in d.groupby('split'):
        parts = [c.sample(min(len(c), p['per_class'][s]), random_state=p['sample_seed']) for _, c in g.groupby('size')]
        out = pd.concat(parts).sort_values('WATERBODY_POLY_ID')
        out[['WATERBODY_POLY_ID', 'WATERSHED_GROUP_CODE', 'AREA_HA', 'size', 'split']].to_csv(Path(out_dir) / f'{s}_sample.csv', index=False)
        counts[f'{s}_sample'] = int(len(out))
    (Path(out_dir) / 'frame_counts.json').write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts))


if __name__ == '__main__':
    main(*sys.argv[1:4])
