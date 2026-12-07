"""List every independent within r miles of a town, with source. usage: patch_list.py <tc> <out csv> <town> <county> <miles>"""
import os, sys, numpy as np, pandas as pd
tc, outp, town, county, miles = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])
os.chdir(tc); sys.path.insert(0, tc)
import importlib.util
spec = importlib.util.spec_from_file_location('towns', os.path.join(tc, 'towns.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
oa, names, fsa, stores, spend = T.load()
T.S = T.merged_settings(T.S, T.S["t76_side_run"])
c, mem, st = T.find_centres(oa, names, fsa, stores)
kinds = pd.read_parquet('cache/overture/fsa_kinds.parquet').set_index('fhrsid')
ovo = pd.read_parquet('cache/overture/overture_only.parquet').set_index('id')
t = pd.read_csv('results/towns_5mi/towns.csv'); t['county'] = t.county.fillna('')
p = t[(t.name == town) & (t.county == county)].iloc[0]
m = mem[(mem.kind != '') & ~mem.market].drop_duplicates('fhrsid')
m = m.assign(miles=np.hypot(m.x - p.x, m.y - p.y) / 1609.34)
m = m[m.miles <= miles].sort_values('miles')
def src(r):
    f = str(r.fhrsid)
    if f.startswith('ov:'):
        o = ovo.loc[f[3:]]; return f"Overture only ({o['cat']}, {o['confidence']:.2f})"
    if f.startswith('extra:'): return 'hand-added'
    if f in kinds.index and kinds.loc[f].source == 'FSA, kind from Overture': return f'FSA {r.type}, kind from Overture'
    return f'FSA name search ({r.type})'
m['source'] = m.apply(src, axis=1)
near = names[names.kind.isin(['Village', 'Hamlet', 'Town', 'Suburban Area'])].reset_index(drop=True)
from scipy.spatial import cKDTree
_, ni = cKDTree(near[['x', 'y']].values).query(m[['x', 'y']].values)
m['place'] = near.name.values[ni]
m[['name', 'kind', 'm2', 'miles', 'place', 'in_tc', 'source', 'postcode']].round(1).to_csv(outp, index=False)
print(m[['name', 'kind', 'm2', 'miles', 'place', 'source']].round(1).to_string(index=False))
