# Independent food shops in England, France and Ireland: a first comparison

Working note, December 2026. Behind the Yeomanly post "Why does a French town have four times the food shops?". The author isn't a retail geographer or a social scientist, and the analysis was done with the help of AI tools. Everything here is built from free, open data, and the code and tables are in this folder.

## 1. What this note claims

- **C1.** On the official business counts, England has fewer specialist food shop businesses per person than any of the ten EU countries compared: about 31 per 100,000 people, against 103 in France, 65 in Ireland and 191 in Spain.
- **C2.** The gap is in specialist shops and markets, not supermarkets. Supermarket and convenience-store businesses per person are level in England and France (about 50 and 49 per 100,000).
- **C3.** A typical free-standing French town of 10,000 to 30,000 people has about four times as many independent specialist food shops per person in town as a typical English one (16 against 4 per 10,000 people), and nearly three times as many within five miles (11.5 against 4.2). No English town reaches the typical French town.
- **C4.** The gap holds when both countries are counted from the same open data with the same rules (11 against 4 in town), and that version understates France, because the open data finds only about two thirds of France's register.
- **C5.** France has more of nearly every kind of specialist food shop, above all bakers. Because bakers make up about half of French food shops, a random handful of French shops covers slightly fewer kinds than an English handful.
- **C6.** Ireland has about twice England's rate on the official counts (65 against 31 per 100,000), with more butchers per person than France. Town-by-town figures for Ireland aren't reliable yet, because the open data finds well under half of Irish shops.
- **C7.** Within five miles, Beaune (Burgundy) has 62 independent specialist food shops for 35,600 people; Brackley (Northamptonshire) has 10 for 23,800, checked by hand. That's about four times as many per person.

## 2. Data and method

### 2.1 National counts (C1, C2, C6)

- **Source.** Eurostat business statistics by activity (`sbs_ovw_act`, number of enterprises, 2023), over population on 1 January (`demo_pjan`). Ireland's later years have cells withheld for confidentiality, so Ireland uses 2021, its latest complete year. England uses ONS UK Business Counts 2026 (enterprises, from Nomis) over 58.6 million people.
- **What counts as a food shop.** Specialised food retail, activity codes 47.21 (fruit and veg), 47.22 (meat), 47.23 (fish), 47.24 (bread and cakes) and 47.29 (other food, such as cheese shops and delis), plus 10.71 (craft bakers making bread and cakes, where most French bakers are registered) and 10.13 (charcutiers). Drinks shops (47.25) and tobacconists (47.26) are left out.
- **Supermarkets.** Activity 47.11 (retail in non-specialised stores, mostly food): supermarkets, convenience stores and corner shops.
- **Enterprises, not shops.** A chain with a thousand branches counts once. That flatters countries of small independents and undercounts chains. For a question about independents, that's roughly what we want.

### 2.2 Towns (C3, C4, C5, C7)

- **Shops, England and France.** Overture Maps places, release 2026-11-18. A place counts if its Overture category is a specialist food kind (baker, butcher, greengrocer, fishmonger, deli, cheese shop, farm shop) and its confidence score is 0.5 or more. It is left out as a chain if it has a brand or a distinctive name that repeats 8 or more times in the country; as not a shop if its name says so (cafés, caterers, home bakers, wholesalers and the like, with English and French word lists); if Overture marks it closed; or as a duplicate if another place with the same name is within 100 m. These are the rules from the England towns analysis (folder `2026-12-town-food-space`), with French words added so French data gets the same treatment.
- **Shops, France's register.** Insee's Base permanente des équipements 2025 (BPE), which lists every bakery, butcher and so on, typed by Insee, with a location. Sorted into the same kinds (bakers from codes 10.71 and 47.24 with bread words in the name, butchers B204, fish B206, greengrocers B208, cheese and delis from B210 by name), with chains taken out by the same repeat rule plus a list of known French chains.
- **People.** Meta's High Resolution Settlement Layer (30 m grid), summed within 2.4 km (1.5 miles) and 8 km (5 miles) of each town point.
- **Which towns.** Overture localities with 10,000 to 30,000 people within 1.5 miles that are the biggest place within 5 miles and have no more than three times their own population within 5 miles. That leaves free-standing market towns and drops suburbs. 177 French and 136 English towns qualify.
- **Measures.** Independent specialist food shops per 10,000 people, in town (within 1.5 miles) and within 5 miles. Variety is the number of kinds you'd expect among 10 shops picked at random (rarefaction), so towns with more shops don't score higher just for having more.

### 2.3 Ireland (C6)

- **People.** Meta's grid is badly wrong in Ireland (it puts about 83,000 people within 1.5 miles of Kilkenny; the 2022 census town has 27,184). Irish towns use the JRC's GHS-POP 2020 grid (100 m) instead.
- **Chains.** The repeat rule uses 3 repeats, not 8, because Ireland has about a tenth of England's people. It moves 31 shops.
- **Towns.** The same free-standing test, with Northern Ireland towns included as neighbours. 32 towns qualify.

