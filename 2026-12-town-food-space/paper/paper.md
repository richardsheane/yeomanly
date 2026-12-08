---
title: "Independent food shop space and food-spend retention in market towns of England and Wales"
subtitle: "An open-data typology, with Brackley as a hand-checked case. Working paper, version 4.1: version 3 after two rounds of AI review, plus a post-review update (every town cleaned by rule)."
date: "7 December 2026"
author: "Supperton (supperton.co.uk)"
---

# About this paper

**This was not a scientific peer review.** It was an agentic AI review: the reviewer was an AI model (OpenAI's ChatGPT, GPT-6.2 Astra) working from a written brief, the paper and the data tables. No human expert has reviewed this work. It followed the shape of a peer review (a reviewer brief, comments classed Major, Minor or Opinion, written responses, two rounds) but it doesn't carry the weight of one. The author isn't a social scientist or a retail geographer, and the analysis was done with the help of AI tools. The method, data and code are all here so anyone can check it. Where this paper says "peer review" or "reviewer", it means that AI review.

**Public edition.** In this copy the businesses round Brackley that the hand check left out (9 listings of 8 businesses that had closed, were out of date or weren't shops open to the public) appear only as a pooled count, and shops in towns other than Brackley are described rather than named. Brackley businesses named here are listed publicly on Supperton. Passages changed for this are marked *[public edition]*. The record-level corrections are not in `code/settings.yaml`, so a rerun from this copy gives different Brackley figures: `code/README.md` says by how much. Paths such as `tools/town-catchments/` refer to the private Supperton repository; the code in `code/` here is a copy of that folder's scripts.

**Version 4 (7 December 2026).** The next section, "Update after the review", is new. It cleans every town's open data by the same rules, compares each town with towns of its size, and gives the headline results (version D). It came after the AI review and has not been reviewed. "Satellite town" is renamed "Food commuter town" throughout (same definition). Everything after that section is version 3, unchanged apart from that rename, and describes versions A to C.

**Version 4.1 (8 December 2026).** A small correction to the survey checks (claim 3 and Section 4.4). The Buckinghamshire figure for Buckingham and Winslow is left out of the counts, because neither its zone nor what it counts as local could be checked, so it isn't like-for-like; the counts are now over 21 zones. Section 4.4 also says plainly that the surveys ask about the main food shop, so a high survey figure mostly means loyalty to the town's supermarkets, not to its independent shops. Nothing else has changed.

**Version 3, final after two review rounds.** Round 2 accepted the paper with minor changes; those are made here and listed in `04-response-round-2.md`. Changes from version 1 are listed in `03-response-round-1.md`. In short: the x-axis is now described correctly (share of *all* food spend, online included, not in-store); the A and B lines are given as the run used them (medians rounded to whole m², over each run's full list); the validation, website-filter, independent-share and Overture claims are reworded to what the evidence supports; and new weaknesses are added to Section 7.3. No method or result has changed: every corner is the same as in version 1.

This is a write-up for peer review of analysis done between 4 and 7 December 2026 for Supperton, a small family meal-planning site based in Brackley, Northamptonshire. The analysis feeds a public page, supperton.co.uk/towns/ ("Why Brackley?"). The code, settings and full results are in the project's repository under `tools/town-catchments/`. Nothing in this paper changes the method or the results: it describes them as they stand on 7 December 2026 (repository commit `13f25d4`).

**Declared interest.** The author runs Supperton, whose listings were used for the Brackley comparison, and carried out the local checks. A reviewer should read the Brackley findings with that in mind.

**Three versions of the results** appear throughout. Keeping them apart matters:

| Version | What it counts | Status |
|---|---|---|
| **A. Published** | Independents in the town itself, found by name in the FSA hygiene register | Live on the page since 7 Dec |
| **B. T76, town only** | As A, plus FSA entries classified using Overture Maps, plus Overture-only shops; dead websites removed; Brackley hand-checked | Side run, not published |
| **C. T76, town plus five miles** | As B, but counting every independent within five miles of the town's centre, with market stalls sized like shops | Side run; the proposed basis for the next version of the page |

| **D. Rule-cleaned, town plus five miles** (added after the review) | As C, but the Overture-only shops in every town cleaned by the same rules, and each town compared with towns of its size | The headline results; see the next section |

Version C is the one we most wanted reviewed, because it was what the page would show next. A and B are there because the page currently uses A, and B explains the step from A to C.

---

# Update after the review: every town cleaned by rule (version D)

*Added 7 December 2026, after the AI review closed. Not reviewed.*

## Why

Version C compares a hand-checked Brackley with 566 towns that nobody checked. To see how much that matters, the author checked the four neighbouring towns by hand as well (Towcester, Buckingham, Banbury and Bicester; `data/11`). Checking took out between 8% and 42% of each town's five-mile shop space, and every entry taken out was an Overture-only listing. So the line in version C (91 m² per 1,000 households) is set by towns still carrying their duds, and Brackley's position below it partly measured who had been checked. Most of the duds fell into a few patterns a script can catch, so the same rules were run on every town.

## The rules

Only Overture-only entries are touched (8,696 after the website filter); FSA entries are unchanged. Counts are in `data/12`; the script is `code/overture/rules_clean.py`.

| Rule | What it catches | Entries |
|---|---|---|
| Moved pins | A full postcode more than 3 km from the map point: the point moves to the postcode and the entry stays | 642 moved |
| Duplicates | The same shop as a counted FSA or hand-added independent, or a second Overture entry for one shop | 1,739 |
| Baker without a shop | A baker or cake maker with no shop on the business rates list at its postcode (most are home bakers) | 1,359 |
| Not a shop | Name or website title says wedding cakes, catering, hog roast, wholesale, gifts, car dealer and so on; Overture files it as a wholesaler or charity shop | 456 |
| FSA says not a shop | The same business is in the FSA register as a café, takeaway, sandwich shop, pub, caterer or distributor (farm shops, butchers, greengrocers, fishmongers and village shops exempt) | 101 |
| Chains | Chains the chain list missed | 17 |
| **Kept** | | **5,024 of 8,696** |

**Tested against the hand checks.** On the five hand-checked towns, the rules kept all 10 real shops and caught 21 of the 30 duds (2 more were already out for dead websites). The 9 they missed need a person: closed shops, wholesalers whose names don't say so, a café, a restaurant, a market trader from another town and a second map point for a stall. After the rules, three of the four neighbours sit about a fifth above their hand-checked figure (Buckingham 80 against 70, Banbury and Bicester 40 against 33 and 34); Towcester matches (71).

**A random check of what's left.** 30 kept Overture-only entries near towns, picked at random and each searched on the web: 11 real, 7 not food shops (the "FSA says not a shop" rule, added afterwards, now catches 2 of them), 12 with no trace. Overture-only entries are about 31% of the space within five miles of towns, and between a fifth and three-fifths of those left look doubtful, so **every town's figure except Brackley's is probably still high, by roughly 6% to 19% (about 12% in the middle)**. Brackley, checked by hand, has no such overcount.

## Comparing towns with towns of their size

Bigger towns have much less independent food shop space per household than small ones (rank correlation between home-area households and m² per 1,000 households: −0.52), partly because a five-mile ring round a big town is mostly its own suburbs. Version D therefore compares each town with towns of its size: "typical for its size" is the median, on a log scale, of the 101 towns nearest to it in home-area households, smoothed over 41 towns in size order. The y-axis is the town's space as a percentage of that typical figure, with the line at 100%. The x-axis and its 65% line are unchanged.

## Results (`data/10`)

The model was rerun in full with the cleaned list. 566 towns (one fewer than C: the town list comes from the model run). The share of spend each town keeps hardly moves (median change 0.3 points).

- **The middle town falls from 91 to 74 m² per 1,000 households** within five miles.
- **Brackley: 87 m² per 1,000 households, against 81 typical for its size (108%).** It keeps 63% of its food spend (all spend, online included), just under the 65% line. That puts it just inside **Hidden larder**. With the remaining overcount in other towns, a fully cleaned comparison would put it nearer 120%.
- **Neighbours:** Towcester 106% and Buckingham 102% of typical (both hidden larders, close to the line); Banbury 75% and Bicester 78% (supermarket towns).
- **Corners (size-adjusted):** food commuter town 155, local food town 151, hidden larder 138, supermarket town 122. On the plain middle line instead, 41 of 563 matched towns change corner between C and D.

## What this changes in the rest of the paper

- Where Sections 1.2, 5 and 7 say Brackley falls just below the line in version C (a food commuter town), version D places it just above (a hidden larder). Brackley is close to both lines, so "a little more independent food than typical for its size" is as far as the evidence goes.
- Weakness 1 in Section 7.3 ("the live page's headline does not survive the T76 cleaning") holds for versions B and C but not for D, where Brackley is a hidden larder again, for a different reason: other towns are now cleaned too.
- The overcount left in other towns (about 12%) is a new weakness. It flatters every town except Brackley, so it works against Brackley's position, not for it.
- The neighbouring towns' hand checks are published only as town totals (`data/11`), because the record-level verdicts name businesses.

---

# 1. Research question and headline claims

## 1.1 Questions

1. **Which places in England and Wales work as food towns**, meaning places where the local people do most of their in-store food shopping? (Answered with a gravity model, validated against council household surveys.)
2. **How much independent food shop space does each food town have, for its size?** (Floor area of independent food shops per 1,000 households, from open data.)
3. **Putting the two together**, which of four corners does each town fall in, and where does Brackley sit?

The purpose is descriptive and diagnostic, not a ranking. The page says plainly that no corner is better than another, and that a shopper buying from an independent in the next town is still a win for local food. The corners are meant to suggest what kind of help fits a place.

## 1.2 Headline claims

Claims marked **(page)** are on the live page now (version A). Claims marked **(side run)** are from versions B and C and appear in internal notes and draft blog notes, not yet on the page.

1. **(page)** 593 centres outside cities keep at least half of their home area's in-store food spend and count as towns; 564 of them, chosen by greedy maximum coverage, cover 80% of the 21.5 million people outside cities.
2. **(page)** The gravity model matches the council survey round Brackley closely: 62% of the zone's food shopping in Brackley (survey) against 63% (model), with no tuning.
3. **(page)** Across 21 survey zones (Buckingham left out since version 4.1) the model's errors run both ways: it under-predicts the zone's own town in 13, over-predicts in 7 and matches in 1, with survey minus model from −27 to +33 points. It tends to under-predict market towns with a decent supermarket and over-predict very small towns. *(Version 1 called the figures "a cautious lower bound"; that isn't justified for an individual town, and the page wording needs the same change.)*
4. **(page)** "Brackley is a hidden larder": it keeps about as much of its shopping as the middle town (63.8% of all its home area's food spend, online included, against 64.5%), and has more independent food shop space for its size than two towns in three (26 m² per 1,000 households, more than 384 of 564 towns, against a line of 16).
5. **(page)** Only a few pence of every food pound round Brackley reaches independents and markets. For the council survey's Zone 10 (Brackley's and Buckingham's postcode sectors, in-store spend), the survey puts farm shops and independents at about 1% of main food shops and named independents and markets at about 3% of top-up trips; top-up is about a quarter of spend, so roughly 1% to 2% of all in-store food spend (about 1.5%). That conversion assumes a pound is spent on average the same at an independent as at any other outlet within each trip type, since the survey gives shares of main shops and top-up trips, not of pounds. The model gives 2.9% for the same zone weighted like the survey, or 7.6% with independents at three times their floor area.
6. **(side run)** Adding Overture substantially increases the number of *candidate listings* of independents. Overture gives a kind to 3,026 FSA entries the name search missed (1,028 butchers, 832 bakers, 409 delis, 350 greengrocers, 240 fishmongers and 167 of other kinds), and adds 12,022 Overture-only candidates at confidence 0.5 or more, of which 8,705 survive the default website filter. In the 559 towns in both runs, independents in the town go from 1,471 (A) to 3,593 (B, after cleaning), 2.4 times as many. The town-only line goes from 16 to 40 m² per 1,000 households, and 107 of 559 towns change corner. More listings can mean better coverage, but also duplicates, closed businesses and misclassification (Section 4.3).
7. **(side run)** In Brackley, a full hand check found 2 of 8 Overture-only entries in the model's town to be real (one shop, and one seasonal stall at the wrong point). The model's town is the centre plus edge-of-town shops in the same built-up area; the 8 are described in Section 4.3. In four other towns (Hexham, Honiton, Godalming, Ludlow) all 18 Overture-only entries looked plausible by eye but weren't checked one by one. This is a local sample, not a national error rate. High Overture confidence does not protect against closed shops. *(Version 1 said "about two in three look real"; that was an impression, not a tally, and is withdrawn.)*
8. **(side run)** Town only "is only part of the picture". Counting every independent within five miles (and market stalls as shop-equivalents adjusted for opening time), the middle town has 91 m² per 1,000 households, and in the median town 32% of that space lies in the town itself.
9. **(side run)** Five miles is a practical radius for nearby supply: outside cities, 80% of households live within 4.9 miles (straight line, provisional: see Section 2.9) of their nearest food town, and in a markets-excluded check, fewer towns change corner at 4 or 6 miles than at 3, 8 or 10 (each compared with 5). It isn't evidence of how far households travel to shop.
10. **(side run)** Brackley sits on the boundary between food commuter town and hidden larder. Within five miles it has 87 m² per 1,000 households, 27% of it in the town. It falls just below the line (91) under the default website filter and above it (68) under the strict one; these are two scenarios, and the true line could lie outside them. In town only it has 19.5 m², more space than only 22% of towns.
11. **(side run)** Round Brackley, open data (FSA and Overture combined) finds 9 of the 10 shops Supperton lists within five miles, but only after correction by hand; the FSA alone finds 6, 3 of them under the wrong kind. Open data also lists 9 listings (8 businesses) that turned out to be closed, duplicates or not shops, against 2 additional businesses accepted. This is local, manually assisted record coverage, and the same directory was used both to correct the records and to judge them.

---

# 2. Methods

## 2.1 Overview

The analysis has two halves that meet in a two-by-two grid:

- **Across (x): "Do people shop here?"** The share of *all* the food spend of a town's home area (online included) that the town's shops keep, from a Huff gravity model. Line at 65%.
- **Up (y): "How much independent food shop space is there, for the town's size?"** Floor area of independent food shops per 1,000 households. Line at the median town.

The x-axis is modelled spend; the y-axis is a count of floor space. They are barely related: in the published version, Pearson r = 0.04 between "keeps" and space per 1,000 households over the 564 towns. *(Version 1 said "about 0.25"; that figure was for an earlier y-axis, kinds of food on offer.)*

## 2.2 Centres (town clusters)

1. Food shops from the FSA hygiene register (types "Retailers – supermarkets/hypermarkets", "Retailers – other", "Farmers/growers") are clustered with DBSCAN: 400 m link distance, at least 3 shops.
2. Clusters in the same ONS 2022 built-up area, or within 1.5 km of each other, merge into one centre. A Geolytix supermarket within 300 m of a cluster joins it.
3. Lone big supermarkets (280 m² or more) become standalone stores. Lone independents (a farm shop in the country) become standalone shops unless they're on the edge of a town, when they join it. Standalones draw shoppers in the gravity model but are never towns.
4. Each centre is named after its built-up area (with a short override list for odd names).
5. A **city** is a 2011 built-up area of more than 75,000 people. Cities are handled separately and are not part of this paper.

## 2.3 Attractiveness: floor area

Attractiveness is floor area, measured the same way for big and small shops: the Valuation Office Agency (VOA) 2026 business rates list. Details and match rates are in `data/09_floor_area_rules.csv`; the main points are:

- **Supermarkets** (Geolytix): matched by postcode and retailer name, or the nearest named entry within 700 m, and the area must be within 0.5 to 2.5 times the store's Geolytix size band. 46% of 19,229 stores match; the rest take the median for their retailer and band. Areas are gross internal for superstores and net internal for shops; both include back rooms.
- **Independents**: matched by postcode, then a word of the name, the house number, or the only food shop at that postcode; matches outside 8 to 1,500 m² are discarded. 50% to 65% match, depending on kind. Unmatched shops take the median for their kind: baker 75 m², butcher 73, cheese 62, deli 66, farm shop 105 (middle half 54 to 231), fishmonger 71, greengrocer 64, village shop 66.
- **Overture-only shops (B and C)**: the same matching; 4,630 of 12,022 (39%) match, the rest take the median for their kind.

## 2.4 Spend and the gravity model (x-axis)

1. **Spend.** Household food and drink for home, from Census 2021 households in each Output Area (OA) times the ONS Family Spending FYE 2025 regional average (workbook 3, table A35). Not adjusted for income.
2. **Online** takes 13% off the top (Worldpanel, 4 weeks to 22 Feb 2026). The town test uses in-store shares, so online doesn't move which places are towns.
3. **Slices.** The model runs once per slice of spend: bread and cakes 16%, meat 18%, fish 4%, dairy and eggs 12%, fruit and veg 20%, other food and soft drinks 20%, alcohol 11% (rounded; they sum to 101% as printed, and the model uses the unrounded Family Spending shares). A supermarket's area is spread across all slices by share of spend; an independent's area counts only towards the slices it sells (a butcher: meat; a farm shop: meat, fruit and veg, dairy, bread, other).
4. **Huff model.** For each slice, an OA's spend goes to centre *j* in proportion to A<sub>j</sub><sup>a</sup> / d<sub>ij</sub><sup>b</sup>, with a = 1.0, b = 2.0, straight-line distance floored at 800 m, over every centre within 15 miles (5 in cities).
5. **Home area.** The OAs within five miles of a centre for which it is the nearest centre.
6. **Town test.** A centre is a town if it keeps at least 50% of its home area's **in-store** spend. 593 centres outside cities pass. Greedy maximum coverage then picks 564 towns, one at a time, each adding the most people not yet covered, until 80% of people outside cities are covered.
7. **x-axis on the grid** is the share of **all** the home area's food spend, online included, that the town keeps (`keeps_home`, called `home_pull` in the code). It equals the in-store share × 0.87. So the town test (50% in-store) is 43.5% on this measure, which is why 78 of the 564 published towns sit between 43.5% and 50% on the grid: they are towns, correctly, but the two figures use different denominators. *(Version 1 wrongly described the x-axis as in-store.)* The line is set at **65% of all spend** (about 75% in-store), a round figure close to the middle town (64.5%). Brackley's 63.8% of all spend is 73% of in-store spend.

The model's settings were set before the validation checks and not tuned to them. The checks did inform the later decision to keep those settings after six alternatives were tested (Section 4.4).

## 2.5 Independents, and independent versus chain (y-axis inputs)

**Published (A).** Independents are found in the FSA register (types "Retailers – other", "Farmers/growers", "Other catering premises") by words in their names: for example "butcher", "meats", "bakery", "greengrocer", "fishmonger", "deli", "fine foods", "cheese", "farm shop", "village shop", "community shop". A list of exclusions removes chains (Greggs, Tesco, Co-op, Spar, Londis and so on) and non-shops (café, pizza, sandwich, catering, wholesale, home bakery, food bank and so on), unless the name also says deli, farm shop, butcher or bakery. A short hand-kept list adds shops whose names give no clue, mainly Supperton's own listings round Brackley.

**T76 (B and C).** Overture Maps places, release 2026-11-18, England and Wales:

1. **Kinds** from Overture categories: butcher_shop; bakery, patisserie_cake_shop; produce_store, greengrocer; fishmonger, seafood_market; delicatessen, specialty_foods_store; cheese_shop, dairy_store; honey_farm_shop, pick_your_own_farm; and farm shop or village shop by name.
2. **Removed:** closed places (1,373); chains (5,411), by brand or by a distinctive name appearing 8 or more times; names that aren't food shops (4,300, such as cafés, cake makers, gifts, and minimarkets filed as specialty food); same-name places within 100 m (158). That leaves 24,400 independents, 21,600 at confidence 0.5 or more.
3. **Matching to the FSA.** Each FSA entry is matched one-to-one to an Overture food place at the same postcode or within 75 m, with a similar name (token match 85 or more, or a shared distinctive word). An FSA "Retailers – other", "Manufacturers/packers", "Other catering premises" or "Farmers/growers" entry takes Overture's kind when its twin is a kept independent. Where the name search already gave a kind, that kind stays (79 disagreements kept the name search's kind).
4. **Overture-only shops:** kept independents at confidence 0.5 or more with no FSA twin of any type (so a café-bakery already in the register as a café isn't added again). Places more than 2 km from an England or Wales OA are left out.
5. **Website filter:** Overture-only shops whose website is dead are removed (Section 4.2).

**Definition of independent, in effect:** a food shop of one of the kinds above that isn't a national or large regional chain. A small multi-branch business (fewer than 8 branches in Overture, and not on the exclusion list) counts as independent.

## 2.6 The y-axis: floor area per 1,000 households

- **A and B (town only):** the floor area of the independents in the town's own centre (the main cluster plus edge-of-town shops in the same built-up area), divided by the households in the town's listed five-mile patch, times 1,000.
- **C (town plus five miles):** the floor area of every independent within a straight-line five-mile circle of the town's centre point, divided by the households in OAs whose centroid falls inside the same circle, times 1,000. Circles may overlap: a shop between two towns counts for both, deliberately, since people from either town can use it.
- **In-town share (C only):** town-only floor area divided by five-mile floor area. On the proposed page it shades each dot.
- **The line** is the median town, recomputed for each version and radius, over that version's full town list. For A and B the code rounds the median to a whole m² before applying it: A's line is 16 (median of the 564 published towns, 15.9) and B's is 40 (median of the 567 side-run towns, 39.8). For C it is unrounded: 91.0 over 567 towns. A town at or above the line is "above". The classification is relative: about half the towns are above the line by construction. *(Version 1 gave the A and B lines as 15.8 and 39.6, medians of the 559 towns in both runs; the stored corners use 16 and 40.)*

## 2.7 Floor-area rules for part-time sellers

| Seller | Rule | Status |
|---|---|---|
| Part-time shop | Size × days open ÷ 6 | All versions; set only for hand-added shops (Old Park Organics, one morning a week: 105 × 1/6 = 18 m²) |
| Weekly market (A, B) | 15 m² per food stall × days ÷ 6; an FSA-named market is assumed to have 10 food stalls one day a week; a market hall 20 stalls six days | Weekly markets are then **left off the grid** in A and B for every town (no decent national record of markets). Covered markets open most days (Durham, Todmorden, Alfreton) count like shops. |
| Market stall (C) | A stall counts as a shop of its kind: the median rates-list size for that kind × days ÷ 6. A market of unknown stalls uses about 70 m² per stall | Agreed 7 Dec ("the greengrocer in Brackley market would be the same as an independent shop"). Brackley's Friday market goes from 12.5 m² to about 57 m². |
| Stall, shed, honesty box, roadside stall (C) | 15 m² × days ÷ 6 × months open ÷ 12 | Agreed 7 Dec. Set by hand only, because names can't pick stalls out reliably: a seasonal asparagus stall near Brackley counts 15 × 3/12 = 3.75 m². |

## 2.8 Corners and line placement

| | Keeps under 65% | Keeps 65% or more |
|---|---|---|
| **At or above the median space** | Hidden larder: "good local food, but many people shop elsewhere" | Local food town: "good local food, and people shop here" |
| **Below the median space** | Food commuter town: "a thin local offer, and many shop in the next town" | Supermarket town: "people shop here, but mostly in supermarkets" |

## 2.9 The five-mile radius and its justification

Five miles began as a judgement. Three things were later checked:

1. **Distance to the nearest food town.** Outside cities, half of households live within 2.0 miles (straight line) of the nearest food town, 80% within 4.9 miles, 90% within 6.7 and 95% within 8.1, weighting each Output Area by its households (`overture/patch.py`). The town list is the side run's (the 567 towns in `towns_within_radius.csv`; the analysis notes say 566). **The 4.9 miles is provisional** until that discrepancy is reconciled on the next rerun: one centre more or less can change the nearest-town distance for many households. The same holds counting OAs rather than households. So five miles takes in four in five households for their nearest town. It describes how close households live to a town, not how far they travel to shop.
2. **Trips in general.** The National Travel Survey 2024 says 70% of all trips are under five miles. A figure for shopping trips alone (NTS0403) wasn't checked.
3. **Stability.** Compared with five miles, fewer towns change corner at 4 or 6 miles than at 3, 8 or 10 (Section 5.4; markets excluded). This doesn't identify an optimal radius.

The 593 towns and the 80% coverage of 21.5 million **people** (not households) come from the main run: `results/summary.md`, section "Market towns", made by `towns.py run`.

Five straight-line miles is roughly six to seven road miles, or 12 to 15 minutes' drive. A town-by-town radius was considered and set aside as harder to explain on the page.

---

# 3. Data sources

## 3.1 Used

| Source | Version / date | Used for | Licence |
|---|---|---|---|
| FSA food hygiene rating data | Bulk download by local authority, fetched 4-7 Dec 2026 | Every food shop; centres; independents by name | OGL v3 |
| Overture Maps places | Release 2026-11-18 (public S3 copy) | B and C: kinds for FSA entries; Overture-only shops | CDLA Permissive 2.0 |
| VOA business rates list | 2026 rating list, summary valuations | Floor areas | OGL v3 |
| Geolytix Retail Points | Version current at Dec 2026 | Supermarkets and size bands | Free with credit |
| Census 2021 (Nomis TS001, TS041, TS003, TS007a) | 2021 | Households and people by OA | OGL v3 |
| ONS Family Spending | FYE 2025, workbook 3, table A35 | Spend per household by region, and slices | OGL v3 |
| ONS OA centroids, built-up areas (2011, 2022) | Current at Dec 2026 | Geography; cities | OGL v3 |
| OS Open Names, Code-Point Open | Current at Dec 2026 | Place names; postcodes | OGL v3 |
| ONS small-area income (MSOA) | FYE 2023 | Lookalike towns (not on the grid) | OGL v3 |
| Worldpanel online share | 4 weeks to 22 Feb 2026 (13%) | Online off the top | Published figure |
| Council retail studies (5) | Surveys 2021-2023 | Validation only | Public documents |
| Supperton's own listings | 7 Dec 2026 | Brackley hand-check and yardstick; a few hand-added shops | Own data |

## 3.2 Rejected or not usable, and why

| Source | Why not |
|---|---|
| OpenStreetMap (shop tags, marketplaces) | Overpass couldn't be reached from the analysis environment. Marketplaces checked separately: 789 in England and Wales, matching only 159 towns, missing Towcester, Buckingham, Bicester and Totnes. Shop tags never tested. |
| National Market Traders Federation market list (763 markets) | Went offline when the Consumer Data Research Centre closed (April 2025). |
| ONS Business Counts (Nomis) | Rounded to the nearest 5 per MSOA; 96% of cells are 0. Can't see a town's one or two butchers. |
| Huq footfall (free trial) | Fine for a town centre; wrong for a single rural shop (it placed a farm shop's visitors in Worcester and Telford). Trial window 2024 only. |
| Local food directories (BigBarn, Find Local Produce, Farm Retail Association, Open Food Network and others) | Partial membership lists; no national coverage; licences not checked. |
| All paid data (Local Data Company, card spend, CACI, Experian, Worldpanel panels, BT footfall) | Decision: no paid data. Most can't see small independents in any case. |
| Some council studies (West Suffolk, Cherwell, Dorset) | No postcode sectors; site blocked; or too old and ward-based. |

## 3.3 Known biases in the sources

- **FSA register:** records food-safety risk, not trade. Butchers, bakers and delis have no type of their own and sit under "Retailers – other"; councils code types differently; mixed businesses get one label (a village shop with a café filed as a café; a farm shop that packs milk filed as a manufacturer). The name search undercounts, and undercounts more where shops trade under family or company names. In the published run, 530 of 564 towns show no fishmonger.
- **Overture:** aggregated from Meta, Microsoft, Foursquare and others. Listings outlive businesses; confidence measures agreement that a place exists, not that it is open (round Brackley, listings for closed businesses scored as high as 0.97 and 1.00). About half of Overture-only shops come from Meta (Facebook pages). Doubtful entries cluster at confidence 0.5 to 0.6 and among names with no website or address.
- **VOA list:** areas include back rooms (and non-food floor in superstores); farm shops are often rated with the farm or exempt (only 191 entries are rated as farm shops).
- **Spend:** regional averages; Brackley's patch is better off than average, so its spend may be understated.
- **Markets:** no national record of where markets are, when they run or what they sell. Only markets named in the FSA register (28 across 564 towns) and Brackley's (hand-added) are known.
- **Small and seasonal sellers** (sheds, farm gates, honesty boxes) rarely appear in any source.

---

# 4. Cleaning and validation

## 4.1 FSA and Overture matching

Matching rules are in Section 2.5. Outcomes: 3,026 FSA entries take a kind from Overture; 3,136 more agree with the name search; 79 disagree and keep the name search's kind; 135 of the 3,026 are "Other catering premises" or "Farmers/growers". 12,022 Overture-only shops are added. The baseline was rebuilt from fresh downloads before the side run and reproduced the published 564 towns, independents and "keeps" figures exactly, so A and B compare like for like.

## 4.2 Website liveness check

Spot checks don't scale, so each Overture-only shop's website was loaded once (Python standard library, run from a home connection, about 6 minutes for 7,316 sites) and sorted (`data/08_website_liveness_check.csv`):

| Result | Shops | Treatment |
|---|---|---|
| Loads, names the shop or sells food | 3,307 | kept |
| Loads, unclear (holding page, parent company) | 634 | kept |
| Redirects to Facebook or Instagram | 58 | kept |
| Dead: no longer resolves (1,806), an error, parked, or taken over by spam | 3,317 | removed (default) |
| No website in Overture | 4,706 | kept (can't tell) |

A recheck of 40 non-resolving domains one at a time found none resolving. On Brackley's hand-checked entries the filter is partial: of the excluded listings it caught two (domain gone or parked) and would have caught one more only by reading the page title; it missed one whose website still runs for another branch, one business with a working website that isn't a shop open to the public, and three entries with no website; and it wrongly marked one site as parked. *[public edition: details pooled]* Facebook pages can't be checked in bulk (login required; terms forbid scraping).

A **strict** variant (C-strict) keeps only Overture-only shops whose verdict is "loads" (named or unclear) or "redirects to Facebook or Instagram" (3,999 of 12,022), and drops those with a dead website or none (`overture/filter_websites.py`, `cache/overture_live`).

## 4.3 Hand checks

**Brackley (the only town checked shop by shop).** Every independent within five miles was checked by the author against local knowledge, shop websites, Facebook and Instagram (`data/05_brackley_within_5mi_hand_check.csv`, `data/07_supperton_vs_open_data_brackley.csv`). Removed: 9 listings of 8 businesses that had closed, were out of date or weren't shops open to the public (8 from Overture, 1 from the FSA), an FSA café listing duplicating The Old Bakery, an Overture duplicate of a hand-added farm shop, and a second map point for the asparagus stall. *[public edition: the 9 are pooled]* Added or corrected: Old Park Organics (in no source; one day a week), Boycott Farm Shop (hand-added; Overture had it as a butcher), a seasonal asparagus stall, and kinds corrected for Evenley Forge (FSA "Forge Coffee") and Westbury Community Shop (FSA café).

**Five-town spot check** (Brackley, Hexham, Honiton, Godalming, Ludlow; town centres only; T76 before the website filter). Hexham, Honiton, Godalming and Ludlow look right by eye: butchers and bakers hidden under family or company names now count, and Overture adds real shops. One Godalming entry (a community larder tagged as a food bank) was removed by rule. Tally: Brackley's town (as the model defines it: the main cluster plus edge-of-town shops in the same built-up area, the spot-check notes) had 8 Overture-only entries: five in the main cluster and three that joined from the edge. After the full hand check, 2 were real (one shop missed by the FSA, and a seasonal stall placed at the wrong point) and 6 were closed, duplicates, out of date or not shops open to the public. *[public edition: the 6 are within the pooled row of `data/05`, and their distances are left out]* Hexham (2), Honiton (6), Godalming (6) and Ludlow (4) had 18 Overture-only entries between them, all plausible by eye but not checked one by one. *(Version 1's "about two in three look real" was an impression, not a tally; it is withdrawn.)* Of the 3,026 FSA entries given a kind by Overture, 2,859 are butchers, bakers, delis, greengrocers and fishmongers (Section 1.2, claim 6) and 167 other kinds; 135 of the 3,026 are "Other catering premises" or "Farmers/growers", the rest "Retailers – other" or "Manufacturers/packers". A full source-by-kind table wasn't kept and would need a rerun.

**No other town has been cleaned by hand.**

## 4.4 Validation of the gravity model (x-axis)

Each check uses the survey zone's own postcode sectors and weights the model like the survey's sample (`data/06_validation_household_surveys.csv`). Survey figures are in-store main food shop shares (all food shopping for West Northamptonshire). Because the question is about the main food shop, a survey share mostly measures loyalty to the town's supermarkets, not use of its independent shops; the model's figure covers all in-store food spend, so the two are close but not the same measure.

- **West Northamptonshire 2022, Zone 10 (Brackley):** survey 62% (all food; 64% main shop), model 63%. Milton Keynes 5% / 3% against 4%; Towcester 3% against 1%. Zone 10 rests on 102 households, three-quarters from Brackley's own sectors.
- **Herefordshire 2022:** Hereford City 98% against 99%; Hereford Rural 77% against 79%. Market towns under-predicted: Leominster 91 against 69, Ledbury 92 against 71, Ross-on-Wye 86 against 70. Small towns over-predicted: Kington 53 against 79 (Hereford beyond the 15-mile reach), Bromyard 33 against 60.
- **Uttlesford 2023:** Saffron Walden 93 against 68, Great Dunmow 76 against 43, Royston 79 against 65, Haverhill 74 against 66; the Braintree/Chelmsford split right.
- **Vale of White Horse and South Oxfordshire 2022:** Abingdon 89 against 89; Didcot 99 against 88; Henley 92 against 81; Faringdon 66 against 43; Wallingford 47 against 31; Wantage 55 against 61; Thame 30 against 34.
- **Buckinghamshire 2025 (headline only):** Buckingham and Winslow keep 84% locally against the model's 58%; the zone definition wasn't checked. *Left out of the counts below since version 4.1: neither the zone nor what the study counts as local could be checked, so it isn't like-for-like.*

**Sensitivity (not tuning):** a floor-space power of 0.7 or 0.8 barely moves Zone 10; a steeper distance decay (2.25 to 2.5) moves Brackley to 66-67% (away from the survey) and Buckingham towards the Bucks figure (63-68%).

**Reading the checks.** Across the 21 checked zones (Buckingham left out) the model is below the survey for the zone's own town in 13, above in 7 and equal in 1; survey minus model runs from −27 to +33 points, and the errors are large enough to cross the grid's line. The survey shares are in-store, and the grid's 65% of all spend is about 75% in-store; on that basis, 7 of 21 comparisons put survey and model on opposite sides of the line (Kington, Leominster, Ledbury, Ross-on-Wye, Saffron Walden, Great Dunmow, Royston), six of them with the survey higher. So the model tends to under-predict market towns in this sample, but any individual town's "keeps" figure could be out by enough to change its side of the 65% line. Note also that survey zones aren't the same as the model's home areas, so a zone disagreement shows classification risk rather than directly reassigning a town's corner.

**Refinement rounds.** Six fixes were each fitted on the studies together and tested on one left out: road minutes on OS Open Roads, a steeper decay, a flat loyalty bonus for each area's own town, a bonus scaled by listed buildings, a bonus scaled by median age, and a bigger pull for big stores. Each helped some towns but pushed Brackley to 70-72% (against 64%), moved Bishop's Stortford's spend to its villages, or overshot Abingdon and Wantage. None improved most market towns in every study, so the model stays as it is. Across 16 market towns the under-prediction goes moderately with heritage (listed buildings +0.51, price premium +0.46) and barely with age (+0.17) or commuting (+0.09).

**Independent share.** The model gives 2.9% of Zone 10's food spend to independents and markets (7.6% with independents at three times their size); the survey suggests about 1-2%.

---

# 5. Results

## 5.1 Lines, Brackley and corners in each version

From `data/02_headline_lines_and_corners.csv`. Each version's line and corner counts are over its full town list: 564 published towns for A (the counts the live page quotes), 567 side-run towns for B and C.

| Version | Line (m² per 1,000 hh) | Brackley | Brackley's corner | Hidden larder | Local food town | Food commuter town | Supermarket town |
|---|---|---|---|---|---|---|---|
| A. Published, town only (564) | 16 | 26.3 | Hidden larder | 125 | 157 | 164 | 118 |
| B. T76, town only (567) | 40 | 19.5 | Food commuter town | 124 | 156 | 175 | 112 |
| C. T76, five miles (default) | 91.0 | 87.2 | Food commuter town (just under) | 145 | 139 | 154 | 129 |
| C-strict, live websites only | 67.8 | 87.2 | Hidden larder | 148 | 136 | 151 | 132 |
| C-FSA, five miles, FSA name search only | 33.1 | 67.9 | Hidden larder | 149 | 135 | 150 | 133 |

Brackley's x-axis value is 63.2% to 63.8% of all its home area's food spend in every version (72.6% to 73.3% of in-store spend), just left of the 65% line, so only its y-axis position decides between hidden larder and food commuter town. The x-axis figure is itself modelled, and Section 4.4 shows survey-model gaps large enough to cross the line, so Brackley's left-right position is uncertain too, even though the Zone 10 survey agrees closely.

**Why Brackley's town-only figure fell from 26.3 to 19.5:** the published 263 m² counts four FSA entries, two of which are the same premises under old and new names (Caked in Bread and The Old Bakery) and one a community shop that no longer exists. After the hand check, three shops remain (The Old Bakery, Brackley Kitchen Deli, and The Brackley Butcher found by Overture): 195 m².

## 5.2 Town only: A to B

- **Independents in the towns' own centres** (candidate listings) go from 1,476 to 4,239 before the website filter (708 FSA entries with a kind from Overture, 2,055 Overture-only); after the filter and Brackley's checks, from 1,471 to 3,593 in the 559 paired towns (2.4 times). The typical town goes from 2 independents to 6 (before the website filter).
- **The median** goes from 16 to 48 m² per 1,000 households before the website filter, and 40 after it.
- **Ranking:** Spearman rank correlation of space per 1,000 households between A and B is 0.75 before the website filter and 0.78 after it (559 paired towns).
- **Corner changes:** 107 of 559 towns (`data/04_corner_changes_town_only.csv`), mostly up or down (between hidden larder and food commuter town, or local food town and supermarket town). Because the line is relative, a town that gains fewer shops than the middle town can drop. Eight towns join the list and five drop off.
- Holding "keeps" at A's values and changing only the space, 109 towns change corner (before the website filter), so the knock-on effect on spend is small.
- Towns where the name search found nothing move most (Hawes, Sedbergh, Rhayader, Tywyn, Appleby, Dolgellau, Salcombe, Berwick-upon-Tweed, Honiton). Towns rated highly by other studies stay in the top half (Totnes, Ludlow, Penzance, Frome).

## 5.3 Town plus five miles: C

- **Median** 91.0 m² per 1,000 households; in-town share: median 32%, mean 37% (undefined for Barmouth, which has no space within five miles).
- **What changes from B to C** is three things at once: the boundary (town centre to five-mile circle), the denominator (households in the listed patch to households in the circle; Brackley 9,992 to 10,545), and markets (left off in B, stalls as shop-equivalents in C).
- **Spearman rank correlation** of space per 1,000 households between B and C is 0.62 (559 paired towns; 0.66 in the analysis notes, from an earlier cut). 145 of 559 towns are in a different corner in C than in B.
- **Against C-FSA** (five miles, FSA only), 116 towns change corner; C against C-strict, 54.
- **Brackley:** 17 shops (including market stalls), 920 m² across 10,545 households: 87.2 m², more than 47% of towns; 27% of it in the town (the median town has 32%).

**Brackley's shops within five miles** (after the hand check; `data/05`): Brackley Kitchen Deli, The Brackley Butcher, The Old Bakery (in town); Evenley Forge, Barnowl Farm Shop, Mellow Meats, Westbury Community Shop, Glebe Farm Shop, Old Park Organics (1 day in 6), Costow Farm Produce, Boycott Farm Shop, a seasonal asparagus stall; plus the Friday market's five food stalls sized as shops for one day in six.

## 5.4 Sensitivity tests

**Radius** (`data/03_radius_sensitivity.csv`; recomputed for this pack from the committed table, markets left out, "keeps" rounded to 2 decimal places, so up to 4 towns may differ from the run's own corners):

| Radius | Line | Brackley | Brackley beats | Brackley's corner | Towns changing corner vs 5 mi |
|---|---|---|---|---|---|
| 3 mi | 83.6 | 82.2 | 49% | Food commuter | 86 |
| 4 mi | 87.4 | 71.7 | 41% | Food commuter | 52 |
| 5 mi | 87.3 | 81.8 | 46% | Food commuter | 0 |
| 6 mi | 85.9 | 79.8 | 46% | Food commuter | 44 |
| 8 mi | 83.6 | 59.1 | 20% | Food commuter | 98 |
| 10 mi | 82.0 | 61.2 | 23% | Food commuter | 124 |

Beyond six miles Brackley's circle takes in Banbury's, Bicester's and Buckingham's households, so it measures the neighbours as much as Brackley. *Note:* `within_radius.md` in the repository still quotes Brackley at 157 to 182 m² across 3 to 6 miles; those figures predate the hand checks and are out of date. The shape (flat to 6 miles, dropping at 8 and 10) is the same.

**Cleaning choice** (the largest effect on Brackley): line 91 (dead websites out) against 68 (strict: live websites only); 54 of 567 towns change corner between them. Brackley's own figure is the same in both, because its shops were checked by hand. These are two scenarios under stated rules. Both can keep a closed branch of a live business and both miss real shops absent from the sources, so the true line could lie outside the range. *(Version 1 said the truth lies between the two lines; that is withdrawn.)*

**Confidence bar:** raising the Overture-only bar from 0.5 to 0.7 was suggested as a way to remove most of the noise in the spot checks, at the cost of some real shops (two butchers judged real in the spot-check towns are at 0.5). It hasn't been run.

**Market stalls:** counting stalls as shops of their kind (C) rather than leaving markets out (the 5-mile "markets out" column) moves the median from 87.3 to 91.0, and Brackley from 81.8 to 87.2.

**Earlier sensitivity on the published run:** independents at three times their size (side run "heavy independents") adds 15 towns and loses 10 from the town list.

---

# 6. Code and how to rerun

Everything is in `tools/town-catchments/` (Python 3.11+; `requirements.txt` plus `pyarrow` and `rapidfuzz`). Every assumption is in `settings.yaml`; each run writes the settings it used.

```
cd tools/town-catchments
pip install -r requirements.txt pyarrow rapidfuzz
python -I fetch.py            # ~600 MB of open data
python -I towns.py prepare    # tidy into cache/, then match the rates list (sizes)
python -I towns.py run        # national runs, page data       -> version A
python -I towns.py validate   # survey checks
# T76 side run (versions B and C)
python3 -I overture/get_overture.py cache/overture/places_ew.parquet
python3 -I overture/ov_indep.py cache/overture/places_ew.parquet settings.yaml cache/overture
python3 -I overture/match.py . cache/overture cache/overture
python3 -I overture/filter_websites.py ...   # website verdicts -> cache/overture_web
python3 -I overture/side.py .                # side run (settings: t76_side_run)
python3 -I overture/report.py . results/towns_5mi/towns.csv results/full/side_overture cache/overture results/overture_t76
python3 -I overture/patch.py . results/full/side_overture <tmp>                       # five-mile view
python3 -I overture/patch.py . results/full/side_overture <tmp> cache/overture_live  # strict variant
```

The website check itself (`overture/check_websites.py`) needs open internet access to shop websites. The side run is switched on by `t76_side_run` in `settings.yaml` and is off in the main run, so `towns.py run` still reproduces version A exactly. Brackley's hand checks are listed by id in `t76_side_run.independents.overture_drop`, `not_shops` and `extra`.

---

# 7. Conclusions and caveats

## 7.1 As stated on the live page (version A)

- "Brackley is a hidden larder." Brackley keeps about as much of its food shopping as the typical town, but for its size has more independent food shop space than two towns in three. Most of that food goes unnoticed. *(Review: "most of that food goes unnoticed" infers awareness from floor space and spend shares, which this analysis can't measure; proposed for removal.)*
- 20 independent food and drink businesses within five miles (18 on Supperton) and a market every Friday, yet only a few pence of every food pound reaches them. "If Supperton can move a few more pence here, it could work in the 124 other hidden larders like it."
- Where a Brackley food pound goes (model, Brackley's own postcode sectors): Brackley 67p, online 13p, Banbury 7p, Bicester 3p, Buckingham 3p, elsewhere 7p.
- About £41m a year on food and drink for home round Brackley (9,992 households × East Midlands Family Spending average × 52; not adjusted for income); about £400,000 a year more from 1p in every £1.
- Caveats on the page: every town is placed the same way from public records; those miss plenty of small independents; weekly markets aren't counted for any town; covered markets open most days count like shops; for a market town, take the model's "keeps" figures as cautious; no shops are named. *(Review: "take as cautious" overstates the validation; see Section 4.4.)*
- *Page wording changes proposed after review (not yet made; the page changes only when the author agrees and the site is next deployed):* remove "Most of that food goes unnoticed"; replace "for a market town take our figures as cautious" with "checked against 22 council surveys, the model was 10 or more points out in 14 of them, more often too low than too high: for many market towns it underestimates how loyal people are to their own shops"; give the geography beside each food-pound figure ("for households in Zone 10 of the council's survey" / "in Brackley's own postcode sectors"). When the grid moves to version C: "In our five-mile analysis, Brackley has an estimated 87 m² of independent food shop space per 1,000 households. It falls just below the middle town under our default checks, and above it under a stricter website check."

## 7.2 As stated in internal notes and the draft blog notes (versions B and C)

- Most small food businesses are invisible in the data councils and researchers use, so places with a real local food scene can look like food deserts. *(Review: there is no national reference list to measure completeness against, so "most" is not established; to be reworded around what Brackley's checks found.)*
- Adding map data roughly triples the independents we can see, and moves one town in five to a different corner. *(Review: "roughly triples" holds only for candidate listings before the website filter, 1,476 to 4,239; after cleaning it is 2.4 times. To be reworded as "substantially increases the candidate listings".)*
- Whether a town looks like a thriving food town or a supermarket town can turn on data-cleaning choices nobody sees. Brackley's corner depends on whether dead-website shops are removed (line 91) or only live-website shops kept (line 68).
- No single dataset fixes this; the practical answer is open data for the first pass and local knowledge to finish it. A local found 2 real shops and ruled out 9 false ones in an afternoon.
- Caveats in the notes: the figures are early findings from a side run; floor space is estimated (rates list where matched, otherwise the typical size); "a third look doubtful" comes from hand checks in five towns, not a national audit.

## 7.3 Known weaknesses (please tell us if any is understated)

1. **The live page's headline does not survive the T76 cleaning.** On version A Brackley is a hidden larder; on B and C it is a food commuter town, just under the line in C. Part of A's 26 m² is a duplicate and a closed shop.
2. **Only Brackley has been hand-cleaned.** Every other town keeps its doubtful Overture entries, less those with dead websites. That inflates other towns' space and so the line, and Brackley is compared with a line drawn from less-clean data. But hand-checking other towns would also recover shops missing from every source (as it did for Brackley), which would lower the line's inflation or reverse it. **The net bias on Brackley's position has unknown direction.**
3. **But Brackley is also flattered.** Its shops in no source (Old Park Organics), or found only by hand (Boycott, a seasonal asparagus stall), and kind corrections (Evenley Forge, Westbury Community Shop), were added by hand; no other town gets that. Its market is fully known (5 food stalls by kind); other towns' markets are known only if the FSA names them, and then their stalls are assumed (10 stalls of about 70 m²).
4. **Brackley sits on the boundary.** 87 m² against a line between 68 and 91 depending on a cleaning choice. Its corner should be stated as uncertain.
5. **The y-line is relative.** It is the median of each version, so half the towns are above it by construction. A town's corner can change because others gained shops.
6. **The x- and y-axes use different geographies.** "Keeps" is for the home area (nearest-centre OAs within five miles); space in C is for a full five-mile circle that overlaps neighbours. A shop between two towns counts for both.
7. **The x-axis is modelled.** It matches surveys round Brackley and Hereford, but under-predicts most market towns by 10 to 30 points and over-predicts very small towns. Surveys measure the main food shop; the model covers all food spend. Survey zones rest on 16 to 102 interviews.
8. **Floor area is a proxy for offer.** It includes back rooms; 39% to 65% of shops have a measured area depending on source and kind, the rest take a median. A median farm shop (105 m²) and a median butcher (73 m²) are treated as alike per m².
9. **The website filter is partial and unvalidated beyond Brackley.** It can't see Facebook-only businesses, misses closed branches of live businesses, and its accuracy hasn't been measured on a sample outside Brackley.
10. **Stalls, sheds and part-time weights** are judgements, set by hand and only round Brackley, so other towns' stalls are missing.
11. **Spend uses regional averages**, not adjusted for income.
12. **Overlapping documents and figures.** Some numbers in the repository notes predate the final cleaning (the radius figures in `within_radius.md`; 556 vs 559 towns; 112 vs 107 corner changes). This paper uses the committed CSVs.
13. **No uncertainty intervals.** All figures are point estimates.
14. **Conflict of interest.** The author runs Supperton, whose listings were used for the Brackley comparison, and carried out the local checks.
15. **Two denominators for "keeps" (found in review).** The town test uses in-store spend; the grid's x-axis uses all spend, online included. Version 1 described the grid wrongly. Corners are unchanged, but any reader reproducing the grid needs the right definition, and the 65% line is about 75% of in-store spend.
16. **The A and B lines are rounded medians (found in review).** The code rounds the A and B medians to a whole m² (16 and 40) and takes them over each run's full list. Version 1 quoted unrounded medians of the paired towns. Corners are unchanged.
17. **The Brackley directory is both corrector and yardstick.** Supperton's listings supplied hand corrections to the records and are then used to judge how well open data covers Brackley, so the 9-of-10 figure isn't an independent test.
18. **Survey zones aren't home areas.** Agreement for a survey zone doesn't validate a town's grid position, and the survey-model gaps are large enough to move towns across the 65% line.

---

# 8. Specific questions for the reviewer

1. **Comparing a hand-cleaned town with uncleaned towns.** Is it an error (Major) to place hand-cleaned Brackley against a line drawn from towns that weren't cleaned? Given weaknesses 2 and 3 pull in opposite directions, can we say which way the net bias runs, or should we simply report Brackley as "on the boundary, direction unknown"?
2. **Do the headline claims follow from the tables?** In particular claims 4, 6, 8, 9 and 10 in Section 1.2. Is any number wrong or inconsistent with the CSVs?
3. **The five-mile justification.** Is "80% of households within 4.9 miles of their nearest food town" a sound reason for a five-mile counting radius, as worded? Is the stability evidence (Section 5.4) read correctly?
4. **Mixed geographies.** Does using a home-area x-axis with a five-mile-circle y-axis, with overlapping circles, cause an error in any claim, or is it a presentation issue?
5. **The relative line.** Does a median line make any stated claim misleading (for example "more space than two towns in three", or a town "dropping" a corner)?
6. **Website filter.** Is its likely effect on the line described correctly (it removes some but not all false entries, so the true line lies between C and C-strict)? Is "the truth for other towns is between the two lines" a fair statement?
7. **Market stalls and stalls.** Are the C rules (stall as a shop of its kind × days ÷ 6; sheds 15 m² × days ÷ 6 × months ÷ 12) applied consistently, given that only Brackley's market is known in detail and other markets' stalls are assumed?
8. **Independent versus chain.** Does treating businesses with fewer than 8 Overture branches as independent (for example small regional butchers) bias the comparison in a way that changes a finding?
9. **Validation.** Is the conclusion "for a market town with a decent supermarket, read 'keeps' as a lower bound" justified by the 22 survey zones? Does it matter for any corner, given the x-line is at 65%?
10. **Page wording.** Which sentences on the live page (Section 7.1) or in the blog notes (7.2) overstate the evidence, and what is the most defensible wording?
11. **Anything missing from 7.3?**

---

# Appendix A. CSV data dictionary

**`01_towns_all_versions.csv`** (572 rows; one per town). `in_A_and_B` says whether the town is in both A and B (`paired`, 559), only B (8 towns new to the side-run list; their B columns are filled) or only A (5 towns that drop off; their A columns are filled). Medians over the filled A cells (564) and B cells (567) give the A and B lines before rounding. `town`, `county`, `region`; `households_home_area` (households in the listed patch, the A/B denominator); `keeps_home_published`, `keeps_home_t76` (share of all the home area's food spend kept, online included, 0-1; the in-store share is this ÷ 0.87); `A_town_independents`, `A_town_m2_per_1000hh`, `A_town_corner`; `B_town_independents`, `B_town_m2_per_1000hh`, `B_town_corner`; `hh_5mi` (households in the five-mile circle, the C denominator); `C_5mi_shops`, `C_5mi_m2`, `C_5mi_m2_per_1000hh`, `C_in_town_share`, `C_5mi_corner`; `C_strict_live_websites_m2_per_1000hh`, `C_strict_live_websites_corner`; `C_fsa_only_5mi_m2_per_1000hh`, `C_fsa_only_5mi_corner`. Blank where a town isn't in that version. Built for this pack by joining the committed `towns_floor_space.csv` and `towns_within_radius.csv` on town and county.

**`02_headline_lines_and_corners.csv`**: one row per version: the number of towns, the line rule and line, Brackley's figure, the share of towns with less space, Brackley's corner, corner counts.

**`03_radius_sensitivity.csv`**: one row per radius (markets out): line, Brackley's figure, shop count, households, percentile, corner, towns changing corner against five miles, corner counts.

**`04_corner_changes_town_only.csv`**: copied from the repository: A against B, every town that changes corner, joins or drops off.

**`05_brackley_within_5mi_hand_check.csv`**: copied from the repository: every entry within five miles of Brackley before cleaning, with kind, m², miles, source and the hand-check verdict.

**`06_validation_household_surveys.csv`**: survey against model, by zone, with interview counts and notes.

**`07_supperton_vs_open_data_brackley.csv`**: what each open source found round Brackley, and the verdict.

**`08_website_liveness_check.csv`**: website-check outcomes for the 12,022 Overture-only shops.

**`09_floor_area_rules.csv`**: every floor-area rule, its basis and match rate.

**`10_towns_rule_cleaned_5mi.csv`** (version D, added after the review; 566 rows): `town`, `county`; `keeps_home_all_spend` (as `keeps_home_t76`); `households_home_area` (used for "typical for its size"); `households_5mi`, `shops_5mi`, `m2_5mi`, `m2_per_1000hh_5mi`, `in_town_share`; `typical_for_size_m2_per_1000hh` (median on a log scale of the 101 towns nearest in home-area households, smoothed over 41 towns in size order); `pct_of_typical`; `corner_size_adjusted` (the headline corner: line at 100% of typical and 65% of spend); `corner_plain_median_line` (the same with the line at the plain median, 73.6).

**`11_neighbour_hand_checks.csv`** (added after the review): five-mile space per 1,000 households before cleaning, after the hand check and after the rules, for the four neighbouring towns checked by hand, and listing counts. Town totals only.

**`12_rule_clean_counts.csv`** (added after the review): entries dropped or moved by each cleaning rule, the test against the hand-checked towns, and the random check of what's left.

# Appendix B. Supporting analysis on the page: what's on the shelves (context only)

The page also says about 9 in 10 things on a weekly shopping list are sold by an independent within five miles of Brackley (72 of 80; 61 at two or more places), across about 1,400 products at 13 places. The 80-item list was written for the purpose (not an official basket), and generic items were matched to shop product names by pattern, checked by hand. Shelves show what a shop sells, not what's in stock today. It doesn't feed the grid; it's here so the reviewer can see the full page, but it's outside the scope of this review except for page wording.

# Appendix C. Repository files behind this paper

`tools/town-catchments/README.md`; `results/method_note.md`; `results/floor_area_assumptions.md`; `results/summary.md`; `results/check_west_northants.md`, `check_studies.md`, `refine_*.md`; `results/overture_t76/summary.md`, `within_radius.md`, `spot_checks.md`, `supperton_vs_open_data.md` and the CSVs there; `ideas/2026-12-07-shop-counts-overture.md`; `ideas/2026-12-07-towns-page-rethink.md`; `site/towns/index.html`.
