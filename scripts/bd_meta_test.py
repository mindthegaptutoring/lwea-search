"""
One-off test: can the BD API create and read a users_meta row?

Writes ONE test row for member 21 under key lwea_api_test.
Does not touch lwea_stats or any other member.
Reads BD_API_KEY from the environment (GitHub secret). Never prints it.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://www.learnwitheveryavenue.com"
API = f"{SITE}/api/v2"
KEY = os.environ.get("BD_API_KEY", "")
MEMBER_ID = "21"
TEST_KEY = "lwea_api_test"
TEST_VALUE = "api create test"

if not KEY:
    sys.exit("BD_API_KEY is not set")


def call(method, path, body=None, form=False):
    url = f"{API}{path}"
    headers = {"X-Api-Key": KEY}
    data = None
    if body is not None:
        if form:
            data = urllib.parse.urlencode(body).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status, text = r.status, r.read().decode(errors="replace")
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode(errors="replace")
    return status, text[:1500]


fields = {
    "database": "users_data",
    "database_id": MEMBER_ID,
    "meta_key": TEST_KEY,
    "meta_value": TEST_VALUE,
}

print("== Attempt 1: form-encoded POST /users_meta/create")
s, t = call("POST", "/users_meta/create", fields, form=True)
print(s, t)

print("== Attempt 2: JSON POST /users_meta/create (same fields)")
s2, t2 = call("POST", "/users_meta/create", fields, form=False)
print(s2, t2)

print("== Read back: GET /users_meta/get")
s3, t3 = call("GET", f"/users_meta/get?database=users_data&database_id={MEMBER_ID}&meta_key={TEST_KEY}")
print(s3, t3)

ok = any(code in (200, 201) for code in (s, s2)) and TEST_VALUE in t3
print("RESULT:", "CREATE+READ OK" if ok else "NOT CONFIRMED, see responses above")
