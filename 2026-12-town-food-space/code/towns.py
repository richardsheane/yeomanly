"""Town catchments: which food towns, each with a patch round it, cover 80% of people?

    python -I fetch.py          # download the open data into raw/ (once)
    python -I towns.py prepare  # tidy the downloads into cache/ (once per download)
    python -I towns.py check    # the food bar round Brackley, plus the edge cases
    python -I towns.py run      # both runs in settings.yaml, into results/
    python -I towns.py all      # prepare, check and run

Every assumption is in settings.yaml. See README.md.
"""
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date

import numpy as np
import pandas as pd
import yaml
from pyproj import Transformer
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN

HERE = os.path.dirname(os.path.abspath(__file__))
S = yaml.safe_load(open(os.path.join(HERE, "settings.yaml")))
RAW = os.path.join(HERE, S["paths"]["raw"])
CACHE = os.path.join(HERE, S["paths"]["cache"])
RESULTS = os.path.join(HERE, S["paths"]["results"])
FULL = os.path.join(HERE, S["paths"]["full"])
HANDOVER = os.path.join(HERE, S["paths"]["handover"])
TO_BNG = Transformer.from_crs("EPSG:4326", "EPSG:27700", always_xy=True)
TO_WGS = Transformer.from_crs("EPSG:27700", "EPSG:4326", always_xy=True)


def cache(name):
    return os.path.join(CACHE, name)


# ---------------------------------------------------------------- prepare ---

def prepare():
    os.makedirs(CACHE, exist_ok=True)

    # Output Areas: centroid, people, households, region, built-up area.
    cen = pd.read_json(os.path.join(RAW, "oa_centroids.jsonl"), lines=True).rename(columns={"CODE": "oa"})[["oa", "x", "y"]]
    lu = pd.read_json(os.path.join(RAW, "oa_bua_region.jsonl"), lines=True).rename(columns={
        "OA21CD": "oa", "BUA22CD": "bua", "BUA22NM": "bua_name", "LAD22NM": "lad", "RGN22CD": "region", "RGN22NM": "region_name"})
    pop = pd.read_csv(glob.glob(os.path.join(RAW, "ts001", "*ts001-oa.csv"))[0])
    pop = pop.rename(columns={"geography code": "oa", "Residence type: Total; measures: Value": "people"})[["oa", "people"]]
    hh = pd.read_csv(glob.glob(os.path.join(RAW, "ts041", "*ts041-oa.csv"))[0])
    hh = hh.rename(columns={"geography code": "oa", hh.columns[3]: "households"})[["oa", "households"]]
    oa = cen.merge(pop, on="oa").merge(hh, on="oa").merge(lu, on="oa", how="left")
    assert len(oa) == len(cen) == 188880, len(oa)
    bua_pop = oa.groupby("bua")["people"].sum().rename("bua_people")
    oa = oa.merge(bua_pop, left_on="bua", right_index=True, how="left")
    # 2011 built-up areas keep conurbations whole (Greater Manchester is one), so they decide what's a city.
    from shapely.geometry import shape
    from shapely import STRtree, points
    gj = json.load(open(os.path.join(RAW, "bua2011.geojson")))
    polys = [shape(f["geometry"]) for f in gj["features"]]
    tree = STRtree(polys)
    pi, gi = tree.query(points(oa.x.values, oa.y.values), predicate="within")
    oa["bua11"], oa["bua11_name"] = None, None
    oa.loc[oa.index[pi], "bua11"] = [gj["features"][g]["properties"]["BUA11CD"] for g in gi]
    oa.loc[oa.index[pi], "bua11_name"] = [gj["features"][g]["properties"]["BUA11NM"] for g in gi]
    oa = oa.merge(oa.groupby("bua11")["people"].sum().rename("bua11_people"), left_on="bua11", right_index=True, how="left")
    oa.to_parquet(cache("oa.parquet"))
    print(f"Output Areas: {len(oa):,}, {oa.people.sum():,} people, {oa.households.sum():,} households")

    # OS Open Names: populated places in England and Wales.
    hdr = pd.read_csv(os.path.join(RAW, "opname", "Doc", "OS_Open_Names_Header.csv"), encoding="utf-8-sig").columns
    want = set(S["naming"]["town_types"]) | set(S["naming"]["village_types"]) | {"Other Settlement"}
    parts = []
    for f in sorted(glob.glob(os.path.join(RAW, "opname", "Data", "*.csv"))):
        d = pd.read_csv(f, header=None, names=hdr, encoding="utf-8-sig", low_memory=False,
                        usecols=["ID", "NAME1", "NAME2", "TYPE", "LOCAL_TYPE", "GEOMETRY_X", "GEOMETRY_Y",
                                 "DISTRICT_BOROUGH", "COUNTY_UNITARY", "REGION", "COUNTRY"])
        parts.append(d[(d.TYPE == "populatedPlace") & d.LOCAL_TYPE.isin(want) & d.COUNTRY.isin(["England", "Wales"])])
    names = pd.concat(parts).rename(columns={"NAME1": "name", "NAME2": "name2", "LOCAL_TYPE": "kind",
                                             "GEOMETRY_X": "x", "GEOMETRY_Y": "y", "DISTRICT_BOROUGH": "district",
                                             "COUNTY_UNITARY": "county", "REGION": "region_name", "COUNTRY": "country"})
    names = names.drop(columns=["TYPE"]).drop_duplicates("ID")
    names.to_parquet(cache("names.parquet"))
    print("Open Names:", names.kind.value_counts().to_dict())

    # FSA food hygiene ratings: every business with a position.
    rows = []
    for f in sorted(glob.glob(os.path.join(RAW, "fsa", "FHRS*.xml"))):
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            print("  couldn't read", os.path.basename(f))
            continue
        for e in root.iter("EstablishmentDetail"):
            g = lambda t: (e.findtext(t) or "").strip()
            lon, lat = e.findtext("Geocode/Longitude"), e.findtext("Geocode/Latitude")
            rows.append((g("FHRSID"), g("BusinessName"), g("BusinessType"), g("PostCode"), g("LocalAuthorityName"),
                         float(lon) if lon else np.nan, float(lat) if lat else np.nan))
    fsa = pd.DataFrame(rows, columns=["fhrsid", "name", "type", "postcode", "council", "lon", "lat"])
    fsa["type"] = fsa["type"].str.replace("–", "-")
    ok = fsa.lon.notna() & (fsa.lon != 0)
    fsa.loc[ok, "x"], fsa.loc[ok, "y"] = TO_BNG.transform(fsa.lon[ok].values, fsa.lat[ok].values)
    fsa["placed_by"] = np.where(ok, "fsa", "")
    # No geocode but a postcode: use the postcode's position from OS Code-Point Open.
    cp = pd.concat(pd.read_csv(f, header=None, usecols=[0, 2, 3], names=["pc", "e", "n"])
                   for f in glob.glob(os.path.join(RAW, "codepo", "Data", "CSV", "*.csv")))
    cp = cp.assign(key=cp.pc.str.replace(" ", "").str.upper()).set_index("key")
    key = fsa.postcode.str.replace(" ", "").str.upper()
    fill = ~ok & key.isin(cp.index)
    fsa.loc[fill, "x"] = cp.e.reindex(key[fill]).values
    fsa.loc[fill, "y"] = cp.n.reindex(key[fill]).values
    fsa.loc[fill, "placed_by"] = "postcode"
    ok = fsa.x.notna()
    fsa.to_parquet(cache("fsa.parquet"))
    print(f"FSA: {len(fsa):,} businesses, {ok.sum():,} with a position; types:")
    print(fsa.type.value_counts().head(20).to_string())

    # Geolytix Retail Points: grocery stores with size bands (England and Wales by grid ref).
    g = pd.read_csv(glob.glob(os.path.join(RAW, "geolytix", "*.csv"))[0])
    g = g.rename(columns={"bng_e": "x", "bng_n": "y"})[["id", "retailer", "fascia", "store_name", "town", "postcode", "size_band", "x", "y"]]
    g.to_parquet(cache("stores.parquet"))
    print(f"Geolytix: {len(g):,} stores")

    # Family Spending: weekly £ per household on food and drink to have at home, by region.
    import openpyxl
    ws = openpyxl.load_workbook(os.path.join(RAW, "family_spending_wb3.xlsx"), read_only=True, data_only=True)["A35"]
    rows = list(ws.iter_rows(values_only=True))
    codes_row = next(r for r in rows if "E12000001" in [str(c) for c in r])
    cols = {str(c): i for i, c in enumerate(codes_row) if c and re.match(r"^[EWSNK]\d{8}$", str(c))}
    def line(code):
        r = next(r for r in rows if r[0] is not None and str(r[0]).strip() == code)
        return {k: float(str(r[i]).rstrip("~").replace(",", "")) for k, i in cols.items()}
    spend = pd.DataFrame({"food_nonalc": line("1"), "alcohol": line("2.1")})
    spend.index.name = "region"
    spend.to_csv(cache("spend_weekly.csv"))
    print("Weekly spend per household (£):")
    print(spend.loc[[c for c in spend.index if c[0] in "EW"]].to_string())


def prepare_overlays():
    """Stage 1b: per Output Area census, income, deprivation and parish; FSA approved establishments."""
    oa = pd.read_parquet(cache("oa.parquet"))[["oa"]]
    t3 = pd.read_csv(glob.glob(os.path.join(RAW, "ts003", "*ts003-oa.csv"))[0])
    kids = [c for c in t3.columns if "ependent children" in c and "non-dependent" not in c]
    x = pd.DataFrame({"oa": t3["geography code"], "hh_total": t3[t3.columns[3]], "hh_children": t3[kids].sum(axis=1)})
    t7 = pd.read_csv(glob.glob(os.path.join(RAW, "ts007a", "*ts007a-oa.csv"))[0])
    a = t7.columns
    x = x.merge(pd.DataFrame({"oa": t7["geography code"], "age_total": t7[a[3]],
                              "age_under15": t7[[c for c in a if re.search(r"4 years and under|5 to 9|10 to 14", c)]].sum(axis=1),
                              "age_65plus": t7[[c for c in a if re.search(r"6[5-9] |7\d |8\d |85 years", c)]].sum(axis=1)}), on="oa")
    lu = pd.read_json(os.path.join(RAW, "oa_lsoa_msoa.jsonl"), lines=True).rename(columns={"OA21CD": "oa", "LSOA21CD": "lsoa", "MSOA21CD": "msoa"})
    par = pd.read_json(os.path.join(RAW, "oa_parish.jsonl"), lines=True).rename(columns={"OA21CD": "oa", "PARNCP25CD": "parish", "PARNCP25NM": "parish_name"})
    x = x.merge(lu[["oa", "lsoa", "msoa"]], on="oa").merge(par[["oa", "parish", "parish_name"]], on="oa", how="left")
    import openpyxl
    ws = openpyxl.load_workbook(os.path.join(RAW, "income_msoa.xlsx"), read_only=True)["Net income before housing costs"]
    rows = list(ws.iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r[0] == "MSOA code")
    inc = pd.DataFrame(rows[h + 1:], columns=rows[h])[["MSOA code", rows[h][6]]]
    inc.columns = ["msoa", "income_bhc"]
    x = x.merge(inc, on="msoa", how="left")
    imd = pd.read_csv(os.path.join(RAW, "imd2025.csv"))
    imd = imd.iloc[:, [0, 4, 6]]
    imd.columns = ["lsoa", "imd_score", "imd_decile"]
    x = x.merge(imd, on="lsoa", how="left")
    x = oa.merge(x, on="oa", how="left")
    x.to_parquet(cache("oa_extra.parquet"))
    print(f"Overlays per Output Area: {len(x):,}; income for {x.income_bhc.notna().mean():.0%}, deprivation for {x.imd_score.notna().mean():.0%} (England only)")

    ap = pd.read_csv(os.path.join(RAW, "fsa_approved.csv"), skiprows=1, low_memory=False, encoding="latin-1")
    ap = ap[ap.Country.isin(["England", "Wales"])].copy()
    cp = pd.concat(pd.read_csv(f, header=None, usecols=[0, 2, 3], names=["pc", "e", "n"])
                   for f in glob.glob(os.path.join(RAW, "codepo", "Data", "CSV", "*.csv")))
    cp = cp.assign(key=cp.pc.str.replace(" ", "").str.upper()).set_index("key")
    key = ap.Postcode.fillna("").str.replace(" ", "").str.upper()
    ap["x"] = ap.X.where(ap.X.notna(), cp.e.reindex(key).values)
    ap["y"] = ap.Y.where(ap.Y.notna(), cp.n.reindex(key).values)
    ap["kind"] = np.select([ap.Slaughterhouse.notna(), ap.Cutting_Plant.notna(), ap.filter(like="Raw_milk").notna().any(axis=1),
                            ap.Packing_Centre.notna() | ap.filter(like="Eggs").notna().any(axis=1)],
                           ["abattoir", "cutting plant", "dairy", "egg packer"], "other")
    ap = ap[ap.x.notna()][["AppNo", "TradingName", "kind", "x", "y"]]
    ap.to_parquet(cache("approved.parquet"))
    print("FSA approved establishments placed:", ap.kind.value_counts().to_dict())


def _norm_pc(s):
    return s.fillna("").astype(str).str.replace(" ", "").str.upper()


def _numbers(s):
    """House or unit numbers in an address line: '40-42' gives {'40', '42', '40-42'}."""
    out = set()
    for m in re.finditer(r"\d+[A-Z]?(?:\s*-\s*\d+[A-Z]?)?", str(s).upper()):
        t = m.group(0).replace(" ", "")
        out.add(t)
        out.update(t.split("-"))
    return out


