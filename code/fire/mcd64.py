"""Build one-year burned mosaics of MCD64A1 (v061) over a lon/lat box, read through the Planetary Computer crop API.

The raw files sit on a host this cloud cannot reach, so every piece is asked from the API as a lon/lat crop
(nearest neighbour, 0.002 degree cells, finer than the 463 m source cell). Output: <out_dir>/mcd64_<year>.tif, int16,
value = first burn day of year (1..366), 0 = mapped and not burned in any month, -1 = never mapped.

Usage: python mcd64.py <out_dir> <west> <south> <east> <north> <year> [<year> ...]
"""
from __future__ import annotations

import io
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
import requests
from rasterio.transform import from_origin

API = 'https://planetarycomputer.microsoft.com/api'
CELL = 0.002
CHUNK = 4.0  # degrees; 2000 x 2000 cells, under the API's 2048 limit


def items(year, box):
    out, body = [], {'collections': ['modis-64A1-061'], 'bbox': box, 'datetime': f'{year}-01-01/{year}-12-31', 'limit': 200}
    url = f'{API}/stac/v1/search'
    while url:
        r = requests.post(url, json=body, timeout=120) if body else requests.get(url, timeout=120)
        r.raise_for_status()
        d = r.json()
        out += [(f['id'], f['bbox']) for f in d['features']]
        nxt = [l for l in d.get('links', []) if l['rel'] == 'next']
        url, body = (nxt[0]['href'], nxt[0].get('body')) if nxt else (None, None)
    return out


def crop(item, box):
    w, s, e, n = box
    nx, ny = round((e - w) / CELL), round((n - s) / CELL)
    url = (f'{API}/data/v1/item/bbox/{w},{s},{e},{n}/{nx}x{ny}.tif'
           f'?collection=modis-64A1-061&item={item}&assets=Burn_Date&resampling=nearest')
    for attempt in range(5):
        try:
            r = requests.get(url, timeout=180)
            if r.status_code == 200 and r.content:
                with rasterio.open(io.BytesIO(r.content)) as d:
                    a = d.read(1)
                    valid = d.read(2) > 0 if d.count > 1 else np.ones(a.shape, bool)
                return a, valid
        except Exception:  # noqa: BLE001
            pass
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f'crop failed {item} {box}')


def build(out_dir, west, south, east, north, year):
    its = items(year, [west, south, east, north])
    nx, ny = round((east - west) / CELL), round((north - south) / CELL)
    first = np.zeros((ny, nx), np.int16)
    mapped = np.zeros((ny, nx), bool)
    jobs = []
    x = west
    while x < east - 1e-9:
        y = south
        while y < north - 1e-9:
            box = (x, y, min(x + CHUNK, east), min(y + CHUNK, north))
            for iid, ib in its:
                if ib[0] < box[2] and ib[2] > box[0] and ib[1] < box[3] and ib[3] > box[1]:
                    jobs.append((iid, box))
            y += CHUNK
        x += CHUNK
    def put(job, got):  # merged one crop at a time so memory stays flat
        (iid, box), (a, valid) = job, got
        c0, r0 = round((box[0] - west) / CELL), round((north - box[3]) / CELL)
        sl = (slice(r0, r0 + a.shape[0]), slice(c0, c0 + a.shape[1]))
        ok = valid & (a >= 0)
        mapped[sl] |= ok
        burn = ok & (a > 0)
        cur = first[sl]
        take = burn & ((cur == 0) | (a < cur))
        cur[take] = a[take]

    with ThreadPoolExecutor(4) as ex:
        for i in range(0, len(jobs), 8):
            part = jobs[i:i + 8]
            for job, got in zip(part, ex.map(lambda j: crop(*j), part)):
                put(job, got)
    first[~mapped] = -1
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with rasterio.open(out / f'mcd64_{year}.tif', 'w', driver='GTiff', height=ny, width=nx, count=1, dtype='int16',
                       crs='EPSG:4326', transform=from_origin(west, north, CELL, CELL), compress='deflate', nodata=-1) as d:
        d.write(first, 1)
    print(year, 'items', len(its), 'crops', len(jobs), 'burned_cells', int((first > 0).sum()), 'unmapped_share', round(float((~mapped).mean()), 4), flush=True)


if __name__ == '__main__':
    o, w, s, e, n = sys.argv[1], *map(float, sys.argv[2:6])
    for yr in sys.argv[6:]:
        build(o, w, s, e, n, int(yr))
