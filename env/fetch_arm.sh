#!/usr/bin/env bash
# Fetch the Kinova Gen3 and Robotiq 2F-85 models from MuJoCo Menagerie at a pinned commit and
# compose them into third_party/gen3_2f85/gen3_2f85_fixed.xml, the arm model env/generate.py reads.
#   kinova_gen3:  BSD-3-Clause (Kinova inc.),  robotiq_2f85: BSD-2-Clause (ROS-Industrial)
# See the LICENSE files under third_party/mujoco_menagerie/ after fetching.
set -euo pipefail
MENAGERIE_COMMIT=0059d4335f8156206f63a35662313385f7ad6d74  # 2026-10-07, before #315 retuned the Gen3 joints
root=$(cd "$(dirname "$0")/.." && pwd)
men=$root/third_party/mujoco_menagerie
if [[ ! -d $men/.git ]]; then
  git clone -q --filter=blob:none --no-checkout https://github.com/google-deepmind/mujoco_menagerie.git "$men"
fi
git -C "$men" sparse-checkout set --no-cone /kinova_gen3 /robotiq_2f85 /LICENSE
git -C "$men" fetch -q --filter=blob:none origin "$MENAGERIE_COMMIT"
git -C "$men" -c advice.detachedHead=false checkout -q "$MENAGERIE_COMMIT"
cd "$root"
# mujoco 3.10.0 writes the attached gripper without a <frame>, as in the RAMMS asset tree.
MUJOCO_MENAGERIE_DIR=$men RAMMS_MUJOCO_OUTDIR=$root/third_party/gen3_2f85 \
  uv run --no-project --with mujoco==3.10.0 python env/compose_gen3_2f85.py
