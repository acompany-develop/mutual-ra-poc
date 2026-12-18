# SPDX-License-Identifier: MIT
"""Reuse the protocol from template.json in standalone comparison programs."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = "# SPDX-License-Identifier: MIT\n# Generated from template.json\n"


def load_bodies():
    nodes = json.loads((HERE.parent / "template.json").read_bytes())
    return {node["node-id"]: node["code"] for node in nodes}


def split_body(body: str):
    """Keep the original protocol inline so self_measure covers all of it."""
    identity = body.index("# ---- this node's identity ----")
    framing = body.index("# length-prefixed JSON over TCP")
    role = body.index("def rendezvous():")
    measurement = body.index("def self_measure():")
    entry = body.index("\nmain()\n")
    common = (body[:identity] + body[framing:role], body[measurement:entry])
    return common, body[role:measurement]


def replace_reference(body: str, reference: str, label: str) -> str:
    start = body.index("    peer_ref = hashlib.sha256(PEER_SRC.")
    end = body.index("\n", start)
    body = body[:start] + f"    peer_ref = {reference}" + body[end:]
    return body.replace("peer ref (self-computed)", f"peer ref ({label})")


def render(common, roles: str, reference: str, label: str, entry: str) -> bytes:
    prelude, protocol = common
    protocol = replace_reference(protocol, reference, label)
    return (HEADER + prelude + roles + protocol + entry).encode()


def load_protocol():
    bodies = load_bodies()
    common, listen = split_body(bodies["__NODE1"])
    other, connect = split_body(bodies["__NODE2"])
    if common != other:
        raise ValueError("node protocols differ outside identity and rendezvous")

    return common, listen, connect
