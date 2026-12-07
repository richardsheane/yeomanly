# Independent food shop space in market towns of England and Wales

Data and analysis behind the Yeomanly post on reviewing the towns analysis with AI (December 2026), and behind the "Why Brackley?" page at [supperton.co.uk/towns/](https://supperton.co.uk/towns/).

The analysis places the food towns of England and Wales on a two-by-two grid: how much of their food spending stays in the town (from a gravity model), against how much independent food shop space there is in and within five miles of the town, compared with towns of its size. The headline results (version D in the paper, 566 towns) clean every town's open data by the same rules; they came after the AI review, which covered the earlier versions. It uses open data only. It was then reviewed by an AI model in two rounds under fixed rules (method fixed; every comment classed Major, Minor or Opinion; only Majors must be fixed). The review raised seven Majors; none changed a result.

**This was not a scientific peer review.** It was an agentic AI review: the reviewer was an AI model (OpenAI's ChatGPT, GPT-6.2 Astra) working from a written brief, the paper and the data tables. No human expert has reviewed this work. It followed the shape of a peer review (a reviewer brief, comments classed Major, Minor or Opinion, written responses, two rounds) but it doesn't carry the weight of one. The author isn't a social scientist or a retail geographer, and the analysis was done with the help of AI tools. The method, data and code are all here so anyone can check it.

## What's here

| Folder | What it is |
|---|---|
| [`paper/`](paper/) | The working paper, final version after review (`paper.pdf`, same text as `paper.md`) |
| [`ai-review/`](ai-review/) | The AI review: the reviewer brief, both reviews, our two responses and the blank response template |
| [`data/`](data/) | The tables behind the paper: every town in each version (`10` is the headline, rule-cleaned version D), the lines and corner counts, radius sensitivity, corner changes, the survey checks, the website check, the floor-area rules, Brackley's shop-by-shop check, the neighbouring towns' hand checks and the cleaning rules' counts |
| [`code/`](code/) | The Python scripts and settings, to rerun from the open data |

## Public edition

This folder has been cleaned for publication:

- Round Brackley, the businesses the hand check left out (9 listings of 8 businesses that had closed, were out of date or weren't shops open to the public) appear only as one pooled row in `data/05` and `data/07`. Shops in towns other than Brackley are described, not named. Brackley businesses named here are listed publicly on Supperton.
- The record-level corrections for those 9 listings are kept private, so they aren't in `code/settings.yaml`. A rerun from this copy counts them back in, and Brackley's figures come out higher than in the paper. Every other town is unaffected. [`code/README.md`](code/README.md) gives the numbers.
- Shop-by-shop lists from the map data (about 12,000 small businesses) and the website check results are not included. Every town-level figure is.
- Passages of the paper and the AI review changed for this are marked *[public edition]*.
- Raw downloads are not included; `code/fetch.py` gets them from source.

## Why Brackley's figures won't reproduce exactly

Brackley is the only town checked shop by shop. The author left out 9 listings (8 businesses) that had closed, were out of date or weren't shops open to the public. To avoid identifying those businesses, the corrections aren't published: the tables show them only as one pooled row, and `code/settings.yaml` doesn't include them.

So a rerun from this copy counts them back in, apart from those the cleaning rules catch anyway. In the headline version Brackley then comes out at about 113 m² of independent food shop space per 1,000 households within five miles, against 87 in the paper (about 140% of typical for its size rather than 108%). It stays a hidden larder. In the earlier versions B and C the gap is bigger (`code/README.md` has the figures). Every other town reproduces as published. Readers have to take those 9 exclusions on trust; the pooled row gives their number and total floor area so the arithmetic can be checked.

The corrections cut against the author's interest rather than for it: they make the author's own project area look less well supplied, not more.

The neighbouring towns' hand checks (Towcester, Buckingham, Banbury and Bicester) are published only as town totals in `data/11`, for the same reason. [`code/README.md`](code/README.md) has the detail.

## Data sources and credits

- Food Standards Agency food hygiene rating data; Valuation Office Agency 2026 rating list; ONS Census 2021, Family Spending FYE 2025, Output Areas and built-up areas: contain public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Ordnance Survey Open Names and Code-Point Open: contain OS data © Crown copyright and database right 2026.
- [Overture Maps Foundation](https://overturemaps.org) places, release 2026-11-18, under [CDLA Permissive 2.0](https://cdla.dev/permissive-2-0/).
- Supermarket locations: Geolytix Retail Points © Geolytix. Only floor areas worked out from it appear here, not its list of stores.
- Council retail studies (West Northamptonshire 2022, Herefordshire 2022, Uttlesford 2023, Vale of White Horse and South Oxfordshire 2022, Buckinghamshire 2025): survey shares quoted with citation in `data/06_validation_household_surveys.csv`.

## How to rerun

See [`code/README.md`](code/README.md).
