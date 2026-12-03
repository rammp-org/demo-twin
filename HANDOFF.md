# Handoff to Alex: the RAMMS simulation twin (demo-twin repo, as of 2026-12-02 23:10 EST)

You'd be taking over the **simulation twin** workstream of the RAMMS fridge/microwave sprint. Other owners work on the
other workstreams; this note covers what the twin is, where it stands, what's open and the rules. Everything below
was checked on 12-02 between 16:44 and 16:50 unless marked *(from the brief, not re-checked)*.

## 0. This repo
- `main` is the `ws13-sim/` folder of the internal `ramms-manipulation` repo, branch `sim/env`, with its history kept
  (44 commits). Paths in `README.md` and the reports that start with `ws13-sim/` now start at this repo's root.
- The `microwave` branch is `ws13-sim/` from branch `sim/mw` (24 more commits, with GRIP1's mount fix `53a5e44` and
  `REPORT_MW1..3`).
- `moving-base/` holds the drivable-base twin from STUNE1, not merged yet; see its README.
- This repo has the twin only. The production Kinova driver, the fridge capability node, cuRobo (RAMMP-CuRobo) and
  RAMMS live in their own repos; `stack/README.md` says which images and checkouts the stack composes.
- Not in here yet: SCLOSE2's twin changes. They live in muk `~/ws13-sim-sclose1`, and its report is
  `/mnt/data/ws11-fridge-sclose1/REPORT.md` on the desktop.
- The desktop worktrees `/mnt/data/atdev-muk/ramms-manipulation-sim{,-mw}` are where the history came from. Until the
  user says this repo replaces them, treat them as read-only.

## 1. What the twin is
- MuJoCo physics for the Gen1.5 chair, Kinova Gen3, Robotiq 2F-85, the mini-fridge in its cabinet bay, and the
  microwave station. It is driven by the **production** Kinova driver (through its sim transport) and the
  **production** fridge capability node. cuRobo plans on the desktop GPU, and RAMMS (Unreal) renders camera images and
  videos.
- Code (desktop `/mnt/data/atdev-muk/`):
  - `ramms-manipulation-sim`, branch `sim/env`, folder `ws13-sim/`. `README.md` there covers generating,
    launching, playback and rendering. Reports, in reading order: `REPORT_SIM1..5` (building it, reproducing the 12-01
    collision, cabinet-aware open), `REPORT_GRIP1` (gripper geometry and grip), `REPORT_CLOSE1..3` (twin use for the
    close).
  - `ramms-manipulation-sim-mw`, branch `sim/mw`: the microwave variant. Reports `REPORT_MW1..3`.
- Runs on **muk** (`unset SSH_AUTH_SOCK; ssh muk`; 48 cores, 125 GB RAM; 1.1 TB free in `~`, checked). Each worker
  gets its own clone `~/ws13-sim-<name>`, its own data dir `~/ws13-sim-data-<name>`, its own `ROS_DOMAIN_ID` and one
  cuRobo planner on the desktop GPU.

## 2. How far to trust it
- **Trusted:** reach, clearance (physical meshes), joint limits, planning outcomes, timing.
- **Grip, not trusted for comparisons:** GRIP1 corrected the physical gripper. The chassis had been 10.8 mm too far
  from the flange; the bar section is 19.04 x 25.40 mm. GRIP1's opt-in contact profile (pad friction 0.30, a trial
  value) holds the three real 20 mm hook opens. But it also *holds* the two real 12 mm **slips**, which is a false
  hold. Until that is fixed, twin grip results are not evidence about the real grip.
- **Door:** hinge friction and gasket are calibrated to 0.6x of a measured opening-force curve. The real gasket's
  capture range is unknown. The microwave twin has a free hinge and no latch, so it says nothing about the latch load.