### 2.4 Beaune and Brackley (C7)

Beaune's count is from France's register. Brackley's is the open data checked by hand, shop by shop, during the England towns analysis: of 24 entries on the list within five miles (open data plus two shops added by hand), 12 were real shops trading now, 10 of them specialist food shops (the other two are village shops). The rest were closed, duplicates, out of date or not shops. France's register has no farm shop type, so Beaune's farm shops aren't counted.

## 3. Results

### 3.1 National (C1, C6)

Businesses per 100,000 people (`data/eu_food_firms_per100k.csv`):

| | Food shops | Butchers (47.22) | Bread shops (47.24) | Craft bakers (10.71) | Market traders, food (47.81) |
|---|---|---|---|---|---|
| Spain | 191 | 47 | 41 | 22 | 24 |
| Portugal | 184 | 34 | 12 | 51 | 49 |
| Italy | 164 | 36 | 13 | 41 | 37 |
| France | 103 | 18 | 4 | 53 | 33 |
| Belgium | 100 | 24 | 18 | 33 | 17 |
| Netherlands | 72 | 12 | 7 | 22 | 22 |
| Ireland (2021) | 65 | 19 | 12 | 13 | 4.4 |
| Austria | 59 | 3 | 2 | 21 | 5 |
| Germany | 49 | 4.5 | 6 | 12 | 4 |
| Sweden | 46 | 2 | 14 | 12 | 6 |
| Denmark | 33 | 5.5 | 4 | 9 | 1 |
| England | 31 | 7 | 6.5 | 4 | 2.3 |

### 3.2 Supermarkets (C2)

Supermarket and convenience-store businesses (47.11): France 49, England 50 per 100,000. In the towns, French ones have more large food stores per person, not fewer: a median of 7 within 1.5 miles against 4 (4.2 against 2.3 per 10,000 people), even though France's threshold (400 m²) is higher than England's (280 m²) (`data/towns_supermarkets.csv`). Ireland has about 86 supermarket and convenience businesses per 100,000 (CSO, 2023), probably because many Irish convenience shops are separately owned franchises.

### 3.3 Towns (C3, C4, C5)

Median town (`data/towns_england_france.csv`, `data/towns_france_register.csv`):

| | France, register | France, open data | England, open data | Ireland, open data |
|---|---|---|---|---|
| Towns | 177 | 177 | 136 | 32 |
| People in town / within 5 miles | 15,800 / 34,400 | same | 17,500 / 34,400 | 14,800 / 25,000 |
| Shops in town | 27 | 17 | 7 | 6 |
| Per 10,000 people in town | 16.0 | 10.9 | 4.1 | 4.2 |
| Middle half of towns | 13.4 to 19.7 | 8.8 to 13.9 | 2.6 to 5.9 | 2.9 to 5.4 |
| Per 10,000 people within 5 miles | 11.5 | 8.0 | 4.2 | 3.1 |
| Kinds among 10 random shops | 3.7 | 4.0 | 4.6 | 4.0 |

The highest English town in town is Bridport (15.7), just below the French median. Per 10,000 people within five miles, average town, by kind:

| | France, register | France, open data | England, open data |
|---|---|---|---|
| Bakers | 6.2 | 4.0 | 1.3 |
| Butchers | 2.7 | 1.9 | 1.4 |
| Delis | 1.4 | 0.6 | 0.55 |
| Greengrocers | 0.9 | 0.8 | 0.4 |
| Fishmongers | 0.45 | 0.3 | 0.2 |
| Cheese shops | 0.3 | 0.7 | 0.2 |
| Farm shops | not a register type | 0.2 | 0.6 |

The register files many cheese shops under general "other food" (counted here as delis), so cheese and delis are best read together.

### 3.4 Beaune and Brackley (C7)

