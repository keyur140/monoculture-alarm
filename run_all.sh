#!/usr/bin/env bash
# One-command run of the full real study (after `make freeze` + OSF upload).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
export PYTHONPATH=src
for s in fetch embed extract panel did multiverse index exp-generate exp-judge exp-analyze report; do
  echo "===== $s ====="
  $PY -m monoculture "$s" "$@"
done
echo "Done. Open the newest folder in reports/ and read report.html"
