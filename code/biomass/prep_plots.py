"""Field plots of the Quebec 5th forest inventory (PET5 file) with above-ground biomass per hectare.

Usage: python prep_plots.py <params.json> <PET5.gpkg> <out.csv>
Biomass comes from the government's own per-plot values (oven-dry tonnes per hectare), summed over live stems
(400 m2 plot, DBH over 9 cm) and saplings (40 m2 sub-plot).
  agb_woody = wood and bark of the merchantable stem + branches   (matches the map's definition: woody parts, no stump, no foliage)
  agb_total = all above-ground components including foliage and stump
Blocks are the first `block_chars` characters of the map-sheet code; a seeded draw puts `dev_block_share` of blocks in development.
"""
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(params_path, gpkg, out):
    p = json.loads(Path(params_path).read_text())
    c = sqlite3.connect(gpkg)
    pl = pd.read_sql('select id_pe, type_pe, feuillet, latitude lat, longitude lon, substr(date_sond,1,4) year from placette', c)
    states = ','.join(f"'{s}'" for s in p['live_states'])
    t = pd.read_sql(f'''select id_pe, sum(b_arb_ma_bo_ha + b_arb_ma_ec_ha + b_arb_br_ha) w, sum(b_arb_tot_ha) stot, sum(tige_ha) stems_ha
                        from dendro_tiges where etat in ({states}) group by id_pe''', c)
    g = pd.read_sql('select id_pe, sum(b_arb_bo_ha + b_arb_ec_ha + b_arb_br_ha) gw, sum(b_arb_tot_ha) gtot from dendro_gaules group by id_pe', c)
    o = pd.read_sql('select id_pe, origine, an_origine, perturb, an_perturb, type_couv, cl_haut, cl_dens from pee_ori_sond', c).drop_duplicates('id_pe')
    d = pl.merge(t, on='id_pe', how='left').merge(g, on='id_pe', how='left').merge(o, on='id_pe', how='left')
    d['year'] = d.year.astype(int)
    d['has_stems'] = d.w.notna()
    d['agb_woody'] = (d.w.fillna(0) + d.gw.fillna(0)).round(2)
    d['agb_total'] = (d.stot.fillna(0) + d.gtot.fillna(0)).round(2)
    counts = {'plots': len(d)}
    d = d[d.year.isin(p['map_years'])]
    counts['in_map_years'] = len(d)
    d = d[d.lat.notna() & d.lon.notna() & d.feuillet.notna()]
    counts['with_position'] = len(d)
    d['block'] = d.feuillet.str[:p['block_chars']]
    blocks = sorted(d.block.unique())
    rng = np.random.default_rng(p['block_seed'])
    dev = set(rng.choice(blocks, max(1, round(len(blocks) * p['dev_block_share'])), replace=False))
    d['split'] = np.where(d.block.isin(dev), 'dev', 'test')
    counts.update(blocks=len(blocks), dev_blocks=len(dev), dev=int((d.split == 'dev').sum()), test=int((d.split == 'test').sum()))
    for s in ('dev', 'test'):
        v = d[d.split == s]
        counts[s + '_make_up'] = {'agb_woody_quartiles': [round(float(x), 1) for x in v.agb_woody.quantile([.25, .5, .75])],
                                  'by_year': {int(k): int(n) for k, n in v.year.value_counts().sort_index().items()},
                                  'by_type': v.type_pe.value_counts().to_dict(), 'cover': v.type_couv.value_counts(dropna=False).to_dict(),
                                  'no_stem_record': int((~v.has_stems).sum()), 'lat_median': round(float(v.lat.median()), 2)}
    cols = ['id_pe', 'split', 'block', 'type_pe', 'lat', 'lon', 'year', 'agb_woody', 'agb_total', 'stems_ha', 'has_stems',
            'origine', 'an_origine', 'perturb', 'an_perturb', 'type_couv', 'cl_haut', 'cl_dens']
    d[cols].sort_values('id_pe').to_csv(out, index=False)
    Path(out).with_suffix('.counts.json').write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts))


if __name__ == '__main__':
    main(*sys.argv[1:4])
