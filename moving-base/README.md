# Moving-base twin (STUNE1, 2026-12-02)

A copy of the twin, made for the base+arm fridge close, in which the chair base can be driven. It lives on muk as
`~/ws13-sim-stune1` (data in `~/ws13-sim-data-stune1`). The original files are in this folder exactly as they were
in `/mnt/data/ws11-fridge-stune1/twin/` on the desktop. They have not been merged into `stack/` or `bin/` yet.

- `orig/`: the files as they were in SCLOSE1's twin clone. `src/`: the same files with the moving base added. That
  clone differs from `main` in a few places: ROS domain 62 instead of 46, `sclose1-stack-*` instead of `ws13-stack-*`
  graph names, and SCLOSE2's friction faults in `calibrated_device.py`. `orig/ros_peers.py` is identical to
  `stack/ros_peers.py`.
- What it does: the chair body is a MuJoCo mocap driven by the commanded base twist, with a first-order lag of 0.25 s
  and no odometry noise. `ros_peers` simulates the MIB (IDLE/AUTONOMOUS on DriveCommand) and publishes `/base/odom`.
  The TF odom->base_link and the camera renders stay parked.
- Helpers: `up.sh CASE`; `tx.sh SCRIPT ARGS` runs a chair script inside the stack container; `trial.sh CASE PLAN ARGS`;
  `make_case.py` aligns the twin door with a chair look (prepush JSON). It is CPU-only, with no cuRobo.
- It reproduced the chair's 12-02 line push: the door was left at 15.5 deg in the twin, about 15 deg on the real chair.
