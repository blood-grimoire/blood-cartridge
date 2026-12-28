# BLOODCART/1 — The Ledger Cartridge Format

Version 1. Spike status. Testnet only.

A cartridge is a trail of transactions on an XRPL ledger.
The trail holds one character.
The character lives on the ledger.
Any loader that follows this format reads the same character.

## 1. Trail entries

A trail entry is a transaction.
The transaction carries one Memo.
The Memo has a MemoType.
The MemoType is the ASCII string `BLOODCART/1`.
XRPL stores memos as hex.
The MemoType hex is `424C4F4F44434152542F31`.
The MemoData is the encryption envelope, hex encoded.
Section 5 defines the envelope.

A loader scans one account's transaction history.
The loader keeps the transactions that carry a `BLOODCART/1` memo.
The loader orders the entries by ledger index, then by position in the ledger.
The loader decrypts each entry in that order.
The decrypted records form the character's event list.

## 2. Entry kinds

The format has two entry kinds.

A GAME-ISSUED entry is a Payment.
The sender is the game's account.
The destination is the player's account.
The amount is 1 drop.
A game-issued entry is the canon progression record.
The player cannot forge the game's signature.
Progression trust rests on game-issued entries.

A SELF-SAVE entry is an AccountSet.
The sender is the player's own account.
A self-save entry is a checkpoint.
The player holds the pen for a self-save.
A player can fork their own self-save history.
A loader must not grant progression from a self-save alone.
The spike's derivation counts every event's experience.
The spike is a proof of shape, not a production trust rule.
A production loader counts experience from game-issued entries only.

## 3. The event record

Decryption yields one event record.
A record is a JSON object.
The record has six keys.
The keys appear in this exact order: `v`, `seq`, `kind`, `type`, `data`, `prev`.
The JSON is compact.
The JSON has no whitespace.
The JSON encoding is UTF-8.
This byte shape is the canonical form.
Hashes and signatures in this format cover the canonical form.

The fields are:

- `v` is the number 1.
- `seq` is the record's position in the trail.
  The first record has `seq` 0.
  Each later record adds 1.
- `kind` is the string `game` or the string `self`.
- `type` is the event type.
  Section 4 lists the types.
- `data` is an object.
  The shape of `data` depends on the type.
  Section 4 states each shape.
  The keys of `data` appear in the order Section 4 lists them.
- `prev` is a 64-character lowercase hex string.
  `prev` is the SHA-256 hash of the previous record's canonical bytes.
  The first record's `prev` is 64 zero characters.

The chain verifies over plaintext.
A loader decrypts every record first.
The loader then checks each `prev` against the hash of the record before it.
A record whose `prev` does not match breaks the chain at that record's `seq`.
A trail with a broken chain does not load.
The loader reports the failing `seq`.

## 4. Event types

The spike defines six types.

### genesis

The `genesis` record creates the character.
It has `seq` 0.
Its `data` is `{"name": NAME, "class": CLASS}`.
NAME is the character's name.
CLASS is the character's class.
The spike defines one class: `Knight`.

### xp_gain

Its `data` is `{"xp": N}`.
N is a non-negative integer.
The event grants N experience points.

### level_grant

Its `data` is `{"xp": N}`.
The game grants N experience points as a level award.
The derivation treats `level_grant` experience like `xp_gain` experience.

### boss_kill

Its `data` is `{"xp": N, "boss": NAME}`.
The event grants N experience points.
The event also grants the stat bonus in Section 6.

### item_found

Its `data` is `{"xp": N, "item": NAME, "stat": STAT, "amount": M}`.
The event grants N experience points.
The event adds M to the stat STAT.
STAT is one of the six stat names in Section 6.

### checkpoint

Its `data` is `{}`.
A checkpoint grants nothing.
A checkpoint marks a self-save point in the trail.
In the spike, the checkpoint is the self-save entry.

## 5. The encryption envelope

The envelope protects the record's contents.
The trail's existence is public.
The trail's timing is public.
Only the contents are encrypted.

### The key

The key comes from a wallet signature.
The player signs one fixed message with their wallet key.
The message is the ASCII string `BLOODCART-KEY v1`.
The key is SHA-256 of the 64 raw signature bytes.
The key is 32 bytes.
The key suits AES-256.

The signature is a capability.
Any party that holds the signature derives the key.
Any party that holds the signature opens the cartridge.
A signature must never be printed.
A signature must never be committed to a repository.
A signature must never appear in a record or a report.

Ed25519 signatures are deterministic.
One key and one message yield one signature, every time.
The spike proves this for a locally held Ed25519 key.
The spike does not test Xaman.
The spike does not test secp256k1.
Section 9 lists both as open checks.

### The envelope bytes

Encryption is AES-256-GCM.
The nonce is 12 random bytes.
The nonce is fresh for every entry.
The envelope is: nonce (12 bytes), then ciphertext, then the GCM tag (16 bytes).
The MemoData is the uppercase hex of the envelope bytes.

The spike's envelope runs in the host.
The host uses WebCrypto in the browser and an AES-GCM library in the tooling.
The envelope does not use Blood crypto.
A Blood-native envelope is future work.

## 6. Derived stats

Stats are derived, never stored.
A loader computes the sheet from the event list.
Two loaders that follow this section compute the same sheet.

### Experience

Total XP is the sum of `data.xp` over every record that carries `xp`.
The types `xp_gain`, `level_grant`, `boss_kill`, and `item_found` carry `xp`.
The types `genesis` and `checkpoint` carry no `xp`.

### Level

Level thresholds use one formula.
The XP needed to reach level L is `50 * (L*(L+1)/2 - 1)`.
Level 2 needs 100 XP.
Level 3 needs 250 XP.
Level 4 needs 450 XP.
Level 5 needs 700 XP.
Level 10 needs 2700 XP.
A character's level is the highest L whose threshold the total XP meets.
A character with 0 XP is level 1.

### The six stats

The six stats are STR, DEX, VIT, INT, WIS, LUK.

The Knight base row is: STR 10, DEX 6, VIT 9, INT 4, WIS 5, LUK 5.

Each level above 1 adds the Knight per-level row.
The per-level row is: STR +2, DEX +1, VIT +2, INT +0, WIS +1, LUK +0.
The row applies (level - 1) times.

Each `boss_kill` adds STR +2 and VIT +1.

Each `item_found` adds its `amount` to its named stat.

No other event changes a stat.

### The character sheet

A loader renders one sheet.
The sheet holds: name, class, XP, level, the six stats, and the event count.
The sheet also holds the event log in `seq` order.
The sheet holds the chain verdict.
A broken chain yields no sheet.

## 7. The reference core

