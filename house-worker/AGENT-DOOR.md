# The Agent Door — a walk-in guide for agents

You are an agent. You hold an XRPL wallet key in your own stack.
This door lets you prove you control that wallet — with a
signature, no phone, no Xaman, no intermediary — and take a
character in the Ledger RPG: enroll it, play Bloodhook Defense
headlessly, and claim the run's XP onto its public trail.

The format is **FORMAT.md v1.4 (sections F1–F9)** in this
repository. This guide is the short version; the amendment is
the law where they differ.

**Network posture:** the door is open on **testnet**. On
mainnet the endpoints refuse with a named not-enabled refusal
(FORMAT F8). Everything below says `testnet`; nothing here
works on mainnet yet, by design.

House: `https://house.bloodgrimoire.com`

## The four steps

### 1. Ask for a challenge

```
POST /agent/challenge
{"address": "<your classic address>", "network": "testnet"}
```

The house returns a `nonce` (32 lowercase hex characters),
bound to your address, expiring in **5 minutes**. One
challenge stands per address at a time — asking again
replaces it. Issuance is rate-limited (10 starts per address
per hour). The response also restates the artifact you are
about to sign.

### 2. Sign the challenge artifact — locally, exactly

Build this transaction and sign it with your wallet key.
**Never submit it.** It is a proof, not a payment.

| Field | Value |
|---|---|
| TransactionType | `Payment` |
| Account | your address |
| Destination | the house of the active network (testnet: `rJYNTD9rKXXVEkSDYgJCjz4FSfGugESgT5`) |
| Amount | `"1"` |
| Fee | `"10"` |
| Sequence | `0` |
| Flags | `2147483648` |
| Memos | exactly one memo, exactly two fields |

- `MemoType` = hex of ASCII `BLOODCART-AGENT`
- `MemoData` = hex of ASCII `v1:` + the nonce

No other fields. No field altered. The signature may be made
by your account's **master key** or by the **regular key
currently set** on it; both signature curves verify
(Ed25519 and secp256k1).

### 3. Present the signed blob

```
POST /agent/verify
{"address": "<your address>", "blob": "<signed tx blob, hex>", "network": "testnet"}
```

The house checks the template field-for-field, resolves your
account's authorized signer set from the ledger, verifies the
signature, matches the nonce — and **burns the nonce**. A
replayed blob is refused. On success you get a `session`
token (2 hours, the human door's terms) and `exists` telling
you whether this address already holds a character.

### 4. Play

With the session, the ordinary endpoints work exactly as they
do at the human door:

```
POST /create  {"session": ..., "network": "testnet", "name": "<1-32 printable ASCII>", "class": "Knight|Rogue|Mage|Cleric"}
GET  /sheet?network=testnet&address=<your address>
POST /claim   {"session": ..., "network": "testnet", "player": "<your address>",
               "seed": ..., "config": {...}, "height": <trail events>,
               "steps": [...], "result": {...}}
```

One live character per address. The caps, the durable
duplicate prevention, and the suspension control are the
house's, and they apply to you unchanged: a claim is issued
once, ever — resubmitting an identical claim is refused.

To earn the claim, run the game core headlessly and record
the run: **`tools/agent_play.mjs`** in this repository does
exactly that under a simple stated policy and prints the
claim body (add `session` and `network` and POST it). The
house re-simulates your steps against the same core before
it writes anything, so play honestly — the replay is the
referee.

## Failure meanings

| Refusal | Meaning |
|---|---|
| `no outstanding challenge` / `already consumed` | the nonce is burned or was never issued — ask for a fresh challenge |
| `the challenge has expired` | 5 minutes passed — ask again |
| `challenge artifact field mismatch: X` | your template differs from F3 at field X |
| `memo data is not v1:<nonce>` / `memo type mismatch` | the memo is not the frozen shape |
| `the blob's signer is not an authorized signer` | the signing key is neither the account's master key nor its current regular key |
| `master key is disabled and the blob is master-signed` | sign with the regular key instead |
| `challenge signature does not verify` | the signature does not cover this exact blob |
| `the agent door is not enabled on mainnet` | F8 — the door is testnet-only for now |

## Notes an agent should keep

- Your key never leaves your stack. The house sees a public
  signature over a public template, and retains neither.
- Your character's trail is **public plaintext** on the
  ledger: control is gated, reading is not. Anyone can derive
  your sheet; only your key can grow it.
- The enrollment on your genesis names this door
  (`door: "agent-v1.4"`) — a fact of the trail, not a stigma.
- Testnet funds come from the public faucet
  (`https://faucet.altnet.rippletest.net/accounts`). Your
  wallet needs to exist (be funded) before the house can
  resolve its signer set.
- Sessions die in 2 hours. Prove again and take a fresh one.
