"""Supplement: add months that the Planetary Computer catalogue lacks to a year mosaic made by mcd64.py.

The missing months are read from the NASA original (LP DAAC, HDF4, sinusoidal grid) and put on the same lon/lat grid
(nearest neighbour, 0.002 degree cells). The frozen mosaic is not changed: the result is written to <out_dir>.
Needs an Earthdata login for the data host (in this cloud the network proxy adds it) and the pyhdf package.

Usage: python mcd64_fill.py <frozen_dir> <out_dir> <raw_dir> <west> <south> <east> <north> <year> <month> [<month> ...]
"""
from __future__ import annotations

import calendar
import re
import sys
from pathlib import Path

import numpy as np
import rasterio
import requests
from pyhdf.SD import SD
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

CMR = 'https://cmr.earthdata.nasa.gov/search/granules.json'
SINU = '+proj=sinu +lon_0=0 +x_0=0 +y_0=0 +R=6371007.181 +units=m +no_defs'
CELL = 0.002


def granules(year, month, box):
    day = f'{year}-{month:02d}-01'
    r = requests.get(CMR, params={'short_name': 'MCD64A1', 'version': '061', 'temporal': f'{day}T00:00:00Z,{day}T23:59:59Z',
                                  'bounding_box': ','.join(map(str, box)), 'page_size': 200}, timeout=120)
    r.raise_for_status()
    out = []
    for g in r.json()['feed']['entry']:
        out += [l['href'] for l in g['links'] if l['href'].startswith('https://') and l['href'].endswith('.hdf')][:1]
    return sorted(out)


def fetch(url, raw_dir):
    p = Path(raw_dir) / url.rsplit('/', 1)[1]
    if not p.exists() or p.stat().st_size < 10000:
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        p.write_bytes(r.content)
    return p


def read(path):
    f = SD(str(path))
    a = f.select('Burn Date')[:].astype(np.int16)
    meta = f.attributes()['StructMetadata.0']
    ulx, uly = map(float, re.search(r'UpperLeftPointMtrs=\(([^)]*)\)', meta).group(1).split(','))
    lrx, _ = map(float, re.search(r'LowerRightMtrs=\(([^)]*)\)', meta).group(1).split(','))
    size = (lrx - ulx) / a.shape[1]
    return a, from_origin(ulx, uly, size, size)


def month_layer(year, month, box, raw_dir, shape, dst_transform):
    """Return (burn day or 0, mapped) on the lon/lat grid for one month."""
    day = np.zeros(shape, np.int16)
    mapped = np.zeros(shape, bool)
    urls = granules(year, month, box)
    for u in urls:
        a, tr = read(fetch(u, raw_dir))
        out = np.full(shape, -9, np.int16)
        reproject(a, out, src_transform=tr, src_crs=SINU, dst_transform=dst_transform, dst_crs='EPSG:4326',
                  resampling=Resampling.nearest, src_nodata=None, dst_nodata=-9, init_dest_nodata=True)
        ok = out >= 0
        mapped |= ok
        burn = ok & (out > 0)
        take = burn & ((day == 0) | (out < day))
        day[take] = out[take]
    return day, mapped, len(urls)


def main():
    frozen, out_dir, raw_dir = sys.argv[1:4]
    w, s, e, n = map(float, sys.argv[4:8])
    year, months = int(sys.argv[8]), [int(m) for m in sys.argv[9:]]
    Path(raw_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    with rasterio.open(Path(frozen) / f'mcd64_{year}.tif') as d:
        first, prof = d.read(1), d.profile
    was_burned = int((first > 0).sum())
    for m in months:
        day, mapped, k = month_layer(year, m, [w, s, e, n], raw_dir, first.shape, prof['transform'])
        lo = sum(calendar.monthrange(year, i)[1] for i in range(1, m)) + 1
        hi = lo + calendar.monthrange(year, m)[1] - 1
        bad = int(((day > 0) & ((day < lo) | (day > hi))).sum())
        newly = mapped & (first == -1)
        first[newly] = 0
        take = (day > 0) & ((first == 0) | (day < first))
        first[take] = day[take]
        print(year, f'month {m:02d}', 'tiles', k, 'burned_cells_in_month', int((day > 0).sum()), 'days_outside_month', bad, flush=True)
    with rasterio.open(Path(out_dir) / f'mcd64_{year}.tif', 'w', **prof) as d:
        d.write(first, 1)
    print(year, 'burned_cells', was_burned, '->', int((first > 0).sum()), 'unmapped_share', round(float((first == -1).mean()), 4), flush=True)


if __name__ == '__main__':
    main()
