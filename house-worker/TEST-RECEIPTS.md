# Blood Cartridge House Endpoint — Test Receipts

Built and tested 2026-12-26. Worker name: **bloodcart-house**.

- workers.dev test route: https://bloodcart-house.terramike.workers.dev
- Routed (go-live mandate, Mike 2026-12-26 09:43 PT): https://house.bloodgrimoire.com
- Configurations, labeled as ruled:
  - **mainnet = primary (built, read-only checked, nothing spent)**
  - **testnet = rehearsal (all issuance tests ran here)**

No seed, player signature, or cartridge key appears in this file.

## Configuration state

| Profile | Node | House account | Seed |
|---|---|---|---|
| mainnet (primary, active default) | https://s1.ripple.com:51234 | r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx | Worker secret HOUSE_SEED_MAINNET (verified locally to derive exactly this address; value never printed) |
| testnet (rehearsal) | https://s.altnet.rippletest.net:51234 | rJYNTD9rKXXVEkSDYgJCjz4FSfGugESgT5 (rotated 2026-12-27; the first house, rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB, stands in previousHouseAddresses — see the rotation wall below) | Worker secret HOUSE_SEED_TESTNET + mode-600 lab custody file house-testnet.json |

A request selects its profile with an optional `"network"` field; the
deployment default (NETWORK binding) is **mainnet** after the go-live
flip. Caps (durable D1 store since 2026-12-27 — the package B wall
below; before that date they were in-memory per isolate):

- create: **1 per address per day**
- claim: **10 verified claims per address per day**
- global issuance: **200 entries per day** (genesis + reward entries)

## Testnet rehearsal — deployed endpoint (workers.dev)

Player (fresh, faucet-funded by the lab tooling): rN12piag66USLdARaGhMUDdromDHE27ecQ

### (1) POST /create — genesis issued

Request: `{"name":"Wren","class":"Knight","address":"rN12piag66USLdARaGhMUDdromDHE27ecQ","network":"testnet","signature_hex":<not recorded>,"public_key":<public value>}`

Response (200):

```json
{"verdict":"created","network":"testnet",
 "tx_hash":"CDA309AC627A77AB9E13849F4FA8EB7E2F89EBC76D4908F9615F6BB03CD7436D",
 "ledger_index":815041,"address":"rN12piag66USLdARaGhMUDdromDHE27ecQ",
 "name":"Wren","class":"Knight","ability":"Bulwark",
 "stats":{"STR":12,"DEX":6,"VIT":12,"INT":3,"WIS":9,"LUK":4},
 "verification_basis":"message-signature"}
```

Loader-side derivation check (repo tooling, `tools/recompute.py` against
the ledger alone): **CHAIN valid** — NAME Wren, CLASS Knight, ABILITY
Bulwark, XP 0, LEVEL 1, STR 12 / DEX 6 / VIT 12 / INT 3 / WIS 9 / LUK 4,
EVENTS 1. Every rolled stat sits inside the published Knight bands
(STR 12–17, DEX 5–9, VIT 11–16, INT 3–6, WIS 5–9, LUK 4–8) and matches
the Worker's roll exactly.

### (2) POST /claim — genuine run, reward issued

Claim: seed/steps replayed from the lab's recorded genuine run
(claim-page1 steps), config = the sheet derived from the player's own
trail. True result computed independently by `tools/claimcheck.mjs`:
`{"score":23,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0}`.

Response (200):

```json
{"verdict":"issued","network":"testnet",
 "address":"rN12piag66USLdARaGhMUDdromDHE27ecQ",
 "replayed_result":{"score":23,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0},
 "issued":[{"type":"xp_gain","xp":20,
   "tx_hash":"0253EEC2FCBA1504A6E8F877D60CEB5DE03C459D53FC1E114B3387B75F1C2025",
   "ledger_index":815063}],
 "verification_basis":"message-signature",
 "xp_before":0,"level_before":1,"xp_after":20,"level_after":1}
```

Reward math per FORMAT A5: xp = 10 × waves_cleared (2) + 2 × greens_docked (0) = 20.
Post-claim ledger check (recompute.py): CHAIN valid, XP 20, EVENTS 2.

### (3) POST /claim — altered result, refused, nothing issued

Same claim with `score` altered 23 → 24. Response (200):

```json
{"verdict":"refused","reason":"replay mismatch",
 "claimed":{"score":24,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0},
 "replayed":{"score":23,"waves_cleared":2,"greens_docked":0,"reds_killed":8,"whales_killed":0}}
```

No entry was issued for the refused claim (the trail still ends at the
xp_gain of test 2; recompute shows EVENTS 2).

## Testnet rehearsal — pre-deploy local runs (same Worker code, Node harness)

- /create, message-signature: player rpn9Z4X2YyDQTzdUzFNARy8uqq6miUFpDe,
  genesis tx `3D92DFF697545EEB4A30C5A82B035A17E3EC1B28542C1C0E52C1BADBB4FEDB10`
  (ledger 815008); recompute CHAIN valid, stats in Knight bands.
- /claim genuine for that player: issued xp_gain 20,
  tx `6CD47E5AAA5797C4F51D6885D6C6F2AB387427D130BDB696DE9481BDED5AACE3`.
- /claim altered (score 95 → 96): refused, "replay mismatch",
  claimed 96 vs replayed 95.
