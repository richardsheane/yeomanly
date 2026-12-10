"""People within 2.4 km (1.5 mi) and 8 km (5 mi) of each Irish candidate town point (plus Northern Ireland towns, for the
free-standing check, and English towns in the same tile, to compare with HRSL), from the JRC GHSL 2020 100 m grid.
Meta's HRSL is wrong in Ireland (about 3x), so Ireland uses GHSL instead.
Usage: python3 -I ghsl_pop.py data/ghsl/GHS_POP_E2020_GLOBE_R2023A_54009_100_V1_0_R3_C18.tif"""
import sys, numpy as np, pandas as pd, rasterio
from rasterio.windows import from_bounds
from pyproj import Transformer
TIF = sys.argv[1]
T = pd.read_parquet('data/towns.parquet')
c = T[((T.country == 'IE') | T.region.isin(['GB-NIR', 'GB-ENG'])) & T.cls.isin(['town', 'city'])].copy()
fwd = Transformer.from_crs(4326, 'ESRI:54009', always_xy=True)
inv = Transformer.from_crs('ESRI:54009', 4326, always_xy=True)
r = rasterio.open(TIF)
L, B, R, Tp = r.bounds
out = []
for x, y in zip(c.x, c.y):
    mx, my = fwd.transform(x, y)
    if not (L + 12000 < mx < R - 12000 and B + 12000 < my < Tp - 12000):
        out.append((np.nan, np.nan)); continue
    w = from_bounds(mx - 12000, my - 12000, mx + 12000, my + 12000, r.transform)
    a = r.read(1, window=w, boundless=True, fill_value=0).astype(float)
    a[a < 0] = 0
    ny, nx = a.shape
    t = r.window_transform(w)
    cols, rows = np.meshgrid(np.arange(nx) + 0.5, np.arange(ny) + 0.5)
    px = t.c + cols * t.a; py = t.f + rows * t.e
    lon, lat = inv.transform(px, py)
    D = np.hypot((lon - x) * 111.32 * np.cos(np.radians(y)), (lat - y) * 110.57)
    out.append((a[D <= 2.414].sum(), a[D <= 8.047].sum()))
c['pop_town'] = [o[0] for o in out]; c['pop_8km'] = [o[1] for o in out]
c = c.dropna(subset=['pop_town'])
c.to_parquet('data/town_pop_ghsl.parquet')
print(c.groupby(c.region.str[:5])['pop_town'].describe())
print(c[c.name.isin(['Kilkenny', 'Ennis', 'Tralee', 'Mullingar', 'Athlone', 'Brackley', 'Towcester', 'Ludlow'])][['name', 'region', 'pop_town', 'pop_8km']])
