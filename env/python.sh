#!/usr/bin/env bash
set -euo pipefail
if [[ -d /mnt/data/ws11-fridge-monday/uv-cache ]]; then
  work=${WS13_WORK:-/mnt/data/ws13-sim}
  cache=/mnt/data/ws11-fridge-monday/uv-cache
else
  work=${WS13_WORK:-$HOME/ws13-sim-data}
  cache=$work/uv-cache
fi
mkdir -p "$work"/{tmp,cache}
export UV_CACHE_DIR=$cache TMPDIR=$work/tmp XDG_CACHE_HOME=$work/cache
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LP_NUM_THREADS=2
exec uv run --no-project --with 'mujoco>=3.3,<4' --with numpy --with scipy --with pyyaml --with pillow --with trimesh --with rosbags --with mcap --with PyOpenGL --with opencv-python-headless python "$@"
