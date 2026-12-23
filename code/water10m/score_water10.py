"""Read the ESA WorldCover 2021 (10 m) water class inside each sampled lake and in a ring of land around it.

Usage: python score_water10.py <params.json> <lakes.gpkg> <out.csv>
Same lakes and same ring as row 11 (`../row11_water`). Water = class `water_class` (80, permanent water bodies); 0 = no data.
The map is read from the public bucket in 3-degree tiles; a lake that spans several tiles is read from each.
Output columns match row 11 so that its summariser can be used: share = share of valid cells that are water.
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


def main(params_path, lakes_path, out):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(lakes_path)
    ring = g.geometry.buffer(p['ring_outer_m']).difference(g.geometry.buffer(p['ring_inner_m']))
    g4, r4 = g.to_crs(4326), gpd.GeoSeries(ring, crs=g.crs).to_crs(4326)
    order = sorted(range(len(g)), key=lambda i: (math.floor(g4.geometry.iloc[i].bounds[1] / 3), math.floor(g4.geometry.iloc[i].bounds[0] / 3)))
    rows = []
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2'):
        for n, i in enumerate(order):
            r = g.iloc[i]
            o = {k: r[k] for k in ('WATERBODY_POLY_ID', 'WATERSHED_GROUP_CODE', 'AREA_HA', 'size', 'split')}
            (v, m1), (c, m2) = read(g4.geometry.iloc[i]), read(r4.iloc[i])
            ok, cok = v[v != 0], c[c != 0]
            o.update(status='ok' if len(ok) else ('tile_missing' if m1 else 'no_cells'), cells=len(v), valid=len(ok), ring_valid=len(cok), tiles_missing=m1 + m2)
            if len(ok):
                s = round(float((ok == p['water_class']).mean()), 4)
                o.update(share=s, share_any=s)
            if len(cok):
                s = round(float((cok == p['water_class']).mean()), 4)
                o.update(ring_share=s, ring_share_any=s)
            rows.append(o)
            if n % 300 == 0:
                print(n, flush=True)
    d = pd.DataFrame(rows).sort_values('WATERBODY_POLY_ID')
    d.to_csv(out, index=False)
    print(d.status.value_counts().to_dict())


if __name__ == '__main__':
    main(*sys.argv[1:4])
