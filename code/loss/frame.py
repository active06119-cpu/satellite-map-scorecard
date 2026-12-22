"""Build harvest units from the Quebec RATF yearly files (government record of work done on public forest).

Usage: python frame.py <params.json> <out.gpkg> <RATF.gdb> [<RATF.gdb> ...] [exclude=<units.gpkg>]
A unit is one intervention sector (NO_SEC_INT): all its polygons joined. Kept: every polygon surveyed by GPS (MET_PROD = GPS),
start and end dates present, treatment code in the clearcut or partial family (by code prefix, see params), area >= min_ha.
A sector found in two yearly files is kept once (first file). Sectors whose work spans more than `max_span_years` calendar years are dropped.
With exclude=, sectors already present in that file (the development units) are dropped.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio


def family(code, fams):
    for name in ('clearcut', 'partial'):          # CPRS is tested before CPR_
        if any(str(code).startswith(p) for p in fams[name]):
            return name
    return None


def main(params_path, out, *gdbs):
    p = json.loads(Path(params_path).read_text())
    excl = [a.split('=', 1)[1] for a in gdbs if a.startswith('exclude=')]
    gdbs = [a for a in gdbs if not a.startswith('exclude=')]
    parts, counts = [], {}
    for gdb in gdbs:
        name = Path(gdb).name
        si = pyogrio.read_dataframe(gdb, layer='si')[['NO_SEC_INT', 'NO_UA', 'TY_TRAIT', 'DT_DEBUT', 'DT_FIN']].drop_duplicates('NO_SEC_INT')
        pol = pyogrio.read_dataframe(gdb, layer='pol_int')
        pol['gps'] = pol.MET_PROD == 'GPS'
        u = pol.dissolve('NO_SEC_INT', aggfunc={'gps': 'min', 'NO_POL_INT': 'count'}).reset_index().merge(si, on='NO_SEC_INT')
        u['family'] = u.TY_TRAIT.map(lambda c: family(c, p['families']))
        u['ha'] = u.geometry.area / 1e4
        c = {'sectors_with_polygons': len(u), 'in_a_family': int(u.family.notna().sum())}
        u = u[u.family.notna()]
        c['all_gps'] = int(u.gps.sum())
        u = u[u.gps]
        ok = u.DT_DEBUT.notna() & u.DT_FIN.notna()
        c['with_dates'] = int(ok.sum())
        u = u[ok]
        c['at_least_min_ha'] = int((u.ha >= p['min_ha']).sum())
        u = u[u.ha >= p['min_ha']]
        u['file'] = name
        counts[name] = c
        parts.append(u.to_crs(4326))
    d = pd.concat(parts)
    n = len(d)
    d = d.drop_duplicates('NO_SEC_INT')
    counts['dropped_as_repeat'] = n - len(d)
    d['y0'] = d.DT_DEBUT.astype(str).str[:4].astype(int)
    d['y1'] = d.DT_FIN.astype(str).str[:4].astype(int)
    counts['dropped_long_span'] = int(((d.y1 - d.y0) > p['max_span_years']).sum())
    d = d[(d.y1 - d.y0) <= p['max_span_years']]
    if excl:
        seen = set(pyogrio.read_dataframe(excl[0], read_geometry=False).NO_SEC_INT)
        counts['dropped_as_in_excluded_file'] = int(d.NO_SEC_INT.isin(seen).sum())
        d = d[~d.NO_SEC_INT.isin(seen)]
    d = d[['NO_SEC_INT', 'NO_UA', 'TY_TRAIT', 'family', 'ha', 'y0', 'y1', 'file', 'geometry']].reset_index(drop=True)
    d.to_file(out, driver='GPKG')
    counts['units'] = d.family.value_counts().to_dict()
    counts['codes'] = {f: d[d.family == f].TY_TRAIT.value_counts().head(12).to_dict() for f in ('clearcut', 'partial')}
    counts['ha_quartiles'] = {f: [round(float(v), 1) for v in d[d.family == f].ha.quantile([.25, .5, .75])] for f in ('clearcut', 'partial')}
    counts['start_years'] = d.y0.value_counts().sort_index().to_dict()
    counts['span_years'] = (d.y1 - d.y0).value_counts().sort_index().to_dict()
    counts['management_units'] = int(d.NO_UA.nunique())
    Path(out).with_suffix('.counts.json').write_text(json.dumps(counts, indent=1, ensure_ascii=False))
    print(json.dumps(counts, ensure_ascii=False))


if __name__ == '__main__':
    main(*sys.argv[1:])
