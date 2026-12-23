"""Fetch the polygons of the sampled wetlands from the BC open maps WFS. Usage: python fetch_lakes.py <sample.csv> <out.gpkg>"""
import io
import sys

import geopandas as gpd
import pandas as pd
import requests

URL = 'https://openmaps.gov.bc.ca/geo/pub/WHSE_BASEMAPPING.FWA_WETLANDS_POLY/ows'


def main(sample_csv, out):
    s = pd.read_csv(sample_csv)
    ids = s.WATERBODY_POLY_ID.tolist()
    parts = []
    for i in range(0, len(ids), 100):
        q = {'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature', 'typeName': 'pub:WHSE_BASEMAPPING.FWA_WETLANDS_POLY',
             'outputFormat': 'json', 'srsName': 'EPSG:3005', 'propertyName': 'WATERBODY_POLY_ID,GEOMETRY',
             'CQL_FILTER': 'WATERBODY_POLY_ID IN (%s)' % ','.join(str(x) for x in ids[i:i + 100])}
        r = requests.post(URL, data=q, timeout=300)
        r.raise_for_status()
        parts.append(gpd.read_file(io.BytesIO(r.content)))
        print(i, len(parts[-1]), flush=True)
    g = pd.concat(parts, ignore_index=True).set_crs(3005, allow_override=True)
    g = g.dissolve('WATERBODY_POLY_ID').reset_index()[['WATERBODY_POLY_ID', 'geometry']].merge(s, on='WATERBODY_POLY_ID')
    g.to_file(out, driver='GPKG')
    print('wetlands', len(g), 'of', len(s))


if __name__ == '__main__':
    main(*sys.argv[1:3])
