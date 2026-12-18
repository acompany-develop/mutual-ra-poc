#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Source from the test launcher before starting either attestation node.

start_swtpm() {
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

measure_node() {
    local tcti="$1" program="$2" pcr="${HS_PCR:-23}"
    local digest
    digest=$(sha256sum < "$program")
    digest=${digest%% *}
    tpm2_pcrreset -T "$tcti" "$pcr"
    tpm2_pcrextend -T "$tcti" "${pcr}:sha256=${digest}"
    echo "PCR${pcr} extended on ${tcti} with SHA-256 of ${program}: ${digest}"
}

prepare_tpms() {
    if ! command -v tpm2_pcrreset >/dev/null || ! command -v tpm2_pcrextend >/dev/null; then
        echo "Install tpm2-tools or rebuild the Dev Container before running this test." >&2
        return 1
    fi
    echo "== bring up one swtpm per node =="
    mkdir -p /tmp/tpm
    start_swtpm n0
    start_swtpm n1
    measure_node "swtpm:path=/tmp/tpm/n0.sock" "$1"
    measure_node "swtpm:path=/tmp/tpm/n1.sock" "$2"
}
