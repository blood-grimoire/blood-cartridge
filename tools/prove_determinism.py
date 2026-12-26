"""Deliverable 2: the sign-to-derive proof.

With a fresh throwaway Ed25519 key:
  1. sign the fixed message twice -> the signatures are byte-identical
  2. derive the key from each signature -> the keys are identical
  3. encrypt an event record in THIS process -> decrypt it in a FRESH
     process (subprocess) that derives the key from the signature alone
     -> the plaintext matches byte for byte

Run with the xrpl-muse-skill venv python. Prints counts only; the key and
the signature are never printed.
"""
import hashlib
import json
import subprocess
import sys

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from cart import FIXED_MESSAGE, canonical, decrypt, derive_key, encrypt  # noqa: E402
from xrpl.core import keypairs  # noqa: E402
from xrpl.wallet import Wallet  # noqa: E402

CHECKS = []


def check(name, ok):
    CHECKS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name)


w = Wallet.create()
pub, priv = keypairs.derive_keypair(w.seed)
assert pub.startswith("ED"), "wallet must be Ed25519"

sig1 = keypairs.sign(FIXED_MESSAGE, priv)
sig2 = keypairs.sign(FIXED_MESSAGE, priv)
check("two signatures over the fixed message are byte-identical", sig1 == sig2)

key1 = derive_key(sig1)
key2 = derive_key(sig2)
check("keys derived from each signature are identical", key1 == key2)

record = {"v": 1, "seq": 0, "kind": "game", "type": "genesis",
          "data": {"name": "Proof Knight", "class": "Knight"}, "prev": "0" * 64}
plain = canonical(record)
envelope = encrypt(key1, plain)

# Fresh process: derives the key from the signature alone and decrypts.
child = r"""
import sys
sys.path.insert(0, %r)
from cart import derive_key, decrypt
env = bytes.fromhex(sys.argv[1])
out = decrypt(derive_key(sys.argv[2]), env)
sys.stdout.write(out.decode("utf-8"))
""" % (__file__.rsplit("/", 1)[0],)
res = subprocess.run([sys.executable, "-c", child, envelope.hex(), sig2],
                     capture_output=True, text=True)
check("fresh process decrypts the envelope to the exact plaintext",
      res.returncode == 0 and res.stdout.encode("utf-8") == plain)

# Same-process sanity: the key opens what it sealed.
check("same-process decrypt matches", decrypt(key2, envelope) == plain)

failed = [n for n, ok in CHECKS if not ok]
print("determinism proof: %d/%d checks passed" % (len(CHECKS) - len(failed), len(CHECKS)))
sys.exit(1 if failed else 0)
