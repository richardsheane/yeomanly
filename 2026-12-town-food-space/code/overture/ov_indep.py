"""Pick independent food shops out of the Overture places: kind by Overture category (or name for farm and
village shops), chains, closed places and same-name duplicates within 100 m left out. Writes ov/ov_indep.parquet
(and ov/ov_food_all.parquet: every food-retail place, chains included, for matching FSA entries)."""
import re, sys, numpy as np, pandas as pd, yaml
from pyproj import Transformer
from scipy.spatial import cKDTree
src, settings, outdir = sys.argv[1:4]
S = yaml.safe_load(open(settings))
d = pd.read_parquet(src)
d['name'] = d['name'].fillna('').str.strip()
d = d[d.name != '']
CAT = {'butcher_shop': 'butcher', 'bakery': 'baker', 'patisserie_cake_shop': 'baker', 'produce_store': 'greengrocer',
       'greengrocer': 'greengrocer', 'fishmonger': 'fishmonger', 'seafood_market': 'fishmonger', 'delicatessen': 'deli',
       'specialty_foods_store': 'deli', 'cheese_shop': 'cheese', 'dairy_store': 'cheese', 'honey_farm_shop': 'farm_shop',
       'pick_your_own_farm': 'farm_shop'}
# Food-retail categories wide enough to catch the FSA entry's twin, even if it isn't an independent kind.
FOODISH = set(CAT) | {'grocery_store', 'food_and_beverage_store', 'convenience_store', 'organic_grocery_store', 'health_food_store',
                      'custom_cakes_shop', 'farm', 'farmers_market', 'specialty_grocery_store', 'ethical_grocery_store',
                      'frozen_foods_store', 'cupcake_shop', 'chocolatier', 'candy_store', 'herb_and_spice_store',
                      'international_grocery_store', 'asian_grocery_store', 'liquor_store', 'beer_wine_spirits_store',
                      'brewery', 'winery', 'dessert_shop', 'cafe', 'coffee_shop', 'tea_room', 'sandwich_shop', 'ice_cream_shop',
                      'food_beverage_distributor', 'food_and_drink', 'restaurant', 'pasta_store', 'imported_food_store', 'smokehouse'}
low = d.name.str.lower()
farm_name = low.str.contains(r'\bfarm ?shop\b|\bfarm store\b|\bfarm butchery\b|\bfarm produce\b')
village_name = low.str.contains(r'\b(?:village|community) (?:shop|store)\b|\bpost office stores\b')
kind = d.cat.map(CAT).fillna('')
kind = kind.where(~farm_name, 'farm_shop')
kind = kind.where(~(village_name & (kind == '') & ~d.cat.isin(['food_bank', 'charity_organization', 'community_center'])), 'village_shop')
d['kind'] = kind
d['postcode'] = d.addresses.apply(lambda a: next((x['postcode'] for x in a if x.get('postcode')), '') if a is not None else '')
d['address'] = d.addresses.apply(lambda a: next((x['freeform'] for x in a if x.get('freeform')), '') if a is not None else '')
d['pc'] = d.postcode.fillna('').str.replace(' ', '').str.upper()
d['x'], d['y'] = Transformer.from_crs(4326, 27700, always_xy=True).transform(d.xmin.values, d.ymin.values)
food = d[(d.cat.isin(FOODISH)) | (d.kind != '')].drop(columns=['addresses', 'hier', 'alts'])
food['websites'] = food.websites.apply(lambda w: w[0] if w is not None and len(w) else '')
food.to_parquet(f'{outdir}/ov_food_all.parquet')

ind = food[food.kind != ''].copy()
n0 = len(ind)
cfg = S['independents']
def wm(s, words):
    pat = re.compile(r'(?<![a-z])(?:' + '|'.join(re.escape(w.lower()) for w in words) + r')(?![a-z])')
    return s.str.lower().str.contains(pat)
