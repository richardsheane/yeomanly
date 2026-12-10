"""Supermarkets beside the specialist shops: large stores (England: Geolytix 280 m2+; France: BPE supermarkets and
hypermarkets, 400 m2+) within 1.5 and 5 miles of the same towns. usage: supermarkets.py"""
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
def XY(x, y): return np.c_[np.asarray(x) * 111320 * np.cos(np.radians(np.asarray(y))), np.asarray(y) * 110570]
c = pd.read_csv('data/towns_compare_0.5.csv')
g = pd.read_csv('data/geolytix/geolytix_retailpoints_v49_202609.csv', encoding='latin1')
g = g[~g.size_band.str.startswith('<')]
B = pd.read_parquet('data/bpe/BPE25.parquet', columns=['TYPEQU', 'LONGITUDE', 'LATITUDE', 'DEP'])
B = B[B.TYPEQU.isin(['B104', 'B105']) & B.LATITUDE.notna() & ~B.DEP.astype(str).str.startswith('97')]
print('large stores: England', len(g[g.county.notna()]), '(GB list)', '| mainland France', len(B), B.TYPEQU.value_counts().to_dict())
out = []
for cc, pts in [('GB', XY(g.long_wgs, g.lat_wgs)), ('FR', XY(B.LONGITUDE, B.LATITUDE))]:
    t = c[c.cc == cc].copy(); kd = cKDTree(pts); cx = XY(t.x, t.y)
    for rad, lab in [(2414, 'town'), (8047, '8km')]:
        t[f'super_{lab}'] = [len(h) for h in kd.query_ball_point(cx, rad)]
    out.append(t)
t = pd.concat(out)
t['super_p10k_town'] = t.super_town / t.pop_town * 1e4; t['super_p10k_8km'] = t.super_8km / t.pop_8km * 1e4
fr = pd.read_csv('data/towns_fr_bpe.csv')[['name', 'bpe_town', 'bpe_per10k_town']]
t = t.merge(fr, on='name', how='left')
print(t.groupby('cc')[['super_town', 'super_p10k_town', 'super_8km', 'super_p10k_8km']].median().round(2).to_string())
for n in ['Beaune', 'Brackley']:
    r = t[t.name == n].iloc[0]; print(n, 'large stores in town', r.super_town, 'within 5 mi', r.super_8km, round(r.super_p10k_8km, 2))
t[['name', 'cc', 'super_town', 'super_8km', 'super_p10k_town', 'super_p10k_8km']].to_csv('data/towns_supermarkets.csv', index=False)
