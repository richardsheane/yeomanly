"""People within 2.4 km (1.5 mi) and 8 km (5 mi) of each candidate town point, from Meta's HRSL 30 m grid."""
import sys, numpy as np, pandas as pd, rasterio
from rasterio.windows import from_bounds
from concurrent.futures import ThreadPoolExecutor
T = pd.read_parquet('data/towns.parquet')
c = T[((T.country == 'FR') & (T.population >= 5000)) | ((T.region == 'GB-ENG') & T.cls.isin(['town', 'city']))].copy()
URL = '/vsis3/dataforgood-fb-data/hrsl-cogs/hrsl_general/hrsl_general-latest.vrt'
import threading
loc = threading.local()
def pop(row):
    if not hasattr(loc, 'r'): loc.r = rasterio.open(URL)
    r = loc.r; x, y = row
    kx = 111.32 * np.cos(np.radians(y)); ky = 110.57
    dx, dy = 8.1 / kx, 8.1 / ky
    w = from_bounds(x - dx, y - dy, x + dx, y + dy, r.transform)
    a = np.nan_to_num(r.read(1, window=w, boundless=True, fill_value=0))
    ny, nx = a.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    D = np.hypot((xx + 0.5 - nx / 2) * (2 * dx / nx) * kx, (yy + 0.5 - ny / 2) * (2 * dy / ny) * ky)
    return a[D <= 2.414].sum(), a[D <= 8.047].sum()
with ThreadPoolExecutor(12) as ex:
    res = list(ex.map(pop, zip(c.x, c.y)))
c['pop_town'] = [r[0] for r in res]; c['pop_8km'] = [r[1] for r in res]
c.to_parquet('data/town_pop.parquet')
print(len(c), c[c.name.isin(['Brackley', 'Beaune', 'Towcester'])][['name', 'population', 'pop_town', 'pop_8km']])