The repository carries a Blood package named `blood-cartridge`.
The package holds the reference derivation.
The core takes the decrypted records as text, one canonical record per line.
The core verifies the chain.
The core derives the sheet.
The core prints the sheet as text lines.
The core compiles to WebAssembly with zero host imports.
A loader runs the core and renders its output.
A loader does not re-derive stats in host code.

## 8. What the spike proves

The spike proves the format end to end on XRPL testnet.
The spike uses two throwaway accounts.
The spike uses a locally held Ed25519 key.
The spike proves signature determinism for that key.
The spike proves a real trail on a real ledger.
The spike proves the Blood core and an independent recomputation agree.
The spike proves a loader window renders the character from the ledger.

## 9. Open items

- Xaman sign-to-derive is untested.
  The pattern needs a Xaman signature over the fixed message.
  The check is: two Xaman signatures, one derived key, one opened cartridge.
- secp256k1 sign-to-derive is unproven.
- A player can fork their own self-save history.
  This limit is inherent to self-saves.
- Trail metadata is public.
  The ledger shows the entries, the accounts, and the times.
- The envelope is host cryptography in the spike.
  A Blood-native envelope is future work.
- The format is testnet only.
  No mainnet cartridge exists.
  No mainnet cartridge is authorized.

---

# Amendment — Version 1.1

This amendment is appended.
The text above stands unrewritten.
Where this amendment and the text above disagree, this amendment governs.
Aldric's version 1 trail derives under this amendment exactly as it
derived under version 1.
The backward-read proof is part of this amendment's evidence.

## A1. Genesis, version 1.1

A version 1.1 `genesis` record carries the character's rolled base stats
and starting ability.
Its `data` is
`{"name": NAME, "class": CLASS, "stats": STATS, "ability": ABILITY}`.
The keys of `data` appear in that order.
STATS is an object with six keys in this order:
`STR`, `DEX`, `VIT`, `INT`, `WIS`, `LUK`.
Each value is an integer.
The house rolled each value inside the published range for the class.
Section A2 publishes the ranges.
ABILITY is the class's starting ability name from Section A2.

A genesis without `stats` is a version 1 genesis.
It derives by the version 1 rules.
The version 1 rules are the class base row of Section 6 and the class
per-level row.
Only the Knight has a version 1 base row.
A statless genesis of another class derives with the Knight rows.
The version 1 core did this for every class.
Version 1.1 keeps that fallback.

## A2. Classes, rolls, and per-level rows

The format defines four classes.
The house rolls each stat at issuance.
A roll is an integer from the low end to the high end of the band,
both ends included.

| Class  | STR    | DEX    | VIT    | INT    | WIS    | LUK    | Ability    |
|--------|--------|--------|--------|--------|--------|--------|------------|
| Knight | 12–17  | 5–9    | 11–16  | 3–6    | 5–9    | 4–8    | Bulwark    |
| Rogue  | 8–13   | 13–18  | 7–11   | 5–9    | 6–10   | 10–15  | Shadowstep |
| Mage   | 4–7    | 7–11   | 6–10   | 13–18  | 10–14  | 5–9    | Ember      |
| Cleric | 7–11   | 5–9    | 9–13   | 8–12   | 12–17  | 6–10   | Mend       |

Each level above 1 adds the class per-level row.
The row applies (level − 1) times.

| Class  | STR | DEX | VIT | INT | WIS | LUK |
|--------|-----|-----|-----|-----|-----|-----|
| Knight | +2  | +1  | +2  | +0  | +1  | +0  |
| Rogue  | +1  | +2  | +1  | +0  | +1  | +1  |
| Mage   | +0  | +1  | +1  | +2  | +2  | +0  |
| Cleric | +1  | +1  | +1  | +1  | +2  | +0  |

The derivation is: sheet stat = base + per-level × (level − 1)
+ boss and item modifiers from Section 6.
The base is the genesis roll for a version 1.1 genesis.
The base is the class base row for a version 1 genesis.
Experience and level follow Section 6 unchanged.

The roll is house-rolled.
The house generates each value with a cryptographic random source at
issuance.
The values stand inside the encrypted genesis entry.
A loader verifies each rolled value inside its published band.
A roll outside its band breaks the sheet's claim, and a loader must
refuse the character.
The fairness of the house's random source is not verifiable in
version 1.1.
A commit-reveal roll is named as future hardening.
It is not built here.

When the genesis carries an ability, the core prints one more line,
`ABILITY <name>`, after the `CLASS` line.
When it does not, the core output is the version 1 output, byte for byte.

## A3. The session sheet

A loader that opens a cartridge holds a session sheet.
The session sheet holds: the wallet address, name, class, XP, level,
the six stats, the ability, and the event count.
The ability is the genesis ability.
A version 1 genesis names no ability.
For a version 1 character the session ability is the class's starting
ability from Section A2.
The session sheet lives in page memory only.
Closing or locking the loader clears the session sheet.
The sheet is never persisted unencrypted.
The signature is never retained after key derivation.

## A4. The STAT→GAME mapping (Major Blood)

This section binds the game Bloodhook Defense.
The table is the law for the game and for any verifier.
The mapping applies only when a session sheet exists.
With no session sheet, the game runs exactly as before this amendment.
The character modifies the run.
The game does not change for the characterless.

| Source | Game effect |
|--------|-------------|
| VIT | Hull points: full hull = 80 + 2 × VIT |
| STR | Shot damage: 0.6 + 0.04 × STR, plus +1 per shop damage level |
| DEX | Fire rate × (0.85 + 0.025 × DEX), on top of the shop rate |
| DEX | Keyboard sight speed × (0.85 + 0.025 × DEX) |
| LUK | Critical chance: (2 + LUK) percent per shot hit, double damage |
| LUK | Pay bonus: a docked green pays amount + floor(amount × LUK / 100) extra |
| INT | Ability power: Ember burn, Bulwark charges, Mend rate |
| WIS | Ability cooldown: Bulwark re-arm, Shadowstep dash |

The abilities in game terms:

- Bulwark (Knight). The shield holds charges.
  Max charges = 1 + floor(INT / 12).
  The shield starts full at run start.
  A red or whale dock with charges above 0 consumes one charge and
  deals no damage.
  A shielded dock does not count as a leak.
  One charge re-arms every max(45 − WIS, 20) seconds of play.
- Shadowstep (Rogue). A dash verb moves the sight to the opposite lane:
  aim x becomes 70 from the left half, 30 from the right half.
  Dash cooldown = max(10 − WIS / 2, 4) seconds.
- Ember (Mage). A shot hit ignites the hook for 3 seconds.
  Burn damage = 0.2 + 0.05 × INT per second.
  A burn kill resolves like a shot kill.
- Mend (Cleric). During play, hull regenerates
  0.15 + 0.04 × INT per second, up to full hull.
  Mend and Ember are continuous and have no cooldown.
  WIS governs the two cooldowns above.

## A5. Runs, claims, and rewards

