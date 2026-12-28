#!/usr/bin/env python3
"""Read back the house's durable issuance accounting and reconcile
it against the ledger trail.

The BG-R08 fix-now controls keep the day's counters in the D1 store
(database `bloodcart-house-store`). The ledger trail remains the
ultimate backstop: every entry the house issues is a house-signed
1-drop Payment carrying a BLOODCART/1 memo, countable by any reader.
This tool reads both sides for one network and one UTC day and
prints whether they agree:

  store side — the `issued` counter (global), the per-address
    `claims` / `creates` counters, and the claims table's status
    counts for the day.
  trail side — BLOODCART/1 entries in the house accounts'
    account_tx for that UTC day, grouped by destination.

Reconciliation is exact only for issuance since the store's epoch
(the `store_epoch` meta row, written when the schema was first
ensured): the trail count is taken over entries closed at or after
the epoch when the epoch falls on the requested day, and the tool
says so. Days before the epoch predate the store and are reported
as trail-only.

Usage:
  read_accounting.py [--network mainnet|testnet] [--day YYYY-MM-DD]

House addresses below mirror PROFILES in src/worker.js (current
house first, then previous houses) — keep them in step.
"""
import json, sys, urllib.error, urllib.request
from datetime import datetime, timezone
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials as dc

CRED = "custom.cloudflare"; HOSTS = ["api.cloudflare.com"]
BASE = "https://api.cloudflare.com/client/v4"
D1_NAME = "bloodcart-house-store"
RIPPLE_EPOCH = 946684800
MEMO_TYPE_HEX = "BLOODCART/1".encode("ascii").hex().upper()

PROFILES = {
    "mainnet": {
        "rpc": "https://s1.ripple.com:51234",
        "houses": ["r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx"],
    },
    "testnet": {
        "rpc": "https://s.altnet.rippletest.net:51234",
        "houses": ["rJYNTD9rKXXVEkSDYgJCjz4FSfGugESgT5",
                   "rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB"],
    },
}
NETWORKS = list(PROFILES)
DAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")
if "--network" in sys.argv:
    NETWORKS = [sys.argv[sys.argv.index("--network") + 1]]
if "--day" in sys.argv:
    DAY = sys.argv[sys.argv.index("--day") + 1]

def api(method, path, body=None):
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
    return (out["result"][0].get("results") or [])

def rpc(url, method, params):
    body = json.dumps({"method": method, "params": [params]}).encode()
    r = urllib.request.Request(url, data=body, method="POST")
    r.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(r, timeout=60) as resp:
        out = json.loads(resp.read().decode())
    return out["result"]

def trail_entries(profile, day, not_before_iso):
    """BLOODCART/1 entries issued by the profile's houses on `day`
    (UTC), as (destination, count). `not_before_iso` (the store
    epoch) clips the count when it falls inside the day."""
    per_dest = {}
    total = 0
    for house in profile["houses"]:
        marker = None
        while True:
            params = {"account": house, "ledger_index_min": -1,
                      "ledger_index_max": -1, "limit": 100, "forward": False}
            if marker:
                params["marker"] = marker
            res = rpc(profile["rpc"], "account_tx", params)
            for item in res.get("transactions") or []:
                tx = item.get("tx") or item.get("tx_json") or {}
                meta = item.get("meta") or {}
                if meta.get("TransactionResult") != "tesSUCCESS":
                    continue
                if tx.get("TransactionType") != "Payment" or tx.get("Account") != house:
                    continue
                if not any((m.get("Memo") or {}).get("MemoType", "").upper() == MEMO_TYPE_HEX
                           for m in tx.get("Memos") or []):
                    continue
                closed = datetime.fromtimestamp(tx["date"] + RIPPLE_EPOCH, timezone.utc)
                if closed.strftime("%Y-%m-%d") != day:
                    continue
                if not_before_iso and closed.isoformat().replace("+00:00", "Z") < not_before_iso:
                    continue
                dest = tx.get("Destination")
                per_dest[dest] = per_dest.get(dest, 0) + 1
                total += 1
            marker = res.get("marker")
            if not marker:
                break
    return total, per_dest

def main():
    acct = api("GET", "/accounts")["result"][0]; aid = acct["id"]
    res = api("GET", f"/accounts/{aid}/d1/database?per_page=100")
    db_id = None
    for db in res.get("result") or []:
        if db.get("name") == D1_NAME:
            db_id = db.get("uuid") or db.get("id")
    if not db_id:
        raise SystemExit(f"D1 database {D1_NAME} does not exist — the controls are not deployed")
    epoch_rows = d1(aid, db_id, "SELECT value FROM meta WHERE key = 'store_epoch'")
    epoch = epoch_rows[0]["value"] if epoch_rows else None
    print(f"store_epoch: {epoch or '(unset)'}   day (UTC): {DAY}")
    for network in NETWORKS:
        print(f"== {network} ==")
        counters = d1(aid, db_id,
                      "SELECT scope, address, n FROM counters WHERE network = ? AND day = ? ORDER BY scope, address",
                      [network, DAY])
        store_issued = 0
        for row in counters:
            print(f"  counter {row['scope']:8} {row['address'] or '(global)'} = {row['n']}")
            if row["scope"] == "issued":
                store_issued = row["n"]
        if not counters:
            print("  (no counters for this day)")
        statuses = d1(aid, db_id,
                      "SELECT status, COUNT(*) AS n FROM claims WHERE network = ? AND day = ? GROUP BY status ORDER BY status",
                      [network, DAY])
        for row in statuses:
            print(f"  claims[{row['status']}] = {row['n']}")
        epoch_day = epoch[:10] if epoch else None
        clip = epoch if epoch_day == DAY else None
        if epoch_day and DAY < epoch_day:
            print("  trail reconciliation skipped: the day predates the store epoch (trail-only era)")
            continue
        total, per_dest = trail_entries(PROFILES[network], DAY, clip)
        print(f"  trail entries on {DAY}" + (" at/after the store epoch" if clip else "") + f": {total}")
        for dest, n in sorted(per_dest.items()):
            print(f"    -> {dest}: {n}")
        print(f"  RECONCILE issued: store = {store_issued}, trail = {total} -> "
              + ("MATCH" if store_issued == total else "MISMATCH"))

if __name__ == "__main__":
    main()
