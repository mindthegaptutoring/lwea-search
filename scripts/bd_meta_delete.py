"""
Delete ONE test row: meta_id 50317, which must be users_data / 21 / lwea_api_test.
Refuses to delete unless the row's identity matches exactly.
Reads BD_API_KEY from the environment. Never prints it.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.learnwitheveryavenue.com/api/v2"
KEY = os.environ.get("BD_API_KEY", "")
META_ID = "50317"
EXPECT = {"database": "users_data", "database_id": "21", "key": "lwea_api_test"}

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


print("== Identity check: GET /users_meta/get/" + META_ID)
s, t = call("GET", f"/users_meta/get/{META_ID}")
print(s, t)
try:
    row = json.loads(t)["message"]
    row = row[0] if isinstance(row, list) else row
except Exception:
    sys.exit("Could not read row; nothing deleted")

actual = {k: str(row.get(k, "")) for k in EXPECT}
if actual != EXPECT:
    sys.exit(f"Identity mismatch {actual}; nothing deleted")

print("== Delete: DELETE /users_meta/delete (meta_id, database, database_id)")
s2, t2 = call("DELETE", "/users_meta/delete", {"meta_id": META_ID, **EXPECT})
print(s2, t2)

print("== Verify: GET /users_meta/get/" + META_ID)
s3, t3 = call("GET", f"/users_meta/get/{META_ID}")
print(s3, t3)
