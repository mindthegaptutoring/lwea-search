"""
Create member 21's paid stats row (key lwea_stats_full) via the API.
Builds the payload at run time from the public results/history files, so no
member data is stored in the repo. Reads BD_API_KEY from the environment.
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
KEY_NAME = "lwea_stats_full"

if not KEY:
    sys.exit("BD_API_KEY is not set")

res = json.load(open("listing-stats/results.json"))["listings"]
hist = json.load(open("listing-stats/history.json"))["history"]
mine = [r for r in res if str(r["member_id"]) == MEMBER]
out = {"updated": date.today().isoformat(), "member_id": MEMBER, "listings": []}
for r in mine:
    g = r.get("gsc") or {}
    a = r.get("ga4") or {}
    h = hist.get(r["id"], [])[-52:]
    out["listings"].append({
        "id": r["id"], "title": r["title"], "url": r["url"], "posted_date": r["posted_date"],
        "ga4": {"sessions": a.get("sessions", 0), "avg_engagement_seconds": a.get("avg_engagement_seconds", 0),
                "contact_clicks": a.get("contact_clicks", 0), "connect_pageviews": a.get("connect_pageviews"),
                "outbound_clicks": sum((a.get("outbound_clicks_by_domain") or {}).values())},
        "gsc": {"impressions": g.get("impressions", 0), "clicks": g.get("clicks", 0), "ctr": g.get("ctr", 0),
                "position": g.get("position", 0), "top_queries": g.get("top_queries", [])},
        "history": [{"date": p["date"], "impressions": p["impressions"], "clicks": p["clicks"],
                     "sessions": p["sessions"]} for p in h],
    })
value = json.dumps(out, separators=(",", ":"))
print("Listings:", len(out["listings"]), "bytes:", len(value))

body = urllib.parse.urlencode({"database": "users_data", "database_id": MEMBER,
                               "key": KEY_NAME, "value": value}).encode()
req = urllib.request.Request(f"{API}/users_meta/create", data=body, method="POST",
                             headers={"X-Api-Key": KEY, "Content-Type": "application/x-www-form-urlencoded"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.status, r.read().decode(errors="replace")[:500])
except urllib.error.HTTPError as e:
    print(e.code, e.read().decode(errors="replace")[:500])
