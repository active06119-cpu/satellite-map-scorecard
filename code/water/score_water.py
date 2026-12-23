"""Read the JRC Global Surface Water occurrence map inside each sampled lake and in a ring of land around it.

Usage: python score_water.py <params.json> <lakes.gpkg> <gsw_dir> <out.csv>
Occurrence: 0-100 = percent of valid observations (1984-2021) with water; 255 = no data.
Inside the lake: cells whose centre is inside the polygon (if none, the cell at a point inside the lake).
Ring: between `ring_inner_m` and `ring_outer_m` outside the shoreline. The ring can hold other water (rivers, other lakes).
"""
import glob
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds


def read(srcs, geom, point=None):
    b = geom.bounds
    for s in srcs:
        if b[0] < s.bounds.left or b[2] > s.bounds.right or b[1] < s.bounds.bottom or b[3] > s.bounds.top:
            continue
        w = from_bounds(*b, s.transform).round_offsets().round_lengths()
        a = s.read(1, window=w) if w.width > 0 and w.height > 0 else np.zeros((0, 0), 'uint8')
        v = a[~geometry_mask([geom], a.shape, s.window_transform(w))] if a.size else a.ravel()
        if not len(v) and point is not None:
            v = np.array([x[0] for x in s.sample([(point.x, point.y)])], 'uint8')
        return v
    return None


def main(params_path, lakes_path, gsw_dir, out):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(lakes_path)
    ring = g.geometry.buffer(p['ring_outer_m']).difference(g.geometry.buffer(p['ring_inner_m']))
    g4, r4 = g.to_crs(4326), gpd.GeoSeries(ring, crs=g.crs).to_crs(4326)
    srcs = [rasterio.open(f) for f in sorted(glob.glob(str(Path(gsw_dir) / 'occurrence_*.tif')))]
    rows = []
    for (_, r), geom, rg in zip(g.iterrows(), g4.geometry, r4):
        o = {k: r[k] for k in ('WATERBODY_POLY_ID', 'WATERSHED_GROUP_CODE', 'AREA_HA', 'size', 'split')}
        v, c = read(srcs, geom, geom.representative_point()), read(srcs, rg)
        if v is None or c is None:
            o['status'] = 'crosses_tile'
        else:
            ok, cok = v[v != 255], c[c != 255]
            o.update(status='ok' if len(ok) else 'no_data', cells=len(v), valid=len(ok), ring_valid=len(cok))
            if len(ok):
                o.update(share=round(float((ok >= p['occurrence_min']).mean()), 4), share_any=round(float((ok > 0).mean()), 4), mean_occ=round(float(ok.mean()), 1))
            if len(cok):
                o.update(ring_share=round(float((cok >= p['occurrence_min']).mean()), 4), ring_share_any=round(float((cok > 0).mean()), 4))
        rows.append(o)
    d = pd.DataFrame(rows)
    d.to_csv(out, index=False)
    print(d.status.value_counts().to_dict())


if __name__ == '__main__':
    main(*sys.argv[1:5])
