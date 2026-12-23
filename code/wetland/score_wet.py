"""Read the ESA WorldCover 2021 (10 m) classes inside each sampled wetland.

Usage: python score_wet.py <params.json> <wetlands.gpkg> <out.csv>
Per wetland: valid cells (0 = no data, left out), share of each class, most frequent class.
The map is read from the public bucket in 3-degree tiles; a wetland that spans several tiles is read from each.
"""
import json
import math
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import box

WC = 'https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{t}_Map.tif'
OPEN = {}


def tiles(b):
    for la in range(3 * math.floor(b[1] / 3), 3 * math.floor(b[3] / 3) + 1, 3):
        for lo in range(3 * math.floor(b[0] / 3), 3 * math.floor(b[2] / 3) + 1, 3):
            yield f"{'N' if la >= 0 else 'S'}{abs(la):02d}{'E' if lo >= 0 else 'W'}{abs(lo):03d}", box(lo, la, lo + 3, la + 3)


def src(t):
    if t not in OPEN:
        if len(OPEN) > 12:
            OPEN.pop(next(iter(OPEN))).close()
        try:
            OPEN[t] = rasterio.open(WC.format(t=t))
        except rasterio.errors.RasterioIOError:
            return None
    return OPEN[t]


def read(geom):
    out, missing = [], 0
    if not geom.is_valid:
        geom = geom.buffer(0)
    for t, tb in tiles(geom.bounds):
        part = geom.intersection(tb)
        if part.is_empty or part.area == 0:
            continue
        s = src(t)
        if s is None:
            missing += 1
            continue
        w = from_bounds(*part.bounds, s.transform).round_offsets().round_lengths()
        if w.width < 1 or w.height < 1:
            continue
        a = s.read(1, window=w)
        out.append(a[~geometry_mask([part], a.shape, s.window_transform(w))])
    return (np.concatenate(out) if out else np.zeros(0, 'uint8')), missing


def main(params_path, path, out):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(path)
    g4 = g.to_crs(4326)
    order = sorted(range(len(g)), key=lambda i: (math.floor(g4.geometry.iloc[i].bounds[1] / 3), math.floor(g4.geometry.iloc[i].bounds[0] / 3)))
    rows = []
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2'):
        for n, i in enumerate(order):
            r = g.iloc[i]
            o = {k: r[k] for k in ('WATERBODY_POLY_ID', 'WATERSHED_GROUP_CODE', 'AREA_HA', 'size', 'split')}
            pt = g4.geometry.iloc[i].representative_point()
            o.update(lon=round(pt.x, 4), lat=round(pt.y, 4))
            v, miss = read(g4.geometry.iloc[i])
            v = v[v != 0]
            o.update(cells=int(len(v)), tiles_missing=miss)
            if len(v):
                for c in p['classes']:
                    o[f'c{c}'] = round(float((v == c).mean()), 4)
                o['top'] = int(max(p['classes'], key=lambda c: o[f'c{c}']))
            rows.append(o)
            if n % 500 == 0:
                print(n, flush=True)
    d = pd.DataFrame(rows).sort_values('WATERBODY_POLY_ID')
    d.to_csv(out, index=False)
    print('read', int((d.cells > 0).sum()), 'of', len(d))


if __name__ == '__main__':
    main(*sys.argv[1:4])
