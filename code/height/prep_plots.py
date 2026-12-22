"""Pick lidar sheets and random 30 m plots inside them.

Usage: python prep_plots.py <params.json> <sheet_index.shp> <acquisition_index.shp> <dev|test> <out.csv>
Sheets (Quebec 1:20,000 quarter sheets with a lidar canopy height model) are shuffled once with a fixed seed;
the first `dev_sheets` are development, the next `test_sheets` are test. Plot centres are uniform random in each sheet.
Each plot gets the lidar acquisition year, leaf state and point density from the province's acquisition index
(latest acquisition if several overlap).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point


def main(params_path, sheets_path, acq_path, part, out_csv):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(sheets_path)
    g = g[g.MHC.str.startswith('http')].sort_values('Feuillet20').reset_index(drop=True)
    order = np.random.default_rng(p['sheet_seed']).permutation(len(g))
    pick = order[:p['dev_sheets']] if part == 'dev' else order[p['dev_sheets']:p['dev_sheets'] + p['test_sheets']]
    acq = gpd.read_file(acq_path).to_crs(g.crs)
    acq['year'] = acq.AN_ACQ.astype(int)
    rows = []
    for k in sorted(pick):
        s = g.iloc[k]
        rng = np.random.default_rng([p['sheet_seed'], int(k)])
        x0, y0, x1, y1 = s.geometry.bounds
        n = 0
        while n < p['plots_per_sheet']:
            pt = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
            if not s.geometry.contains(pt):
                continue
            n += 1
            a = acq[acq.contains(pt)].sort_values('year')
            rows.append({'plot': f'{s.Feuillet20}_{n:02d}', 'sheet': s.Feuillet20, 'url': s.MHC, 'x': pt.x, 'y': pt.y,
                         'lidar_year': int(a.year.iloc[-1]) if len(a) else -1, 'leaf_on': a.FEUILLES.iloc[-1] if len(a) else '',
                         'density': a.DENS_PT.iloc[-1] if len(a) else '', 'n_acq': len(a)})
    d = gpd.GeoDataFrame(rows, geometry=[Point(r['x'], r['y']) for r in rows], crs=g.crs).to_crs(4326)
    d['lon'], d['lat'] = d.geometry.x.round(6), d.geometry.y.round(6)
    pd.DataFrame(d.drop(columns=['geometry', 'x', 'y'])).to_csv(out_csv, index=False)
    print(part, 'sheets', len(pick), 'plots', len(d), 'lidar years', d.lidar_year.value_counts().sort_index().to_dict())


if __name__ == '__main__':
    main(*sys.argv[1:6])
