"""Read the lidar canopy height model and two public tree height maps at each plot.

Usage: python sample_height.py <params.json> <plots.csv> <meta_tiles.geojson> <out.csv> [lidar|maps|all]
lidar: Quebec government airborne lidar canopy height model (MHC, 1 m). Per plot: 95th percentile and mean of the valid 1 m cells.
meta : Meta / WRI global canopy height map (about 1 m, from Maxar images). Per plot: 95th percentile and mean, and the image date.
glclu: University of Maryland GLAD land cover 2020 (30 m), whose tree classes carry a height in metres. Per plot: value at the centre.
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
from pyproj import Transformer
from rasterio.windows import Window, from_bounds
from shapely.geometry import Point

META = 'https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/'
GLCLU = 'https://storage.googleapis.com/earthenginepartners-hansen/GLCLU2000-2020/v2/2020/{t}.tif'
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES', GDAL_HTTP_MAX_RETRY='5', GDAL_HTTP_RETRY_DELAY='3',
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')


def glclu_height(v):
    """Height in metres from the GLAD 2020 class value; -1 = no data or water (not scored)."""
    if 25 <= v <= 48:
        return float(v - 22)
    if 125 <= v <= 148:
        return float(v - 122)
    if v <= 24 or 100 <= v <= 124 or v in (241, 244, 250):
        return 0.0
    return -1.0


def read_lidar(url, rows, half):
    out = {}
    try:
        with rasterio.Env(**ENV), rasterio.open(url) as d:
            tf = Transformer.from_crs('EPSG:4326', d.crs, always_xy=True)
            for i, lon, lat in rows:
                x, y = tf.transform(lon, lat)
                w = from_bounds(x - half, y - half, x + half, y + half, d.transform).round_offsets().round_lengths()
                a = d.read(1, window=w, boundless=True, fill_value=np.nan).astype('float64')
                a[(a < -100) | (a > 150)] = np.nan
                ok = np.isfinite(a)
                if ok.sum():
                    v = np.clip(a[ok], 0, None)
                    out[i] = (float(np.percentile(v, 95)), float(v.mean()), float(ok.mean()))
                else:
                    out[i] = (np.nan, np.nan, 0.0)
    except Exception as e:  # noqa: BLE001
        print('lidar could not read', url.rsplit('/', 1)[1], str(e)[:80], flush=True)
    return out


def read_meta(tile, rows, half):
    out = {}
    try:
        dates = gpd.read_file(f'{META}metadata/{tile}.geojson')
        with rasterio.Env(**ENV), rasterio.open(f'{META}chm/{tile}.tif') as d:
            tf = Transformer.from_crs('EPSG:4326', d.crs, always_xy=True)
            for i, lon, lat in rows:
                x, y = tf.transform(lon, lat)
                h = half / math.cos(math.radians(lat))          # web mercator metres are stretched by 1/cos(lat)
                w = from_bounds(x - h, y - h, x + h, y + h, d.transform).round_offsets().round_lengths()
                a = d.read(1, window=w).astype('float64')
                m = d.read_masks(1, window=w) > 0
                hit = dates[dates.contains(Point(lon, lat))]
                date = str(hit.acq_date.max())[:10] if len(hit) else ''
                if m.sum():
                    out[i] = (float(np.percentile(a[m], 95)), float(a[m].mean()), float(m.mean()), date)
                else:
                    out[i] = (np.nan, np.nan, 0.0, date)
    except Exception as e:  # noqa: BLE001
        print('meta could not read', tile, str(e)[:80], flush=True)
    return out


def read_glclu(tile, rows):
    out = {}
    try:
        with rasterio.Env(**ENV), rasterio.open(GLCLU.format(t=tile)) as d:
            for i, lon, lat in rows:
                r, c = d.index(lon, lat)
                out[i] = int(d.read(1, window=Window(c, r, 1, 1))[0, 0])
    except Exception as e:  # noqa: BLE001
        print('glclu could not read', tile, str(e)[:80], flush=True)
    return out


def main(params_path, plots_csv, meta_tiles, out_csv, what='all'):
    p = json.loads(Path(params_path).read_text())
    half = p['plot_m'] / 2
    d = pd.read_csv(out_csv if Path(out_csv).exists() else plots_csv)
    if what in ('lidar', 'all'):
        for c in ('lidar_p95', 'lidar_mean', 'lidar_valid'):
            d[c] = np.nan
        groups = defaultdict(list)
        for i, r in d.iterrows():
            groups[r.url].append((i, r.lon, r.lat))
        with ThreadPoolExecutor(10) as ex:
            for res in ex.map(lambda kv: read_lidar(kv[0], kv[1], half), groups.items()):
                for i, v in res.items():
                    d.loc[i, ['lidar_p95', 'lidar_mean', 'lidar_valid']] = v
        print('lidar read', int(d.lidar_valid.notna().sum()), 'of', len(d), flush=True)
        d.to_csv(out_csv, index=False)
    if what in ('maps', 'all'):
        tiles = gpd.read_file(meta_tiles)
        pts = gpd.GeoDataFrame(d[['plot']], geometry=[Point(a, b) for a, b in zip(d.lon, d.lat)], crs=4326)
        j = gpd.sjoin(pts, tiles, predicate='within', how='left')
        j = j[~j.index.duplicated()]
        d['meta_tile'] = j.tile.astype(str)
        for c in ('meta_p95', 'meta_mean', 'meta_valid'):
            d[c] = np.nan
        d['meta_date'] = ''
        groups = defaultdict(list)
        for i, r in d[d.meta_tile != 'nan'].iterrows():
            groups[r.meta_tile].append((i, r.lon, r.lat))
        with ThreadPoolExecutor(10) as ex:
            for res in ex.map(lambda kv: read_meta(kv[0], kv[1], half), groups.items()):
                for i, v in res.items():
                    d.loc[i, ['meta_p95', 'meta_mean', 'meta_valid']] = v[:3]
                    d.loc[i, 'meta_date'] = v[3]
        print('meta read', int(d.meta_valid.notna().sum()), 'of', len(d), flush=True)
        d['glclu'] = -1
        groups = defaultdict(list)
        for i, r in d.iterrows():
            la, lo = math.ceil(r.lat / 10) * 10, math.floor(r.lon / 10) * 10
            groups[f'{abs(la):02d}{"N" if la >= 0 else "S"}_{abs(lo):03d}{"E" if lo >= 0 else "W"}'].append((i, r.lon, r.lat))
        with ThreadPoolExecutor(6) as ex:
            for res in ex.map(lambda kv: read_glclu(*kv), groups.items()):
                for i, v in res.items():
                    d.loc[i, 'glclu'] = v
        d['glclu_m'] = d.glclu.map(glclu_height)
        print('glclu read', int((d.glclu >= 0).sum()), 'of', len(d), flush=True)
        d.to_csv(out_csv, index=False)


if __name__ == '__main__':
    main(*sys.argv[1:6])
