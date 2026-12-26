# bloodcart-house — the Blood Cartridge house endpoint

Cloudflare Worker productizing the lab house (tools/house.py +
tools/claimcheck.mjs) for BLOODCART/1 (FORMAT.md v1.1 + the v1.2
template-transaction credential).

- Routed: https://house.bloodgrimoire.com (go-live mandate 2026-12-26)
- Test route: https://bloodcart-house.terramike.workers.dev
- **mainnet = primary** · **testnet = rehearsal**

## Endpoints

- `GET /` — service info, profiles, caps.
- `GET /checks/mainnet` — read-only mainnet checks (server_info,
  house account_info). Spends nothing.
- `POST /create` — `{name, class, address, signature_hex | template_blob,
  [public_key], [network]}`. Verifies the credential against the
  account's Ed25519 master key, rolls stats inside the FORMAT A2 bands,
  builds + encrypts the genesis, issues it as a 1-drop Payment from the
  house account. Returns `{verdict, tx_hash, address, ...}`.
  Cap: 1 creation per address per day; an address with an existing
  trail is refused.
- `POST /claim` — the FORMAT A5 claim (`{player, seed, config, steps,
  result}`) or `{address, seed, inputs, result}`, plus a credential
  (`signature_hex` or `template_blob`) so the house can open the trail.
  The sheet is derived from the player's own trail, the claim config is
  cross-checked against it, the run is re-simulated with the
  deterministic Bloodhook Defense core inside the Worker, and rewards
  issue only on an exact match (xp_gain = 10 × waves + 2 × greens, then
  one boss_kill per whale). A mismatch is refused with claimed vs
  replayed. Caps: 10 verified claims/address/day, 200 issued
  entries/day global.

## Credentials (two shapes)

1. **Message signature** (lab shape): Ed25519 signature over the fixed
   message `BLOODCART-KEY v1`, hex in `signature_hex`.
2. **Template transaction** (A′ ceremony shape, FORMAT B2): a signed,
   never submitted Payment blob in `template_blob`. Every field is
   fixed and verified: TransactionType Payment; Destination = the
   active profile's house account; Amount "1"; Fee "10"; Sequence 0;
   Flags 2147483648 (tfFullyCanonicalSig); exactly one memo with
   MemoType hex("BLOODCART-KEY") and MemoData hex("v1"); Account = the
   player; SigningPubKey = the account master key; TxnSignature must
   verify; no other field may be present.
3. **Ceremony key** (FORMAT B4 shape): `derivation: "ceremony-tx-v1"`
   with `ceremony_key` — the loader ran the ceremony and presents the
   derived key directly. Nothing is signature-verified in this shape;
   the basis is recorded as "ceremony-key".

Either way, the cartridge key is SHA-256 of the 64 raw signature bytes.
**Signature handling:** the signature is used transiently in memory
only — to verify it and to derive the key — and is never logged,
stored, or retained beyond the call. Issuance logs record only the
verification basis ("message-signature" / "template-tx").

## Layout

- `src/worker.js` — routes, profiles, caps, credential verification,
  trail derivation (port of tools/recompute.py), claim replay (port of
  tools/claimcheck.mjs).
- `src/xrpl.js` — dependency-free XRPL support: base58, RIPEMD-160,
  BigInt Ed25519 (RFC 8032), binary codec for Payment+memos, blob
  decoder, JSON-RPC. Ed25519 accounts only.
- `src/gamewasm.js` — the game core for local runs (base64 + compile).
  At deploy time `deploy.py` replaces it with a shim re-exporting the
  `game.wasm` bundle module (Cloudflare forbids runtime Wasm
  compilation from bytes).
- `deploy.py` — Cloudflare upload (surrogate-auth pattern), NETWORK
  binding, workers.dev enablement, optional `--route` for
  house.bloodgrimoire.com.

## Secrets

House seeds exist only as Worker secrets (`HOUSE_SEED_TESTNET`,
`HOUSE_SEED_MAINNET`), set through the Cloudflare API from their lab
files. They are never printed, committed, or logged. Beta shape: cap
state is in-memory per isolate; the Bloodlock judge is the production
shape for anything of value.

See TEST-RECEIPTS.md for the full test record.