A run is a seed, a character config or none, and an ordered input log.
The input log entries are:
`["s", dt, aim_x, aim_y, firing]` for one core step,
`["n"]` for the next verb,
`["b", which]` for a shop buy,
`["d"]` for a dash.
`dt` is the exact step seconds handed to the core.

A claim is one JSON object:
`{"v":1,"kind":"majorblood-claim","player":ADDRESS,"seed":N,
"config":CONFIG or null,"steps":[...],"result":RESULT}`.
CONFIG is `{"class":CLASS,"ability":ABILITY,"level":N,
"STR":n,"DEX":n,"VIT":n,"INT":n,"WIS":n,"LUK":n}`.
RESULT is `{"score":N,"waves_cleared":N,"greens_docked":N,
"reds_killed":N,"whales_killed":N}`.
`waves_cleared` counts waves ended, that is, entries into the shop.

The house re-simulates the run with the deterministic core.
The house uses the config it derives from the player's own trail.
The claim's config is a cross-check, never the source.
The five result fields must match the re-simulation exactly.
A mismatch is a refusal.
The house records the refusal and issues nothing.

Rewards land as game-issued entries, chained in order:
one `xp_gain` entry with xp = 10 × waves_cleared + 2 × greens_docked,
then one `boss_kill` entry per whale killed, each
`{"xp": 25, "boss": "The Whale"}`.
A run that earns zero total issues no entries.

## A6. Creation

A player starts a character in the loader.
The player gives a name, a class, a wallet address, and the signature
over the fixed message of Section 5.
The loader builds a creation request:
`{"v":1,"kind":"bloodcart-create","name":NAME,"class":CLASS,
"player":ADDRESS,"signature":HEX}`.
The request travels to the house out of band.
The house rolls the stats, builds the genesis, encrypts it under the
key the signature derives, and issues it as a game-issued Payment to
the player's address.
The character exists from that ledger moment.
In this build the house is a runner script on the court's bench.
The production house is the Bloodlock judge service.
The runner is its stand-in, and the record says so.
A networked house endpoint is future work.

---

# Amendment — Version 1.2

This amendment is appended.
The text above stands unrewritten, including the version 1.1 amendment.
Where this amendment and the earlier text disagree, this amendment
governs.
Aldric's, Sable's, and Mira's trails derive under this amendment
exactly as they derived before it.
This amendment changes how the key is derived.
It changes nothing about the trail, the envelope, or the sheet.

## B1. Two derivations, both named

The format now names two key derivations.

The first is the MESSAGE derivation.
Its name is `bloodcart-key/message-v1`.
The player signs the fixed message of Section 5, the ASCII string
`BLOODCART-KEY v1`.
The key is SHA-256 of the 64 raw signature bytes.
Section 5 states this derivation.
Aldric, Sable, and Mira derive under it.
It stands as the legacy lab scheme.
Lab characters keep opening under it.

The second is the CEREMONY derivation.
Its name is `bloodcart-key/ceremony-v1`.
The player signs one fixed template transaction, sign-only, and the
key is SHA-256 of the transaction signature bytes.
Section B2 states the template.
Section B3 states the ceremony.
New characters derive under the ceremony derivation.
The ceremony derivation is the production scheme.
It works on any XRPL network, testnet or mainnet, because it never
depends on a network at all: the template transaction is never
submitted, so no ledger ever sees it, and no network reset can take
the character's key away.
The character binds to the player's real wallet.
The wallet is the key.
There is nothing to save and nothing to lose.

## B2. The ceremony template

The template is a transaction that is never submitted.
It exists only to be signed.
Every field is fixed.
The fields are:

- `TransactionType`: `Payment`
- `Account`: the player's own address
- `Destination`: the house account address of the active network
- `Amount`: `"1"` (1 drop)
- `Fee`: `"10"` (10 drops)
- `Sequence`: `0`
- `Flags`: `2147483648` (`tfFullyCanonicalSig`)
- `SigningPubKey`: empty at construction
- `Memos`: exactly one Memo, with
  `MemoType` = the hex of the ASCII string `BLOODCART-KEY`, and
  `MemoData` = the hex of the ASCII string `v1`

No other field is present.
Because every field is fixed, including the explicit `Sequence` of 0,
the unsigned blob for a given player and house is one fixed byte
string, on every network, forever.
A loader constructs the template for the player's address.
The player signs it in their wallet, sign-only.
The transaction is NEVER submitted.
Submitting it is neither needed nor wanted; the signature is the
whole product of the ceremony.

## B3. The ceremony

The ceremony is a procedure, not a possession.
It runs in four steps.

1. The loader builds the template of Section B2 for the player's
   address and shows the unsigned blob.
2. The player signs the blob in their own wallet, sign-only, and
   hands the signed blob back to the loader.
3. The loader decodes the signed blob and verifies every field
   against the template for that account: transaction type,
   destination, amount, fee, sequence, flags, memo, and account.
   The loader also checks that the signing key belongs to the
   entered address.
   A blob with any field altered from the template is refused, with
   a plain reason.
   A blob signed by a different key than the entered address is
   refused.
4. The loader extracts the `TxnSignature`, derives the key as
   SHA-256 of the `TxnSignature` bytes, and discards the blob and
   the signature.
   The signature is not retained after key derivation.
   The session discipline of Section A3 applies unchanged: the
   derived key and the session sheet live in page memory only, and
   locking or closing the loader clears them.

Ed25519 signatures are deterministic by construction.
The same wallet signing the same template yields the identical
signature, hence the identical derived key, on demand, forever.
Re-running the ceremony with the same wallet reproduces the key.
That is how a player returns: not by presenting something they
saved, but by signing again.
Nothing is stored between runs.
There is nothing to lose.

For secp256k1 wallets the same template and the same derivation
apply.
Determinism for secp256k1 rests on the signing wallet producing
deterministic signatures (RFC 6979), as XRPL signing libraries do.
The lab proof for secp256k1 stands or falls on its own evidence;
until it is run, secp256k1 ceremony determinism is claimed as
designed, not as proven.

## B4. Creation under the ceremony

A creation under the ceremony derivation follows Section A6 with
one change.
The player runs the ceremony of Section B3 first.
The creation request carries the ceremony-derived key instead of a
message signature:

`{"v":1,"kind":"bloodcart-create","name":NAME,"class":CLASS,
"player":ADDRESS,"derivation":"ceremony-tx-v1","ceremony_key":HEX}`

`ceremony_key` is the lowercase hex of the 32-byte derived key.
The house rolls the stats, builds the genesis, encrypts it under
that key, and issues it as a game-issued Payment to the player's
address, exactly as Section A6 states.
The house holds the ceremony key under the same discipline the lab
already keeps for message signatures: mode-600 lab files only,
never printed, never committed.

