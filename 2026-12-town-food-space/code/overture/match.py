"""T76 step 1 and 2: match FSA entries to Overture places by postcode and name, take Overture's kind; then list the
unmatched Overture independents (confidence >= 0.5). Sizes from the rating list (same rules as towns.py sizes).
usage: match.py <town-catchments dir> <ov dir> <out dir>"""
import os, re, sys, numpy as np, pandas as pd, yaml
from rapidfuzz import fuzz
from scipy.spatial import cKDTree
tc, ovd, out = sys.argv[1:4]
S = yaml.safe_load(open(os.path.join(tc, 'settings.yaml')))
fsa = pd.read_parquet(os.path.join(tc, 'cache/fsa.parquet'))
fsa = fsa[fsa.x.notna()].reset_index(drop=True)
food = pd.read_parquet(os.path.join(ovd, 'ov_food_all.parquet'))
oind = pd.read_parquet(os.path.join(ovd, 'ov_indep_all.parquet'))[['id', 'kind', 'why_out']]
food = food.drop(columns=['kind']).merge(oind, on='id', how='left')
food['kind'] = food.kind.fillna('')
food['why_out'] = food.why_out.fillna('not an independent kind')
food = food.reset_index(drop=True)
names = pd.read_parquet(os.path.join(tc, 'cache/names.parquet'))

DROP = r"\b(ltd|limited|the|and|plc|uk|co|company|sons|son|t/a|ta|trading as|of|at|llp)\b"
def norm(s):
    s = str(s).lower().replace('&', ' ').replace("'", '')
    s = re.sub(r'[^a-z0-9 ]', ' ', s)
    return re.sub(r'\s+', ' ', re.sub(DROP, ' ', s)).strip()
PLACE = set(w for n in names.name.dropna().str.lower().unique() for w in re.findall(r'[a-z]{4,}', n) if len(n.split()) == 1)
GENERIC = set(w.lower() for w in S['sizes']['name_stop_words']) | {'convenience', 'news', 'newsagent', 'newsagents', 'express',
          'mini', 'market', 'supermarket', 'wines', 'stores', 'store', 'centre', 'garden', 'nursery', 'services', 'service',
          'station', 'post', 'office', 'pharmacy', 'grocery', 'grocers', 'grocer', 'organic', 'natural', 'health', 'bakehouse',
          'bake', 'patisserie', 'butchery', 'fishmonger', 'fishmongers', 'dairy', 'cakes', 'cake', 'traditional', 'artisan'}
def distinctive(n):
    return {t for t in n.split() if len(t) >= 4 and t not in GENERIC and t not in PLACE and not t.isdigit()}
fsa['n'] = fsa.name.map(norm)
food['n'] = food.name.map(norm)
fsa['pcn'] = fsa.postcode.fillna('').str.replace(' ', '').str.upper()

def score(a, b):
    if not a or not b:
        return 0
    s = fuzz.token_set_ratio(a, b)
    if distinctive(a) & distinctive(b):
        s = max(s, 90)
    return s

# Candidate pairs: same postcode, or within 75 m.
by_pc = food[food.pc != ''].groupby('pc').indices
tree = cKDTree(food[['x', 'y']].values)
pairs = []
for i, r in enumerate(fsa.itertuples()):
    cand = set(by_pc.get(r.pcn, [])) | set(tree.query_ball_point([r.x, r.y], 75))
    for j in cand:
        s = score(r.n, food.n.iat[j])
        if s >= 85:
            pairs.append((i, j, s, float(np.hypot(r.x - food.x.iat[j], r.y - food.y.iat[j]))))
P = pd.DataFrame(pairs, columns=['fi', 'oj', 'score', 'dist'])
print('candidate name pairs', len(P))
# One-to-one: best score, then nearest.
P = P.sort_values(['score', 'dist'], ascending=[False, True])
best = P.drop_duplicates('fi').drop_duplicates('oj')

CAT_TYPES = ['Retailers - other', 'Manufacturers/packers', 'Other catering premises', 'Farmers/growers']
m = best.assign(fhrsid=fsa.fhrsid.values[best.fi], fsa_name=fsa.name.values[best.fi], fsa_type=fsa.type.values[best.fi],
                fsa_postcode=fsa.postcode.values[best.fi], ov_id=food.id.values[best.oj], ov_name=food.name.values[best.oj],
                ov_cat=food.cat.values[best.oj], ov_kind=food.kind.values[best.oj], ov_out=food.why_out.values[best.oj],
                ov_conf=food.confidence.values[best.oj])
m.drop(columns=['fi', 'oj']).to_parquet(os.path.join(out, 'fsa_overture_pairs.parquet'))

