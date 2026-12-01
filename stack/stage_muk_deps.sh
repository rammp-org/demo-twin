#!/usr/bin/env bash
# Build the missing Humble / Python runtime under the stack staging area on muk.
set -euo pipefail
stage=${WS13_STACK_STAGE:-${WS13_WORK:-$HOME/ws13-sim-data}/stack}
mkdir -p "$stage/runtime/"{deps,python}
image=${WS13_ROS_IMAGE:-rammp-arm-test:dev}
name="ws13-stack-deps-$$"
trap 'docker stop -t 2 "$name" >/dev/null 2>&1 || true' EXIT
trap 'exit 143' TERM INT HUP
nice -n 10 docker run --rm --pull never --name "$name" --cpus 2 --memory 5g \
    -e HOME=/tmp -e "STAGE_UID=$(id -u)" -e "STAGE_GID=$(id -g)" -v "$stage/runtime/deps:/deps" -v "$stage/runtime/python:/python" \
    --entrypoint bash "$image" -ec '
trap '"'"'chown -R "$STAGE_UID:$STAGE_GID" /deps /python'"'"' EXIT
apt-get update -qq
apt-get -y --download-only install ros-humble-diagnostic-updater ros-humble-cv-bridge
for deb in /var/cache/apt/archives/*.deb; do dpkg-deb -x "$deb" /deps; done
python3 -m pip install --no-cache-dir --target /python "numpy==1.26.4" "setuptools<80" \
    "open3d==0.19.0" "opencv-python-headless==4.11.0.86"
PYTHONPATH=/python python3 -c "import open3d, cv2; print(open3d.__version__, cv2.__version__)"
'
docker ps --format '{{.Names}}'
pgrep -af '[r]ender_physics.py|[U]nrealEditor' || true