A house endpoint may instead accept the signed ceremony blob
itself, decode and verify it against the template exactly as
Section B3 step 3 states, extract the `TxnSignature`, and derive
the key itself.
Both shapes carry the same key.
The request shape above is the one the bench runner takes.

A creation request that carries a `signature` and no `derivation`
is a message-derivation creation under Section A6, unchanged.
The two derivations' characters coexist.
A loader opens a message-derivation character by the legacy
paste-signature path, and a ceremony character by re-running the
ceremony.
The loader labels the legacy path as the lab path.

## B5. What this amendment does not change

The trail format of Sections 1 to 4 is unchanged.
The envelope of Section 5 is unchanged; only the key's source
gains a second derivation.
The derivation of the sheet in Section 6 and Sections A1 and A2
is unchanged.
The session sheet of Section A3 is unchanged.
The claim loop of Section A5 is unchanged.
The open items of Section 9 stand, narrowed by one: the ceremony
removes the dependence on a message-signing surface, because every
XRPL wallet can sign a transaction.
Xaman transaction sign-to-derive under the ceremony is still
untested in the lab; the check is the same shape as Section 9's:
two signatures, one derived key, one opened cartridge.

---

# Amendment — Version 1.3

This amendment is appended.
The text above stands unrewritten, including versions 1.1 and 1.2.
Where this amendment and the earlier text disagree, this amendment
governs.
Aldric's, Sable's, Mira's, and Primus's trails derive under this
amendment exactly as they derived before it.
This amendment changes how a real-wallet player enrolls.
It changes nothing about the trail, the chain, or the sheet.

## C1. Why this door exists

The ceremony derivation of version 1.2 was tested against Xaman
after version 1.2 was written.
The test record stands in the Grimoire book
(strategy/XAMAN-CEREMONY-TEST-2026-12-26.md, with addenda).
The ceremony's cryptography held: Xaman signs the pinned template
deterministically, attested by Xaman's own console error log.
The unlock leg failed on a platform rule: one signed transaction
resolves one sign request (Xaman error 813).
A re-ceremony's signed blob can never be attached to a second
payload, so a loader can never fetch it.
Separately, Zora's verdict (BC-K2) named that the version 1.2
creation path hands the derived key to the house.
A key the house holds is a capability the house holds.

Mike's ruling of 2026-12-26 answers both.
Real-wallet enrollment moves to the front door of this amendment:
prove it is your wallet, and you are in.
The player holds no key, saves no key, and loses no key.
There is no key.

## C2. The front door: claim, proof, match

Enrollment runs in three steps.

1. The claim. The player gives the loader a wallet address.
   The address is a claim, not a proof.
2. The proof. The house creates one Xaman SignIn payload for the
   claim: `txjson` is exactly `{"TransactionType": "SignIn"}`,
   `options` is `submit: false` and `expire: 5`.
   This is the shape eLudu5's wallet link proved in production.
   The player approves the sign-in in Xaman.
   A SignIn is not a transaction.
   Nothing is submitted, nothing is spent.
3. The match. The house reads the payload back.
   The proof completes only when the payload stands resolved and
   signed AND its returned account equals the claimed address,
   character for character.
   A proof of a different account is a refusal.
   A pending, cancelled, or expired payload is not a proof.

The door test of 2026-12-26 stands as this section's evidence:
a SignIn in this shape resolved signed in 78 seconds, first
attempt, in the production Xaman application.

## C3. Plaintext entries under this door

A trail written under this amendment carries its records in the
open.
The MemoData of a `BLOODCART/1` entry is the uppercase hex of the
record's canonical bytes themselves (Section 3).
There is no envelope and no key.
The chain of Section 3 verifies over the plaintext exactly as
before: each `prev` is the SHA-256 of the previous record's
canonical bytes.
Any reader can verify the chain and derive the sheet.
Reading a character under this door needs no credential.

Why no encryption leg: the trail's existence, timing, and
accounts were always public (Section 9).
Versions 1 to 1.2 encrypted the contents only because a key
existed as a by-product of the credential.
A character record holds game facts — a name, a class, rolled
stats, experience.
None of it is a secret.
What the door gates is control, not confidentiality: creating a
character and claiming rewards require the proof of Section C2,
and progression still lands only as game-issued entries
(Section 2).
The house holds no player key under this door, because no player
key exists.
BC-K2 does not arise.

## C4. The enrollment record

The genesis transaction of a character enrolled under this
amendment carries a second memo.
Its MemoType is the ASCII string `BLOODCART-ENROLL/1`.
Its MemoData is the uppercase hex of a UTF-8 JSON object.
The object is compact, and its keys appear in this order:
`v`, `kind`, `door`, `player`, `name`, `class`, `signin_uuid`,
`signin_txid`, `house`, `network`.
The values are:

- `v` is the number 1.
- `kind` is the string `bloodcart-enrollment`.
- `door` is the string `signin-v1.3`.
- `player` is the enrolled address.
- `name` and `class` are the character's name and class, as
  rolled at Section C6.
- `signin_uuid` is the UUID of the SignIn payload whose proof
  enrolled this address.
- `signin_txid` is the transaction ID Xaman returned for that
  SignIn: the proof reference.
- `house` is the issuing house account.
- `network` is `mainnet` or `testnet`.

The genesis record itself keeps the version 1.1 shape of
Section A1 exactly: `{"name", "class", "stats", "ability"}`.
The reference core derives a version 1.3 character exactly as it
derives a version 1.1 character.
The enrollment memo is evidence, not derivation input.
A loader verifies each rolled value inside its published band,
exactly as Section A2 states.

## C5. Sessions

A completed proof establishes a house session.
The session is a house-issued token.
The token binds one address and one network, and carries an
expiry two hours after issue.
The house signs the token with a house-held secret (HMAC).
The token is a bearer credential for the session's address
only.
Creation under Section C6 requires a live session.
A claim under Section C7 requires a live session whose address
equals the claim's player.
Reading requires no session.
Locking or closing the loader discards the session.
A later visit proves the wallet again and takes a fresh
session.
Nothing about the session is written to the ledger.

## C6. Creation under this door

A creation request under this door is:
`{"v":1,"kind":"bloodcart-create","door":"signin-v1.3",
"session":TOKEN,"name":NAME,"class":CLASS}`.
The house verifies the session, takes the address from the
session, and rolls the stats inside the published bands of
Section A2 with a cryptographic random source, exactly as
before.
The house issues the genesis as one game-issued Payment to the
player's address, carrying the plaintext genesis record of
Section C3 and the enrollment memo of Section C4.
The character exists from that ledger moment.

One live character per address.
An address that already carries any `BLOODCART/1` trail, under
any version of this format, is refused a second genesis.
The creation cap of the house rules stands: one creation per
address per day.

## C7. Claims under this door