- /create, **template-tx (A′) credential**: player
  rfaJohf1p66RB2jShupugs55QeVr5NQ5yE (Rogue "Sable"), genesis tx
  `053D52C691CCBB35179E8E6B9FC8839042797698D94AA21B2EDFA67A26C2A4FB`
  (ledger 815022), basis "template-tx". Loader-side check with the key
  derived as SHA-256 of the template's TxnSignature: CHAIN valid, stats
  in Rogue bands (STR 13, DEX 17, VIT 8, INT 8, WIS 8, LUK 13).

## mainnet configuration checks (read-only, nothing spent)

Via `GET /checks/mainnet` on the routed endpoint
(https://house.bloodgrimoire.com/checks/mainnet), 2026-12-26:

```json
{"profile":"mainnet","label":"mainnet = primary",
 "rpc":"https://s1.ripple.com:51234",
 "checks":{
  "server_info":{"result":"ok","validated_ledger_seq":109255786,"network_id":0},
  "house_account_info":{"result":"lookup returned actNotFound","address_configured":true},
  "issuance":"mainnet issuance is live-shaped: the house seed is configured as a Worker secret; issuance lands once the external 25 XRP float funds the house account"}}
```

- Profile loads; node connectivity and network parameters verified
  (network_id 0, validated ledger 109255786 at check time).
- House account r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx: **actNotFound —
  unfunded**, as expected. Funding is external and not this build's:
  awaiting float — one payment of 25 XRP to
  r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx from Mike's own wallet.
- Issuance path exercised read-only: `POST /create` with
  `{"network":"mainnet", ...}` for the unfunded house address as player
  returned `{"verdict":"refused","reason":"account not found on mainnet"}` —
  the path stops at the read-only account lookup; nothing was signed
  or submitted on mainnet.
- The mainnet seed → address derivation was verified locally (seed
  derives exactly r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx), so the first
  issuance after funding needs no further key work.

**Standing next step (first mainnet issuance, only once funded):** the
court's own test character first — a genesis for a court lab mainnet
player via the ceremony (template-tx) path, verified on the ledger,
hashes recorded — before any public claim of live. Note: a fresh
mainnet player needs its 1 XRP base reserve before a 1-drop genesis
can land; the house activating the court's lab player from the float
is the intended shape.

## Routed endpoint verification

- `GET https://house.bloodgrimoire.com/` → 200, service JSON, active
  profile "mainnet". (Cloudflare Worker custom domain on the
  bloodgrimoire.com zone; the main site Worker is untouched —
  https://bloodgrimoire.com/ still returns 200.)
- `GET https://bloodcart-house.terramike.workers.dev/` → same Worker.

## Walls and deviations (plainly)

1. **Cloudflare forbids compiling WebAssembly from bytes at runtime**
   ("Wasm code generation disallowed by embedder"). The first deployed
   claim attempts failed on exactly this. Fix: the game core is
   uploaded as a bundle module (game.wasm) and imported; deploy.py
   swaps the local base64 gamewasm.js for a shim that re-exports it.
   In-Worker re-simulation then ran for real — no replay was faked.
2. **A service restart wiped /tmp mid-build**, destroying the first
   testnet house seed (account rNE2KX1FPbFqHNzoJzAT4AAT3rPRQCRdQ9,
   faucet funds only, abandoned). Replaced by
   rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB; scratch state moved out of /tmp.
3. **A scratch signing test polluted player rc1's trail** (a test memo
   payment sent to the player address), so rc1 was retired and clean
   players (rc2/rc3/rc4) were used for the recorded tests.
4. **xrplcluster.com rate-limits Cloudflare egress** ("usage
   exceeded"); the mainnet profile uses s1.ripple.com:51234 instead.
5. **Codec bugs found and fixed during the build** (all caught by
   cross-checking against xrpl-py and live testnet submission):
   XRPL field-header type codes (UInt16=1, UInt32=2) and full-code
   second header byte; Ed25519 transaction signatures cover the raw
   signing data, not its hash; one wrong RIPEMD-160 word-order row
   (caught by diffing against a reference implementation).
6. **Never-sent accounts have no SigningPubKey on the ledger.**
   /create therefore also accepts a `public_key` field for the
   message-signature shape — never trusted on its own: the address is
   re-derived from it and the signature must verify. The template-tx
   credential needs no fallback (the blob carries its SigningPubKey).
7. **Beta shape, stated:** house seeds live in Worker secrets and cap
   state is in-memory per isolate (resets on restart). The Bloodlock
   judge is the production shape for anything of value.
8. FORMAT.md v1.2 (the A′ build) landed in the repo during this build
   (commit 481f6d6). Its Section B2 template is field-for-field the
   template in the build brief, and the deployed verification matches
   it (including "no other field is present"). Section B4's
   `ceremony_key` creation shape was added for parity after the v1.2
   text landed — see the additional test below.

## Front door rehearsal — FORMAT v1.3 SignIn enrollment (2026-12-26)

Built under Mike's green light of 2026-12-26 12:12 PT. The rollback
copy of the pre-front-door deployed source stands in
`rollbacks/2026-12-26-pre-frontdoor/`. New Worker secrets set through
the API (names and lengths only, never values): XAMAN_API_KEY,
XAMAN_API_SECRET (from the lab xaman-app.json), SESSION_SECRET
(HMAC key for house sessions; a copy stands in a mode-600 lab file).

**Egress verdict: DIRECT.** The Worker creates Xaman payloads from
Cloudflare egress with the declared User-Agent
`BloodGrimoire-House/0.1 (+https://bloodgrimoire.com)` — xumm.app
accepted the first creation. The hermes-hq relay was NOT needed and
was not built; `xamanCall` in worker.js carries the relay branch
(env XAMAN_RELAY_URL / XAMAN_RELAY_SECRET) dormant, for the day the
direct route is refused.

### (1) POST /signin/start — payload created from the Worker

Request: `{"address":"rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV","network":"testnet"}`
(the lab terramike testnet wallet). Response: verdict "started",
uuid `d950992b-a973-4a79-905c-cb3164243977`, sign_url and qr_png on
xumm.app, expires_in_min 5. GET /signin/status for it answered
`{"status":"pending"}` — the polling path works.

### (2) The match, both directions (mainnet, historical payload)

The door test's real signed SignIn payload
`4e43a1f1-f22c-490d-b883-1a8deaa413a7` (signed 2026-12-26 12:04 PT by
rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52) was polled through the deployed
endpoint:

- Claimed address = the signer: `{"status":"signed", ...,
  "exists":false, "signin_txid":"5FFEDC82...8E393"}` plus a house
  session (298 chars). The txid matches the door test record.
- Claimed address = a different wallet (rJz7ooSy...):
  `{"status":"refused", "reason":"the sign-in proved a different
  account than the address claimed", "signed_account":"rfYZ17..."}`.

No character was created on mainnet in this rehearsal.

### (3) POST /create — testnet genesis through a session

A rehearsal session was minted in the lab (HMAC over the lab-held
session secret; the production path takes its session from (2)).
Player rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV, name "Doorprobe",
class Mage, network testnet. The first POST's connection dropped
after the Worker acted; a ledger check (not a blind retry) proved
the genesis had landed:

- Genesis tx `BB9F5A746D94F3539E432AF1E7A9A6CA2354A611A3020CB9345BB16995342143`,
  ledger 817940 (testnet), house rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB.
- GET /sheet derives: Doorprobe, Mage, Ember, XP 0, LEVEL 1,
  STR 5 / DEX 9 / VIT 6 / INT 14 / WIS 11 / LUK 5 — every value
  inside the published Mage bands. EVENTS 1.
- The enrollment memo reads back exactly as FORMAT C4 shapes it
  (door "signin-v1.3", signin_uuid "rehearsal-2026-12-26", house,
  network). Doorprobe is a rehearsal character on testnet; it is
  not a player's character and claims no first.

### (4) POST /claim — session ownership, both directions

- Zero-reward claim (seed 42, no steps, the derived config):
  `{"verdict":"verified-no-rewards", "verification_basis":
  "signin-session", ...}` — the in-Worker replay ran, nothing
  issued, XP 0 before and after.
- Same claim with `player` set to a different address:
  `{"verdict":"refused", "reason":"the claim's player is not the
  session's proven address"}`.

### (5) GET /sheet verdicts

- Primus (mainnet, ceremony-v1): "legacy-encrypted", 1 entry.
- Wren (testnet, message-v1): "legacy-encrypted", 2 entries.
- A characterless testnet address: "none".

### (6) A wall found and fixed during the rehearsal

The first match-positive poll timed out: the status handler scanned
the PLAYER's account history for the existence check, and a busy
mainnet wallet pages for minutes. Fix: house-side scans
(`fetchHouseTrail`) — genesis is always a house-issued Payment, so
the house's own history answers existence exactly, and a v1.3 trail
is entirely house-issued. Player-side scans remain only where a
legacy trail must be opened with its key (unchanged legacy paths)
and as the /sheet fallback for the legacy verdict.

Mainnet float check after the rehearsal: house balance 1,999,909
drops — untouched. No mainnet issuance of any kind ran.

## Additional test — ceremony_key creation shape (FORMAT B4)

After the v1.2 amendment landed, /create was extended with the B4
shape (`derivation: "ceremony-tx-v1"` + `ceremony_key`) and retested
through the routed endpoint (testnet profile selected per-request):
player rBNJPLSZTsh7KQp1MVZCQZnJdU66cBZrXR (Mage "Mira"), genesis tx
`D52E5A1AF5E32A6B2DFCF27574A4DF75DF522CB39AE297B2557C566D2A3B5DC7`
(ledger 815122), basis "ceremony-key". Loader-side check with the raw
ceremony key: CHAIN valid, stats in Mage bands (STR 5, DEX 11, VIT 9,
INT 18, WIS 14, LUK 7). The key itself is not recorded here.

## terQUEUED pending fix — Reliable Transaction Submission (2026-12-26)

Filed after Mike's tap-through: Terramike's genesis (mainnet tx
`CE6CE75241996C898639C014C52DF680A33524F2D8C101AA95B95AA51E78F8EF`,
ledger 109258537, tesSUCCESS, validated 2026-12-26 12:50:11 PM PT)
was first reported by the loader as "The house refused: submit
failed: terQUEUED." The submission had not failed — the node
queued it (terQUEUED), the old submit path threw on any engine
result not starting with "tes", and the transaction validated on
its own shortly after. The character was never in danger; the
message was wrong.

The fix (src/worker.js):

- New shared helper `submitAndWait(profile, signed,
  lastLedgerSequence)`, used by both issuance paths
  (`issueEntry`, legacy envelope; `issueEntryPlain`, v1.3
  plaintext):
  - `tes*` or `ter*` at submit → the transaction stands; poll
    it by hash (1s cadence, up to 60 rounds) until it
    validates. Validated tesSUCCESS → landed. Validated with
    any other result → final failure. LastLedgerSequence
    passing unvalidated → final failure ("tx expired
    unvalidated — nothing was written"). Still inside its
    window when the in-request watch ends →
    `{pending: true, tx_hash}`. An unknown outcome never
    triggers a replacement submission: the signed transaction
    is neither re-signed nor re-sent.
  - Any other engine result at submit (tel/tem/tef/tec) →
    rejected outright, thrown as before.
- /create (both doors): a pending genesis returns
  `{verdict: "pending", tx_hash, note}` — the note states the
  transaction is queued, has not been refused, and must not be
  submitted again. The create is counted against the caps when
  the verdict is pending, so nothing can race the outstanding
  submission.
- /claim (both doors): entries issue in order; a pending entry
  stops the loop (later entries must not be submitted over the
  sequence the queued entry holds) and the response verdict is
  "pending", the issued list showing which entry is queued;
  xp_after/level_after are null until the sheet catches up.
- Loader (sanguineos artifact, edited through the artifact
  tools only): the create and claim handlers gained a pending
  branch — queued-not-refused copy, a do-not-submit-again
  warning, and 3s × 40 sheet polling that loads/reloads the
  sheet when the record lands. Rollback of the previous
  desktop: `bloodgrimoire-site/rollbacks/desktop-pre-terqueued-fix-2026-12-26.html`
  (762,057 B, SHA-256 3d48d2ed…f64a). New live desktop:
  764,940 B, SHA-256
  511a63462d0b66a6e17e54b6317d7d411a06a437aa9b40199ba93ed3d0bb9600;
  apex and www verified byte-identical to the export from a
  clean egress (hermes-hq); /play unchanged (92,193 B,
  9a1fd9fe…5edc). One mid-propagation fetch counted the old
  size while its hash already read the new bytes; three
  consecutive fetches and a cache-busted fetch then read
  764,940 B / 511a6346… consistently.

Local verification before deploy:

- node --check on the edited worker.js and xrpl.js (parsed as
  ESM): OK.
- A stubbed-RPC harness ran the extracted submitAndWait
  through six scenarios, all as designed: terQUEUED→validates
  returns the landing; tesSUCCESS→validates returns at once;
  tef at submit throws immediately (one RPC call, no poll);
  terQUEUED→LastLedgerSequence passing throws the expired
  failure; terQUEUED still inside its window at the watch's
  end returns {pending: true}; validated tec throws the final
  result.

Deploy + live probes (read-only; no ledger submission ran, no
character was created):

- Rollback of the pre-fix deployed source:
  `rollbacks/2026-12-26-pre-terqueued-fix/` (repo HEAD 1f76e93
  source — the front-door build).
- `deploy.py --write --network mainnet --route`: worker
  upload success, NETWORK = mainnet, house.bloodgrimoire.com
  domain attached.
- `GET /sheet?address=rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52`
  (mainnet) → verdict "ok": Terramike, Mage, Ember, LEVEL 1,
  XP 0, STR 7 / DEX 9 / VIT 7 / INT 18 / WIS 14 / LUK 8,
  EVENTS 1; the enrollment block reads back with signin_uuid
  9cf41fd5-4710-44ec-9938-69f90f769049 and signin_txid
  322003AFEF0358272E176FFE8FB8822FDA3B8F3EF94428841D0B239E19CDF0AD,
  exactly as issued.
- `POST /signin/start` for the lab mainnet player
  rnUH12gyKQR9UUrKLVY9h8bTdpAaB3iG2n → verdict "started",
  payload ce8bfe10-59fc-435d-abc9-020453432590 (Xaman egress
  and credentials healthy after the deploy; the payload was
  left to expire unsigned — nothing signed, nothing
  submitted).
- `GET /` → service bloodcart-house, active profile mainnet.

---

## Major Blood session-claim build — 2026-12-26

The house change is minimal: the claim replay learns the FORMAT
A5 retire step `"r"` (one line in `replay()`), and the game core
bound at deploy time gains the `bh_retire` verb. Rollback of the
pre-change source: `rollbacks/2026-12-26-pre-sessionclaim/`.
`deploy.py --write --network mainnet --route`: worker upload
success, NETWORK = mainnet, house.bloodgrimoire.com attached.

Read-only probes after the deploy (no mainnet writes of any kind):

- `GET /sheet` (mainnet) for Terramike
  rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52 → verdict "ok": 925 XP,
  LEVEL 5, EVENTS 27 — the mainnet trail exactly as its owner
  left it.
- `GET /sheet` (testnet) for Doorprobe
  rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV → verdict "ok": XP 0,
  LEVEL 1, EVENTS 1 (the rehearsal baseline).

### Live rehearsal — the full loop on testnet

The desktop loader's half stands in shipped code (the loader
publishes `window.__sosHouseSession` on sign-in success and
clears it on lock and on window close). The game half was driven
end to end in a DOM harness running the REAL embed host and the
REAL new core, with Doorprobe's sheet and a lab-minted session
(the established rehearsal pattern; the token was minted
in-process from the lab-held secret and never printed):

- The session sheet applied (Doorprobe, Mage, Ember, lvl 1); the
  retire bar stood during play.
- Passive play to 2 docked greens, then **Retire** at wave 1:
  the claim log ran 912 steps and ends in `"r"`; the claim's
  result read {score 10, waves_cleared 0, greens_docked 2,
  reds_killed 0, whales_killed 0}.
- **Claim XP from the house** was offered in the claim panel and
  clicked. The house re-simulated the retired run and answered
  `issued`: "Reward written to the ledger: XP 0 → 4 (level 1)".
- The xp_gain landed on the testnet trail: tx
  `935F7EB801F31B232E0F232372896577A64282E4C4D3ECD3A9FCA343F68EE7E6`,
  ledger 819148, xp 4 — exactly 2 × the 2 docked greens.
  Doorprobe's sheet after: XP 4, EVENTS 2.
- Independent agreement: `tools/claimcheck.mjs` replayed the
  same claim through the lab path and printed the identical
  result — the retired run replays exactly in both replay
  implementations.

## Config-gate fix — FORMAT D prefix verification (2026-12-26)

The gate change of FORMAT.md's D amendment, built under Mike's
approval of 2026-12-26 13:57 PT. Pre-change source:
`rollbacks/2026-12-26-pre-configgate/`. Deployed
`deploy.py --write --network mainnet --route` (upload success,
domain attached); the deploy also created the KV namespace
`bloodcart-refusals` (080f00bacabe41a4ab379a863ff7ad1f) and
bound it as REFUSAL_LOG.

### Gate unit checks (offline, real worker functions)

The worker's own tables / canonical / deriveSheet /
resolveClaimConfig were extracted and driven in Node against a
synthetic trail shaped exactly like Terramike's (his genesis
rolls; xp_gain 300, 25 boss_kill, xp_gain 210, 19 boss_kill =
47 entries, 1610 XP):

- sheet@46 = {Mage, Ember, 7, STR 93, DEX 15, VIT 56, INT 30,
  WIS 26, LUK 8}; sheet@47 = STR 95 / VIT 57 — the diagnosis's
  fingerprint to the digit.
- Every prefix 1..47 verifies, stamped (via "height") and
  unstamped (via "prefix"); the height-less 46-config resolves
  at heights [46]; a wrong stamp falls through to the search.
- Bogus STR 94, tampered level 8, tampered ability: refused.
- A second small Knight trail verifies at every prefix.
- ALL PASS.

### Live rehearsal — testnet, Doorprobe

Player rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV (Doorprobe, Mage,
Ember, lvl 1, config STR 5 / DEX 9 / VIT 6 / INT 14 / WIS 11 /
LUK 5). Session lab-minted in-process from the lab-held secret
(never printed). Runs were generated by driving the real core
the way the host logs it (passive play, retire after 2 docked
greens; 946–983 steps), and each generated result was first
reproduced exactly by tools/claimcheck.mjs.

- **A — stamped at the current height (2):** verdict `issued`,
  config_check {via "height", heights [2]}, XP 4 → 8.
  xp_gain tx `6F1F78620AC7FFCAE6CE8BFA4721F87561C0FE8E795A015E8B4B9246C382A40D`,
  ledger 819961.
- **B — stamped height 2, trail grown to 3:** verdict
  `issued`, config_check {via "height", heights [2]},
  XP 8 → 12. xp_gain tx
  `0C8AAA61E33E7DC08FEDB8AF16F068EF4A87793A47A22D347E92FBB0E41B054F`,
  ledger 819963.
- **C — no height (the backward path):** verdict `issued`,
  config_check {via "prefix", heights [1,2,3,4]}, XP 12 → 16.
  xp_gain tx
  `0FF6BEA21EC3A503434F414F91F8EB68376A2541D32D2D34B5EB72D4CBBC8A3A`,
  ledger 819965.
- **D — bogus config (STR 99):** verdict `refused`, reason
  "config mismatch on STR", derived = the true config. The
  refusal record stands in the KV ring, read back with
  read_refusals.py: door "signin-v1.3", stage "config",
  claimed_config STR 99, derived_config STR 5,
  claimed_result {score 10, waves 0, docked 2, reds 0,
  whales 0}, replayed_result null, steps {count 983,
  sha256 3fb95d80774843d1d2f8bdc191c62873d04be1df1056c701257418c230e866bc}
  — digest only, no steps, no session.
- Doorprobe after: XP 16, LEVEL 1, EVENTS 5.

### Mainnet — read-only after the deploy

GET /sheet for Terramike rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52:
verdict "ok", 1610 XP, LEVEL 7, EVENTS 47, STR 95 / VIT 57 —
the mainnet trail exactly as its owner left it. No mainnet
claim, creation, or write of any kind ran in this build; the
saved claim from the refused run is Mike's tap-through.

## Settlement amendment — FORMAT E (2026-12-26)

One settlement entry per accepted claim, replacing the xp_gain
+ per-kill boss_kill issuance (FORMAT Amendment E). Surfaces
synced in the same build: house deriveSheet + both claim write
paths (worker.js), tools/recompute.py, tools/house.py issuance,
the Blood reference core (main.blood), and the desktop's
embedded core + event summary. The game core is untouched:
dist/game.wasm sha256 a9a436339387f80584d8661c7f231ffa1e3f62c87e083c4968e1b539194af251
before and after.

### Derivation equivalence (offline, three implementations)

Synthetic trails on one genesis (Terramike's rolled Mage):
legacy shape (genesis + xp_gain 300 + 25 boss_kill + xp_gain
210 + 19 boss_kill, 47 records), settlement shape (genesis +
2 settlement entries, 3 records), and mixed (genesis + xp_gain
300 + 25 boss_kill + 1 settlement, 28 records) derive
IDENTICALLY under tools/recompute.py, the reference core
(tools/corecheck.mjs: AGREE, byte-identical), and the house's
real deriveSheet (run from worker.js source): XP 1610,
LEVEL 7, STR 95 / DEX 15 / VIT 57 / INT 30 / WIS 26 / LUK 8 —
only EVENTS differs (47 / 3 / 28), as it must: it counts
records. A zero-kill settlement (xp 40) adds no stat bonus on
any surface. Core tests: blood check ok, lint 0, test 8/8
(two new: settlement settles a claim; mixed derives like its
expansion). Rebuilt core: build/cartridge.wasm 48,519 bytes,
sha256 4df1472ab5cad60b7c7b033f7fb3f1eadfa4fd3c57152a1cc61297bc868c1817
(was 48,337 bytes, 8edf3781…).

### Config gate over mixed trails (offline, real worker functions)

resolveClaimConfig re-run against the mixed and legacy
synthetic trails: every prefix verifies, stamped (via
"height") and unstamped (via "prefix"). The Terramike
fingerprint reproduces on the synthetic legacy trail:
height 46 → STR 93 / VIT 56, XP 1585; height 47 → STR 95 /
VIT 57. A bogus STR 94 config and a tampered level are both
refused.

### Real-trail regression (read-only)

- Terramike (mainnet, rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52):
  the trail grew by its owner's own play after the config-gate
  tap-through (one more legacy claim: xp_gain 56 + 1 boss_kill).
  First 54 records under the new code derive to exactly the
  standing sheet — XP 1864, LEVEL 8, STR 107 / DEX 16 /
  VIT 64 / INT 32 / WIS 28 / LUK 8, EVENTS 54 — and the full
  56-record trail derives identically on all three surfaces
  and on the deployed house /sheet: XP 1945, LEVEL 8,
  STR 109 / DEX 16 / VIT 65 / INT 32 / WIS 28 / LUK 8.
- Doorprobe (testnet) via /sheet before the rehearsal:
  XP 16, LEVEL 1, EVENTS 5 — as recorded.
- Aldric (testnet, encrypted) via recompute.py: XP 700,
  LEVEL 5, STR 20 / DEX 10 / VIT 18 / INT 4 / WIS 9 / LUK 8,
  EVENTS 6. Sable: XP 26, LEVEL 1, genesis stats, EVENTS 2.
  Mira: XP 0, LEVEL 1, STR 5 / DEX 7 / VIT 8 / INT 16 /
  WIS 10 / LUK 6, EVENTS 1. Wren's (Knight) ceremony-held
  signature is not in the lab registry, so her encrypted
  trail could not be re-derived here; her derivation stands
  as recorded at creation in this file, and the settlement
  branch is inert for legacy-only trails (proven above).

### Live rehearsal — testnet, Doorprobe settles in ONE entry

Run generated by driving the real core under Doorprobe's
config with a whale-priority gunner (seed 42, 10,618 frames),
first reproduced exactly by tools/claimcheck.mjs: score 3017,
waves 6, docked 32, reds 49, whales 8. Session lab-minted
in-process (never printed). POST /claim (network testnet,
height 5): verdict `issued`, config_check {via "height",
heights [5]}, issued = exactly ONE entry:
{type "settlement", xp 324}, tx
`646FC179A8F319DE5113875A02C1C77A6D13FEAD92B3548233878BD61758F945`,
ledger 821348. XP 16 → 340, LEVEL 1 → 3. Trail count 5 → 6.
After: /sheet and the locally fetched trail agree — CHAIN
valid, EVENTS 6, STR 21 / DEX 11 / VIT 16 / INT 18 / WIS 15 /
LUK 5; the settlement record on the ledger carries
waves_cleared 6, greens_docked 32, boss_kills 8, boss
"The Whale", score 3017, reds_killed 49, xp 324, in the E2
key order. Under the old shape this claim would have written
9 entries at 909 drops; it wrote 1 entry at 101 drops.

### Mainnet — read-only after the deploy

GET /sheet for Terramike derives the standing sheet above
under the deployed code. No mainnet claim, creation, or write
of any kind ran in this build; Mike's next claim is the
tap-through and should land as one settlement entry.

## House engineering controls — Milestone 1 package B (2026-12-27)

The BG-R08 fix-now five, built and proven the same day. Design
record: the book's strategy/HOUSE-CONTROLS-2026-12-27.md. All
issuance proofs ran on the testnet profile; mainnet received the
deploy, read verification, and a no-op suspension toggle only —
zero mainnet issuance, float unchanged across the whole build
(1,994,152 drops, sequence 109256115, read before and after).

Rollback first (post-F09 rules): the live modules were fetched
from the deployment and proven byte-identical to this repo's src
at HEAD 336a67d (worker.js 63,388 B sha256 3c77be0d…, xrpl.js
40945a02…, game.wasm 48,027 B a9a43633…), then saved read-only to
rollbacks/2026-12-27-pre-house-controls/ with SHA256SUMS.txt.

The store: D1 database bloodcart-house-store
(f9953daf-f947-4d03-b260-8d7926cf49ed), bound as HOUSE_STORE.
Tables: claims (fingerprint PK), counters, flags, meta. The store
epoch — the moment counters begin — is 2026-12-28T01:44:54.912Z.

Test player: Controlproof (Mage), rLPPRBjeUZALSxauG4PWEfF7jHw33nnXmF,
faucet-funded in the lab, created through the worker legacy door
under the new build: genesis tx
781E515FDA645FEC3014FBFC5F892693199547D24816F566E35B1435154B5400,
ledger 851374 (Ember; STR 7 / DEX 7 / VIT 8 / INT 16 / WIS 12 /
LUK 9). Claim payloads were computed locally with
tools/claimcheck.mjs from a recorded step log under that config.

1. **Duplicate prevention.** Claim A (seed 13466399; score 192,
   waves 2, reds 12; 20 XP) issued: settlement tx
   ED87FECD0B939167D925119689CA32C35ED432A782B2C4794CA605E0ABB0B555,
   ledger 851381. The identical body resubmitted: refused —
   "duplicate claim refused: this exact claim already stands
   issued", fingerprint
   6708a13856519698297e7bbe7f7d26975cccaaa8e773960c26da32d80706a583.
   The trail held exactly 2 entries (genesis + one settlement).
2. **Suspension, both directions.** set_suspension.py --network
   testnet --on: claim and create both refused HTTP 503 with the
   suspended state; /sheet read normally. --off: claim B (seed 42;
   score 30, waves 1, greens 6; 22 XP) issued, settlement tx
   EBEACD448861693F7F4DB3D2A280E1F9DA457EB5F0E43C9D98DE1B76A14DF4C8,
   ledger 851398.
3. **Durability across redeploy.** The Worker was redeployed
   mid-sequence; claim A resubmitted afterwards was still refused
   as the same duplicate (same fingerprint). Counters and
   fingerprints live in D1, not in the isolate.
4. **Accounting read-back.** read_accounting.py --network testnet:
   claims 2, creates 1, issued (global) 3; claims table 3 rows
   issued; trail entries on the UTC day at/after the store epoch
   3 — RECONCILE issued: store = 3, trail = 3 -> MATCH.
5. **Rotation rehearsal (ROTATION.md).** Precondition finding:
   no lab custody file existed for the outgoing testnet house —
   its seed stood only as the Worker secret (write-only), so the
   rehearsal took the procedure's settle-on-new-account leg.
   New house rJYNTD9rKXXVEkSDYgJCjz4FSfGugESgT5 stood up at the
   faucet (funding tx
   3859F1334B5C95E989C7A75249ADF62F71286358543484F1AB3F7ED5AFE13ECA,
   100 XRP), custody file written mode 600 BEFORE first use,
   secret set via set_house_seed.py (name + length only), door
   moved in code (old address to previousHouseAddresses),
   redeployed. Proofs: Doorprobe's sheet (issued by the old
   house) derived unchanged — 340 XP, level 3, 6 events; claim C
   (seed 777001; score 84, waves 1, greens 5; 20 XP) issued from
   the NEW house — settlement tx
   79C158CB0342E098179974800028AB7D8AB7107A359B8AE073DADBF07B0E04F7,
   ledger 851447, Account verified on-ledger as the new house;
   accounting reconciled again across both houses (store 4,
   trail 4, MATCH). The rehearsal settles on the new account:
   rotate-back is impossible (the old seed exists nowhere), and
   the old account's faucet funds are stranded — the exact loss
   shape the procedure's custody-first step now prevents.
   Mainnet keys were not touched.
6. **Mainnet verification.** Root endpoint carries the controls
   block (store named, suspended false/false). Terramike /sheet
   unchanged and correct (3168 XP, level 10, 57 events, stats
   identical). Suspension toggled ON: /create refused 503
   suspended; /sheet read fine; toggled OFF and confirmed OFF at
   the root endpoint. read_accounting.py --network mainnet:
   store 0, trail 0, MATCH. All pre-existing bindings intact
   (both house seeds, SESSION_SECRET, XAMAN_API_KEY,
   XAMAN_API_SECRET, NETWORK, REFUSAL_LOG) alongside HOUSE_STORE.

Preservation item: the saved-claim replay pair (and the duplicate
submission pair ahead of it) was extracted from the bloodcart-
refusals KV ring — exactly 3 records, all 2026-12-26, all the
mainnet Terramike address — into tests/fixtures/
saved-claim-replay-2026-12-26.json with tests/fixtures/README.md.
Digest-only, as held (the step logs themselves were never
stored). The debug remains PARKED under Mike's 2026-12-26
ruling; it was not run.

## Agent door (FORMAT v1.4) — testnet proof, 2026-12-27

Built under Mike's staged ruling of 2026-12-27 18:22 PT
(agent-readable sOS + testnet agent play now; mainnet when
the last two BG-R08 gate items close). Pre-deploy cross-check:
xrpl-py signatures on BOTH curves verified under the house
codec in Node (decode, template field set, signer derivation,
ed25519Verify, and the new secp256k1Verify) before the Worker
was deployed. Rollback saved first under post-F09 rules at
house-worker/rollbacks/2026-12-27-pre-agent-door/ (live
modules proven byte-identical to git HEAD 43e0a0a before the
save). Deploy: deploy.py --network mainnet --write (the live
NETWORK binding preserved; all prior bindings intact; root
endpoint carries the agent_door block; suspension false/false;
Terramike /sheet unchanged — 3168 XP, level 10, 57 events).

Fresh agent wallets (seeds in the lab only, mode 600):

- Ed25519: rpPiGJQB7p6etiNBiNXRc7BnS35VxGcE4k
- secp256k1: rarvgBZDh6A8HFDYPFYf9kq7MLSAQSeR12
- regular key (for the F4 leg): a third Ed25519 wallet
- stranger (non-authorized signer): a fourth Ed25519 wallet

1. **Ed25519 full loop.** Challenge → sign → verify: proven
   (signer master, curve ed25519, exists false). Create:
   **Vector, Knight, Bulwark** — genesis tx
   24F4777EA3E5E6240C2ADE9795463D4540B747F8003376DEAD0529E27FC6DF00,
   ledger 852309; roll STR 17 / DEX 6 / VIT 12 / INT 6 /
   WIS 6 / LUK 8; verification_basis "agent-signature";
   enrollment door "agent-v1.4" (read back on /sheet).
   Play: tools/agent_play.mjs, seed 777001, policy as stated
   in the script — 2,369 steps; result score 333, waves 2,
   docked 8, reds 9, whales 0. Claim: issued — one settlement
   entry, 36 XP, tx
   12E50C682B9A0953C9C9E2D167EBF54F6EF1EC7BFC930F38A8DE15940CB69282,
   ledger 852314; config_check via height [1]. Sheet after:
   36 XP, level 1, 2 events. Independent Python re-derivation
   from the public ledger (account_tx on the house, chain
   walk + FORMAT derivation): chain VALID; XP, level, stats,
   and events agree with /sheet on every field.
2. **Duplicate claim.** The identical claim body resubmitted:
   refused — "duplicate claim refused: this exact claim
   already stands issued". Package B's dedupe holds at this
   door unchanged.
3. **secp256k1 full loop.** Verify: proven (signer master,
   curve secp256k1). Create: **Parsec, Mage, Ember** —
   genesis tx
   09C10AFE801EA4B289A8A17FC264287B7D1AC0068DC00C4FFACE4802A3B01BF6,
   ledger 852325; roll STR 6 / DEX 8 / VIT 7 / INT 15 /
   WIS 11 / LUK 6. Harness claim (seed 555001): issued, one
   settlement entry, 34 XP, tx
   50004A244A278160DD5E6D9BB0233586841E7340E87A283A108A8419DB20B5CB,
   ledger 852328. Sheet after: 34 XP, level 1, 2 events.
4. **Regular key (F4).** SetRegularKey on the Ed25519 account
   naming the third wallet (tx
   5BDAB272237AA0007BA7823D937E3F53A9CFDC4585C83D94B2FD7446608CA08D,
   tesSUCCESS). Challenge signed by the regular key: proven,
   signer "regular". Regular key revoked (SetRegularKey to
   ACCOUNT_ZERO, tx
   1FDAB800C9839874470CEB1CA729C5E8D66F0AC0A16EA85FDBFCE777210CDE08):
   the same key's next proof refused — "the blob's signer is
   not an authorized signer for this account". The master
   key's proof still passes afterwards.
5. **Refusal battery.**
   - Replayed nonce: a blob that proved once, presented
     again — refused ("no outstanding challenge for this
     address"); the burn is the store delete.
   - Wrong template: Amount altered to "2" — refused
     ("challenge artifact field mismatch: Amount").
   - Non-authorized signer: the stranger wallet's key over
     the secp256k1 account's artifact — refused ("the blob's
     signer is not an authorized signer for this account").
   - Mainnet profile: POST /agent/challenge and
     POST /agent/verify with network "mainnet" — HTTP 403,
     enabled: false, reason naming FORMAT F8 and the two
     gate items. The door ships dark on mainnet, as specced.

Zero mainnet issuance in this build: every proof above is
testnet; the mainnet profile was touched only by the two
refusal probes and read-only sheet checks.

## First-agent credential (FORMAT v1.5) — build proof, 2026-12-27

Built under Mike's order of 2026-12-27 18:44 PT (a
single-instance commemorative; the general certificates
system stands parked, GAME-PLAN Lane 4). FORMAT v1.5
(sections G1-G6) adds the `credential` entry type, the
honors derivation, the published exclusion list (26 court /
lab addresses), and the per-network `first_agent_credential`
flag in the D1 store. Rollback saved first under post-F09
rules at house-worker/rollbacks/2026-12-27-pre-first-agent-
credential/ (live modules proven byte-identical to git HEAD
eab341b before the save; game.wasm a9a43633…, the current
core). Deploy: deploy.py --network mainnet --write (NETWORK
binding preserved). Post-deploy: root endpoint carries the
v1.5 format string and controls.first_agent_credential
{mainnet: unfired, testnet: unfired}; suspension false/false;
Terramike /sheet unchanged (3168 XP, level 10, 57 events,
honors []); mainnet /agent/challenge still refuses 403 (F8).

Rehearsal (b) — construction, derivation, rendering, all
local, from a synthetic trail built byte-exactly as the
worker builds it (genesis → settlement → credential, the
worker's own canonical/chainHash extracted from the patched
source; the credential's text taken from the patched code's
FIRST_AGENT_CREDENTIAL constant):

- Patched deriveSheet: honors surfaces the credential
  (title, line, issuer, scope {testnet, agent-v1.4}, proof,
  seq 2); XP 36 / level 1 / stats IDENTICAL to the pre-patch
  deriveSheet (git HEAD) on the same trail, and identical to
  the same trail without the credential (events 2 → 3).
- tools/recompute.py (patched): CHAIN valid; core lines
  identical with and without the credential; one HONOR line
  appended carrying the title, line, issuer, scope, proof.
- Armory core (patched): armoryTrailFlavor collects the
  honor explicitly; the standalone render creates the
  honors badge ONLY when honors exist (a credential-less
  character's DOM has no badge element); avatar SVG
  byte-identical old core vs new core in BOTH themes —
  light sha256 C6A703DB4D75780C… and dark 7DF1420D91D38B19…,
  the recorded Armory baselines exactly.

Rehearsal (a) — exclusion proven live: Vector (Ed25519 lab
wallet, ON the exclusion list) ran the full agent door
against the live house: challenge → verify (signer master)
→ harness play (seed 777002) → claim ISSUED, one settlement
entry, 46 XP, tx
00EAA0F3F80F94A70B3CB4D631EA59F40C58715935D0E24931A4FAC2741CF7B5,
ledger 852736. The claim response carried NO credential
field; Vector's sheet went 2 → 3 events (the settlement
only) with honors []. After the rehearsal, a direct
read-only D1 query and the house root both report the flag
UNFIRED on testnet and mainnet. The live first firing is
reserved for the first eligible outside agent.
