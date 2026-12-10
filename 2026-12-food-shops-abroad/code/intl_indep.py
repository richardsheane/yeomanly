"""Independent specialist food shops from Overture, same rules for every country (the England rules from the towns analysis, plus French
chain and grocer words so the French data gets the same treatment). usage: intl_indep.py places.parquet towns.parquet CC settings.yaml out.parquet [min_recur]"""
import re, sys, numpy as np, pandas as pd, yaml
from scipy.spatial import cKDTree
src, towns, CC, settings, out = sys.argv[1:6]
# A name recurring this often in the country counts as a chain: 8 in England and France; scale down for small countries
# (Ireland: 3, for about a tenth of England's people).
MIN_RECUR = int(sys.argv[6]) if len(sys.argv) > 6 else 8
S = yaml.safe_load(open(settings))
d = pd.read_parquet(src)
d['name'] = d['name'].fillna('').str.strip()
d = d[d.name != ''].copy()
# Country by nearest locality point (addresses often lack a country).
T = pd.read_parquet(towns)
k = cKDTree(np.c_[T.x * np.cos(np.radians(T.y)), T.y])
_, i = k.query(np.c_[d.x * np.cos(np.radians(d.y)), d.y])
d['ctry'] = T.country.values[i]
d = d[d.ctry == CC].copy()
lat0 = d.y.mean()
d['X'] = d.x * 111320 * np.cos(np.radians(d.y)); d['Y'] = d.y * 110570
CAT = {'butcher_shop': 'butcher', 'bakery': 'baker', 'patisserie_cake_shop': 'baker', 'produce_store': 'greengrocer',
       'greengrocer': 'greengrocer', 'fishmonger': 'fishmonger', 'seafood_market': 'fishmonger', 'delicatessen': 'deli',
       'specialty_foods_store': 'deli', 'cheese_shop': 'cheese', 'dairy_store': 'cheese', 'honey_farm_shop': 'farm_shop',
       'pick_your_own_farm': 'farm_shop'}
EXTRA = {'beer_wine_spirits_store': 'wine_shop', 'chocolatier': 'chocolatier', 'farmers_market': 'market', 'public_market': 'market'}
low = d.name.str.lower()
farm_name = low.str.contains(r'\bfarm ?shop\b|\bfarm store\b|\bfarm butchery\b|\bfarm produce\b|vente (?:directe|à la ferme)|produits (?:de la )?ferme|magasin de producteurs|\bdrive fermier\b')
kind = d.cat.map(CAT).fillna('')
kind = kind.where(~farm_name, 'farm_shop')
d['kind'] = kind
d['extra'] = d.cat.map(EXTRA).fillna('')
ind = d[(d.kind != '') | (d.extra != '')].copy()
cfg = S['independents']
def wm(s, words):
    pat = re.compile(r'(?<![a-zà-ÿ])(?:' + '|'.join(re.escape(w.lower()) for w in words) + r')(?![a-zà-ÿ])')
    return s.str.lower().str.contains(pat)
