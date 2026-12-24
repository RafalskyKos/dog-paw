#!/bin/bash
# Prepare Linux / WSL: needs uv. The environment lives in the home folder: a Windows disk is slow for many small files.
set -e; cd "$(dirname "$0")/.."; V=$HOME/venvs/sprite-paw
[ -x "$V/bin/python" ] || uv venv --python 3.12 "$V"
ln -sfn "$V" .venv; uv pip install --python .venv/bin/python -r requirements.txt
dpkg -s libglu1-mesa >/dev/null 2>&1 || sudo apt-get install -y libglu1-mesa
# one maths thread per process: we already run 8 processes, and extra threads make them block each other
cat > "$(.venv/bin/python -c 'import site; print(site.getsitepackages()[0])')/sitecustomize.py" <<'PY'
import os
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(k, '1')
PY
