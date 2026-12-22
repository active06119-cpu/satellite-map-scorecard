"""Put 30 m burned-area tiles (GABAM style: 5 degree tiles named by top latitude and left longitude, 1 = burned)
into one yearly file that score_fire.py reads in place of the MODIS mosaic.

Output: <out_dir>/mcd64_<year>.tif (the name score_fire.py expects), EPSG:4326, 0.00025 degree cells, int16,
1 = burned, 0 = not burned. The product has no 'not mapped' value, so nothing is written as -1 except where a tile is missing.

Usage: python gabam.py <tile_dir> <out_dir> <west> <south> <east> <north> <year>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import Window

CELL = 0.00025
TILE = 5
N = round(TILE / CELL)  # 20000


def main(tile_dir, out_dir, west, south, east, north, year):
    west, south, east, north = (int(float(v)) for v in (west, south, east, north))
    assert all(v % TILE == 0 for v in (west, south, east, north)), 'box must sit on 5 degree lines'
    files = {p.name.split('_')[0]: p for p in Path(tile_dir).rglob('*.tif')}
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    w, h = round((east - west) / CELL), round((north - south) / CELL)
    missing, burned = [], 0
    with rasterio.open(Path(out_dir) / f'mcd64_{year}.tif', 'w', driver='GTiff', width=w, height=h, count=1, dtype='int16', crs='EPSG:4326',
                       transform=from_origin(west, north, CELL, CELL), compress='deflate', tiled=True, blockxsize=512, blockysize=512,
                       nodata=-1, BIGTIFF='YES') as dst:
        for top in range(north, south, -TILE):
            for left in range(west, east, TILE):
                name = f'{"N" if top >= 0 else "S"}{abs(top):02d}{"E" if left >= 0 else "W"}{abs(left):03d}'
                win = Window(round((left - west) / CELL), round((north - top) / CELL), N, N)
                if name not in files:
                    missing.append(name)
                    dst.write(np.full((N, N), -1, np.int16), 1, window=win)
                    continue
                with rasterio.open(files[name]) as src:
                    assert src.width == N and src.height == N and abs(src.bounds.left - left) < 1e-6 and abs(src.bounds.top - top) < 1e-6, name
                    a = (src.read(1) > 0).astype(np.int16)
                burned += int(a.sum())
                dst.write(a, 1, window=win)
    print(year, 'tiles', len(files), 'missing', missing, 'burned_cells', burned, flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:8])