`data/beaune_brackley_by_kind.csv`. Within five miles: Beaune 62 (40 bakers, 10 butchers, 5 delis, 3 cheese shops, 3 fishmongers, 1 greengrocer), 17.4 per 10,000 people. Brackley 10 checked by hand (1 baker, 2 butchers, 1 deli, 1 greengrocer, 5 farm shops), 4.2 per 10,000. On the open data alone, the way every other English town is counted, Brackley has 15 within five miles and 10 in town (7.0 per 10,000, England's 81st percentile); several of those are the closed or non-shop listings the hand check took out.

### 3.5 Ireland (C6)

On the open data, Irish towns look much like English ones (4.2 per 10,000 in town, 3.1 within five miles), with Sligo (8.6), Killarney (8.0) and Ennis (7.6) at the top (`data/towns_ireland.csv`). But see Section 4: the open data finds far fewer Irish shops than English ones, so these figures understate Ireland.

## 4. Checks on the data

| Check | Result |
|---|---|
| Open data against France's register, same towns | Overture finds about 67% of the register's shops in town (bakers 64%, butchers 69%, delis 41%) |
| Open data against official counts, England | Overture's shop counts are about the size of the ONS business counts (butchers about 120%, bakers about 150%; Overture counts branches, ONS counts businesses) |
| Open data against official counts, Ireland | Overture finds about 58% of Irish butchers and 31% of bakers; about 40% overall |
| JRC grid against Meta's grid, 225 English towns | median ratio 0.99 (middle half 0.98 to 1.00), in town and within 5 miles |
| JRC grid against the 2022 Irish census, 57 towns | median ratio 0.96; lower for towns that spread beyond 1.5 miles (Ennis 0.71, Athlone 0.62) |
| Hand check, Brackley | 12 of 24 entries within 5 miles were real and trading |

## 5. Known weaknesses

1. **Different shop sources for the headline town comparison.** France uses an official register, England open data. The same-source version (C4) narrows the gap but keeps it large, and the coverage checks suggest the register version is the fairer one. A reviewer may judge otherwise.
2. **English open data isn't cleaned town by town.** Only Brackley was checked by hand. In the England towns analysis, random checks suggested other towns' counts run about 12% high after the rules (between 6% and 19%). That would make England's real figure lower, not higher.
3. **French towns may serve wider areas.** France is more thinly settled, and French towns have more large supermarkets per person too, which suggests people come in from further. That flatters French towns on per-person figures in town. The national figures don't have that problem and still show three times England's rate.
4. **Businesses against shops.** The national figures count enterprises. The UK register leaves out the smallest businesses not registered for VAT or PAYE, which makes England's figure a little low.
5. **Years differ.** Eurostat 2023, Ireland 2021, England 2026, Overture November 2026, BPE 2025.
6. **Variety measure.** Rarefaction at 10 shops. With bread so dominant in France, it says France is slightly less varied, which reads oddly beside "more of every kind". Both are reported.
7. **Free-standing test.** The thresholds (10,000 to 30,000 in town, no more than three times that within five miles) are judgement calls, applied the same way in each country.

## 6. What isn't here

- **Markets.** None of the town figures include markets. Nationally, France has 33 food market traders' businesses per 100,000 people and England 2.3. Beaune's Saturday market has about 180 traders; Brackley's Friday market has 8 to 10 stalls, about 5 of them food.
- **Floor area.** The England towns analysis measures shop floor space from the business rates list. France and Ireland have no free equivalent, so this note compares shop counts per person instead.

## 7. Earlier work

A web search found nothing that compares specialist food shops per person across countries with England included, or town against town with the same rules. The closest is Pettinger, Holdsworth and Gerber (2008), who mapped food shops in Montpellier and Nottingham (bakeries about 58 against 21 per 100,000 people). On why the gap exists: studies of France's 1973 Loi Royer (Burt 1985; Dawson 1976) mostly found it only slowed hypermarkets for a while, and Sadun (LSE Centre for Economic Performance) argued that UK planning rules pushed chains into small town-centre stores, next to the independents they then competed with.

## 8. Questions for the reviewer

1. Is it fair to compare France's register with England's open data for the headline (C3), given the coverage checks in Section 4? Or should the same-source version (C4) be the headline?
2. Do the activity codes chosen for the national figures (Section 2.1) capture specialist food shops fairly in each country, especially bakers, which France mostly registers as craft bakers (10.71)?
3. Does the free-standing town test pick comparable towns in the two countries?
4. Is the Irish population grid swap (Section 2.3) sound, and is the Irish town comparison rightly treated as unreliable?
5. Is the Beaune and Brackley comparison (C7) fair, given that it sets a register count beside a hand-checked count?
6. Is anything claimed in Section 1 not supported by the tables?

## Sources

- Eurostat, Structural business statistics by activity (`sbs_ovw_act`) and population on 1 January (`demo_pjan`). CC BY 4.0.
- Office for National Statistics, UK Business Counts 2026, via Nomis. Open Government Licence v3.0.
- Insee, Base permanente des équipements 2025, geolocated file. Licence Ouverte 2.0. https://www.insee.fr/fr/statistiques/8217525
- Central Statistics Office (Ireland), Census 2022 population of towns (F1015) and Business Demography (BRA31). CC BY 4.0. https://ws.cso.ie
- Overture Maps Foundation, places, release 2026-11-18. CDLA Permissive 2.0.
- Meta and CIESIN, High Resolution Settlement Layer. CC BY 4.0.
- European Commission, Joint Research Centre, GHS-POP R2023A, 2020, 100 m. CC BY 4.0.
- Geolytix, Retail Points v49. Only town counts appear here.
- Pettinger C, Holdsworth M, Gerber M (2008). All under one roof? Differences in food availability and shopping patterns in Southern France and Central England. European Journal of Public Health 18(2). https://academic.oup.com/eurpub/article/18/2/109/450441
- Burt S (1985). The Loi Royer and hypermarket development in France.
- Sadun R. Does planning regulation protect independent retailers? LSE Centre for Economic Performance discussion paper 888.
