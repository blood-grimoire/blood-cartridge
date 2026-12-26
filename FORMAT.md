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
