#!/usr/bin/env bash
# Fast merge gate. Add the project's lint, type-check, test and build commands here.
set -euo pipefail
cd "$(dirname "$0")/.."
bash -n tools/board
echo "checks passed"
