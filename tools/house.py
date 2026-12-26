"""The house runner: character creation and claim verification.

The house is the game's issuing authority for BLOODCART/1 trails.
In this build the house is a bench script. The production house is the
Bloodlock judge service; this runner is its stand-in, with the same
duties and narrower powers:

  create  Read a creation request (FORMAT.md amendment A6), roll the
          stats inside the published bands, build the genesis, encrypt
          it under the key the player's signature derives, and issue it
          as a 1-drop Payment from the house account to the player.
          Amendment v1.2 (B4) adds the ceremony shapes: a request may
          carry the ceremony-derived key itself ("ceremony_key") or the
          signed ceremony blob ("signed_blob"), which this runner
          verifies against the template before deriving the key.
  claim   Read a Major Blood claim (amendment A5), derive the player's
          sheet from the trail itself, cross-check the claim's config
          against that sheet, re-simulate the run with the deterministic
          game core (claimcheck.mjs), and issue the reward entries only
          when the replay reproduces the claimed result exactly.

Secrets discipline: the lab holds the house seed (the spike's game
account) and, per player, the cartridge signature the creation request
carried. Both live in mode-600 lab files. Nothing here prints a seed or
a signature. Receipts carry hashes, ledgers, and sheets only.

Usage:
  house.py create <request.json> <receipt.json>
  house.py claim  <claim.json>  <receipt.json>

Run with the xrpl-muse-skill venv python.
"""
import json
import os
import secrets
import subprocess
import sys
import tempfile

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from cart import ZERO_PREV, canonical, chain_hash, derive_key, encrypt, load_lab  # noqa: E402
from recompute import (CLASS_ABILITY, CLASS_BAND, STATS, derive_sheet,  # noqa: E402
                       fetch_records)

from xrpl.clients import JsonRpcClient  # noqa: E402
from xrpl.models.transactions import Memo, Payment  # noqa: E402
from xrpl.transaction import submit_and_wait  # noqa: E402
from xrpl.wallet import Wallet  # noqa: E402

# The bench VM's no_proxy carries bracketed IPv6 literals that httpx
# cannot parse into URL patterns; the client build dies before any
# request. Narrow it for this process only.
for _v in ("NO_PROXY", "no_proxy"):
    if _v in os.environ:
        os.environ[_v] = "localhost,127.0.0.1"

LAB_DIR = os.path.expanduser("~/workspace/blood-deep-dive/cartridge-lab")
HOUSE_DIR = os.path.join(LAB_DIR, "house")
PLAYERS_PATH = os.path.join(HOUSE_DIR, "players.json")
MEMO_TYPE_HEX = "BLOODCART/1".encode("ascii").hex().upper()
CLIENT = JsonRpcClient("https://s.altnet.rippletest.net:51234")
CLAIMCHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claimcheck.mjs")


def house_wallet():
    lab = load_lab()
    return Wallet.from_seed(lab["game_seed"])


def load_players():
    if not os.path.exists(PLAYERS_PATH):
        return {}
    with open(PLAYERS_PATH) as f:
        return json.load(f)


def save_players(players):
    os.makedirs(HOUSE_DIR, exist_ok=True)
    with open(PLAYERS_PATH, "w") as f:
        json.dump(players, f, indent=1)
    os.chmod(PLAYERS_PATH, 0o600)


def write_receipt(path, receipt):
    with open(path, "w") as f:
        json.dump(receipt, f, indent=1)
    print(json.dumps({k: v for k, v in receipt.items() if k != "sheet_after"},
                     indent=1))


def issue(wallet, player_address, key, record):
    raw = canonical(record)
    memo = Memo(memo_type=MEMO_TYPE_HEX,
                memo_data=encrypt(key, raw).hex().upper())
    tx = Payment(account=wallet.classic_address, destination=player_address,
                 amount="1", memos=[memo])
    res = submit_and_wait(tx, CLIENT, wallet)
    r = res.result
    engine = r["meta"]["TransactionResult"]
    assert engine == "tesSUCCESS", (record["type"], engine)
    return {"type": record["type"], "xp": record["data"].get("xp", 0),
            "tx_hash": r["hash"], "ledger_index": r["ledger_index"]}


