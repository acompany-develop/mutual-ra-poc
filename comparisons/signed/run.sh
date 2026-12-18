#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."

build=comparisons/signed/build
# Never re-sign an existing deployment on startup.
if [[ ! -d "$build" ]]; then
    uv run python -m comparisons.signed.prepare
fi
if [[ ! -f "$build/node1.py" || ! -f "$build/node2.py" || ! -f "$build/references.json" ]]; then
    echo "Incomplete deployment. Run 'uv run python -m comparisons.signed.prepare' to rebuild." >&2
    exit 1
fi

node1=("$build/node1.py")
node2=("$build/node2.py")
node3=comparisons/signed/node3.py
source comparisons/run_nodes.sh
