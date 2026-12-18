#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Source from a comparison after setting the node1 and node2 command arrays.
: "${node1[0]:?missing NODE1 program}" "${node2[0]:?missing NODE2 program}"

echo "== bring up one swtpm per node =="

start_one() {
    local name="$1"
    local dir="/tmp/tpm/${name}"
    local sock="${dir}.sock"
    pkill -f "path=${sock}" 2>/dev/null || true
    sleep 0.2
    rm -rf "$dir"          # discard previous TPM state
    mkdir -p "$dir"
    rm -f "$sock" "${sock}.ctrl"
    swtpm socket --tpm2 \
        --tpmstate dir="$dir" \
        --flags startup-clear \
        --ctrl type=unixio,path="${sock}.ctrl" \
        --server type=unixio,path="$sock" \
        --daemon
    echo "${name} (re)started -> swtpm:path=${sock}"
}

mkdir -p /tmp/tpm
start_one n0
start_one n1

# Run the children directly so a rejected reference cannot strand a listener.
python=$(uv run python -c 'import sys; print(sys.executable)')
N1=
N3=
cleanup() {
    if [[ -n "$N1" ]]; then kill "$N1" 2>/dev/null || true; fi
    if [[ -n "$N3" ]]; then kill "$N3" 2>/dev/null || true; fi
}
trap cleanup EXIT

if [[ -n "${node3:-}" ]]; then
    echo "== run node 3 (signed reference distribution) =="
    "$python" "$node3" &
    N3=$!
fi
sleep 0.5

echo "== run node 1 (listener, vTPM n0) in background =="
TPM_TCTI="swtpm:path=/tmp/tpm/n0.sock" HS_PORT=30303 \
    "$python" "${node1[@]}" &
N1=$!
sleep 1
if ! kill -0 "$N1" 2>/dev/null; then
    wait "$N1"
    exit 1
fi

echo "== run node 2 (connector, vTPM n1) =="
TPM_TCTI="swtpm:path=/tmp/tpm/n1.sock" HS_PORT=30303 \
    "$python" "${node2[@]}"

wait "$N1"
N1=
if [[ -n "${node3:-}" ]]; then
    wait "$N3"
    N3=
fi
echo "== done =="
