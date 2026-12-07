"""T76 follow-on: independent food shop space round each town, at several radii (town and its villages, not just the
town centre), now (FSA only) and with Overture. Also the in-town share, and where the radius could come from.
usage: patch.py <tc dir> <side dir> <out dir>"""
import os, sys, json, numpy as np, pandas as pd
from scipy.spatial import cKDTree
tc, side, out = sys.argv[1:4]
OV_DIR = sys.argv[4] if len(sys.argv) > 4 else None   # e.g. cache/overture_live, to try another shop list
os.chdir(tc); sys.path.insert(0, tc)
import importlib.util
spec = importlib.util.spec_from_file_location('towns', os.path.join(tc, 'towns.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
oa, names, fsa, stores, spend = T.load()
MILE = 1609.34
RADII = [3, 4, 5, 6, 8, 10]
XS = 0.65
base_S = T.S
shops = {}
_t76 = T.merged_settings(T.S["t76_side_run"], {"independents": {"overture": OV_DIR}}) if OV_DIR else T.S["t76_side_run"]
for label, over in [('now', {}), ('t76', _t76)]:
    T.S = T.merged_settings(base_S, over)
    c, mem, st = T.find_centres(oa, names, fsa, stores)
    m = mem[(mem.kind != '')].drop_duplicates('fhrsid')
    keep = ['fhrsid', 'name', 'kind', 'm2', 'x', 'y', 'centre', 'in_tc']
    shops[label] = m[~m.market][keep].reset_index(drop=True)          # shops only: weekly markets left out, as on the page now
    if label == 't76':
        shops['t76m'] = m[keep].reset_index(drop=True)                # markets in too, each stall sized like a shop, days / 6
T.S = base_S
towns = pd.read_csv(os.path.join(side, 'towns_5mi', 'towns.csv'))
towns['county'] = towns.county.fillna('')
cen = pd.read_csv(os.path.join(side, 'centres.csv'), usecols=['centre', 'name', 'county', 'attractiveness'])
cen['county'] = cen.county.fillna('')
towns = towns.merge(cen, on=['name', 'county', 'attractiveness'], how='left')
# The "now" run's centre ids differ: match each town to the now-run centre nearest its point.
oxy = oa[['x', 'y']].values
otree = cKDTree(oxy)
hh = oa.households.values
txy = towns[['x', 'y']].values
rows = {k: {} for k in ['name', 'county']}
res = towns[['name', 'county', 'households', 'home_pull', 'centre']].copy()
for label, sh in shops.items():
    stree = cKDTree(sh[['x', 'y']].values)
    # in town: shops in the town's own centre (the page's figure, before markets come off)
    if label in ('t76', 't76m'):
        own = sh.groupby('centre').m2.sum()
        res[f'town_m2_{label}'] = res.centre.map(own).fillna(0)
    else:
        # nearest now-run shop centre within 400 m of the town point stands in for the town
        intown = []
        for x, y in txy:
            js = stree.query_ball_point([x, y], 1500)
            cs = sh.centre.values[js]
            cc = pd.Series(cs).mode()
            cid = cc.iloc[0] if len(cc) else None
            intown.append(sh.m2[sh.centre == cid].sum() if cid is not None else 0.0)
        res[f'town_m2_{label}'] = intown
    for r in RADII:
        rad = r * MILE
        res[f'm2_{r}mi_{label}'] = [sh.m2.values[js].sum() for js in stree.query_ball_point(txy, rad)]
        res[f'n_{r}mi_{label}'] = [len(js) for js in stree.query_ball_point(txy, rad)]
for r in RADII:
    res[f'hh_{r}mi'] = [hh[js].sum() for js in otree.query_ball_point(txy, r * MILE)]
for label in shops:
    for r in RADII:
        res[f'per1000_{r}mi_{label}'] = res[f'm2_{r}mi_{label}'] / res[f'hh_{r}mi'] * 1000
        line = res[f'per1000_{r}mi_{label}'].median()
        res[f'corner_{r}mi_{label}'] = np.where(res[f'per1000_{r}mi_{label}'] >= line,
                                                 np.where(res.home_pull >= XS, 'Local food town', 'Hidden larder'),
                                                 np.where(res.home_pull >= XS, 'Supermarket town', 'Food commuter town'))
    res[f'in_town_share_5mi_{label}'] = (res[f'town_m2_{label}'] / res[f'm2_5mi_{label}']).clip(upper=1)
res.to_parquet(os.path.join(out, '_patch.parquet'))
# How far people are from their nearest food town: a natural catchment (every OA to its nearest of the 566 towns).
d, _ = cKDTree(txy).query(oxy)
rural = ~T.city_oa(oa)
summ = {'oa_to_nearest_town_mi': {q: round(float(np.quantile(d[rural] / MILE, q, method='inverted_cdf')), 1) for q in [0.5, 0.8, 0.9, 0.95]}}
# weighted by households
o = np.argsort(d[rural]); cw = np.cumsum(hh[rural][o]) / hh[rural].sum()
summ['hh_to_nearest_town_mi'] = {q: round(float(d[rural][o][np.searchsorted(cw, q)] / MILE), 1) for q in [0.5, 0.8, 0.9, 0.95]}
print(summ)
B = res[res.name == 'Brackley'].iloc[0]
for label in shops:
    print(label, 'Brackley in-town share', round(B[f'in_town_share_5mi_{label}'], 2), 'median', round(res[f'in_town_share_5mi_{label}'].median(), 2))
    for r in RADII:
        col = f'per1000_{r}mi_{label}'
        print(f'  {r} mi: Brackley {B[col]:.1f} m2/1000hh ({B[f"n_{r}mi_{label}"]} shops), line {res[col].median():.1f}, beats {(res[col] < B[col]).mean():.0%}, {B[f"corner_{r}mi_{label}"]}')
json.dump(summ, open(os.path.join(out, '_patch_summ.json'), 'w'))
