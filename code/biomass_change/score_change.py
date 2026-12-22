"""Biomass map before and after recorded harvest: mean map value inside each harvest unit.

Usage: python score_change.py <params.json> <units.gpkg> <map_dir> <out.csv>
units.gpkg comes from the row 6 frame (Quebec RATF sectors: family, start year y0, end year y1, management unit).
Years read per unit: before = y0 - 1, after = y1 + 1, and an earlier year the same number of years before `before`
(placebo window with no recorded work in this sector). Cells are those whose centre lies inside the unit.
"""
import json
import math
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds


def tile(lat, lon):
    top, left = math.floor(lat / 10) * 10 + 10, math.floor(lon / 10) * 10
    return f"N{top:02d}W{abs(left):03d}"


def main(params_path, units, map_dir, out):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(units)
    years = set(p['map_years'])
    rows, handles = [], {}
    for r in g.itertuples():
        before, after = r.y0 - 1, r.y1 + 1
        earlier = before - (after - before)
        rec = {'NO_SEC_INT': r.NO_SEC_INT, 'NO_UA': r.NO_UA, 'TY_TRAIT': r.TY_TRAIT, 'family': r.family, 'ha': r.ha, 'y0': r.y0, 'y1': r.y1,
               'before_year': before, 'after_year': after, 'earlier_year': earlier, 'status': 'ok'}
        b = r.geometry.bounds
        t = tile(b[1], b[0])
        if t != tile(b[3], b[2]):
            rec['status'] = 'crosses_tile'
        elif before not in years or after not in years:
            rec['status'] = 'year_outside_map'
        else:
            for name, y in (('earlier', earlier), ('before', before), ('after', after)):
                if y not in years:
                    continue
                key = (t, y)
                if key not in handles:
                    handles[key] = rasterio.open(Path(map_dir) / f"{t}_ESACCI-BIOMASS-L4-AGB-MERGED-100m-{y}-f{p['map_version']}.tif")
                src = handles[key]
                w = from_bounds(*b, src.transform).round_offsets().round_lengths()
                a = src.read(1, window=w)
                m = ~geometry_mask([r.geometry], a.shape, src.window_transform(w)) if a.size else np.zeros(a.shape, bool)
                rec['cells'] = int(m.sum())
                if m.sum():
                    rec[name] = round(float(a[m].mean()), 2)
            if rec.get('cells', 0) < p['min_cells']:
                rec['status'] = 'too_few_cells'
        rows.append(rec)
    d = pd.DataFrame(rows)
    d.to_csv(out, index=False)
    print(len(d), d.status.value_counts().to_dict())


if __name__ == '__main__':
    main(*sys.argv[1:5])
