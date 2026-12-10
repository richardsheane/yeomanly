"""Ireland's free-standing towns of 10k-30k people (within 1.5 mi), counted exactly as compare.py counts England and
France, but with people from the JRC GHSL grid (ghsl_pop.py), because Meta's HRSL is wrong in Ireland.
Writes data/towns_ie.csv and prints Ireland beside England (Overture) and France (Overture and the Insee register)."""
import sys, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from math import comb
KINDS = ['baker', 'butcher', 'greengrocer', 'fishmonger', 'deli', 'cheese', 'farm_shop']
CONF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
RES = sys.argv[2] if len(sys.argv) > 2 else 'results'
def XY(df): return np.c_[df.x.values * 111320 * np.cos(np.radians(df.y.values)), df.y.values * 110570]
P = pd.read_parquet('data/town_pop_ghsl.parquet')
P = P[(P.country == 'IE') | (P.region == 'GB-NIR')].reset_index(drop=True)  # NI towns only for the free-standing check
S = pd.read_parquet('data/indep_ie.parquet')
S = S[S.confidence >= CONF]
ind = S[(S.kind != '') & (S.why_out == '')]
chn = S[(S.kind != '') & (S.why_out == 'chain')]
ext = S[(S.extra != '') & (S.why_out.isin(['', 'chain or not a shop (name)']))]
c = P[(P.country == 'IE') & (P.pop_town >= 10000) & (P.pop_town <= 30000)].copy()
kt = cKDTree(XY(P))
keep = [all(P.pop_town[j] <= r.pop_town for j in kt.query_ball_point(XY(r.to_frame().T.astype({'x': float, 'y': float}))[0], 8000))
        for _, r in c.iterrows()]
c = c[np.array(keep) & (c.pop_8km <= 3 * c.pop_town)].copy()
c = c.sort_values('pop_town', ascending=False).drop_duplicates('name')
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
c['country'] = 'IE'
c.to_csv('data/towns_ie.csv', index=False)
E = pd.read_csv(f'{RES}/towns_england_france.csv')
F = pd.read_csv(f'{RES}/towns_france_register.csv')
cols = ['pop_town', 'pop_8km', 'ind_town', 'per10k_town', 'ind_8km', 'per10k_8km', 'kinds_of_10', 'chain_share_town']
A = pd.concat([E.assign(src=E.country.map({'GB': 'England (Overture)', 'FR': 'France (Overture)'})),
               c.assign(src='Ireland (Overture)')])
print(A.groupby('src')[cols].median().round(2).T.to_string())
print('France register: per10k_town', F.bpe_per10k_town.median().round(1), 'per10k_8km', F.bpe_per10k_8km.median().round(1))
print('Towns:', A.src.value_counts().to_dict())
for k in KINDS: A[f'{k}_p10k'] = A[f'{k}_8km'] / A.pop_8km * 1e4
print('\nPer 10k people within 5 mi, by kind (mean over towns):')
print(A.groupby('src')[[f'{k}_p10k' for k in KINDS]].mean().round(2).T.to_string())
show = ['name', 'pop_town', 'pop_8km', 'ind_town', 'per10k_town', 'ind_8km', 'per10k_8km'] + [f'{k}_8km' for k in KINDS] + ['kinds_of_10']
print('\n', c.sort_values('per10k_town', ascending=False)[show].round(1).to_string())
