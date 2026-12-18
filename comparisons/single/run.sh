#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
cd "$(dirname "$0")/../.."

program=comparisons/single/build/node.py
if [[ ! -f "$program" || template.json -nt "$program" ||
      comparisons/single/prepare.py -nt "$program" || comparisons/protocol.py -nt "$program" ]]; then
    uv run python -m comparisons.single.prepare
fi

node1=("$program" NODE1)
node2=("$program" NODE2)
node3=
source comparisons/run_nodes.sh