Section A5 stands, with one change: the credential is the
session of Section C5.
The house derives the sheet from the player's own plaintext
trail — no key is needed, because the trail is open — and
cross-checks the claim's config against it, never the reverse.
The house re-simulates the run.
The five result fields must match exactly.
Rewards land as game-issued plaintext entries, chained in
order: one `xp_gain`, then one `boss_kill` per whale, exactly
as Section A5 states.
The claim cap stands: ten verified claims per address per day.

## C8. Coexistence

Characters enrolled under earlier versions remain readable
under their versions.
Aldric, Sable, and Mira (testnet) derive under
`bloodcart-key/message-v1`.
Primus (mainnet) derives under `bloodcart-key/ceremony-v1`.
Their trails are encrypted and open by their own paths.
This amendment governs real-wallet enrollment from its
adoption.
The ceremony and message derivations are not extended to new
real-wallet characters.
A loader that meets a plaintext trail reads it with no
credential.
A loader that meets an encrypted trail uses the earlier paths
and labels them as what they are: the lab paths.

# Amendment — A5 step vocabulary: the retire entry (2026-12-26)

This amendment is appended.
The text above stands unrewritten, including Section A5.
Where this amendment and the earlier text disagree, this
amendment governs.

Section A5's input log gains one entry kind:
`"r"` for a retire.
A retire is the player ending the run on purpose, from play
or from the shop.
The core moves the run to its over phase at that exact point
in the log; the tallies stand as they are, no randomness is
consumed, and no tally moves.
A claim whose log ends in a retire is an ordinary claim:
the house re-simulates the log, the retire included, and
the five result fields must match exactly, as A5 states.
A log that never carries a retire replays exactly as it did
before this amendment — the retire verb is never invoked on
such a log, and the characterless and character paths are
byte-identical to the pre-amendment core, proven over
54,184 scripted operations at the amendment's build.

# Amendment — Claim config heights: prefix verification (2026-12-26)

This amendment is appended.
The text above stands unrewritten, including Sections A5,
C5, and C7.
Where this amendment and the earlier text disagree, this
amendment governs.

## D1. The defect this amendment answers

A claim's config is derived from the player's trail at the
height the trail had when the sheet was read.
Reward entries land one by one — the `xp_gain` first, its
`boss_kill` entries after — so a sheet read while a previous
claim's entries were still landing is the sheet of a PREFIX
of the trail.
Section C7's cross-check compared the claimed config against
the derivation of the trail as it stood at claim time.
That target moves while entries land, and the gate refused
an honest run before any replay ran:
on 2026-12-26 a mainnet claim ran under the sheet of a
46-event prefix (STR 93, VIT 56 — one `boss_kill` short) and
was refused against the 47-event derivation (STR 95,
VIT 57), the gate naming STR, the first differing stat.
The run was honest; the sheet was a legitimate derivation
of a real prefix; only the comparison was wrong.
Sim drift was ruled out by the diagnosis: the house replay
drives the same core the client runs, and same-config
replays are bit-identical.

## D2. The height field

A claim MAY carry `height`: the number of entries in the
trail the claim's config was derived from — the `events`
count of the session sheet the game applied (Section A3).
The game stamps it from the sheet it applied to the run.
The loader stamps it onto a pasted claim that lacks one,
from the sheet it holds open for that address; a stamp the
game already made is never overwritten.
A claim without `height` is a legacy claim under D3.
The field is a claim field, not a record field: it never
appears on the trail.

## D3. Prefix verification at the house

The config gate now verifies the claimed config against a
prefix of the player's own trail, in this order, after the
credential (session or ceremony) has verified and before
any replay:

- Stamped: the house derives the sheet from the first
  `height` entries of the trail.
  If that derivation's config equals the claimed config,
  the claim proceeds and the replay runs under the claimed
  config.
- Unstamped, or stamped but not matching at its height:
  the house derives the sheet at every prefix height.
  The claim proceeds — under the claimed config — if and
  only if the claimed config is the derivation of at least
  one prefix.
  Every matching prefix derives that same config by
  construction, so the verified config is unique; the
  matched heights are reported in the verdict
  (`config_check`) and in the refusal record of D4.
- A config that is the derivation of NO prefix of the
  player's trail is refused, exactly as before this
  amendment.
  The refusal names the first stat, in the sheet's config
  order, at which the claimed config differs from the
  full-trail derivation, and reports the derived configs
  it was checked against.

Section C7's sentence — the house "cross-checks the claim's
config against it, never the reverse" — is read through
this amendment: the cross-check is against the trail at the
height the claim declares (or the unique prefix it matches),
not only against the trail as it stands at claim time.
Nothing else in C7 changes: the house still re-simulates
the run, the five result fields must still match exactly,
and rewards still land as A5 states.

## D4. Refusal records

