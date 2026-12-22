# Public satellite map scorecard

Three public satellite maps, each scored once against government records that were made without satellites.
The scoring rules were fixed and committed before the test data was scored.

This is a research note. It is not a product claim, and the numbers describe three maps in two regions only.

## Method

1. Pick a public map and a government record of the same thing (burned area, flooded area).
2. Use only records that were not derived from satellite images (GPS-tracked fire perimeters; flood outlines from aerial photos and ground survey).
3. Write the scoring code on earlier years ("development years"), then freeze code and settings (file hashes are in `freeze/`).
4. Score the test years once. No pass/fail threshold was set.

"Captured" means the same thing in every row: the map marks more than 10% of the recorded area.
This measures whether the map found the event. How much of the area it marked is reported separately.

## Scorecard

| Row | Public map | Government record | Test years | Records | Captured | 95% interval |
|---|---|---|---|---|---|---|
| 1 | MODIS burned area MCD64A1 v061 (500 m), as listed on Planetary Computer | British Columbia fire perimeters, GPS-tracked, 100 ha or more | 2021–2024 | 388 | 219 (56.4%) | 52.6–60.3% |
| 1b | Same map, with three missing months added from the NASA original | same | same | 388 | 257 (66.2%) | 62.1–70.1% |
| 2a | GABAM annual burned area (30 m, Landsat) | same | 2021 | 116 | 94 (81.0%) | 75.0–87.1% |
| 2b | Canada 2023 burned area (30 m, Landsat + Sentinel-2) | same | 2023 | 145 | 98 (67.6%) | 60.7–74.5% |
| 3 | NOAA VIIRS flood map, 5-day composite (375 m) | England Recorded Flood Outlines, non-satellite sources, 100 ha or more | 2019, 2020, 2023, 2024 | 59 | 53 (89.8%) | 80.0–95.0% |

**Row 1 and row 1b.** The frozen result is 56.4%. After scoring, we found that the Planetary Computer catalogue
did not list MCD64A1 for September 2023, July 2024 and November 2024. July is the peak fire month in British Columbia.
Row 1b adds those months from the NASA LP DAAC files and scores again with the same code. It was not pre-registered,
so both numbers are shown. The low figure in row 1 reflects a gap in one distribution copy, not the MODIS product itself.

For reference, on the same 388 fires the Hansen Global Forest Change loss-year map marks 367 (94.6%).
That map shows tree cover loss of any cause, including logging, so it is not a like-for-like burned-area map.

## Capture by fire size

| Size | MODIS (row 1b, four years) | GABAM 2021 | Canada 2023 |
|---|---|---|---|
| 10–100 ha | 8/379 (2%) | 45/105 (43%) | 6/123 (5%) |
| 100–1,000 ha | 102/228 (45%) | 45/66 (68%) | 36/79 (46%) |
| 1,000 ha or more | 155/160 (97%) | 49/50 (98%) | 62/66 (94%) |

## The other direction: what the map marks outside the record

| Row | What was measured | Value |
|---|---|---|
| 1b | Share of MODIS-burned area in British Columbia more than 500 m from any recorded perimeter | 9.5% over four years (3–28% by year) |
| 2 | Same, for the 30 m maps | 1.5% (2021), 1.4% (2023) |
| 3 | Flood outlines that the map also marked as flood water on the same calendar days one year earlier | 9 of 21 (43%, interval 0–71%) |

The row 3 value is not a false-alarm rate. The flood record is not a census, so we do not know whether those places
were under water a year earlier. It does mean that a flood flag on this map is not, on its own, evidence of a recorded flood event.

## What the three rows show

1. Large events are found and small ones are missed. All three burned-area maps capture 94–98% of fires of 1,000 ha or more and 2–43% of fires under 100 ha.
2. Finer resolution did not by itself find smaller fires. One of the two 30 m maps captured about the same share as the 500 m MODIS map.
3. The 30 m burned-area maps mark less area. Their marked area is under half of the recorded area (MODIS: 73–85%), and they mark very little outside the record.
4. The copy you read matters. Three missing months in one catalogue moved the 2024 capture from 61% to 27%.
5. The flood map marked 90% of large recorded floods, but the flag also appears outside recorded events.
6. Development-year and test-year numbers differed a lot (MODIS 39% vs 56%; flood 59% vs 90%). Reporting the development numbers would have been wrong.

## Limits

- Two regions: British Columbia for fire, English floodplains for flood. Do not carry the numbers elsewhere.
- The records are not perfect either. GPS fire perimeters are outer boundaries that include unburned islands. Flood outlines are peak extents and are not a census.
- The 10% capture rule is lenient. It asks "was it found", not "was the area right".
- Row 3 is small: 59 outlines from 12 events, 31 of them from January 2024. Intervals are drawn by event.
- Rows 2a and 2b are different products, so the two years are not pooled.
- Rows 2 and 3 reuse the row 1 rules; they were not chosen separately. In row 3 the summary code was corrected after the development run (three changes, listed in `results/row3_flood/NOTES.md`); the capture rule was not changed.
- Scoring reads the map at the centre of 100 m grid cells.
- The 30 m maps and the flood map have no usable "not observed" class in the scoring, so misses from cloud cannot be separated (in row 3, no outline was cloud-covered throughout).

## Contents

- `code/fire/` – mosaic builders (`mcd64.py`, `mcd64_fill.py`, `gabam.py`), `score_fire.py`, `summarise.py`, settings.
- `code/flood/` – `score_flood.py`, `summarise_flood.py`, settings.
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

## How this was made

- Published by Terravo. The work was done in a private repository; this repository holds the public copy of the code and results.
- The code was written and the scoring was run with an AI coding assistant (Claude Code), under the direction of Terravo's founder. The numbers come from the code and files in this repository and can be re-run from the public sources above.
- Freeze before scoring. In the private repository the freeze commit of each row precedes the commit of its test result (times in UTC):

| Row | Freeze commit | Test result commit |
|---|---|---|
| 1 | `79710ba`, 2026-12-21 17:49 | `f5605a2`, 2026-12-21 18:56 |
| 2 | `e9d1456`, 2026-12-21 21:26 | `fe2c8fa`, 2026-12-21 21:31 |
| 3 | `609f40e`, 2026-12-21 22:57 | `477d2c5`, 2026-12-21 23:02 |

  These hashes cannot be checked from outside. What can be checked is that the frozen file hashes in `freeze/` match the files in `code/`.

## Licence

- Code (`code/`): MIT, see `LICENSE`.
- Text and result tables (this README, `results/`, `freeze/`): CC BY 4.0, see `LICENSE-CC-BY-4.0.md`.
- The result tables contain identifiers and attributes from the British Columbia fire perimeter data and the Environment Agency Recorded Flood Outlines, used under their open government licences (see Data sources).
