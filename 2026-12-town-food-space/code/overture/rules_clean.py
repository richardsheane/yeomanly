"""T76 follow-on (7 Dec 2026): clean the Overture-only shops by rule, the same way in every town.
Hand checks near Brackley found that every entry taken out was Overture-only, and most fell into a few kinds that rules
can catch everywhere. This writes a new overture folder (fsa_kinds.parquet copied, overture_only.parquet cleaned and some
points moved) and a CSV with every entry's rule.

Rules, in order:
  R2 moved:     a full postcode more than 3 km from the point: the point moves to the postcode (found near Banbury). The entry stays in.
  R3 not a shop: name or website title says wedding or celebration cakes, cupcakes, caterer, hog roast, car dealer,
                wholesaler, gifts, parcel counter; or Overture files it as a wholesaler or a second-hand (charity) shop.
                The existing cake words missed plurals and run-together names.
  R4 chain:     chains that slipped past the chain list (Ladurée, The Spitting Pig Co, Milkmore, ...).
  R5 baker without a shop: a baker or cake maker with no shop on the business rates list at its postcode
                (most are home bakers; public copy: label shortened, rule unchanged).
  R1 duplicate: the same shop as a counted FSA (or hand-added) independent: same postcode and the same kind or a similar
                name, or a similar name within 250 m, or the same name within 1.5 km (a head office beside its shops);
                or a second Overture entry for one shop (same postcode and kind, or same name within 250 m).
  R6 FSA says not a shop: the same business is in the FSA register as a cafe, takeaway, sandwich shop, pub, caterer or
                distributor (same postcode or within 250 m, and the same name give or take words like deli or cafe). Many Overture "delis"
                are sandwich shops. Farm shops, butchers, greengrocers, fishmongers and village shops are exempt (a farm
                shop's cafe is often what's registered).

usage: rules_clean.py <tc dir> <in overture dir> <out overture dir> <websites_status.csv> <rules csv> [--with-hand-drops]
(--with-hand-drops keeps the Brackley entries already dropped by hand, to test the rules on them. Public copy: those
hand drops are private, so this copy always behaves as if --with-hand-drops were given for them.)"""
import os, sys, re, shutil, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from rapidfuzz import fuzz
tc, src, dst, webcsv, outcsv = [os.path.abspath(a) for a in sys.argv[1:6]]
os.chdir(tc); sys.path.insert(0, tc)
import importlib.util
spec = importlib.util.spec_from_file_location('towns', os.path.join(tc, 'towns.py'))
T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)

T.S = T.merged_settings(T.S, T.S['t76_side_run'])
T.S['independents']['overture'] = src
fsa = pd.read_parquet(T.cache('fsa.parquet'))
fsa['kind'] = T.classify_independents(fsa)
F = fsa[(fsa.kind != '') & fsa.x.notna()][['fhrsid', 'name', 'postcode', 'kind', 'x', 'y']].copy()
ex = pd.DataFrame(T.S['independents'].get('extra') or [])
if len(ex):
    ex['x'], ex['y'] = T._postcode_xy(ex.postcode)
    F = pd.concat([F, ex.assign(fhrsid='extra:' + ex.name)[['fhrsid', 'name', 'postcode', 'kind', 'x', 'y']]], ignore_index=True)
o = pd.read_parquet(os.path.join(src, 'overture_only.parquet'))
if '--with-hand-drops' not in sys.argv:
    o = o[~o.id.isin(set(T.S['independents'].get('overture_drop') or []))]
o = o.reset_index(drop=True)
o['rule'], o['why'] = '', ''
web = pd.read_csv(webcsv).drop_duplicates('id').set_index('id')
o['title'] = o.id.map(web.title).fillna('').astype(str)

def key(s):
    s = s.fillna('').str.lower().str.replace('&', ' and ').str.replace(r"[’'`]", '', regex=True)
    return s.str.replace(r'[^a-z0-9 ]', ' ', regex=True).str.replace(r'\b(ltd|limited|the|co|company|and|uk)\b', ' ', regex=True).str.split().str.join(' ')
