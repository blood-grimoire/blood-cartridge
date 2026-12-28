# Regression fixture — the saved-claim replay refusals (2026-12-26)

`saved-claim-replay-2026-12-26.json` preserves, verbatim as held,
the mainnet replay-stage refusal records behind the court's one
unresolved claim discrepancy. It was extracted 2026-12-27 from the
refusal log (KV namespace `bloodcart-refusals`, read with
`house-worker/read_refusals.py`) as part of Milestone 1 package B —
Astra follow-up §5: **preserve now, resolve before expansion.**

## What the records are

Three `replay mismatch` refusals, all on the signin-v1.3 door,
all for the same player (the first mainnet player's address):

1. **2026-12-26T22:30:17Z and 22:30:40Z — a pair.** Two submissions
   of the *same* claim (identical steps digest `a03a841d…`, 5,669
   steps; claimed score 984 / waves 4 / docked 13 / reds 27 /
   whales 1), each replayed by the house to score 101 / waves 2 /
   docked 3 / reds 5 / whales 0 and refused. The pair matters: the
   replay is deterministic — the same claim replays to the same
   refusal.
2. **2026-12-26T22:38:47Z — the saved claim.** 13,813 steps
   (digest `9089d4ce…`); claimed score 6970 / waves 10 / docked 40 /
   reds 109 / whales 21 — 705 XP foregone — replayed to score 92 /
   waves 1 / docked 1 / reds 4 / whales 0 and refused. This is the
   claim of the config-gate record (book:
   `strategy/CONFIG-GATE-FIX-2026-12-26.md`): it passed the config
   gate via a trail prefix — the first production proof of that
   fix — and was then refused at replay. That record states the
   run's steps end in `"r"` (a retire): a long retire-ended run is
   the one retire shape never rehearsed end-to-end, and the prime
   suspect family named there.

## What the fixture does NOT hold

The steps payloads themselves. The refusal log's discipline is
digest-only by design (a long run's claim runs to ~1M characters):
each record carries the step count and the SHA-256 of the steps
JSON, the claimed config and height, the derived config it was
checked against, and the claimed vs replayed results — never the
steps, never a session, never a signature. A future debug that
needs the actual step log must obtain it from the player's client
side; this fixture preserves everything the house side holds.

## Standing of the debug

**The debug remains PARKED under Mike's ruling of 2026-12-26**
("nbd — idc, we can move onto better things unless we have to
debug something"). This fixture is preservation, not the debug:
nothing here was re-run, re-simulated, or investigated in the
making of it. Under the adopted BG-R08 classification, resolving
the discrepancy is gated **before the next mainnet expansion** of
the house; when that debug is ordered, this fixture is its
starting evidence, and a permanent regression case built from it
(the claim replaying to its claimed result, or the refusal
reproducing for a stated reason) is its closing condition.
