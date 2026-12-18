# SPDX-License-Identifier: MIT
"""Keep two complete node programs in a single measured file."""

from pathlib import Path
from textwrap import indent

from comparisons.protocol import HEADER, load_bodies, replace_reference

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
    start = body.index("PEER_SRC = ")
    end = body.index("\n", start) + 1
    body = replace_reference(body[:start] + body[end:], "self_ref", "own file")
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