o['k'], F['k'] = key(o.name), key(F.name)
o['pc'], F['pc'] = T._norm_pc(o.postcode), T._norm_pc(F.postcode)

# R2: points far from their own postcode move to it.
pe, pn = T._postcode_xy(o.postcode)
far = np.isfinite(pe) & (np.hypot(o.x - pe, o.y - pn) > 3000)
o['moved_km'] = np.where(far, np.hypot(o.x - pe, o.y - pn) / 1000, np.nan).round(1)
o.loc[far, 'x'], o.loc[far, 'y'] = pe[far], pn[far]

def say(mask, rule, why):
    m = mask & (o.rule == '')
    o.loc[m, 'rule'] = rule
    o.loc[m, 'why'] = why if isinstance(why, str) else why[m]

# R3: not a food shop.
low = o.name.str.lower()
NOT_SHOP = r"wedding|cup ?cakes?|celebration cakes?|cakes? (design|maker|studio|couture)|cake ?decorat|cheese ?cakes?|caterer|catering|hog roast|spit roast|pig roast|\bcars?\b|\bmotors?\b|car dealer|garage|wholesale|distribut|\bgifts?\b|amazon counter|parcel shop|postbox|head office"
nm = low.str.extract('(' + NOT_SHOP + ')', expand=True)[0]
say(nm.notna(), 'R3 not a shop', 'name: ' + nm.fillna(''))
tl = o.title.str.lower().str.extract('(' + NOT_SHOP + r"|events? (venue|hire)|private hire|online shop|gift sets?)", expand=True)[0]
say(tl.notna(), 'R3 not a shop', 'website: ' + tl.fillna(''))
# cake makers whose name runs the word in ("...cakes", Cakery): a baker named for cakes and not a bakery or bakers
cakes = (o.kind == 'baker') & low.str.contains(r'cake|cakery|cakerie|brownie|cookie|macaron') & ~low.str.contains(r'baker|bakehouse|patisserie')
say(cakes, 'R3 not a shop', 'name: cake maker')
say(o['cat'].isin(['meat_wholesaler', 'produce_wholesaler', 'food_beverage_distributor', 'second_hand_store']) & ~low.str.contains('farm shop'),
    'R3 not a shop', 'Overture category: ' + o['cat'].fillna(''))

# R4: chains the chain list missed (plurals too: the list matched "greenhalgh" but not "greenhalghs").
CHAINS = r"ladur[eé]e|spitting pig|milkmore|total produce|country style foods|greenhalghs|cooplands|birds bakery|gails|oliver adams|thorntons|hotel chocolat"
ch = low.str.extract('(' + CHAINS + ')', expand=True)[0]
say(ch.notna(), 'R4 chain', 'chain: ' + ch.fillna(''))

# R5: bakers and cake makers with no shop on the rating list at the postcode.
say((o.kind == 'baker') & o.voa_match.fillna('').eq(''), 'R5 no shop', 'baker with no shop on the rating list at its postcode')

# R6: the FSA register lists the same business as something other than a food shop.
NON = ['Restaurant/Cafe/Canteen', 'Takeaway/sandwich shop', 'Pub/bar/nightclub', 'Mobile caterer', 'Distributors/Transporters',
       'Importers/Exporters', 'Hospitals/Childcare/Caring Premises', 'School/college/university', 'Hotel/bed & breakfast/guest house']
N = fsa[fsa.type.isin(NON) & fsa.x.notna()].reset_index(drop=True)
NK, NPC, NX, NY, NN, NT = key(N.name).values, T._norm_pc(N.postcode).values, N.x.values, N.y.values, N.name.values, N.type.values
ntree = cKDTree(np.c_[NX, NY])
GEN = {'deli', 'delicatessen', 'cafe', 'caf', 'coffee', 'kitchen', 'shop', 'bar', 'tea', 'room', 'rooms', 'sandwich', 'sandwiches',
       'bistro', 'bakery', 'food', 'foods', 'house', 'takeaway', 'diner', 'eatery', 'restaurant', 'new', 's'}
