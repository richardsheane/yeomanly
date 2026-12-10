"""Overture divisions 2026-11-18: localities (city/town/village) in GB, IE, FR with population. usage: get_towns.py out.parquet"""
import sys, pyarrow as pa, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq, pyarrow.compute as pc
s3 = fs.S3FileSystem(anonymous=True, region='us-west-2')
d = ds.dataset('overturemaps-us-west-2/release/2026-11-18.0/theme=divisions/type=division/', filesystem=s3, format='parquet')
print(d.schema.names)
f = ds.field('country').isin(['GB','IE','FR','BE','DE','CH','IT','ES','LU','NL','AD','MC','IM','JE','GG']) & (ds.field('subtype') == 'locality')
cols = {'id': ds.field('id'), 'name': ds.field('names', 'primary'), 'country': ds.field('country'), 'region': ds.field('region'),
        'cls': ds.field('class'), 'population': ds.field('population'), 'x': ds.field('bbox', 'xmin'), 'y': ds.field('bbox', 'ymin'),
        'wikidata': ds.field('wikidata')}
t = d.to_table(columns=cols, filter=f)
pq.write_table(t, sys.argv[1])
df = t.to_pandas()
print(len(df)); print(df.groupby(['country','cls']).population.agg(['size','count']).to_string())