def prepare_sizes():
    """Floor areas from the Valuation Office rating list (2026), matched to supermarkets and independents by address."""
    sz = S["sizes"]
    keep_scat = set(sz["voa_scat"])
    f = glob.glob(os.path.join(RAW, "voa_smv_2026", "*summaryvaluations*.csv"))[0]
    rows = []
    with open(f, encoding="latin-1") as fh:
        for line in fh:
            if not line.startswith("01*"):
                continue
            p = line.rstrip("\n").split("*")
            if p[26] not in keep_scat:
                continue
            try:
                area = float(p[16])
            except ValueError:
                continue
            # text: the occupier and the number or building name (not the street or town, so a shop called
            # "Brackley Kitchen" doesn't match every shop in Brackley).
            rows.append((p[2], p[4], p[5], " ".join(x for x in p[4:9] if x), p[13], p[15], area, p[26]))
    voa = pd.DataFrame(rows, columns=["uarn", "firm", "number", "text", "postcode", "desc", "area", "scat"])
    voa["text"] = voa.text.str.upper()
    voa["pc"] = _norm_pc(voa.postcode)
    cp = pd.concat(pd.read_csv(x, header=None, usecols=[0, 2, 3], names=["pc", "e", "n"])
                   for x in glob.glob(os.path.join(RAW, "codepo", "Data", "CSV", "*.csv")))
    cp = cp.assign(pc=_norm_pc(cp.pc)).drop_duplicates("pc").set_index("pc")
    voa["x"], voa["y"] = cp.e.reindex(voa.pc).values, cp.n.reindex(voa.pc).values
    voa.to_parquet(cache("voa.parquet"))
    print(f"Rating list: {len(voa):,} shops and stores kept (SCAT {', '.join(sorted(keep_scat))})")
    by_pc = {k: g for k, g in voa.groupby("pc")}

    # Supermarkets: same postcode (or within supermarket_search_m) and the retailer's name in the entry.
    st = pd.read_parquet(cache("stores.parquet"))
    words = sz["retailer_words"]
    big = set(sz["supermarket_scat"])
    vxy = voa[voa.x.notna()].reset_index(drop=True)
    vtree = cKDTree(vxy[["x", "y"]].values)
    lo_hi = sz["band_range_m2"]
    got, how = np.full(len(st), np.nan), np.empty(len(st), object)
    for n, r in enumerate(st.itertuples()):
        ws = words.get(r.retailer, [r.retailer.upper()])
        lo, hi = lo_hi[r.size_band]
        ok = lambda a: lo * sz["band_slack"][0] <= a <= hi * sz["band_slack"][1]
        cand = by_pc.get(str(r.postcode).replace(" ", "").upper())
        named = None
        if cand is not None:
            named = cand[cand.text.str.contains("|".join(re.escape(w) for w in ws))]
        named = named[named.area.apply(ok)] if named is not None and len(named) else named
        if named is not None and len(named):
            got[n], how[n] = named.area.max(), "name"
            continue
        near = vxy.iloc[vtree.query_ball_point([r.x, r.y], sz["supermarket_search_m"])]
        near = near[near.text.str.contains("|".join(re.escape(w) for w in ws)) & near.area.apply(ok)]
        if len(near):      # the nearest named entry (rating list postcodes can be a street away)
            got[n], how[n] = near.area.iloc[int(np.argmin(np.hypot(near.x - r.x, near.y - r.y)))], "name, nearby"
            continue
        if cand is not None:
            b = cand[cand.scat.isin(big if r.size_band != "< 3,013 ft2 (280m2)" else {"106"}) & cand.area.apply(ok)]
            if len(b) == 1:
                got[n], how[n] = b.area.iloc[0], "only food store in postcode"
    st["voa_m2"], st["voa_match"] = got, how
    grp = st.retailer.map(sz.get("retailer_groups", {})).fillna(st.retailer)
    med_rb = st.groupby([grp, st.size_band]).voa_m2.transform("median")
    med_b = st.groupby("size_band").voa_m2.transform("median")
    st["m2"] = st.voa_m2.fillna(med_rb).fillna(med_b)
    st["m2_source"] = np.where(st.voa_m2.notna(), "rating list", np.where(med_rb.notna(), "median for retailer and band", "median for band"))
    st[["id", "voa_m2", "voa_match", "m2", "m2_source"]].to_parquet(cache("store_sizes.parquet"))
    print(f"Supermarkets matched to the rating list: {st.voa_m2.notna().mean():.0%} of {len(st):,}")
    print(st.assign(matched=st.voa_m2.notna()).groupby("size_band").agg(matched=("matched", "mean"), median_m2=("voa_m2", "median"), n=("id", "size")).to_string())

    # Independents: FSA address, same postcode, then house number or a word of the name, or the only shop there.
    fsa = pd.read_parquet(cache("fsa.parquet"))
    fsa = fsa[fsa.x.notna()].copy()
    fsa["indep"] = classify_independents(fsa)
    ind = fsa[fsa.indep != ""].copy()
    want = set(ind.fhrsid)
    addr = {}
    for xf in sorted(glob.glob(os.path.join(RAW, "fsa", "FHRS*.xml"))):
        try:
            root = ET.parse(xf).getroot()
        except ET.ParseError:
            continue
        for e in root.iter("EstablishmentDetail"):
            i = (e.findtext("FHRSID") or "").strip()
            if i in want:
                addr[i] = " ".join((e.findtext(f"AddressLine{k}") or "").strip() for k in range(1, 5)).upper()
    ind["address"] = ind.fhrsid.map(addr).fillna("")
    shop_scat = set(sz["shop_scat"])
    stop = set(sz["name_stop_words"])
    res = []
    for r in ind.itertuples():
        cand = by_pc.get(str(r.postcode).replace(" ", "").upper())
        area, m = np.nan, ""
        if cand is not None:
            cand = cand[cand.scat.isin(shop_scat) & cand.area.between(*sz["independent_range_m2"])]
        if cand is not None and len(cand):
            toks = [t for t in re.findall(r"[A-Z']{4,}", r.name.upper()) if t not in stop]
            nm = cand[cand.text.apply(lambda t: any(re.search(rf"\b{re.escape(w)}\b", t) for w in toks))] if toks else cand.iloc[:0]
            first = re.match(r"\s*(?:UNIT\s+)?(\d+[A-Z]?(?:-\d+[A-Z]?)?)\b", r.address)
            num = cand[cand.number.apply(lambda s: first is not None and first.group(1) in _numbers(s))] if first else cand.iloc[:0]
            if len(nm):
                area, m = nm.area.iloc[0], "name"
            elif len(num) == 1:
                area, m = num.area.iloc[0], "number"
            elif len(cand) == 1:
                area, m = cand.area.iloc[0], "only shop in postcode"
        res.append((area, m))
    ind["voa_m2"] = [a for a, _ in res]
    ind["voa_match"] = [m for _, m in res]
    med = ind.groupby("indep").voa_m2.median()
    ind["m2"] = ind.voa_m2.fillna(ind.indep.map(med))
    ind["m2_source"] = np.where(ind.voa_m2.notna(), "rating list", "median for its kind")
    ind[["fhrsid", "name", "postcode", "indep", "address", "voa_m2", "voa_match", "m2", "m2_source"]].to_parquet(cache("indep_sizes.parquet"))
    tab = ind.groupby("indep").agg(shops=("fhrsid", "size"), matched=("voa_m2", lambda s: s.notna().mean()),
                                   median_m2=("voa_m2", "median"), p25=("voa_m2", lambda s: s.quantile(0.25)),
                                   p75=("voa_m2", lambda s: s.quantile(0.75)))
    print("Independents matched to the rating list:")
    print(tab.round(2).to_string())


def prepare_categories():
    """Slices of food and drink spend (England), from Family Spending table A35."""
    import openpyxl
    ws = openpyxl.load_workbook(os.path.join(RAW, "family_spending_wb3.xlsx"), read_only=True, data_only=True)["A35"]
    rows = list(ws.iter_rows(values_only=True))
    codes_row = next(r for r in rows if "E92000001" in [str(c) for c in r])
    col = [str(c) for c in codes_row].index("E92000001")
    val = {}
    for r in rows:
        code = next((str(x).strip() for x in r[:2] if x is not None and re.match(r"^\d+(\.\d+)*$", str(x).strip())), None)
        if code and code not in val and r[col] is not None:
            try:
                val[code] = float(str(r[col]).rstrip("~").replace(",", ""))
            except ValueError:
                continue
    w = {g: sum(val[k] for k in ks) for g, ks in S["categories"]["lines"].items()}
    tot = sum(w.values())
    out = pd.DataFrame({"weekly_gbp": w, "slice": {g: v / tot for g, v in w.items()}})
    out.index.name = "category"
    out.to_csv(cache("category_slices.csv"))
    print("Slices of food and drink spend (England, Family Spending A35):")
    print(out.round(3).to_string())


def load():
    return (pd.read_parquet(cache("oa.parquet")), pd.read_parquet(cache("names.parquet")),
            pd.read_parquet(cache("fsa.parquet")), pd.read_parquet(cache("stores.parquet")),
            pd.read_csv(cache("spend_weekly.csv"), index_col=0))


# ---------------------------------------------------------------- centres ---

def word_match(names, words):
    pat = re.compile(r"(?<![a-z])(?:" + "|".join(re.escape(w.lower()) for w in words) + r")(?![a-z])")
    return names.str.lower().str.contains(pat)


def classify_independents(fsa):
    """Label each FSA shop with its kind of independent, or ''."""
    cfg = S["independents"]
    shop = fsa[fsa.type.isin(cfg["types"])]
    excluded = word_match(shop.name, cfg["exclude"]) | shop.name.str.lower().str.contains(
        "|".join(re.escape(w) for w in ["greggs", "tesco", "sainsbury", "co-op", "m&s"]))
    chains = shop.name.str.lower().str.contains("|".join(re.escape(w) for w in ["greggs", "tesco", "sainsbury", "co-op", "m&s"]))
    excluded = (excluded & ~word_match(shop.name, cfg.get("keep_despite_exclude", []))) | chains
    kind = pd.Series("", index=fsa.index)
    for k, words in cfg["words"].items():
        hit = word_match(shop.name, words) & ~excluded
        kind.loc[hit[hit].index] = kind.loc[hit[hit].index].where(kind.loc[hit[hit].index] != "", k)
    for key, k in (cfg.get("known") or {}).items():
        nm, pc = key.split("|")
        kind[(fsa.name.str.lower() == nm.lower()) & (fsa.postcode.str.replace(" ", "") == pc.replace(" ", ""))] = k
    ov = overture_files()
    if ov is not None:   # T76: FSA entries matched to an Overture independent take its kind (a kind from the name wins)
        hit = fsa.fhrsid.map(dict(zip(ov[0].fhrsid, ov[0].kind)))
        kind = kind.where((kind != "") | hit.isna(), hit)
    for key in cfg.get("not_shops") or []:   # checked by hand: closed, duplicates, not food shops
        nm, pc = key.split("|")
        kind[(fsa.name.str.lower() == nm.lower()) & (fsa.postcode.str.replace(" ", "") == pc.replace(" ", ""))] = ""
    return kind


def overture_files():
    """T76 (off unless independents.overture names a folder): (FSA entries with a kind from Overture, Overture-only
    shops), made by overture.py."""
    d = S["independents"].get("overture")
    if not d:
        return None
    d = os.path.join(HERE, d)
    return pd.read_parquet(os.path.join(d, "fsa_kinds.parquet")), pd.read_parquet(os.path.join(d, "overture_only.parquet"))


def oa_spend(oa, spend):
    """Yearly spend on food and drink at home for each Output Area (its region's weekly figure)."""
    w = S["spend"]["weeks_per_year"]
    out = {}
    for col in ["food_nonalc", "alcohol"]:
        out[col] = (oa.households * oa.region.map(spend[col]).fillna(spend.loc["E92000001", col]) * w).values
    out["total"] = out["food_nonalc"] + out["alcohol"]
    return out


_CITY = {}


def city_oa(oa):
    """True for Output Areas inside a city: a built-up area with more people than the city line.
    With basis bua2011, an area also counts if most people in its 2022 built-up area live in a 2011 city
    (this catches retail parks and estates built on a city's edge since 2011)."""
    key = (id(oa), S["cities"]["basis"], S["cities"]["min_bua_population"])
    if key in _CITY:
        return _CITY[key]
    line = S["cities"]["min_bua_population"]
    if S["cities"]["basis"] == "bua2022":
        out = oa.bua_people.fillna(0).values > line
    else:
        inside = oa.bua11_people.fillna(0).values > line
        share = pd.Series(inside * oa.people.values).groupby(oa.bua.values).sum() / oa.groupby("bua").people.sum()
        mostly = oa.bua.map(share).fillna(0).values > S["cities"].get("bua2022_majority", 0.5)
        out = inside | mostly
    _CITY[key] = out
    return out


class Union:
    def __init__(self, n):
        self.p = np.arange(n)

    def find(self, i):
        while self.p[i] != i:
            self.p[i] = self.p[self.p[i]]
            i = self.p[i]
        return i

    def join(self, a, b):
        a, b = self.find(a), self.find(b)
        if a != b:
            self.p[max(a, b)] = min(a, b)


def _postcode_xy(postcodes):
    cp = pd.concat(pd.read_csv(x, header=None, usecols=[0, 2, 3], names=["pc", "e", "n"])
                   for x in glob.glob(os.path.join(RAW, "codepo", "Data", "CSV", "*.csv")))
    cp = cp.assign(pc=_norm_pc(cp.pc)).drop_duplicates("pc").set_index("pc")
    key = _norm_pc(pd.Series(postcodes))
    return cp.e.reindex(key).values, cp.n.reindex(key).values


def categories():
    """[(slice, share of spend)]: the slices the gravity model runs over (one slice of 1.0 if categories are off)."""
    if not S["categories"]["enabled"]:
        return [("all", 1.0)]
    sl = pd.read_csv(cache("category_slices.csv"), index_col=0)["slice"]
    return list(sl.items())


def kind_slices(kind):
    """How a shop of this kind spreads its floor area over the slices: {slice: fraction}."""
    cats = dict(categories())
    if "all" in cats:
        return {"all": 1.0}
    gs = [g for g in S["categories"]["kinds"].get(kind, []) if g in cats] or list(cats)
    tot = sum(cats[g] for g in gs)
    return {g: cats[g] / tot for g in gs}


def store_m2(st):
    """Each Geolytix store's floor area: the rating list (prepared by towns.py sizes), else its band middle."""
    band = st.size_band.map(S["attractiveness"]["band_m2"]).fillna(140)
    if S["sizes"]["use_rating_list"] and os.path.exists(cache("store_sizes.parquet")):
        m = pd.read_parquet(cache("store_sizes.parquet")).set_index("id").m2
        return st.id.map(m).fillna(band).values
    return band.values


def market_m2(name, stalls=None, days=None, kind=None, med=None):
    """A market's food floor area: stalls x stall size x days a week / 6. markets.stall_m2 is a number, or "shop": each
    stall counts as a shop of its kind (the median rating-list size; the middle of the food kinds if the kind is unknown)."""
    mk = S["markets"]
    daily = word_match(pd.Series([name]), mk["daily_words"]).iloc[0]
    stalls = stalls if stalls is not None else (mk["daily"]["food_stalls"] if daily else mk["default_food_stalls"])
    days = days if days is not None else (mk["daily"]["days_per_week"] if daily else mk["default_days_per_week"])
    per = mk["stall_m2"]
    if per == "shop":
        med = med or {}
        food = [med[k] for k in ("butcher", "baker", "greengrocer", "fishmonger", "cheese", "deli") if k in med]
        per = med.get(kind) if kind in med else (float(np.median(food)) if food else 70.0)
    return stalls * per * days / 6


def indep_medians(fsa_indep):
    """Median rating-list area for each kind of independent (from the shops matched), with fallbacks."""
    med = dict(S["sizes"]["fallback_m2"])
    if S["sizes"]["use_rating_list"] and os.path.exists(cache("indep_sizes.parquet")):
        sz = pd.read_parquet(cache("indep_sizes.parquet")).set_index("fhrsid").voa_m2
        v = fsa_indep.fhrsid.map(sz)
        med.update(v.groupby(fsa_indep.indep).median().dropna().to_dict())
        return med, v
    return med, pd.Series(np.nan, index=fsa_indep.index)


def set_attractiveness(c, multiplier=None):
    """Attractiveness per slice: supermarket floor spread over every slice by its share of spend, plus each
    independent's and market stall's area over the slices it sells (times independent_size_multiplier)."""
    mult = S["attractiveness"]["independent_size_multiplier"] if multiplier is None else multiplier
    c = c.copy()
    tot_ind = 0
    for g, s in categories():
        ind = c.get(f"ind_m2_{g}", 0) * mult
        c[f"ind_{g}"] = ind
        c[f"att_{g}"] = c.floor_m2 * s + ind
        tot_ind = tot_ind + ind
    c["indep_m2"] = tot_ind
    c["attractiveness"] = c.floor_m2 + tot_ind
    tc_att = c.tc_floor_m2 + c.tc_indep_m2 * mult
    c["town_centre_share"] = np.where(c.attractiveness > 0, tc_att / c.attractiveness.clip(lower=1), 0)
    return c


