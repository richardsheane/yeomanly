"""One round of refinement against the council household surveys: why the model misses in market towns, and
whether a simple change brings it closer everywhere. Uses the four studies in settings.yaml (validate).

    python -I refine.py diagnose   # the gap in each zone against proximity, habit and cachet: results/refine_diagnose.md
    python -I refine.py fit        # fixes one at a time, fitted on all four and on three-test-one: results/refine_fit.md
    python -I refine.py age        # last round: the town's age, commuting and heritage, with the Vale study: results/refine_age.md
    python -I refine.py all        # all three (run `roads` first, once)

Needs the extra downloads in fetch.py (extra_refine). Nothing here changes the settings: what it finds is reported.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import towns  # noqa: E402
from towns import RAW, RESULTS  # noqa: E402

ON = None  # online share, set in harness()


# --- The four studies as one set of zones --------------------------------------------------------------------

def _sectors(files):
    pc = pd.concat([pd.read_csv(os.path.join(RAW, "codepo", "Data", "CSV", f"{f}.csv"), header=None, usecols=[0, 2, 3],
                                names=["pc", "x", "y"]) for f in files])
    pc = pc[pc.x > 0]
    pc["sector"] = pc.pc.str.replace(r"\s+", " ", regex=True).str.strip().str[:-2].str.strip()
    return pc


def _group_fn(groups, standalone_tag=False):
    def group_of(cn):
        for g, keys in groups.items():
            for k in keys:
                if (k.startswith("bua11:") and str(cn.bua11_name).startswith(k[6:] + " ")) or cn["name"] == k \
                        or (standalone_tag and cn.standalone and f"({k})" in cn["name"]):
                    return g
        return "elsewhere"
    return group_of


OWN = {"13 Thame": "Thame"}     # zones whose own town is not where most of them shop


def harness():
    """Every surveyed zone in the four studies: its Output Areas with a weight each (the sector's interviews spread
    over the sector by spend, or spend alone for Buckinghamshire), what each centre counts as for that study, and the
    survey's in-store shares. Returns (oa, names, fsa, stores, spend, c, Z)."""
    global ON
    oa, names, fsa, stores, spend = towns.load()
    c, _, _ = towns.find_centres(oa, names, fsa, stores)
    S = towns.S
    v = S["validate"]
    ON = S["online"]["share"]
    rows, zones = [], []

    def add(study, zone, sample, pc, groups, survey, own, standalone_tag=False, by_spend=False):
        secs = set(sample)
        near = oa[(oa.x > pc.x.min() - 2000) & (oa.x < pc.x.max() + 2000) & (oa.y > pc.y.min() - 2000) & (oa.y < pc.y.max() + 2000)]
        d, i = cKDTree(pc[["x", "y"]].values).query(near[["x", "y"]].values)
        sec = np.where(d < 1500, pc.sector.values[i], "")
        keep = np.isin(sec, list(secs))
        sub = near[keep].assign(sector=sec[keep])
        sp = towns.oa_spend(sub, spend)["total"]
        if by_spend:
            w = sp / sp.sum()
        else:
            tot = pd.Series(sp).groupby(sub.sector.values).transform("sum").values
            w = np.array([sample[s] for s in sub.sector]) * sp / tot
            w = w / w.sum()
        zid = len(zones)
        gf = _group_fn(groups, standalone_tag)
        zones.append(dict(study=study, zone=zone, survey=survey, own=own, groups=list(groups),
                          group=np.array([gf(r) for _, r in c.iterrows()]),
                          interviews=None if by_spend else int(sum(sample.values())), sectors=sorted(secs)))
        for k, (_, r) in enumerate(sub.iterrows()):
            rows.append((zid, r.oa, w[k]))

    wn = v["west_northants"]
    pc = _sectors(wn["postcode_files"])
    ms = pd.Series({}, dtype=float)
    for r in wn["main_food_shop"]:
        ms[r["group"]] = ms.get(r["group"], 0) + r["share"]
    ms = ms.drop("online") / (1 - wn["online_2021"])
    ms["elsewhere"] = 1 - ms.sum()
    add("West Northamptonshire", "10 Brackley", {k: n for k, n in wn["sample"].items() if n}, pc, wn["groups"],
        ms.to_dict(), "Brackley", standalone_tag=True)
    bk = v["buckinghamshire"]
    add("Buckinghamshire", "Buckingham and Winslow", {s: 1 for s in bk["sectors"]}, pc,
        {"local": bk["local_centres"]}, {"local": bk["keeps_locally"], "elsewhere": 1 - bk["keeps_locally"]}, "local",
        standalone_tag=True, by_spend=True)
    for key, st in v["studies"].items():
        pc = _sectors(st["postcode_files"])
        name = st["title"].split(" (")[0].split(" Retail")[0].split(" Town")[0]
        for zone, sample in st["zones"].items():
            sv = dict(st["survey"][zone])
            sv["elsewhere"] = sv.get("elsewhere", 0) + max(0.0, 1 - sum(sv.values()))
            own = OWN.get(zone, max(sv, key=sv.get))
            add(name, zone, {k: n for k, n in sample.items() if n}, pc, st["groups"], sv, own)
    zo = pd.DataFrame(rows, columns=["zone", "oa", "w"])
    zoa = oa.set_index("oa").loc[zo.oa.unique()].reset_index()
    pos = pd.Series(np.arange(len(zoa)), index=zoa.oa)
    zo["row"] = pos.loc[zo.oa].values
    Z = dict(zones=zones, zo=zo, zoa=zoa, sp=towns.oa_spend(zoa, spend)["total"])
    cflag = pd.Series(towns.city_oa(oa), index=oa.oa)
    Z["city"] = cflag.loc[zoa.oa].values
    return oa, names, fsa, stores, spend, c, Z


def add_road(Z, c, P, limit=60.0):
    """Road minutes for every pair, study by study (each on its own patch of the network)."""
    import time
    t0 = time.time()
    zo = Z["zo"]
    study_of_row = {}
    for zid, z in enumerate(Z["zones"]):
        for r in zo.row[zo.zone == zid]:
            study_of_row.setdefault(r, z["study"])
    srow = np.array([study_of_row[r] for r in range(P["n"])])
    out = np.full(len(P["ii"]), limit)
    oxy, cxy = Z["zoa"][["x", "y"]].values, c[["x", "y"]].values
    for st in np.unique(srow):
        sel = np.where(srow[P["ii"]] == st)[0]
        out[sel] = road_minutes(oxy, cxy, (P["ii"][sel], P["jj"][sel]), limit=limit)
        print(f"  road minutes, {st}: {len(sel):,} pairs, {len(np.unique(P['jj'][sel])):,} centres, {time.time()-t0:.0f}s", flush=True)
    P["t"] = out
    return P


