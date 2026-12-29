"""
Write member 21's real Starter-safe stats to lwea_stats (existing row 50312) via the API.
Uses only public-safe totals: no search queries, no contact counts.
Reads BD_API_KEY from the environment. Never prints it.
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
MEMBER = "21"
META_ID = "50312"
SRC = "listing-stats/results.json"

if not KEY:
    sys.exit("BD_API_KEY is not set")


def call(method, path, body=None):
    headers = {"X-Api-Key": KEY}
    data = None
    if body is not None:
        data = urllib.parse.urlencode(body).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(f"{API}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode(errors="replace")[:1500]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:1500]


rows = [r for r in json.load(open(SRC))["listings"] if str(r.get("member_id")) == MEMBER]
stats = {
    "updated": date.today().isoformat(),
    "visits_28d": sum((r.get("ga4") or {}).get("sessions") or 0 for r in rows),
    "page_views_28d": sum((r.get("ga4") or {}).get("pageviews") or 0 for r in rows),
    "impressions_28d": sum((r.get("gsc") or {}).get("impressions") or 0 for r in rows),
    "clicks_28d": sum((r.get("gsc") or {}).get("clicks") or 0 for r in rows),
}
value = json.dumps(stats, separators=(",", ":"))
print("Payload:", value)

print("== Identity check: GET /users_meta/get/" + META_ID)
s0, t0 = call("GET", f"/users_meta/get/{META_ID}")
print(s0, t0)
if '"database":"users_data","database_id":"21","key":"lwea_stats"' not in t0.replace(" ", ""):
    sys.exit("Identity mismatch; nothing written")

print("== Update: PUT /users_meta/update")
s1, t1 = call("PUT", "/users_meta/update", {"meta_id": META_ID, "database": "users_data",
                                            "database_id": MEMBER, "key": "lwea_stats", "value": value})
print(s1, t1)

print("== Verify: GET /users_meta/get/" + META_ID)
s2, t2 = call("GET", f"/users_meta/get/{META_ID}")
print(s2, t2)
