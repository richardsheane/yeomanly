"""Overture places 2026-11-18 for the England and Wales box, flattened, to ov/places_ew.parquet."""
import sys, time, pyarrow as pa, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.compute as pc, pyarrow.parquet as pq
out = sys.argv[1]
t0 = time.time()
s3 = fs.S3FileSystem(anonymous=True, region='us-west-2')
d = ds.dataset('overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/', filesystem=s3, format='parquet')
f = ((ds.field('bbox', 'xmin') > -6.0) & (ds.field('bbox', 'xmax') < 2.0) &
     (ds.field('bbox', 'ymin') > 49.8) & (ds.field('bbox', 'ymax') < 56.0))
cols = {
    'id': ds.field('id'), 'name': ds.field('names', 'primary'), 'confidence': ds.field('confidence'),
    'cat': ds.field('taxonomy', 'primary'), 'hier': ds.field('taxonomy', 'hierarchy'), 'alts': ds.field('taxonomy', 'alternates'),
    'basic': ds.field('basic_category'), 'brand': ds.field('brand', 'names', 'primary'), 'brand_wd': ds.field('brand', 'wikidata'),
    'status': ds.field('operating_status'), 'addresses': ds.field('addresses'), 'websites': ds.field('websites'),
    'xmin': ds.field('bbox', 'xmin'), 'ymin': ds.field('bbox', 'ymin'),
}
tbls = []
for b in d.to_batches(columns=cols, filter=f, batch_size=200000, fragment_readahead=4):
    tbls.append(pa.Table.from_batches([b]))
    print(sum(t.num_rows for t in tbls), round(time.time() - t0), flush=True)
t = pa.concat_tables(tbls)
pq.write_table(t, out)
print('rows', t.num_rows, 'secs', round(time.time() - t0))
