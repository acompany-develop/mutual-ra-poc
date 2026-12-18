# SPDX-License-Identifier: MIT
"""Distribute the pre-signed reference values to both attestation nodes."""

import os
import socket
import struct
from pathlib import Path


def main():
    records = (Path(__file__).parent / "build/references.json").read_bytes()
    message = struct.pack(">I", len(records)) + records
    host = os.environ.get("NODE3_HOST", "127.0.0.1")
    port = int(os.environ.get("NODE3_PORT", "30304"))
    with socket.create_server((host, port)) as server:
        print(f"[__NODE3] serving signed references on {host}:{port}", flush=True)
        for _ in range(2):
            conn, _ = server.accept()
            with conn:
                conn.sendall(message)


if __name__ == "__main__":
    main()
