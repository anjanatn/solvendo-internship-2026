#!/usr/bin/env bash
# ./run.sh register_a.csv register_b.csv matches.csv
set -euo pipefail
if [ "$#" -ne 3 ]; then echo "usage: $0 register_a.csv register_b.csv matches.csv" >&2; exit 2; fi
HERE="$(cd "$(dirname "$0")" && pwd)"
# Pin to one core where taskset exists; the program is single-threaded anyway.
PIN=""
if command -v taskset >/dev/null 2>&1 && taskset -c 0 true >/dev/null 2>&1; then PIN="taskset -c 0"; fi
PYTHONDONTWRITEBYTECODE=1 exec $PIN python3 "$HERE/reconcile.py" "$@"
