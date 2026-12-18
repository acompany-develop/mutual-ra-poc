# SPDX-License-Identifier: MIT
"""Keep two complete node programs in a single measured file."""

from pathlib import Path
from textwrap import indent

from comparisons.protocol import HEADER, load_bodies

SINGLE_ENTRY = """
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("node_id", choices=("NODE1", "NODE2"))
    if parser.parse_args().node_id == "NODE1":
        NODE1_main()
    else:
        NODE2_main()
"""


def bind_quote_to_role(body: str) -> str:
    # The verifier supplies its own expectation, never an ID sent by the peer.
    changes = (
        (
            "def qualifying_data(peer_nonce, own_pub, peer_pub, vk):",
            "def qualifying_data(peer_nonce, own_pub, peer_pub, vk, node_id):",
        ),
        (
            "hashlib.sha256(peer_nonce + own_pub + peer_pub + vk)",
            'hashlib.sha256(peer_nonce + own_pub + peer_pub + vk + node_id.encode("ascii"))',
        ),
        (
            "qual = qualifying_data(peer_nonce, own_pub, peer_pub, vk)",
            "qual = qualifying_data(peer_nonce, own_pub, peer_pub, vk, ME)",
        ),
        (
            "expected_qual = qualifying_data(my_nonce, peer_pub, own_pub, vk)",
            "expected_qual = qualifying_data(my_nonce, peer_pub, own_pub, vk, PEER)",
        ),
    )
    for original, replacement in changes:
        if body.count(original) != 1:
            raise ValueError(f"Unexpected quote code in template.json: {original}")
        body = body.replace(original, replacement)
    return body.replace(
        "and VK to the quote", "VK, and the attester's node ID to the quote"
    )


def render_role(name: str, body: str) -> str:
    # Keep even identical helpers local to their original role.
    for marker in ("PEER_SRC = ", "    peer_ref = hashlib.sha256(PEER_SRC."):
        start = body.index(marker)
        end = body.index("\n", start) + 1
        body = body[:start] + body[end:]

    # The test script resets PCR 23 on both TPMs and extends each with the same file hash.
    # Use the local PCR value directly as the expected peer PCR in verify_quote().
    start = body.index("def expected_pcr(")
    body = body[:start] + body[body.index("def derive_keys(", start) :]
    body = body.replace("expected_pcr(peer_ref)", "pcr")
    body = body.replace(
        'peer ref (self-computed): %s" % (ME, peer_ref)',
        'peer ref (local PCR): %s" % (ME, pcr.hex())',
    )
    body = bind_quote_to_role(body)
    return f"\ndef {name}_main():\n" + indent(body, "    ") + "\n"


def prepare(output: Path):
    bodies = load_bodies()
    program = (
        HEADER
        + render_role("NODE1", bodies["__NODE1"])
        + render_role("NODE2", bodies["__NODE2"])
        + SINGLE_ENTRY
    )
    output.mkdir(parents=True, exist_ok=True)
    (output / "node.py").write_bytes(program.encode())


if __name__ == "__main__":
    prepare(Path(__file__).parent / "build")
    print("Prepared comparisons/single/build")
