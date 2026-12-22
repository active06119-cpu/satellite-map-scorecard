"""Read the ESA CCI Biomass map (100 m, Mg/ha) of the survey year at each plot.

Usage: python sample_agb.py <params.json> <plots.csv> <map_dir> <dev|test> <out.csv>
map_dir holds the 10-degree tiles as downloaded, named <N50W080>_ESACCI-BIOMASS-L4-AGB-MERGED-100m-<year>-f<version>.tif.
Per plot: the value of the cell that contains the plot centre (map_agb) and the mean of the 3 x 3 cells around it (map_agb_3x3).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio


def tile(lat, lon):
    top, left = math.floor(lat / 10) * 10 + 10, math.floor(lon / 10) * 10
    return f"{'N' if top >= 0 else 'S'}{abs(top):02d}{'E' if left >= 0 else 'W'}{abs(left):03d}"


def main(params_path, plots, map_dir, split, out):
    p = json.loads(Path(params_path).read_text())
    d = pd.read_csv(plots, dtype={'id_pe': str})
    d = d[d.split == split].copy()
    d['tile'] = [tile(a, b) for a, b in zip(d.lat, d.lon)]
    d['map_agb'], d['map_agb_3x3'] = np.nan, np.nan
    for (t, y), g in d.groupby(['tile', 'year']):
        f = Path(map_dir) / f"{t}_ESACCI-BIOMASS-L4-AGB-MERGED-100m-{y}-f{p['map_version']}.tif"
        if not f.exists():
            print('no map file', f.name, len(g), flush=True)
            continue
        with rasterio.open(f) as src:
            a = src.read(1).astype('float32')
            rows, cols = rasterio.transform.rowcol(src.transform, g.lon.to_numpy(), g.lat.to_numpy())
            rows, cols = np.asarray(rows), np.asarray(cols)
            ok = (rows >= 1) & (rows < a.shape[0] - 1) & (cols >= 1) & (cols < a.shape[1] - 1)
            idx = g.index[ok]
            r, c = rows[ok], cols[ok]
            d.loc[idx, 'map_agb'] = a[r, c]
            d.loc[idx, 'map_agb_3x3'] = np.mean([a[r + i, c + j] for i in (-1, 0, 1) for j in (-1, 0, 1)], axis=0).round(2)
    d.to_csv(out, index=False)
    print('plots', len(d), 'read', int(d.map_agb.notna().sum()))


if __name__ == '__main__':
    main(*sys.argv[1:6])
