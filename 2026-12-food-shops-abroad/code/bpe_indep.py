"""Independent specialist food shops in France from Insee's BPE 2025 (official, geolocated), with the same idea of
'independent' as the Overture rules: chains out by name (8+ of a distinctive name in France, or a known chain),
kinds matched to the English ones. usage: bpe_indep.py bpe_food.parquet out.parquet"""
import re, sys, numpy as np, pandas as pd
b = pd.read_parquet(sys.argv[1])
b = b[~b.DEP.astype(str).str.startswith('97') & b.LATITUDE.notna()].copy()
b['name'] = b.CNOMRS.fillna('').where(b.CNOMRS.fillna('').str.strip() != '', b.NOMRS.fillna('')).str.strip()
low = b.name.str.lower()
kind = pd.Series('', index=b.index)
kind[b.TYPEQU == 'B204'] = 'butcher'
kind[b.TYPEQU == 'B206'] = 'fishmonger'
kind[b.TYPEQU == 'B208'] = 'greengrocer'
bake = (b.TYPEQU == 'B207') & (b.APET.str.startswith('1071') | low.str.contains(r'pain|boulang|patiss|pâtiss|fournil|viennois'))
kind[bake] = 'baker'
kind[(b.TYPEQU == 'B207') & ~bake] = 'confectioner'          # 47.24Z chocolatiers, sweet shops, biscuits: an extra, like chocolatiers
oth = b.TYPEQU == 'B210'
kind[oth & low.str.contains(r'fromag|cr[èe]merie|fruiti[èe]re|laiteri')] = 'cheese'
health = low.str.contains(r'\bbio\b|biocoop|vie claire|naturalia|naturhouse|diet|di[ée]t|nutri|vrac|minceur|herbor|compl[ée]ment|sant[ée]')
kind[oth & (kind == '') & health] = 'health'                  # health food and organic grocers: not counted in England either
kind[oth & (kind == '')] = 'deli'
kind[b.TYPEQU == 'B209'] = 'drinks'
b['kind'] = kind
b = b[b.kind != ''].copy()
key = low.str.replace(r'[^a-zà-ÿ0-9 ]', ' ', regex=True).str.replace(r'\b(sarl|sas|sasu|eurl|sa|snc|ets|etablissements|ste|societe)\b', '', regex=True).str.split().str.join(' ')
b['name_key'] = key
GENERIC = set('boulangerie pâtisserie patisserie boucherie charcuterie poissonnerie fromagerie primeur primeurs maison le la les de du des au aux et l d fournil pain pains chez artisan artisanale traiteur saveurs délices delices gourmandises marée maree fruits légumes legumes ferme épicerie epicerie fine bio halles marché marche boulanger pâtissier patissier boucher charcutier poissonnier fromager volailles volaille viandes produits terroir gourmand gourmande moulin four bois feu saint st sainte centre place rue église gare village vieux petit petite grand bon bonne mie blé ble épi epi croissant tradition chocolaterie confiserie cave vins caviste banette campaillette baguépi festival ronde retrodor copains'.split())
dist = key.apply(lambda k: any(t not in GENERIC and not t.isdigit() and len(t) > 1 for t in k.split()))
recurring = (key.map(key.value_counts()) >= 8) & dist
known = low.str.contains(r'marie blach|boulangerie ange|^ange\b|boulangerie louise|mie c[âa]line|feuillette|brioche dor|pomme de pain|kayser|paul\b|grand frais|o.tera|picard|nicolas|v and b|cavavin|despi|henri boucher|la croissanterie|sophie lebreuilly|patapain|belle iloise|comtesse du barry|jeff de bruges|de neuville|leonidas|léonidas|biocoop|la vie claire|naturalia|halal')
b['chain'] = recurring | known
b.to_parquet(sys.argv[2])
print('BPE 2025, mainland France: all / independent')
print(pd.DataFrame({'all': b.kind.value_counts(), 'independent': b[~b.chain].kind.value_counts()}).to_string())
print('top chains:', b[b.chain].name_key.value_counts().head(20).to_dict())
