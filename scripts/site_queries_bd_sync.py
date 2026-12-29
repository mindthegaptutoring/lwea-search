"""
Write the site-wide search-term list to one BD users_meta row so the
LWEA Paid Member Stats widget can read it. The list is passed in at run time
(SITE_QUERIES), so nothing is committed to the repo. Entries containing any
term in EXCLUDE (comma list, case-insensitive) are dropped, e.g. educator
names. Reads BD_API_KEY from the environment. Prints only counts and HTTP
status codes, never the query text.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

API = "https://www.learnwitheveryavenue.com/api/v2"
KEY = os.environ.get("BD_API_KEY", "")
OWNER_ID = "21"  # account that holds the site-wide row
KEY_NAME = "lwea_site_queries"

if not KEY:
    sys.exit("BD_API_KEY is not set")
raw = os.environ.get("SITE_QUERIES", "").strip()
if not raw:
    sys.exit("SITE_QUERIES is empty")
try:
    rows = json.loads(raw)
except ValueError:
    sys.exit("SITE_QUERIES is not valid JSON")
if isinstance(rows, dict):
    rows = rows.get("queries", [])

excluded = [t.strip().lower() for t in os.environ.get("EXCLUDE", "").split(",") if t.strip()]
kept, dropped = [], 0
for r in rows:
    q = str(r.get("query", "")).strip()
    if not q or any(t in q.lower() for t in excluded):
        dropped += 1
        continue
    kept.append({"query": q, "impressions": int(r.get("impressions", 0)), "clicks": int(r.get("clicks", 0))})
kept.sort(key=lambda r: r["impressions"], reverse=True)

value = json.dumps({"updated": date.today().isoformat(), "queries": kept[:20]}, separators=(",", ":"))
body = urllib.parse.urlencode({"database": "users_data", "database_id": OWNER_ID,
                               "key": KEY_NAME, "value": value}).encode()
req = urllib.request.Request(f"{API}/users_meta/create", data=body, method="POST",
                             headers={"X-Api-Key": KEY, "Content-Type": "application/x-www-form-urlencoded"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        status = str(r.status)
except urllib.error.HTTPError as e:
    status = f"HTTP {e.code}"
except Exception as e:
    status = type(e).__name__

print("queries received:", len(rows))
print("kept:", len(kept), "dropped by filter:", dropped)
print("result:", status)
