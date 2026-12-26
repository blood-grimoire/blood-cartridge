// Cross-check: the Blood core (wasm) against the independent Python
// recomputation, over the same decrypted records text.
// Usage: node corecheck.mjs <records.txt> <expected-sheet.txt>
import fs from "node:fs";

const wasmBytes = fs.readFileSync(new URL("../build/cartridge.wasm", import.meta.url));
const { instance } = await WebAssembly.instantiate(wasmBytes, {});
const ex = instance.exports;
const mem = ex.memory;
if (ex.__wasm_call_ctors) ex.__wasm_call_ctors();

function runCore(text) {
  const input = new TextEncoder().encode(text);
  const inPtr = ex.blood_alloc(Math.max(input.length, 1), 1);
  new Uint8Array(mem.buffer, inPtr, input.length).set(input);
  let cap = Math.max(65536, input.length * 2);
  let outPtr = ex.blood_alloc(cap, 1);
  let full = ex.ht_run(inPtr, input.length, outPtr, cap);
  if (full > cap) {
    cap = full;
    outPtr = ex.blood_alloc(cap, 1);
    full = ex.ht_run(inPtr, input.length, outPtr, cap);
  }
  return new TextDecoder().decode(new Uint8Array(mem.buffer, outPtr, full));
}

const records = fs.readFileSync(process.argv[2], "utf8");
const expected = fs.readFileSync(process.argv[3], "utf8");
const got = runCore(records);
if (got === expected) {
  console.log("AGREE: core output is byte-identical to the Python recomputation");
  console.log(got);
} else {
  console.log("DISAGREE");
  console.log("--- core ---"); console.log(got);
  console.log("--- python ---"); console.log(expected);
  process.exit(1);
}
