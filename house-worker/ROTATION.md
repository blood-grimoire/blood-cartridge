# House signing-key recovery and rotation — the procedure

Written 2026-12-27 (Milestone 1 package B, the BG-R08 fix-now
five), and rehearsed end-to-end on the testnet profile the same
day — the rehearsal record is in TEST-RECEIPTS.md. This document is
the procedure for both networks. **Mainnet keys are never touched
except under Mike's explicit word for that rotation**; the
rehearsal touched testnet only.

## Custody shape (the whole design)

A house seed exists in exactly two places:

1. **The Worker secret** `HOUSE_SEED_MAINNET` / `HOUSE_SEED_TESTNET`
   on `bloodcart-house` — what the house signs with.
2. **A mode-600 lab custody file** outside every repo:
   `~/workspace/blood-deep-dive/cartridge-lab/house/house-mainnet.json`
   / `house-testnet.json`, of the shape
   `{"network", "role", "address", "seed", "algorithm"}`.

Never in a repo, a log, a chat, or a report. Tools print a seed's
name and length only (`set_house_seed.py`, `set_secrets.py`).
The seed's algorithm is Ed25519 (the house codec is Ed25519-only).

**Precondition check (do this before any rotation, and periodically):**
the custody file must exist and its seed must derive the profile's
current house address. Verify locally, printing only the derived
address. *Finding of 2026-12-27: the testnet custody file did not
exist — the outgoing testnet seed stood only as the Worker secret,
which is write-only. That is the loss shape this procedure exists
to prevent; the rehearsal below therefore took the
settle-on-new-account leg.*

## Rotation (planned key change)

1. **Stand up the new account.** Generate a fresh Ed25519 account
   (testnet: the altnet faucet, which returns a funded account;
   mainnet: generate locally and fund by Mike's hand — a new XRPL
   account needs a ≥1 XRP activation payment from an existing
   account). Write its custody file FIRST, mode 600, before the
   seed is used anywhere.
2. **Verify the new account on the ledger** (account_info answers;
   balance covers the reserve plus operating float).
3. **Set the Worker secret** from the custody file:
   `set_house_seed.py --network <net> --write`.
4. **Move the door in code:** in `src/worker.js` PROFILES, set the
   profile's `houseAddress` to the new address and append the old
   address to `previousHouseAddresses`. (The `MAINNET_HOUSE_ADDRESS`
   env binding remains as an emergency override lever; code is the
   durable place.) Mirror the same address list in
   `read_accounting.py`. Commit, then deploy (`deploy.py --write
   --network mainnet` — the NETWORK binding is the deployment
   default, not the rotated profile).
   *Why step 4 exists:* trail reads scan the house accounts'
   histories (`fetchHouseTrail`). Without the old address in
   `previousHouseAddresses`, every character issued before the
   rotation would read as "no cartridge". Issuance signs only from
   the current address.
5. **Prove, in this order:** (a) an existing character's `/sheet`
   derives unchanged (pre-rotation history still readable);
   (b) a fresh issuance lands from the NEW house account (testnet:
   a rehearsal claim; mainnet: the first natural claim, or a
   deliberate proof issuance only on Mike's word); (c) the
   accounting read-back (`read_accounting.py`) reconciles, its
   trail scan covering both houses.
6. **Sweep or retire the old account.** If the old seed is in lab
   custody, sweep its remaining balance to the new house (a plain
   payment signed locally from the custody file) and mark the old
   custody file `retired` (keep it — it still proves the old
   address's history was ours). If the old seed is NOT in custody
   (the 2026-12-27 testnet case), the old account is simply
   abandoned: its Worker secret has been overwritten by step 3,
   the seed exists nowhere, and any faucet/test funds on it are
   stranded — acceptable for throwaway accounts, and the reason
   step 1 writes custody first.
7. **Update the records:** TEST-RECEIPTS.md (profile table +
   rehearsal/rotation entry), this file if the procedure changed,
   and the book record for a mainnet rotation.

## Recovery (the key is lost or the secret is wrong)

- **Worker secret lost/corrupted, custody file stands:** recovery
  is step 3 alone — re-set the secret from the custody file and
  redeploy. No address changes; nothing else moves. (The house
  refuses issuance while the seed mismatches the configured
  address — `houseKeypair` checks — so a wrong secret fails loud,
  not wrong.)
- **Custody file lost, Worker secret stands:** the house keeps
  signing, but the key is one incident from unrecoverable. Treat
  as a planned rotation at the next opportunity (the seed cannot
  be read back out of the Worker — secrets are write-only).
- **Both lost:** the account is unrecoverable. Nobody can sign for
  it again. Stand up a replacement house exactly per the rotation
  steps (the old address goes to `previousHouseAddresses`, so all
  history stays readable), and record the loss plainly. Issuance
  history is not portable and no entry can ever be added under the
  old house's name again — that is the full extent of the damage;
  characters, trails, and sheets survive intact because they live
  on the ledger, not in the house. On mainnet this is an incident
  requiring Mike's word and an honest public note.