CEREMONY_MEMO_TYPE_HEX = "BLOODCART-KEY".encode("ascii").hex().upper()
CEREMONY_MEMO_DATA_HEX = "v1".encode("ascii").hex().upper()


def key_from_signed_blob(blob_hex, player):
    """FORMAT v1.2 B4, endpoint shape: decode a signed ceremony blob,
    verify every field against the template, and derive the key from
    its TxnSignature. Raises SystemExit on any mismatch."""
    from xrpl.core.binarycodec import decode
    tx = decode(blob_hex)
    house = house_wallet().classic_address
    checks = [
        (tx.get("TransactionType") == "Payment", "not a Payment"),
        (tx.get("Account") == player, "Account is not the player"),
        (tx.get("Destination") == house, "Destination is not the house"),
        (tx.get("Amount") == "1", "Amount is not 1 drop"),
        (tx.get("Fee") == "10", "Fee is not 10 drops"),
        (tx.get("Sequence") == 0, "Sequence is not 0"),
        (tx.get("Flags") == 2147483648, "Flags are not tfFullyCanonicalSig"),
    ]
    memos = tx.get("Memos") or []
    memo = (memos[0].get("Memo") or {}) if len(memos) == 1 else {}
    checks.append((memo.get("MemoType") == CEREMONY_MEMO_TYPE_HEX
                   and memo.get("MemoData") == CEREMONY_MEMO_DATA_HEX,
                   "memo is not the ceremony memo"))
    for ok, why in checks:
        if not ok:
            raise SystemExit("ceremony blob refused: " + why)
    signature = tx.get("TxnSignature") or ""
    if len(signature) != 128:
        raise SystemExit("ceremony blob refused: no 64-byte TxnSignature")
    return derive_key(signature)


def do_create(request_path, receipt_path):
    with open(request_path) as f:
        req = json.load(f)
    if req.get("v") != 1 or req.get("kind") != "bloodcart-create":
        raise SystemExit("not a bloodcart-create request")
    name, cls, player = req["name"], req["class"], req["player"]
    if cls not in CLASS_BAND:
        raise SystemExit("unknown class: %s" % cls)
    if not (1 <= len(name) <= 32):
        raise SystemExit("name out of bounds")

    # Three request shapes, one key (FORMAT A6 + v1.2 B4):
    #   legacy    "signature"     — message derivation (bloodcart-key/message-v1)
    #   ceremony  "ceremony_key"  — the loader derived the key in-page
    #   ceremony  "signed_blob"   — the house derives it from the blob
    if req.get("derivation") == "ceremony-tx-v1" and "ceremony_key" in req:
        ceremony_key = req["ceremony_key"]
        if len(ceremony_key) != 64:
            raise SystemExit("ceremony_key must be 32 bytes of hex")
        key = bytes.fromhex(ceremony_key)
        entry = {"key_hex": ceremony_key, "name": name, "class": cls,
                 "derivation": "ceremony-tx-v1"}
    elif req.get("derivation") == "ceremony-tx-v1" and "signed_blob" in req:
        key = key_from_signed_blob(req["signed_blob"], player)
        entry = {"key_hex": key.hex(), "name": name, "class": cls,
                 "derivation": "ceremony-tx-v1"}
    else:
        signature = req["signature"]
        if len(signature) != 128:
            raise SystemExit("signature must be 64 bytes of hex")
        key = derive_key(signature)
        entry = {"signature_hex": signature, "name": name, "class": cls}

    band = CLASS_BAND[cls]
    stats = {}
    for s in STATS:
        lo, hi = band[s]
        stats[s] = lo + secrets.randbelow(hi - lo + 1)
    data = {"name": name, "class": cls, "stats": stats,
            "ability": CLASS_ABILITY[cls]}
    record = {"v": 1, "seq": 0, "kind": "game", "type": "genesis",
              "data": data, "prev": ZERO_PREV}
    wallet = house_wallet()
    landed = issue(wallet, player, key, record)

    players = load_players()
    players[player] = entry
    save_players(players)

    write_receipt(receipt_path, {
        "verdict": "created", "player": player, "name": name, "class": cls,
        "ability": CLASS_ABILITY[cls], "stats": stats,
        "tx_hash": landed["tx_hash"], "ledger_index": landed["ledger_index"],
    })


