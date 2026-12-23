# Result files

- `row1_modis_frozen/` – row 1 as frozen. `summary.json` (scorecard numbers), `fires.csv` (one row per GPS fire perimeter of 10 ha or more), `outside.json` (map-burned area outside the record, by year), `download_receipt.json` (hash of the perimeter download, MODIS items per year, missing months).
- `row1_modis_filled/` – row 1b, same code after adding the three missing months.
- `row2_30m/` – `2021_*` is GABAM 2021, `2023_*` is the Canada 2023 map.
- `row3_flood/` – `test_summary.json`, `test_outlines.csv` (one row per flood outline).
- `row4_landcover/` – `test_summary.json` (agreement, per-class recall and precision, confusion table), `test_sampled.csv` (one row per sampled plot: id, lon, lat, field class letter `lc`, country, plot area, map values `wc` and `io` at the pixel, `wc_mode` and `io_mode` over 3x3 pixels).
- `row5_height/` – `test_summary.json`, `test_sampled.csv` (one row per plot: sheet, lidar year, leaf state, point density, lon, lat, lidar 95th percentile / mean / valid share, Meta tile, Meta 95th percentile / mean / valid share / image date, GLAD class value `glclu` and its height `glclu_m`, year of the sheet file).
- `row6_partialcut/` – `test_summary.json`, `test_scored.csv` (one row per sector: id, management unit, treatment code, family, area, start and end year, file, cells, share of cells with loss in the event window / the window before / earlier / later).
- `row7_forest2020/` – `test_summary.json`, `test_sampled.csv` (one row per survey polygon: id, area, point attributes where the survey file has them, polygon class `cprn`, country, number of map cells inside, share of them the map calls forest, lon, lat).
- `row8_biomass/` – `test_summary.json`, `test_sampled.csv` (one row per plot: id, block, plot type, lat, lon, survey year, woody and total above-ground biomass in Mg/ha, stand attributes, map tile, map value at the plot cell, mean of the 3 × 3 cells).
- `row9_biomass_change/` – `test_summary.json`, `test_scored.csv` (one row per sector: id, management unit, treatment code, family, area, start and end year, the three map years, status, cells, map mean in the earlier, before and after year).
- `row10_croptype/` – `test_summary.json`, `test_sampled.csv` (one row per parcel: country file, class, declared crop name and HCAT3 code, area, a point inside the parcel, and per map the number of valid cells, the share carrying the crop, the share not cropland, the zone file used).
- `row11_water/` – `test_summary.json`, `test_scored.csv` (one row per lake: Freshwater Atlas polygon id, watershed group, area, size class, status, cells, share of cells with water in at least half of the observations, share ever water, mean occurrence, and the same shares for the ring outside the shoreline).
- `row12_water10m/` – `test_summary.json`, `test_scored.csv` (same columns as row 11; `share` is the share of cells in the water class), `test_compare.json` (the lake-by-lake table).
- `row13_elevation/` – `test_summary.json` (as frozen), `test_summary_minus1.json` (without the one misread plot), `test_sampled.csv` (one row per plot: id, sheet, lidar year, position, lidar canopy height 95th percentile and mean, lidar ground elevation, share of the plot with lidar, slope, map tile, map elevation `cop`).
- `row14_crop_grass/` – `test_summary.json`, `test_sampled.csv` (one row per parcel: the row 10 parcel columns, valid cells, the share of each WorldCover class `c10` … `c100`, and the most frequent class `top`).
- `row15_wetland/` – `test_summary.json`, `test_scored.csv` (one row per wetland: Freshwater Atlas polygon id, watershed group, area, size class, a point inside, valid cells, the share of each WorldCover class `c10` … `c100`, and the most frequent class `top`).
- `row16_forest_type/` – `test_summary.json`, `test_scored.csv` (one row per plot: plot id, block, position, survey year, record cover type `type_couv`, height and density class, map value, map type).

Column notes

- In every fire table the columns `mcd_share`, `mcd_near_cells` and so on hold the values of the map under test. In `row2_30m/` that map is the 30 m product, not MODIS; the scoring code was left unchanged, so the column names were too.
- `mcd_share` – share of the perimeter's 100 m cells that the map marks as burned in the fire year.
- `hansen_share_y_y1` – share marked as tree cover loss in the fire year or the next year (`hansen_share_y`: fire year only, used for 2024).
- Flood table: `ev_flood_share` – share of the outline marked as flood water in any composite of the event window; `ctl_*` – the same for the window one year earlier; `*_composites` – number of composites found in the archive for that window.