chain_words = cfg['exclude'] + ['cooplands', 'birds', 'oliver adams', 'greenhalgh', 'gregg', 'patisserie valerie', 'paul uk',
                                'gail', 'gails', "gail's", 'konditor', 'ole & steen', 'le pain quotidien', 'pret', 'wenzel',
                                'peters', 'thomas the baker', 'dunn', 'crust and crumb', 'jempsons', 'booths', 'whole foods',
                                'planet organic', 'holland & barrett', 'holland and barrett', 'farmison', 'donkey', 'oddbins',
                                'majestic', 'hotel cholocat', 'hotel chocolat', 'thorntons', 'lindt', 'krispy kreme',
                                'cinnabon', 'millie', "millie's", 'ben\'s cookies', 'auntie anne', 'lola', "lola's",
                                'hello fresh', 'gousto', 'mcdonald', 'kfc', 'domino', 'post office', 'pharmacy', 'chemist',
                                'butcher\'s quarter', 'muller', 'bakery ltd head office', 'restaurant', 'bar & grill', 'pub', 'inn',
                                'tearoom', 'tea room', 'tea rooms', 'bistro', 'brasserie', 'takeaway', 'wedding', 'bespoke cakes',
                                'celebration cakes', 'cakes', 'cake', 'cupcakes', 'brownies', 'cookies', 'macarons', 'doughnuts',
                                'donuts', 'bagel', 'pasty', 'pasties', 'hot bread', 'halal', 'hair', 'beauty']
# Chain bakers etc: brand set by Overture, or a name that recurs 8+ times across the box (Overture often lacks the brand).
name_key = ind.name.str.lower().str.replace(r'[^a-z0-9 ]', '', regex=True).str.replace(r'\b(ltd|limited|the)\b', '', regex=True).str.strip()
ind['name_key'] = name_key
GENERIC = set(w.lower() for w in S['sizes']['name_stop_words']) | {'old', 'little', 'cottage', 'manor', 'bake', 'bakehouse',
    'pantry', 'larder', 'block', 'crusty', 'cob', 'loaf', 'pasty', 'cornish', 'traditional', 'artisan', 'organic', 'green', 'grocer',
    'grocers', 'post', 'office', 'stores', 'church', 'mill', 'hall', 'park', 'grange', 'court', 'lodge', 'cakes', 'cake', 'sons',
    'son', 'co', 'store', 'butchery', 'fishmongers', 'fishmonger', 'cheesemonger', 'dairy', 'veg', 'patisserie', 'boulangerie',
    'confectioners', 'confectioner', 'pork', 'butchers', 'bakers', 'bakery', 'baker', 'home', 'farm', 'shop', 'deli', 'a', 'of', 'and', 'at'}
def distinctive(k):
    return any(t not in GENERIC and not t.isdigit() for t in k.split())
recurring = (name_key.map(name_key.value_counts()) >= 8) & name_key.apply(distinctive)
bk = ind.brand.fillna('').str.lower().str.replace(r'[^a-z0-9 ]', '', regex=True)
brand = (bk.str.len() > 0) & bk.apply(distinctive)
excluded = wm(ind.name, chain_words) & ~wm(ind.name, cfg.get('keep_despite_exclude', []) + ['farm shop', 'deli'])
# General grocers that Overture files as specialty food or produce stores (minimarkets, world food stores): not a deli or greengrocer.
grocer = ind.cat.isin(['specialty_foods_store', 'produce_store']) & ind.name.str.lower().str.contains(
    r'super ?market|mini ?market|convenience|food ?store|food ?centre|superstore|\bstores?\b|cash|express|off ?licen|\bnews|\bwines?\b|\bhalal\b|\bmart\b|\blocal\b')
excluded = excluded | grocer | ind.name.str.lower().str.contains(r'^paul\b|ceramic|\bgifts?\b|\bwine|\bvape|\bflorist|\bsalon\b')
ind['why_out'] = ''
ind.loc[ind.status.fillna('open') != 'open', 'why_out'] = 'closed'
ind.loc[(ind.why_out == '') & (brand | recurring), 'why_out'] = 'chain'
ind.loc[(ind.why_out == '') & excluded, 'why_out'] = 'chain or not a shop (name)'
keep = ind[ind.why_out == ''].sort_values('confidence', ascending=False)
# Same-name duplicates within 100 m: keep the most confident.
dup = np.zeros(len(keep), bool)
xy = keep[['x', 'y']].values
nk = keep.name_key.values
for a, b in sorted(cKDTree(xy).query_pairs(100)):
    if not dup[a] and not dup[b] and (nk[a] == nk[b] or nk[a] in nk[b] or nk[b] in nk[a]):
        dup[max(a, b)] = True
keep_ids = set(keep.id[~dup])
ind.loc[ind.id.isin(set(keep.id[dup])), 'why_out'] = 'duplicate'
ind.to_parquet(f'{outdir}/ov_indep_all.parquet')
out = ind[ind.why_out == '']
out.to_parquet(f'{outdir}/ov_indep.parquet')
print('independent-kind places', n0)
print(ind.why_out.replace('', 'kept').value_counts().to_string())
print(out.kind.value_counts().to_string())
print('conf>=0.5:', (out.confidence >= 0.5).sum())
