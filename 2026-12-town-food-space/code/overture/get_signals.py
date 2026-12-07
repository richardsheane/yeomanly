"""Overture's website, social links and source records (which dataset, when updated) for given place ids."""
import sys, pyarrow as pa, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq, pandas as pd
ids_file, out = sys.argv[1:3]
ids = pd.read_parquet(ids_file).id.tolist()
s3 = fs.S3FileSystem(anonymous=True, region='us-west-2')
d = ds.dataset('overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/', filesystem=s3, format='parquet')
f = ((ds.field('bbox', 'xmin') > -6.0) & (ds.field('bbox', 'xmax') < 2.0) & (ds.field('bbox', 'ymin') > 49.8) & (ds.field('bbox', 'ymax') < 56.0)
     & ds.field('id').isin(ids))
t = d.to_table(columns={'id': ds.field('id'), 'websites': ds.field('websites'), 'socials': ds.field('socials'), 'phones': ds.field('phones'),
                        'sources': ds.field('sources')}, filter=f)
pq.write_table(t, out); print(t.num_rows)