def sheet_fields(sheet_text):
    fields = {}
    for line in sheet_text.split("\n"):
        if " " in line:
            k, v = line.split(" ", 1)
            fields[k] = v
    return fields


def do_claim(claim_path, receipt_path):
    with open(claim_path) as f:
        claim = json.load(f)
    player = claim["player"]
    players = load_players()

    def refuse(reason, **extra):
        receipt = {"verdict": "refused", "player": player, "reason": reason}
        receipt.update(extra)
        write_receipt(receipt_path, receipt)

    if player not in players:
        return refuse("unknown player: the house holds no creation for this address")
    entry = players[player]
    if "key_hex" in entry:
        key = bytes.fromhex(entry["key_hex"])
    else:
        key = derive_key(entry["signature_hex"])
    records, plains = fetch_records(player, key)
    sheet_text = derive_sheet(records, plains)
    if not sheet_text.startswith("CHAIN valid"):
        return refuse("the trail does not open: " + sheet_text.split("\n")[0])
    fields = sheet_fields(sheet_text)
    derived_config = {
        "class": fields["CLASS"],
        "ability": fields.get("ABILITY") or CLASS_ABILITY.get(fields["CLASS"], ""),
        "level": int(fields["LEVEL"]),
    }
    for s in STATS:
        derived_config[s] = int(fields[s])

    claimed_config = claim.get("config")
    if claimed_config is None:
        return refuse("the claim carries no config")
    for k, v in derived_config.items():
        if claimed_config.get(k) != v:
            return refuse("config mismatch on %s" % k,
                          derived=derived_config, claimed=claimed_config)

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(claim, tf)
        tmp_claim = tf.name
    try:
        out = subprocess.run(["node", CLAIMCHECK, tmp_claim],
                             capture_output=True, text=True, timeout=300)
    finally:
        os.unlink(tmp_claim)
    if out.returncode != 0:
        return refuse("replay failed to run", stderr=out.stderr.strip()[-500:])
    replayed = json.loads(out.stdout.strip().split("\n")[-1])
    claimed_result = {k: int(claim["result"][k]) for k in
                      ("score", "waves_cleared", "greens_docked",
                       "reds_killed", "whales_killed")}
    if replayed != claimed_result:
        return refuse("replay mismatch", claimed=claimed_result, replayed=replayed)

    # Settlement amendment (E3): one settlement entry per accepted
    # claim, carrying the verified totals; a zero total issues none.
    xp_total = (10 * replayed["waves_cleared"] + 2 * replayed["greens_docked"]
                + 25 * replayed["whales_killed"])
    new_records = []
    seq = len(records)
    prev = chain_hash(plains[-1]) if plains else ZERO_PREV
    if xp_total > 0:
        new_records.append({"v": 1, "seq": seq, "kind": "game",
                            "type": "settlement",
                            "data": {"waves_cleared": replayed["waves_cleared"],
                                     "greens_docked": replayed["greens_docked"],
                                     "boss_kills": replayed["whales_killed"],
                                     "boss": "The Whale",
                                     "score": replayed["score"],
                                     "reds_killed": replayed["reds_killed"],
                                     "xp": xp_total},
                            "prev": prev})

    wallet = house_wallet()
    issued = [issue(wallet, player, key, rec) for rec in new_records]

    after_records, after_plains = fetch_records(player, key)
    after_text = derive_sheet(after_records, after_plains)
    after = sheet_fields(after_text)
    write_receipt(receipt_path, {
        "verdict": "issued" if issued else "verified-no-rewards",
        "player": player,
        "replayed_result": replayed,
        "issued": issued,
        "xp_before": int(fields["XP"]), "level_before": int(fields["LEVEL"]),
        "xp_after": int(after["XP"]), "level_after": int(after["LEVEL"]),
        "sheet_after": after_text,
    })


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    cmd, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    if cmd == "create":
        do_create(src, dst)
    elif cmd == "claim":
        do_claim(src, dst)
    else:
        raise SystemExit("unknown command: %s" % cmd)


if __name__ == "__main__":
    main()
