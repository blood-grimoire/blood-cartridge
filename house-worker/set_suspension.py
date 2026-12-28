#!/usr/bin/env python3
"""Flip (or read) the house's emergency issuance suspension flag.

The flag lives in the durable issuance store (D1 database
`bloodcart-house-store`, table `flags`, name `issuance_suspended`,
one row per network). Flipping it is an OPERATOR STORE WRITE through
the Cloudflare API, authenticated by the platform account — the same
surrogate credential as deploy.py. There is deliberately no in-band
admin endpoint on the Worker and the flip never touches the signing
path: the Worker reads the flag on every /create and /claim and
refuses issuance while it stands, while read paths (/sheet,
/signin, /checks) are never gated by it.

Usage:
  set_suspension.py --network testnet|mainnet           # read state
  set_suspension.py --network testnet|mainnet --on  --write
  set_suspension.py --network testnet|mainnet --off --write

Default state (no row) is OFF. Suspending mainnet is a consequential
ops act: it refuses every creation and claim on that network until
lifted.
"""
import json, sys, urllib.error, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials as dc

CRED = "custom.cloudflare"; HOSTS = ["api.cloudflare.com"]
BASE = "https://api.cloudflare.com/client/v4"
WRITE = "--write" in sys.argv
D1_NAME = "bloodcart-house-store"

NETWORK = None
if "--network" in sys.argv:
    NETWORK = sys.argv[sys.argv.index("--network") + 1]
if NETWORK not in ("testnet", "mainnet"):
    raise SystemExit("usage: set_suspension.py --network testnet|mainnet [--on|--off --write]")
TARGET = None
if "--on" in sys.argv:
    TARGET = "1"
if "--off" in sys.argv:
    TARGET = "0"
if TARGET is not None and not WRITE:
    raise SystemExit("refusing to change the flag without --write")

def api(method, path, body=None):
    # The D1 query API is POST for reads as well as writes, so the
    # --write gate cannot sit on the HTTP method: it sits on the
    # flag change itself (TARGET above refuses without --write, and
    # the UPDATE below only runs when TARGET is set).
    r = urllib.request.Request(BASE + path, data=body, method=method)
    if body is not None:
        r.add_header("Content-Type", "application/json")
    dc.add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return dc.read_json_response(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {method} {path}:\n{e.read().decode()[:1500]}")

def d1(aid, db_id, sql, params=None):
    body = {"sql": sql}
    if params is not None:
        body["params"] = params
    out = api("POST", f"/accounts/{aid}/d1/database/{db_id}/query",
              json.dumps(body).encode())
    if not out.get("success"):
        raise SystemExit("D1 query failed: " + json.dumps(out)[:800])
    return out["result"][0]

def main():
    acct = api("GET", "/accounts")["result"][0]; aid = acct["id"]
    res = api("GET", f"/accounts/{aid}/d1/database?per_page=100")
    db_id = None
    for db in res.get("result") or []:
        if db.get("name") == D1_NAME:
            db_id = db.get("uuid") or db.get("id")
    if not db_id:
        raise SystemExit(f"D1 database {D1_NAME} does not exist — deploy the house first")
    row = d1(aid, db_id,
             "SELECT value, updated_at FROM flags WHERE network = ? AND name = 'issuance_suspended'",
             [NETWORK])
    rows = row.get("results") or []
    current = rows[0]["value"] if rows else None
    print(f"{NETWORK}: issuance_suspended = "
          + ("ON" if current == "1" else "OFF (default)" if current is None else "OFF")
          + (f" (updated {rows[0]['updated_at']})" if rows else " (no row)"))
    if TARGET is None:
        return
    d1(aid, db_id,
       """INSERT INTO flags (network, name, value, updated_at) VALUES (?, 'issuance_suspended', ?, datetime('now'))
          ON CONFLICT (network, name) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
       [NETWORK, TARGET])
    row = d1(aid, db_id,
             "SELECT value, updated_at FROM flags WHERE network = ? AND name = 'issuance_suspended'",
             [NETWORK])
    rows = row.get("results") or []
    print(f"{NETWORK}: issuance_suspended now = "
          + ("ON" if rows and rows[0]["value"] == "1" else "OFF")
          + (f" (updated {rows[0]['updated_at']})" if rows else ""))

if __name__ == "__main__":
    main()
