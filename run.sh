#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# End-to-end 2-node vTPM mutual-attestation.
set -euo pipefail
cd "$(dirname "$0")"

source scripts/prepare_tpms.sh
node1=node___NODE1.py
node2=node___NODE2.py
prepare_tpms "$node1" "$node2"

echo "== run node 1 (listener, vTPM n0) in background =="
TPM_TCTI="swtpm:path=/tmp/tpm/n0.sock" HS_PORT=30303 \
    uv run "$node1" &
N1=$!
sleep 1

echo "== run node 2 (connector, vTPM n1) =="
TPM_TCTI="swtpm:path=/tmp/tpm/n1.sock" HS_PORT=30303 \
    uv run "$node2"

wait "$N1"
echo "== done =="
