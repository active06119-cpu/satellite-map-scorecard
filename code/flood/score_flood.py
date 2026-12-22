"""Lay recorded flood outlines (England, Environment Agency) on the NOAA VIIRS 5-day flood composites.

For each outline the composites whose last day falls between the record's start date and its end date + 4 days are read
(a composite ending on day D covers D-4..D). A cell counts as flooded if any of them marks flood water there.
The same is done for a control window one year earlier (same calendar days), as a rough false-alarm check.

Usage: python score_flood.py <outlines.json> <cache_dir> <out_csv> <year> [<year> ...]
  outlines.json  Recorded Flood Outlines, EPSG:27700 (all sources); satellite-derived ones and those under MIN_HA are skipped
  cache_dir      daily crops of the composites are kept here (<yyyymmdd>.npy; a missing day is written as an empty marker)
No thresholds are applied here; summarise_flood.py does that.
"""
from __future__ import annotations

import datetime as dt
import math
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

BUCKET = 'https://noaa-jpss.s3.amazonaws.com/'
PREFIX = 'JPSS_Blended_Products/VFM_5day_GLB/TIF/'
RES = 0.003372302158273381
WEST, NORTH, NX, NY = -6.5, 56.0, 2550, 1850        # crop over England: lon -6.5..2.1, lat 49.76..56.0
CROP_TR = from_origin(WEST, NORTH, RES, RES)
MIN_HA = 100.0
CELL = 100.0
PAD = 1000.0
MAX_DAYS = 60       # composites read per outline at most (long records are cut after this many days)


def day_crop(day: dt.date, cache: Path):
    p = cache / f'{day:%Y%m%d}.npy'
    if p.exists():
        a = np.load(p)
        return a if a.size else None
    r = requests.get(BUCKET, params={'list-type': '2', 'prefix': f'{PREFIX}{day:%Y/%m/%d}/', 'max-keys': '1000'}, timeout=120)
    r.raise_for_status()
    keys = re.findall(r'<Key>([^<]*\.tif)</Key>', r.text)
    out = np.ones((NY, NX), np.uint8)      # 1 = no valid data
    got = 0
    for k in keys:
        n = int(re.search(r'GLB(\d{3})', k).group(1))
        if n not in (57, 58):               # the two 15 degree tiles over England (-15..0 and 0..15, 45..60)
            continue
        with rasterio.open(BUCKET + k) as d:
            b = d.bounds
            if not (b.left < 2.2 and b.right > -6.5 and b.bottom < 56 and b.top > 49.7):
                continue
            part = np.ones((NY, NX), np.uint8)
            reproject(rasterio.band(d, 1), part, dst_transform=CROP_TR, dst_crs='EPSG:4326', resampling=Resampling.nearest,
                      src_nodata=None, dst_nodata=1, init_dest_nodata=True)
            out = np.where(part != 1, part, out)
            got += 1
    if not got:
        np.save(p, np.zeros(0, np.uint8))
        return None
    np.save(p, out)
    return out


def grid(bounds):
    x0, y0, x1, y1 = bounds
    x0, y0 = math.floor((x0 - PAD) / CELL) * CELL, math.floor((y0 - PAD) / CELL) * CELL
    w, h = math.ceil((x1 + PAD - x0) / CELL), math.ceil((y1 + PAD - y0) / CELL)
    return from_origin(x0, y0 + h * CELL, CELL, CELL), (h, w)


def look(days, cache, tr, shape, inside):
    flood = np.zeros(shape, bool)
    clear = np.zeros(shape, bool)
    cloud_only = np.ones(shape, bool)
    n = 0
    for day in days:
        a = day_crop(day, cache)
        if a is None:
            continue
        n += 1
        m = np.ones(shape, np.uint8)
        reproject(a, m, src_transform=CROP_TR, src_crs='EPSG:4326', dst_transform=tr, dst_crs='EPSG:27700', resampling=Resampling.nearest)
        f = (m == 15) | (m >= 100)
        flood |= f
        clear |= f | (m == 16) | (m == 17) | (m == 99)
        cloud_only &= (m == 30) | (m == 1)
    k = max(int(inside.sum()), 1)
    return {'composites': n, 'flood_share': round(float(flood[inside].sum() / k), 4), 'clear_share': round(float(clear[inside].sum() / k), 4),
            'never_seen_share': round(float((cloud_only[inside].sum() if n else k) / k), 4)}


def main(path, cache_dir, out_csv, years):
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    g = gpd.read_file(path)
    g['geometry'] = g.geometry.buffer(0)
    g['ha'] = g.geometry.area / 1e4
    g['start'] = pd.to_datetime(g.start_date).dt.tz_localize(None).dt.date
    g['end'] = pd.to_datetime(g.end_date).dt.tz_localize(None).dt.date
    g['year'] = pd.to_datetime(g.start_date).dt.year
    t = g[g.year.isin(years) & (g.ha >= MIN_HA) & ~g.data_src.fillna('').str.startswith('Satellite')]
    plans = []
    for _, f in t.iterrows():
        end = f.end if isinstance(f.end, dt.date) and f.end >= f.start else f.start
        n = min((end - f.start).days + 5, MAX_DAYS)
        ev = [f.start + dt.timedelta(days=i) for i in range(n)]
        plans.append((f, ev, [d - dt.timedelta(days=365) for d in ev]))
    need = sorted({d for _, a, b in plans for d in a + b})
    print('outlines', len(t), 'days to read', len(need), flush=True)
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda d: day_crop(d, cache), need))
    rows = []
    for f, ev, ctl in plans:
        tr, shape = grid(f.geometry.bounds)
        inside = rasterize([f.geometry], out_shape=shape, transform=tr, dtype='uint8').astype(bool)
        e, c = look(ev, cache, tr, shape, inside), look(ctl, cache, tr, shape, inside)
        rows.append({'id': f.rec_out_id, 'group': f.rec_grp_id, 'name': f['name'], 'year': f.year, 'start': f.start, 'end': f.end, 'days_read': len(ev),
                     'src': f.data_src, 'flood_src': f.flood_src, 'ha': round(f.ha, 1), 'cells': int(inside.sum()),
                     **{f'ev_{k}': v for k, v in e.items()}, **{f'ctl_{k}': v for k, v in c.items()}})
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    print('written', len(rows), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], [int(y) for y in sys.argv[4:]])
