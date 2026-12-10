"""The same 177 French towns counted from the official register (BPE 2025) instead of Overture, beside the Overture
counts and the English towns. usage: bpe_towns.py"""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from math import comb
KINDS = ['baker', 'butcher', 'greengrocer', 'fishmonger', 'deli', 'cheese']
c = pd.read_csv('data/towns_compare_0.5.csv')
b = pd.read_parquet('data/bpe_indep.parquet')
def XY(x, y): return np.c_[np.asarray(x) * 111320 * np.cos(np.radians(np.asarray(y))), np.asarray(y) * 110570]
fr = c[c.cc == 'FR'].copy()
ind = b[~b.chain & b.kind.isin(KINDS)]
kd = cKDTree(XY(ind.LONGITUDE, ind.LATITUDE)); kinds = ind.kind.values
cx = XY(fr.x, fr.y)
def rare(counts, n=10):
    N = sum(counts)
    return np.nan if N < n else sum(1 - comb(N - k, n) / comb(N, n) for k in counts)
for rad, lab in [(2414, 'town'), (8047, '8km')]:
    h = kd.query_ball_point(cx, rad)
    fr[f'bpe_{lab}'] = [len(x) for x in h]
    for k in KINDS: fr[f'bpe_{k}_{lab}'] = [int((kinds[x] == k).sum()) for x in h]
    if lab == '8km': fr['bpe_kinds_of_10'] = [rare(list(pd.Series(kinds[x]).value_counts().values)) for x in h]
fr['bpe_per10k_town'] = fr.bpe_town / fr.pop_town * 1e4
fr['bpe_per10k_8km'] = fr.bpe_8km / fr.pop_8km * 1e4
# Overture without farm shops, so the kinds match (BPE has no farm shop type)
fr['ov6_town'] = fr.ind_town - fr.farm_shop_town; fr['ov6_8km'] = fr.ind_8km - fr.farm_shop_8km
fr['coverage_town'] = fr.ov6_town / fr.bpe_town.replace(0, np.nan)
fr.to_csv('data/towns_fr_bpe.csv', index=False)
en = c[c.cc == 'GB']
print('French towns, median: Overture (6 kinds) vs official register')
print(pd.DataFrame({'overture': [fr.ov6_town.median(), (fr.ov6_town / fr.pop_town * 1e4).median(), fr.ov6_8km.median(), (fr.ov6_8km / fr.pop_8km * 1e4).median(), fr.kinds_of_10.median()],
                    'register': [fr.bpe_town.median(), fr.bpe_per10k_town.median(), fr.bpe_8km.median(), fr.bpe_per10k_8km.median(), fr.bpe_kinds_of_10.median()],
                    'england_overture': [en.ind_town.median(), en.per10k_town.median(), en.ind_8km.median(), en.per10k_8km.median(), en.kinds_of_10.median()]},
                   index=['shops in town', 'per 10k in town', 'shops within 5 mi', 'per 10k within 5 mi', 'kinds among 10']).round(2).to_string())
print('Overture finds this share of the register, in town: median', round(fr.coverage_town.median(), 2), 'IQR', fr.coverage_town.quantile([.25, .75]).round(2).tolist())
print('by kind (all towns, within 5 mi):', {k: round(fr[f'{k}_8km'].sum() / fr[f'bpe_{k}_8km'].sum(), 2) for k in KINDS})
print('register per 10k within 5 mi by kind (mean):', {k: round((fr[f'bpe_{k}_8km'] / fr.pop_8km * 1e4).mean(), 2) for k in KINDS})
r = fr[fr.name == 'Beaune'].iloc[0]
print('Beaune register: town', r.bpe_town, round(r.bpe_per10k_town, 1), '| 5 mi', r.bpe_8km, round(r.bpe_per10k_8km, 1), {k: r[f'bpe_{k}_8km'] for k in KINDS}, 'kinds of 10', round(r.bpe_kinds_of_10, 2))
for col in ['bpe_per10k_town', 'bpe_per10k_8km']:
    print(col, 'Beaune percentile in France', round((fr[col] < r[col]).mean() * 100))
print('French towns (register) above Brackley 7.0 in town:', round((fr.bpe_per10k_town > 7.0).mean() * 100), '%')
print('English towns (Overture) above French register median:', round((en.per10k_town > fr.bpe_per10k_town.median()).mean() * 100), '%')
print('Quartiles register in town:', fr.bpe_per10k_town.quantile([.25, .5, .75]).round(1).tolist())
