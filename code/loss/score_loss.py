"""Lay the Hansen Global Forest Change loss-year map (30 m) on each harvest unit.

Usage: python score_loss.py <params.json> <units.gpkg> <out.csv>
For each unit: cells whose centre is inside the unit; share of them with loss dated from the start year of the work to the year after its end
(`event_share`); the same for a window of equal length ending the year before the start (`before_share`); share with any earlier loss.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds

URL = 'https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/Hansen_GFC-2024-v1.12_lossyear_{t}.tif'
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='5', GDAL_HTTP_RETRY_DELAY='3', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
LAST = 2024


def tile(lon, lat):
    la, lo = math.ceil(lat / 10) * 10, math.floor(lon / 10) * 10
    return f'{abs(la):02d}{"N" if la >= 0 else "S"}_{abs(lo):03d}{"E" if lo >= 0 else "W"}'


def read(t, rows, after):
    out = {}
    try:
        with rasterio.Env(**ENV), rasterio.open(URL.format(t=t)) as d:
            for i, geom, y0, y1 in rows:
                w = from_bounds(*geom.bounds, d.transform).round_offsets().round_lengths()
                if w.width < 1 or w.height < 1:
                    continue
                a = d.read(1, window=w)
                m = ~geometry_mask([geom], a.shape, d.window_transform(w))
                n = int(m.sum())
                if n == 0:
                    continue
                yr = a[m].astype(int) + 2000
                lo, hi = y0, min(y1 + after, LAST)
                k = hi - lo + 1
                out[i] = (n, float(((yr >= lo) & (yr <= hi)).mean()), float(((yr >= lo - k) & (yr <= lo - 1)).mean()),
                          float(((yr > 2000) & (yr < lo - k)).mean()), float((yr > hi).mean()))
    except Exception as e:  # noqa: BLE001
        print('could not read', t, str(e)[:80], flush=True)
    return out


def main(params_path, units_path, out_csv):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(units_path)
    groups = defaultdict(list)
    for i, r in g.iterrows():
        c = r.geometry.representative_point()
        groups[tile(c.x, c.y)].append((i, r.geometry, int(r.y0), int(r.y1)))
    chunks = [(t, rows[k:k + 60]) for t, rows in groups.items() for k in range(0, len(rows), 60)]
    for c in ('cells', 'event_share', 'before_share', 'earlier_share', 'later_share'):
        g[c] = np.nan
    with ThreadPoolExecutor(12) as ex:
        for res in ex.map(lambda tr: read(tr[0], tr[1], p['years_after']), chunks):
            for i, v in res.items():
                g.loc[i, ['cells', 'event_share', 'before_share', 'earlier_share', 'later_share']] = v
    pd.DataFrame(g.drop(columns='geometry')).to_csv(out_csv, index=False)
    print('units', len(g), 'read', int(g.cells.notna().sum()), 'tiles', sorted(groups))


if __name__ == '__main__':
    main(*sys.argv[1:4])
