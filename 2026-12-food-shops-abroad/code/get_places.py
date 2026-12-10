"""Overture places 2026-11-18, food-ish categories only, for a named box. usage: get_places.py NAME xmin ymin xmax ymax out.parquet"""
import sys, time, pyarrow as pa, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
name, x0, y0, x1, y1, out = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6]
FOOD = ['butcher_shop','bakery','patisserie_cake_shop','produce_store','greengrocer','fishmonger','seafood_market','delicatessen',
 'specialty_foods_store','cheese_shop','dairy_store','honey_farm_shop','pick_your_own_farm','grocery_store','food_and_beverage_store',
 'convenience_store','organic_grocery_store','health_food_store','farm','farmers_market','specialty_grocery_store','frozen_foods_store',
 'chocolatier','candy_store','international_grocery_store','beer_wine_spirits_store','liquor_store','winery','brewery','supermarket',
 'hypermarket','food','shopping','public_market','market','discount_store','department_store','meat_shop','wholesale_store','smokehouse',
 'pasta_store','imported_food_store','herb_and_spice_store','asian_grocery_store','ethical_grocery_store','custom_cakes_shop','cupcake_shop',
 'wine_bar','tea_room','coffee_roastery','ice_cream_shop','cafe','retail','shopping_center','flea_market','food_and_drink','gourmet_store']
t0 = time.time()
s3 = fs.S3FileSystem(anonymous=True, region='us-west-2')
d = ds.dataset('overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/', filesystem=s3, format='parquet')
f = ((ds.field('bbox', 'xmin') > x0) & (ds.field('bbox', 'xmax') < x1) & (ds.field('bbox', 'ymin') > y0) & (ds.field('bbox', 'ymax') < y1))
cols = {'id': ds.field('id'), 'name': ds.field('names', 'primary'), 'confidence': ds.field('confidence'),
    'cat': ds.field('taxonomy', 'primary'), 'alts': ds.field('taxonomy', 'alternates'), 'basic': ds.field('basic_category'),
    'brand': ds.field('brand', 'names', 'primary'), 'status': ds.field('operating_status'), 'addresses': ds.field('addresses'),
    'websites': ds.field('websites'), 'socials': ds.field('socials'), 'sources': ds.field('sources'),
    'x': ds.field('bbox', 'xmin'), 'y': ds.field('bbox', 'ymin')}
tbls, n = [], 0
import pyarrow.compute as pc
for b in d.to_batches(columns=cols, filter=f, batch_size=200000, fragment_readahead=8):
    n += b.num_rows
    t = pa.Table.from_batches([b])
    m = pc.is_in(t['cat'], pa.array(FOOD)) 
    tbls.append(t.filter(m))
print(name, 'all places', n, 'kept', sum(t.num_rows for t in tbls), round(time.time()-t0), 's', flush=True)
pq.write_table(pa.concat_tables(tbls), out)
