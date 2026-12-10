# Code

Python scripts that rebuild every table in [`../data/`](../data/) from open data. A full run takes about 10 minutes and a few GB of downloads. Run from an empty work folder with a `data/` subfolder: the scripts read and write `data/...`.

```
pip install -r requirements.txt
mkdir -p data/bpe data/ghsl data/geolytix

# 1. Overture places (release 2026-11-18, read straight from Overture's public S3 copy) and localities
export AWS_CA_BUNDLE=...                                               # only if you sit behind a proxy
python3 -I get_places.py fr -5.3 41.3 9.7 51.2 data/places_fr.parquet   # food-ish places only
python3 -I get_places.py en -6.0 49.8 2.0 56.0 data/places_gb.parquet
python3 -I get_places.py ie -10.7 51.3 -5.9 55.5 data/places_ie.parquet
python3 -I get_towns.py data/towns.parquet                              # localities in GB, IE, FR and neighbours

# 2. Independent specialist food shops, the same rules in every country
python3 -I intl_indep.py data/places_fr.parquet data/towns.parquet FR settings.yaml data/indep_fr.parquet
python3 -I intl_indep.py data/places_gb.parquet data/towns.parquet GB settings.yaml data/indep_gb.parquet
python3 -I intl_indep.py data/places_ie.parquet data/towns.parquet IE settings.yaml data/indep_ie.parquet 3   # Ireland: chain = 3+ repeats

# 3. People within 1.5 and 5 miles: Meta's HRSL grid for England and France, read from its public S3 copy
export AWS_NO_SIGN_REQUEST=YES AWS_REGION=us-east-1 GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR
python3 -I town_pop.py
python3 -I compare.py 0.5                                               # England and France, Overture -> data/towns_compare_0.5.csv

# 4. France's official register of shops (Insee BPE 2025, about 170 MB)
curl -sL https://www.insee.fr/fr/statistiques/fichier/8217525/BPE25.parquet -o data/bpe/BPE25.parquet
python3 -I -c "import pandas as pd; b=pd.read_parquet('data/bpe/BPE25.parquet'); b[b.SDOM=='B2'].to_parquet('data/bpe/bpe_food.parquet')"
python3 -I bpe_indep.py data/bpe/bpe_food.parquet data/bpe_indep.parquet
python3 -I bpe_towns.py                                                 # -> data/towns_fr_bpe.csv

# 5. Large supermarkets near the same towns (England: Geolytix Retail Points v49, from geolytix.com, unzipped into data/geolytix/)
python3 -I supermarkets.py                                              # -> data/towns_supermarkets.csv

# 6. Ireland: people from the JRC's GHSL grid (Meta's grid is wrong in Ireland)
curl -sL -o data/ghsl/R3_C18.zip https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_54009_100/V1-0/tiles/GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C18.zip
(cd data/ghsl && unzip -o R3_C18.zip)
python3 -I ghsl_pop.py data/ghsl/GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C18.tif
python3 -I compare_ie.py 0.5 ../data                                    # -> data/towns_ie.csv

# 7. The charts
python3 -I blog_charts.py ../data charts
```

The national figures (`../data/eu_food_firms_per100k.csv`) come from Eurostat's dissemination API, dataset `sbs_ovw_act` (indicator `ENT_NR`, enterprises, 2023; Ireland 2021, because later Irish years have cells withheld for confidentiality) over `demo_pjan` (population on 1 January). England's row is from ONS UK Business Counts 2026 on Nomis (dataset NM_142_1, enterprises) over 58.6 million people. Supermarket businesses (activity 47.11) come from the same two sources.

## What each script does

- `get_places.py`: Overture places, kept only if the category is food-related.
- `get_towns.py`: Overture localities (city, town, village, hamlet), with Overture's population where it has one.
- `intl_indep.py`: the rules from the England towns analysis, the same in every country. A place counts if its Overture category is a specialist food kind (baker, butcher, greengrocer, fishmonger, deli, cheese shop, farm shop). It is left out if it's a chain (a brand, or a distinctive name that repeats 8 or more times in the country; 3 in Ireland, which has a tenth of England's people), closed, clearly not a shop from its name (cafés, caterers, home bakers, wholesalers and so on, in English and French), or a same-name duplicate within 100 m. A place's country is the country of its nearest locality.
- `town_pop.py`: people within 2.4 km (1.5 miles) and 8 km (5 miles) of each town point, from Meta's High Resolution Settlement Layer (30 m).
- `compare.py`: picks free-standing towns: 10,000 to 30,000 people within 1.5 miles, the biggest place within 5 miles, and no more than three times its own people within 5 miles (so not a suburb of a city). Counts independents (Overture confidence 0.5 or more) in town and within 5 miles, by kind, plus chains, and the kinds of shop you'd expect among 10 picked at random (rarefaction).
- `bpe_indep.py`: Insee's BPE 2025 food shops, sorted into the same kinds (bakers from codes 10.71 and 47.24 with bread words, butchers B204, fish B206, greengrocers B208, cheese and delis from B210 by name), chains out by the same repeat rule plus known French chains.
- `bpe_towns.py`: the same 177 French towns counted from the register, beside the Overture count.
- `supermarkets.py`: large food stores within 1.5 and 5 miles (England: Geolytix, 280 m² and over; France: BPE supermarkets and hypermarkets, 400 m² and over).
- `ghsl_pop.py`: people round Irish towns from the JRC's GHS-POP 2020 grid (100 m). It also does Northern Ireland towns (for the free-standing test) and English towns in the same tile, to check it against Meta's grid.
- `compare_ie.py`: the Irish towns, counted exactly as `compare.py` counts England and France.
- `blog_charts.py`: the four charts in [`../charts/`](../charts/).

## Known differences between runs

Overture releases change every month, so a rerun on a later release will give slightly different counts. These tables use release 2026-11-18.
