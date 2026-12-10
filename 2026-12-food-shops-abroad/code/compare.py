"""Free-standing towns of 10k-30k people (within 1.5 mi) in England and France: independent specialist food shops
per 10,000 people in town and within 5 mi, kinds of shop, and chains, all from Overture with the same rules."""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from math import comb
KINDS = ['baker', 'butcher', 'greengrocer', 'fishmonger', 'deli', 'cheese', 'farm_shop']
P = pd.read_parquet('data/town_pop.parquet')
T = pd.read_parquet('data/towns.parquet')
def XY(df): return np.c_[df.x.values * 111320 * np.cos(np.radians(df.y.values)), df.y.values * 110570]
shops = []
for cc, f in [('FR', 'data/indep_fr.parquet'), ('GB', 'data/indep_gb.parquet')]:
    s = pd.read_parquet(f); s['cc'] = cc
    if cc == 'GB':  # England only: region of the nearest locality
        k = cKDTree(XY(T)); _, i = k.query(XY(s)); s = s[T.region.values[i] == 'GB-ENG']
    shops.append(s)
S = pd.concat(shops)
import sys
CONF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
S = S[S.confidence >= CONF]
ind = S[(S.kind != '') & (S.why_out == '')]
chn = S[(S.kind != '') & (S.why_out == 'chain')]
ext = S[(S.extra != '') & (S.why_out.isin(['', 'chain or not a shop (name)']))]
# National picture
print('National, conf>=0.5 (independent / chain):')
for cc in ['GB', 'FR']:
    a = ind[ind.cc == cc].kind.value_counts(); b = chn[chn.cc == cc].kind.value_counts()
    print(cc, {k: (int(a.get(k, 0)), int(b.get(k, 0))) for k in KINDS}, 'total', len(ind[ind.cc == cc]), len(chn[chn.cc == cc]))
P['cc'] = np.where(P.country == 'FR', 'FR', 'GB')
c = P[(P.pop_town >= 10000) & (P.pop_town <= 30000)].copy()
# free-standing: biggest candidate within 8 km, and not swallowed by a conurbation
allc = P.reset_index(drop=True); kt = cKDTree(XY(allc))
keep = []
for idx, r in c.iterrows():
    nb = kt.query_ball_point(XY(r.to_frame().T.astype({'x': float, 'y': float}))[0], 8000)
    keep.append(all(allc.pop_town[j] <= r.pop_town for j in nb))
c = c[np.array(keep) & (c.pop_8km <= 3 * c.pop_town)].copy()
c = c.sort_values('pop_town', ascending=False).drop_duplicates(['cc', 'name'])
def rare(counts, n=10):
    N = sum(counts)
    if N < n: return np.nan
    return sum(1 - comb(N - k, n) / comb(N, n) for k in counts)
cx = XY(c)
for nm, df in [('ind', ind), ('chn', chn)]:
    kd = cKDTree(XY(df)); kinds = df.kind.values
    for rad, lab in [(2414, 'town'), (8047, '8km')]:
        hits = kd.query_ball_point(cx, rad)
        c[f'{nm}_{lab}'] = [len(h) for h in hits]
        if nm == 'ind':
            for k in KINDS: c[f'{k}_{lab}'] = [int((kinds[h] == k).sum()) for h in hits]
            if lab == '8km': c['kinds_of_10'] = [rare(list(pd.Series(kinds[h]).value_counts().values)) for h in hits]
            c[f'nkinds_{lab}'] = [len(set(kinds[h])) for h in hits]
kd = cKDTree(XY(ext)); ek = ext.extra.values
for e in ['wine_shop', 'chocolatier', 'market']:
    c[f'{e}_8km'] = [int((ek[h] == e).sum()) for h in kd.query_ball_point(cx, 8047)]
for lab, popc in [('town', 'pop_town'), ('8km', 'pop_8km')]:
    c[f'per10k_{lab}'] = c[f'ind_{lab}'] / c[popc] * 1e4
    c[f'chain_share_{lab}'] = c[f'chn_{lab}'] / (c[f'chn_{lab}'] + c[f'ind_{lab}']).replace(0, np.nan)
c.to_csv(f'data/towns_compare_{CONF}.csv', index=False)
print('\nTowns:', c.cc.value_counts().to_dict())
cols = ['pop_town', 'pop_8km', 'ind_town', 'per10k_town', 'ind_8km', 'per10k_8km', 'nkinds_8km', 'kinds_of_10', 'chain_share_town',
        'wine_shop_8km', 'chocolatier_8km', 'market_8km']
print(c.groupby('cc')[cols].median().round(2).T.to_string())
print('\nPer 10k people within 5 mi, by kind (median town / mean):')
for k in KINDS:
    c[f'{k}_p10k'] = c[f'{k}_8km'] / c.pop_8km * 1e4
print(c.groupby('cc')[[f'{k}_p10k' for k in KINDS]].mean().round(2).T.to_string())
show = ['name', 'cc', 'pop_town', 'pop_8km', 'ind_town', 'per10k_town', 'ind_8km', 'per10k_8km'] + [f'{k}_8km' for k in KINDS] + ['kinds_of_10', 'chn_town', 'wine_shop_8km', 'market_8km']
print('\n', c[c.name.isin(['Brackley', 'Beaune', 'Towcester', 'Buckingham', 'Bicester', 'Ludlow', 'Totnes', 'Nuits-Saint-Georges', 'Chablis', 'Autun', 'Dole', 'Auxonne'])][show].round(1).to_string())
for nm in ['Brackley', 'Beaune']:
    r = c[c.name == nm]
    if len(r):
        r = r.iloc[0]
        for col in ['per10k_town', 'per10k_8km', 'kinds_of_10']:
            for cc in ['GB', 'FR']:
                v = c[c.cc == cc][col].dropna()
                print(nm, col, cc, 'percentile', round((v < r[col]).mean() * 100))
