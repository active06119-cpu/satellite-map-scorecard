# Public satellite map scorecard

Public satellite maps, each scored once against government records that were made without satellites.
Sixteen rows so far: two burned-area rows, one flood row, one land cover row, one tree height row, one forest loss row, one forest baseline row, two biomass rows, two crop rows, two surface water rows, one elevation row, one wetland row, one forest type row.
The scoring rules were fixed and committed before the test data was scored.

This is a research note. It is not a product claim, and the numbers describe these maps in the regions tested only.

## Method

1. Pick a public map and a government record of the same thing (burned area, flooded area, land cover, tree height, logging).
2. Use only records that were not derived from satellite images (GPS-tracked fire perimeters; flood outlines from aerial photos and ground survey; a field survey of land cover; airborne lidar; GPS-surveyed harvest boundaries).
3. Write the scoring code on earlier years ("development years"), then freeze code and settings (file hashes are in `freeze/`).
4. Score the test years once. No pass/fail threshold was set.

In rows 1–3, "captured" means the map marks more than 10% of the recorded area.
This measures whether the map found the event. How much of the area it marked is reported separately.
In row 4, "agrees" means the map's class at the pixel of a surveyed point equals the class recorded in the field, on a common legend of seven classes.

## Scorecard

| Row | Public map | Government record | Test years | Records | Captured / agrees | 95% interval |
|---|---|---|---|---|---|---|
| 1 | MODIS burned area MCD64A1 v061 (500 m), as listed on Planetary Computer | British Columbia fire perimeters, GPS-tracked, 100 ha or more | 2021–2024 | 388 | 219 (56.4%) | 52.6–60.3% |
| 1b | Same map, with three missing months added from the NASA original | same | same | 388 | 257 (66.2%) | 62.1–70.1% |
| 2a | GABAM annual burned area (30 m, Landsat) | same | 2021 | 116 | 94 (81.0%) | 75.0–87.1% |
| 2b | Canada 2023 burned area (30 m, Landsat + Sentinel-2) | same | 2023 | 145 | 98 (67.6%) | 60.7–74.5% |
| 3 | NOAA VIIRS flood map, 5-day composite (375 m) | England Recorded Flood Outlines, non-satellite sources, 100 ha or more | 2019, 2020, 2023, 2024 | 59 | 53 (89.8%) | 80.0–95.0% |
| 6 | Hansen Global Forest Change v1.12 loss year (30 m) – **partial cuts** | Quebec RATF harvest records, GPS-surveyed boundaries, 1 ha or more | 2021-22, 2022-23 | 320 | 224 (70.0%) | 57.6–83.3% |
| 6 ref | same map – clearcuts | same | same | 3,450 | 3,347 (97.0%) | 94.2–98.6% |
| 4a | ESA WorldCover 2021 (10 m) | EU LUCAS 2022 field survey (Copernicus module), random 10,000 plots | 2022 | 9,998 | 6,916 (69.2%) | 68.3–70.1% |
| 4b | Impact Observatory annual land cover 2022 (10 m) | same | 2022 | 9,999 | 5,940 (59.4%) | 58.4–60.4% |

**Row 1 and row 1b.** The frozen result is 56.4%. After scoring, we found that the Planetary Computer catalogue
did not list MCD64A1 for September 2023, July 2024 and November 2024. July is the peak fire month in British Columbia.
Row 1b adds those months from the NASA LP DAAC files and scores again with the same code. It was not pre-registered,
so both numbers are shown. The low figure in row 1 reflects a gap in one distribution copy, not the MODIS product itself.

For reference, on the same 388 fires the Hansen Global Forest Change loss-year map marks 367 (94.6%).
That map shows tree cover loss of any cause, including logging, so it is not a like-for-like burned-area map.

## Row 16: forest type

Copernicus Global Land Service LC100 2019 (100 m), forest type layer, against the cover type of the stand at each sample plot of the Quebec fifth forest inventory (conifer, broadleaved, mixed).
Same plots and same development/test blocks as row 8. The map is read at the 100 m cell that holds the plot; needleleaf = conifer, broadleaf = broadleaved, mixed = mixed.
Of 34,328 test plots, 33,611 were scored: at 712 the map gives no type, 2 have no data, 3 lie outside the window we cut from the map.

| | Test | 95% interval | Development |
|---|---|---|---|
| **Agreement on three classes** | 21,397 / 33,611 (**63.7%**) | 61.9–65.7 | 64.5% |
| Guessing the most common record type | 37.3% | | 48.0% |
| Pure stands only (conifer against broadleaved) | 11,191 / 11,440 (97.8%) | 97.2–98.4 | 97.3% |
| Pure stand called the opposite pure type | 249 / 21,070 (1.2%) | 0.9–1.6 | 1.6% |

| Record ＼ Map | Conifer | Broadleaved | Mixed | Right |
|---|---|---|---|---|
| Conifer 11,137 | 7,195 | 49 | 3,893 | 64.6% |
| Broadleaved 9,933 | 200 | 3,996 | 5,737 | 40.2% |
| Mixed 12,541 | 1,735 | 600 | 10,206 | 81.4% |

- The map almost never swaps conifer and broadleaved. The errors are in "mixed".
- The map uses "mixed" too often: 59% of plots on the map, 37% in the record. It calls 58% of broadleaved stands and 35% of conifer stands mixed.
- Where the map says conifer it is right 79% of the time, broadleaved 86%, mixed 51%.
- **The two definitions of "mixed" may differ.** The record is the stand classification of the Quebec inventory; we did not confirm its thresholds from a document, nor the map's. A 100 m cell that straddles two stands also becomes mixed. We cannot say how much of the excess is definition, how much is cell size and how much is error.
- Plots exist only in stands 7 m or taller. We did not check whether the Quebec inventory was used to make the map.

## Row 15: wetlands

ESA WorldCover 2021 v200 (10 m) against the wetlands of the British Columbia Freshwater Atlas (375,178 wetland polygons, same lineage as the lakes of row 11).
Same split of watershed groups as row 11. Wetlands of 1 ha or more were sampled at random in four size classes, 600 per class in the test; all 2,400 were read.
A wetland is "captured" when more than 10% of its cells are in the map's wetland class (class 90, "herbaceous wetland").

| | Test | 95% interval | Development |
|---|---|---|---|
| **Recorded wetlands captured** (size classes weighted by their number in the record) | **2.7%** | 1.7–3.9 | 0.8% |
| Wetland is the most frequent class | 0.9% | 0.4–1.6 | 0.02% |

