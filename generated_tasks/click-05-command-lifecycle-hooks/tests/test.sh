#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
cd /app

cp /tests/test_outputs.py /app/tests/test_outputs.py

# 1. Regression check: all existing pass_to_pass tests must pass.
if ! pytest -q -m "not stress" --ignore=tests/test_outputs.py; then
    echo "0.0" > /logs/verifier/reward.txt
    exit 0
fi

# 2. Feature check: evaluate new feature tests and compute Harbor reward.
python - << 'PY'
import json
import subprocess
from pathlib import Path

f2p = json.loads(Path("/tests/fail_to_pass.json").read_text(encoding="utf-8"))
passed = 0
total = len(f2p)

for node_id in f2p:
    proc = subprocess.run(["pytest", "-q", node_id], capture_output=True, text=True)
    if proc.returncode == 0:
        passed += 1

reward = 1.0 if (total > 0 and passed == total) else (passed / total if total else 0.0)
Path("/logs/verifier/reward.txt").write_text(f"{reward:.4f}\n", encoding="utf-8")
print(f"Feature tests passed: {passed}/{total}, reward={reward:.4f}")
PY
