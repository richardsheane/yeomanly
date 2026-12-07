"""T76 report: floor space per 1,000 households, corners, spot checks. usage: report.py <tc dir> <base towns csv> <side dir> <match dir> <out dir>"""
import os, sys, json, numpy as np, pandas as pd
tc, base_csv, side, mdir, out = sys.argv[1:6]
os.makedirs(out, exist_ok=True)
DAILY = {"Durham", "Todmorden", "Alfreton"}
STALL_M2, WEEKLY = 15, 10
XS = 0.65
def indep_m2(t):
    m2 = t.attractiveness - t.floor_m2
    isB = (t.name == 'Brackley') & (t.county == 'West Northamptonshire')
    weekly = np.where(isB, 5 * STALL_M2 / 6, np.where((t.markets.fillna(0) > 0) & ~t.name.isin(DAILY), t.markets.fillna(0) * WEEKLY * STALL_M2 / 6, 0))
    return (m2 - weekly).clip(lower=0).round()
def corner(x, y, ys):
    return np.where(y >= ys, np.where(x >= XS, 'Local food town', 'Hidden larder'), np.where(x >= XS, 'Supermarket town', 'Food commuter town'))
b = pd.read_csv(base_csv)
s = pd.read_csv(os.path.join(side, 'towns_5mi', 'towns.csv'))
for t in (b, s):
    t['county'] = t.county.fillna('')
    t['indep_m2'] = indep_m2(t)
# The side run sizes market stalls like shops, so take its weekly markets off from the members list, not the old formula.
_cen = pd.read_csv(os.path.join(side, 'centres.csv'), usecols=['centre', 'name', 'county', 'attractiveness'])
_cen['county'] = _cen.county.fillna('')
_mem = pd.read_parquet(os.path.join(side, 'members.parquet'))
_mk = _mem[_mem.market & (_mem.kind != '')].drop_duplicates('fhrsid').groupby('centre').m2.sum()
_s = s.merge(_cen, on=['name', 'county', 'attractiveness'], how='left')
_wk = _s.centre.map(_mk).fillna(0).where(~_s.name.isin(DAILY), 0).values
s['indep_m2'] = (s.attractiveness - s.floor_m2 - _wk).clip(lower=0).round()
for t in (b, s):
    t['per_1000'] = t.indep_m2 / t.households * 1000
ys_b = round(float(np.median(b.per_1000)))
ys_s = round(float(np.median(s.per_1000)))
b['corner'] = corner(b.home_pull, b.per_1000, ys_b)
s['corner'] = corner(s.home_pull, s.per_1000, ys_s)
# Match towns between runs by centre id (same clusters: Overture shops only join or stand alone), then name and county.
key = ['name', 'county']
m = b.merge(s, on=key, how='outer', suffixes=('_now', '_t76'), indicator=True)
# Held view: the same 564 towns and their "where people shop" figure, new shop space only.
h = b.merge(s[key + ['indep_m2', 'per_1000', 'independents']], on=key, how='left', suffixes=('', '_t76'))
h['per_1000_t76'] = h.per_1000_t76.fillna(h.per_1000)
ys_h = round(float(np.median(h.per_1000_t76)))
h['corner_held'] = corner(h.home_pull, h.per_1000_t76, ys_h)
both = m[m._merge == 'both'].copy()
moved = both[both.corner_now != both.corner_t76]
heldmoved = h[h.corner != h.corner_held]
# Every town's table.
tab = both[key + ['region_name_now', 'households_now', 'independents_now', 'independents_t76', 'indep_m2_now', 'indep_m2_t76',
                  'per_1000_now', 'per_1000_t76', 'home_pull_now', 'home_pull_t76', 'corner_now', 'corner_t76']].copy()
tab.columns = ['name', 'county', 'region', 'households', 'independents_now', 'independents_t76', 'indep_m2_now', 'indep_m2_t76',
               'm2_per_1000hh_now', 'm2_per_1000hh_t76', 'keeps_home_now', 'keeps_home_t76', 'corner_now', 'corner_t76']
tab = tab.round({'m2_per_1000hh_now': 1, 'm2_per_1000hh_t76': 1})
tab = tab.sort_values('m2_per_1000hh_t76', ascending=False)
tab.insert(0, 'rank_t76', range(1, len(tab) + 1))
tab.to_csv(os.path.join(out, 'towns_floor_space.csv'), index=False)
gained = m[m._merge == 'right_only'][key + ['per_1000_t76', 'home_pull_t76', 'corner_t76', 'independents_t76']]
lost = m[m._merge == 'left_only'][key + ['per_1000_now', 'home_pull_now', 'corner_now', 'independents_now']]
res = dict(ys_b=ys_b, ys_s=ys_s, ys_h=ys_h, n_b=len(b), n_s=len(s), both=len(both), moved=len(moved), heldmoved=len(heldmoved),
           gained=len(gained), lost=len(lost))
json.dump(res, open(os.path.join(out, '_res.json'), 'w'))
print(res)
print(pd.crosstab(both.corner_now, both.corner_t76))
print(pd.crosstab(h.corner, h.corner_held))
B = both[(both.name == 'Brackley')].iloc[0]
pct = (both.per_1000_t76 < B.per_1000_t76).mean()
print('Brackley', B.per_1000_now, B.per_1000_t76, B.home_pull_now, B.home_pull_t76, B.corner_now, B.corner_t76, 'more than', pct)
for n in ['Hexham', 'Honiton', 'Godalming', 'Ludlow', 'Keswick', 'Totnes', 'Penzance', 'Frome', 'Sevenoaks']:
    r = both[both.name == n]
    if len(r):
        r = r.iloc[0]; print(n, round(r.per_1000_now, 1), round(r.per_1000_t76, 1), r.corner_now, '->', r.corner_t76, r.independents_now, r.independents_t76)
moved[key + ['per_1000_now', 'per_1000_t76', 'home_pull_now', 'home_pull_t76', 'corner_now', 'corner_t76']].to_csv(os.path.join(out, '_moved.csv'), index=False)
gained.to_csv(os.path.join(out, '_gained.csv'), index=False); lost.to_csv(os.path.join(out, '_lost.csv'), index=False)
