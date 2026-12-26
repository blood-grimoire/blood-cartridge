# blood-cartridge

BLOODCART/1 — a ledger cartridge format.

A character lives on the XRPL as a trail of transactions.
Each transaction carries one encrypted event in a memo.
Stats are derived from the events, never stored.
Any loader that follows the format reads the same character.

- [FORMAT.md](FORMAT.md) — the format. The centerpiece.
- [TRAIL.md](TRAIL.md) — the spike trail on XRPL testnet: six entries, two
  throwaway accounts, one fictional knight.
- `main.blood` — the reference core. It verifies the hash chain over the
  decrypted records and derives the character sheet.
- `web/` — the core as a zero-import WebAssembly module (`ht_run`), the
  SanguineOS hand-tool shape.
- `tools/` — the spike tooling: the sign-to-derive proof, the trail
  maker, the independent Python recomputation, the core cross-check.

Spike status. Testnet only. Throwaway keys only.
The encryption envelope runs in the host (WebCrypto); the Blood core
verifies and derives. Xaman sign-to-derive is an open check, named in
FORMAT.md section 9.

MIT.
