// Agent play harness: the agent-side counterpart of the house's
// replay. Loads the proven Bloodhook Defense core, attaches a
// character config, plays a run under the simple stated policy
// below, and emits the claim in the house's accepted shape
// (FORMAT A5): {seed, config, height, steps, result}.
//
// This is the harness an agent runs locally after the agent door
// (FORMAT v1.4) gives it a session and a character: the run it
// plays here is the run the house re-simulates at /claim, byte
// for byte, from the same core. The harness holds no key and
// talks to no network; the door client drives it.
//
// POLICY (stated, simple, deterministic):
//   - Fixed frame dt: fround(1/60), recorded as the step's dt.
//   - While any red or whale hook is on the field, aim at the
//     one nearest the base line (greatest y) and fire; shots
//     fly from the turret toward the aim point.
//   - While no red or whale is on the field, hold fire and park
//     the aim at (50, 20). Green hooks are never targeted: they
//     dock and pay on their own.
//   - No shop purchases. At the shop, take the next wave ("n").
//   - Stop after MAXWAVES waves cleared and retire from the
//     shop ("r"), or when the run ends on its own (phase 3).
//   Steps are recorded exactly as the embed host records them:
//   "n" / "d" / "r" / ["b", which] / ["s", dt, aimX, aimY, fire].
//
// Usage:
//   node agent_play.mjs <sheet.json> <seed> [maxWaves] [game.wasm]
//   sheet.json: a house /sheet response ({"sheet": {...}}) or a
//   bare config object {class, ability, level, STR..LUK, events}.
// Prints one JSON line: the claim body (minus session/network,
// which the door client adds).
import fs from "node:fs";

const sheetDoc = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const seed = process.argv[3];
const maxWaves = process.argv[4] ? parseInt(process.argv[4], 10) : 2;
const wasmPath = process.argv[5] ||
  new URL("../../bloodhook-defense/dist/game.wasm", import.meta.url);
if (seed === undefined) { console.error("seed required"); process.exit(2); }

const sheet = sheetDoc.sheet || sheetDoc;
const config = {
  class: sheet.class, ability: sheet.ability, level: sheet.level,
  STR: sheet.stats ? sheet.stats.STR : sheet.STR,
  DEX: sheet.stats ? sheet.stats.DEX : sheet.DEX,
  VIT: sheet.stats ? sheet.stats.VIT : sheet.VIT,
  INT: sheet.stats ? sheet.stats.INT : sheet.INT,
  WIS: sheet.stats ? sheet.stats.WIS : sheet.WIS,
  LUK: sheet.stats ? sheet.stats.LUK : sheet.LUK,
};
const height = sheet.events != null ? sheet.events : null;

const wasmBytes = fs.readFileSync(wasmPath);
const { instance } = await WebAssembly.instantiate(wasmBytes, {});
const X = instance.exports;
const mem = X.memory;
if (X.__wasm_call_ctors) X.__wasm_call_ctors();

const ABILITY = { Bulwark: 1, Shadowstep: 2, Ember: 3, Mend: 4 };
const h = X.bh_open(BigInt(seed));
X.bh_config(h, BigInt(config.STR), BigInt(config.DEX), BigInt(config.VIT),
  BigInt(config.INT), BigInt(config.WIS), BigInt(config.LUK),
  BigInt(config.level), ABILITY[config.ability] || 0);

const DT = Math.fround(1 / 60);
const FRAME = 376;
const bufPtr = X.blood_alloc(FRAME * 4, 4);
const steps = [];
let result = null;

const MAX_FRAMES = 60 * 60 * 30; // 30 game-minutes: a runaway guard, never a policy
for (let frame = 0; frame < MAX_FRAMES; frame++) {
  const n = X.bh_state(h, bufPtr, FRAME);
  const f = new Float32Array(mem.buffer, bufPtr, n);
  const phase = Math.round(f[0]);
  if (phase === 0) { X.bh_next(h); steps.push("n"); continue; }
  if (phase === 3) break; // the run ended on its own
  if (phase === 2) {
    // Shop: retire once enough waves are cleared, else next wave.
    const rp = X.bh_result(h, bufPtr, 15);
    const rr = new Float32Array(mem.buffer, bufPtr, rp);
    if (Math.round(rr[3]) >= maxWaves) { X.bh_retire(h); steps.push("r"); break; }
    X.bh_next(h); steps.push("n"); continue;
  }
  // Play phase: pick the red/whale nearest the base line.
  const hookCount = Math.round(f[31]);
  let aimX = 50, aimY = 20, firing = 0, bestY = -Infinity;
  for (let i = 0; i < hookCount; i++) {
    const base = 40 + i * 6;
    const kind = Math.round(f[base + 2]);
    if (kind === 1 || kind === 2) { // red or whale; greens are never targeted
      if (f[base + 1] > bestY) { bestY = f[base + 1]; aimX = f[base]; aimY = f[base + 1]; firing = 1; }
    }
  }
  aimX = Math.fround(aimX); aimY = Math.fround(aimY);
  X.bh_input(h, aimX, aimY, firing);
  X.bh_step(h, DT);
  steps.push(["s", DT, aimX, aimY, firing]);
}
const rp = X.bh_result(h, bufPtr, 15);
const r = new Float32Array(mem.buffer, bufPtr, rp);
result = {
  score: Math.round(r[1]), waves_cleared: Math.round(r[3]),
  greens_docked: Math.round(r[4]), reds_killed: Math.round(r[5]),
  whales_killed: Math.round(r[6]),
};
console.log(JSON.stringify({ seed: Number(BigInt(seed)), config, height, steps, result }));