What the map shows in the recorded wetlands (weighted mean share of area): tree cover 62.4%, grassland 31.9%, shrubland 2.1%, water 1.4%, wetland 1.0%, moss and lichen 0.9%.

| Wetland size | Sampled | Captured |
|---|---|---|
| 1–5 ha | 600 | 14 (2.3%) |
| 5–20 ha | 600 | 24 (4.0%) |
| 20–100 ha | 600 | 15 (2.5%) |
| 100 ha and over | 600 | 7 (1.2%) |

- **The definitions differ, and this explains a large part of the low figure.** The record's wetland is the swamp and marsh symbol of a topographic map and includes treed and shrubby swamps. The map's class 90 is herbaceous wetland only; a treed wetland is "tree cover" by the map's own definition. We cannot say how much of the gap is definition and how much is omission.
- The 32% shown as grassland is not explained by the definition: grass-covered wetland should be class 90.
- Size does not matter here, unlike the lakes of rows 11 and 12. The same map found 88% of the lakes of 1 ha or more in the same region. The class asked for is simply not in the map.
- For a user: no wetland on a general land cover map does not mean no wetland on the ground.
- Not measured: the other direction (is a map wetland in the record?), wetlands under 1 ha, dedicated wetland maps. The record is an outline from older mapping; some wetlands have since dried or grown over.

## Row 14: cropland or grassland?

ESA WorldCover 2021 v200 (10 m), classes cropland and grassland, on the same declared parcels as row 10 (EuroCrops 2021, 1 ha or more; seven test files, 25,747 parcels, all read).
The map "calls" a parcel by the most frequent class among its cells.
Declared annual crop = arable crops including silage maize. Declared grassland = "pasture, meadow, grassland". Temporary forage on arable land, fallow, permanent crops and the rest were set aside by a rule fixed beforehand.

| Declared | Parcels | Map agrees | 95% interval | Map calls it instead | Development |
|---|---|---|---|---|---|
| Annual crop | 12,396 | 11,943 (**96.3%**) | 95.7–96.9 | grassland 368, tree cover 83 | 96.6% |
| Grassland | 11,171 | 9,559 (**85.6%**) | 83.9–87.2 | cropland 1,192, tree cover 385, wetland 35 | 86.5% |

- One declared grassland parcel in ten (10.7%) is called cropland.
- Grassland by file: Lower Saxony 96%, North Rhine-Westphalia 96%, Slovenia 92%, Estonia 84%, Lithuania 83%, Sweden 79%, Slovakia 78%. We cannot tell a difference in the map from a difference in what each country files under "grassland".
- Annual crops: potatoes, sugar beet, soybean, sunflower 100%; maize, winter wheat, rapeseed 98–99%; oats 93%, buckwheat 90%. Parcels under 2 ha 92.7%, 5 ha and over 98.7%.
- Set aside, where the map splits: fallow 600 parcels (grassland 258, cropland 330); lucerne 177 (88, 88); clover 273 (164, 108); legumes harvested green 335 (220, 113); temporary grass 72 (44, 27). Vineyards 96 (grassland 70).
- **"Grassland" means two things.** On the map it is grass that can be seen; in a declaration it is an administrative category. A meadow that was ploughed and reseeded, or just mown, looks like cropland in a one-year map. A mismatch is not always a map error, and it is not evidence of a wrong declaration.
- The first test run stopped at one parcel with an invalid outline before writing any output. The reader was changed to repair such outlines and the freeze was repeated; no test value had been seen, and the development output is identical before and after the change.
- The test parcels had been scored against a different map in row 10. We did not check whether WorldCover used farm declarations in training.

## Row 13: elevation under forest

Copernicus DEM GLO-30 (30 m, from TanDEM-X radar, 2011–2015) against the Quebec government's airborne lidar terrain model (bare earth, 1 m).
GLO-30 is a surface model: it includes trees and buildings. This row measures the error made when it is used as ground elevation, which is a common use.
The plots are the 30 m plots of row 5 (random points in lidar sheets; 15 sheets for development, 60 for the test), so each plot already has a lidar canopy height.
Error = map elevation − lidar ground elevation. Of 2,400 test plots, 2,211 were scored; the rest had lidar over less than 90% of the plot.

| | Plots | Mean error | 95% interval | Mean absolute error | Development |
|---|---|---|---|---|---|
| Wooded (lidar canopy 3 m or more), as frozen | 1,875 | **+4.4 m** | 3.4–5.2 | 5.1 m | +5.4 m |
| Wooded, without one misread plot | 1,874 | +4.7 m | 4.0–5.4 | 4.8 m | |
| Open (lidar canopy under 1 m) | 236 | **−0.3 m** | −0.6–0.0 | 1.1 m | −0.1 m |

**One misread plot.** At one plot whose longitude rounds to exactly −72.0, our code opened the neighbouring map tile and read 0 (error −547 m). This is a fault of our tile selection, not of the map. The frozen number stands; the second line leaves that plot out and was not pre-registered. The tables below leave it out.

| Lidar canopy height | Plots | Mean error | Plots where the map is more than 5 m high |
|---|---|---|---|
| 3–10 m | 555 | +1.0 m | 1% |
| 10–20 m | 1,081 | +5.2 m | 49% |
| 20 m and over | 238 | +10.9 m | 91% |

| Slope (wooded plots) | Plots | Mean error |
|---|---|---|
| under 5° | 1,026 | +3.9 m |
| 5–15° | 663 | +5.2 m |
| 15° and over | 185 | +7.1 m |

- The error follows the trees: correlation 0.82 with the plot's mean canopy height, +0.69 m per metre of mean canopy height. The map sits somewhat above half of the mean canopy height.
- On open ground the map is close: −0.3 m on average, about 1 m absolute error.
- Used as ground elevation, the map puts a step of 5–10 m at forest edges that is not in the terrain. Flow paths, flood extents and slopes computed from it inherit that step.
- **The vertical datums differ and were not reconciled.** The map is in EGM2008; the lidar model is in a Canadian datum, which we did not confirm from a document. Part of the −0.3 m on open ground is this difference. The wooded figure is safer read as "wooded minus open", about 5 m.
- **Dates differ.** Map 2011–2015, lidar 2016–2025. Forest cut or grown in between is mixed in. Means by lidar year range from +2.5 to +7.8 m, and year is tangled with region.

