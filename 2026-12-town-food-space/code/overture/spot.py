"""Spot checks: each independent in a town's centre, with its source, for both runs. usage: spot.py <tc> <out> town|county ..."""
import os, sys, numpy as np, pandas as pd
tc, out = sys.argv[1:3]
want = [a.split('|') for a in sys.argv[3:]]
os.chdir(tc); sys.path.insert(0, tc)
import importlib.util
spec = importlib.util.spec_from_file_location('towns', os.path.join(tc, 'towns.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
oa, names, fsa, stores, spend = T.load()
kinds = pd.read_parquet('cache/overture/fsa_kinds.parquet').set_index('fhrsid')
ovo = pd.read_parquet('cache/overture/overture_only.parquet').set_index('id')
base_S = T.S
rows = []
for label, over in [('now', {}), ('t76', T.S["t76_side_run"])]:
    T.S = T.merged_settings(base_S, over)
    c, mem, st = T.find_centres(oa, names, fsa, stores)
    for nm, county in want:
        cc = c[(c.name == nm) & (~c.standalone)]
        if county:
            cc = cc[cc.county.fillna('') == county]
        if not len(cc):
            print('missing', nm); continue
        cid = cc.sort_values('attractiveness', ascending=False).centre.iloc[0]
        sub = mem[(mem.centre == cid) & (mem.kind != '')].drop_duplicates('fhrsid')
        for r in sub.itertuples():
            f = str(r.fhrsid)
            if f.startswith('ov:'):
                o = ovo.loc[f[3:]]
                src = f"Overture only (category {o["cat"]}, confidence {o.confidence:.2f})"
            elif f.startswith('extra:'):
                src = 'hand-added (settings.yaml)'
            elif f in kinds.index and label == 't76':
                k = kinds.loc[f]
                src = {'FSA, kind from Overture': f'FSA {r.type}, kind from Overture ("{k.ov_name}", {k.ov_cat})',
                       'FSA, name and Overture agree': 'FSA name search, Overture agrees',
                       'FSA, name and Overture differ': f'FSA name search (Overture says {k.ov_cat})'}[k.source]
            else:
                src = f'FSA name search ({r.type})'
            rows.append(dict(town=nm, run=label, name=r.name, kind=r.kind, m2=round(r.m2), in_town_centre=bool(r.in_tc), source=src,
                             postcode=r.postcode))
T.S = base_S
R = pd.DataFrame(rows)
R.to_csv(os.path.join(out, '_spot.csv'), index=False)
print(R[R.run == 't76'].groupby('town').size(), R[R.run == 'now'].groupby('town').size())
