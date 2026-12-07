> Part of an agentic AI review (reviewer: ChatGPT, GPT-6.2 Astra), not a scientific peer review. See [the AI review README](README.md).

# Response to reviewers

**Paper:** Independent food shop space and food-spend retention in market towns of England and Wales
**Round:** 1 of 2
**Reviewer:** ChatGPT (GPT-6.2 Astra, Extra High effort), review dated 7 December 2026, of version 1 (`13f25d4`)
**Date of response:** 7 December 2026
**Revised paper:** `01-paper-v2.pdf` (and `.md`); tables updated in `data/01` and `data/02`

## How we have handled the comments

We agreed these rules before the review: the method is fixed; each comment is classed Major, Minor or Opinion; only Majors require a change; Opinions go into the Limitations section; at most two rounds, and round two only checks the Majors. We accept the reviewer's class for every comment.

## Summary of changes

- **No change to the method or to any result.** Every town's corner in every version is the same as in version 1. We checked both data Majors against the code, and in both cases the paper described the results wrongly; the results themselves follow the code's rules.
- **R1-1:** the grid's x-axis is the share of *all* food spend (online included), not in-store spend. The paper now says so and explains the 43.5% floor.
- **R1-2:** the A and B lines are medians rounded to a whole m² (16 and 40), over each run's full list. The paper now gives those, and the corner counts over the full lists.
- **R1-3 to R1-7:** claims reworded to what the evidence supports; two figures withdrawn ("cautious lower bound" and "about two in three look real"); stages and geographies labelled; new weaknesses 15 to 18 in Section 7.3.
- **Page wording:** changes proposed in Section 7.1 of the paper. They are not made yet: the live page changes only when the author agrees and the site is next deployed.

## 1. Major comments

### R1-1 Town test and retention scores disagree (78 towns below 50%)

