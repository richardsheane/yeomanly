"""T76 side run: the whole model again with the Overture independents turned on.
usage: side.py <town-catchments dir> [<overture dir> <out name>]  (e.g. cache/overture_rules side_rules for the rule-cleaned list)"""
import os, sys
sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
import importlib.util
spec = importlib.util.spec_from_file_location('towns', os.path.join(sys.argv[1], 'towns.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)
oa, names, fsa, stores, spend = T.load()
T.S = T.merged_settings(T.S, T.S["t76_side_run"])
if len(sys.argv) > 3:
    T.S = T.merged_settings(T.S, {"independents": {"overture": sys.argv[2]}})
out = os.path.join(T.FULL, sys.argv[3] if len(sys.argv) > 3 else "side_overture")
c, runs = T.analyse(oa, names, fsa, stores, spend, out, T.S["label"] + ", T76 Overture side run", out)
c0, members, st = T.find_centres(oa, names, fsa, stores)
members.to_parquet(os.path.join(out, "members.parquet"))