def find_centres(oa, names, fsa, stores, what_if=(), extra_places=()):
    """Clusters of food shops, merged into centres, with their stores, independents, attractiveness and offer."""
    cc, mg, bar, att = S["clusters"], S["merge"], S["food_bar"], S["attractiveness"]
    city_line = S["cities"]["min_bua_population"]
    fsa = fsa[fsa.x.notna()].copy()
    fsa["indep"] = classify_independents(fsa)
    fsa["market"] = word_match(fsa.name, S["independents"]["market_words"])
    # Sizes: rating-list area for independents (median for their kind if unmatched); markets by their stalls.
    isind = fsa.indep != ""
    med, voa = indep_medians(fsa[isind])
    fsa["m2"] = 0.0
    fsa.loc[fsa.market, "m2"] = [market_m2(n, med=med) for n in fsa.name[fsa.market]]
    ov = overture_files()
    if ov is not None:   # T76: rating-list sizes found for the FSA entries that took a kind from Overture
        voa = voa.fillna(fsa.loc[isind, "fhrsid"].map(ov[0].dropna(subset=["voa_m2"]).set_index("fhrsid").voa_m2))
    fsa.loc[isind, "m2"] = voa.fillna(fsa.loc[isind, "indep"].map(med)).values
    fsa["kind"] = np.where(isind, fsa.indep, np.where(fsa.market, "market", ""))
    # Independents and markets checked by hand, not in the FSA data: a market is one row per kind of food stall.
    # A stall (a shed or roadside stall) gives its own size_m2; a seasonal one counts for season_months / 12 of it.
    extra = [{"fhrsid": f"extra:{e['name']}", "name": e["name"], "type": "extra", "postcode": e["postcode"], "indep": e["kind"],
              "market": False, "kind": e["kind"],
              "m2": e.get("size_m2", med.get(e["kind"], 40)) * e.get("days_per_week", 6) / 6 * e.get("season_months", 12) / 12}
             for e in S["independents"].get("extra") or []]
    extra += [{"fhrsid": f"extra:{m['name']}:{k}", "name": m["name"], "type": "extra", "postcode": m["postcode"], "indep": k,
               "market": True, "kind": k, "m2": market_m2(m["name"], n, m.get("days_per_week"), kind=k, med=med)}
              for m in S["markets"].get("extra") or [] for k, n in m["stalls"].items()]
    if extra:
        xd = pd.DataFrame(extra)
        xd["x"], xd["y"] = _postcode_xy(xd.postcode)
        fsa = pd.concat([fsa, xd[xd.x.notna()]], ignore_index=True)
    if ov is not None:   # T76: Overture independents with no FSA twin (confidence 0.5 or more), at their own point
        o = ov[1]
        o = o[~o.id.isin(set(S["independents"].get("overture_drop") or []))]   # checked by hand: closed, duplicates, not shops
        fsa = pd.concat([fsa, pd.DataFrame({
            "fhrsid": "ov:" + o.id, "name": o.name, "type": "overture", "postcode": o.postcode, "indep": o.kind, "market": False,
            "kind": o.kind, "m2": o.voa_m2.fillna(o.kind.map(med)).fillna(40).values, "x": o.x.values, "y": o.y.values})], ignore_index=True)
    food = fsa[fsa.type.isin(cc["fsa_types"])].copy()
    food["cluster"] = DBSCAN(eps=cc["link_distance_m"], min_samples=cc["min_shops"]).fit(food[["x", "y"]].values).labels_
    food = food[food.cluster >= 0]
    tree = cKDTree(food[["x", "y"]].values)
    # Markets and independents registered under other types join the cluster they sit in.
    ex = fsa[(fsa.market | (fsa.indep != "")) & ~fsa.fhrsid.isin(food.fhrsid)]
    d, i = tree.query(ex[["x", "y"]].values, distance_upper_bound=cc["link_distance_m"])
    lone = ex[~np.isfinite(d)].copy()          # independents and markets away from any cluster (farm shops)
    ex = ex[np.isfinite(d)].assign(cluster=food.cluster.values[i[np.isfinite(d)]])
    members = pd.concat([food, ex])

    # Merge clusters: same built-up area (outside cities) or close together.
    otree = cKDTree(oa[["x", "y"]].values)
    cl = members.groupby("cluster").agg(x=("x", "median"), y=("y", "median"), n=("x", "size"))
    _, oi = otree.query(cl[["x", "y"]].values)
    cl["bua"] = oa.bua.values[oi]
    cl["in_city"] = city_oa(oa)[oi]
    pos = {c: k for k, c in enumerate(cl.index)}
    u = Union(len(cl))
    town = np.where(~cl.in_city.values)[0]
    if mg["same_bua"]:
        for _, grp in cl.iloc[town].groupby("bua"):
            ks = [pos[c] for c in grp.index]
            for k in ks[1:]:
                u.join(ks[0], k)
    for a, b in cKDTree(cl.iloc[town][["x", "y"]].values).query_pairs(mg["town_merge_m"]):
        u.join(town[a], town[b])
    if mg["city_merge_m"]:
        city = np.where(cl.in_city.values)[0]
        for a, b in cKDTree(cl.iloc[city][["x", "y"]].values).query_pairs(mg["city_merge_m"]):
            u.join(city[a], city[b])
    cl["centre"] = [u.find(k) for k in range(len(cl))]
    members["centre"] = cl.centre.reindex(members.cluster).values

    # Geolytix stores: in a cluster, or joining their town's centre from the edge, or standing alone.
    st = stores[~stores.retailer.isin(bar["not_supermarkets"])].copy()
    st["m2"] = store_m2(st)
    st["proper"] = st.size_band.isin(bar["proper_size_bands"])
    _, so = otree.query(st[["x", "y"]].values)
    st["bua"] = oa.bua.values[so]
    st["in_city"] = city_oa(oa)[so]
    mtree = cKDTree(members[["x", "y"]].values)
    d, i = mtree.query(st[["x", "y"]].values)
    st["centre"] = np.where(d <= cc["supermarket_join_m"], members.centre.values[i], -1)
    st["cluster"] = np.where(d <= cc["supermarket_join_m"], members.cluster.values[i], -1)
    # Edge of town: nearest cluster within town_merge_m in the same built-up area (not in cities).
    ctr = cl.reset_index()
    ctree = cKDTree(ctr[["x", "y"]].values)

    def edge_of_town(xy, bua):
        dd, ii = ctree.query(xy, k=5, distance_upper_bound=mg["town_merge_m"])
        pick = []
        for row, (ds, js) in enumerate(zip(dd, ii)):
            got = -1
            for dist, j in zip(ds, js):
                if np.isfinite(dist) and not ctr.in_city[j] and ctr.bua[j] == bua[row]:
                    got = ctr.centre[j]
                    break
            pick.append(got)
        return pick
    loose = (st.centre < 0) & ~st.in_city
    if loose.any():
        st.loc[loose, "centre"] = edge_of_town(st.loc[loose, ["x", "y"]].values, st.loc[loose].bua.values)
    # Stores still on their own: standalone centres if big enough, else left out.
    next_id = int(cl.centre.max()) + 1
    alone = st.centre < 0
    big = alone & (st.m2 >= mg["standalone_min_m2"])
    st.loc[big, "centre"] = np.arange(next_id, next_id + big.sum())
    st = st[st.centre >= 0]
    # Lone independents: join their town's centre from the edge, or stand alone (shops within
    # link_distance_m of each other, like a farm shop and its butchery, make one standalone centre).
    lone["cluster"], lone["centre"] = -1, -1
    if len(lone):
        _, lo = otree.query(lone[["x", "y"]].values)
        out_city = ~city_oa(oa)[lo]
        lone.loc[out_city, "centre"] = edge_of_town(lone.loc[out_city, ["x", "y"]].values, oa.bua.values[lo][out_city])
        alone = lone.centre < 0
        if alone.any():
            grp = DBSCAN(eps=cc["link_distance_m"], min_samples=1).fit(lone.loc[alone, ["x", "y"]].values).labels_
            lone.loc[alone, "centre"] = int(max(next_id + big.sum(), 0)) + grp
    lone_ids = sorted(set(lone.centre[lone.centre >= next_id + big.sum()]))
    members = pd.concat([members, lone])

    # Centre points: the biggest cluster in each centre (by shops), or the store itself.
    main = cl.sort_values("n", ascending=False).drop_duplicates("centre")
    main_cl = dict(zip(main.centre, main.index))   # each centre's town-centre cluster
    c = main.set_index("centre")[["x", "y"]].copy()
    c["standalone"] = False
    sa = st[st.centre >= next_id].set_index("centre")
    c = pd.concat([c, pd.DataFrame({"x": sa.x, "y": sa.y, "standalone": True})])
    standalone_name = {k: f"{s.fascia} ({s.town})" for k, s in sa.iterrows()}
    if lone_ids:
        la = lone[lone.centre.isin(lone_ids)].sort_values("m2", ascending=False).drop_duplicates("centre").set_index("centre")
        c = pd.concat([c, pd.DataFrame({"x": la.x, "y": la.y, "standalone": True})])
        place = name_centres(la, names)
        standalone_name.update({k: f"{titled(s['name'])} ({place.at[k, 'name']})" for k, s in la.iterrows()})

    # Extra places (the edge cases): made into a centre from the shops round them, if not already one.
    nm = names.reset_index(drop=True)
    def place_xy(place):
        hit = nm[nm.name == place]
        return None if hit.empty else hit.sort_values("kind").iloc[0]
    wanted = list(extra_places) + [w["place"] for w in what_if]
    named = name_centres(c[~c.standalone], names)
    for place in wanted:
        p = place_xy(place)
        if p is None or ((named.name == place) & (np.hypot(named.x - p.x, named.y - p.y) < 3000)).any():
            continue
        r = S["check"]["extra_place_shops_m"]
        cid = int(c.index.max()) + 1
        near_m = np.hypot(members.x - p.x, members.y - p.y) <= r
        near_f = (np.hypot(fsa.x - p.x, fsa.y - p.y) <= r) & (fsa.type.isin(cc["fsa_types"]) | (fsa.indep != "") | fsa.market)
        add = fsa[near_f & ~fsa.fhrsid.isin(members.fhrsid[near_m])].assign(cluster=-1)
        members.loc[near_m, "centre"] = cid
        members = pd.concat([members, add.assign(centre=cid)])
        all_st = stores[~stores.retailer.isin(bar["not_supermarkets"])].copy()
        all_st["m2"] = store_m2(all_st)
        all_st["proper"] = all_st.size_band.isin(bar["proper_size_bands"])
        ns = all_st[np.hypot(all_st.x - p.x, all_st.y - p.y) <= r].assign(centre=cid, cluster=-1)
        st = pd.concat([st[~st.id.isin(ns.id)], ns])
        c.loc[cid] = {"x": p.x, "y": p.y, "standalone": False}
    c = c[c.index.isin(set(members.centre) | set(st.centre))]

    # Town centre or not: the centre's main cluster is its town centre; merged clusters and
    # edge-of-town stores are "elsewhere". Centres made from an extra place are all town centre.
    def in_tc(df):
        mc = df.centre.map(main_cl)
        return (mc.isna() | (df.cluster == mc)).values
    members["in_tc"] = in_tc(members)
    st["in_tc"] = in_tc(st)
    st.loc[st.centre.isin(sa.index), "in_tc"] = False
    members.loc[members.centre.isin(lone_ids), "in_tc"] = False

    # What each centre holds.
    g, sg = members.groupby("centre"), st.groupby("centre")
    c["food_shops"] = g.size().reindex(c.index, fill_value=0)
    c["markets"] = members[members.market].groupby("centre").name.nunique().reindex(c.index, fill_value=0).clip(upper=1).astype(int)
    kinds = members[members.indep != ""].groupby("centre").indep.apply(list)     # shops and market stalls, for the offer
    c["indep_kinds"] = [list(kinds.get(k, [])) for k in c.index]
    shops = members[(members.indep != "") & ~members.market]
    c["independents"] = shops.drop_duplicates("fhrsid").groupby("centre").size().reindex(c.index, fill_value=0)
    # Floor area of independents and market stalls, spread over the slices of spend each sells.
    sized = members[members.kind != ""].drop_duplicates("fhrsid")
    for gname, _ in categories():
        c[f"ind_m2_{gname}"] = 0.0
    for kind, sub in sized.groupby("kind"):
        per = sub.groupby("centre").m2.sum().reindex(c.index, fill_value=0)
        for gname, f in kind_slices(kind).items():
            c[f"ind_m2_{gname}"] += per * f
    c["tc_indep_m2"] = sized[sized.in_tc].groupby("centre").m2.sum().reindex(c.index, fill_value=0)
    c["supermarkets"] = sg.size().reindex(c.index, fill_value=0)
    c["proper_supermarkets"] = sg.proper.sum().reindex(c.index, fill_value=0).astype(int)
    c["floor_m2"] = sg.m2.sum().reindex(c.index, fill_value=0)
    c["tc_floor_m2"] = st[st.in_tc].groupby("centre").m2.sum().reindex(c.index, fill_value=0)
    c["what_if"] = ""
    c = c.join(name_centres(c, names)[["name", "name_kind", "county"]])
    for w in what_if:
        hit = c.index[c.name == w["place"]]
        if not len(hit):
            print("what-if: no centre called", w["place"])
            continue
        k = c.loc[hit, "floor_m2"].idxmax() if len(hit) > 1 else hit[0]
        a = w.get("add", {})
        c.at[k, "floor_m2"] += a.get("floor_m2", 0)
        c.at[k, "tc_floor_m2"] += a.get("floor_m2", 0)      # what-if shops go in the town centre
        adds = [(kk, med.get(kk, 40)) for kk, n in a.get("independents", {}).items() for _ in range(n)]
        adds += [("market", market_m2("market", med=med))] * a.get("markets", 0)
        for kk, m2 in adds:
            for gname, f in kind_slices(kk).items():
                c.at[k, f"ind_m2_{gname}"] += m2 * f
            c.at[k, "tc_indep_m2"] += m2
        c.at[k, "independents"] += sum(a.get("independents", {}).values())
        if a.get("floor_m2", 0) >= 280:
            c.at[k, "proper_supermarkets"] += 1
            c.at[k, "supermarkets"] += 1
        c.at[k, "indep_kinds"] = c.at[k, "indep_kinds"] + [kk for kk, n in a.get("independents", {}).items() for _ in range(n)]
        c.at[k, "markets"] = min(1, c.at[k, "markets"] + a.get("markets", 0))
        c.at[k, "what_if"] = w.get("note", "added")
    c = set_attractiveness(c)

    # What it could offer across the main kinds of food.
    ok = S["offer"]["kinds"]
    def offer(r):
        have = set(r.indep_kinds) | ({"market"} if r.markets else set())
        score = {"supermarket": 1.0 if r.proper_supermarkets else (0.5 if r.supermarkets else 0.0)}
        for kind, src in ok.items():
            if kind != "supermarket":
                score[kind] = 1.0 if have & set(src) else 0.0
        return score
    sc = c.apply(offer, axis=1)
    c["offer_score"] = sc.apply(lambda s: sum(s.values()))
    c["offer_of"] = len(ok)
    c["offer_has"] = sc.apply(lambda s: ", ".join([k for k, v in s.items() if v == 1] + [f"{k} (small only)" for k, v in s.items() if v == 0.5]))
    c["offer_gaps"] = sc.apply(lambda s: ", ".join(k for k, v in s.items() if v == 0))

    # The old fixed bar, as a cross-check.
    c["fixed_bar"] = ((c.supermarkets >= bar["min_supermarkets"]) & (c.proper_supermarkets >= bar["min_proper_supermarkets"])
                      & (c.independents >= bar["min_independents"]) & ~c.standalone)

    _, oi = otree.query(c[["x", "y"]].values)
    for col in ["bua", "bua_name", "bua_people", "bua11_name", "bua11_people", "region", "region_name", "lad"]:
        c[col] = oa[col].values[oi]
    c["in_city"] = city_oa(oa)[oi]
    # Towns take their built-up area's name (city neighbourhoods keep the nearest suburb's name).
    use_bua = ~c.in_city & c.bua_name.notna() & ~c.standalone & ~c.name.isin(list(extra_places) + [w["place"] for w in what_if])
    c.loc[use_bua, "name"] = c.loc[use_bua, "bua_name"].str.replace(r" \(.*\)$", "", regex=True)
    c.loc[c.standalone, "name"] = [standalone_name[k] for k in c.index[c.standalone]]
    c["name"] = c.name.replace(S["naming"].get("overrides") or {})
    c = c[c.attractiveness >= S["gravity"]["min_attractiveness"]]
    c.index.name = "centre"
    return c.reset_index(), members, st


def name_centres(c, names):
    towns = names[names.kind.isin(S["naming"]["town_types"])].reset_index(drop=True)
    anyp = names.reset_index(drop=True)
    d, i = cKDTree(towns[["x", "y"]].values).query(c[["x", "y"]].values)
    _, i2 = cKDTree(anyp[["x", "y"]].values).query(c[["x", "y"]].values)
    use = d <= S["naming"]["max_m"]
    return pd.DataFrame({"x": c.x.values, "y": c.y.values,
                         "name": np.where(use, towns.name.values[i], anyp.name.values[i2]),
                         "name_kind": np.where(use, towns.kind.values[i], anyp.kind.values[i2]),
                         "county": np.where(use, towns.county.values[i], anyp.county.values[i2])}, index=c.index)


# ---------------------------------------------------------------- gravity ---

def huff_pairs(oa, c, sp, idx, indep=False):
    """For the Output Areas idx: every (area, centre) pair in reach, with distance and the area's share of spend.
    The model runs once per slice of spend (see categories) and the shares are added up, weighted by slice.
    With indep=True, also the part of each pair's share that goes to independents and market stalls."""
    gv = S["gravity"]
    reach = np.where(city_oa(oa)[idx], gv["city_reach_m"], gv["reach_m"])
    ctree = cKDTree(c[["x", "y"]].values)
    oxy = oa[["x", "y"]].values[idx]
    lists = ctree.query_ball_point(oxy, reach)
    lens = np.fromiter((len(l) for l in lists), int, len(lists))
    ii = np.repeat(np.arange(len(idx)), lens)
    jj = np.fromiter((j for l in lists for j in l), int, lens.sum())
    d = np.hypot(oxy[ii, 0] - c.x.values[jj], oxy[ii, 1] - c.y.values[jj])
    decay = np.maximum(d, gv["min_distance_m"]) ** gv["b"]
    w = c.attractiveness.values[jj] ** gv["a"] / decay
    tot = np.bincount(ii, w, len(idx))
    overall = w / np.maximum(tot[ii], 1e-300)
    share, ind = np.zeros(len(ii)), np.zeros(len(ii))
    for g, s in categories():
        a_g = c[f"att_{g}"].values[jj]
        w = a_g ** gv["a"] / decay
        tot = np.bincount(ii, w, len(idx))[ii]
        sh = np.where(tot > 0, w / np.maximum(tot, 1e-300), overall)    # no shop in reach sells this slice: as overall
        share += s * sh
        if indep:
            ind += s * sh * np.where(a_g > 0, c[f"ind_{g}"].values[jj] / np.maximum(a_g, 1e-9), 0)
    return (ii, jj, d, share, ind) if indep else (ii, jj, d, share)


def titled(s):
    return s.title() if s.isupper() else s


