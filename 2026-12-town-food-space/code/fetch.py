"""Download the open data for the town catchments analysis into raw/.

Run:  python -I fetch.py            (skips files already downloaded)
      python -I fetch.py --force    (downloads again)
      python -I fetch.py --refine   (also the extra files for refine.py, into raw/refine/: about 1.2 GB)

Everything here is open data under the Open Government Licence, except
Geolytix Retail Points (Geolytix open data licence: free to use, credit Geolytix).
"""
import concurrent.futures as cf
import json
import os
import sys
import time
import zipfile

import requests
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
S = yaml.safe_load(open(os.path.join(HERE, "settings.yaml")))
RAW = os.path.join(HERE, S["paths"]["raw"])
FORCE = "--force" in sys.argv

ARCGIS_ONS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
ARCGIS_ONS_EU = "https://services-eu1.arcgis.com/6BsumkdKnml1ntNV/arcgis/rest/services"
SOURCES = {
    "ts001.zip": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts001.zip",
    "ts041.zip": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts041.zip",
    "opname.zip": "https://api.os.uk/downloads/v1/products/OpenNames/downloads?area=GB&format=CSV&redirect",
    # OS Code-Point Open: a position for every postcode, to place FSA businesses that have no geocode.
    "codepo.zip": "https://api.os.uk/downloads/v1/products/CodePointOpen/downloads?area=GB&format=CSV&redirect",
    # Geolytix Retail Points v49 (Sept 2026), linked from geolytix.com/blog/supermarket-retail-points/
    "geolytix.zip": "https://drive.usercontent.google.com/download?id=1B8M7m86rQg2sx2TsHhFa2d-x-dZ1DbSy&export=download&confirm=t",
    "family_spending_wb3.xlsx": "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/personalandhouseholdfinances/expenditure/datasets/familyspendingworkbook3expenditurebyregion/fye2025/workbook3expenditurebyregion.xlsx",
}
# Stage 1b overlays.
SOURCES.update({
    "ts003.zip": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts003.zip",    # household composition
    "ts007a.zip": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts007a.zip",  # age by five-year bands
    "income_msoa.xlsx": "https://www.ons.gov.uk/file?uri=/employmentandlabourmarket/peopleinwork/earningsandworkinghours/datasets/smallareaincomeestimatesformiddlelayersuperoutputareasenglandandwales/financialyearending2023/datasetfinal.xlsx",
    "imd2025.csv": "https://assets.publishing.service.gov.uk/media/691ded56d140bbbaa59a2a7d/File_7_IoD2025_All_Ranks_Scores_Deciles_Population_Denominators.csv",
    "fsa_approved.csv": "https://fsaopendata.blob.core.windows.net/opendatacatalog/AppEstDec26.csv",
})
# Valuation Office 2026 rating list (from voaratinglists.blob.core.windows.net/html/rlidata.htm): list entries
# (address, description) and summary valuations (floor areas by type of space), for shop sizes.
VOA = "https://voaratinglists.blob.core.windows.net/downloads/uk-englandwales-ndr-2026-"
SOURCES.update({
    "voa_list_2026.zip": VOA + "listentries-compiled-epoch-0005-baseline-csv.zip",
    "voa_smv_2026.zip": VOA + "summaryvaluations-compiled-epoch-0005-baseline-csv.zip",
})
# Extra files for the refinement round (refine.py), in raw/refine/.
REFINE = {
    "ts045.zip": "https://www.nomisweb.co.uk/output/census/2021/census2021-ts045.zip",      # cars or vans per household
    "odwp01ew.zip": "https://www.nomisweb.co.uk/output/census/2021/odwp01ew.zip",           # travel to work, home to workplace
    # ONS house price statistics for small areas, dataset 2: median price paid by MSOA
    "hpssa2.zip": "https://www.ons.gov.uk/file?uri=/peoplepopulationandcommunity/housing/datasets/hpssadataset2medianhousepricebymsoaquarterlyrollingyear/current/hpssadataset2medianpricepaidbymsoa.zip",
    "openroads.zip": "https://api.os.uk/downloads/v1/products/OpenRoads/downloads?area=GB&format=GeoPackage&redirect",  # OS Open Roads
}
HISTORIC_ENGLAND = "https://services-eu1.arcgis.com/ZOdPfBS3aqqDYPUQ/arcgis/rest/services"
UA = {"User-Agent": "town-catchments/1.0 (open data analysis)"}


