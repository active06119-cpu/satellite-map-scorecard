"""Read the WorldCereal 2021 maize and winter-cereals maps inside each sampled parcel.

Usage: python sample_map.py <map_dir> <out.csv> <parcels.gpkg>...
Map values: 100 = the crop, 0 = other temporary crop, 254 = not temporary cropland, 255 = outside this zone's file.
A parcel is read from every zone file whose extent covers it; the file with the most valid (not 255) cells is used.
Per parcel and product: valid cells, share of them with the crop (100), share not cropland (254).
"""
import glob
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds

PRODUCTS = {'maize': '*_tc-maize-main_maize_*_classification.tif', 'wc': '*_tc-wintercereals_wintercereals_*_classification.tif'}


def read(srcs, geom):
    best = (0, np.nan, np.nan, '')
    b = geom.bounds
    for name, s in srcs:
        if b[0] < s.bounds.left or b[2] > s.bounds.right or b[1] < s.bounds.bottom or b[3] > s.bounds.top:
            continue
        w = from_bounds(*b, s.transform).round_offsets().round_lengths()
        a = s.read(1, window=w)
        if not a.size:
            continue
        m = ~geometry_mask([geom], a.shape, s.window_transform(w))
        v = a[m]
        v = v[v != 255]
        if len(v) > best[0]:
            best = (int(len(v)), round(float((v == 100).mean()), 4), round(float((v == 254).mean()), 4), name)
    return best


def main(map_dir, out, *parcel_files):
    g = pd.concat([gpd.read_file(f) for f in parcel_files], ignore_index=True)
    for key, pat in PRODUCTS.items():
        srcs = [(Path(f).name.split('_')[0], rasterio.open(f)) for f in sorted(glob.glob(str(Path(map_dir) / pat)))]
        res = [read(srcs, geom) for geom in g.geometry]
        g[f'{key}_cells'], g[f'{key}_share'], g[f'{key}_notcrop'], g[f'{key}_zone'] = zip(*res)
        print(key, 'zone files', [n for n, _ in srcs], 'read', int((g[f'{key}_cells'] > 0).sum()), 'of', len(g), flush=True)
    pd.DataFrame(g.drop(columns='geometry')).to_csv(out, index=False)


if __name__ == '__main__':
    main(*sys.argv[1:])