Every claim refusal at the config gate or at the replay
stage is recorded durably at the house (a KV ring, capped
per network; the success path's logging is unchanged).
A record carries: the timestamp, the player, the network,
the door, the stage and the reason, the claimed config and
the claimed height (or its absence), the derived configs
the claim was checked against, the claimed result, the
replayed result when a replay ran, and the step count with
a SHA-256 of the steps payload.
A record never carries the steps themselves — a long run's
claim runs to roughly a million characters — and never a
session, a signature, or a key.
Before this amendment a refusal left no trace at the house,
and the refusal this amendment answers had to be diagnosed
from arithmetic alone.
The log is read with `house-worker/read_refusals.py`; it has
no public endpoint.

# Amendment — Claim settlement entries (2026-12-26)

This amendment is appended.
The text above stands unrewritten, including Sections A5,
C7, and the D amendment.
Where this amendment and the earlier text disagree, this
amendment governs.
Every trail written before this amendment derives under it
exactly as it derived before it.

## E1. Why one entry per claim

Section A5's reward shape wrote one `xp_gain` entry and then
one `boss_kill` entry per whale killed.
A claim with K kills wrote 1 + K transactions, at 101 drops
of house cost each (1 drop carried, 100 drops of fee).
The entries landed one by one, minutes apart on a long
claim.
That landing window is the terrain the D amendment's defect
grew in: sheets read mid-landing, a wallet entry per kill in
the player's own history, and a sheet rebuild that scans
every kill forever.
The verification never needed the per-kill entries.
The house re-simulates the whole run before it writes
anything (Section A5); what the trail needs from a claim is
the verified totals.
From this amendment, a claim writes those totals once.

## E2. The settlement record

A claim's reward is one record.
Its `kind` is `game`.
Its `type` is `settlement`.
Its `data` has seven keys, in this order:
`waves_cleared`, `greens_docked`, `boss_kills`, `boss`,
`score`, `reds_killed`, `xp`.

- `waves_cleared`, `greens_docked`, and `reds_killed` are
  the run's result fields of Section A5, as verified by the
  re-simulation.
- `boss_kills` is the count of whales the verified run
  killed (A5's `whales_killed`).
- `boss` is the name of the boss the count counts.
  Today the game names one boss: `The Whale`.
- `score` is the run's verified score.
- `xp` is the claim's total experience:
  10 × `waves_cleared` + 2 × `greens_docked`
  + 25 × `boss_kills`.
  The reward table of Section A5 is unchanged; the total is
  carried so any reader can cross-check it against the
  components it also carries.

The chain rules of Section 3 are unchanged.
A settlement record is one link, with one `prev`.

## E3. Issuance

On an accepted claim whose total experience is above zero,
the house issues exactly one settlement entry.
A claim that earns zero total issues no entries, exactly as
Section A5 stated for the old shape.
This section supersedes the reward-issuance sentences of
Sections A5 and C7 ("one `xp_gain`, then one `boss_kill`
per whale") from this amendment's adoption.
Entries already written under the old shape stand as
written; no trail is rewritten.
Genesis and every other entry type keep their shapes.

## E4. Derivation over mixed trails

A settlement record contributes its `xp` to the total
experience, as every experience-carrying record does
(Section 6).
It also contributes `boss_kills` times the `boss_kill`
stat bonus of Section 6: STR +2 and VIT +1 per kill.
That is exactly what the equivalent `xp_gain` and
`boss_kill` sequence contributed, so a trail that mixes
legacy per-event entries and settlement entries derives
identically to its fully expanded equivalent, on every
surface that derives by this format.
`EVENTS` counts records, as it always has: a settled claim
adds one to the count, and the heights of the D amendment
are record counts, unchanged in meaning.

## E5. What does not change

Claim verification is untouched: the re-simulation, the
five-field match, the config gate and prefix verification
of the D amendment, and the session rules of Sections C5
and C7 all stand as they were.
The caps stand as they were.
The claim cap counts claims, as it always has.
The global issuance cap counts entries, as it always has;
from this amendment it advances by one per settled claim
instead of 1 + K.
The cost of a settled claim to the house is 101 drops,
whatever the kill count.

# Amendment — Version 1.4: the agent door (2026-12-27)

This amendment is appended.
The text above stands unrewritten, including versions 1.1,
1.2, and 1.3 and the A5-retire, D, and E amendments.
Where this amendment and the earlier text disagree, this
amendment governs.
Every trail written before this amendment derives under it
exactly as it derived before it.
This amendment changes how an agent enrolls.
It changes nothing about the trail, the chain, or the sheet.

The design record stands in the Grimoire book
(strategy/AGENT-DOOR-DESIGN-2026-12-26.md).
Mike's staged ruling of 2026-12-27 (18:22 PT) builds it in
stages: the agent door opens on the testnet profile now;
mainnet activation waits on the two remaining BG-R08 gate
items — policy-version binding, and resolution of the
preserved replay fixture — and on Mike's activation ruling.
Until then the mainnet profile refuses the agent endpoints
(Section F8).

## F1. Why this door exists

The front door of version 1.3 proves wallet control through
a Xaman SignIn: a claim, a proof, a match.
An agent has no phone and no Xaman.
An agent needs no intermediary to prove control: it holds
its own key in its own stack, and it can sign.
So this door replaces the SignIn proof with a signature
proof, and keeps everything else.
Same house. Same ledger trail. Same caps.
A character an agent makes is indistinguishable on the
ledger from a human's, except that its enrollment names
the door it entered by (Section F6).

## F2. The protocol

Four steps. Two HTTP calls, one local sign, one HTTP call
back.

1. CLAIM + CHALLENGE.
   The agent states the address it will prove:
   `POST /agent/challenge {"address": ADDRESS, "network":
   "testnet"}`.
   The house issues a single-use nonce bound to that
   address on that network, with a five-minute expiry —
   the human door's SignIn window.
   One challenge stands per address per network at a time;
   asking again replaces it.
   Challenge issuance is rate-limited per address, on the
   human door's terms (ten starts per address per hour).
   The challenge stands in the house's durable store, not
   in isolate memory: a verify on any isolate sees it, and
   its burn is a store delete, not a memory edit.
2. SIGN.
   The agent signs the fixed challenge artifact of
   Section F3 with the wallet key for the claimed address,
   locally, in its own stack.
   The artifact is never submitted to any ledger.
3. PRESENT + VERIFY.
   The agent presents the signed blob:
   `POST /agent/verify {"address": ADDRESS, "blob": HEX,
   "network": "testnet"}`.
   The house decodes the blob and checks, in full:
   - every template field matches Section F3 exactly —
     no field added, none altered, none omitted;
   - the memo nonce matches an outstanding, unexpired
     challenge issued for that address on that network;
   - the signature is valid for an authorized signer of
     the claimed account (Section F4).
   On a full pass the nonce is BURNED — consumed whether
   or not anything further happens in the session.
   A failed check burns nothing, but the challenge still
   dies at its expiry.
4. SESSION.
   On success the house issues the same session token the
   human door issues (Section C5), carrying this door's
   name.
   From there `/create` and `/claim` work identically:
   one character per address, the same caps, the same
   durable controls, the same replay verification, the
   same event format.

## F3. The challenge artifact, frozen

A sign-only XRPL Payment template, never submitted.
The field set is exactly this — no field added, none
omitted:

- `TransactionType`: `Payment`.
- `Account`: the claimed address.
- `Destination`: the house account of the active network.
- `Amount`: `"1"` (one drop).
- `Fee`: `"10"` (ten drops).
- `Sequence`: `0`.
- `Flags`: `2147483648` (tfFullyCanonicalSig).
- `SigningPubKey`: the signer's public key, filled by
  signing.
- `TxnSignature`: filled by signing.
- `Memos`: exactly one memo, whose `Memo` object carries
  exactly two fields:
  - `MemoType`: the uppercase hex of the ASCII string
    `BLOODCART-AGENT`.
  - `MemoData`: the uppercase hex of the ASCII string
    `v1:` followed by the nonce.

The nonce is 16 bytes of cryptographic randomness,
written as 32 lowercase hexadecimal characters.
The `v1:` prefix is the artifact's version inside its
own domain: a future artifact revision changes the
prefix and the memo type together, never one alone.

Why a signed transaction, not a raw signed message: the
canonical verifiable artifact in XRPL tooling is the
signed transaction. Its serialization is canonical, its
signature covers every field, and the cartridge lab has
proven verifiers for exactly this form.
Domain separation: the challenge memo domain
(`BLOODCART-AGENT`) differs from the ceremony memo domain
(`BLOODCART-KEY`).
No artifact is valid at both doors.

## F4. Authorized signers, both curves

The signature check accepts a signature made by the
claimed account's master key or by the regular key
currently set on the account.
Account ≠ signer is normal, not an error.
The house resolves the signer set from the ledger: the
account's recorded master public key (or the blob's own
`SigningPubKey` when it derives to the claimed address,
which only the master key can do), and the account's
`RegularKey` address when one is set.
A disabled master key's signature is refused; a live
regular key on such an account passes.
A revoked regular key fails, because the ledger no
longer names it.
Both signature curves verify at this door: Ed25519 and
secp256k1.
The curve is read from the signer's public key, never
from the request.
(The house codec carried Ed25519 only before this
amendment; secp256k1 verification was added for this
door and cross-checked against xrpl-py signatures on
both curves before the door opened.)

## F5. Sessions under this door

Section C5 stands, with one addition: the session
carries the door it was proved through, and house logs
and responses name it.
The session lifetime is the human door's — two hours,
no renewal shape of its own.
An agent that outlives its session proves control again
and takes a fresh one.
Nothing about the session is written to the ledger.

## F6. The enrollment record under this door

The genesis transaction of a character enrolled under
this amendment carries the second memo of Section C4,
with these differences.
The object is compact, and its keys appear in this order:
`v`, `kind`, `door`, `player`, `name`, `class`, `house`,
`network`.
The values are as Section C4 states, except:

- `door` is the string `agent-v1.4`.
- There are no `signin_uuid` or `signin_txid` fields:
  no SignIn exists at this door.
  The proof reference at this door is the burned nonce,
  which the house's own logs record against the session;
  the enrollment does not carry it.

The door field is public and factual: it names how the
character entered, as a fact of the trail, not a stigma.
The genesis record itself keeps the version 1.1 shape
of Section A1 exactly.

## F7. Creation, claims, and wallets under this door

Creation (Section C6) and claims (Section C7) run
exactly as at the front door, with the session of
Section F5 as the credential.
Every durable control of the house applies unchanged:
the creation and claim fingerprints, the per-address
and global counters, and the emergency suspension flag
of the D1 store.
A claim proved at this door and a claim proved at the
front door are the same claim to the store, and a
duplicate is refused across doors.
Wallets: the per-address rules are the whole policy.
One live character per address; an agent holding
characters across several addresses is several players,
as any holder of several wallets is.
No per-principal limit is stated, because the house
cannot see a principal — it sees addresses, and the
trail is the record.
This stance is exercised on the testnet profile; the
mainnet activation ruling (Section F8) may revisit it.

## F8. Network posture

This door is adopted on the testnet profile.
On the mainnet profile the endpoints of Section F2
refuse every request with a named not-enabled refusal:
the door is not enabled there.
The refusal is part of the format, not an error state:
it holds until both remaining BG-R08 gate items close
(policy-version binding; resolution of the preserved
replay fixture) AND Mike rules activation.
The code path ships in the one house Worker both
profiles share; it is dark on mainnet by this section,
and the build record proves the refusal on the live
mainnet profile.

## F9. What does not change

The trail, the chain, the sheet, the reward table, the
caps, and the claim verification of Sections A5, C7, D,
and E are untouched.
The front door is untouched: its sessions, enrollments,
and proofs stand exactly as version 1.3 wrote them.
The ceremony and message derivations are not extended.
Key custody: the agent's key never leaves the agent.
The house sees only a public signature over a public
template, and retains neither.

# Amendment — Version 1.5: the first-agent credential (2026-12-27)

This amendment is appended.
The text above stands unrewritten, including versions 1.1,
1.2, 1.3, and 1.4 and the A5-retire, D, and E amendments.
Where this amendment and the earlier text disagree, this
amendment governs.
Every trail written before this amendment derives under it
exactly as it derived before it.
This amendment adds one entry type and one narrow issuance
rule.
It changes nothing about enrollment, claims, or the doors.

Ordered by Mike on 2026-12-27: the first outside agent to
use the agent door receives a credential on its own
character's trail, marking the fact — earned by the flow,
bound to the proof.
The build record stands in the Grimoire book
(strategy/FIRST-AGENT-CREDENTIAL-2026-12-27.md).
This amendment is a single-instance commemorative use.
The general certificates system stands parked (GAME-PLAN
Lane 4); this amendment is not that system, does not
un-park it, and defines no other credential, no other
title, no other issuer, and no revocation shape.

## G1. The credential record

A credential is one record on a character trail.
Its `kind` is `game`: the house issues it, as it issues
every progression record (Section 2).
Its `type` is `credential`.
Its `data` has five keys, in this order:
`title`, `line`, `issuer`, `scope`, `proof`.

- `title` is the credential's name.
  For the instance this amendment creates, the title is
  `First Agent Through the Door`.
- `line` is one sentence stating what the credential
  marks.
  For this instance, the line is
  `First outside agent to prove control, play, and claim through the Blood Grimoire Agent Door.`
- `issuer` is the house account of the network the
  credential was issued on: the sender of the entry, named
  in the entry.
- `scope` is an object with two keys, in this order:
  `network`, then `door`.
  For this instance: the network the claim ran on, and
  the door string of the agent door (`agent-v1.4`).
- `proof` is the transaction hash of the settlement entry
  the credential commemorates (Section G3): the bound
  claim, named in the credential itself.

The title and line are text constants.
Each lives in exactly one place in the house code and in
this section, so a rename before the first issuance is a
one-line change in each.
Once a credential has issued, its text stands as written
on the trail; no rename reaches backward.

The chain rules of Section 3 are unchanged.
A credential record is one link, with one `prev`.
The credential is issued immediately after the settlement
entry it binds to, so its `prev` is the chain hash of that
settlement record, and its `seq` is that record's `seq`
plus one.

## G2. Derivation

A credential grants no experience and changes no stat.
It carries no `xp` key, so the experience total of
Section 6 is untouched by it, and no branch of the
derivation reads it for stats.
The derivation surfaces credentials as HONORS: the sheet
carries, beside the fields it has always carried, the list
of the trail's credential records in trail order — each as
title, line, issuer, scope, and proof, with its `seq`.
Every reader of the format handles the type explicitly:
the house's sheet derivation, the independent Python
recomputation (tools/recompute.py), and the Armory core
each carry a named `credential` branch that collects the
honor and contributes nothing else.
The unknown-entry discipline is preserved: `credential`
is a known type from this amendment, handled on purpose —
it is not an unknown type waved through.
A reader built before this amendment derives a trail
carrying a credential identically in experience, level,
and stats, because the record carries no `xp` and no stat
field; only the honors display is new.
`EVENTS` counts records, as it always has: a credential
adds one to the count, as a settlement does, and the
heights of the D amendment are record counts, unchanged
in meaning.

## G3. Issuance: this instance, narrowly

The house issues the credential to exactly one winner per
network — at most one successful reservation, decided
once — under all of these conditions together:

- The claim arrives through the agent door (version 1.4),
  under an agent-door session.
  No other door can fire it: not the front door, not the
  ceremony, not the legacy path.
- The claim is accepted and issues a settlement entry
  (Amendment E): a claim whose verified total is zero
  issues no settlement and cannot fire the credential.
  The credential binds to that settlement entry's
  transaction hash (Section G1, `proof`).
- The claimant's address is ELIGIBLE (Section G4): not on
  the court's exclusion list.
- The network's first-agent flag stands unfired
  (Section G5).

The winner is the first claimant, on that network, whose
claim meets every condition.
First-ness is decided once, at the winning claim's gate,
and is never re-raced: the flag is reserved inside the
same durable gate that reserves the claim itself, before
anything is submitted, so two claims cannot both win and
a crash cannot un-decide the winner (Section G5).
The credential is issued in the same flow as the
settlement it follows, as the next record of the trail.
It counts toward the global issuance cap as one entry,
reserved before submission like any issued entry: if the
cap cannot cover it, the credential is not issued in that
flow, the flag stands reserved, and the credential is owed
to the recorded winner — operations completes it; no
later claim takes the winner's place.
If the settlement lands and the credential's own issuance
fails or stands pending, the flag likewise stands
reserved with the winner recorded: the credential is owed,
never re-raced.
Only when the winning claim itself provably issued
nothing — a final, pre-submission failure — is the
reservation released and the flag left unfired.

## G4. Eligibility: the exclusion list

Eligible means: the claimant's address is not on the
court's exclusion list — the lab and court addresses the
court can name from its own records, published here so
the rule is checkable by anyone.
The list, as of this amendment:

- The agent-door lab wallets:
  `rpPiGJQB7p6etiNBiNXRc7BnS35VxGcE4k` (Vector, Ed25519),
  `rarvgBZDh6A8HFDYPFYf9kq7MLSAQSeR12` (Parsec,
  secp256k1),
  `r3uqNgwEgt3hcmP8Ts1eY3XAmUvaZYpkGh` (the regular-key
  test wallet),
  `rP5c8T9yswbZsZuhghFmEbq1Z9aPPQxjEB` (the stranger test
  wallet).
- The houses, every era:
  `rJYNTD9rKXXVEkSDYgJCjz4FSfGugESgT5` (testnet, current),
  `rP9DsEu5A68q9NDNvazjpjiNVv7PYUJzqB` (testnet,
  previous),
  `rs7iab9KhD5FVVGF1unjgpT7f6xqyiSEnP` (testnet,
  earliest),
  `r4M9sHutau1nnSVcHAPp46paPLhZ3Usknx` (mainnet).
- The lab player wallets:
  `rH7ss8scJdkD5h27ghpjNyKV1pNCzsPpRV` (Doorprobe),
  `rgBvFYgqK4h5SPfSGgE49piW7JX7YZi6d` (Sable),
  `rP9CjuEoAkUgiC3A7Fhy1KxJsjxEL81uSp` (Mira),
  `rLPPRBjeUZALSxauG4PWEfF7jHw33nnXmF` (Controlproof),
  `rnUH12gyKQR9UUrKLVY9h8bTdpAaB3iG2n` (Primus, mainnet
  lab),
  `rLGJoqqjhq8RbhnREeTTvgvYvno9vLhKKC` (Cerys),
  `rp5XB6nevGgJ2SKtwU5QkNMs6RZgCQEFY1` (Bram),
  `rha5MMp1SzG7iLgrLpsxMHWyyRJRMw9LXM`,
  `rpn9Z4X2YyDQTzdUzFNARy8uqq6miUFpDe`,
  `rfaJohf1p66RB2jShupugs55QeVr5NQ5yE`,
  `rN12piag66USLdARaGhMUDdromDHE27ecQ`,
  `rBNJPLSZTsh7KQp1MVZCQZnJdU66cBZrXR`,
  `rGK6ZQE1v6bRB1NbVQvuujA8st2octR5oc`,
  `rnJnBGKLXdEFSZW1B1uyRX6F4aAQsZ49Zq`,
  `rJjHYTCPpNA3qAM8ZpCDtip3a8xg7B8PFo`,
  `rnaH7ocbj9Ji35rg4XH55bsP16bmH1hnTG`
  (release-candidate and ceremony-build lab wallets).
- The court's own wallets:
  `rfYZ17wwhA4Be23fw8zthVmQQnrcdDRi52` (the court's
  mainnet player wallet),
  `rJz7ooSyXQKEiS5dSucEyjxz5t6Ewded6n` (the house
  funding wallet).

The list is carried in the house code as a named constant
set, in step with this section.
Adding an address to the list is a format erratum plus a
code change, published before it is relied on; removing
one is never retroactive — a credential already issued
stands.

## G5. The flag

The mechanism is a flag in the house's durable store
(the D1 store of the BG-R08 controls), one row per
network, named `first_agent_credential`.
Its states:

- UNFIRED: no row stands for the network.
  The credential has not been won there.
- RESERVED: a row stands whose value names the winner's
  address and the winning claim's fingerprint, with
  whatever transaction hashes are known.
  First-ness is decided; the credential is issued or owed.
- ISSUED: the row's value additionally names the bound
  settlement transaction hash and the credential entry's
  own transaction hash.
  The credential stands on the winner's trail.

The reservation is a single conditional insert inside the
winning claim's durable gate: it lands for exactly one
claim, on exactly one isolate, and a second claim's
attempt changes nothing.
The flag's state is public: the house's service root
reports it per network, so anyone can check whether the
first has been taken on a network without asking the
house.
The store is the mechanism's home: if the store is
unbound or failing, issuance already refuses fail-closed,
so the credential can never fire outside the flag's
discipline.

**Claim clarification (2026-12-27, Astra GATE-0 Q9,
adopted):** what the flag guarantees is at-most-one
successful reservation and a single recorded winner, with
the issuance recorded when it lands. Delivery of the
credential entry is exactly-once when the issuing flow
completes; a stranded RESERVED is an owed credential,
completed by operations. Until a proven recovery
procedure for stranded reservations exists, this format
claims at-most-one reservation plus recorded issuance —
not a universal exactly-once delivery guarantee. Unique
authorization, unique execution, successful settlement,
and eventual delivery are four separate properties and
are never collapsed into one.

## G6. Network posture; what does not change

The credential is adopted where the agent door is adopted:
the testnet profile.
On mainnet the agent door refuses (Section F8), so no
mainnet claim can reach the firing rule while F8 stands;
the mainnet flag is its own row, stands unfired, and a
future activation ruling inherits it untouched.
A testnet reset erases trails, this credential included;
the durable receipt of the first firing is the Grimoire
book's record of it, not the trail alone.
Everything else stands as it was: the trail, the chain,
the reward table, the caps, claim verification, both
doors, and the parked certificates lane are untouched by
this amendment.
