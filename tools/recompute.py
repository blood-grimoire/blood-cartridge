"""Independent recomputation of the character sheet, from the ledger alone.

Fetches the player account's transactions from a public testnet node,
keeps the BLOODCART/1 entries, decrypts them with the key derived from the
lab signature, verifies the hash chain, and derives the sheet by FORMAT.md
section 6. This is a second implementation of the spec, written against
the JSON data model; the Blood core parses the canonical text itself.

Outputs:
  - the sheet as text lines on stdout (the same lines the core prints)
  - the decrypted canonical records, one per line, to the file named by
    argv[1] (default: lab/records.txt) for the Blood core to consume

Usage: recompute.py [records_out] [--tamper]
  --tamper flips one character in the third record's data before the chain
  check, to prove the chain fails at the right seq.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from cart import MEMO_TYPE_HEX, ZERO_PREV, decrypt, derive_key, load_lab  # noqa: E402

import urllib.request  # noqa: E402

RPC = "https://s.altnet.rippletest.net:51234"
BASE = {"STR": 10, "DEX": 6, "VIT": 9, "INT": 4, "WIS": 5, "LUK": 5}
PER_LEVEL = {"STR": 2, "DEX": 1, "VIT": 2, "INT": 0, "WIS": 1, "LUK": 0}
STATS = ["STR", "DEX", "VIT", "INT", "WIS", "LUK"]


def rpc(method, params):
    body = json.dumps({"method": method, "params": [params]}).encode("utf-8")
    req = urllib.request.Request(RPC, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["result"]


def fetch_entries(account):
    out, marker = [], None
    while True:
        p = {"account": account, "ledger_index_min": -1, "ledger_index_max": -1,
             "limit": 100, "forward": False}
        if marker:
            p["marker"] = marker
        res = rpc("account_tx", p)
        for item in res.get("transactions", []):
            tx = item["tx"]
            for memo in tx.get("Memos", []):
                m = memo["Memo"]
                if m.get("MemoType", "").upper() == MEMO_TYPE_HEX:
                    out.append((tx["ledger_index"], bytes.fromhex(m["MemoData"])))
        marker = res.get("marker")
        if not marker:
            break
    out.sort(key=lambda e: e[0])
    return [env for _, env in out]


def level_for(xp):
    lvl = 1
    while 50 * ((lvl + 1) * (lvl + 2) // 2 - 1) <= xp:
        lvl += 1
    return lvl


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tamper = "--tamper" in sys.argv
    out_path = args[0] if args else os.path.expanduser(
        "~/workspace/blood-deep-dive/cartridge-lab/records.txt")
    lab = load_lab()
    key = derive_key(lab["player_signature_hex"])
    envelopes = fetch_entries(lab["player_address"])
    plains = [decrypt(key, e) for e in envelopes]
    if tamper:
        third = plains[2].decode("utf-8")
        plains[2] = third.replace('"xp":180', '"xp":181').encode("utf-8")
    records = [json.loads(p) for p in plains]

    # Chain check over the plaintext bytes, in ledger order.
    prev = ZERO_PREV
    fail_seq = None
    for i, (rec, raw) in enumerate(zip(records, plains)):
        if rec["seq"] != i or rec["prev"] != prev:
            fail_seq = rec["seq"]
            break
        prev = hashlib.sha256(raw).hexdigest()

    with open(out_path, "w") as f:
        for raw in plains:
            f.write(raw.decode("utf-8") + "\n")

    if fail_seq is not None:
        print("CHAIN invalid at seq %d" % fail_seq)
        return

    xp = sum(r["data"].get("xp", 0) for r in records)
    level = level_for(xp)
    stats = dict(BASE)
    for s in STATS:
        stats[s] += PER_LEVEL[s] * (level - 1)
    name = cls = ""
    for r in records:
        if r["type"] == "genesis":
            name, cls = r["data"]["name"], r["data"]["class"]
        elif r["type"] == "boss_kill":
            stats["STR"] += 2
            stats["VIT"] += 1
        elif r["type"] == "item_found":
            stats[r["data"]["stat"]] += r["data"]["amount"]
    print("CHAIN valid")
    print("NAME " + name)
    print("CLASS " + cls)
    print("XP %d" % xp)
    print("LEVEL %d" % level)
    for s in STATS:
        print("%s %d" % (s, stats[s]))
    print("EVENTS %d" % len(records))


if __name__ == "__main__":
    main()