def pairs(Z, c, road=None):
    """Every (zone Output Area, centre) pair in reach, as in towns.huff_pairs, with straight-line distance, road
    minutes if given, each slice's attractiveness, and which centre is the area's nearest (its own town)."""
    gv = towns.S["gravity"]
    zoa = Z["zoa"]
    reach = np.where(Z["city"], gv["city_reach_m"], gv["reach_m"])
    oxy = zoa[["x", "y"]].values
    lists = cKDTree(c[["x", "y"]].values).query_ball_point(oxy, reach)
    lens = np.fromiter((len(l) for l in lists), int, len(lists))
    ii = np.repeat(np.arange(len(zoa)), lens)
    jj = np.fromiter((j for l in lists for j in l), int, lens.sum())
    d = np.hypot(oxy[ii, 0] - c.x.values[jj], oxy[ii, 1] - c.y.values[jj])
    real = np.where(~c.standalone.values)[0]
    _, ni = cKDTree(c[["x", "y"]].values[real]).query(oxy)
    nearest = real[ni]
    P = dict(ii=ii, jj=jj, d=d, n=len(zoa), own=(nearest[ii] == jj), nearest=nearest,
             slices=[(g, s, c[f"att_{g}"].values[jj]) for g, s in towns.categories()], att=c.attractiveness.values[jj])
    if road is not None:
        P["t"] = road(ii, jj)
    return P


def shares(P, b=None, a=None, cost="line", loyalty=0.0, scale=None, tmin=2.0):
    """In-store share of each pair, as towns.huff_pairs, with optional changes: road minutes for distance, another
    decay b, and a loyalty bonus: the area's own (nearest) centre counts (1 + loyalty x scale) times as attractive."""
    gv = towns.S["gravity"]
    b = gv["b"] if b is None else b
    a = gv["a"] if a is None else a
    ii, n = P["ii"], P["n"]
    if cost == "line":
        decay = np.maximum(P["d"], gv["min_distance_m"]) ** b
    else:
        decay = np.maximum(P["t"], tmin) ** b
    m = 1.0 + loyalty * P["own"] * (1.0 if scale is None else scale[ii])
    w = P["att"] ** a * m / decay
    tot = np.bincount(ii, w, n)
    overall = w / np.maximum(tot[ii], 1e-300)
    share = np.zeros(len(ii))
    for g, s, a_g in P["slices"]:
        w = a_g ** a * m / decay
        t = np.bincount(ii, w, n)[ii]
        share += s * np.where(t > 0, w / np.maximum(t, 1e-300), overall)
    return share


def zone_fit(Z, P, share):
    """For each zone: model shares by group and the gap with the survey."""
    zo = Z["zo"]
    out = []
    # per-area group shares, zone by zone
    for zid, z in enumerate(Z["zones"]):
        part = zo[zo.zone == zid]
        rw = pd.Series(part.w.values, index=part.row.values)
        sel = np.isin(P["ii"], part.row.values)
        g = pd.Series(share[sel] * rw.loc[P["ii"][sel]].values).groupby(z["group"][P["jj"][sel]]).sum()
        g = g / rw.sum()
        cols = z["groups"] + ["elsewhere"]
        model = {k: float(g.get(k, 0.0)) for k in cols}
        sv = {k: float(z["survey"].get(k, 0.0)) for k in cols}
        gap = 0.5 * sum(abs(sv[k] - model[k]) for k in cols)
        out.append(dict(study=z["study"], zone=z["zone"], own=z["own"], survey_own=sv[z["own"]], model_own=model[z["own"]],
                        gap=gap, model=model, survey=sv))
    return pd.DataFrame(out)


# --- Road travel times (OS Open Roads) -------------------------------------------------------------------------

SPEED_KMH = {"Motorway": 100, "A Road": 65, "B Road": 50, "Minor Road": 45, "Local Road": 30,
             "Local Access Road": 20, "Restricted Local Access Road": 20, "Secondary Access Road": 20}
DUAL_A_KMH = 85          # A roads on a dual carriageway
URBAN_CAP_KMH = 32       # inside a built-up area, nothing but motorways goes faster than this on average (traffic, junctions)


def prepare_roads():
    """The road network as a graph: cache/roads.npz with node positions and each link's minutes by car.
    Speeds are rough averages by road type (SPEED_KMH), capped inside built-up areas."""
    import pyogrio
    import shapely
    gp = os.path.join(RAW, "refine", "Data", "oproad_gb.gpkg")
    nodes = pyogrio.read_dataframe(gp, layer="road_node", columns=["id"])
    nid = pd.Series(np.arange(len(nodes)), index=nodes.id.values)
    nx, ny = nodes.geometry.x.values, nodes.geometry.y.values
    links = pyogrio.read_dataframe(gp, layer="road_link", read_geometry=False,
                                   columns=["road_function", "form_of_way", "length", "start_node", "end_node"])
    u = nid.reindex(links.start_node.values).values
    v = nid.reindex(links.end_node.values).values
    ok = ~(np.isnan(u) | np.isnan(v))
    links, u, v = links[ok], u[ok].astype(np.int64), v[ok].astype(np.int64)
    kmh = links.road_function.map(SPEED_KMH).fillna(20).values.astype(float)
    dual = links.form_of_way.isin(["Dual Carriageway", "Collapsed Dual Carriageway"]).values
    kmh = np.where((links.road_function.values == "A Road") & dual, DUAL_A_KMH, kmh)
    # Built-up areas (2011): a link counts as urban if both ends are inside one.
    bua = pyogrio.read_dataframe(os.path.join(RAW, "bua2011.geojson"))
    # (the file says WGS84, but its coordinates are British National Grid, like everything else here)
    tree = shapely.STRtree(bua.geometry.values)
    pts = shapely.points(nx, ny)
    hit = tree.query(pts, predicate="intersects")
    urban = np.zeros(len(nodes), bool)
    urban[hit[0]] = True
    kmh = np.where(urban[u] & urban[v] & (links.road_function.values != "Motorway"), np.minimum(kmh, URBAN_CAP_KMH), kmh)
    minutes = links.length.values.astype(float) / 1000 / kmh * 60
    np.savez_compressed(towns.cache("roads.npz"), x=nx, y=ny, u=u, v=v, minutes=minutes, urban=urban)
    print(f"roads: {len(nodes):,} nodes, {len(links):,} links, {urban.mean():.0%} of nodes in built-up areas")