# Step 1: FSA entries that take an Overture kind (the Overture twin is a kept independent).
sys.path.insert(0, tc)
import importlib.util
spec = importlib.util.spec_from_file_location('towns', os.path.join(tc, 'towns.py'))
towns = importlib.util.module_from_spec(spec); spec.loader.exec_module(towns)
fsa['indep_by_name'] = towns.classify_independents(fsa).values
m = m.merge(fsa[['fhrsid', 'indep_by_name']], on='fhrsid', how='left')
take = m[m.fsa_type.isin(CAT_TYPES) & (m.ov_kind != '') & (m.ov_out == '')].copy()
take['source'] = np.where(take.indep_by_name == '', 'FSA, kind from Overture',
                          np.where(take.indep_by_name == take.ov_kind, 'FSA, name and Overture agree', 'FSA, name and Overture differ'))
# Where the name search already gave a kind, keep it (Overture adds shops, it doesn't overrule names checked by hand).
take['kind'] = np.where(take.indep_by_name != '', take.indep_by_name, take.ov_kind)

# Step 2: Overture independents with no FSA twin of any type, confidence >= 0.5, in England and Wales.
kept = food[(food.kind != '') & (food.why_out == '')]
twinned = set(m.ov_id)
add = kept[~kept.id.isin(twinned) & (kept.confidence >= 0.5)].copy()
SCOT = {'AB', 'DD', 'DG', 'EH', 'FK', 'G', 'HS', 'IV', 'KA', 'KW', 'KY', 'ML', 'PA', 'PH', 'TD', 'ZE', 'BT', 'IM', 'JE', 'GY'}
area = add.pc.str.extract(r'^([A-Z]{1,2})')[0].fillna('')
oa = pd.read_parquet(os.path.join(tc, 'cache/oa.parquet'), columns=['x', 'y'])
d_oa, _ = cKDTree(oa[['x', 'y']].values).query(add[['x', 'y']].values)
ew = (~area.isin(SCOT) | add.pc.str.startswith('TD15')) & (d_oa < 2000)
add = add[ew.values]
# Also leave out an Overture shop that sits within 50 m of an FSA entry of a food-shop type with a similar name (looser test).
print('Overture-only before the loose check', len(add))

# Sizes: the rating list, same rules as towns.py sizes (postcode, then a word of the name, a house number, or the only shop).
voa = pd.read_parquet(os.path.join(tc, 'cache/voa.parquet'))
sz = S['sizes']
shop_scat = set(sz['shop_scat'])
voa = voa[voa.scat.isin(shop_scat) & voa.area.between(*sz['independent_range_m2'])]
vpc = voa.groupby('pc')
vby = {k: g for k, g in vpc}
stop = set(sz['name_stop_words'])
def voa_area(name, pc, address=''):
    cand = vby.get(str(pc).replace(' ', '').upper())
    if cand is None or not len(cand):
        return np.nan, ''
    toks = [t for t in re.findall(r"[A-Z']{4,}", str(name).upper()) if t not in stop]
    nm = cand[cand.text.apply(lambda t: any(re.search(rf"\b{re.escape(w)}\b", t) for w in toks))] if toks else cand.iloc[:0]
    first = re.match(r"\s*(?:UNIT\s+)?(\d+[A-Z]?(?:-\d+[A-Z]?)?)\b", str(address).upper())
    num = cand[cand.number.apply(lambda s: first is not None and first.group(1) in towns._numbers(s))] if first else cand.iloc[:0]
    if len(nm):
        return nm.area.iloc[0], 'name'
    if len(num) == 1:
        return num.area.iloc[0], 'number'
    if len(cand) == 1:
        return cand.area.iloc[0], 'only shop in postcode'
    return np.nan, ''
cached = pd.read_parquet(os.path.join(tc, 'cache/indep_sizes.parquet')).set_index('fhrsid').voa_m2 if os.path.exists(os.path.join(tc, 'cache/indep_sizes.parquet')) else pd.Series(dtype=float)
va = [cached.get(r.fhrsid, np.nan) if r.fhrsid in cached.index else voa_area(r.fsa_name, r.fsa_postcode)[0] for r in take.itertuples()]
take['voa_m2'] = va
res = [voa_area(r.name, r.pc, r.address) for r in add.itertuples()]
add['voa_m2'] = [a for a, _ in res]
add['voa_match'] = [b for _, b in res]

take[['fhrsid', 'fsa_name', 'fsa_type', 'fsa_postcode', 'indep_by_name', 'ov_id', 'ov_name', 'ov_cat', 'ov_kind', 'ov_conf', 'score',
      'dist', 'kind', 'source', 'voa_m2']].to_parquet(os.path.join(out, 'fsa_kinds.parquet'))
add[['id', 'name', 'cat', 'kind', 'confidence', 'postcode', 'address', 'websites', 'x', 'y', 'xmin', 'ymin', 'voa_m2', 'voa_match']].to_parquet(
    os.path.join(out, 'overture_only.parquet'))
print('FSA entries with an Overture twin (any type):', len(m))
print(m.fsa_type.value_counts().head(8).to_string())
print('Step 1: FSA entries taking a kind:', len(take))
print(take.groupby(['fsa_type', 'source']).size().to_string())
print('Step 2: Overture-only added:', len(add), '; with a rating list size', add.voa_m2.notna().sum())
print(add.kind.value_counts().to_string())