def huff(oa, c, sp, chunk=20000):
    """Pull for every centre: the share of its own patch's spend that it keeps, and the spend it draws."""
    gv = S["gravity"]
    assert gv["patch_m"] <= gv["city_reach_m"] and gv["city_patch_m"] <= gv["city_reach_m"]
    patch = np.where(c.in_city, gv["city_patch_m"], gv["patch_m"])
    n = len(c)
    drawn, kept, own = np.zeros(n), np.zeros(n), np.zeros(n)
    hkept, hown = np.zeros(n), np.zeros(n)
    # Home area: the Output Areas within the patch for which this is the nearest (non-standalone) centre.
    real = np.where(~c.standalone.values)[0]
    _, ni = cKDTree(c[["x", "y"]].values[real]).query(oa[["x", "y"]].values)
    nearest = real[ni]
    for start in range(0, len(oa), chunk):
        idx = np.arange(start, min(start + chunk, len(oa)))
        ii, jj, d, share = huff_pairs(oa, c, sp, idx)
        spend = sp["total"][idx][ii]
        drawn += np.bincount(jj, spend * share, n)
        inpatch = d <= patch[jj]
        kept += np.bincount(jj[inpatch], (spend * share)[inpatch], n)
        own += np.bincount(jj[inpatch], spend[inpatch], n)
        home = inpatch & (nearest[idx][ii] == jj)
        hkept += np.bincount(jj[home], (spend * share)[home], n)
        hown += np.bincount(jj[home], spend[home], n)
    c = c.copy()
    c["patch_m"] = patch
    c["patch_spend"] = own
    c["kept"] = kept
    c["pull"] = np.where(own > 0, kept / np.maximum(own, 1), 0)
    c["outflow"] = own - kept
    c["drawn"] = drawn
    c["home_spend"] = hown
    c["home_pull"] = np.where(hown > 0, hkept / np.maximum(hown, 1), 0)
    c["home_outflow"] = hown - hkept
    # Online takes its share off the top: everything above is in-store, so scale the kept spend down.
    on = S["online"]["share"]
    c["pull_in_store"], c["home_pull_in_store"] = c.pull, c.home_pull
    c["edge_gap_in_store"] = c.home_pull - c.pull
    c["kept"], c["drawn"] = kept * (1 - on), drawn * (1 - on)
    hkept = hkept * (1 - on)
    c["pull"] = c.pull * (1 - on)
    c["home_pull"] = c.home_pull * (1 - on)
    c["outflow"] = own - c.kept                 # includes what goes online
    c["home_outflow"] = hown - hkept
    c["edge_gap"] = c.home_pull - c.pull       # how far its patch overlaps its neighbours': home area minus 5-mile patch
    # Kept spend split between the town centre and edge/out-of-town stores, by their share of attractiveness.
    c["home_kept"] = hkept
    c["home_kept_town_centre"] = hkept * c.town_centre_share
    c["home_kept_elsewhere"] = hkept - c.home_kept_town_centre
    keeps = np.where(c.in_city, gv["city_keeps"], gv["town_keeps"])
    instore = S["online"]["town_test"] == "in_store"
    hp, pp = (c.home_pull_in_store, c.pull_in_store) if instore else (c.home_pull, c.pull)
    measure = hp if gv["keep_measure"] == "home" else pp
    c["is_town"] = ~c.standalone & (measure >= keeps)
    return classify(c)


def classify(c):
    """A type for each centre from its pull, then a note from its offer (thresholds in settings: types)."""
    t = S["types"]
    c = c.copy()
    if S["online"]["town_test"] == "in_store":
        hp, gap = c.home_pull_in_store, c.edge_gap_in_store
    else:
        hp, gap = c.home_pull, c.edge_gap
    # Each centre's main neighbour: the other centre with the most pull on its area (attractiveness / distance^b).
    xy = c[["x", "y"]].values
    tree = cKDTree(xy)
    nb_a, nb_name = np.zeros(len(c)), np.empty(len(c), object)
    for k, near in enumerate(tree.query_ball_point(xy, S["gravity"]["reach_m"])):
        near = [j for j in near if j != k and not c.standalone.values[j]]
        if not near:
            continue
        d = np.maximum(np.hypot(xy[near, 0] - xy[k, 0], xy[near, 1] - xy[k, 1]), S["gravity"]["min_distance_m"])
        j = near[int(np.argmax(c.attractiveness.values[near] ** S["gravity"]["a"] / d ** S["gravity"]["b"]))]
        nb_a[k], nb_name[k] = c.attractiveness.values[j], c.name.values[j]
    c["main_neighbour"] = nb_name
    bigger = nb_a > c.attractiveness.values
    overlap = gap >= t["overlap_gap"]
    pull_type = np.select(
        [c.standalone, hp < t["served_below"], hp < t["small_pull_below"],
         (hp >= t["anchor_home"]) & ~(overlap & bigger), overlap & bigger, overlap],
        ["standalone store", "served by a nearby town", "small pull", "anchor town", "overlaps a bigger town",
         "overlaps a similar town"], "holding its own")
    c["pull_type"] = pull_type
    indep_kinds = [k for k in S["offer"]["kinds"] if k != "supermarket"]
    have = c.indep_kinds.apply(lambda ks: len({kind for kind in indep_kinds
                                               if set(ks) & set(S["offer"]["kinds"][kind])}))
    c["independent_kinds_covered"] = have
    thin = have <= t["thin_offer_max_kinds"]
    rich = c.offer_score >= t["rich_offer_min_score"]
    led = (c.pull_type == "anchor town") & (c.town_centre_share < t["supermarket_led_town_centre_below"]) & thin
    punching = rich & (hp < t["anchor_home"]) & ~c.pull_type.isin(["standalone store", "served by a nearby town"])
    # Two labels: the pull type above, and an offer tag that cuts across it.
    c["offer_tag"] = np.select([led, punching], ["supermarket-led", "punching below its weight"], "")
    return c


def destinations(oa, c, sp, k, top=4):
    """Where the spend of centre k's own patch goes: the biggest destinations, with shares."""
    gv = S["gravity"]
    r = c.patch_m[k]
    idx = np.where(np.hypot(oa.x.values - c.x[k], oa.y.values - c.y[k]) <= r)[0]
    if not len(idx):
        return []
    ii, jj, d, share = huff_pairs(oa, c, sp, idx)
    on = S["online"]["share"]
    flow = pd.Series(sp["total"][idx][ii] * share * (1 - on)).groupby(jj).sum().sort_values(ascending=False)
    tot = sp["total"][idx].sum()
    return [(c.name[j], v / tot) for j, v in flow.head(top).items()] + [("online", on)]


# ---------------------------------------------------------------- check -----

def money(v):
    return f"£{v/1e6:.1f}m"