## Row 12: the same lakes on a 10 m map

ESA WorldCover 2021 v200 (10 m, Sentinel-1 and Sentinel-2), class "permanent water bodies", laid on the same 3,600 lakes as row 11 with the same rules.

**Lakes of 1 ha or more captured: 88.2% (95% interval 85.8–90.4).** The 30 m map of row 11: 74.0%. Development: 86.2%.

| Lake size | 10 m map captured | 30 m map captured | 10 m: mean share of lake area marked | 30 m |
|---|---|---|---|---|
| 0.1–0.5 ha | 145 / 600 (24.2%) | 2.7% | 10.9% | 1.2% |
| 0.5–1 ha | 371 / 600 (61.8%) | 27.9% | 33.8% | 10.7% |
| 1–5 ha | 501 / 600 (83.5%) | 63.6% | 54.7% | 28.1% |
| 5–20 ha | 583 / 600 (97.2%) | 94.1% | 80.0% | 60.6% |
| 20–100 ha | 596 / 600 (99.3%) | 98.8% | 89.6% | 77.3% |
| 100 ha and over | 599 / 600 (99.8%) | 99.5% | 95.1% | 89.3% |

Lake by lake, on the 3,579 lakes read in both maps:

| Lake size | Both | 30 m only | 10 m only | Neither |
|---|---|---|---|---|
| 0.1–0.5 ha | 14 | 2 | 131 | 451 |
| 0.5–1 ha | 160 | 7 | 209 | 222 |
| 1–5 ha | 380 | 1 | 120 | 98 |
| 5–20 ha | 558 | 5 | 23 | 12 |
| 20–100 ha | 591 | 1 | 4 | 3 |
| 100 ha and over | 584 | 0 | 2 | 1 |

- The break moves from about 5 ha to about 1 ha. Under 1 ha the 10 m map is still weak.
- Almost every lake the 30 m map finds, the 10 m map finds too (16 exceptions); the 10 m map finds 489 more.
- Three quarters of the smallest lakes are missed by both maps. Some of these may no longer be water; this data cannot tell.
- Water in the ring outside the shoreline: 1.7% (30 m map 0.9%). Part of the rise is other lakes and rivers in the ring that the finer map also sees.
- **Not a pure effect of cell size.** The two maps differ in satellite, in period (one year against 1984–2021) and in method.
- The test lakes had already been scored against the 30 m map in row 11. No rule was changed after that, but this is not a separate pre-registration for the 10 m map.

## Row 11: surface water

