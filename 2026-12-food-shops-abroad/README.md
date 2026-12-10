# Independent food shops in England, France and Ireland

Data and analysis behind the Yeomanly post "Why does a French town have four times the food shops?" (December 2026).

It compares specialist food shops (bakers, butchers, fishmongers, greengrocers, cheese shops, delis, farm shops) per person in two ways: national business counts for England and ten EU countries, and town by town for every free-standing town of 10,000 to 30,000 people in England (136), France (177) and Ireland (32). It uses free, open data only.

The headline: on France's official register, a typical French market town has about four times as many independent food shops per person in town as a typical English one (16 against 4 per 10,000 people), and on the national counts England comes last of the eleven countries compared. The note in [`paper/`](paper/) sets out the claims, the method, the checks and the known weaknesses.

**This is the work of an interested amateur.** The author isn't a retail geographer or a social scientist, and the analysis was done with the help of AI tools. It hasn't been reviewed yet; a review brief is in [`review/`](review/), and any review will be added there.

## What's here

| Folder | What it is |
|---|---|
| [`paper/`](paper/) | The working note: claims, method, results, checks on the data, known weaknesses and questions for a reviewer |
| [`data/`](data/) | Town-level and country-level tables (no shop names) |
| [`code/`](code/) | Python scripts to rebuild every table from the open data, with a README on how |
| [`charts/`](charts/) | The four charts in the post |
| [`review/`](review/) | The brief for reviewers |

## Public edition

- Only town-level and country-level counts are published. Shop-by-shop lists from the map data and from France's register aren't included, though the code rebuilds them from source.
- Brackley's hand check appears only as counts by kind. The Brackley shops checked are those listed in the England towns folder (`2026-12-town-food-space/data/05`).
- Raw downloads aren't included; the code gets them from source.

## Data sources and credits

- Eurostat, structural business statistics and population: © European Union, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- ONS UK Business Counts, via Nomis: contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Insee, Base permanente des équipements 2025: [Licence Ouverte 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/).
- Central Statistics Office, Ireland (Census 2022 towns, Business Demography): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [Overture Maps Foundation](https://overturemaps.org) places, release 2026-11-18, under [CDLA Permissive 2.0](https://cdla.dev/permissive-2-0/).
- Meta and CIESIN, High Resolution Settlement Layer: CC BY 4.0.
- European Commission, Joint Research Centre, GHS-POP R2023A: CC BY 4.0.
- Supermarket locations in England: Geolytix Retail Points © Geolytix. Only town counts worked out from it appear here.

## How to rerun

See [`code/README.md`](code/README.md).
