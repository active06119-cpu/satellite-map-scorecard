"""Read the JRC Global Forest Cover 2020 map (V4, 10 m; 1 = forest) inside each field plot.

Usage: python sample_gfc.py <plots.gpkg> <out.csv>
Per plot: number of map cells whose centre is inside the polygon, and the share of them the map calls forest.
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds

URL = 'https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/FOREST/GFC2020/LATEST/single-cog/JRC_GFC2020_V4_COG.tif'
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='5', GDAL_HTTP_RETRY_DELAY='3', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')


def chunk(rows):
    out = {}
    with rasterio.Env(**ENV), rasterio.open(URL) as d:
        for i, geom in rows:
            try:
                w = from_bounds(*geom.bounds, d.transform).round_offsets().round_lengths()
                a = d.read(1, window=w)
                m = ~geometry_mask([geom], a.shape, d.window_transform(w))
                if m.sum():
                    out[i] = (int(m.sum()), float((a[m] == 1).mean()))
            except Exception as e:  # noqa: BLE001
                print('could not read', i, str(e)[:80], flush=True)
    return out


def main(plots, out_csv):
    g = gpd.read_file(plots)
    rows = list(zip(g.index, g.geometry))
    g['cells'], g['map_forest_share'] = np.nan, np.nan
    with ThreadPoolExecutor(12) as ex:
        for res in ex.map(chunk, [rows[k:k + 100] for k in range(0, len(rows), 100)]):
            for i, v in res.items():
                g.loc[i, ['cells', 'map_forest_share']] = v
    c = g.geometry.representative_point()
    g['lon'], g['lat'] = c.x.round(5), c.y.round(5)
    pd.DataFrame(g.drop(columns='geometry')).to_csv(out_csv, index=False)
    print('plots', len(g), 'read', int(g.cells.notna().sum()))


if __name__ == '__main__':
    main(*sys.argv[1:3])