def check():
    oa, names, fsa, stores, spend = load()
    ck = S["check"]
    home = names[(names.name == ck["around"]) & names.kind.isin(S["naming"]["town_types"])].iloc[0]
    # Only the areas near the check matter for these centres' pull: keep it quick.
    near_oa = oa[np.hypot(oa.x - home.x, oa.y - home.y) <= ck["radius_m"] + 50000].reset_index(drop=True)
    sp = oa_spend(near_oa, spend)
    whatifs = [w for w in S.get("what_if") or [] if w.get("enabled")]
    base_c, members, st = find_centres(oa, names, fsa, stores, extra_places=ck["extra_places"])
    base = huff(near_oa, base_c, sp)

    places = set(ck["extra_places"])
    dist = np.hypot(base.x - home.x, base.y - home.y)
    show = base[((dist <= ck["radius_m"]) & ~base.standalone) | base.name.isin(places)].copy()
    show["miles"] = (np.hypot(show.x - home.x, show.y - home.y) / 1609.34).round(1)
    show = show.sort_values("pull", ascending=False)
    g = S["gravity"]
    L = [f"# Town or not? The gravity model round {ck['around']}, with the edge cases", "",
         f"Settings: {S['label']}. Huff model with a = {g['a']}, b = {g['b']}, reach {g['reach_m']/1609.34:.0f} miles; "
         f"a centre is a town if it keeps at least {g['town_keeps']:.0%} of the spend on food and drink at home in its own "
         f"{g['patch_m']/1609.34:.0f}-mile patch ({'home area: the people in it for whom it is the nearest centre' if g['keep_measure']=='home' else 'whole patch'}). Attractiveness = floor area of supermarkets, independents and market stalls "
         "(business rates list; markets by their stalls), and each kind of independent competes only for its own slice of spend. "
         "Spend is an estimate from regional averages, and where people shop is modelled, not measured.", "",
         "| Centre | Miles | Town? | Pull: keeps of 5-mile patch | Patch spend a year | Flows out a year | Keeps of home area | Overlap with neighbours (home minus patch) | Home area flows out | Where the patch's spend goes | Floor space m2 | Could offer | Gaps | Old fixed bar |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in show.iterrows():
        dest = ", ".join(f"{n} {s:.0%}" for n, s in destinations(near_oa, base, sp, k))
        L.append(f"| {r['name']} | {r.miles} | {'yes' if r.is_town else 'no'} | {100*r.pull:.1f}% | {money(r.patch_spend)} | {money(r.outflow)} | {100*r.home_pull:.0f}% | {100*(r.home_pull-r.pull):+.0f} pts | {money(r.home_outflow)} | {dest} | "
                 f"{r.floor_m2:,.0f} | {r.offer_score:g} of {r.offer_of} | {r.offer_gaps or 'none'} | {'passes' if r.fixed_bar else 'fails'} |")
    L += ["", "Gaps are provisional: independents are found by name and a hand-kept list, so some are missed.", "", "## What each centre holds", ""]
    for k, r in show.iterrows():
        m = members[members.centre == r.centre]
        s = st[st.centre == r.centre]
        L.append(f"### {r['name']} ({r.miles} mi): keeps {r.pull:.0%}, {'a town' if r.is_town else 'not a town'}")
        L.append(f"- Pull type: {r.pull_type}. Offer tag: {r.offer_tag or 'none'}.")
        L.append(f"- Supermarkets ({r.floor_m2:,.0f} m2): " + (", ".join(f"{x.fascia} ({x.m2:,.0f} m2)" for x in s.itertuples()) or "none"))
        ind = m[(m.indep != "") & ~m.market].drop_duplicates("fhrsid")
        L.append(f"- Independents ({r.independents}, {ind.m2.sum():,.0f} m2): " + (", ".join(f"{titled(x.name)} [{x.indep}, {x.m2:,.0f} m2]" for x in ind.itertuples()) or "none"))
        mk = m[m.market]
        L.append("- Market: " + (", ".join(f"{n} ({g.m2.sum():,.0f} m2 equivalent: {', '.join(k for k in g.kind if k)})" for n, g in mk.groupby("name")) or "none found"))
        L.append(f"- Could offer: {r.offer_has or 'nothing listed'}. Missing: {r.offer_gaps or 'nothing'}.")
        L.append("")

    # Villages: where their spend goes.
    vil = names[names.kind.isin(["Village", "Town"]) & (np.hypot(names.x - home.x, names.y - home.y) <= ck["radius_m"])].copy()
    ot = cKDTree(near_oa[["x", "y"]].values)
    vil["oas"] = list(ot.query_ball_point(vil[["x", "y"]].values, ck["village_people_radius_m"]))
    vil["people_1km"] = [near_oa.people.values[ix].sum() for ix in vil.oas]
    vil = vil[~vil.name.isin(show.name)].sort_values("people_1km", ascending=False).drop_duplicates("name").head(ck["villages_listed"])
    L += [f"## The biggest villages within {ck['radius_m']/1609.34:.0f} miles: where their food spend goes (modelled)", "",
          "| Village | People within 1 km | Grocery stores within 1 km | Spend goes to |", "|---|---|---|---|"]
    stree = cKDTree(stores[["x", "y"]].values)
    for v in vil.itertuples():
        idx = np.array(v.oas, dtype=int)
        ii, jj, d, share = huff_pairs(near_oa, base, sp, idx)
        flow = pd.Series(sp["total"][idx][ii] * share).groupby(jj).sum().sort_values(ascending=False)
        tot = sp["total"][idx].sum()
        dest = ", ".join(f"{base.name[j]} {f/tot:.0%}" for j, f in flow.head(3).items())
        sts = ", ".join(f"{x.fascia}{'' if x.size_band.startswith('<') else ' (280 m2+)'}" for x in stores.iloc[stree.query_ball_point([v.x, v.y], 1000)].itertuples()) or "none"
        L.append(f"| {v.name} | {v.people_1km:,} | {sts} | {dest} |")

    # What-ifs.
    if whatifs:
        wc, _, _ = find_centres(oa, names, fsa, stores, what_if=whatifs, extra_places=ck["extra_places"])
        after = huff(near_oa, wc, sp)
        L += ["", "## What-ifs (from settings.yaml)", "",
              "| Centre | What's added | Keeps of patch, before | After | Keeps of home area, before | After | Patch flows out, before | After | Town after? |", "|---|---|---|---|---|---|---|---|---|"]
        for w in whatifs:
            b = base[base.name == w["place"]].sort_values("floor_m2").tail(1)
            a = after[(after.name == w["place"]) & (after.what_if != "")]
            if b.empty or a.empty:
                continue
            b, a = b.iloc[0], a.iloc[0]
            L.append(f"| {w['place']} | {w.get('note', '')} | {b.pull:.0%} | {a.pull:.0%} | {b.home_pull:.0%} | {a.home_pull:.0%} | {money(b.outflow)} | {money(a.outflow)} | {'yes' if a.is_town else 'no'} |")

    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, "check_brackley.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


# ---------------------------------------------------------------- runs ------

def greedy(pts_xy, people, centres, radius, target, total, town_allowed=None):
    """Lazy greedy maximum coverage. Returns order of picks with the new people each adds.
    town_allowed: if given, a town's patch only counts the Output Areas where this is True."""
    tree = cKDTree(pts_xy)
    sets = [np.array(tree.query_ball_point(xy, r), dtype=np.int64) for xy, r in zip(centres[["x", "y"]].values, radius)]
    if town_allowed is not None:
        sets = [s if city else s[town_allowed[s]] for s, city in zip(sets, centres.in_city.values)]
    covered = np.zeros(len(people), bool)
    gains = np.array([people[s].sum() for s in sets], dtype=float)
    import heapq
    heap = [(-g, k) for k, g in enumerate(gains)]
    heapq.heapify(heap)
    picks, run = [], 0
    g_cfg = S["greedy"]
    while heap and run / total < target and len(picks) < g_cfg["max_centres"]:
        neg, k = heapq.heappop(heap)
        s = sets[k]
        new = people[s[~covered[s]]].sum()
        if heap and new < -heap[0][0]:
            heapq.heappush(heap, (-new, k))
            continue
        if new < g_cfg["min_new_people"]:
            break
        covered[s] = True
        run += new
        picks.append((k, int(new), run / total))
    return picks, sets


def run_one(key, cfg, oa, names, c, sp):
    """Greedy cover with the centres that count as towns (and city neighbourhoods, if the run includes them)."""
    mask = (c.is_town & ((cfg["include"] == "all") | ~c.in_city)).values
    cpos = np.where(mask)[0]          # each candidate's position in c
    cand = c[mask].reset_index(drop=True)
    city_r = cfg["city_patch_m"] if cfg["city_patch_m"] else cfg["town_patch_m"]
    radius = np.where(cand.in_city, city_r, cfg["town_patch_m"])
    total = oa.people.sum()
    allowed = None if cfg.get("town_patches_cover_cities", False) else ~city_oa(oa)
    picks, sets = greedy(oa[["x", "y"]].values, oa.people.values, cand, radius, cfg["target_coverage"], total, allowed)
    order = [k for k, _, _ in picks]
    chosen = cand.loc[order].reset_index(drop=True)
    chosen["run_patch_m"] = radius[order]
    chosen["rank"] = np.arange(1, len(chosen) + 1)
    chosen["new_people"] = [p for _, p, _ in picks]
    chosen["running_pct"] = [round(100 * f, 2) for _, _, f in picks]

    # Each covered Output Area goes to the nearest chosen centre whose patch reaches it.
    best = np.full(len(oa), -1)
    bestd = np.full(len(oa), np.inf)
    oxy = oa[["x", "y"]].values
    for j, k in enumerate(order):
        s = sets[k]
        dd = np.hypot(oxy[s, 0] - chosen.x[j], oxy[s, 1] - chosen.y[j])
        better = dd < bestd[s]
        best[s[better]], bestd[s[better]] = j, dd[better]
    oa = oa.assign(centre=best)
    g = oa[oa.centre >= 0].groupby("centre")
    chosen["people"] = g.people.sum().reindex(chosen.index, fill_value=0)
    chosen["households"] = g.households.sum().reindex(chosen.index, fill_value=0)
    rnd = S["spend"]["round_to"]
    for col in ["food_nonalc", "alcohol", "total"]:
        v = pd.Series(sp[col]).groupby(oa.centre.values).sum().reindex(chosen.index, fill_value=0)
        chosen[f"spend_{col}_m"] = (v / rnd).round() * rnd / 1e6

    # Villages: nearest chosen centre whose patch reaches them.
    vil = names[names.kind.isin(S["naming"]["village_types"])].reset_index(drop=True)
    d, i = cKDTree(chosen[["x", "y"]].values).query(vil[["x", "y"]].values, k=min(8, len(chosen)))
    d, i = d.reshape(len(vil), -1), i.reshape(len(vil), -1)
    reach = d <= chosen.run_patch_m.values[i]
    first = np.where(reach.any(1), reach.argmax(1), -1)
    vil["centre"] = np.where(first >= 0, i[np.arange(len(vil)), np.maximum(first, 0)], -1)
    vil["town"] = np.where(vil.centre >= 0, chosen.name.values[np.maximum(vil.centre, 0)], "")
    # Spend in the patch each centre is given in this run (the patch drawn on the page): how much it keeps, and how
    # much of the outer part (outside its home area) goes to neighbouring centres: how far its patch overlaps theirs.
    # Also a rough independent share: of the patch's food spend, how much goes to independents and markets in any
    # centre, from the floor areas, at their real size (low) and at three times it (high).
    on = S["online"]["share"]
    cov = np.where(oa.centre.values >= 0)[0]
    target = cpos[np.array(order)][oa.centre.values[cov]]          # position in c of each covered area's centre
    real = np.where(~c.standalone.values)[0]
    _, ni = cKDTree(c[["x", "y"]].values[real]).query(oa[["x", "y"]].values[cov])
    edge = real[ni] != target
    heavy = ((S.get("side_runs") or {}).get("heavy_independents", {}).get("attractiveness") or {})
    mult = S["attractiveness"]["independent_size_multiplier"]
    cs = {"low": c, "high": set_attractiveness(c, heavy.get("independent_size_multiplier", mult))}
    keptv = np.zeros(len(cov))
    indv = {k: np.zeros(len(cov)) for k in cs}
    for start in range(0, len(cov), 20000):
        part = np.arange(start, min(start + 20000, len(cov)))
        for k, ck in cs.items():
            ii, jj, _, share, ind = huff_pairs(oa, ck, sp, cov[part], indep=True)
            indv[k][part] = np.bincount(ii, ind, len(part)) * (1 - on)
            if k == "low":
                hit = jj == target[part][ii]
                keptv[part] = np.bincount(ii[hit], share[hit], len(part))
    spv = sp["total"][cov]
    who = oa.centre.values[cov]
    tot = np.maximum(np.bincount(who, spv, len(chosen)), 1)
    to_neighbours = spv * (1 - keptv) * (1 - on)          # in-store spend going to other centres (not online)
    chosen["keeps_listed"] = (np.bincount(who, spv * keptv * (1 - on), len(chosen)) / tot).round(3)
    chosen["overlap_spend_m"] = (np.bincount(who[edge], to_neighbours[edge], len(chosen)) / 1e5).round() / 10
    for k in cs:
        chosen[f"indep_share_{k}"] = (np.bincount(who, spv * indv[k], len(chosen)) / tot).round(3)
    oa["indep_low"], oa["indep_high"] = np.nan, np.nan
    oa.loc[oa.index[cov], "indep_low"], oa.loc[oa.index[cov], "indep_high"] = indv["low"], indv["high"]
    chosen["villages"] = vil[vil.centre >= 0].groupby("centre").size().reindex(chosen.index, fill_value=0)
    chosen["kind"] = np.where(chosen.in_city, "city neighbourhood", "town")
    chosen["lon"], chosen["lat"] = TO_WGS.transform(chosen.x.values, chosen.y.values)
    return chosen, oa, vil, total


PULL_ORDER = ["anchor town", "holding its own", "overlaps a similar town", "overlaps a bigger town", "small pull",
              "served by a nearby town"]
TAGS = ["supermarket-led", "punching below its weight"]
PROFILE_COLS = ["town_centre_share", "home_kept_town_centre_m", "home_kept_elsewhere_m", "pull_type",
                "offer_tag", "main_neighbour"]
OVERLAY_COLS = ["ov_independents_patch", "ov_producers_patch", "ov_approved_patch", "ov_producers_per_shop",
                "ov_km_to_big_supermarket", "ov_pct_hh_children", "ov_pct_under15", "ov_pct_65plus",
                "ov_income_bhc", "ov_imd_score", "ov_pct_most_deprived_20", "ov_parishes_home", "ov_town_council"]
TOWN_COLS = ["rank", "name", "kind", "county", "region_name", "bua_name", "run_patch_m", "new_people", "running_pct",
             "people", "households", "villages", "spend_food_nonalc_m", "spend_alcohol_m", "spend_total_m",
             "pull", "home_pull", "edge_gap", "outflow_m", "home_outflow_m", "keeps_listed", "overlap_spend_m", "indep_share_low", "indep_share_high", "attractiveness", "floor_m2",
             "supermarkets", "proper_supermarkets", "independents", "markets",
             "offer_score", "offer_has", "offer_gaps_provisional"] + PROFILE_COLS + ["fixed_bar"] + OVERLAY_COLS + ["lat", "lon", "x", "y"]
CENTRE_COLS = ["centre", "name", "kind", "county", "region_name", "bua_name", "bua11_name", "standalone", "is_town",
               "pull", "home_pull", "edge_gap", "patch_spend_m", "outflow_m", "home_spend_m", "home_outflow_m",
               "attractiveness", "floor_m2", "supermarkets", "proper_supermarkets", "independents", "markets",
               "offer_score", "offer_has", "offer_gaps_provisional"] + PROFILE_COLS + ["fixed_bar"] + OVERLAY_COLS + ["x", "y"]


def tidy(c):
    c = c.copy()
    for a, b in [("home_kept_town_centre", "home_kept_town_centre_m"), ("home_kept_elsewhere", "home_kept_elsewhere_m"), ("outflow", "outflow_m"), ("home_outflow", "home_outflow_m"), ("patch_spend", "patch_spend_m"), ("home_spend", "home_spend_m")]:
        c[b] = (c[a] / 1e5).round() / 10
    for col in ["pull", "home_pull", "edge_gap", "town_centre_share"]:
        c[col] = c[col].round(3)
    c["offer_gaps_provisional"] = c.offer_gaps
    c["kind"] = np.where(c.standalone, "standalone store", np.where(c.in_city, "city neighbourhood", "town"))
    return c


def overlays(c, oa, fsa, stores):
    """Stage 1b: extra columns for each centre. Businesses are counted within its patch; people
    (census, income, deprivation, parishes) over its home area (the people for whom it is the nearest centre)."""
    ov = S["overlays"]
    x = pd.read_parquet(cache("oa_extra.parquet"))
    ap = pd.read_parquet(cache("approved.parquet"))
    oa = oa.merge(x, on="oa", how="left")
    c = c.copy()
    fx = fsa[fsa.x.notna()].copy()
    fx["indep"] = classify_independents(fx)
    xy = c[["x", "y"]].values
    def within(df, r):
        t = cKDTree(df[["x", "y"]].values)
        return np.array([len(l) for l in t.query_ball_point(xy, r)])
    patch = c.patch_m.values
    for col, df in [("ov_independents_patch", fx[fx.indep != ""]),
                    ("ov_producers_patch", fx[fx.type.isin(ov["producer_types"])]),
                    ("ov_approved_patch", ap[ap.kind.isin(ov["approved_kinds"])])]:
        c[col] = np.select([c.in_city], [within(df, S["gravity"]["city_patch_m"])], within(df, S["gravity"]["patch_m"]))
    c["ov_producers_per_shop"] = ((c.ov_producers_patch + c.ov_approved_patch) / c.ov_independents_patch.clip(lower=1)).round(2)
    # Home areas.
    real = np.where(~c.standalone.values)[0]
    d, ni = cKDTree(xy[real]).query(oa[["x", "y"]].values)
    home = real[ni]
    ok = d <= patch[home]
    oa = oa.assign(home=np.where(ok, home, -1))
    big = stores[stores.size_band.isin(ov["big_supermarket_bands"])]
    dbig, _ = cKDTree(big[["x", "y"]].values).query(oa[["x", "y"]].values)
    oa["km_big"] = dbig / 1000
    h = oa[oa.home >= 0]
    g = h.groupby("home")
    w = h.households
    def wmean(col):
        v = (h[col] * w).groupby(h.home).sum() / (w.where(h[col].notna(), 0)).groupby(h.home).sum()
        return v.reindex(range(len(c)))
    c["ov_km_to_big_supermarket"] = wmean("km_big").round(1).values
    c["ov_pct_hh_children"] = (g.hh_children.sum() / g.hh_total.sum()).reindex(range(len(c))).round(3).values
    c["ov_pct_under15"] = (g.age_under15.sum() / g.age_total.sum()).reindex(range(len(c))).round(3).values
    c["ov_pct_65plus"] = (g.age_65plus.sum() / g.age_total.sum()).reindex(range(len(c))).round(3).values
    c["ov_income_bhc"] = wmean("income_bhc").round(-2).values
    c["ov_imd_score"] = wmean("imd_score").round(1).values
    h2 = h.assign(dep=(h.imd_decile <= 2).astype(float).where(h.imd_decile.notna()))
    c["ov_pct_most_deprived_20"] = ((h2.dep * w).groupby(h2.home).sum() / w.where(h2.dep.notna(), 0).groupby(h2.home).sum()).reindex(range(len(c))).round(3).values
    parished = h[~h.parish_name.fillna("").str.contains("unparished", case=False) & h.parish.notna()]
    c["ov_parishes_home"] = parished.groupby("home").parish.nunique().reindex(range(len(c)), fill_value=0).values
    _, oi = cKDTree(oa[["x", "y"]].values).query(xy)
    pn = oa.parish_name.fillna("").values[oi]
    c["ov_town_council"] = np.where(pd.Series(pn).str.contains("unparished", case=False) | (pn == ""), "", pn)
    return c


def analyse(oa, names, fsa, stores, spend, out_dir, label, full_dir):
    """Centres, gravity model and the runs. Each run's towns, map and settings go to out_dir; the long lists (every
    centre, every village) to full_dir, which is git-ignored. Returns the centres and each run's chosen list."""
    c0, members, st = find_centres(oa, names, fsa, stores)   # what-ifs are for the check only, never the national runs
    c = c0
    sp = oa_spend(oa, spend)
    c = tidy(overlays(huff(oa, c, sp).reset_index(drop=True), oa, fsa, stores))
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(full_dir, exist_ok=True)
    c[CENTRE_COLS].round({"x": 0, "y": 0, "attractiveness": 0}).to_csv(os.path.join(full_dir, "centres.csv"), index=False)
    runs = {}
    global S
    base = S
    for key, cfg in S["runs"].items():
        rc = c
        if cfg.get("gravity"):   # a run with its own gravity settings (e.g. the city patch) gets its own centres
            S = merged_settings(base, {"gravity": cfg["gravity"]})
            rc = tidy(overlays(huff(oa, c0, sp).reset_index(drop=True), oa, fsa, stores))
            rc[CENTRE_COLS].round({"x": 0, "y": 0, "attractiveness": 0}).to_csv(os.path.join(full_dir, f"centres_{key}.csv"), index=False)
        chosen, oa2, vil, total = run_one(key, cfg, oa, names, rc, sp)
        S = base
        out, fout = os.path.join(out_dir, key), os.path.join(full_dir, key)
        os.makedirs(out, exist_ok=True)
        os.makedirs(fout, exist_ok=True)
        chosen[TOWN_COLS].round({"lat": 4, "lon": 4, "x": 0, "y": 0, "attractiveness": 0}).to_csv(os.path.join(out, "towns.csv"), index=False)
        vil[vil.centre >= 0][["name", "kind", "county", "town", "x", "y"]].to_csv(os.path.join(fout, "villages.csv"), index=False)
        yaml.safe_dump({"run": key, "label": label, **cfg, "made": str(date.today()), "settings": S},
                       open(os.path.join(out, "settings_used.yaml"), "w"), sort_keys=False, allow_unicode=True)
        draw_map(oa2, chosen, total, cfg["title"], os.path.join(out, "map.png"))
        runs[key] = (chosen, oa2, vil, total)
        print(f"  {key}: {len(chosen)} centres reach {chosen.running_pct.iloc[-1]:.1f}% of {total:,} people")
    return c, runs


def draw_map(oa, chosen, total, title, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 10.5), dpi=130)
    out = oa.centre < 0
    ax.scatter(oa.x[out], oa.y[out], s=0.5, c="#d6d6d6", linewidths=0)
    ax.scatter(oa.x[~out], oa.y[~out], s=0.5, c="#7fb3a6", linewidths=0)
    top = chosen.head(30)
    rest = chosen.iloc[30:]
    ax.scatter(rest.x, rest.y, s=2, c="#1f5c4f", linewidths=0)
    ax.scatter(top.x, top.y, s=top.people / 4000, c="#c0392b", alpha=0.8, linewidths=0)
    for r in top.itertuples():
        ax.annotate(f"{r.rank} {r.name}", (r.x, r.y), fontsize=5.5, xytext=(3, 2), textcoords="offset points")
    b = chosen[chosen.name == "Brackley"]
    if len(b):
        ax.annotate(f"Brackley (#{int(b['rank'].iloc[0])})", (b.x.iloc[0], b.y.iloc[0]), fontsize=7, color="#c0392b",
                    xytext=(8, -10), textcoords="offset points", arrowprops={"arrowstyle": "-", "color": "#c0392b", "lw": 0.6})
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{title}\n{len(chosen)} centres cover {chosen.running_pct.iloc[-1]:.0f}% of {total/1e6:.1f}m people. "
                 "Green: covered. Grey: not. Red: the top 30, sized by people.", fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def indep_range(r):
    lo, hi = sorted([r.indep_share_low, r.indep_share_high])
    return f"{100*lo:.0f}–{100*hi:.0f}%" if round(100*lo) != round(100*hi) else f"{100*lo:.0f}%"


