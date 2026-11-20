"""Auth bug-fix checks (docs/BUGS.md #1, #2, #3, #9).

Start the server first (uvicorn app.main:app), then:
    python tests/auth_test.py
Set API_URL to test another address (default http://127.0.0.1:8000).
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

BASE = os.getenv("API_URL", "http://127.0.0.1:8000")
FAILS = []


def parse(raw):
    try:
        return json.loads(raw) if raw else None
    except ValueError:
        return raw.decode(errors="replace")  # e.g. the plain "OK" of a CORS preflight


def call(method, path, body=None, headers=None):
    req = urllib.request.Request(BASE + path, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
        req.data = json.dumps(body).encode()
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, parse(r.read()), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, parse(e.read()), dict(e.headers)


def expect(label, ok, extra=""):
    if not ok:
        FAILS.append(label)
    print(f"{'PASS' if ok else 'FAIL'} {label}{('  ' + str(extra)) if extra != '' else ''}")


def register(email, password="secret123", first="Test", last="User"):
    return call("POST", "/api/auth/register",
                {"email": email, "password": password, "first_name": first, "last_name": last})


def login(email, password="secret123"):
    return call("POST", "/api/auth/login", {"email": email, "password": password})


stamp = int(time.time() * 1000)

# ---------- #1 Duplicate registration race -> never 500 ----------
print("\n== #1 duplicate email at the same moment ==")
codes = []
for attempt in range(5):
    email = f"race{stamp}_{attempt}@example.com"
    results = []
    threads = [threading.Thread(target=lambda: results.append(register(email)[0])) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    codes += results
    expect(f"round {attempt}: exactly one 201, the rest 400", results.count(201) == 1 and results.count(400) == 7,
           sorted(results))
expect("no 500 in any round", 500 not in codes)

# ---------- #2 Email case ----------
print("\n== #2 email is case-insensitive ==")
mixed = f"Mixed.Case{stamp}@Example.COM"
code, user, _ = register(f"  {mixed}  ")
expect("register with mixed case + spaces -> 201", code == 201, code)
expect("stored lower-case", user and user["email"] == mixed.lower(), user and user["email"])
expect("same email, other case -> 400", register(mixed.upper())[0] == 400)
expect("login with different case works", login(mixed.swapcase())[0] == 200)
expect("login with spaces around email works", login(f" {mixed.lower()} ")[0] == 200)
expect("wrong password still 401", login(mixed.lower(), "wrong-pass")[0] == 401)

# ---------- #3 Password and name rules ----------
print("\n== #3 password and name rules ==")
code, body, _ = register(f"short{stamp}@example.com", password="x")
expect("1-char password -> 422", code == 422, code)
expect("error names the password field", isinstance(body, dict) and isinstance(body.get("detail"), list)
       and any("password" in d["loc"] for d in body["detail"]))
expect("7-char password -> 422", register(f"seven{stamp}@example.com", password="1234567")[0] == 422)
expect("8-char password -> 201", register(f"eight{stamp}@example.com", password="12345678")[0] == 201)
expect("73-char password -> 422 (bcrypt limit)", register(f"long{stamp}@example.com", password="a" * 73)[0] == 422)
expect("blank first name -> 422", register(f"blank{stamp}@example.com", first="   ")[0] == 422)
expect("101-char last name -> 422", register(f"lname{stamp}@example.com", last="x" * 101)[0] == 422)
code, u, _ = register(f"trim{stamp}@example.com", first="  Anna ", last=" Lee  ")
expect("names are trimmed", code == 201 and u["first_name"] == "Anna" and u["last_name"] == "Lee", u)
_, tok, _ = login(f"trim{stamp}@example.com")
code, _, _ = call("PUT", "/api/users/me", {"first_name": "   "}, {"Authorization": f"Bearer {tok['access_token']}"})
expect("profile: blank first name -> 422", code == 422, code)

# ---------- #9 CORS ----------
print("\n== #9 CORS only for configured origins ==")
pre = {"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST",
       "Access-Control-Request-Headers": "content-type,authorization"}
code, _, h = call("OPTIONS", "/api/auth/login", headers=pre)
allow = {k.lower(): v for k, v in h.items()}.get("access-control-allow-origin")
expect("frontend origin allowed", code == 200 and allow == "http://localhost:5173", f"{code} {allow}")
code, _, h = call("OPTIONS", "/api/auth/login", headers={**pre, "Origin": "https://evil.example"})
allow = {k.lower(): v for k, v in h.items()}.get("access-control-allow-origin")
expect("unknown origin refused", allow is None, f"{code} {allow}")

print("\nRESULT:", "ALL PASSED" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