chain_words = cfg['exclude'] + ['cooplands', 'birds', 'oliver adams', 'greenhalgh', 'gregg', 'patisserie valerie', 'paul uk',
    'gail', 'gails', "gail's", 'konditor', 'ole & steen', 'le pain quotidien', 'pret', 'wenzel', 'peters', 'thomas the baker', 'dunn',
    'crust and crumb', 'jempsons', 'booths', 'whole foods', 'planet organic', 'holland & barrett', 'holland and barrett', 'farmison',
    'donkey', 'oddbins', 'majestic', 'hotel chocolat', 'thorntons', 'lindt', 'krispy kreme', 'cinnabon', 'millie', "millie's",
    "ben's cookies", 'auntie anne', 'lola', "lola's", 'hello fresh', 'gousto', 'mcdonald', 'kfc', 'domino', 'post office', 'pharmacy',
    'chemist', "butcher's quarter", 'muller', 'restaurant', 'bar & grill', 'pub', 'inn', 'tearoom', 'tea room', 'tea rooms', 'bistro',
    'brasserie', 'takeaway', 'wedding', 'bespoke cakes', 'celebration cakes', 'cakes', 'cake', 'cupcakes', 'brownies', 'cookies',
    'macarons', 'doughnuts', 'donuts', 'bagel', 'pasty', 'pasties', 'hot bread', 'halal', 'hair', 'beauty',
    # French (and Irish) equivalents, so the same kinds of place are left out everywhere
    'marie blachère', 'marie blachere', 'ange', 'boulangerie ange', 'boulangerie louise', 'la mie câline', 'la mie caline', 'feuillette',
    'brioche dorée', 'brioche doree', 'pomme de pain', 'maison kayser', 'eric kayser', 'le fournil de pierre', 'les délices du fournil',
    'grand frais', "o'tera", 'otera', 'biocoop', 'picard', 'nicolas', 'v and b', 'cavavin', 'la vie claire', 'naturalia', 'bio c bon',
    'carrefour', 'intermarché', 'intermarche', 'leclerc', 'auchan', 'casino', 'franprix', 'monoprix', 'super u', 'hyper u', 'u express',
    'proxi', 'vival', 'netto', 'coccinelle', 'g20', 'leader price', 'match', 'colruyt', 'jeff de bruges', 'de neuville', 'léonidas',
    'leonidas', 'centra', 'supervalu', 'londis', 'mace', 'gala', 'daybreak', 'dunnes', 'butlers', 'insomnia', 'o\'briens',
    'snack', 'pizzeria', 'crêperie', 'creperie', 'traiteur asiatique', 'sushi', 'salon de thé', 'salon de the', 'bar', 'pmu', 'tabac',
    'kebab', 'gâteaux', 'gateaux', 'cake design', 'à domicile', 'a domicile', 'livraison', 'food truck', 'distributeur', 'distributeur de pain',
    'pain à emporter', 'casse-croûte', 'traiteur évènementiel', 'grossiste', 'cash', 'boucherie halal']
name_key = ind.name.str.lower().str.replace(r'[^a-zà-ÿ0-9 ]', ' ', regex=True).str.replace(r'\b(ltd|limited|the|sarl|sas|eurl|sa)\b', '', regex=True).str.split().str.join(' ')
ind['name_key'] = name_key
GENERIC = set(w.lower() for w in S['sizes']['name_stop_words']) | {'old', 'little', 'cottage', 'manor', 'bake', 'bakehouse',
    'pantry', 'larder', 'block', 'crusty', 'cob', 'loaf', 'pasty', 'cornish', 'traditional', 'artisan', 'organic', 'green', 'grocer',
    'grocers', 'post', 'office', 'stores', 'church', 'mill', 'hall', 'park', 'grange', 'court', 'lodge', 'cakes', 'cake', 'sons',
    'son', 'co', 'store', 'butchery', 'fishmongers', 'fishmonger', 'cheesemonger', 'dairy', 'veg', 'patisserie', 'boulangerie',
    'confectioners', 'confectioner', 'pork', 'butchers', 'bakers', 'bakery', 'baker', 'home', 'farm', 'shop', 'deli', 'a', 'of', 'and', 'at',
    # French generic words: a name made only of these is not a chain however often it recurs
    'pâtisserie', 'boucherie', 'charcuterie', 'poissonnerie', 'fromagerie', 'primeur', 'primeurs', 'maison', 'le', 'la', 'les', 'de', 'du',
    'des', 'au', 'aux', 'et', 'l', 'd', 'fournil', 'pain', 'pains', 'chez', 'artisanale', 'artisan', 'traiteur', 'saveurs', 'délices',
    'gourmandises', 'marée', 'fruits', 'légumes', 'ferme', 'épicerie', 'fine', 'bio', 'halles', 'marché', 'boulanger', 'pâtissier',
    'boucher', 'charcutier', 'poissonnier', 'fromager', 'volailles', 'volaille', 'viandes', 'produits', 'terroir', 'gourmand', 'gourmande',
    'sucré', 'salé', 'moulin', 'four', 'bois', 'feu', 'saint', 'st', 'sainte', 'centre', 'place', 'rue', 'église', 'gare', 'village',
    'vieux', 'petit', 'petite', 'grand', 'bon', 'bonne', 'mie', 'blé', 'épi', 'croissant', 'tradition', 'pâtisseries', 'chocolaterie',
    'confiserie', 'cave', 'vins', 'caviste', 'butcher\'s', 'fish', 'banette', 'campaillette', 'baguépi', 'festival', 'ronde', 'retrodor', 'copains'}