ACCESS_KMH = 20          # from an Output Area's centre, or a centre's position, to the nearest road node


def road_minutes(xy_from, xy_to, pairs_ij, limit=60.0, pad_m=45000):
    """Minutes by road for each pair (i, j): from point i in xy_from to point j in xy_to. Dijkstra runs from each
    destination over the network within pad_m of all the points, and is cut off at limit minutes (beyond: limit)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra
    R = np.load(towns.cache("roads.npz"))
    x, y = R["x"], R["y"]
    allxy = np.vstack([xy_from, xy_to])
    lo, hi = allxy.min(0) - pad_m, allxy.max(0) + pad_m
    inb = (x > lo[0]) & (x < hi[0]) & (y > lo[1]) & (y < hi[1])
    idx = np.where(inb)[0]
    loc = -np.ones(len(x), np.int64)
    loc[idx] = np.arange(len(idx))
    u, v, m = R["u"], R["v"], R["minutes"]
    keep = inb[u] & inb[v]
    g = coo_matrix((m[keep], (loc[u[keep]], loc[v[keep]])), shape=(len(idx), len(idx))).tocsr()
    t = cKDTree(np.c_[x[idx], y[idx]])
    df, nf = t.query(xy_from)
    dt, nt = t.query(xy_to)
    acc_f = df / 1000 / ACCESS_KMH * 60
    acc_t = dt / 1000 / ACCESS_KMH * 60
    ii, jj = pairs_ij
    out = np.full(len(ii), limit)
    dests = np.unique(jj)
    order = np.argsort(jj, kind="stable")
    starts = np.searchsorted(jj[order], dests)
    ends = np.searchsorted(jj[order], dests, side="right")
    for k in range(0, len(dests), 64):
        batch = dests[k:k + 64]
        D = dijkstra(g, directed=False, indices=nt[batch], limit=limit)
        for r, j in enumerate(batch):
            sel = order[starts[k + r]:ends[k + r]]
            out[sel] = np.minimum(D[r, nf[ii[sel]]] + acc_f[ii[sel]] + acc_t[j], limit)
    return out


# --- Diagnosis: the gap against proximity, habit and cachet -----------------------------------------------------

def town_measures(Z, c, oa, stores):
    """For each zone's own town: proximity (to the nearest bigger centre, to the nearest big supermarket outside it,
    straight line and by road), habit (no car, 65 and over, out-commuting, among the zone's households) and cachet
    (house price premium, listed buildings, conservation area, independents' share of floor space)."""
    import pyogrio
    import shapely
    ex = pd.read_parquet(towns.cache("oa_extra.parquet")).set_index("oa")
    zo, zoa = Z["zo"], Z["zoa"]
    rd = os.path.join(RAW, "refine")
    import zipfile
    with zipfile.ZipFile(os.path.join(rd, "ts045.zip")) as zf:
        car = pd.read_csv(zf.open("census2021-ts045-oa.csv")).set_index("geography code")
    car = car.iloc[:, 2:4]
    car.columns = ["hh", "nocar"]
    odc = towns.cache("commute_zone_oas.csv")       # travel to work by Output Area, for the zones' areas only
    if not os.path.exists(odc) or not set(zoa.oa) <= set(pd.read_csv(odc, usecols=["home"]).home):
        keep = set(zoa.oa)
        parts = []
        with zipfile.ZipFile(os.path.join(rd, "odwp01ew.zip")) as zf:
            for ch in pd.read_csv(zf.open("ODWP01EW_OA.csv"), usecols=[0, 2, 4, 6], chunksize=2_000_000):
                ch.columns = ["home", "work", "kind", "n"]
                parts.append(ch[ch.home.isin(keep)])
        pd.concat(parts).to_csv(odc, index=False)
    od = pd.read_csv(odc)
    od = od[od.kind == 3]                           # people who travel to a workplace in the UK (not home workers)
    hpc = towns.cache("house_prices_msoa.csv")
    if not os.path.exists(hpc):
        hp = pd.read_excel(os.path.join(rd, "HPSSA Dataset 2 - Median price paid by MSOA.xls"), sheet_name="1a", header=5)
        pd.DataFrame({"msoa": hp["MSOA code"], "median": pd.to_numeric(hp.iloc[:, -1], errors="coerce")}).to_csv(hpc, index=False)
    hp = pd.read_csv(hpc).set_index("msoa")["median"]
    lb = pyogrio.read_dataframe(os.path.join(rd, "listed_points.geojson"))
    # Both were asked for in British National Grid (the files say WGS84, but the coordinates are metres).
    lbxy = shapely.get_coordinates(shapely.centroid(lb.geometry.values))
    ca = pyogrio.read_dataframe(os.path.join(rd, "conservation_areas.geojson"))
    ca_tree = shapely.STRtree(ca.geometry.values)
    bua = pyogrio.read_dataframe(os.path.join(RAW, "bua2011.geojson")).set_index("BUA11NM")
    lbtree = cKDTree(lbxy)
    msoa_of = ex.msoa
    oa_m = oa.set_index("oa")
    big = stores.merge(pd.read_parquet(towns.cache("store_sizes.parquet")), on="id")
    big = big[big.m2 >= 2500]
    real = c[~c.standalone]
    out = []
    for zid, z in enumerate(Z["zones"]):
        mine = c[(z["group"] == z["own"]) & ~c.standalone.values]
        if not len(mine):
            continue
        main = mine.sort_values("attractiveness").iloc[-1]
        town_buas = set(mine.bua11_name.dropna())
        part = zo[zo.zone == zid]
        codes = zoa.oa.values[part.row.values]
        w = part.w.values
        # habit
        cc = car.reindex(codes)
        ok = (cc.hh > 0).values
        nocar = float((w[ok] * cc.nocar.values[ok] / cc.hh.values[ok]).sum() / w[ok].sum())
        e = ex.reindex(codes)
        old = np.nansum(w * e.age_65plus / e.age_total) / w.sum()
        in_town = oa_m.bua11_name.isin(town_buas)
        town_oas = set(oa_m.index[in_town])
        homes = pd.Series(w, index=codes)
        o = od[od.home.isin(homes.index)]
        g = o.assign(out=~o.work.isin(town_oas)).groupby(["home", "out"]).n.sum().unstack(fill_value=0)
        outshare = (g.get(True, 0) / g.sum(1)).reindex(homes.index)
        ok = outshare.notna().values
        outc = float((outshare[ok] * homes[ok]).sum() / homes[ok].sum())
        # MSOAs by how many of the town's people they hold
        tp_m = oa_m.people[in_town].groupby(msoa_of.reindex(oa_m.index[in_town]).values).sum()
        all_m = oa_m.people.groupby(msoa_of.reindex(oa_m.index).values).sum()
        frac = (tp_m / all_m).reindex(all_m.index).fillna(0)
        # proximity
        bigger = real[(real.attractiveness >= 2 * main.attractiveness) & ~real.bua11_name.isin(town_buas)]
        db = np.hypot(bigger.x - main.x, bigger.y - main.y)
        jb = db.values.argmin()
        bs = big
        ds = np.hypot(bs.x.values - main.x, bs.y.values - main.y)
        # a big supermarket outside the town: not in its built-up area, and not on its edge (3 km)
        tb = bua.loc[[b for b in town_buas if b in bua.index]].geometry
        inside = shapely.contains_xy(shapely.union_all(tb.values), bs.x.values, bs.y.values) if len(tb) else np.zeros(len(bs), bool)
        ds = np.where(inside | (ds < 3000), np.inf, ds)
        js = ds.argmin()
        rt = road_minutes(np.array([[main.x, main.y]] * 2), np.array([[bigger.x.values[jb], bigger.y.values[jb]],
                                                                      [bs.x.values[js], bs.y.values[js]]]),
                          (np.array([0, 1]), np.array([0, 1])), limit=120)
        # cachet
        # the town's price: its MSOAs' medians, each weighted by the town's people in it; round it: MSOAs within
        # 25 km with under a tenth of their people in the town
        pr = hp.reindex(tp_m.index)
        tp = float((pr * tp_m).sum() / tp_m[pr.notna()].sum())
        mx = oa_m.groupby(msoa_of.reindex(oa_m.index).values)[["x", "y"]].mean()
        dd = np.hypot(mx.x - main.x, mx.y - main.y)
        around = [m for m in mx.index[(dd < 25000)] if frac.get(m, 0) < 0.1]
        prem = tp / hp.reindex(around).median() - 1
        geom = shapely.union_all(tb.values) if len(tb) else shapely.Point(main.x, main.y).buffer(1500)
        nlb = int(shapely.contains_xy(geom, lbxy[:, 0], lbxy[:, 1]).sum())
        people = int(oa_m.people[in_town].sum())
        has_ca = len(ca_tree.query(shapely.Point(main.x, main.y).buffer(400), predicate="intersects")) > 0
        out.append(dict(zone=zid, study=z["study"], zone_name=z["zone"], town=main["name"], floor_m2=main.attractiveness,
                        people=people, bigger=bigger.name.values[jb], bigger_km=db.values[jb] / 1000, bigger_min=rt[0],
                        big_store=f"{bs.retailer.values[js]} {bs.town.values[js]}", big_store_km=ds[js] / 1000, big_store_min=rt[1],
                        no_car=nocar, aged_65=old, out_commute=outc, price_premium=prem,
                        listed_per_1000=1000 * nlb / max(people, 1), conservation_area=has_ca,
                        indep_share=main.indep_m2 / max(main.attractiveness, 1)))
    return pd.DataFrame(out)


MARKET_TOWN_ZONES = ["10 Brackley", "Buckingham and Winslow", "2 Kington", "3 Leominster", "4 Bromyard", "5 Ledbury",
                     "6 Ross-on-Wye", "1 Saffron Walden", "3 Great Dunmow", "4 Royston area", "5 Haverhill and Sawston",
                     "1 Abingdon", "4 Faringdon", "5 Wantage and Grove", "6 Didcot", "7 Wallingford and Goring", "9 Henley-on-Thames", "13 Thame"]
SMALL_SAMPLE = ["2 Kington", "4 Bromyard"]


def diagnose(oa, stores, c, Z, P):
    from scipy.stats import spearmanr
    f = zone_fit(Z, P, shares(P))
    m = town_measures(Z, c, oa, stores)
    m["gap_own"] = (f.survey_own - f.model_own).values[m.zone.values]
    m["survey_own"] = f.survey_own.values[m.zone.values]
    m["model_own"] = f.model_own.values[m.zone.values]
    m.to_csv(os.path.join(RESULTS, "full", "refine_measures.csv"), index=False)
    mt = m[m.zone_name.isin(MARKET_TOWN_ZONES) & m.study.isin(STUDIES)]     # the first four studies (the Vale: refine_age.md)
    mt9 = mt[~mt.zone_name.isin(SMALL_SAMPLE)]
    cols = [("floor_m2", "Food floor space in the town"), ("people", "People in the town"),
            ("bigger_km", "Distance to the nearest centre twice the size"), ("bigger_min", "Minutes by road to it"),
            ("big_store_km", "Distance to the nearest big supermarket (2,500 m2+) outside the town"), ("big_store_min", "Minutes by road to it"),
            ("no_car", "Households without a car (zone)"), ("aged_65", "People aged 65 and over (zone)"),
            ("out_commute", "Commuters working outside the town (zone)"),
            ("price_premium", "House price premium on the area round it (25 km)"), ("listed_per_1000", "Listed buildings per 1,000 people"),
            ("conservation_area", "Town centre in a conservation area"), ("indep_share", "Independents' share of the town's food floor space")]
    rows = []
    for k, label in cols:
        r11 = spearmanr(mt[k].astype(float), mt.gap_own).statistic
        r9 = spearmanr(mt9[k].astype(float), mt9.gap_own).statistic
        rows.append((label, r11, r9))
    return m, rows


# --- Fixes, one at a time, fitted on all four studies and on three-test-one ---------------------------------------

def centre_listed(c, oa):
    """Listed buildings per 1,000 people in each centre's built-up area (2011), England only (Historic England)."""
    import pyogrio
    import shapely
    lb = pyogrio.read_dataframe(os.path.join(RAW, "refine", "listed_points.geojson"))
    xy = shapely.get_coordinates(shapely.centroid(lb.geometry.values))
    bua = pyogrio.read_dataframe(os.path.join(RAW, "bua2011.geojson"))
    hit = shapely.STRtree(bua.geometry.values).query(shapely.points(xy[:, 0], xy[:, 1]), predicate="within")
    n = pd.Series(np.bincount(hit[1], minlength=len(bua)), index=bua.BUA11NM.values).groupby(level=0).sum()
    people = oa.groupby("bua11_name").people.sum()
    per = (1000 * n / people.reindex(n.index)).replace([np.inf], np.nan)
    return c.bua11_name.map(per).fillna(0).values


STUDIES = ["West Northamptonshire", "Buckinghamshire", "Herefordshire", "Uttlesford"]
VALE = "Vale of White Horse and South Oxfordshire"
BIG_TOWN_ZONES = ["1A Hereford City", "1B Hereford Rural", "2 Stansted and Takeley", "6 Braintree and Chelmsford edge",
                  "3 Botley and Cumnor", "8 Wargrave and Twyford edge", "12 Berinsfield and Wheatley"]


def score(f, studies=STUDIES):
    """Mean out-of-line share across zones, each study counting the same."""
    return float(np.mean([f[f.study == s].gap.mean() for s in studies]))


def fixes(P, listed, age=None, only=None):
    """name: (setting it fits, grid, the change as keyword arguments to shares)."""
    s = listed[P["nearest"]] / 20.0           # 1 at 20 listed buildings per 1,000 people (Ledbury, Leominster, Saffron Walden)
    out = {
        "a. road minutes instead of straight-line distance": ("decay on minutes", np.round(np.arange(1.0, 6.01, 0.1), 2),
                                                             lambda v: dict(cost="road", b=v)),
        "b. a steeper distance decay": ("decay b", np.round(np.arange(1.5, 6.01, 0.1), 2), lambda v: dict(b=v)),
        "c. one own-town loyalty bonus": ("bonus", np.round(np.arange(0, 20.01, 0.25), 2), lambda v: dict(loyalty=v)),
        "d. a loyalty bonus that scales with listed buildings": ("bonus at 20 per 1,000", np.round(np.arange(0, 20.01, 0.25), 2),
                                                               lambda v: dict(loyalty=v, scale=s)),
        "e. big stores pulling more than their size, with a steeper decay": (
            "floor-space power a, decay b", [(a, b) for a in np.round(np.arange(1.0, 1.61, 0.1), 2) for b in np.arange(2.0, 4.01, 0.25)],
            lambda v: dict(a=v[0], b=v[1])),
    }
    if age is not None:
        ag = age[P["nearest"]]
        out["f. a loyalty bonus that scales with the town's median age"] = (
            "bonus per 10 years over, starting age", [(l, a0) for l in np.arange(0, 20.01, 0.5) for a0 in range(34, 49)],
            lambda v: dict(loyalty=v[0], scale=np.maximum(ag - v[1], 0) / 10))
    return {k: v for k, v in out.items() if only is None or k[0] in only}


def fit_all(Z, P, listed, age=None, only=None, studies=STUDIES):
    base = zone_fit(Z, P, shares(P))
    res = {}
    for name, (what, grid, kw) in fixes(P, listed, age, only).items():
        grid = [tuple(v) if isinstance(v, tuple) else v for v in grid]
        fits = {v: zone_fit(Z, P, shares(P, **kw(v))) for v in grid}
        best = min(grid, key=lambda v: score(fits[v], studies))
        loso = {}
        for held in [s for s in fits[best].study.unique()]:
            rest = [s for s in studies if s != held]
            v = min(grid, key=lambda v: score(fits[v], rest))
            loso[held] = (v, fits[v][fits[v].study == held].gap.mean(), base[base.study == held].gap.mean())
        res[name] = dict(what=what, best=best, fit=fits[best], loso=loso, fits=fits)
    return base, res


def verdict(base, f, studies=STUDIES):
    """The adoption test: most market-town zones closer in every study, Zone 10 and the big towns not spoiled."""
    notes, ok = [], True
    base, f = base[base.study.isin(studies)].reset_index(drop=True), f[f.study.isin(studies)].reset_index(drop=True)
    for st in studies:
        b, a = base[base.study == st], f[f.study == st]
        mt = b.zone.isin(MARKET_TOWN_ZONES).values
        closer = int((a.gap.values[mt] < b.gap.values[mt] - 0.005).sum())
        need = int(np.floor(mt.sum() / 2) + 1)
        if st == "West Northamptonshire":
            worse = a.gap.values[0] > b.gap.values[0] + 0.02 or abs(a.survey_own.values[0] - a.model_own.values[0]) > 0.05
            ok &= not worse
            notes.append(f"Zone 10 {'spoiled' if worse else 'kept'} (Brackley {a.model_own.values[0]:.0%} against the survey's {a.survey_own.values[0]:.0%})")
        else:
            ok &= closer >= need
            notes.append(f"{st}: {closer} of {mt.sum()} market-town zones closer")
    big = base.zone.isin(BIG_TOWN_ZONES).values
    spoiled = [z for z, x, y in zip(base.zone[big], base.gap[big], f.gap[big]) if y > x + 0.03]
    ok &= not spoiled
    notes.append("big towns kept" if not spoiled else "big towns spoiled: " + ", ".join(spoiled))
    return ok, notes


# --- Last round: the town's own profile (2022 built-up area) --------------------------------------------------

AGE_BANDS = [(0, 5), (5, 10), (10, 15), (15, 20), (20, 25), (25, 30), (30, 35), (35, 40), (40, 45), (45, 50), (50, 55),
             (55, 60), (60, 65), (65, 70), (70, 75), (75, 80), (80, 85), (85, 95)]


def town_profile(oa):
    """For every 2022 built-up area: people, median age (from five-year bands), share aged 65 and over, share of
    commuters who work outside it (Census 2021, people travelling to a workplace, home workers left out) and listed
    buildings per 1,000 people. Cached in cache/town_profile.csv."""
    import zipfile
    import pyogrio
    import shapely
    out = towns.cache("town_profile.csv")
    if os.path.exists(out):
        return pd.read_csv(out, index_col=0)
    ages = pd.read_csv(os.path.join(RAW, "ts007a", "census2021-ts007a-oa.csv")).set_index("geography code").iloc[:, 3:]
    bua = oa.set_index("oa").bua
    a = ages.groupby(bua.reindex(ages.index).values).sum()
    cum = a.cumsum(1).values
    half = cum[:, -1] / 2
    med = []
    for k in range(len(a)):
        i = int(np.searchsorted(cum[k], half[k]))
        lo, hi = AGE_BANDS[i]
        below = cum[k, i - 1] if i else 0
        med.append(lo + (hi - lo) * (half[k] - below) / max(a.values[k, i], 1))
    prof = pd.DataFrame({"people": cum[:, -1], "median_age": med, "aged_65": a.iloc[:, 13:].sum(1).values / np.maximum(cum[:, -1], 1)},
                        index=a.index)
    tot, outn = pd.Series(dtype=float), pd.Series(dtype=float)
    with zipfile.ZipFile(os.path.join(RAW, "refine", "odwp01ew.zip")) as zf:
        for ch in pd.read_csv(zf.open("ODWP01EW_OA.csv"), usecols=[0, 2, 4, 6], chunksize=2_000_000):
            ch.columns = ["home", "work", "kind", "n"]
            ch = ch[ch.kind == 3]
            hb = bua.reindex(ch.home.values).values
            wb = bua.reindex(ch.work.values).values
            ok = pd.notna(hb)
            tot = tot.add(pd.Series(ch.n.values[ok]).groupby(hb[ok]).sum(), fill_value=0)
            o = ok & (hb != wb)
            outn = outn.add(pd.Series(ch.n.values[o]).groupby(hb[o]).sum(), fill_value=0)
    prof["out_commute"] = (outn / tot).reindex(prof.index)
    lb = pyogrio.read_dataframe(os.path.join(RAW, "refine", "listed_points.geojson"))
    xy = shapely.get_coordinates(shapely.centroid(lb.geometry.values))
    _, i = cKDTree(oa[["x", "y"]].values).query(xy)
    # a listed building counts for the built-up area of its nearest Output Area centre, if that is within 300 m
    d = np.hypot(oa.x.values[i] - xy[:, 0], oa.y.values[i] - xy[:, 1])
    nb = pd.Series(oa.bua.values[i][d < 300]).value_counts()
    prof["listed_per_1000"] = 1000 * nb.reindex(prof.index).fillna(0) / prof.people
    prof.to_csv(out)
    return prof


def diagnose_town(m, c, oa):
    """The gap against the own town's profile, and how tangled the measures are with each other."""
    from scipy.stats import spearmanr
    prof = town_profile(oa)
    bua_of = {r["name"]: r.bua for _, r in c[~c.standalone].iterrows()}
    t = m.copy()
    for k in ["people", "median_age", "aged_65", "out_commute", "listed_per_1000"]:
        t["town_" + k] = [prof[k].get(bua_of.get(n), np.nan) for n in t.town]
    mt = t[t.zone_name.isin(MARKET_TOWN_ZONES)]
    mt9 = mt[~mt.zone_name.isin(SMALL_SAMPLE)]
    cols = [("town_median_age", "Median age (town)"), ("town_aged_65", "Aged 65 and over (town)"),
            ("town_out_commute", "Commuters working outside the town (town)"), ("town_people", "People (town)"),
            ("aged_65", "Aged 65 and over (zone)"), ("out_commute", "Commuters working outside the town (zone)"),
            ("town_listed_per_1000", "Listed buildings per 1,000 people (town)"), ("price_premium", "House price premium")]
    rows = [(lbl, spearmanr(mt[k], mt.gap_own).statistic, spearmanr(mt9[k], mt9.gap_own).statistic) for k, lbl in cols]
    tangle = pd.DataFrame([[spearmanr(mt9[a], mt9[b]).statistic for b, _ in cols] for a, _ in cols],
                          index=[l for _, l in cols], columns=[l for _, l in cols])
    return t, rows, tangle


def report_age(t, rows_sets, tangle, base, fitted):
    S5 = STUDIES + [VALE]
    short = {VALE: "Vale"}
    L = ["# Last round: the town's age, commuting and heritage", "",
         f"Made {pd.Timestamp.today().date()}. The same gaps as results/refine_diagnose.md, now against the own town's profile "
         "(its 2022 built-up area, Census 2021): median age (from five-year bands), share aged 65 and over, the share of its "
         "commuters who work outside it (home workers left out), people and listed buildings per 1,000 people. A fifth study, "
         "the Vale of White Horse and South Oxfordshire household survey (July 2022), was added for contrast: Didcot is young and "
         "growing, Wallingford, Henley and Thame old and historic. Made by `python -I refine.py age`.", "",
         "## The towns", "",
         "| Zone | Town | Survey | Model | Gap | People | Median age | 65+ | Work outside town | Listed per 1,000 | Price premium |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in t[t.zone_name.isin(MARKET_TOWN_ZONES)].iterrows():
        L.append(f"| {short.get(r.study, r.study)}: {r.zone_name} | {r.town} | {pct(r.survey_own)} | {pct(r.model_own)} | {100 * r.gap_own:+.0f} | "
                 f"{r.town_people:,.0f} | {r.town_median_age:.1f} | {pct(r.town_aged_65)} | {pct(r.town_out_commute)} | "
                 f"{r.town_listed_per_1000:.0f} | {100 * r.price_premium:+.0f}% |")
    L += ["", "## Which go with the gap (rank correlation)", "",
          "The first four columns are the nine market towns of the first four studies, in four versions, because one choice matters: "
          "Buckingham and Winslow (a young town with a big gap, but a zone and a definition of local we couldn't check) or Bishop's "
          "Stortford (from the Stansted and Takeley zone, whose people live in villages round it). The last two add the seven Vale "
          "towns. Kington and Bromyard (16 and 31 interviews, and Kington cut off from Hereford by the model's reach) are left out of all but the last.", ""]
    sets = list(rows_sets)
    L += ["| Measure | " + " | ".join(sets) + " |", "|---|" + "---|" * len(sets)]
    for k, lbl in [("town_median_age", "Median age (town)"), ("town_aged_65", "Aged 65 and over (town)"),
                   ("town_out_commute", "Work outside the town (town)"), ("town_people", "People (town)"),
                   ("town_listed_per_1000", "Listed buildings per 1,000 (town)"), ("price_premium", "House price premium")]:
        L.append(f"| {lbl} | " + " | ".join(f"{rows_sets[s][k]:+.2f}" for s in sets) + " |")
    L += ["", "## How tangled they are (rank correlation between measures, the 16 market towns)", "",
          "| | " + " | ".join(tangle.columns) + " |", "|---|" + "---|" * len(tangle.columns)]
    for i, r in tangle.iterrows():
        L.append(f"| {i} | " + " | ".join(f"{x:+.2f}" for x in r.values) + " |")
    L += ["", "## The fixes: a loyalty bonus scaled by the town's median age, against a plain bonus and one scaled by listed buildings", "",
          "Fitted on the first four studies, then tested on the Vale (which none of them saw), and fitted on all five with each "
          "left out in turn. Out of line, by study:", "",
          "| Fix | Fitted on | Fitted value | " + " | ".join(short.get(s, s) for s in S5) + " | Passes? |", "|---|---|---|" + "---|" * len(S5) + "---|",
          "| as now | | | " + " | ".join(pct(base[base.study == s].gap.mean()) for s in S5) + " | |"]
    show = lambda v: f"{v[0]:g} per 10 years over {v[1]}" if isinstance(v, tuple) else f"{v:g}"
    notes_all = []
    for tag, res in fitted.items():
        for n, r in res.items():
            f = r["fit"]
            ok, notes = verdict(base, f, S5)
            L.append(f"| {n.split(' ', 1)[1]} | {tag} | {show(r['best'])} | " + " | ".join(pct(f[f.study == s].gap.mean()) for s in S5)
                     + f" | {'yes' if ok else 'no'} |")
            if tag == "five":
                notes_all.append((n, r, notes))
    L += ["", "Fitted on four of the five, tested on the fifth (as now, then with the fix):", "",
          "| Fix | " + " | ".join(f"{short.get(s, s)} held out" for s in S5) + " |", "|---|" + "---|" * len(S5)]
    for n, r, _ in notes_all:
        L.append(f"| {n.split(' ', 1)[1]} | " + " | ".join(f"{pct(r['loso'][s][2])} to {pct(r['loso'][s][1])}" for s in S5) + " |")
    L += ["", "Why each fails (fitted on all five):", ""]
    L += [f"- {n.split(' ', 1)[1]}: " + "; ".join(notes) + "." for n, r, notes in notes_all]
    f = fitted["four"][[k for k in fitted["four"] if k.startswith("f.")][0]]["fit"]
    L += ["", "## The Vale towns, with the age bonus fitted on the first four", "", "| Zone | Survey | As now | With the age bonus |", "|---|---|---|---|"]
    for k in np.where((base.study == VALE).values)[0]:
        L.append(f"| {base.zone[k]} ({base.own[k]}) | {pct(base.survey_own[k])} | {pct(base.model_own[k])} | {pct(f.model_own[k])} |")
    L.append("")
    open(os.path.join(RESULTS, "refine_age.md"), "w").write("\n".join(L) + "\n")


EIGHT = ["10 Brackley", "3 Leominster", "5 Ledbury", "6 Ross-on-Wye", "1 Saffron Walden", "3 Great Dunmow", "4 Royston area",
        "5 Haverhill and Sawston"]
VALE7 = ["1 Abingdon", "4 Faringdon", "5 Wantage and Grove", "6 Didcot", "7 Wallingford and Goring", "9 Henley-on-Thames", "13 Thame"]
SETS = {
    "9 with Buckingham": EIGHT + ["Buckingham and Winslow"],
    "9 with Bishop's Stortford": EIGHT + ["2 Stansted and Takeley"],
    "10, both": EIGHT + ["Buckingham and Winslow", "2 Stansted and Takeley"],
    "8, neither": EIGHT,
    "16: 9 with Buckingham and the 7 Vale towns": EIGHT + ["Buckingham and Winslow"] + VALE7,
    "all 18 market towns": EIGHT + ["Buckingham and Winslow", "2 Kington", "4 Bromyard"] + VALE7,
}



def pct(x):
    return f"{100 * x:.0f}%"


def report_diagnose(m, rows):
    L = ["# Why the model misses in market towns: a diagnosis", "",
         f"Made {pd.Timestamp.today().date()}. For each surveyed zone, the gap between the survey's in-store main food share for "
         "the zone's own town and the model's (positive: the survey keeps more in town than the model), lined up against possible "
         "explanations. Zones, sectors and survey shares as in results/check_west_northants.md and results/check_studies.md. "
         "Made by `python -I refine.py diagnose`.", "",
         "## The measures, zone by zone", "",
         "| Zone | Town | Survey | Model | Gap | Food floor m2 | Nearest centre twice the size | km | min | Nearest big supermarket outside | km | min | No car | 65+ | Work outside town | Price premium | Listed per 1,000 | Independents' floor share |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in m.iterrows():
        bigger = "" if r.bigger_km > 100 else r.bigger
        L.append(f"| {r.study}: {r.zone_name} | {r.town} | {pct(r.survey_own)} | {pct(r.model_own)} | {100 * r.gap_own:+.0f} | "
                 f"{r.floor_m2:,.0f} | {bigger} | {'' if not bigger else f'{r.bigger_km:.0f}'} | {'' if not bigger else f'{r.bigger_min:.0f}'} | "
                 f"{r.big_store} | {r.big_store_km:.0f} | {r.big_store_min:.0f} | {pct(r.no_car)} | {pct(r.aged_65)} | {pct(r.out_commute)} | "
                 f"{100 * r.price_premium:+.0f}% | {r.listed_per_1000:.0f} | {pct(r.indep_share)} |")
    L += ["", "No car, 65 and over and working outside the town are for the zone's households, weighted like the survey. Working "
          "outside the town is the share of people who travel to a workplace (home workers left out) whose workplace is outside "
          "the town's built-up area (Census 2021 travel to work, by Output Area). The price premium is the town's median price paid "
          "(ONS, year to March 2023) against the area within 25 km. Road minutes are by car on OS Open Roads at rough average speeds "
          "for each type of road, slower in built-up areas.", "",
          "## Which measures go with the gap", "",
          "Rank correlation with the gap, across the 11 market-town zones (Brackley, Buckingham and Winslow, the five Herefordshire "
          "towns and the four Uttlesford towns), and across 9 of them leaving out Kington and Bromyard (16 and 31 interviews). With "
          "this few zones, only correlations of about 0.6 or more (in 11) or 0.7 or more (in 9) are unlikely to be chance.", "",
          "| Measure | 11 zones | 9 zones, without Kington and Bromyard |", "|---|---|---|"]
    L += [f"| {lbl} | {'n/a' if np.isnan(a) else f'{a:+.2f}'} | {'n/a' if np.isnan(b) else f'{b:+.2f}'} |" for lbl, a, b in rows]
    L += ["", "Every town here has a conservation area over its centre, so that measure can't tell them apart. There's no easy open "
          "tourism measure for towns, so none is used.", ""]
    open(os.path.join(RESULTS, "refine_diagnose.md"), "w").write("\n".join(L) + "\n")


def report_fit(base, res):
    show = lambda v: ", ".join(f"{x:g}" for x in v) if isinstance(v, tuple) else f"{v:g}"
    L = ["# Testing fixes against the four studies", "",
         f"Made {pd.Timestamp.today().date()}. Each fix is fitted on all four studies together (Zone 10, Buckinghamshire, "
         "Herefordshire and Uttlesford), each study counting the same, to make the zones' out-of-line share as small as it can. "
         "Then it is fitted on three and tested on the fourth. The adoption test: most market-town zones closer in every study, "
         "Brackley within 5 points of the survey and Zone 10 no worse, and none of the big-town zones (Hereford City, Hereford "
         "Rural, Stansted and Takeley, the Braintree and Chelmsford edge) more than 3 points further out. "
         "Made by `python -I refine.py fit`.", "",
         "## Out of line, by study", "",
         "| Fix | Fitted | Score | Zone 10 | Buckinghamshire | Herefordshire | Uttlesford | Passes? |", "|---|---|---|---|---|---|---|---|",
         "| as now | | " + f"{pct(score(base))} | " + " | ".join(pct(base[base.study == s].gap.mean()) for s in STUDIES) + " | |"]
    for n, r in res.items():
        f = r["fit"]
        ok, notes = verdict(base, f)
        r["ok"], r["notes"] = ok, notes
        L.append(f"| {n} | {r['what']} {show(r['best'])} | {pct(score(f))} | " + " | ".join(pct(f[f.study == s].gap.mean()) for s in STUDIES)
                 + f" | {'yes' if ok else 'no'} |")
    L += ["", "## Fitted on three, tested on the fourth", "",
          "| Fix | " + " | ".join(f"{s} held out" for s in STUDIES) + " |", "|---|" + "---|" * len(STUDIES)]
    for n, r in res.items():
        L.append(f"| {n} | " + " | ".join(f"{pct(r['loso'][s][2])} to {pct(r['loso'][s][1])} ({show(r['loso'][s][0])})" for s in STUDIES) + " |")
    L += ["", "Each cell: the held-out study's out-of-line share as now, then with the fix fitted on the other three (the fitted value "
          "in brackets).", "", "## Why each fails, or passes", ""]
    for n, r in res.items():
        L.append(f"- {n}: " + "; ".join(r["notes"]) + ".")
    L += ["", "## The own town's share, zone by zone", "",
          "| Zone | Town | Survey | As now | " + " | ".join(n.split(".")[0] for n in res) + " |", "|---|---|---|---|" + "---|" * len(res)]
    for k in range(len(base)):
        L.append(f"| {base.study[k]}: {base.zone[k]} | {base.own[k]} | {pct(base.survey_own[k])} | {pct(base.model_own[k])} | "
                 + " | ".join(pct(r["fit"].model_own[k]) for r in res.values()) + " |")
    L.append("")
    open(os.path.join(RESULTS, "refine_fit.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "diagnose"
    if cmd == "roads":
        prepare_roads()
        sys.exit()
    oa, names, fsa, stores, spend, c, Z = harness()
    P = add_road(Z, c, pairs(Z, c))
    if cmd in ("diagnose", "all"):
        m, rows = diagnose(oa, stores, c, Z, P)
        report_diagnose(m, rows)
        print(open(os.path.join(RESULTS, "refine_diagnose.md")).read())
    if cmd in ("age", "all"):
        from scipy.stats import spearmanr
        m, _ = diagnose(oa, stores, c, Z, P)
        t, _, tangle = diagnose_town(m, c, oa)
        rows_sets = {}
        for nm, zs in SETS.items():
            d = t[t.zone_name.isin(zs)]
            rows_sets[nm] = {k: spearmanr(d[k], d.gap_own).statistic for k in
                             ["town_median_age", "town_aged_65", "town_out_commute", "town_people", "town_listed_per_1000", "price_premium"]}
        from scipy.stats import spearmanr as _sr
        d16 = t[t.zone_name.isin(SETS["16: 9 with Buckingham and the 7 Vale towns"])]
        cols = [("town_median_age", "Median age"), ("town_aged_65", "65+"), ("town_out_commute", "Work outside"),
                ("town_people", "People"), ("town_listed_per_1000", "Listed"), ("price_premium", "Price premium")]
        tangle = pd.DataFrame([[_sr(d16[a], d16[b]).statistic for b, _ in cols] for a, _ in cols],
                              index=[l for _, l in cols], columns=[l for _, l in cols])
        prof = town_profile(oa)
        age = c.bua.map(prof.median_age).fillna(prof.median_age.median()).values
        listed = centre_listed(c, oa)
        fitted = {}
        for tag, studies in (("four", STUDIES), ("five", STUDIES + [VALE])):
            base, fitted[tag] = fit_all(Z, P, listed, age, only="cdf", studies=studies)
        report_age(t, rows_sets, tangle, base, fitted)
        print(open(os.path.join(RESULTS, "refine_age.md")).read()[:3000])
    if cmd in ("fit", "all"):
        base, res = fit_all(Z, P, centre_listed(c, oa))
        report_fit(base, res)
        print(open(os.path.join(RESULTS, "refine_fit.md")).read())