def path(name):
    return os.path.join(RAW, name)


def get(url, dest, **kw):
    if os.path.exists(dest) and os.path.getsize(dest) > 0 and not FORCE:
        return "kept"
    for attempt in range(4):
        try:
            with requests.get(url, stream=True, timeout=120, headers={**UA, **kw.get("headers", {})}) as r:
                r.raise_for_status()
                tmp = dest + ".part"
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                os.replace(tmp, dest)
                return "got"
        except Exception as e:  # network blips: back off and retry
            if attempt == 3:
                raise
            time.sleep(2 ** attempt * 3)


def arcgis_table(base, out, fields="*", geometry=False):
    """Page through an ArcGIS feature layer into a JSON-lines file."""
    dest = path(out)
    if os.path.exists(dest) and not FORCE:
        return "kept"
    n = requests.get(f"{base}/query", params={"where": "1=1", "returnCountOnly": "true", "f": "json"}, timeout=60).json()["count"]
    step = 1000
    def page(off):
        p = {"where": "1=1", "outFields": fields, "f": "json", "resultOffset": off,
             "resultRecordCount": step, "orderByFields": "OBJECTID" if geometry else "ObjectId",
             "returnGeometry": "true" if geometry else "false"}
        if geometry:
            p["outSR"] = 27700
        for attempt in range(5):
            try:
                d = requests.get(f"{base}/query", params=p, timeout=120).json()
                rows = []
                for ft in d["features"]:
                    a = ft["attributes"]
                    if geometry:
                        a["x"], a["y"] = ft["geometry"]["x"], ft["geometry"]["y"]
                    rows.append(a)
                return rows
            except Exception:
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"page {off} failed for {base}")
    with cf.ThreadPoolExecutor(6) as ex:
        pages = list(ex.map(page, range(0, n, step)))
    rows = [r for p in pages for r in p]
    assert len(rows) == n, (len(rows), n)
    with open(dest + ".part", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    os.replace(dest + ".part", dest)
    return f"got {n}"


def bua2011():
    """ONS Built-up Areas (Dec 2011) polygons: used to decide what counts as a city (conurbations stay whole)."""
    dest = path("bua2011.geojson")
    if os.path.exists(dest) and not FORCE:
        return "kept"
    base = f"{ARCGIS_ONS}/Built_up_Areas_Dec_2011_Boundaries_V2_2022/FeatureServer/0/query"
    feats = []
    for off in range(0, 6000, 500):
        p = {"where": "1=1", "outFields": "BUA11CD,BUA11NM", "outSR": 27700, "f": "geojson", "resultOffset": off,
             "resultRecordCount": 500, "orderByFields": "OBJECTID", "maxAllowableOffset": 10}
        d = requests.get(base, params=p, timeout=300).json()
        feats += d["features"]
        if len(d["features"]) < 500:
            break
    json.dump({"type": "FeatureCollection", "features": feats}, open(dest, "w"))
    return f"got {len(feats)}"


def fsa():
    """FSA food hygiene ratings: one XML file per council, England and Wales only."""
    d = os.path.join(RAW, "fsa")
    os.makedirs(d, exist_ok=True)
    auths = requests.get("https://api.ratings.food.gov.uk/Authorities",
                         headers={"x-api-version": "2", "accept": "application/json"}, timeout=60).json()["authorities"]
    keep = [a for a in auths if a["RegionName"] not in ("Scotland", "Northern Ireland")]
    json.dump(keep, open(os.path.join(d, "authorities.json"), "w"))
    def one(a):
        url = a["FileName"].replace("http://", "https://")
        return get(url, os.path.join(d, os.path.basename(url)))
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(one, keep))
    return f"{len(keep)} councils ({res.count('got')} new)"


