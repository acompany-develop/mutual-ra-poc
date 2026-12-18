# SPDX-License-Identifier: MIT
"""Embed the verification key and sign both role-specific files."""

import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from comparisons.protocol import load_protocol, render

SIGNED_REFERENCE = r"""
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

def verify_reference(record):
    digest = bytes.fromhex(record["sha256"])
    if len(digest) != 32:
        raise ValueError("expected a SHA-256 digest")
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(SIGNING_PUBLIC_KEY))
    # Use our local expectation of the peer ID, even if NODE3 swaps the records.
    key.verify(bytes.fromhex(record["signature"]), PEER.encode() + b"\0" + digest)
    return digest.hex()

def signed_reference():
    host = os.environ.get("NODE3_HOST", "127.0.0.1")
    port = int(os.environ.get("NODE3_PORT", "30304"))
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            size = struct.unpack(">I", _recvn(sock, 4))[0]
            if size > 4096:
                raise ValueError("oversized reference bundle")
            records = _json.loads(_recvn(sock, size))
        return verify_reference(records[PEER])
    except (OSError, KeyError, TypeError, ValueError, InvalidSignature) as exc:
        sys.exit(f"[{ME}] NODE3 reference for {PEER} rejected ({type(exc).__name__})")

"""


def prepare(output: Path):
    common, listen, connect = load_protocol()
    output.mkdir(parents=True, exist_ok=True)
    # The private key lives only during preparation. NODE3 gets the records alone.
    key = Ed25519PrivateKey.generate()
    public_key = key.public_key().public_bytes_raw().hex()
    records = {}
    for me, peer, role, filename in (
        ("__NODE1", "__NODE2", listen, "node1.py"),
        ("__NODE2", "__NODE1", connect, "node2.py"),
    ):
        identity = f'ME, PEER = "{me}", "{peer}"\nSIGNING_PUBLIC_KEY = "{public_key}"\n'
        source = render(
            common,
            identity + SIGNED_REFERENCE + role,
            "signed_reference()",
            "NODE3, verified",
            '\nif __name__ == "__main__":\n    main()\n',
        )
        (output / filename).write_bytes(source)
        digest = hashlib.sha256(source).digest()
        signature = key.sign(me.encode() + b"\0" + digest)
        records[me] = {"sha256": digest.hex(), "signature": signature.hex()}
    (output / "references.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    prepare(Path(__file__).parent / "build")
    print("Prepared comparisons/signed/build")