def summarise(c, runs, path, title):
    """A plain-English summary for reading on GitHub: market towns first, city neighbourhoods apart and provisional."""
    pct = lambda v: f"{100*v:.0f}%"
    L = [f"# {title}", "", f"Settings: {S['label']}. Made {date.today()}. Spend is food and drink at home only, "
         "estimated from ONS regional averages; where people shop is modelled (Huff gravity model), not measured. "
         "Offer gaps are provisional: independents are found by name and a hand-kept list, so some are missed. "
         f"Online takes {S['online']['share']:.0%} of all spend off the top (Worldpanel, early 2026), so every share kept "
         "below is of all spend, online included. The town test and the types use shares of in-store spend, so online "
         "doesn't move them.", "",
         "This isn't a contest between towns. If someone buys from a butcher in the next town, that's still a win for local "
         "food. The types are a diagnosis of what would help independent food grow in a place like this, not where people "
         "should shop. Each centre has two labels: a pull type (" + ", ".join(PULL_ORDER) + ") and an offer tag ("
         + ", ".join(TAGS) + ", or none), which cuts across it. What fits each:", ""]
    L += [f"- {k[0].upper() + k[1:]}: {v}" for k, v in S["help"].items()]
    L += ["", "The town centre share is a floor-space estimate, not a count of tills. It splits each centre's kept spend by "
          "the attractiveness (supermarket floor space, independents, market) of its main cluster against its edge-of-town "
          "and out-of-town stores. \"Supermarket-led\" means a lot of the pull sits in edge-of-town stores and the high street "
          "has a thin independent offer. It doesn't tell us about empty shops or how busy the high street is.", "",
          "The independent share is rough: of each patch's food spend, how much goes to independents and markets in any "
          "centre, whichever town they're in. Each kind of independent competes only for its own slice of spend (a butcher "
          "for meat), with its floor area from the business rates list. It's still a floor-space estimate, so it's shown as a "
          "range, from independents at their real size to three times it (for the pull of a specialist beyond its size).", ""]
    real = c[~c.standalone]
    towns = real[~real.in_city]
    L += ["## Market towns", "",
          f"Centres outside cities: {len(towns):,}. Towns by the gravity model (keep at least "
          f"{S['gravity']['town_keeps']:.0%} of their home area): {towns.is_town.sum():,}. The old fixed bar would pass {towns.fixed_bar.sum():,}.", "",
          "Pull type against offer tag, for towns (all centres outside cities in brackets):", "",
          "| Pull type | No tag | Supermarket-led | Punching below its weight | Total |", "|---|---|---|---|---|"]
    for t in PULL_ORDER:
        cells = []
        for tag in [""] + TAGS + [None]:
            m = (towns.pull_type == t) & ((towns.offer_tag == tag) if tag is not None else True)
            cells.append(f"{(m & towns.is_town).sum()} ({m.sum()})")
        L.append(f"| {t} | " + " | ".join(cells) + " |")
    L.append("")
    key_a = next(k for k, v in S["runs"].items() if v["include"] == "towns")
    chosen, oa2, vil, total = runs[key_a]
    nc = ~city_oa(oa2)
    ncp = oa2.people[nc].sum()
    cum = chosen.new_people.cumsum() / ncp
    L += [f"### {S['runs'][key_a]['title']}", "",
          f"{len(chosen)} towns cover {chosen.running_pct.iloc[-1]:.1f}% of everyone ({total:,}), the most this run reaches, "
          f"because {100*(1-ncp/total):.0f}% of people live in cities. Of the {ncp:,} people outside cities they cover "
          f"{100*oa2.people[nc & (oa2.centre >= 0)].sum()/ncp:.0f}%. "
          + " ".join(f"{int(p*100)}% of them takes {int((cum < p).sum()) + 1} towns." for p in (0.5, 0.6, 0.7, 0.8) if cum.iloc[-1] >= p), "",
          "| Rank | Town | Pull type | Offer tag | People | Households | Villages | Food & drink at home a year | Keeps home area | Keeps 5-mile patch | Overlap with neighbours | Town centre share | Independent share (rough) | Offer | Gaps (provisional) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in chosen.head(30).itertuples():
        L.append(f"| {r.rank} | {r.name} | {r.pull_type} | {r.offer_tag or ''} | {r.people:,} | {r.households:,} | {r.villages} | £{r.spend_total_m:.1f}m | "
                 f"{pct(r.home_pull)} | {pct(r.pull)} | {100*r.edge_gap:.0f} pts | {pct(r.town_centre_share)} | {indep_range(r)} | {r.offer_score:g} of {r.offer_of} | {r.offer_gaps or 'none'} |")
    sl = chosen.spend_total_m
    L += ["", f"Rough independent share across all {len(chosen)} patches: {indep_range(pd.Series({'indep_share_low': (chosen.indep_share_low * sl).sum() / sl.sum(), 'indep_share_high': (chosen.indep_share_high * sl).sum() / sl.sum()}))} "
          "of food and drink spend, spend-weighted."]
    L += ["", "## City neighbourhoods (provisional)", "",
          "Provisional: it isn't settled whether the town approach carries over to cities. A 1.5-mile patch is more a "
          "district than a walkable high street, and leafy suburbs (Chorlton, Burnage, East Acton) don't hold their own. "
          "Treat these figures as an exploration, kept apart from the market town results.", "",
          f"City neighbourhoods found: {len(real) - len(towns):,}.", ""]
    if S["online"]["town_test"] == "in_store":
        drop = (towns.is_town & (towns.home_pull < S["gravity"]["town_keeps"])).sum()
        L[L.index("## City neighbourhoods (provisional)"):L.index("## City neighbourhoods (provisional)")] = [
            "### What online changes", "",
            f"Every kept share is {S['online']['share']:.0%} lower than without online (a town keeping 75% of in-store spend "
            f"keeps {0.75*(1-S['online']['share']):.0%} of all spend). The towns, types and coverage don't change, because the "
            f"town test uses in-store shares. If it used shares of all spend instead, {drop} of the {towns.is_town.sum()} towns "
            "would fall below the line.", ""]
    for key, cfg in S["runs"].items():
        if cfg["include"] != "all":
            continue
        chosen, oa2, vil, total = runs[key]
        cityp = city_oa(oa2)
        cn = chosen[chosen.kind == "city neighbourhood"]
        L += [f"### {cfg['title']}", "",
              f"{len(chosen)} centres ({(chosen.kind == 'town').sum()} towns, {len(cn)} city neighbourhoods) cover "
              f"{chosen.running_pct.iloc[-1]:.1f}% of everyone. City neighbourhoods cover "
              f"{100*oa2.people[cityp & (oa2.centre >= 0)].sum()/oa2.people[cityp].sum():.0f}% of the {oa2.people[cityp].sum():,} people in cities.", "",
              "| Rank | Neighbourhood | Built-up area | Pull type | Offer tag | People | Food & drink at home a year | Keeps home area | Offer |", "|---|---|---|---|---|---|---|---|---|"]
        for r in cn.head(15).itertuples():
            L.append(f"| {r.rank} | {r.name} | {r.bua_name} | {r.pull_type} | {r.offer_tag or ''} | {r.people:,} | £{r.spend_total_m:.1f}m | {pct(r.home_pull)} | {r.offer_score:g} of {r.offer_of} |")
        L.append("")
    open(path, "w").write("\n".join(L) + "\n")


def overlay_table(runs, path):
    """Stage 1b: the top market towns with the overlays side by side (no combined score)."""
    key = next(k for k, v in S["runs"].items() if v["include"] == "towns")
    t = runs[key][0]
    near = S["check"].get("overlay_extra_towns", [])
    rows = pd.concat([t.head(30), t[t.name.isin(near) & (t["rank"] > 30)]])
    f = lambda v, fmt: "" if pd.isna(v) else fmt.format(v)
    L = ["# Overlays for the top market towns (stage 1b)", "",
         f"Made {date.today()}. From {S['runs'][key]['title'].lower()}, plus the towns round Brackley. "
         "Businesses are counted within each town's five-mile patch; people (census, income, deprivation, parishes) over its "
         "home area. Independents are found by name and a hand-kept list, so they're undercounted (provisional). "
         "Producers are FSA farmers/growers and manufacturers/packers; approved sites are abattoirs, cutting plants, dairies "
         "and egg packers from the FSA approved establishments list. Deprivation is the English IMD 2025, so Welsh towns have none. "
         "Markets: OpenStreetMap couldn't be reached, so markets are only those the FSA names show; they need a check by hand. "
         "Community life (Facebook groups, parish newsletters) has no open data: a manual look for the top towns.", "",
         "| Rank | Town | Pull type | Offer tag | Independents in patch | Producers in patch | Approved sites in patch | Producers per independent | "
         "Km to a big supermarket | Households with children | Under 15 | 65 and over | Net income (equivalised, before housing) | "
         "IMD score | In most deprived 20% | Parishes in home area | Town's own parish/town council |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows.itertuples():
        L.append(f"| {r.rank} | {r.name} | {r.pull_type} | {r.offer_tag or ''} | {r.ov_independents_patch} | {r.ov_producers_patch} | {r.ov_approved_patch} | "
                 f"{r.ov_producers_per_shop:g} | {f(r.ov_km_to_big_supermarket, '{:.1f}')} | {f(r.ov_pct_hh_children, '{:.0%}')} | "
                 f"{f(r.ov_pct_under15, '{:.0%}')} | {f(r.ov_pct_65plus, '{:.0%}')} | {f(r.ov_income_bhc, '£{:,.0f}')} | "
                 f"{f(r.ov_imd_score, '{:.1f}')} | {f(r.ov_pct_most_deprived_20, '{:.0%}')} | {r.ov_parishes_home} | {r.ov_town_council or 'unparished'} |")
    open(path, "w").write("\n".join(L) + "\n")


# ------------------------------------------------------------ shortlists ---

def like_brackley(t):
    """Towns like Brackley (settings: like_brackley), ranked by how close they are to it. Brackley itself comes first."""
    lb = S["like_brackley"]
    t = t.assign(log_people=np.log(t.people.clip(lower=1)))
    lo, hi = lb["km_to_big_supermarket"]
    ok = ((t.ov_income_bhc >= lb["income_min"]) & (t.ov_pct_hh_children >= lb["hh_children_min"])
          & t.ov_km_to_big_supermarket.between(lo, hi) & t.pull_type.isin(lb["pull_types"]))
    ref = t[t.name == lb["town"]]
    cols = lb["similarity"]
    z = (t[cols] - t[cols].mean()) / t[cols].std()
    t["like_brackley_distance"] = np.sqrt(((z - z.loc[ref.index[0]]) ** 2).sum(axis=1)).round(2) if len(ref) else np.nan
    t["like_brackley"] = ok
    t["miles_from_brackley"] = (np.hypot(t.x - ref.x.iloc[0], t.y - ref.y.iloc[0]) / 1609.34).round(1) if len(ref) else np.nan
    return t


def shortlists(runs, out_dir):
    """Two lists for the page and for picking where Supperton goes next: towns like Brackley, and overlapping towns."""
    key = S["page"]["run"]
    t = like_brackley(runs[key][0])
    lb, ov = S["like_brackley"], S["overlapping"]
    pct = lambda v: "" if pd.isna(v) else f"{100*v:.0f}%"
    t["county"] = t.county.fillna("")
    km = lambda v: "" if pd.isna(v) else f"{v:.1f}"
    like = t[t.like_brackley].sort_values("like_brackley_distance")
    lo, hi = lb["km_to_big_supermarket"]
    L = ["# Towns like Brackley", "",
         f"Made {date.today()}, from {S['runs'][key]['title'].lower()}. Brackley is where Supperton started, so towns that look "
         "like it are probably where it fits first. The coverage rank favours big towns ringing the cities; this list doesn't.", "",
         f"A town is on the list if it is well-off (net household income, equivalised, before housing costs, at least "
         f"£{lb['income_min']:,}), has lots of families (at least {lb['hh_children_min']:.0%} of households with dependent children), "
         f"is a couple of km from a big supermarket ({lo:g} to {hi:g} km, household-weighted, to a store of 1,400 m2 or more) "
         f"and is {' or '.join(lb['pull_types'])}. They're ordered by how alike they are to Brackley on income, families, "
         "distance to a big supermarket and size. The thresholds are in settings.yaml (like_brackley). Miles from Brackley "
         "are straight-line, centre to centre.", "",
         f"{len(like)} of {len(t)} towns pass. The independent share is rough (see the summary).", "",
         "| # | Town | County | Miles from Brackley | Coverage rank | Pull type | Offer tag | People | Food & drink at home a year | "
         "Independent share (rough) | Income | Households with children | Km to big supermarket | Independents in patch | Main neighbour |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(like.head(lb["listed"]).itertuples(), 1):
        L.append(f"| {i} | {r.name} | {r.county} | {r.miles_from_brackley:.0f} | {r.rank} | {r.pull_type} | {r.offer_tag or ''} | {r.people:,} | "
                 f"£{r.spend_total_m:.1f}m | {indep_range(r)} | £{r.ov_income_bhc:,.0f} | {pct(r.ov_pct_hh_children)} | "
                 f"{km(r.ov_km_to_big_supermarket)} | {r.ov_independents_patch} | {r.main_neighbour or ''} |")
    if len(like) > lb["listed"]:
        L += ["", f"The other {len(like) - lb['listed']} are in the page data (towns.geojson, like_brackley = true)."]
    open(os.path.join(out_dir, "towns_like_brackley.md"), "w").write("\n".join(L) + "\n")

    lap = t[t.pull_type.isin(ov["pull_types"])].sort_values("overlap_spend_m", ascending=False)
    L = ["# Overlapping towns", "",
         f"Made {date.today()}, from {S['runs'][key]['title'].lower()}. These towns keep most of their own home area, but "
         f"their five-mile patch overlaps a neighbour's (the share kept falls by {100*S['types']['overlap_gap']:.0f} points or "
         "more from home area to patch). That isn't a contest: a shopper in the overlap buying from an independent in either "
         "town is a win for local food. It's where towns could work together: " + S["help"]["overlaps a bigger town"].split(": ", 1)[-1], "",
         "Ordered by overlap spend: of the food and drink spend in the outer part of the town's listed patch (outside its "
         "home area), how much goes to neighbouring centres in a year. It measures how far the patch overlaps, not money to "
         "take from anyone. Modelled, so rough; offer gaps are provisional.", "",
         f"{len(lap)} of {len(t)} towns overlap a neighbour: {(lap.pull_type == 'overlaps a bigger town').sum()} a bigger town, "
         f"{(lap.pull_type == 'overlaps a similar town').sum()} a similar one. {(lap.offer_tag == 'punching below its weight').sum()} "
         "of them are also punching below their weight (a rich offer that people may not know about).", "",
         "| # | Town | County | Coverage rank | Overlaps | Main neighbour | Offer tag | People | Keeps home area | Keeps 5-mile patch | "
         "Overlap spend a year | Independent share (rough) | Offer | Gaps (provisional) | Like Brackley |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(lap.head(ov["listed"]).itertuples(), 1):
        L.append(f"| {i} | {r.name} | {r.county} | {r.rank} | {r.pull_type.replace('overlaps ', '')} | {r.main_neighbour or ''} | "
                 f"{r.offer_tag or ''} | {r.people:,} | {pct(r.home_pull)} | {pct(r.pull)} | £{r.overlap_spend_m:.1f}m | {indep_range(r)} | "
                 f"{r.offer_score:g} of {r.offer_of} | {r.offer_gaps or 'none'} | {'yes' if r.like_brackley else ''} |")
    open(os.path.join(out_dir, "overlapping_towns.md"), "w").write("\n".join(L) + "\n")


# ------------------------------------------------------------- page data ---

PAGE_TOWN_FIELDS = {   # field in the page data: column in the run (None = made here)
    "rank": "rank", "name": "name", "county": "county", "region": "region_name",
    "people": "people", "households": "households", "villages": "villages",
    "spend_m": "spend_total_m", "spend_food_m": "spend_food_nonalc_m", "spend_drink_m": "spend_alcohol_m",
    "running_pct": "running_pct", "pct_outside_cities": None,
    "keeps_home": "home_pull", "keeps_patch": "pull", "edge_gap": "edge_gap",
    "leaves_patch_m": "outflow_m", "leaves_home_m": "home_outflow_m",
    "keeps_listed": "keeps_listed", "overlap_spend_m": "overlap_spend_m",
    "indep_share_low": "indep_share_low", "indep_share_high": "indep_share_high",
    "town_centre_share": "town_centre_share", "home_kept_town_centre_m": "home_kept_town_centre_m",
    "home_kept_elsewhere_m": "home_kept_elsewhere_m",
    "pull_type": "pull_type", "offer_tag": "offer_tag", "main_neighbour": "main_neighbour",
    "offer_score": "offer_score", "offer_of": "offer_of", "offer_has": "offer_has", "offer_gaps": "offer_gaps",
    "supermarkets": "supermarkets", "independents": "independents", "markets": "markets",
    "independents_patch": "ov_independents_patch", "producers_patch": "ov_producers_patch",
    "approved_sites_patch": "ov_approved_patch", "km_to_big_supermarket": "ov_km_to_big_supermarket",
    "pct_hh_children": "ov_pct_hh_children", "pct_under15": "ov_pct_under15", "pct_65plus": "ov_pct_65plus",
    "income": "ov_income_bhc", "imd_score": "ov_imd_score", "pct_most_deprived_20": "ov_pct_most_deprived_20",
    "parishes": "ov_parishes_home", "town_council": "ov_town_council",
    "like_brackley": "like_brackley", "like_brackley_distance": "like_brackley_distance",
    "miles_from_brackley": "miles_from_brackley",
}


def _clean(v):
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return None if np.isnan(v) else round(float(v), 4)
    if isinstance(v, str):
        return v or None
    return v


def _patches(oa2, chosen, dp, tol):
    """Each town's patch as drawn on the page: the Output Areas it was given (each area's Voronoi cell round its
    population-weighted centre), joined, cut to the patch circle, simplified, in lon/lat."""
    from shapely import voronoi_polygons, MultiPoint, Point, unary_union, intersection, simplify
    from shapely.geometry import mapping, box
    x0, y0, x1, y1 = oa2.x.min() - 20000, oa2.y.min() - 20000, oa2.x.max() + 20000, oa2.y.max() + 20000
    cells = voronoi_polygons(MultiPoint(oa2[["x", "y"]].values), extend_to=box(x0, y0, x1, y1), ordered=True)
    cells = np.array(cells.geoms, dtype=object)
    import shapely
    to_ll = lambda xy: np.round(np.column_stack(TO_WGS.transform(xy[:, 0], xy[:, 1])), dp)
    out = []
    for j, r in chosen.iterrows():
        idx = np.where(oa2.centre.values == j)[0]
        if not len(idx):
            out.append(None)
            continue
        g = intersection(unary_union(cells[idx]), Point(r.x, r.y).buffer(r.run_patch_m, 32))
        out.append(mapping(shapely.transform(simplify(g, tol), to_ll)))
    return out


LEAN_TOWN_FIELDS = ["name", "county", "region", "pull_type", "offer_tag", "main_neighbour", "people", "households",
                    "villages", "spend_m", "keeps_home", "independents", "markets", "offer_has", "offer_gaps", "income",
                    "pct_hh_children", "km_to_big_supermarket", "indep_share_low", "indep_share_high",
                    "miles_from_brackley", "like_brackley"]


def lookalikes(t):
    """For each town, the towns most like it: closest on the like_brackley similarity measures (each scaled by its
    spread), with a town of another pull type counted as further away. Returns lists of row positions."""
    pg = S["page"]
    cols = S["like_brackley"]["similarity"]
    t = t.assign(log_people=np.log(t.people.clip(lower=1)))
    z = ((t[cols] - t[cols].mean()) / t[cols].std()).fillna(0).values
    d = np.sqrt(((z[:, None, :] - z[None, :, :]) ** 2).sum(axis=2))
    pt = np.asarray(t.pull_type.astype(str))
    d += pg["lookalike_type_penalty"] * (pt[:, None] != pt[None, :])
    np.fill_diagonal(d, np.inf)
    return [list(np.argsort(row)[:pg["lookalikes"]]) for row in d]


def page_data(c, runs, out_dir, full_dir=None):
    """The files the page reads, ready to copy into site/data/towns/: a lean set (towns and meta) in out_dir,
    and the full set (all fields, patches, villages, coverage curve, provisional cities) in full_dir."""
    pg = S["page"]
    lean_dir, out_dir = out_dir, (full_dir or out_dir)
    os.makedirs(out_dir, exist_ok=True)
    dp = pg["coord_dp"]
    chosen, oa2, vil, total = runs[pg["run"]]
    t = like_brackley(chosen)
    nc = ~city_oa(oa2)
    ncp = int(oa2.people[nc].sum())
    t["pct_outside_cities"] = (100 * t.new_people.cumsum() / ncp).round(2)
    patches = _patches(oa2, t, dp, pg["patch_simplify_m"])
    feats, pfeats = [], []
    for (j, r), patch in zip(t.iterrows(), patches):
        props = {k: _clean(r[v] if v else r[k]) for k, v in PAGE_TOWN_FIELDS.items()}
        props["patch_miles"] = round(r.run_patch_m / 1609.34, 1)
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, dp), round(r.lat, dp)]},
                      "properties": props})
        if patch:
            pfeats.append({"type": "Feature", "geometry": patch, "properties": {"rank": int(r["rank"]), "name": r["name"]}})
    dump = lambda name, obj: json.dump(obj, open(os.path.join(out_dir, name), "w"), separators=(",", ":"), ensure_ascii=False)
    dump("towns.geojson", {"type": "FeatureCollection", "features": feats})
    dump("patches.geojson", {"type": "FeatureCollection", "features": pfeats})

    # Villages: every village and hamlet in England and Wales, with the town whose patch it's in (rank), or 0 for none.
    names = pd.read_parquet(cache("names.parquet"))
    allv = names[names.kind.isin(S["naming"]["village_types"])].reset_index(drop=True)
    near_d, _ = cKDTree(oa2[["x", "y"]].values).query(allv[["x", "y"]].values)
    allv = allv[near_d < 3000].reset_index(drop=True)   # drop Scotland: no Output Areas near it
    town_at = {(round(v.x), round(v.y), v.name): int(v.centre) + 1 for v in vil.itertuples() if v.centre >= 0}   # rank = position + 1
    vd = TO_WGS.transform(allv.x.values, allv.y.values)
    vdp = pg["village_dp"]
    rows = [[n, cty or "", round(float(lo), vdp), round(float(la), vdp), town_at.get((round(x), round(y), n), 0)]
            for n, cty, x, y, lo, la in zip(allv.name, allv.county.fillna(""), allv.x, allv.y, vd[0], vd[1])]
    dump("villages.json", {"fields": ["name", "county", "lon", "lat", "town_rank"],
                           "note": "town_rank 0: not within a listed town's patch", "rows": rows})

    # Coverage curve for the slider: after each town, the share of everyone and of people outside cities.
    dump("coverage.json", {"total_people": int(total), "people_outside_cities": ncp,
                           "fields": ["rank", "name", "new_people", "pct_all", "pct_outside_cities"],
                           "rows": [[int(r["rank"]), r["name"], int(r.new_people), float(r.running_pct), float(r.pct_outside_cities)]
                                    for _, r in t.iterrows()]})

    # Provisional city neighbourhoods, kept apart, with the one-mile result alongside.
    cities = {}
    for key in (pg["city_run"], pg["city_compare_run"]):
        ch, o2, _, tot = runs[key]
        cp = city_oa(o2)
        cities[key] = {"title": S["runs"][key]["title"], "city_patch_miles": round(S["runs"][key]["city_patch_m"] / 1609.34, 1),
                       "centres": int(len(ch)), "towns": int((ch.kind == "town").sum()),
                       "city_neighbourhoods": int((ch.kind == "city neighbourhood").sum()),
                       "pct_all": float(ch.running_pct.iloc[-1]),
                       "pct_city_people": round(100 * o2.people[cp & (o2.centre >= 0)].sum() / o2.people[cp].sum(), 1)}
    ch = runs[pg["city_run"]][0]
    cn = ch[ch.kind == "city neighbourhood"]
    cfields = ["rank", "name", "bua_name", "county", "people", "households", "spend_total_m", "home_pull", "pull",
               "pull_type", "offer_tag", "offer_score", "offer_of", "independents", "ov_income_bhc", "ov_pct_hh_children"]
    dump("city_neighbourhoods_provisional.json", {
        "provisional": True,
        "note": "Provisional: it isn't settled whether the town approach carries over to cities. Keep apart from the market towns.",
        "runs": cities, "fields": [f.replace("ov_", "") for f in cfields] + ["lon", "lat"],
        "rows": [[_clean(r[f]) for f in cfields] + [round(r.lon, dp), round(r.lat, dp)]
                 for _, r in cn.iterrows()]})

    # Headline numbers, sources and credits.
    cum = t.new_people.cumsum() / ncp
    pull_counts = {pt: {"towns": int((t.pull_type == pt).sum()),
                        **{tag or "no_tag": int(((t.pull_type == pt) & (t.offer_tag == tag)).sum())
                           for tag in [""] + TAGS}} for pt in PULL_ORDER}
    b = t[t.name == S["like_brackley"]["town"]]
    meta = {
        "made": str(date.today()), "settings": S["label"], "run": pg["run"], "title": S["runs"][pg["run"]]["title"],
        "towns": int(len(t)), "total_people": int(total), "people_outside_cities": ncp,
        "pct_all": float(t.running_pct.iloc[-1]),
        "pct_outside_cities": round(100 * oa2.people[nc & (oa2.centre >= 0)].sum() / ncp, 1),
        "towns_to_reach_outside_cities": {f"{int(p*100)}": int((cum < p).sum()) + 1 for p in (0.5, 0.6, 0.7, 0.8) if cum.iloc[-1] >= p},
        "spend_total_m": round(float(t.spend_total_m.sum()), 1),
        "households": int(t.households.sum()), "villages": int(t.villages.sum()),
        "pull_types": pull_counts, "like_brackley": int(t.like_brackley.sum()),
        "overlapping": int(t.pull_type.isin(S["overlapping"]["pull_types"]).sum()),
        "help": S["help"],
        "online_share": S["online"]["share"],
        "online_source": "Worldpanel by Numerator, online share of take-home grocery, 4 weeks to 22 Feb 2026.",
        "indep_share_all_patches": [round(float((t[c_] * t.spend_total_m).sum() / t.spend_total_m.sum()), 3)
                                    for c_ in ("indep_share_low", "indep_share_high")],
        "brackley": {k: _clean(b[v].iloc[0]) for k, v in PAGE_TOWN_FIELDS.items() if v and len(b)},
        "spend_basis": "Food and non-alcoholic drink plus alcohol bought for home (COICOP 1 and 2.1), ONS Family Spending FYE2025, regional average per household, times 52.",
        "sources": [
            "Census 2021 (ONS, Nomis): people, households, household composition, age. Open Government Licence.",
            "ONS Output Area population-weighted centroids, built-up areas (2011 and 2022), parishes and lookups. Open Government Licence.",
            "ONS Family Spending FYE2025, workbook 3. Open Government Licence.",
            "ONS small area income estimates for MSOAs, FYE2023. Open Government Licence.",
            "English Indices of Deprivation 2025 (MHCLG). Open Government Licence.",
            "Food Standards Agency food hygiene ratings and approved establishments. Open Government Licence.",
            "OS Open Names and Code-Point Open. Contains OS data © Crown copyright and database right 2026.",
            "Geolytix Retail Points. Contains Geolytix data, used under the Geolytix open data licence.",
        ],
        "credits": "Contains public sector information licensed under the Open Government Licence v3.0. Contains OS data © Crown copyright "
                   "and database right 2026. Supermarket data © Geolytix. Map tiles © OpenStreetMap contributors.",
    }
    dump("meta.json", meta)
    print(f"  full page data in {out_dir}: {len(feats)} towns, {len(pfeats)} patches, {len(rows):,} villages, {len(cn)} city neighbourhoods")
    if lean_dir == out_dir:
        return

    # The lean set for the page: a short piece on the types, a "towns like yours" lookup and a map of the types.
    os.makedirs(lean_dir, exist_ok=True)
    for f in os.listdir(lean_dir):
        if f.endswith((".json", ".geojson")):
            os.remove(os.path.join(lean_dir, f))
    look = lookalikes(t)
    ids = t["rank"].astype(int).values
    lfeats = []
    for k, (j, r) in enumerate(t.iterrows()):
        props = {"id": int(r["rank"])}
        props.update({f: _clean(r[PAGE_TOWN_FIELDS[f]]) for f in LEAN_TOWN_FIELDS})
        props["lookalikes"] = [int(ids[x]) for x in look[k]]
        lfeats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r.lon, dp), round(r.lat, dp)]},
                       "properties": props})
    lean = lambda name, obj: json.dump(obj, open(os.path.join(lean_dir, name), "w"), separators=(",", ":"), ensure_ascii=False)
    lean("towns.geojson", {"type": "FeatureCollection", "features": lfeats})
    lean("meta.json", {k: meta[k] for k in ["made", "settings", "towns", "pct_outside_cities", "spend_total_m", "pull_types",
                                             "help", "online_share", "online_source", "indep_share_all_patches",
                                             "spend_basis", "sources", "credits"]}
         | {"indep_share_note": "Rough: a floor-space estimate, shown as a range.",
            "cities_note": "Cities aren't covered yet: the town approach may not carry over to them.",
            "brackley": {f: _clean(b[PAGE_TOWN_FIELDS[f]].iloc[0]) for f in LEAN_TOWN_FIELDS} if len(b) else None})
    sizes = {f: os.path.getsize(os.path.join(lean_dir, f)) for f in os.listdir(lean_dir)}
    print("  lean page data:", ", ".join(f"{f} {v/1024:.0f} KB" for f, v in sizes.items()))