def distinctive(k):
    return any(t not in GENERIC and not t.isdigit() and len(t) > 1 for t in k.split())
recurring = (name_key.map(name_key.value_counts()) >= MIN_RECUR) & name_key.apply(distinctive)
bk = ind.brand.fillna('').str.lower().str.replace(r'[^a-zà-ÿ0-9 ]', ' ', regex=True).str.split().str.join(' ')
brand = (bk.str.len() > 0) & bk.apply(distinctive)
keepw = cfg.get('keep_despite_exclude', []) + ['farm shop', 'deli', 'boucherie', 'boulangerie', 'fromagerie', 'poissonnerie', 'charcuterie']
excluded = wm(ind.name, chain_words) & ~wm(ind.name, keepw)
# but a chain name is a chain even with "boulangerie" in it
excluded |= wm(ind.name, ['marie blachère', 'marie blachere', 'boulangerie ange', 'boulangerie louise', 'la mie câline', 'feuillette',
                          'grand frais', 'biocoop', 'picard', 'nicolas', 'boucherie halal', 'halal'])
grocer = ind.cat.isin(['specialty_foods_store', 'produce_store']) & ind.name.str.lower().str.contains(
    r'super ?market|mini ?market|convenience|food ?store|food ?centre|superstore|\bstores?\b|cash|express|off ?licen|\bnews|\bwines?\b|\bhalal\b|\bmart\b|\blocal\b'
    r'|supermarch|sup[ée]rette|alimentation|\bmini ?march|\bépicerie\b(?! fine)|\bepicerie\b(?! fine)|\bexotique|\bafricain|\basiati|\btabac|\bpresse\b|\bvins?\b|\bcave\b|\bdiscount')
excluded = excluded | grocer | ind.name.str.lower().str.contains(r'^paul\b|ceramic|céramique|\bgifts?\b|cadeaux|\bvape|\bflorist|fleuriste|\bsalon\b|coiff')
ind['why_out'] = ''
ind.loc[ind.status.fillna('open') != 'open', 'why_out'] = 'closed'
ind.loc[(ind.why_out == '') & (brand | recurring), 'why_out'] = 'chain'
ind.loc[(ind.why_out == '') & excluded & (ind.kind != ''), 'why_out'] = 'chain or not a shop (name)'
keep = ind[ind.why_out == ''].sort_values('confidence', ascending=False)
dup = np.zeros(len(keep), bool)
xy = keep[['X', 'Y']].values; nk = keep.name_key.values
for a, b in sorted(cKDTree(xy).query_pairs(100)):
    if not dup[a] and not dup[b] and (nk[a] == nk[b] or nk[a] in nk[b] or nk[b] in nk[a]):
        dup[max(a, b)] = True
ind.loc[ind.id.isin(set(keep.id[dup])), 'why_out'] = 'duplicate'
ind['websites'] = ind.websites.apply(lambda w: w[0] if w is not None and len(w) else '')
ind['n_sources'] = ind.sources.apply(lambda s: len(s) if s is not None else 0)
ind['src'] = ind.sources.apply(lambda s: ','.join(sorted({x['dataset'] for x in s})) if s is not None else '')
ind = ind.drop(columns=['addresses', 'alts', 'socials', 'sources'])
ind.to_parquet(out)
m = ind.kind != ''
print(CC, 'specialist-kind places', m.sum())
print(ind[m].why_out.replace('', 'kept').value_counts().to_string())
k = ind[m & (ind.why_out == '') & (ind.confidence >= 0.5)]
print('kept conf>=0.5 by kind:'); print(k.kind.value_counts().to_string())
print('chains by kind:'); print(ind[m & (ind.why_out == 'chain')].kind.value_counts().to_string())
print('top chain names:', ind[m & (ind.why_out == 'chain')].name_key.value_counts().head(25).to_dict())
