#!/bin/bash
# Rebuild parts, checks, simulation and pictures. Stops on the first failed check.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=$PWD/.venv/bin/python; BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
$PY cad/leg.py & A=$!
$PY sim/robust.py & C=$!
wait $A; wait $C
(cd cad && $PY checks.py)
$BL -b --python-exit-code 1 -P blender/scene.py > out/blender.log 2>&1 || { tail -20 out/blender.log; exit 1; }
echo "build OK"
