"""Lay agency fire perimeters on a public burned-area map (MCD64A1 yearly mosaic) and on Hansen loss year.

Usage: python score_fire.py <fires.json> <mcd64_dir> <province.json> <out_dir> <year> [<year> ...]
  fires.json     BC historical fire polygons (all creation methods) for those years, EPSG:3005
  mcd64_dir      mcd64_<year>.tif from mcd64.py
Writes <out_dir>/fires.csv (one row per GPS perimeter >= MIN_HA) and <out_dir>/outside.json (map-burned area outside any record).
No thresholds are applied here; summarise.py does that.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, reproject, transform_bounds

GPS = ['Non-corrected airborne GPS', 'Non-corrected ground GPS', 'Corrected airborne GPS', 'Corrected ground GPS']
MIN_HA = 10.0
CELL = 100.0        # per-fire grid, metres (EPSG:3005)
PAD = 2000.0
NEAR_M = 500.0      # one MODIS cell
WIDE = 250.0        # province-wide grid for the outside-record tally
HANSEN = 'https://storage.googleapis.com/earthenginepartners-hansen/GFC-2024-v1.12/Hansen_GFC-2024-v1.12_lossyear_{lat}_{lon}.tif'


def grid(bounds, cell, pad):
    x0, y0, x1, y1 = bounds
    x0, y0 = math.floor((x0 - pad) / cell) * cell, math.floor((y0 - pad) / cell) * cell
    w, h = math.ceil((x1 + pad - x0) / cell), math.ceil((y1 + pad - y0) / cell)
    return from_origin(x0, y0 + h * cell, cell, cell), (h, w)


def warp(src, tr, shape, nodata):
    out = np.full(shape, nodata, src.dtypes[0])
    reproject(rasterio.band(src, 1), out, dst_transform=tr, dst_crs='EPSG:3005', resampling=Resampling.nearest,
              src_nodata=None, dst_nodata=nodata, init_dest_nodata=True)
    return out


def hansen_tiles(bounds):
    w, s, e, n = transform_bounds('EPSG:3005', 'EPSG:4326', *bounds, densify_pts=21)
    out = []
    for top in range(int(math.ceil(n / 10) * 10), int(math.floor(s / 10) * 10), -10):
        for left in range(int(math.floor(w / 10) * 10), int(math.floor(e / 10) * 10) + 10, 10):
            if left < e and left + 10 > w and top > s and top - 10 < n:
                out.append(HANSEN.format(lat=f'{abs(top):02d}{"N" if top >= 0 else "S"}', lon=f'{abs(left):03d}{"E" if left >= 0 else "W"}'))
    return out


def main(fires_path, mcd_dir, prov_path, out_dir, years):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    g = gpd.read_file(fires_path)
    g['geometry'] = g.geometry.buffer(0)
    g['ha'] = g.geometry.area / 1e4
    prov = gpd.read_file(prov_path).geometry.buffer(0).union_all()
    rows, outside = [], {}
    hcache = {}
    for year in years:
        gy = g[g.FIRE_YEAR == year]
        src = rasterio.open(Path(mcd_dir) / f'mcd64_{year}.tif')
        truth = gy[gy.CREATION_METHOD.isin(GPS) & (gy.ha >= MIN_HA)]
        for _, f in truth.iterrows():
            tr, shape = grid(f.geometry.bounds, CELL, PAD)
            inside = rasterize([f.geometry], out_shape=shape, transform=tr, dtype='uint8').astype(bool)
            near = rasterize([f.geometry.buffer(NEAR_M)], out_shape=shape, transform=tr, dtype='uint8').astype(bool)
            m = warp(src, tr, shape, -1)
            n_in = int(inside.sum())
            burned = m > 0
            loss = np.zeros(shape, np.uint8)
            for url in hansen_tiles(f.geometry.bounds):
                if url not in hcache:
                    hcache[url] = rasterio.open(url)
                part = warp(hcache[url], tr, shape, 0)
                loss = np.maximum(loss, part)
            y2 = year - 2000
            days = m[inside & burned]
            rows.append({
                'fire': f.FIRE_LABEL, 'year': year, 'method': f.CREATION_METHOD, 'cause': f.FIRE_CAUSE,
                'fire_date': str(f.FIRE_DATE)[:10], 'gps_date': str(f.GPS_TRACK_DATE)[:10], 'ha': round(f.ha, 1), 'cells': n_in,
                'mcd_unmapped_share': round(float((m[inside] < 0).mean()), 4) if n_in else None,
                'mcd_share': round(float(burned[inside].mean()), 4) if n_in else None,
                'mcd_near_cells': int((burned & near).sum()),
                'mcd_first_day': int(days.min()) if days.size else None, 'mcd_last_day': int(days.max()) if days.size else None,
                'hansen_share_y': round(float((loss[inside] == y2).mean()), 4) if n_in else None,
                'hansen_share_y_y1': round(float(((loss[inside] == y2) | (loss[inside] == y2 + 1)).mean()), 4) if n_in else None,
            })
        # province-wide: map-burned area outside every recorded perimeter (any creation method), one MODIS cell of slack
        tr, shape = grid(prov.bounds, WIDE, 0)
        m = warp(src, tr, shape, -1)
        inprov = rasterize([prov], out_shape=shape, transform=tr, dtype='uint8').astype(bool)
        rec = rasterize(list(gy.geometry.buffer(NEAR_M)), out_shape=shape, transform=tr, dtype='uint8').astype(bool)
        rec0 = rasterize(list(gy.geometry), out_shape=shape, transform=tr, dtype='uint8').astype(bool)
        burned = (m > 0) & inprov
        k = WIDE * WIDE / 1e4
        outside[str(year)] = {
            'map_burned_ha': round(float(burned.sum() * k)), 'recorded_ha_all_methods': round(float((rec0 & inprov).sum() * k)),
            'map_burned_inside_records_ha': round(float((burned & rec0).sum() * k)),
            'map_burned_outside_records_ha': round(float((burned & ~rec).sum() * k)),
            'outside_share_of_map_burned': round(float((burned & ~rec).sum() / max(burned.sum(), 1)), 4),
            'province_unmapped_share': round(float((m[inprov] < 0).mean()), 4), 'perimeters': int(len(gy)),
        }
        print(year, len(truth), outside[str(year)], flush=True)
    pd.DataFrame(rows).to_csv(out / 'fires.csv', index=False)
    (out / 'outside.json').write_text(json.dumps(outside, indent=1))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], [int(y) for y in sys.argv[5:]])
