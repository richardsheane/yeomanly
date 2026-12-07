# Code

A copy of the analysis scripts (in the Supperton repository they live in `tools/town-catchments/`). Every assumption is in `settings.yaml`, and each run writes the settings it used next to its results.

You need Python 3.11 or later and about 1 GB of disk.

```
pip install -r requirements.txt pyarrow rapidfuzz
python -I fetch.py            # about 600 MB of open data into raw/
python -I towns.py prepare    # tidy into cache/, then match shops to the rates list
python -I towns.py run        # national runs and page data: version A in the paper
python -I towns.py validate   # the council survey checks
# Overture side run: versions B and C
python3 -I overture/get_overture.py cache/overture/places_ew.parquet   # set AWS_CA_BUNDLE behind a proxy
python3 -I overture/ov_indep.py cache/overture/places_ew.parquet settings.yaml cache/overture
python3 -I overture/match.py . cache/overture cache/overture
python3 -I overture/check_websites.py ...     # loads each shop's website (needs open internet; about 6 minutes)
python3 -I overture/filter_websites.py ...    # sorts the verdicts into cache/overture_web and cache/overture_live
python3 -I overture/side.py .
python3 -I overture/report.py . results/towns_5mi/towns.csv results/full/side_overture cache/overture results/overture_t76
python3 -I overture/patch.py . results/full/side_overture <out dir>                       # five-mile view
python3 -I overture/patch.py . results/full/side_overture <out dir> cache/overture_live  # strict website variant
# Version D (after the review): clean the Overture-only shops by rule in every town, then rerun
python3 -I overture/rules_clean.py . cache/overture_web cache/overture_rules <websites_status.csv> <rules out.csv>
python3 -I overture/side.py . cache/overture_rules side_rules          # about 2 minutes
python3 -I overture/patch.py . results/full/side_rules <out dir> cache/overture_rules
```

`rules_clean.py` needs the website check's per-shop results (`check_websites.py` writes them). Its output lists every Overture-only entry with the rule that dropped it; that list names businesses, so it isn't published here. `data/10` is the town-level result, and `data/12` the counts by rule. The size-adjusted "typical" in `data/10` is the median, on a log scale, of the 101 towns nearest in home-area households, smoothed over 41 towns in size order.

The side run is switched on by the `t76_side_run` block in `settings.yaml`; the main run ignores it, so `towns.py run` gives version A unchanged. `refine.py` holds the refinement rounds tested against the surveys (`python -I fetch.py --refine` first).

## Private corrections

Round Brackley the author checked every listing by hand. The corrections that left out 9 listings of 8 businesses (closed, out of date, or not a shop open to the public: 8 Overture ids and 1 FSA entry) are not in this copy, because the ids and names identify the businesses. A rerun from this copy therefore counts them back in. Two of the 9 are dropped anyway by the website filter, so in the default run 7 come back. Worked out from the floor areas in `data/05` (not from a rerun):

| Brackley | In the paper | Rerun from this copy |
|---|---|---|
| Version D, within five miles, every town cleaned by rule (the headline) | 87.3, 108% of typical for its size | about 113, about 140% of typical (4 listings back in: the rules catch the other 3) |
| Version B, town only (m² per 1,000 households) | 19.5 | about 61.5 (6 listings back in) |
| Version C, within five miles | 87.2 | about 132.9 (7 listings back in) |

In version D Brackley stays a hidden larder either way. In B and C it would move from food commuter town to hidden larder. No other town uses these corrections, so every other town's figures and corner reproduce; the medians that set the lines move by at most one town's worth. The three Overture duplicates that are kept in `settings.yaml` only stop a business being counted twice.

Licence: MIT (see `LICENSE` at the top of the repository).