def merged_settings(base, over):
    out = json.loads(json.dumps(base))
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = merged_settings(out[k], v)
        elif k != "note":
            out[k] = v
    return out


def run():
    global S
    oa, names, fsa, stores, spend = load()
    base = S
    print("Main run")
    c, runs = analyse(oa, names, fsa, stores, spend, RESULTS, S["label"], FULL)
    summarise(c, runs, os.path.join(RESULTS, "summary.md"), "Town catchments: main run")
    overlay_table(runs, os.path.join(RESULTS, "overlays_top_towns.md"))
    shortlists(runs, RESULTS)
    page_data(c, runs, HANDOVER, os.path.join(FULL, "site-data-towns-full"))
    for name, over in (base.get("side_runs") or {}).items():
        print(f"Side run: {name} ({over.get('note', '')})")
        S = merged_settings(base, over)
        out = os.path.join(RESULTS, f"side_{name}")
        os.makedirs(out, exist_ok=True)
        # A side run keeps only its summary and changes in results/; its lists and maps go to results/full/.
        c2, runs2 = analyse(oa, names, fsa, stores, spend, os.path.join(FULL, f"side_{name}"),
                            f"{base['label']}, side run {name}", os.path.join(FULL, f"side_{name}"))
        summarise(c2, runs2, os.path.join(out, "summary.md"), f"Side run: {over.get('note', name)}")
        # What changed: towns gained and lost.
        a = c.set_index("centre")
        b = c2.set_index("centre")
        both = a.join(b[["is_town", "home_pull"]], rsuffix="_side", how="inner")
        gained = both[~both.is_town & both.is_town_side]
        lost = both[both.is_town & ~both.is_town_side]
        L = [f"# Side run {name}: {over.get('note', '')}", "", f"Changed: {json.dumps({k: v for k, v in over.items() if k != 'note'})}", "",
             f"Towns gained: {len(gained)}. Towns lost: {len(lost)}.", ""]
        for key in runs:
            L.append(f"- {S['runs'][key]['title']}: {len(runs[key][0])} centres for {runs[key][0].running_pct.iloc[-1]:.1f}% in the main run, "
                     f"{len(runs2[key][0])} for {runs2[key][0].running_pct.iloc[-1]:.1f}% in this one.")
        L += ["", "| Centre | Kind | Keeps of home area, main | Side run | Independents | Market |", "|---|---|---|---|---|---|"]
        for r in gained.sort_values("home_pull_side", ascending=False).head(40).itertuples():
            L.append(f"| {r.name} (gained) | {r.kind} | {r.home_pull:.0%} | {r.home_pull_side:.0%} | {r.independents} | {'yes' if r.markets else 'no'} |")
        for r in lost.head(20).itertuples():
            L.append(f"| {r.name} (lost) | {r.kind} | {r.home_pull:.0%} | {r.home_pull_side:.0%} | {r.independents} | {'yes' if r.markets else 'no'} |")
        open(os.path.join(out, "changes.md"), "w").write("\n".join(L) + "\n")
        print(f"  towns gained {len(gained)}, lost {len(lost)}")
    S = base


# ------------------------------------------------------------- validate ---