def historic_england(layer, out, fields, step, extra=None):
    """A Historic England open data layer (listed buildings, conservation areas) as GeoJSON in British National Grid."""
    dest = os.path.join(RAW, "refine", out)
    if os.path.exists(dest) and not FORCE:
        return "kept"
    feats, off = [], 0
    while True:
        p = {"where": "1=1", "outFields": fields, "outSR": 27700, "f": "geojson", "resultOffset": off,
             "resultRecordCount": step, **(extra or {})}
        for attempt in range(5):
            try:
                r = requests.get(f"{HISTORIC_ENGLAND}/{layer}/query", params=p, timeout=120, headers=UA)
                r.raise_for_status()
                fs = r.json()["features"]
                break
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(3 * (attempt + 1))
        feats += fs
        off += len(fs)
        if len(fs) < step:
            break
    json.dump({"type": "FeatureCollection", "features": feats}, open(dest, "w"))
    return f"got {len(feats)}"


def refine_files():
    d = os.path.join(RAW, "refine")
    os.makedirs(d, exist_ok=True)
    for name, url in REFINE.items():
        print(f"refine/{name}: {get(url, os.path.join(d, name))}", flush=True)
    print("refine/conservation_areas.geojson:", historic_england("Conservation_Areas/FeatureServer/0", "conservation_areas.geojson",
                                                                 "NAME", 1000, {"maxAllowableOffset": 20}), flush=True)
    print("refine/listed_points.geojson:", historic_england("National_Heritage_List_for_England_NHLE_v02_VIEW/FeatureServer/0",
                                                            "listed_points.geojson", "Grade", 2000), flush=True)
    for z in ("hpssa2.zip", "openroads.zip"):
        zipfile.ZipFile(os.path.join(d, z)).extractall(d)


def main():
    os.makedirs(RAW, exist_ok=True)
    jobs = {name: (lambda u=url, n=name: get(u, path(n))) for name, url in SOURCES.items()}
    jobs["oa_centroids.jsonl"] = lambda: arcgis_table(
        f"{ARCGIS_ONS_EU}/2021_OA_Population_Weighted_Centroid/FeatureServer/0", "oa_centroids.jsonl", "CODE", geometry=True)
    jobs["oa_bua_region.jsonl"] = lambda: arcgis_table(
        f"{ARCGIS_ONS}/OA21_BUA22_LAD22_RGN22_EW_LU/FeatureServer/0", "oa_bua_region.jsonl",
        "OA21CD,BUA22CD,BUA22NM,LAD22NM,RGN22CD,RGN22NM")
    jobs["bua2011.geojson"] = bua2011
    jobs["oa_lsoa_msoa.jsonl"] = lambda: arcgis_table(
        f"{ARCGIS_ONS}/OA_LSOA_MSOA_EW_DEC_2021_LU_v3/FeatureServer/0", "oa_lsoa_msoa.jsonl", "OA21CD,LSOA21CD,MSOA21CD")
    jobs["oa_parish.jsonl"] = lambda: arcgis_table(
        f"{ARCGIS_ONS}/OA21_PARNCP25_LAD_CTYUA_RGN_CTRY_EW_LU/FeatureServer/0", "oa_parish.jsonl", "OA21CD,PARNCP25CD,PARNCP25NM")
    jobs["fsa"] = fsa
    for name, job in jobs.items():
        t = time.time()
        print(f"{name}: {job()} ({time.time() - t:.0f}s)", flush=True)
    for z in ("ts001.zip", "ts041.zip", "ts003.zip", "ts007a.zip", "opname.zip", "codepo.zip", "geolytix.zip", "voa_list_2026.zip", "voa_smv_2026.zip"):
        out = path(z[:-4])
        if not os.path.isdir(out) or FORCE:
            zipfile.ZipFile(path(z)).extractall(out)
    if "--refine" in sys.argv:
        refine_files()
    print("done")


if __name__ == "__main__":
    main()
