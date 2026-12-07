"""T76: sort Overture-only shops by what their website check found (websites_checked.csv, run on a home computer, 7 Dec)
and write two shop lists for the side run:
  cache/overture_web/   drops shops whose website is dead (unreachable, an error, parked, or taken over by spam)
  cache/overture_live/  keeps only shops whose website loads (and the few that redirect to Facebook or Instagram)
usage: filter_websites.py <tc dir> <websites_checked.csv>"""
import os, re, shutil, sys
import pandas as pd
tc, chk = sys.argv[1:3]
w = pd.read_csv(chk)
SPAM = re.compile(r'casino|slot|gamstop|gambl|\bbet|xoso|poker|togel|judi|registered with|domain|for sale', re.I)
GEN = set('the and of ltd limited shop shops farm butchers butcher bakery bakers baker deli delicatessen fish fishmonger greengrocer '
          'greengrocers fruit veg cheese dairy store stores co company sons son family home'.split())
FOOD = re.compile(r'butcher|bak|bread|cake|deli|cheese|fish|seafood|fruit|veg|greengrocer|farm|meat|food|dairy|grocer|patisser|pie|'
                  r'sausage|game|organic|produce|shop', re.I)
tok = lambda s: {t for t in re.findall(r'[a-z]{4,}', str(s).lower()) if t not in GEN}
def status(r):
    if r.verdict in ('unreachable', 'error', 'parked'):
        return 'dead'
    if r.verdict == 'live':
        title = '' if pd.isna(r.title) else r.title
        if SPAM.search(title):
            return 'dead'   # a lapsed domain taken over by spam
        if tok(r['name']) & tok(f"{title} {r.final_url}") or FOOD.search(title):
            return 'live'
        return 'live, unclear'
    return r.verdict   # social, no website
w['web_status'] = w.apply(status, axis=1)
print(w.web_status.value_counts().to_string())
src = os.path.join(tc, 'cache', 'overture')
o = pd.read_parquet(os.path.join(src, 'overture_only.parquet'))
st = dict(zip(w.id, w.web_status))
o['web_status'] = o.id.map(st).fillna('no website')
for name, keep in [('overture_web', o.web_status != 'dead'), ('overture_live', o.web_status.isin(['live', 'live, unclear', 'social']))]:
    d = os.path.join(tc, 'cache', name)
    os.makedirs(d, exist_ok=True)
    shutil.copy(os.path.join(src, 'fsa_kinds.parquet'), d)
    o[keep].to_parquet(os.path.join(d, 'overture_only.parquet'))
    print(name, int(keep.sum()), 'of', len(o))
w[['id', 'name', 'kind', 'postcode', 'website', 'verdict', 'web_status', 'title']].to_csv(
    os.path.join(tc, 'results', 'overture_t76', 'websites_status.csv'), index=False)
