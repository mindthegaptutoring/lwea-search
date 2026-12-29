"""
Create one lwea_stats_full row per member id given in MEMBER_IDS (comma list).
Payloads are built at run time from the public results/history files, so no
member data is stored in the repo. Reads BD_API_KEY from the environment.
Prints only counts and HTTP status codes, never member data.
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
MODE = os.environ.get("MODE", "paid")
KEY_NAME = "lwea_stats_starter" if MODE == "starter" else "lwea_stats_full"
WEEKS = 4 if MODE == "starter" else 52
SKIP = set()  # no members skipped; user 21 is the test account and must always be included

if not KEY:
    sys.exit("BD_API_KEY is not set")
ids = [m.strip() for m in os.environ.get("MEMBER_IDS", "").split(",") if m.strip()]
if not ids:
    sys.exit("MEMBER_IDS is empty")

res = json.load(open("listing-stats/results.json"))["listings"]
hist = json.load(open("listing-stats/history.json"))["history"]
by_member = {}
for r in res:
    by_member.setdefault(str(r["member_id"]), []).append(r)


def payload(member):
    out = {"updated": date.today().isoformat(), "member_id": member, "listings": []}
    for r in by_member.get(member, []):
        g = r.get("gsc") or {}
        a = r.get("ga4") or {}
        h = hist.get(r["id"], [])[-WEEKS:]
        hist_rows = [{"date": p["date"], "impressions": p["impressions"], "clicks": p["clicks"],
                      "sessions": p["sessions"]} for p in h]
        if MODE == "starter":
            out["listings"].append({
                "id": r["id"], "title": r["title"], "url": r["url"], "posted_date": r["posted_date"],
                "ga4": {"sessions": a.get("sessions", 0), "avg_engagement_seconds": a.get("avg_engagement_seconds", 0)},
                "gsc": {"impressions": g.get("impressions", 0), "clicks": g.get("clicks", 0)},
                "history": hist_rows,
            })
            continue
        out["listings"].append({
            "id": r["id"], "title": r["title"], "url": r["url"], "posted_date": r["posted_date"],
            "ga4": {"sessions": a.get("sessions", 0), "avg_engagement_seconds": a.get("avg_engagement_seconds", 0),
                    "contact_clicks": a.get("contact_clicks", 0), "connect_pageviews": a.get("connect_pageviews"),
                    "outbound_clicks": sum((a.get("outbound_clicks_by_domain") or {}).values())},
            "gsc": {"impressions": g.get("impressions", 0), "clicks": g.get("clicks", 0), "ctr": g.get("ctr", 0),
                    "position": g.get("position", 0), "top_queries": g.get("top_queries", [])},
            "history": hist_rows,
        })
    return json.dumps(out, separators=(",", ":"))


counts = {}
for member in ids:
    if member in SKIP:
        counts["skipped"] = counts.get("skipped", 0) + 1
        continue
    body = urllib.parse.urlencode({"database": "users_data", "database_id": member,
                                   "key": KEY_NAME, "value": payload(member)}).encode()
    req = urllib.request.Request(f"{API}/users_meta/create", data=body, method="POST",
                                 headers={"X-Api-Key": KEY, "Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status = str(r.status)
    except urllib.error.HTTPError as e:
        status = f"HTTP {e.code}"
    except Exception as e:  # network or timeout
        status = type(e).__name__
    counts[status] = counts.get(status, 0) + 1

print("members requested:", len(ids))
print("results:", counts)
