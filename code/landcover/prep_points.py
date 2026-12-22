"""Draw a fixed random sample of LUCAS Copernicus polygons and write their centre points.

Usage: python prep_points.py 2018 <attributes.csv> <polygons.shp> <out.csv> <n> <seed>
       python prep_points.py 2022 <survey_cop.csv> <poly.gpkg> <out.csv> <n> <seed>
Output columns: id, lon, lat, lc (LUCAS land cover letter of the homogeneous plot, A..H), nuts0, area_m2
"""
from __future__ import annotations

import sys

import geopandas as gpd
import pandas as pd


def main(year, attr_path, poly_path, out_csv, n, seed):
    g = gpd.read_file(poly_path)
    if year == '2018':
        a = pd.read_csv(attr_path, low_memory=False)
        a = a[a.COPERNICUS_CLEANED == True]  # noqa: E712  (the dataset's own quality flag)
        t = pd.DataFrame({'id': a.POINT_ID, 'lc': a.CPRN_LC.astype(str).str[0], 'nuts0': a.NUTS0})
        g = g.rename(columns={'POINT_ID': 'id'})
    else:
        g = g.rename(columns={'pointid': 'id'})
        t = pd.DataFrame({'id': g.id, 'lc': g.surveycprnlc.astype(str).str[0], 'nuts0': g.pointnuts0})
    g['id'] = g['id'].astype('int64').astype(str)
    t['id'] = t['id'].astype('int64').astype(str)
    g = g[['id', 'geometry']].drop_duplicates('id')
    t = t.drop_duplicates('id').merge(g, on='id')
    t = t[t.lc.isin(list('ABCDEFGH'))]
    t = gpd.GeoDataFrame(t, geometry='geometry', crs=g.crs)
    t['area_m2'] = t.to_crs(3035).geometry.area.round(1)
    c = t.to_crs(3035).geometry.representative_point().to_crs(4326)
    t['lon'], t['lat'] = c.x.round(6), c.y.round(6)
    print('usable polygons', len(t), t.lc.value_counts().to_dict())
    s = t.sample(n=min(int(n), len(t)), random_state=int(seed)).sort_values('id')
    s[['id', 'lon', 'lat', 'lc', 'nuts0', 'area_m2']].to_csv(out_csv, index=False)
    print('sample', len(s), s.lc.value_counts().to_dict())


if __name__ == '__main__':
    main(*sys.argv[1:7])
