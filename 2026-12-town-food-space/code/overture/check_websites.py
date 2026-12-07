"""T76: is each Overture-only shop's website still there? Python 3 standard library only (nothing to install).

    python3 check_websites.py ../results/overture_t76/overture_only_links.csv websites_checked.csv

For every row with a website: fetch it (following redirects, 15 s timeout, 24 at a time) and record the HTTP status,
where it ended up, the page title, and a verdict:
  live          the page loads and doesn't look parked or dead
  parked        loads, but reads like a parked, for-sale, expired or suspended domain
  social        redirects to Facebook or Instagram (can't tell more without a login)
  error         4xx/5xx status
  unreachable   DNS failure, refused, timeout or TLS failure
Rows without a website are written with verdict "no website". It only reads public pages (GET, at most 200 KB each),
and is safe to stop and rerun: rows already in the output are skipped.
"""
import csv, os, re, ssl, sys, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

src, out = sys.argv[1], sys.argv[2]
PARKED = re.compile(r"domain (?:is )?for sale|buy this domain|this domain (?:may be|is) for sale|domain has expired|"
                    r"parked (?:free|domain|by)|sedoparking|parkingcrew|bodis|hugedomains|dan\.com|afternic|"
                    r"godaddy\.com/domainsearch|account (?:has been )?suspended|website (?:is )?(?:no longer|not) available|"
                    r"this site can.t be reached|future home of|coming soon|under construction|"
                    r"domain (?:name )?registration|renew (?:your|this) domain|this website is for sale", re.I)
HEAD = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
        "Accept": "text/html,application/xhtml+xml"}
CTX = ssl.create_default_context()

def check(url):
    u = url.strip()
    if not re.match(r"https?://", u):
        u = "http://" + u
    try:
        req = urllib.request.Request(u, headers=HEAD)
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            final, status = r.geturl(), r.status
            body = r.read(200_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return dict(status=e.code, final_url=e.geturl() if hasattr(e, "geturl") else u, title="", verdict="error", note=str(e.reason)[:80])
    except Exception as e:  # DNS, refused, timeout, TLS
        return dict(status="", final_url="", title="", verdict="unreachable", note=type(e).__name__ + ": " + str(e)[:80])
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    title = re.sub(r"\s+", " ", m.group(1)).strip()[:120] if m else ""
    if re.search(r"facebook\.com|instagram\.com", final):
        verdict = "social"
    elif PARKED.search(title) or PARKED.search(body[:20000]):
        verdict = "parked"
    elif len(re.sub(r"<[^>]+>|\s+", "", body)) < 200:
        verdict = "parked"   # an empty shell
    else:
        verdict = "live"
    return dict(status=status, final_url=final[:200], title=title, verdict=verdict, note="")

rows = list(csv.DictReader(open(src, encoding="utf-8")))
done = set()
if os.path.exists(out):
    done = {r["id"] for r in csv.DictReader(open(out, encoding="utf-8"))}
cols = ["id", "name", "kind", "postcode", "confidence", "website", "facebook", "status", "final_url", "title", "verdict", "note"]
new = not os.path.exists(out)
fh = open(out, "a", newline="", encoding="utf-8")
w = csv.DictWriter(fh, fieldnames=cols)
if new:
    w.writeheader()
todo = [r for r in rows if r["id"] not in done]
for r in [r for r in todo if not r["website"]]:
    w.writerow({**r, "status": "", "final_url": "", "title": "", "verdict": "no website", "note": ""})
todo = [r for r in todo if r["website"]]
print(f"{len(todo)} websites to check", flush=True)
n = 0
with ThreadPoolExecutor(max_workers=24) as ex:
    futs = {ex.submit(check, r["website"]): r for r in todo}
    for f in as_completed(futs):
        w.writerow({**futs[f], **f.result()})
        n += 1
        if n % 250 == 0:
            fh.flush()
            print(f"{n} of {len(todo)}", flush=True)
fh.close()
counts = {}
for r in csv.DictReader(open(out, encoding="utf-8")):
    counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
print(counts)
