#!/bin/bash
# Rebuild parts, checks, physics score and pictures of the newest design (or DESIGN=v0.X). Stops on the first failed check.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=$PWD/.venv/bin/python; BL=${BLENDER:-$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)}
V=${DESIGN:-$(basename "$(ls designs/v*.json | sort -V | tail -1)" .json)}; export DESIGN=$V; echo "design $V"
$PY sim3d/selftest.py & T=$!                              # is the simulated dog believable
$PY cad/leg.py                                            # writes out/parts/$V, copies the newest to out/
wait $T
(cd cad && $PY checks.py) & A=$!
(cd cad && $PY foot_fe.py "$V" && $PY pressure.py "$V") & B=$!
wait $A; wait $B
[ -n "${NOBENCH:-}" ] || $PY bench/bench.py none "$V"      # score, falls, loads and strength, about 15 minutes
$PY bench/history.py > /dev/null
$BL -b --python-exit-code 1 -P blender/scene.py > out/blender.log 2>&1 || { tail -20 out/blender.log; exit 1; }
if [ "${1:-}" = "--video" ]; then
  $PY sim3d/film.py out/walk.mp4 walk2 none "$V"; $PY sim3d/film.py out/lie.mp4 lie3 none "$V"
  ffmpeg -v error -y -i out/walk.mp4 -i out/lie.mp4 -filter_complex '[0:v][1:v]concat=n=2:v=1' -c:v libx264 -pix_fmt yuv420p -crf 22 out/how_it_works.mp4
fi
echo "build OK"