def validate():
    """Compare the model with council retail study surveys, for the same postcode sectors."""
    global S
    oa, names, fsa, stores, spend = load()
    v = S["validate"]
    on = S["online"]["share"]
    wn = v["west_northants"]
    # Postcode sector for each Output Area: the sector of the postcode nearest its centre.
    pc = pd.concat([pd.read_csv(os.path.join(RAW, "codepo", "Data", "CSV", f"{f}.csv"), header=None, usecols=[0, 2, 3],
                                names=["pc", "x", "y"]) for f in wn["postcode_files"]])
    pc = pc[pc.x > 0]
    pc["sector"] = pc.pc.str.replace(r"\s+", " ", regex=True).str.strip().str[:-2].str.strip()
    lo_x, hi_x, lo_y, hi_y = pc.x.min(), pc.x.max(), pc.y.min(), pc.y.max()
    near = oa[(oa.x > lo_x) & (oa.x < hi_x) & (oa.y > lo_y) & (oa.y < hi_y)]
    d, i = cKDTree(pc[["x", "y"]].values).query(near[["x", "y"]].values)
    near = near.assign(sector=np.where(d < 1500, pc.sector.values[i], ""))
    cx, cy = near[near.sector.isin(wn["sectors"])][["x", "y"]].mean()
    near_oa = oa[np.hypot(oa.x - cx, oa.y - cy) <= 60000].reset_index(drop=True)
    near_oa = near_oa.merge(near[["oa", "sector"]], on="oa", how="left").fillna({"sector": ""})
    sp = oa_spend(near_oa, spend)
    c, _, _ = find_centres(oa, names, fsa, stores)

    def group_of(cn):
        for g, keys in wn["groups"].items():
            for k in keys:
                if (k.startswith("bua11:") and str(cn.bua11_name).startswith(k[6:])) or cn["name"] == k \
                        or (cn.standalone and f"({k})" in cn["name"]):
                    return g
        return "other"
    c["group"] = [group_of(r) for _, r in c.iterrows()]
    groups = list(wn["groups"]) + ["other"]
    sample = {k: n for k, n in wn["sample"].items() if n}
    pct = lambda x: f"{100*x:.0f}%"
    pct1 = lambda x: f"{100*x:.1f}%"

    def flows(sectors, cc=None, by="households"):
        """In-store shares by group, and the independent share, for these sectors; weighted by spend (households)
        or, with by="sample", each sector by the households surveyed there."""
        cc = c if cc is None else cc
        out, ind_out, wsum, hh, n = pd.Series(dtype=float), 0.0, 0.0, 0, 0
        for sec in (sectors if by == "sample" else [None]):
            idx = np.where(near_oa.sector.isin([sec] if sec else sectors).values)[0]
            if not len(idx):
                continue
            ii, jj, _, share, ind = huff_pairs(near_oa, cc, sp, idx, indep=True)
            spend = sp["total"][idx]
            g = pd.Series(spend[ii] * share).groupby(cc.group.values[jj]).sum() / spend.sum()
            ip = (spend[ii] * ind).sum() / spend.sum()
            wt = sample.get(sec, 0) if sec else 1.0
            out = out.add(g * wt, fill_value=0)
            ind_out += ip * wt
            wsum += wt
            hh += int(near_oa.households.values[idx].sum())
            n += len(idx)
        return out / max(wsum, 1e-9), ind_out / max(wsum, 1e-9), hh, n

    survey = pd.Series({}, dtype=float)
    for row in wn["main_food_shop"]:
        survey[row["group"]] = survey.get(row["group"], 0) + row["share"]
    survey["other"] = 1 - survey.sum()
    survey_instore = survey.drop("online") / (1 - wn["online_2021"])
    ac = pd.Series(wn["all_convenience"])
    ac_instore = ac.drop("online") / (1 - ac["online"])
    named = [k for k in ac.index if k not in ("elsewhere", "online")]
    gs, ind_s, _, _ = flows(sorted(sample), by="sample")
    gh, ind_h, hh, n = flows(wn["sectors"])
    L = [f"# Checking the gravity model: {wn['title']}", "",
         f"Made {date.today()}. {wn['source']}", "",
         f"Zone 10 is postcode sectors {', '.join(wn['sectors'])} (the zone map and the sample by sector in Volume 3). "
         f"The model covers the same sectors: {n} Output Areas, {hh:,} households, each Output Area going to the sector of its "
         "nearest postcode. The survey's sample is three-quarters Brackley (NN13): " +
         ", ".join(f"{k} {v}" for k, v in wn["sample"].items()) + " households. So the model's shares are shown two ways: "
         "weighted like the survey's sample (each sector by the households surveyed there), which is the like-for-like "
         "comparison, and weighted by everyone's spend.", "",
         "All shares are of in-store spend (online taken out of both): the survey was taken in summer 2021, at the Covid "
         "peak for online. The survey's all-convenience shares (main and top-up shopping together) are the fairest target, "
         "as the model splits all food and drink spend for home; the main food shop shares leave out top-up trips.", "",
         "## Where Zone 10's food shopping goes (in-store shares)", "",
         "| Where | Survey: all food shopping | Survey: main food shop | Model, weighted like the survey | Model, weighted by spend |",
         "|---|---|---|---|---|"]
    model_else = lambda g: 1 - sum(g.get(k, 0.0) for k in named)
    for grp in named:
        L.append(f"| {grp} | {pct(ac_instore[grp])} | {pct(survey_instore.get(grp, 0.0))} | {pct(gs.get(grp, 0.0))} | {pct(gh.get(grp, 0.0))} |")
    sv_else = 1 - sum(survey_instore.get(k, 0.0) for k in named)
    L.append(f"| everywhere else (Buckingham included) | {pct(ac_instore['elsewhere'])} | {pct(sv_else)} | {pct(model_else(gs))} | {pct(model_else(gh))} |")
    L.append(f"| of which Buckingham | not split out | {pct(survey_instore.get('Buckingham', 0.0))} | {pct(gs.get('Buckingham', 0.0))} | {pct(gh.get('Buckingham', 0.0))} |")
    L += ["", f"Online: {pct(ac['online'])} of all food shopping in the survey (2021), {pct(on)} in the model (early 2026).", "",
          "Milton Keynes in the main food shop question is one Asda; the model's Milton Keynes is the whole city. In the "
          "model, Brackley is one centre holding its three supermarkets, its town-centre shops and its market.", "",
          "## Each sector, in the model (in-store shares)", "",
          "| Sector | Households surveyed | Households | " + " | ".join(groups) + " | Independents and markets (rough) |",
          "|---|---|---|" + "---|" * len(groups) + "---|"]
    for sec in wn["sectors"]:
        g1, i1, hh1, n1 = flows([sec])
        if n1:
            L.append(f"| {sec} | {wn['sample'].get(sec, 0)} | {hh1:,} | " + " | ".join(pct(g1.get(grp, 0.0)) for grp in groups) + f" | {pct1(i1)} |")
    for vname, secs in (wn.get("variants") or {}).items():
        g1, i1, hh1, _ = flows(secs)
        L.append(f"| {vname} | {sum(wn['sample'].get(s, 0) for s in secs)} | {hh1:,} | " + " | ".join(pct(g1.get(grp, 0.0)) for grp in groups) + f" | {pct1(i1)} |")

    # Independents: the rough share against the survey.
    heavy = ((S.get("side_runs") or {}).get("heavy_independents", {}).get("attractiveness") or {})
    lo, hi = wn["independents_all_food"]
    tests = []
    for m in v.get("independent_size_test", []):
        cm = set_attractiveness(c, m)
        cm["group"] = c.group
        tests.append((m, flows(sorted(sample), cm, by="sample")[1] * (1 - on), flows(wn["sectors"], cm)[1] * (1 - on)))
    ch = set_attractiveness(c, heavy.get("independent_size_multiplier", 3.0))
    ch["group"] = c.group
    ind_heavy = flows(sorted(sample), ch, by="sample")[1]
    L += ["", "## Independents and markets (rough)", "",
          f"The survey puts farm shops and independents at about {pct(wn['independents_and_farm_shops'])} of main food shops. "
          f"Named independents and markets get about 3% of top-up trips, and top-up is about a quarter of food spend, so "
          f"independents come to roughly {pct(lo)}–{pct(hi)} of all food spend in Zone 10 (Brackley town centre's "
          "\"all other shops\" line, which also holds the Co-op, is 5%).", "",
          f"The model's rough independent share for Zone 10, of all food and drink spend with online taken off: "
          f"{pct1(ind_s * (1 - on))} weighted like the survey ({pct1(ind_h * (1 - on))} by spend), with independents and "
          f"market stalls at their floor area from the business rates list, each kind competing only for its own slice of spend; "
          f"{pct1(ind_heavy * (1 - on))} at three times their floor area.", "",
          "| Independent floor area times | Rough independent share, weighted like the survey | Weighted by spend |", "|---|---|---|"]
    L += [f"| {m:g} | {pct1(x)} | {pct1(y)} |" for m, x, y in tests]

    # Buckinghamshire: share kept in the Buckingham and Winslow zone.
    bk = v["buckinghamshire"]

    def bucks_kept(cc):
        idx = np.where(near_oa.sector.isin(bk["sectors"]).values)[0]
        ii, jj, _, share = huff_pairs(near_oa, cc, sp, idx)
        spend = sp["total"][idx]
        local = cc.name.isin(bk["local_centres"]).values | np.array([any(f"({t})" in nm for t in bk["local_centres"]) for nm in cc.name])
        return (spend[ii] * share * local[jj]).sum() / spend.sum()
    kept = bucks_kept(c)
    L += ["", f"## {bk['title']}", "",
          f"The study says the zone keeps {pct(bk['keeps_locally'])} of its food spend locally. The model, over sectors "
          f"{', '.join(bk['sectors'])}, keeps {pct(kept)} of in-store spend in {' and '.join(bk['local_centres'])} "
          f"({pct(kept * (1 - on))} of all spend). The study's zone and what it counts as local haven't been checked "
          "against its own map yet, so read this loosely.", ""]

    # Sensitivity: the floor-space weight a and the distance decay b, against both studies. Not tuning.
    sens = v.get("sensitivity") or {}
    if sens:
        base = S
        rows = []
        for a_ in sens["a"]:
            for b_ in sens["b"]:
                S = merged_settings(base, {"gravity": {"a": a_, "b": b_}})
                g1 = flows(sorted(sample), by="sample")[0]
                rows.append((a_, b_, g1.get("Brackley", 0.0), g1.get("Milton Keynes", 0.0), model_else(g1), bucks_kept(c)))
        S = base
        L += ["## Sensitivity: floor-space weight and distance decay (not tuning)", "",
              "a is the power on floor area (below 1, a big store pulls less than its size), b the power on distance (higher, "
              "people stay closer to home). Zone 10 shares are in-store and weighted like the survey.", "",
              f"| a | b | Zone 10 to Brackley (survey {pct(ac_instore['Brackley'])}) | Zone 10 to Milton Keynes (survey {pct(ac_instore['Milton Keynes'])}) | "
              f"Zone 10 everywhere else (survey {pct(ac_instore['elsewhere'])}) | Buckingham and Winslow keep (study {pct(bk['keeps_locally'])}) |",
              "|---|---|---|---|---|---|"]
        L += [f"| {a_:g} | {b_:g} | {pct(x1)} | {pct1(x2)} | {pct(x3)} | {pct(x4)} |" for a_, b_, x1, x2, x3, x4 in rows]
        L.append("")
    os.makedirs(RESULTS, exist_ok=True)
    open(os.path.join(RESULTS, "check_west_northants.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def check_studies():
    """More areas, checked like Zone 10: each zone's sectors, the model weighted like the sample, in-store main food
    shares by town. No tuning. Writes results/check_studies.md."""
    oa, names, fsa, stores, spend = load()
    c, _, _ = find_centres(oa, names, fsa, stores)
    pct = lambda x: f"{100*x:.0f}%"
    L = ["# Checking the gravity model in three more areas", "",
         f"Made {date.today()}. The same check as Brackley's Zone 10 (results/check_west_northants.md), in market-town areas well "
         "away from it, with nothing tuned. For each survey zone: its postcode sectors, the model's in-store shares weighted like "
         "the survey's sample (each sector by its interviews), and the survey's in-store main food shares by the town each store is "
         "in. Each town takes in its whole built-up area, edge-of-town stores included. \"Elsewhere\" is everywhere else.", ""]
    summary = []
    for key, st_ in S["validate"]["studies"].items():
        pc = pd.concat([pd.read_csv(os.path.join(RAW, "codepo", "Data", "CSV", f"{f}.csv"), header=None, usecols=[0, 2, 3],
                                    names=["pc", "x", "y"]) for f in st_["postcode_files"]])
        pc = pc[pc.x > 0]
        pc["sector"] = pc.pc.str.replace(r"\s+", " ", regex=True).str.strip().str[:-2].str.strip()
        secs = {s_ for z in st_["zones"].values() for s_ in z}
        sp_pc = pc[pc.sector.isin(secs)]
        cx, cy = sp_pc.x.mean(), sp_pc.y.mean()
        near_oa = oa[np.hypot(oa.x - cx, oa.y - cy) <= 70000].reset_index(drop=True)
        d, i = cKDTree(pc[["x", "y"]].values).query(near_oa[["x", "y"]].values)
        near_oa["sector"] = np.where(d < 1500, pc.sector.values[i], "")
        sp = oa_spend(near_oa, spend)
        groups = st_["groups"]

        def group_of(cn):
            for g, keys in groups.items():
                for k in keys:
                    if (k.startswith("bua11:") and str(cn.bua11_name).startswith(k[6:])) or cn["name"] == k:
                        return g
            return "elsewhere"
        grp = np.array([group_of(r) for _, r in c.iterrows()])
        L += [f"## {st_['title']}", "", st_["source"], ""]
        cols = list(groups) + ["elsewhere"]
        for zone, sample in st_["zones"].items():
            tot_w, model = 0.0, pd.Series(dtype=float)
            hh = 0
            for sec, n in sample.items():
                idx = np.where(near_oa.sector.values == sec)[0]
                if not len(idx) or not n:
                    continue
                ii, jj, _, share = huff_pairs(near_oa, c, sp, idx)
                spend_ = sp["total"][idx]
                g = pd.Series(spend_[ii] * share).groupby(grp[jj]).sum() / spend_.sum()
                model = model.add(g * n, fill_value=0)
                tot_w += n
                hh += int(near_oa.households.values[idx].sum())
            model = model / max(tot_w, 1)
            sv = pd.Series(st_["survey"][zone])
            sv["elsewhere"] = sv.get("elsewhere", 0) + max(0.0, 1 - sv.sum())
            show = [g for g in cols if sv.get(g, 0) >= 0.02 or model.get(g, 0) >= 0.02]
            own = max(sv.index, key=lambda g: sv[g])
            gap = 0.5 * sum(abs(sv.get(g, 0) - model.get(g, 0)) for g in cols)   # share of spend that would have to move
            summary.append((st_["title"].split(" (")[0].split(" Retail")[0].split(" Town")[0], zone, own, sv[own], model.get(own, 0), gap))
            L += [f"### Zone {zone} ({', '.join(sample)}; {int(sum(sample.values()))} interviews, {hh:,} households)", "",
                  "| | " + " | ".join(show) + " |", "|---|" + "---|" * len(show),
                  "| Survey | " + " | ".join(pct(sv.get(g, 0)) for g in show) + " |",
                  "| Model | " + " | ".join(pct(model.get(g, 0)) for g in show) + " |", "",
                  f"Out of line: {pct(gap)} of spend (half the sum of the differences).", ""]
    L = L[:4] + ["## Summary", "", "| Area | Zone | Main destination | Survey | Model | Out of line |", "|---|---|---|---|---|---|"] + \
        [f"| {a} | {z} | {o} | {pct(s_)} | {pct(m)} | {pct(gp)} |" for a, z, o, s_, m, gp in summary] + [""] + L[4:]
    open(os.path.join(RESULTS, "check_studies.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:20 + len(summary)]))


def compare(old_dir, label="the previous run"):
    """Which towns change against an earlier run's results/full/centres.csv and towns_5mi/towns.csv (copied to old_dir).
    Centres are matched by name and position (within 2 km), as centre numbers can change between runs."""
    new_c = pd.read_csv(os.path.join(FULL, "centres.csv"))
    old_c = pd.read_csv(os.path.join(old_dir, "centres.csv"))
    run = S["page"]["run"]
    new_t = pd.read_csv(os.path.join(RESULTS, run, "towns.csv"))
    old_t = pd.read_csv(os.path.join(old_dir, "towns.csv"))
    real = lambda d: d[~d.standalone.astype(bool)].reset_index(drop=True)
    a, b = real(old_c), real(new_c)
    tree = cKDTree(b[["x", "y"]].values)
    pairs = []
    for i, r in a.iterrows():
        near = tree.query_ball_point([r.x, r.y], 2000)
        same = [j for j in near if b.name[j] == r["name"]] or near
        if same:
            j = min(same, key=lambda j: np.hypot(b.x[j] - r.x, b.y[j] - r.y))
            pairs.append((i, j))
    m = pd.DataFrame([{**{f"{k}_old": a.at[i, k] for k in ["name", "is_town", "home_pull", "pull_type", "offer_tag", "floor_m2", "independents", "markets", "x", "y"]},
                       **{f"{k}_new": b.at[j, k] for k in ["name", "is_town", "home_pull", "pull_type", "offer_tag", "floor_m2", "independents", "markets"]}}
                      for i, j in pairs]).drop_duplicates("name_old")
    town_old, town_new = m.is_town_old.astype(bool), m.is_town_new.astype(bool)
    gained, lost = m[~town_old & town_new], m[town_old & ~town_new]
    both = m[town_old & town_new]
    moved = both[both.pull_type_old != both.pull_type_new]
    ck = S["check"]
    names = pd.read_parquet(cache("names.parquet"))
    home = names[(names.name == ck["around"]) & names.kind.isin(S["naming"]["town_types"])].iloc[0]
    m["miles"] = np.hypot(m.x_old - home.x, m.y_old - home.y) / 1609.34
    round_b = m[m.miles <= 15].sort_values("home_pull_new", ascending=False)
    lt_old, lt_new = set(old_t.name), set(new_t.name)
    L = [f"# What changed since {label}", "", f"Made {date.today()}. Centres are matched by name and position.", "",
         f"- Centres that pass the town test (outside and inside cities): {int(town_old.sum())} before, {int(town_new.sum())} now: "
         f"{len(gained)} gained, {len(lost)} lost.",
         f"- Pull type changed for {len(moved)} of the {len(both)} centres that are towns in both.",
         f"- Listed towns in the market-town run: {len(old_t)} before, {len(new_t)} now "
         f"({len(lt_new - lt_old)} new names on the list, {len(lt_old - lt_new)} gone).", "",
         f"## Round {ck['around']} (within 15 miles)", "",
         "| Centre | Miles | Keeps of home area, before | Now | Town? before / now | Pull type before | Now | Floor m2 before | Now | Independents before | Now |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    yn = lambda x: "yes" if x else "no"
    for r in round_b.itertuples():
        L.append(f"| {r.name_new} | {r.miles:.1f} | {r.home_pull_old:.0%} | {r.home_pull_new:.0%} | {yn(r.is_town_old)} / {yn(r.is_town_new)} | "
                 f"{r.pull_type_old} | {r.pull_type_new} | {r.floor_m2_old:,.0f} | {r.floor_m2_new:,.0f} | {r.independents_old} | {r.independents_new} |")
    L += ["", "## Towns gained", "", "| Centre | Keeps of home area, before | Now | Pull type now |", "|---|---|---|---|"]
    L += [f"| {r.name_new} | {r.home_pull_old:.0%} | {r.home_pull_new:.0%} | {r.pull_type_new} |" for r in gained.sort_values("home_pull_new", ascending=False).itertuples()]
    L += ["", "## Towns lost", "", "| Centre | Keeps of home area, before | Now | Pull type now |", "|---|---|---|---|"]
    L += [f"| {r.name_old} | {r.home_pull_old:.0%} | {r.home_pull_new:.0%} | {r.pull_type_new} |" for r in lost.sort_values("home_pull_old", ascending=False).itertuples()]
    flow = pd.crosstab(moved.pull_type_old, moved.pull_type_new)
    L += ["", "## Pull type changes (towns in both runs; rows before, columns now)", "", "| Before | " + " | ".join(flow.columns) + " |",
          "|---|" + "---|" * len(flow.columns)]
    L += [f"| {k} | " + " | ".join(str(v) for v in row) + " |" for k, row in flow.iterrows()]
    open(os.path.join(RESULTS, "changes.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:12]))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("prepare", "all"):
        prepare()
        prepare_overlays()
    if cmd in ("prepare", "sizes", "all"):
        prepare_categories()
        prepare_sizes()
    if cmd in ("check", "all"):
        check()
    if cmd in ("run", "all"):
        run()
    if cmd in ("validate", "all"):
        validate()
        check_studies()
    if cmd == "studies":
        check_studies()
    if cmd == "compare":
        compare(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "the previous run")