def same_business(a, b):
    """Near-identical names, or one name inside the other with only words like deli or cafe added."""
    if not a or not b: return False
    if fuzz.ratio(a, b) >= 90: return True
    ta, tb = set(a.split()), set(b.split())
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    return short <= long_ and (long_ - short) <= GEN and bool(short - GEN)
exempt = low.str.contains(r'farm shop|farmshop|butcher|greengrocer|fishmonger|fish monger|village shop|village store|community shop|community store')
for i, r in o[(o.rule == '') & ~exempt].iterrows():
    for j in ntree.query_ball_point([r.x, r.y], 400):
        d = np.hypot(NX[j] - r.x, NY[j] - r.y)
        if ((len(r.pc) >= 5 and r.pc == NPC[j]) or d <= 250) and same_business(r.k, NK[j]):
            o.loc[i, ['rule', 'why']] = ['R6 FSA says not a shop', f'FSA: {NN[j]} ({NT[j]})']; break

# R1: duplicates of counted FSA or hand-added independents.
F = F.reset_index(drop=True)
FX, FY, FK, FN, FKIND = F.x.values, F.y.values, F.k.values, F.name.values, F.kind.values
ftree = cKDTree(np.c_[FX, FY])
fpc = F.groupby('pc').indices
for i, r in o[o.rule == ''].iterrows():
    hit = ''
    if len(r.pc) >= 5:
        for j in fpc.get(r.pc, []):
            if FKIND[j] == r.kind or fuzz.token_set_ratio(r.k, FK[j]) >= 80:
                hit = f'same postcode as {FN[j]} ({FKIND[j]})'; break
    if not hit:
        for j in ftree.query_ball_point([r.x, r.y], 1500):
            d = np.hypot(FX[j] - r.x, FY[j] - r.y)
            if (r.k and r.k == FK[j]) or (d <= 250 and fuzz.token_set_ratio(r.k, FK[j]) >= 85):
                hit = f'{FN[j]} ({FKIND[j]}) {d:.0f} m away'; break
    if hit:
        o.loc[i, ['rule', 'why']] = ['R1 duplicate', hit]
# ...and second Overture entries for one shop (keep the most confident)
left = o[o.rule == ''].sort_values('confidence', ascending=False)
seen = {}
otree = cKDTree(left[['x', 'y']].values)
idx = left.index.values
for a, i in enumerate(idx):
    r = o.loc[i]
    if o.loc[i, 'rule']: continue
    for b in otree.query_ball_point([r.x, r.y], 250):
        j = idx[b]
        if j == i or o.loc[j, 'rule'] or b < a: continue
        q = o.loc[j]
        same_pc = len(r.pc) >= 5 and r.pc == q.pc and r.kind == q.kind
        if same_pc or fuzz.token_set_ratio(r.k, q.k) >= 90:
            o.loc[j, ['rule', 'why']] = ['R1 duplicate', f'second Overture entry for {r["name"]}']

os.makedirs(dst, exist_ok=True)
shutil.copy(os.path.join(src, 'fsa_kinds.parquet'), dst)
keep = o[o.rule == ''].drop(columns=['rule', 'why', 'title', 'k', 'pc', 'moved_km'])
keep.to_parquet(os.path.join(dst, 'overture_only.parquet'))
o['moved'] = o.moved_km.notna()
o[['id', 'name', 'kind', 'cat', 'confidence', 'postcode', 'voa_match', 'web_status', 'moved_km', 'rule', 'why']].to_csv(outcsv, index=False)
print(len(o), 'Overture-only entries;', len(keep), 'kept;', int(o.moved.sum()), 'moved to their postcode')
print(o.rule.replace('', 'kept').value_counts().to_string())
