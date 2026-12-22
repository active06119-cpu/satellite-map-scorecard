"""Read two public 10 m land cover maps at sample points.

Maps (both read as cloud-optimised GeoTIFF from AWS open data, no login):
  ESA WorldCover   s3://esa-worldcover/<version>/<year>/map/   (3 degree tiles)
  Impact Observatory / Esri annual land cover  s3://io-10m-annual-lulc/<zone><band>_<year>.tif  (UTM zone files)

Usage: python sample_lc.py <points.csv> <out.csv> <worldcover version/year, e.g. v200/2021> <io year>
Adds columns wc, io (map value at the point's pixel; -1 = could not be read, 0 = no data) and wc_mode, io_mode (most common value in the 3x3 pixels).
"""
from __future__ import annotations

import math
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import Window

WC = 'https://esa-worldcover.s3.eu-central-1.amazonaws.com/{v}/{y}/map/ESA_WorldCover_10m_{y}_{v}_{t}_Map.tif'
IO = 'https://io-10m-annual-lulc.s3.us-west-2.amazonaws.com/{z}_{y}.tif'
BANDS = 'CDEFGHJKLMNPQRSTUVWX'


def wc_tile(lon, lat):
    la, lo = math.floor(lat / 3) * 3, math.floor(lon / 3) * 3
    return f'{"N" if la >= 0 else "S"}{abs(la):02d}{"E" if lo >= 0 else "W"}{abs(lo):03d}'


def io_zones(lon, lat):
    z = int((lon + 180) // 6) + 1
    b = BANDS[min(int((lat + 80) // 8), 19)]
    return [f'{((zz - 1) % 60) + 1:02d}{b}' for zz in (z, z - 1, z + 1)]


def read_points(url, pts):
    """pts: list of (index, lon, lat). Returns {index: (centre value, 3x3 mode)}; missing file -> {}."""
    out = {}
    try:
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2'):
            with rasterio.open(url) as d:
                tf = Transformer.from_crs('EPSG:4326', d.crs, always_xy=True)
                for i, lon, lat in pts:
                    x, y = tf.transform(lon, lat)
                    r, c = d.index(x, y)
                    if not (1 <= r < d.height - 1 and 1 <= c < d.width - 1):
                        continue
                    a = d.read(1, window=Window(c - 1, r - 1, 3, 3))
                    out[i] = (int(a[1, 1]), int(Counter(a.ravel().tolist()).most_common(1)[0][0]))
    except Exception as e:  # noqa: BLE001
        print('could not read', url.rsplit('/', 1)[1], str(e)[:80], flush=True)
    return out


def main(points_csv, out_csv, wc_ver, io_year):
    p = pd.read_csv(points_csv)
    v, y = wc_ver.split('/')
    for name in ('wc', 'io', 'wc_mode', 'io_mode'):
        p[name] = -1
    groups = defaultdict(list)
    for i, r in p.iterrows():
        groups[WC.format(v=v, y=y, t=wc_tile(r.lon, r.lat))].append((i, r.lon, r.lat))
    with ThreadPoolExecutor(12) as ex:
        for res in ex.map(lambda kv: read_points(*kv), groups.items()):
            for i, (a, m) in res.items():
                p.loc[i, ['wc', 'wc_mode']] = a, m
    print('worldcover read', int((p.wc > 0).sum()), 'of', len(p), flush=True)
    for attempt in range(3):       # own zone first, then the neighbours for points near a zone edge
        groups = defaultdict(list)
        for i, r in p[p.io <= 0].iterrows():
            groups[IO.format(z=io_zones(r.lon, r.lat)[attempt], y=io_year)].append((i, r.lon, r.lat))
        with ThreadPoolExecutor(12) as ex:
            for res in ex.map(lambda kv: read_points(*kv), groups.items()):
                for i, (a, m) in res.items():
                    if a > 0:
                        p.loc[i, ['io', 'io_mode']] = a, m
    print('io read', int((p.io > 0).sum()), 'of', len(p), flush=True)
    p.to_csv(out_csv, index=False)


if __name__ == '__main__':
    main(*sys.argv[1:5])