- **Driver:** the twin normally runs core `69f8086`, the version on the chair. That version has the **stale-hold
  defect**: after a failed read it commands a cached posture. Twin builds from the fix branch (PR #128) exist; see
  `/mnt/data/ws11-fridge-drv1/build-twin.sh` and `REPORT.md`.

## 3. Current state (checked 16:44–16:50)
- **Nobody is using the twin right now.** No MuJoCo/ROS twin processes are running on muk. SCLOSE2 (close) reported at
  13:29 (`/mnt/data/ws11-fridge-sclose1/REPORT.md`) and MW3 (microwave) at 12:41 (`ws13-sim/REPORT_MW3.md` in -sim-mw).
  The only live Orca worker on the whole project is a finished Codex worker of the cuRobo owner.
- **GRIP1's geometry is now in `sim/mw`:** commit `53a5e44` is on `sim/mw`. MW3 ran with both stock and GRIP1 contacts.
  The "port GRIP1 into sim/mw" part of the canonical-twin item is therefore done. Merging `sim/env` and `sim/mw` into
  one reference is not.
- **Driver PR #128 is still OPEN** (last updated 12-02 13:33 UTC), so the twin default is still `69f8086`.
- On 12-02 at about 23:00, with the user's yes, three stale Claude workers on muk were **stopped**. They had been
  running for 4+ days in old kinova-gen3-driver and kinova-gen3-ros2 Orca workspaces under `~/orca/workspaces`, and
  had nothing to do with the twin.
- A newer twin variant exists: STUNE1's moving-base copy in muk `~/ws13-sim-stune1`. Its sources are in `moving-base/`.
- **Twin disk use on muk** (`du`, checked), about 176 GB in total:

  | Path | Size | Status |
  | --- | --- | --- |
  | `ws13-sim-data-close` | 66 G | CLOSE3, retired |
  | `ws13-sim-data` | 48 G | base twin data |
  | `ws13-sim-data-grip1` | 11 G | GRIP1, finished |
  | `ws13-sim-data-yaw` | 8.5 G | finished |
  | `ws13-sim-park1` (clone) | 6.3 G | finished |
  | `ws13-sim-data-hold`, `-hold3`, `-drv1` | 6.1 / 5.7 / 6.0 G | finished |
  | `ws13-sim-data-mw`, `-sclose1` | 4.5 / 4.3 G | MW3 / SCLOSE2, reports in |
  | clones `ws13-sim`, `-hold`, `-hold3`, `-yaw`, `-grip1`, `-sclose1`, `-close`, `-drv1`, `-mw` | 0.8–1.5 G each | |

  **Nothing has been deleted.** Every deletion on muk needs the user's explicit yes.

## 4. Open work (proposed to the user at 10:47; no answer yet)
1. **Grip fidelity:** reproduce the two real 12 mm slips so the contact model stops giving false holds. This is
   blocked on the user's caliper measurements of the fitted fingertips (`/mnt/data/ws11-fridge-geom1/REPORT.md`,
   "Ten minutes with a caliper"). The microwave owner asked for the same measurements: tip length is known only to
   ±8 mm.
2. **One canonical twin** (proposed as the first item): GRIP1 is already in `sim/mw`. Left to do: one reference
   branch/clone on muk, and a pruning list of the table above for the user to approve. With both other workers done,
   this can start now.
3. **PR #128 driver as the twin default:** do this once #128 merges.
4. **Serve the other owners:** you own `ws13-sim/env`, the launch tooling and muk. Other owners' workers use their own
   clones and don't change `env/`. Coming up: the close owner plans an independent review and a RAMMS video after the
   close report, and the microwave owner may want twin runs once the real microwave measurements are in.

## 5. Rules (from the user, all in force)
- **Only verified claims.** Say whether something was measured on the arm, measured in the twin, or is the planner's
  belief.
- **Real chair** (Jetson `snorlax`, reached as `ssh muk 'ssh snorlax'`): nothing is launched or moved without the
  user's say-so. Read-only checks and staging new files are fine.
- **At most 3 live workers across all owners.** Check `~/.orca/cli/bin/orca orchestration worker-list` first. Claude
  workers use `--model claude-opus-5-5` until Dec 7 23:00 EST.
- **Every worker spec** (in `/mnt/data/ws11-fridge-monday/specs/`) needs:
  - hard resource limits;
  - test containers run with `--network none --cpus 4 --memory 8g`;
  - all three suites: `-k fridge tests/arm`, `capabilities/fridge/test`, `capability_engine/test`;
  - nothing written under `/home` on the desktop (under 5 GB free);
  - one cuRobo planner per worker, GPU under 14 GB;
  - a check that nothing is left running at the end.
- **Pick an unused ROS domain.** Already used: 46, 47, 48, 50, 52, 53, 54–62.
- **Never touch `~/atdev/ramms-sim`.** RAMMS renders follow `/mnt/data/ws11-fridge-vid1/README.md`: one Unreal editor
  in a 24 GiB systemd-run scope, read-only project, private network, output under `/mnt/data`. Videos go to the user in
  real time at ≥15 fps.
- **Pushing:** only to the PR branches named in `handoff/prs.md` and `handoff/driver.md`. Workers don't commit in the
  main workspace repo.
- **Status log:** short dated entries in `/mnt/data/atdev-muk/ramms-manipulation/STATUS.md`, with commit messages
  starting `check-in`.

## 6. Where the rest of the project stands (one line each; see `handoff/*.md` and STATUS.md)
- **Fridge close** (owner-close):
  - First real streaming close at 14:02: the door closed fully, but the robot's own "blocked" and "not closed" calls
    were false negatives.
  - Look and seated-check tuning (STUNE1) followed. Image C `fridge:ws11-stune1-7d80d92` is staged on snorlax and
    hasn't been run.
  - The Jetson rebooted at about 16:29 and the stack is down; someone else had a `gmsl-test-foxglove` container running
    on the chair.
- **Microwave hook open** (owner-microwave): MW3 says a 60° open is feasible in the twin and 75° isn't. Waiting on real
  measurements and the user's call on when to run the independent review.
- **cuRobo** (owner-curobo):
  - PR rammp-org/RAMMP-CuRobo#79 (result timeout) is open for the user's review. One CI failure also happens on
    unchanged dev.
  - #53 has been reworked to anonymous boxes that `/reset` clears (`e97738e`, local only).
- **Driver:** PR #128 (stale-hold fix) is open. The chair still runs `69f8086`.
- **Hook open on the real chair, PRs #78/#224:** briefed in `handoff/`, but no owner session is running.
