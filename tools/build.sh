#!/bin/bash
# Rebuild parts, checks, simulation and pictures of the newest design (or DESIGN=v0.X). Stops on the first failed check.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=$PWD/.venv/bin/python; BL=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
V=${DESIGN:-$(basename "$(ls designs/v*.json | sort -V | tail -1)" .json)}; export DESIGN=$V; echo "design $V"
$PY cad/leg.py                                            # writes out/stl, the self-test needs it
(cd cad && $PY checks.py) & A=$!
(cd cad && $PY foot_fe.py "$V" && $PY pressure.py "$V") & B=$!
(cd sim && $PY motion.py "$V" && $PY selftest.py "$V") & C=$!
wait $A; wait $B; wait $C
(cd sim && $PY robust.py "$V" -n 400)
(cd sim && $PY stand.py "$V")
$BL -b --python-exit-code 1 -P blender/scene.py > out/blender.log 2>&1 || { tail -20 out/blender.log; exit 1; }
if [ "${1:-}" = "--video" ]; then
  rm -f out/anim/f*.png; pids=()
  for r in "1 87" "89 173" "175 260"; do $BL -b out/sprite_leg.blend --python-exit-code 1 -P blender/explain.py -- $r 2 > "out/anim_${r// /_}.log" 2>&1 & pids+=($!); done
  for q in "${pids[@]}"; do wait "$q"; done
  ffmpeg -v error -y -framerate 10 -pattern_type glob -i 'out/anim/f*.png' -c:v libx264 -pix_fmt yuv420p -crf 20 out/how_it_works.mp4
fi
echo "build OK"