JRC Global Surface Water v1.4, water occurrence (30 m, Landsat 1984–2021), against the lakes of the British Columbia Freshwater Atlas (386,025 lakes; the provincial catalogue says they were derived from the TRIM I stream network and elevation model; TRIM is, to our knowledge, the province's 1:20,000 base mapping from aerial photographs, which we did not confirm from a document).
The 246 watershed groups were split at random: 49 for development, 197 for the test. Lakes of 0.1 ha or more were sampled at random in six size classes, 600 per class in the test.
A lake is "captured" when more than 10% of the map cells inside it had water in at least half of the observations (the same lenient rule as rows 1–3).

**Lakes of 1 ha or more captured: 74.0% (95% interval 70.5–77.3)**, size classes weighted by their number in the record. Development: 76.0%.

| Lake size | Lakes read | Captured | At least half the cells marked | Mean share of lake area marked | Lakes in the record (test area) |
|---|---|---|---|---|---|
| 0.1–0.5 ha | 598 | 16 (2.7%) | 1.2% | 1.2% | 130,778 |
| 0.5–1 ha | 598 | 167 (27.9%) | 6.9% | 10.7% | 33,354 |
| 1–5 ha | 599 | 381 (63.6%) | 23.2% | 28.1% | 40,313 |
| 5–20 ha | 598 | 563 (94.1%) | 76.8% | 60.6% | 13,133 |
| 20–100 ha | 599 | 592 (98.8%) | 94.3% | 77.3% | 4,890 |
| 100 ha and over | 587 | 584 (99.5%) | 98.3% | 89.3% | 1,308 |

- The break is at about 5 ha, some 200 map cells. Above it the map finds 94–99% of the lakes; under 1 ha it finds 3–28%.
- Of the lakes in the record, 73% are under 1 ha.
- A captured lake is still short on area: for 5–20 ha lakes the map marks 61% of the recorded area.
- Counting a cell that was ever water (occurrence above 0) raises the small classes only partly: 1–5 ha 85%, 0.5–1 ha 55%, 0.1–0.5 ha 14%.
- Little false water: in a ring 90–180 m outside the shoreline, 0.9% of cells are marked (interval 0.6–1.2), and part of that is other lakes and rivers inside the ring.
- **Dates differ.** The record is an outline from older base mapping and the map sums 1984–2021. A pond that dried or was filled since, or a shallow wetland drawn as a lake, counts as a miss here, and we cannot separate these from true misses.
- 21 lakes that cross a map tile edge were left out.

## Row 10: crop type

ESA WorldCereal 2021 v100 (10 m), maize map and winter cereals map (wheat, barley, rye), against the crops farmers declared for each parcel in 2021 (EU farm subsidy declarations, as collected in EuroCrops).
Development: Austria, Flanders, Latvia, the three places where the map's producers compared the map with 2021 declarations themselves. Test: Slovakia, Slovenia, Lithuania, Estonia, Sweden, North Rhine-Westphalia and Lower Saxony.
From each file 12,000 parcels were drawn at random; those of 1 ha or more were kept, up to 4,000 per file. All declared crops are in the sample, grassland included.
The map "calls" a parcel maize (or winter cereal) when at least half of the map cells inside it carry that crop.

| | Found (declared as the crop, map agrees) | 95% interval | False (declared as something else, map calls the crop) | 95% interval | Development |
|---|---|---|---|---|---|
| Maize | 2,253 / 2,421 (93.1%) | 91.4–94.3 | 78 / 23,326 (0.3%) | 0.2–0.4 | 93.2% / 0.4% |
| Winter cereals | 3,152 / 3,440 (91.6%) | 90.0–93.0 | 76 / 18,516 (0.4%) | 0.3–0.5 | 93.7% / 0.4% |

- Of the ten rows, this is the one where the map agrees best with the record.
- **The record is not fully independent of the map.** WorldCereal was trained in part on European parcel declarations. The seven test files are not in the producers' list of 2021 comparisons, but we could not check whether declarations from these countries, of 2021 or other years, were in the training data. If they were, these numbers are better than the map would do on unseen ground.
- Winter cereals by declared crop: winter wheat 94%, winter barley 89%, winter rye 82%. By parcel size: under 2 ha 86%, 2–5 ha 93%, 5 ha and over 94%.
- Of the 288 missed winter cereal parcels, 160 are parcels the map does not show as cropland at all.
- Maize is confused with other summer crops: sorghum and millet 8 of 20, soybean 10 of 121. Maize in the three northern countries rests on 104 parcels.
- Set aside by a rule fixed beforehand: spring cereals (7% called winter cereal), oats (8 of 567), triticale (237 of 267), spelt, and declarations that name no species. Lithuania declares cereals only as "winter cereals" or "summer cereals"; of its 1,040 "winter cereals" parcels the map calls 943 (91%) winter cereal.
- A parcel where map and declaration differ is counted here as a map error. It is not evidence of a wrong declaration.

## Row 9: how much of a harvest does the biomass map show?

Same map as row 8 (ESA CCI Biomass v7.0), same harvest records as row 6 (Quebec RATF sectors with GPS-surveyed boundaries; 2019-20 file for development, 2021-22 and 2022-23 files for the test).
For each sector the map is averaged over the cells whose centre lies inside it, in the year before the work started and in the year after it ended. Sectors with fewer than 4 cells are left out.
The control is the same sector over an equally long window just before the work, when no work is recorded.

| | Sectors | Map before → after (Mg/ha) | Mean relative change | 95% interval | Control window | Development |
|---|---|---|---|---|---|---|
| Clearcuts | 2,886 | 144 → 96 | −33.7% | −36.3 to −30.5 | −0.5% | −30.7% |
| Partial cuts | 289 | 167 → 149 | −10.9% | −12.1 to −8.9 | +1.0% | −12.3% |

| Map value fell by more than | Clearcut sectors | Control window |
|---|---|---|
| 20% | 79.1% | 1.5% |
| 50% | 16.1% | 0.04% |
| 80% | 0.5% | 0% |

- The map sees the direction: four clearcuts in five drop by more than 20%, which almost never happens without recorded work.
- It does not see the size. The year after a clearcut the map still shows 96 Mg/ha on average, two thirds of the value before.
- By sector size: under 5 ha −28%, 5–20 ha −33%, 20 ha and over −38%. Boundary mismatch alone does not explain it.
- We did not measure what was actually left standing. A clearcut here removes the merchantable trees; saplings, retained trees and uncut patches remain, so the true loss is less than 100% and we cannot say what fraction of it the map shows. In row 6 the Hansen loss map marked 86% of the clearcut area.
- The map's producers state that its change maps "may be affected by substantial biases" and are for research use. This row points the same way.
- Left out: 581 sectors with fewer than 4 map cells, 12 that cross a tile edge, 2 with a before value under 20 Mg/ha. One management unit holds 40% of the clearcuts.

## Row 8: above-ground biomass

The map is ESA CCI Biomass v7.0 (100 m, above-ground biomass in Mg/ha, one map per year, made from radar).
The record is the Quebec government's fifth forest inventory (PET5 file): 400 m² field plots in which every tree was measured, with the government's own per-plot biomass (oven-dry tonnes per hectare).
The map's definition is the woody parts of living trees (stem, bark, branches) without stump, roots or foliage; the plot value was built from the same components.
Each plot is compared with the map of its survey year (2015–2024), at the map cell that contains the plot centre.
Eight of 40 map-sheet blocks were used for development; the 32 others are the test.

| | Test (34,320 plots) | 95% interval | Development |
|---|---|---|---|
| Field mean | 110 Mg/ha | | 92 |
| Map mean | 182 Mg/ha | | 169 |
| Mean absolute error | 80.0 Mg/ha | 71.8–86.6 | 81.2 |
| Bias (map minus field) | +72.7 Mg/ha | 62.7–80.8 | +77.3 |
| Error of one constant (the field mean) at every plot | 34.4 Mg/ha | | 31.6 |

| Field biomass (Mg/ha) | Plots | Mean absolute error | Bias |
|---|---|---|---|
| under 50 | 2,791 | 116.0 | +115.4 |
| 50–100 | 11,685 | 97.8 | +96.4 |
| 100–150 | 14,089 | 71.2 | +66.6 |
| 150 and over | 5,755 | 48.3 | +19.0 |

- Plot-to-cell correlation is 0.25. Means of map-sheet blocks (27 blocks with 30 plots or more) correlate at 0.72, but still differ by 62.7 Mg/ha on average.
- Using the mean of the 3 × 3 cells gives 75.7; adding foliage and stump to the plot value gives 71.6. Neither explains the gap.
- By year the bias ranges from +51 (2019) to +97 (2015).
- **What the map's own guide says.** The v7.0 user guide warns that small inventory plots (10–20 m across) limit what can be said about local error and overall bias of a 100 m map, and that such comparisons falsely make the map look as if it overestimates low values and underestimates high ones. The table by field biomass above is therefore partly that artefact; we could not separate how much. The difference of the overall means (110 against 182) is not conditioned on the field value and does not come from that effect. The plots sit only in stands 7 m or taller, which pushes the field value up relative to the cell, not down.
- The producers' validation report describes "minor over-predictions" in the lower range for boreal forests and saturation near 110 Mg/ha; it gives no figure for Quebec. The guide advises users to evaluate the map in their own area with local field data, which is what this row does.
- Independence of the record: the algorithm document lists Canada's National Forest Inventory averages for 12 ecozones among its calibration data. It does not mention the Quebec provincial plots.
- One version, one region (southern Quebec, boreal and mixed forest), stock at one date. Carbon credits are about change, which this row does not measure.

## Row 7: the 2020 forest baseline map

The EU Deforestation Regulation asks whether land was forest at the end of 2020. The JRC Global Forest Cover 2020 map (V4, 10 m) is a public map of that date.
The record is the LUCAS field survey (Copernicus module): polygons of homogeneous land cover measured by surveyors on the ground. Only polygons of 2,500 m² or more are used.
Field forest is LUCAS class C (woodland). The map calls a plot forest when at least half of its cells are forest. The 2018 survey was used for development, the 2022 survey for the test (8,000 random plots, 27 countries).
This row has two numbers, so it is not in the table above.

| | Plots | Map says forest | 95% interval |
|---|---|---|---|
| Forest found (field: forest) | 3,157 | 2,977 (94.3%) | 89.0–97.6% |
| False forest (field: not forest) | 4,843 | 109 (2.3%) | 1.5–3.5% |

| Field forest | Plots | Map says forest | | Field non-forest | Plots | Map says forest |
|---|---|---|---|---|---|---|
| Broadleaved | 1,364 | 91.0% | | Shrubland | 315 | 67 (21%) |
| Coniferous | 974 | 95.7% | | Grassland | 1,458 | 32 (2.2%) |
| Mixed | 819 | 98.2% | | Orchards, olive groves, vineyards | 204 | 5 (2.5%) |
| Trees under 5 m | 107 | 61.7% | | Cropland | 2,585 | 1 |
| Not used for forestry | 278 | 71.2% | | Bare land | 244 | 3 |

- Development (2018 survey): 92.5% and 1.9%.
- Seven Mediterranean countries together: 480/598 (80%) of forest plots found; the other countries 2,497/2,559 (98%). Computed after scoring.
- Of the 180 missed forest plots, 100 have no forest cell at all in the map.
- The map separates forest from cropland well. Its errors sit between forest and shrubland: low or non-forestry woodland is often left out, and a fifth of shrubland plots are called forest.
- The definitions differ. LUCAS class C is tree cover. The regulation's forest needs 0.5 ha, 5 m height, 10% canopy and excludes agricultural use. Some "trees under 5 m" and "not used for forestry" plots that the map leaves out may be right under the regulation's definition.
- The height and land-use breakdowns use the 16 countries for which the 2022 attribute file has point attributes (5,298 of the 8,000 plots).
- Independence of the record: the two documents describing the map (Bourgoin et al. 2026, ESSD 18:1331, for version 2; JRC report JRC146622 for version 3) do not mention LUCAS, either as an input or in the accuracy assessment, which used photo-interpretation of a different sample. The version 4 report was not available when we checked, and we did not check whether ESA WorldCover, one of the map's inputs, used LUCAS.
- This is the EU, on homogeneous plots. It says nothing about tropical commodity regions, forest edges or small woods.

## Row 6: does the forest loss map see partial cuts?

The record is the Quebec government's yearly file of work done on public forest (RATF): boundary, treatment code, start and end dates for each sector.
Only sectors whose boundaries were all surveyed by GPS are used.
A sector is captured when the map dates loss on more than 10% of its area between the start year of the work and the year after its end.
Partial cuts are progressive (shelterwood) cuts, commercial thinning and selection cuts, grouped by treatment code prefix. Clearcuts are the reference.

| Partial cut type | Sectors | Captured |
|---|---|---|
| Irregular shelterwood (CPI) | 160 | 136 (85%) |
| Commercial thinning (EC) | 135 | 67 (50%) |
| Regular shelterwood (CPR) | 21 | 20 (95%) |

- Partial cuts minus clearcuts: −27.0 points (interval −39.5 to −12.2).
- In partial cuts the map marks 34% of the recorded area; in clearcuts 86%.
- The same rule applied to an equally long window just before the work flags 4.7% (partial) and 7.8% (clearcut) of sectors.
- None of the 96 missed partial cuts was dated as loss in a later year: they were missed, not late.
- The development year (2019-20 file) gave 93.7% for partial cuts. Before freezing we noted that thinning makes up 42% of the test partial cuts against 20% in development. That does not explain all of it: within each type capture is lower too, and lower for work that ended more recently (78%, 68%, 60% for 2021, 2022, 2023). We do not know why. This breakdown was computed after scoring.
- Capture needs only 10% of the area. Skid trails and landings alone can pass it. This is not a measure of how much wood was removed.
- A map with no loss marked is not evidence that no logging took place.

## Row 5: tree height

Row 5 is in metres, so it has its own table.
The record is the Quebec government's airborne lidar canopy height model (1 m).
60 map sheets were drawn at random, with 40 random 30 m squares in each (2,400 plots).
Plot height is the 95th percentile of the 1 m heights in the square; for the 30 m map it is the class height at the centre.
A plot is scored when the map's year is within 2 years of the lidar year.
The headline is the mean absolute error on wooded plots (lidar height 3 m or more).

| Row | Public map | Wooded plots | Mean absolute error | 95% interval | Bias (map − lidar) | Within 5 m |
|---|---|---|---|---|---|---|
| 5a | Meta / WRI global canopy height (about 1 m) | 591 | **5.7 m** | 5.0–6.3 | −5.5 m | 48% |
| 5b | GLAD global land cover 2020, tree height classes (30 m) | 1,139 | **5.0 m** | 4.6–5.5 | −4.2 m | 59% |

| Lidar height | Meta plots | Meta error / bias | Map says under 3 m | GLAD plots | GLAD error / bias | Map says under 3 m |
|---|---|---|---|---|---|---|
| 3–10 m | 138 | 4.2 / −4.1 m | 54% | 325 | 4.5 / −3.5 m | 55% |
| 10–20 m | 358 | 6.1 / −6.0 m | 6% | 648 | 4.9 / −4.1 m | 10% |
| 20 m or more | 95 | 6.1 / −6.1 m | 0% | 166 | 6.4 / −6.4 m | 7% |

- Both maps read trees about 5 m too low. On the 457 plots scored for both, the difference between them is 0.4 m (interval −0.5 to 1.3).
- On plots without trees, the maps rarely show trees: 3 of 118 (Meta) and 6 of 139 (GLAD).
- "95th percentile" is our choice. Compared on the mean height of the square instead, the Meta map's error is 3.0 m (bias −2.8 m, correlation 0.87): it flattens the tree tops more than it misplaces them.
- The Meta map is built from images taken between 2009 and 2020, so only a third of the usable plots were within 2 years of the lidar. Plots outside that window: 6.1 m (Meta, 1,299 plots), 4.6 m (GLAD, 725 plots).
- Development sheets (15 sheets) gave 5.9 m and 5.4 m.
- One Meta tile failed to read (connection reset) and was read again; its 17 plots were all outside the 2-year window, so the headline did not change.

## Capture by fire size

| Size | MODIS (row 1b, four years) | GABAM 2021 | Canada 2023 |
|---|---|---|---|
| 10–100 ha | 8/379 (2%) | 45/105 (43%) | 6/123 (5%) |
| 100–1,000 ha | 102/228 (45%) | 45/66 (68%) | 36/79 (46%) |
| 1,000 ha or more | 155/160 (97%) | 49/50 (98%) | 62/66 (94%) |

## Row 4 by class and by plot size

| Class | Field plots | WorldCover recall / precision | Impact Observatory recall / precision |
|---|---|---|---|
| Cropland | 2,874 | 80% / 75% | 90% / 54% |
| Tree cover | 2,747 | 88% / 68% | 77% / 76% |
| Low vegetation (grass, shrub) | 2,991 | 67% / 65% | 28% / 57% |
| Built / artificial | 1,018 | 18% / 81% | 37% / 45% |
| Bare | 296 | 1% / 11% | 1% / 14% |

Recall: of plots the survey puts in the class, the share the map puts there. Precision: of plots the map puts in the class, the share the survey puts there.

The row 4 headline is not a map-wide area accuracy, and it is low for a reason found after scoring.
The 2022 survey file contains many plots smaller than a 10 m pixel (37% are under 500 m²; artificial plots have a median area of 12 m²).
The 2018 file used for development had a quality flag that removed most of these (development result: 80.7% and 68.7%); the 2022 file has no such flag.
Agreement by plot size, computed after scoring (not pre-registered):

| Plot area | Plots | WorldCover 2021 | Impact Observatory 2022 |
|---|---|---|---|
| under 100 m² | 2,216 | 34% | 32% |
| 100–500 m² | 1,459 | 66% | 49% |
| 500–2,500 m² | 2,714 | 79% | 63% |
| 2,500 m² or more | 3,611 | 85% | 78% |

A minimum plot size should have been part of the frozen rules. It was not, so the frozen headline stands as scored.

## The other direction: what the map marks outside the record

| Row | What was measured | Value |
|---|---|---|
| 1b | Share of MODIS-burned area in British Columbia more than 500 m from any recorded perimeter | 9.5% over four years (3–28% by year) |
| 2 | Same, for the 30 m maps | 1.5% (2021), 1.4% (2023) |
| 3 | Flood outlines that the map also marked as flood water on the same calendar days one year earlier | 9 of 21 (43%, interval 0–71%) |

The row 3 value is not a false-alarm rate. The flood record is not a census, so we do not know whether those places
were under water a year earlier. It does mean that a flood flag on this map is not, on its own, evidence of a recorded flood event.

## What the rows show

1. Large events are found and small ones are missed. All three burned-area maps capture 94–98% of fires of 1,000 ha or more and 2–43% of fires under 100 ha.
2. Finer resolution did not by itself find smaller fires. One of the two 30 m maps captured about the same share as the 500 m MODIS map.
3. The 30 m burned-area maps mark less area. Their marked area is under half of the recorded area (MODIS: 73–85%), and they mark very little outside the record.
4. The copy you read matters. Three missing months in one catalogue moved the 2024 capture from 61% to 27%.
5. The flood map marked 90% of large recorded floods, but the flag also appears outside recorded events.
6. Development-year and test-year numbers differed a lot (MODIS 39% vs 56%; flood 59% vs 90%; land cover 81% vs 69%). Reporting the development numbers would have been wrong.
7. A map cannot get right what is smaller than its pixel. Fire capture collapses under 100 ha, land cover agreement under 500 m². A score needs to be stated together with the size of the things it was scored on.
8. Our own procedure had two gaps of the same kind: a distribution copy with missing months (row 1) and a survey file whose make-up changed between years (row 4). Both could have been seen before freezing.
9. Both public tree height maps read about 5 m low in Quebec forests. Anything computed from height inherits that. We did not measure carbon.
10. The forest loss map sees clearcuts (97%) far better than partial cuts (70%) and thinning (50%).
11. The forest map separates forest from cropland and goes wrong between forest and shrubland (row 7). Grassland and shrubland were also the weak classes in row 4.
12. In southern Quebec the public biomass map reads about 1.7 times the field value on average (row 8), while both public height maps read low (row 5). A rough check of carbon stock against a public map can lean the wrong way.
13. The biomass map sees the direction of a harvest but not its size (row 9). Together with row 8: stock read from this map is too high and loss read from it is too small.

14. What a public map is good for depends on the question. "Is this field maize?" is answered right nine times in ten (row 10). "How many tonnes, and how much was lost?" is answered badly (rows 8 and 9). The maps see kind better than amount.

15. The size below which a map stops seeing things can be measured. For the 30 m water map it is about 5 ha (row 11). Fires (row 1) and partial cuts (row 6) showed the same shape.

16. A finer map lowers the size threshold but does not remove it: on the same lakes the 10 m map finds 84% of 1–5 ha lakes (30 m: 64%) and 24% of 0.1–0.5 ha lakes (row 12).

17. The public radar elevation model sees the middle of the trees, not the ground: 4–5 m high on average in forest, 11 m in forest over 20 m tall, and within 0.3 m on open ground (row 13).

18. Grassland is the weak class whatever the record: against field survey points (row 4) and against farmers' declarations (row 14) the map does worse on grassland (86%) than on crops (96%). Forage grown on arable land and fallow cannot be told apart in a one-year map.

19. A class that the map does not carry is missed at every size: recorded wetlands are 2.7% captured by the wetland class of a general land cover map (row 15), while the same map finds 88% of lakes in the same region (row 12).

20. Maps get the two ends right and go wrong in the middle class: conifer and broadleaved are swapped 1% of the time, but "mixed" is overused and three-class agreement is 64% (row 16). Row 14 has the same shape: crops and grassland are told apart, forage on arable land and fallow are not.

## Limits

- Few regions: British Columbia for fire, English floodplains for flood, the European Union for land cover, forest and crops, southern and central Quebec for tree height, logging and biomass. Do not carry the numbers elsewhere.
- Row 4: the sample is not area-weighted; the seven-class legend merges classes that the maps define differently (bare, wetland, shrub); WorldCover 2021 is one year older than the survey; we did not check whether either map used LUCAS data in training.
- The records are not perfect either. GPS fire perimeters are outer boundaries that include unburned islands. Flood outlines are peak extents and are not a census.
- The 10% capture rule is lenient. It asks "was it found", not "was the area right".
- Row 3 is small: 59 outlines from 12 events, 31 of them from January 2024. Intervals are drawn by event.
- Rows 2a and 2b are different products, so the two years are not pooled.
- Rows 2 and 3 reuse the row 1 rules; they were not chosen separately. The row 4 rules were set before the 2022 survey was laid on any map. The row 5 rules were set before any map was read at a test plot; the lidar at the test plots had been read first, to compare its make-up with the development sheets.
- Row 16: southern Quebec, stands 7 m or taller; one 100 m cell against a stand class; definitions of mixed not reconciled.
- Row 15: British Columbia only; definitions of wetland differ between record and map (see the row); one general land cover map; map read by range request, so no file hashes.
- Row 14: parcels of 1 ha or more in seven European regions; the call is the most frequent class, which hides mixing at parcel edges; map read by range request, so no file hashes.
- Row 13: boreal and mixed forest in southern and central Quebec; a surface model used as ground, not a map that claims to be bare earth, and no tree-removed derivative was tested; datums not reconciled; dates differ; both layers read by range request, so no file hashes; open plots include points on lakes.
- Row 12: as row 11; the map was read by range request from the public bucket, so there are no file hashes for it.
- Row 11: British Columbia only, with winter ice and mountain shadow; one 30 m map, no 10 m water map tested; permanent water only; record and map differ in date (see the row); we confirmed the record's lineage from one line of the provincial catalogue and did not re-read the map's paper for its inputs.
- Row 10: the record is not fully independent of the map (see the row); parcels of 1 ha or more in seven European regions; rice and small Asian fields were not tested; declarations have errors of their own and carry one crop per parcel; scored per parcel, not by area.
- Row 9: the biomass left after harvest was not measured; mechanised harvest on Quebec public forest; one map version; differences of yearly maps, not the producers' change product.
- Row 8: 400 m² plots against 1 ha cells; plots only in stands 7 m or taller; plot biomass comes from species equations applied to measured trees; the map's uncertainty layer was not used; one version only.
- Row 7: EU only, homogeneous plots of 2,500 m² or more, so the numbers are higher than for the map as a whole; survey two years after the map date, so real clearing is mixed into the misses; class C is not the regulation's forest definition; the 2022 attribute file lacks 11 countries, found before freezing (the row 4 sample has the same gap; its scoring used the polygon class, so its numbers are unaffected).
- Row 6: mechanised partial cuts on Quebec public forest, not tropical selective logging; development and test share the same management units (the split is by year); a quarter of the partial cuts are in one management unit, hence the wide interval; treatment types were grouped by code prefix and not checked against the provincial manual; loss outside the records was not measured.
- Row 5: boreal and mixed forest with a median height of 12 m; lidar has its own error; logging, fire and growth within the 2-year window are mixed into the error; the class-to-height table for the GLAD map was read from its legend file; we did not check whether the Meta model used Quebec lidar in training. In row 3 the summary code was corrected after the development run (three changes, listed in `results/row3_flood/NOTES.md`); the capture rule was not changed.
- Scoring reads the map at the centre of 100 m grid cells.
- The 30 m maps and the flood map have no usable "not observed" class in the scoring, so misses from cloud cannot be separated (in row 3, no outline was cloud-covered throughout).

## Contents

- `code/fire/` – mosaic builders (`mcd64.py`, `mcd64_fill.py`, `gabam.py`), `score_fire.py`, `summarise.py`, settings.
- `code/flood/` – `score_flood.py`, `summarise_flood.py`, settings.
- `code/forest_type/` – `clip_map.py` (cuts the Quebec window out of the global file on Zenodo), `score_type.py`, settings. The plots come from `code/biomass/prep_plots.py`.
- `code/wetland/` – `frame_wet.py` (sample by size class, row 11 split), `fetch_wetlands.py`, `score_wet.py` (land cover classes inside each wetland), `summarise_wet.py`, settings.
- `code/crop_grass/` – `sample_wc.py` (land cover classes inside the row 10 parcels), `summarise_cg.py`, settings. The parcels come from `code/croptype/prep_parcels.py`.
- `code/elevation/` – `sample_dem.py` (lidar ground and map elevation at the row 5 plots), `summarise_dem.py`, settings. The plots come from `code/height/prep_plots.py`.
- `code/water10m/` – `score_water10.py` (10 m map inside the row 11 lakes), `compare.py` (pairs the two maps lake by lake), settings. Sample and summary code are those of `code/water/`.
- `code/water/` – `frame.py` (split of watershed groups, sample by size class), `fetch_lakes.py` (lake outlines from the provincial web service), `score_water.py` (map inside each lake and in a ring around it), `summarise_water.py`, settings.
- `code/croptype/` – `prep_parcels.py` (fixed random sample of declared parcels, crop classes from the HCAT3 code), `sample_map.py` (reads both maps inside each parcel), `summarise_crop.py`, settings.
- `code/biomass_change/` – `score_change.py` (map mean inside each harvest sector, before and after), `summarise_change.py`, settings. The sectors come from `code/loss/frame.py`.
- `code/biomass/` – `prep_plots.py` (per-plot biomass from the inventory file, development/test blocks), `sample_agb.py`, `summarise_agb.py`, settings.
- `code/forest2020/` – `prep_plots.py` (fixed random sample of survey polygons), `sample_gfc.py` (reads the map inside each polygon), `summarise_gfc.py`, settings.
- `code/loss/` – `frame.py` (harvest units from the yearly files), `score_loss.py`, `summarise_loss.py`, settings.
- `code/height/` – `prep_plots.py` (sheets and plots), `sample_height.py` (reads lidar and both maps), `file_years.py`, `summarise_height.py`, settings.
- `code/landcover/` – `prep_points.py` (fixed random sample), `sample_lc.py` (reads both maps), `summarise_lc.py`, settings with the legend mapping.
- `results/` – summary JSON and one row per fire or flood outline for every row of the scorecard. See `results/README.md`.
- `freeze/` – hashes of the frozen code, settings and input files.

The raw inputs are not included. They can be downloaded from the sources below.

## Data sources

- MODIS MCD64A1 v061: NASA LP DAAC; read through Microsoft Planetary Computer.
- GABAM 2021: Zenodo, doi:10.5281/zenodo.13684005 (CC BY 4.0). Long et al. 2019, Remote Sensing 11:489; Wei et al. 2021, Earth's Future 9:e2020EF001960.
- Canada 2023 burned area: Zenodo, doi:10.5281/zenodo.14630580 (CC BY 4.0). Zhang et al. 2025, Remote Sensing Letters 16(8):902–916.
- GABAM 2012 and 2013 (development only): Zenodo, doi:10.5281/zenodo.25370239 (CC BY 4.0).
- NOAA VIIRS Flood Mapping, 5-day global composites: NOAA JPSS open data on AWS.
- Hansen Global Forest Change v1.12 (loss year).
- British Columbia historical fire perimeters: Province of British Columbia, Open Government Licence – British Columbia.
- Recorded Flood Outlines: Environment Agency, Open Government Licence v3.0.
- ESA WorldCover 2020 v100 and 2021 v200 (CC BY 4.0), read from the ESA WorldCover bucket on AWS.
- Impact Observatory / Esri 10 m annual land use land cover (CC BY 4.0), read from AWS open data.
- Meta / WRI global canopy height maps (Tolan et al. 2024), read from the Data for Good bucket on AWS.
- GLAD global land cover and land use 2020 v2 (Potapov et al. 2022), University of Maryland.
- Hansen Global Forest Change v1.12 (Hansen et al. 2013), University of Maryland.
- Copernicus DEM GLO-30: European Space Agency / Airbus, free licence; read from the Copernicus DEM bucket on AWS. Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- Lidar-derived terrain model (MNT): Government of Quebec, forest open data.
- Copernicus Global Land Service Land Cover 100 m, collection 3, epoch 2019: Zenodo, doi:10.5281/zenodo.3939050 (CC BY 4.0). Buchhorn et al. 2020.
- JRC Global Surface Water v1.4 (occurrence 1984–2021): European Commission, Joint Research Centre. Pekel et al. 2016, Nature 540:418–422.
- Freshwater Atlas lakes and wetlands: Province of British Columbia, Open Government Licence – British Columbia.
- ESA WorldCereal 2021 products v100: Zenodo, doi:10.5281/zenodo.7875105 (CC BY 4.0). Van Tricht et al. 2023, Earth System Science Data 15:5491–5515.
- EuroCrops 2021 country files: Zenodo, doi:10.5281/zenodo.14094196 (CC BY-SA 4.0). Schneider et al. 2023, Scientific Data.
- ESA CCI Biomass v7.0 (Santoro and Cartus 2026), ESA Climate Change Initiative, free and open access; tiles from the CEDA Archive.
- Quebec fifth forest inventory temporary sample plots (PET5): Ministère des Ressources naturelles et des Forêts du Québec, forest open data.
- JRC Global Forest Cover 2020 V4: European Commission, Joint Research Centre (CC BY 4.0). Bourgoin et al. 2026, Earth System Science Data 18:1331–1365.
- RATF (Rapport d'activité technique et financier) 2019-20, 2021-22, 2022-23: Ministère des Ressources naturelles et des Forêts du Québec (CC BY 4.0).
- Lidar-derived canopy height model (MHC) and acquisition index: Government of Quebec, forest open data.
- LUCAS Copernicus 2018 and 2022: European Commission, Joint Research Centre (CC BY 4.0). d'Andrimont et al., Earth System Science Data.

## How this was made

- Published by Terravo. The work was done in a private repository; this repository holds the public copy of the code and results.
- The code was written and the scoring was run with an AI coding assistant (Claude Code), under the direction of Terravo's founder. The numbers come from the code and files in this repository and can be re-run from the public sources above.
- Freeze before scoring. In the private repository the freeze commit of each row precedes the commit of its test result (times in UTC):

| Row | Freeze commit | Test result commit |
|---|---|---|
| 1 | `79710ba`, 2026-12-21 17:49 | `f5605a2`, 2026-12-21 18:56 |
| 2 | `e9d1456`, 2026-12-21 21:26 | `fe2c8fa`, 2026-12-21 21:31 |
| 3 | `609f40e`, 2026-12-21 22:57 | `477d2c5`, 2026-12-21 23:02 |
| 4 | `4359dc6`, 2026-12-22 00:49 | `409c647`, 2026-12-22 00:54 |
| 5 | `eeec9a9`, 2026-12-22 01:31 | `cc31b03`, 2026-12-22 01:37 |
| 6 | `78282a3`, 2026-12-22 02:48 | `ffa671d`, 2026-12-22 02:49 |
| 7 | `19ac88f`, 2026-12-22 11:31 | `50a3765`, 2026-12-22 11:37 |
| 8 | `09e1aa7`, 2026-12-22 13:49 | `a005317`, 2026-12-22 13:51 |
| 9 | `0044f27`, 2026-12-22 15:09 | `4c3cc14`, 2026-12-22 15:11 |
| 10 | `46763f5`, 2026-12-22 16:21 | `dd05cef`, 2026-12-22 16:23 |
| 11 | `ac69d42`, 2026-12-22 19:27 | `89e1e75`, 2026-12-22 19:29 |
| 12 | `ef95b77`, 2026-12-23 04:29 | `ff4501f`, 2026-12-23 04:38 |
| 13 | `26d7bed`, 2026-12-23 06:56; input table hash added in `8a2e445`, 2026-12-23 06:56 | `20a8ab9`, 2026-12-23 07:01 |
| 14 | `e14bab4`, 2026-12-23 07:24; repeated after the reader fix in `4e3417c`, 2026-12-23 07:33 | `2e3f78a`, 2026-12-23 07:53 |
| 15 | `36d4b15`, 2026-12-23 10:02 | `e4c0e3e`, 2026-12-23 10:08 |
| 16 | `8a756ee`, 2026-12-23 15:20 | `0f8b614`, 2026-12-23 15:21 |

  These hashes cannot be checked from outside. What can be checked is that the frozen file hashes in `freeze/` match the files in `code/`.

## Licence

- Code (`code/`): MIT, see `LICENSE`.
- Text and result tables (this README, `results/`, `freeze/`): CC BY 4.0, see `LICENSE-CC-BY-4.0.md`.
- The result tables contain identifiers and attributes from the British Columbia fire perimeter data, the British Columbia Freshwater Atlas and the Environment Agency Recorded Flood Outlines, used under their open government licences (see Data sources).
- `results/row10_croptype/test_sampled.csv` and `results/row14_crop_grass/test_sampled.csv` are derived from EuroCrops (declared crop, area and a point per sampled parcel) and are shared under CC BY-SA 4.0, the licence of that dataset.
