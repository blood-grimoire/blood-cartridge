#!/usr/bin/env python3
"""Set a house signing seed as a Worker secret, from its custody file.

This is the mechanical step of the key rotation / recovery procedure
(house-worker/ROTATION.md). The seed is read in-process from the
mode-600 lab custody file and PUT as a secret_text binding. Nothing
is printed but the secret's name and the value's length — the same
discipline as set_secrets.py.

Custody files (shape: {"network", "role", "address", "seed",
"algorithm"} — the shape of house-mainnet.json):
  mainnet: ~/workspace/blood-deep-dive/cartridge-lab/house/house-mainnet.json
  testnet: ~/workspace/blood-deep-dive/cartridge-lab/house/house-testnet.json

Usage:
  set_house_seed.py --network testnet|mainnet --write
  set_house_seed.py --network testnet --file <custody.json> --write
"""
import json, os, sys, urllib.error, urllib.request
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
import dynamic_credentials as dc

CRED = "custom.cloudflare"; HOSTS = ["api.cloudflare.com"]
BASE = "https://api.cloudflare.com/client/v4"
WRITE = "--write" in sys.argv
SCRIPT = "bloodcart-house"
LAB_HOUSE = os.path.expanduser("~/workspace/blood-deep-dive/cartridge-lab/house")

NETWORK = None
if "--network" in sys.argv:
    NETWORK = sys.argv[sys.argv.index("--network") + 1]
if NETWORK not in ("testnet", "mainnet"):
    raise SystemExit("usage: set_house_seed.py --network testnet|mainnet [--file custody.json] --write")
PATH = os.path.join(LAB_HOUSE, f"house-{NETWORK}.json")
if "--file" in sys.argv:
    PATH = sys.argv[sys.argv.index("--file") + 1]

def api(method, path, body=None):
    if method in ("POST", "PUT", "PATCH", "DELETE") and not WRITE:
        raise SystemExit(f"refusing mutating call without --write: {method} {path}")
    r = urllib.request.Request(BASE + path, data=body, method=method)
    if body is not None:
        r.add_header("Content-Type", "application/json")
    dc.add_surrogate_to_request(r, CRED, allowed_hosts=HOSTS)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return dc.read_json_response(resp)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"HTTP {e.code} {method} {path}:\n{e.read().decode()[:2000]}")

def main():
    if not WRITE:
        raise SystemExit("refusing to set a secret without --write")
    with open(PATH) as f:
        custody = json.load(f)
    seed = custody["seed"]
    name = "HOUSE_SEED_" + NETWORK.upper()
    acct = api("GET", "/accounts")["result"][0]; aid = acct["id"]
    print("account:", acct["name"], aid)
    print(f"custody file: {PATH} (address {custody.get('address')}, network {custody.get('network')})")
    body = json.dumps({"name": name, "text": seed, "type": "secret_text"}).encode()
    res = api("PUT", f"/accounts/{aid}/workers/scripts/{SCRIPT}/secrets", body)
    print(f"secret {name}: set (len {len(seed)}), success={res.get('success')}")

if __name__ == "__main__":
    main()
