"""Fixed random sample of LUCAS Copernicus field plots, same rule for both survey years.

Usage: python prep_plots.py <params.json> 2018 <attributes.csv> <polygons.shp> <out.gpkg>
       python prep_plots.py <params.json> 2022 <survey_cop.csv> <poly.gpkg> <out.gpkg>
Kept: plots whose homogeneous polygon is at least min_area_m2 and whose plot land cover (cprn) is known. No survey-year-specific quality flag is used.
The class used for scoring is the plot class (cprn), which both years carry for every country. The point attributes (lc, lu, tree_h) are
missing for some countries in the 2022 attribute file and are kept only for breakdowns.
Columns: id, lc (LUCAS land cover of the point, e.g. C10), lu (land use, e.g. U120), cprn (land cover letter+digit of the homogeneous plot), tree_h (tree height class at survey), nuts0, nuts2, area_m2.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd


def main(params_path, year, attr_path, poly_path, out):
    p = json.loads(Path(params_path).read_text())
    g = gpd.read_file(poly_path)
    a = pd.read_csv(attr_path, low_memory=False)
    if year == '2018':
        t = pd.DataFrame({'id': a.POINT_ID, 'lc': a.LC1, 'lu': a.LU1, 'cprn': a.CPRN_LC, 'tree_h': a.TREE_HEIGHT_SURVEY, 'nuts0': a.NUTS0, 'nuts2': a.NUTS2})
        g = g.rename(columns={'POINT_ID': 'id'})
    else:
        t = pd.DataFrame({'id': a.POINT_ID, 'lc': a.SURVEY_LC1, 'lu': a.SURVEY_LU1, 'cprn': a.SURVEY_CPRN_LC, 'tree_h': a.SURVEY_TREE_HEIGHT_SURVEY, 'nuts0': a.POINT_NUTS0, 'nuts2': a.POINT_NUTS2})
        g = g.rename(columns={'pointid': 'id', 'surveycprnlc': 'cprn_poly', 'pointnuts0': 'nuts0_poly'})
    for d in (t, g):
        d['id'] = d['id'].astype('int64').astype(str)
    keep = [c for c in ('id', 'cprn_poly', 'nuts0_poly', 'geometry') if c in g.columns]
    g = g[keep].drop_duplicates('id').to_crs(3035)
    g['area_m2'] = g.geometry.area.round(1)
    t = t.drop_duplicates('id')
    n0 = len(g)
    g = g.merge(t, on='id', how='left')
    if 'cprn_poly' in g.columns:
        g['cprn'], g['nuts0'] = g.cprn_poly, g.nuts0_poly
        g = g.drop(columns=['cprn_poly', 'nuts0_poly'])
    counts = {'polygons': n0, 'with_point_attributes': int(g.lc.notna().sum())}
    g = g[g.cprn.astype(str).str[0].isin(list('ABCDEFGH'))]
    counts['known_land_cover'] = len(g)
    g = g[g.area_m2 >= p['min_area_m2']]
    counts['at_least_min_area'] = len(g)
    counts['by_letter_before_sampling'] = g.cprn.astype(str).str[0].value_counts().to_dict()
    s = g.sample(n=min(p['sample_n'], len(g)), random_state=p['sample_seed']).sort_values('id')
    counts['sample'] = len(s)
    counts['sample_by_letter'] = s.cprn.astype(str).str[0].value_counts().to_dict()
    counts['sample_with_point_attributes'] = int(s.lc.notna().sum())
    counts['sample_area_quartiles'] = [float(v) for v in s.area_m2.quantile([.25, .5, .75])]
    counts['countries'] = int(s.nuts0.nunique())
    s.to_crs(4326).to_file(out, driver='GPKG')
    Path(out).with_suffix('.counts.json').write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts))


if __name__ == '__main__':
    main(*sys.argv[1:6])
