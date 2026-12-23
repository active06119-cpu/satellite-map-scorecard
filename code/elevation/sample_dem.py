"""Read the government lidar terrain model and the Copernicus GLO-30 elevation model at each plot.

Usage: python sample_dem.py <params.json> <row5_sampled.csv> <out.csv>
Plots: the 30 m plots of row 5 (random points in Quebec lidar sheets), with their lidar canopy height already read.
lidar ground: Quebec airborne lidar terrain model (MNT, 1 m, bare earth). Per plot: mean of the valid 1 m cells, share valid,
              and slope from a plane fitted to those cells.
map         : Copernicus DEM GLO-30 (a surface model from TanDEM-X radar, 2011-2015), value of the cell that holds the plot centre.
"""
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds

COP = 'https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{t}_DEM/Copernicus_DSM_COG_10_{t}_DEM.tif'
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES', GDAL_HTTP_MAX_RETRY='5', GDAL_HTTP_RETRY_DELAY='3',
           CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')


def read_ground(url, rows, half):
    out = {}
    try:
        with rasterio.Env(**ENV), rasterio.open(url) as d:
            tf = Transformer.from_crs('EPSG:4326', d.crs, always_xy=True)
            for i, lon, lat in rows:
                x, y = tf.transform(lon, lat)
                w = from_bounds(x - half, y - half, x + half, y + half, d.transform).round_offsets().round_lengths()
                a = d.read(1, window=w, boundless=True, fill_value=np.nan).astype('float64')
                a[(a < -500) | (a > 5000)] = np.nan
                ok = np.isfinite(a)
                if ok.sum() >= 10:
                    yy, xx = np.nonzero(ok)
                    c = np.linalg.lstsq(np.c_[xx, yy, np.ones(len(xx))], a[ok], rcond=None)[0]
                    out[i] = (float(a[ok].mean()), float(ok.mean()), math.degrees(math.atan(math.hypot(c[0], c[1]))))
                else:
                    out[i] = (np.nan, float(ok.mean()), np.nan)
    except Exception as e:  # noqa: BLE001
        print('lidar could not read', url.rsplit('/', 1)[1], str(e)[:80], flush=True)
    return out


def read_cop(tile, rows):
    out = {}
    try:
        with rasterio.Env(**ENV), rasterio.open(COP.format(t=tile)) as d:
            for (i, lon, lat), v in zip(rows, d.sample([(r[1], r[2]) for r in rows])):
                out[i] = float(v[0])
    except Exception as e:  # noqa: BLE001
        print('map could not read', tile, str(e)[:80], flush=True)
    return out


def main(params_path, plots_csv, out_csv):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(plots_csv)[['plot', 'sheet', 'url', 'lidar_year', 'lon', 'lat', 'lidar_p95', 'lidar_mean', 'lidar_valid']]
    d['mnt_url'] = d.url.str.replace('MHC_', 'MNT_', regex=False)
    d['cop_tile'] = [f"N{math.floor(la):02d}_00_W{-math.floor(lo):03d}_00" for lo, la in zip(d.lon, d.lat)]
    jobs_g = [(u, [(i, r.lon, r.lat) for i, r in g.iterrows()]) for u, g in d.groupby('mnt_url')]
    jobs_c = [(t, [(i, r.lon, r.lat) for i, r in g.iterrows()]) for t, g in d.groupby('cop_tile')]
    with ThreadPoolExecutor(8) as ex:
        ground = {k: v for o in ex.map(lambda j: read_ground(j[0], j[1], p['plot_m'] / 2), jobs_g) for k, v in o.items()}
        cop = {k: v for o in ex.map(lambda j: read_cop(*j), jobs_c) for k, v in o.items()}
    d['ground'] = [ground.get(i, (np.nan,) * 3)[0] for i in d.index]
    d['ground_valid'] = [ground.get(i, (np.nan, 0.0, np.nan))[1] for i in d.index]
    d['slope_deg'] = [ground.get(i, (np.nan,) * 3)[2] for i in d.index]
    d['cop'] = [cop.get(i, np.nan) for i in d.index]
    d.drop(columns=['url', 'mnt_url']).round(3).to_csv(out_csv, index=False)
    print('ground read', int(d.ground.notna().sum()), 'map read', int(d['cop'].notna().sum()), 'of', len(d))


if __name__ == '__main__':
    main(*sys.argv[1:4])