- **Our class:** Major (agree). It's a description error in the paper that would mislead anyone reproducing the grid.
- **Response:** Accepted.
- **What we found:** the reviewer's diagnosis is right. In the code (`towns.py`, around line 856) `home_pull` is the in-store share × (1 − 0.13), so it is the share of *all* food spend. The town test uses the in-store share before that step (`home_pull_in_store` ≥ 0.50), which is 43.5% on the all-spend measure. That's why the minimum is exactly 43.5% and 78 published towns sit between 43.5% and 50%. They are correctly towns. The grid's `keeps_home` field and the 65% line are on the all-spend measure, by design: the line was chosen as a round figure near the middle town, which keeps 64.5% of all spend (`ideas/2026-12-07-towns-page-rethink.md`). Version 1 of the paper (Sections 2.1 and 2.4) wrongly called the x-axis in-store.
- **What we did:** corrected Sections 1.2 (claim 4), 2.1, 2.4 and 5.1; added the in-store equivalents (the 65% line is about 75% in-store; Brackley's 63.8% is 73% in-store); added weakness 15.
- **Effect on findings:** none. The reviewer's "about 120 towns would cross the line" applies only if the line were meant to be 65% of in-store spend; it isn't, and no corner changes.
- **Where:** paper v2, Sections 1.2, 2.1, 2.4 (item 7), 5.1, 7.3.
- **Evidence:** in `results/towns_5mi/towns.csv`, minimum `home_pull` 0.435 = 0.50 × 0.87; 78 towns below 0.50; median 0.645; Brackley 0.638.

### R1-2 B median and rule don't reproduce the stored B corners

- **Our class:** Major (agree). Again a description error.
- **Response:** Accepted.
- **What we found:** `overture/report.py` sets each line as `round(median)`, a whole number of m², over each run's full town list. A's line is 16 (median of 564 published towns, 15.9) and B's is 40 (median of 567 side-run towns, 39.8). Version 1 quoted 15.8 and 39.6, the unrounded medians of the 559 paired towns. Wareham and Liphook (39.9) are below 40, so their labels are right. With lines of 16 and 40, every stored A and B label reproduces (0 mismatches over the 559 paired towns).
- **What we did:** Section 2.6 now states the rule; Section 5.1 and `data/02` give the lines as 16 and 40 and corner counts over the full lists (A: 125 / 157 / 164 / 118 of 564, matching the page; B: 124 / 156 / 175 / 112 of 567). `data/01` now includes the 8 B-only and 5 A-only towns with their values, so the full-list medians can be recomputed. Added weakness 16.
- **Effect on findings:** none. 107 of 559 corner changes stands.
- **Where:** paper v2, Sections 2.6, 5.1, 7.3, Appendix A; `data/01`, `data/02`.

### R1-3 The council comparisons don't establish a lower bound for an individual town

- **Our class:** Major (agree).
- **Response:** Accepted.
- **What we did:** replaced "a cautious lower bound" with the direction and spread of the errors (under in 14 zones, over in 7, equal in 1; survey minus model −27 to +33 points). Added that the errors can cross the grid's line: measured against the line's in-store equivalent (about 75%), 8 of 22 comparisons fall on opposite sides, 7 of them with the survey higher. Noted that survey zones aren't home areas. Changed "no tuning" to say the settings were set before the checks, but the checks informed the decision to keep them. Kept the Brackley Zone 10 result as a local result. Proposed the same change to the page's wording.
- **Effect on findings:** claim 3 reworded; no corner changes. Brackley's left-right position is now flagged as uncertain as well (Section 5.1).
- **Where:** paper v2, Sections 1.2 (claim 3), 2.4, 4.4, 5.1, 7.1, 7.3 (weakness 18).

### R1-4 The two website filters show sensitivity; they don't bound the median

- **Our class:** Major (agree).
- **Response:** Accepted.
- **What we did:** removed every statement that the true line lies between 68 and 91. They are now two scenarios under stated rules, with the true line possibly outside them. Defined the strict filter exactly (kept only if the verdict is "loads", "loads, unclear" or "redirects to Facebook or Instagram": 3,999 of 12,022). Weakness 2 now says the net bias on Brackley has unknown direction.
- **Effect on findings:** claim 10 reworded; Brackley is reported as just below the line under the default filter and above it under the strict one.
- **Where:** paper v2, Sections 1.2 (claim 10), 4.2, 5.4, 7.3.

### R1-5 "Most of that food goes unnoticed" and "a few pence"

- **Our class:** Major (agree).
- **Response:** Accepted.
- **What we did:** marked "most of that food goes unnoticed" for removal from the page (it infers awareness, which the analysis can't measure). Gave the derivation of the survey's 1% to 2%: Zone 10's survey puts farm shops and independents at about 1% of main food shops and named independents and markets at about 3% of top-up trips; top-up is about a quarter of spend, so about 1.5% (`results/check_west_northants.md`, "Independents and markets"). Labelled the model's 2.9% and its 7.6% sensitivity separately, and proposed that each food-pound figure on the page names its geography (Zone 10 for the survey, Brackley's own postcode sectors for the 67p).
- **Effect on findings:** claim 5 reworded; page changes proposed, not yet made.
- **Where:** paper v2, Sections 1.2 (claim 5), 7.1.

### R1-6 "Most small food businesses are invisible" and "roughly triples"

- **Our class:** Major (agree).
- **Response:** Accepted.
- **What we did:** claim 6 now says Overture substantially increases the *candidate listings*, with each count labelled by stage: 1,476 to 4,239 in the towns' centres before the website filter; 1,471 to 3,593 in the 559 paired towns after cleaning (2.4 times); 12,022 Overture-only candidates, 8,705 after the default filter. Withdrew "about two in three look real" and gave the actual tally: Brackley 2 real of 8 after a full check; Hexham, Honiton, Godalming and Ludlow 18 entries plausible by eye, not checked one by one. Gave what we have of the 3,026 by kind and FSA type, and said a full source-by-kind table wasn't kept. Marked the blog notes' "most are invisible" and "roughly triples" for rewording.
- **Effect on findings:** claims 6 and 7 reworded; the national "invisible" claim is no longer made.
- **Where:** paper v2, Sections 1.2 (claims 6 and 7), 4.3, 5.2, 7.2.

### R1-7 The five-mile justification and the 566 / 564 / 567 town lists

- **Our class:** Major (agree).
- **Response:** Accepted, with one item left to check on the next rerun.
- **What we did:** five miles is now described as a practical radius for nearby supply, backed by proximity and a markets-excluded check, not by travel behaviour. Said the distance figures are household-weighted, from `overture/patch.py`, on the side run's town list (567 towns in `towns_within_radius.csv`). The notes' "566" doesn't match the 567; we can't settle it without a full rerun (about 600 MB of downloads), so it's flagged. One town either way can move a percentile by at most one rounding step. Pointed to `results/summary.md` for the 593 towns and the 80% coverage of 21.5 million people (people, not households). Said the stability check compares each radius with five miles only and doesn't find an optimal radius.
- **Effect on findings:** claim 9 reworded; the 566 / 567 discrepancy is open.
- **Where:** paper v2, Sections 1.2 (claim 9), 2.9, 5.4.

## 2. Minor comments

| ID | Comment (summary) | Response | Change made (where) |
|---|---|---|---|
| R1-8 | Two correlations don't reproduce | Fixed. The 0.25 was for an earlier y-axis (kinds of food); for floor space it's Pearson r = 0.04. A against B is 0.75 before the website filter and 0.78 after (Spearman, 559 paired towns). Each coefficient now names its variables, statistic, sample and stage. | Sections 2.1, 5.2, 5.3 |
| R1-9 | "About a third"; B to C changes three things | Fixed: "in the median town, 32%", mean 37%, Barmouth undefined; stalls described as shop-equivalents adjusted for opening time; the three changes from B to C (boundary, denominator, markets) stated. | Sections 1.2 (claim 8), 5.3 |
| R1-10 | Units of the Brackley cross-check | Fixed: "9 listings (8 businesses) rejected and 2 additional businesses accepted"; described as local, manually assisted coverage; the directory's double role added as weakness 17. The 10 are the shops on Supperton within five miles that the model can count as independent food shops; the page's 20 and 18 count a wider set of food and drink businesses (producers and drinks makers, for example). The list behind 20 and 18 isn't in this pack; reconciling the two is listed as further work. | Sections 1.2 (claim 11), 7.3 |
| R1-11 | Weights sum to 101%; CSV 01 blanks | Fixed: weights marked as rounded; CSV 01 now has an `in_A_and_B` column and the 13 A-only and B-only towns filled in. | Section 2.4, Appendix A, `data/01` |

## 3. Opinions and alternatives

The reviewer classed no comments as Opinions.

## 4. Answers to the specific questions (Section 8)

| Q | Reviewer's answer (summary) | Class | Our response |
|---|---|---|---|
| 1 | Valid description of the runs; the net bias is unknown; qualify the x position | Major | Accepted (weakness 2, Section 5.1). |
| 2 | Most figures reproduce; claims 9 and 10 need changes | Major | Accepted (R1-1, R1-2, R1-7). |
| 3 | Five miles is a convenient measure of proximity; the stability check is against five miles only | Major | Accepted (R1-7). |
| 4 | Label both populations; don't imply the shops serve the x-axis households | Minor | Accepted; Section 5.3 now lists the change of denominator. |
| 5 | The median is fine; fix B's threshold | Major | Accepted (R1-2). |
| 6 | The true median could be outside 67.8 to 91.0 | Major | Accepted (R1-4). |
| 7 | Brackley reconciles; no national stall ledger | Minor | Agreed; already weakness 10. |
| 8 | No issue; call it a chain-size rule | No issue | Noted; Section 2.5 already calls it a definition "in effect". |
| 9 | A lower bound for a town is unjustified | Major | Accepted (R1-3). |
| 10 | Suggested page and blog wording | Major | Adopted as the proposed wording in Section 7.1; the blog notes to follow. |
| 11 | Add the denominator, the B threshold and the directory's reuse | Major | Added as weaknesses 15 to 18. |

## 5. Limitations and further work (now in the paper)

- **Known weaknesses:** Section 7.3, items 1 to 18 (15 to 18 added in this round).
- **Raised in review:** the reviewer raised no Opinions.
- **Further work we plan:** settle the 566 / 567 town list on the next rerun; keep a source-by-kind table of the 3,026 reclassifications on the next rerun; reconcile the page's 20 and 18 with the 10 shops counted here; hand-check a sample of other towns (to measure the website filter's accuracy and the direction of Brackley's bias) before the five-mile grid goes on the page.

## 6. Round two: checking the Majors only

*(For the reviewer to fill in. Please don't add new comments unless one of our fixes has introduced a new error.)*

| ID | Fix or rebuttal adequate? | Reason (one or two sentences) |
|---|---|---|
| R1-1 | | |
| R1-2 | | |
| R1-3 | | |
| R1-4 | | |
| R1-5 | | |
| R1-6 | | |
| R1-7 | | |

**Final recommendation:** accept as is / accept with minor changes / not acceptable *(reason)*
