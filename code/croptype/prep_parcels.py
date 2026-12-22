"""Fixed random sample of declared parcels from one EuroCrops country file.

Usage: python prep_parcels.py <params.json> <country.shp> <label> <out.gpkg>
Draws `draw_per_file` parcels at random (fixed seed) from the whole file, keeps those of `min_ha` or more, and of these the first `keep_per_file`.
Classes come from the declared crop's HCAT3 code (EC_hcat_c):
  maize        grain maize and green/silage maize
  winter_cereal  winter wheat (common, durum), winter rye, winter barley  -- the map's cereals are wheat, barley and rye
  spring_cereal  the spring forms of the same
  other_small_grain  the remaining wheat/rye/barley codes (season not stated), oats, triticale, spelt
  other        every other declared crop, grassland included
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio


def classify(code, p):
    c = str(code).split('.')[0]
    if any(c.startswith(x) for x in p['maize_prefixes']):
        return 'maize'
    if c in p['winter_cereal_codes']:
        return 'winter_cereal'
    if c in p['spring_cereal_codes']:
        return 'spring_cereal'
    if any(c.startswith(x) for x in p['small_grain_prefixes']):
        return 'other_small_grain'
    return 'other'


def main(params_path, shp, label, out):
    p = json.loads(Path(params_path).read_text())
    n = pyogrio.read_info(shp)['features']
    rng = np.random.default_rng(p['sample_seed'])
    fids = np.sort(rng.choice(n, min(p['draw_per_file'], n), replace=False))
    g = pyogrio.read_dataframe(shp, fids=fids, columns=['EC_hcat_n', 'EC_hcat_c'])
    g['fid'] = fids
    g = g[g.geometry.notna() & g.EC_hcat_c.notna()]
    g['ha'] = (g.geometry.to_crs(3035).area / 1e4).round(3)
    counts = {'file': label, 'parcels_in_file': int(n), 'drawn': int(len(fids)), 'with_crop_code': int(len(g))}
    g = g[g.ha >= p['min_ha']]
    counts['at_least_min_ha'] = int(len(g))
    g = g.sample(frac=1, random_state=p['sample_seed']).head(p['keep_per_file']).sort_values('fid')
    g['cls'] = [classify(c, p) for c in g.EC_hcat_c]
    g['file'] = label
    counts['kept'] = int(len(g))
    counts['by_class'] = g.cls.value_counts().to_dict()
    counts['ha_quartiles'] = [round(float(x), 2) for x in g.ha.quantile([.25, .5, .75])]
    counts['top_other'] = g[g.cls == 'other'].EC_hcat_n.value_counts().head(8).to_dict()
    counts['small_grain_names'] = g[g.cls == 'other_small_grain'].EC_hcat_n.value_counts().head(8).to_dict()
    g = g.to_crs(4326)
    c = g.geometry.representative_point()
    g['lon'], g['lat'] = c.x.round(5), c.y.round(5)
    g[['fid', 'file', 'cls', 'EC_hcat_n', 'EC_hcat_c', 'ha', 'lon', 'lat', 'geometry']].to_file(out, driver='GPKG')
    Path(out).with_suffix('.counts.json').write_text(json.dumps(counts, indent=1, ensure_ascii=False))
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == '__main__':
    main(*sys.argv[1:5])
