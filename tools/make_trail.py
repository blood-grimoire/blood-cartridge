"""Deliverable 3: build the spike trail on XRPL testnet.

Events (seq order):
  0 genesis     game  Aldric, Knight
  1 xp_gain     game  +120 XP
  2 boss_kill   game  +180 XP, The Gloam Rat
  3 checkpoint  self  (player AccountSet)
  4 item_found  game  +50 XP, Ember Charm, LUK +3
  5 level_grant game  +350 XP   -> total 700 XP, level 5

Each record chains to the previous record's canonical bytes. Each record is
encrypted under the player's cartridge key and carried in a BLOODCART/1
memo. Game entries are 1-drop Payments game -> player. The self-save is a
player AccountSet. Writes TRAIL.md (hashes and ledgers only) and the
plaintext records to the lab (never to the repo).
"""
import json
import os
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from cart import MEMO_TYPE_HEX, ZERO_PREV, canonical, chain_hash, derive_key, encrypt, load_lab  # noqa: E402

from xrpl.clients import JsonRpcClient  # noqa: E402
from xrpl.models.transactions import AccountSet, Memo, Payment  # noqa: E402
from xrpl.transaction import submit_and_wait  # noqa: E402
from xrpl.wallet import Wallet  # noqa: E402

EVENTS = [
    ("game", "genesis", {"name": "Aldric", "class": "Knight"}),
    ("game", "xp_gain", {"xp": 120}),
    ("game", "boss_kill", {"xp": 180, "boss": "The Gloam Rat"}),
    ("self", "checkpoint", {}),
    ("game", "item_found", {"xp": 50, "item": "Ember Charm", "stat": "LUK", "amount": 3}),
    ("game", "level_grant", {"xp": 350}),
]

lab = load_lab()
key = derive_key(lab["player_signature_hex"])
client = JsonRpcClient("https://s.altnet.rippletest.net:51234")
game = Wallet.from_seed(lab["game_seed"])
player = Wallet.from_seed(lab["player_seed"])

records = []
prev = ZERO_PREV
for seq, (kind, typ, data) in enumerate(EVENTS):
    rec = {"v": 1, "seq": seq, "kind": kind, "type": typ, "data": data, "prev": prev}
    raw = canonical(rec)
    records.append((rec, raw))
    prev = chain_hash(raw)

rows = []
for rec, raw in records:
    memo = Memo(memo_type=MEMO_TYPE_HEX, memo_data=encrypt(key, raw).hex().upper())
    if rec["kind"] == "game":
        tx = Payment(account=game.classic_address, destination=player.classic_address,
                     amount="1", memos=[memo])
        res = submit_and_wait(tx, client, game)
    else:
        tx = AccountSet(account=player.classic_address, memos=[memo])
        res = submit_and_wait(tx, client, player)
    r = res.result
    engine = r["meta"]["TransactionResult"]
    assert engine == "tesSUCCESS", (rec["seq"], engine)
    rows.append((rec["seq"], rec["kind"], rec["type"], r["hash"], r["ledger_index"]))
    print("seq %d %-10s %-11s %s ledger %d" % (rec["seq"], rec["kind"], rec["type"], r["hash"], r["ledger_index"]))

lab_dir = os.path.expanduser("~/workspace/blood-deep-dive/cartridge-lab")
with open(os.path.join(lab_dir, "events.json"), "w") as f:
    json.dump([rec for rec, _ in records], f, indent=1)

repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(repo, "TRAIL.md"), "w") as f:
    f.write("# The Spike Trail\n\n")
    f.write("Character: Aldric, Knight. Network: XRPL testnet.\n\n")
    f.write("Game account: `%s`\n\n" % lab["game_address"])
    f.write("Player account: `%s`\n\n" % lab["player_address"])
    f.write("| seq | kind | type | transaction hash | ledger |\n")
    f.write("|-----|------|------|------------------|--------|\n")
    for seq, kind, typ, h, led in rows:
        f.write("| %d | %s | %s | `%s` | %d |\n" % (seq, kind, typ, h, led))
    f.write("\nHashes and ledgers are public facts. Keys and the cartridge\n")
    f.write("signature are not recorded here. They are not recorded anywhere\n")
    f.write("in this repository.\n")
print("TRAIL.md written; events.json in the lab")
