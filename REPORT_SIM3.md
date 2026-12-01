# WS13-SIM3 · Morning chair goals in the kitchen twin

**Yes.** The twin ran all five morning goals on the chair candidate builds.
Both dry runs on tue3 planned the front route. The speed-0.2 powered Standard
goal completed on tue3 `7e2f4c4` and tue4 `93f1679` with the door at
**88.16°**. The tue3 Plan 2 powered run completed at **87.82°**. The grip
held throughout all three pulls, as it did on real open-002. The real run
opened the door, with no independent final angle recorded.

Against real open-002, tue3 Standard took **24.36 s vs 35.44 s** before
first motion and **0.98 s vs 29.70 s** from release to the push path.
The twin reused the checked push route. The chair replanned. Plan 2
cut pre-motion wait to **10.66 s** and planner requests to **39 vs 80**
on tue3 Standard, with the same push placement.

## Chair build and profile

Each goal starts from a fresh plant with the open-002 recorded park, two
archived wrist masks and the 0.2-speed seal curve. The fits use live twin
depth. The graph also loads the recorded successful front-grasp seed, as
in SIM2. The exact raw goal files come from the morning set. The dry files
keep the model door closed and the arm stationary through planning.
The planner runs on the desktop, while the ROS graph and MuJoCo plant run
on muk. ROS uses the isolated domain 46.

The sim invokes the chair kit's `prepare.py --chair-hook --report-checks
--base-motion off --grasp-front --stage-viz --terminal-steps` and
adds `--plan1 2` only for the Plan 2 pair. The staged simulation applies
the taped geometry used for the recorded chair run and enables execution
inside the isolated graph. Each goal's `execute` field controls dry versus
powered. The native Jetson images, live SAM 3, physical driver and
on-chair timing remain outside the simulation. All supplied candidate
source files and chair goal files were read from the specified revisions and
read-only main checkout.

The standard route uses a +25° front grasp, hand up, 8 cm line-up,
45° held pull, release and in-place push with the hand 30 cm from the pin,
fingers along the door and tool Y up. The checked push aims for 90° and
withdraws to 10 cm clearance. All five selected this route, as did the
real run. Plan 2 chose that push placement on the first try. The other
preflights searched alternatives and logged IK failures before finding it.
The two builds' Standard parameter YAML files were byte-identical. Tue4
kept its new Hook controls at their source defaults (firm segment 0°,
relax limit 13 N, default line-up selector 0 m). The Standard profile
selected no Hook motion.

The first powered attempt lost the planner peer during preflight when
`ws11-rev12-dds-tue3` appeared. The action refused before motion and the
twin stayed at 0°. A previous planner startup also stopped when
`ws11-rev12-applied-tue3` appeared. The coordinator confirmed the
`ws11-rev12-*` jobs were CPU-only tests. The exclusive monitor continued
checking other WS11 containers and unexpected GPU jobs. These interruptions
spanned about three minutes, from 05:23 to the 05:26 EST retry.

## Measurements beside real open-002

| Measurement | Chair open-002 | tue3 Std dry | tue3 Std powered | tue3 Plan 2 dry | tue3 Plan 2 powered | tue4 Std powered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Accepted preflight plans | 16 | 16 | 16 | 2 | 2 | 16 |
| All planner requests | 152 | 79 | 80 | 36 | 39 | 80 |
| Preflight collision-world pushes | 68 | 68 | 68 | 33 | 33 | 68 |
| Failures in node log | 24 pose, 5 blend | 12 pose, 2 blend | 12 pose, 2 blend | 0 | 2 blend | 12 pose, 2 blend |
| Initial observation, s | 2.54 | 0.17 | 0.17 | 0.18 | 0.17 | 0.17 |
| Preflight search, s | 32.26 | 26.73 | 23.86 | 10.64 | 10.17 | 23.02 |
| Position approach, s | 22.70 | — | 22.40 | — | 22.41 | 22.07 |
| Jaw close, s | 1.22 | — | 0.87 | — | 0.85 | 0.89 |
| Impedance pull, s | 23.21 | — | 23.65 | — | 23.64 | 24.01 |
| Release, s | 1.75 | — | 1.74 | — | 1.79 | 1.82 |
| Reentry planning, s | 28.90 | — | 0.00 | — | 0.00 | 0.00 |
| Back-off, round door, push, s | 71.08 | — | 65.01 | — | 64.53 | 64.77 |
| Before first motion, s | 35.44 | — | 24.36 | — | 10.66 | 23.52 |
| Between release and push route, s | 29.70 | — | 0.98 | — | 1.40 | 1.37 |
| Action elapsed, s | 186.38 | 27.56 | 139.41 | 11.32 | 125.69 | 138.84 |
| Tangential seal peak, N | 26.07 | — | 24.70 | — | 24.70 | 24.58 |
| Grip through the held pull | Held, jaw 0.707 | — | Held, jaw 0.735 | — | Held, jaw 0.735 | Held, jaw 0.735 |
| Door angle at result | Opened, angle unmeasured | 0.00° | 88.16° | 0.00° | 87.82° | 88.16° |

Planner requests count the timing spans ending in `/planner_request`.
Failure counts come from the node log and include failed alternatives
within a successful run. Plan 2's two powered blend failures were
recovered by the node. The capability reports the observed held pull at
45.2° and a completed push path targeted at 90°. The independent final
angles in the table are MuJoCo hinge positions sampled when the action
returned. A dash marks a stage that did not run or a quantity that
could not be measured in dry mode.

The twin seal numbers are the peak opening-direction hand-to-door contact
force, with a 51 ms moving mean during the first seal traversal. The real
26.07 N came from REPLAY1's baseline-corrected wrist wrench at 1.72°.
The twin's seal torque came from that calibration (9.69 N·m), so the
comparable contact force is a consistency check within the chosen plant.
The different wrist input and custom x86 runtime also limit any inference
about real on-chair timing. The real metrics source is
`ws11-fridge/replay1/cases/open-002.json` in the main checkout, with a
staged copy at `~/ws13-sim-data/replay1/cases/open-002.json`.

| Goal | Build | Run directory under `~/ws13-sim-data` |
| --- | --- | --- |
| `std-dry.json` | tue3 | `run.6iTd2REl` |
| `std-powered.json` | tue3 | `run.Qgwitu9Z` |
| `plan2-std-dry.json` | tue3 | `run.KbANnoFi` |
| `plan2-std-powered.json` | tue3 | `run.Bl7cdgJ1` |
| `std-powered.json` | tue4 | `run.knxGE1uw` |

Each run directory has the raw goal, rendered profile, effective ROS YAML,
action result including timings, logs, camera bag and plant contact trace.
The `play/` directory has the associated Foxglove exports.

## Dry stepped goal on tue3

The patched `ws11-fridge/viz1/step.py` in the main checkout was used
byte-for-byte. The sender and answer ran in separate terminal sessions in
the same isolated graph (`run.dyEzwerj`). T1 ran
`step.py open --no-prompt --stop-after look --params '{"swing_deg":45.0,"push_open":true,"chair_moved":false}'`.
T2 ran `step.py status`, checked the stage and token against the sender's
wait, then used the displayed `continue look <token>`. The stage display
advanced through the hinge model while the actual wait was at `look`.
The sender confirmed dry success with `executed: false`. Its VIZ search
summary counts 33 requests and includes joint-limit rejections. The
previous table counts the broader timing spans and logged failures on
the unstepped runs.

**T1 sender**

```text
goal: {"profile": "standard", "speed": 0.2, "drive_base": false, "base_moves": false, "swing_deg": 45.0, "push_open": true, "chair_moved": false, "execute": false, "stop_after": ["look"], "step_timeout_s": 600.0}

===    1.1 s  STOPPED after LOOK (goal 1-f36fd61979c496a981c52759f8cbcf56-9e794736be8b2670) ===
    arm at the look pose, jaws open, nothing has moved: stop, or cancel the goal
    looks_agree_cm: 0.0
    handle: [0.6871, 0.0377, 0.3107]
    yaw_deg: 0.3
    chair_advised_back_cm: 10.0
    chair_advised_left_cm: 7.0
    step.py continue look 1-f36fd61979c496a981c52759f8cbcf56-9e794736be8b2670   or   step.py stop look 1-f36fd61979c496a981c52759f8cbcf56-9e794736be8b2670

===   33.0 s  RESULT ===
  status: 0
  payload_json: {"executed": false, "note": "Plan OK: after the pull it lets go, backs off the handle and pushes the door open (no wheelchair move).", "runs_dir": "/run-ws13/data/runs", "push_final_angle_deg": 90.0}
  error_code:
  recoverable: False
  suggestions: []
33 planner requests, 24.0 s; 19 failed (6.7 s): ik_fail 12, joint_limit 5, validation 2; 50 answers reused
  n     t s   took stage kind   result     leg                                candidate -> verdict
  candidate tilt 25 deg, hand up, line-up 8 cm out, : 33 requests (19 failed), 24.0 s -> used
```

**T2 status and answer**

```text
stage 3 hinge and door model, 2.9 s in it, 3.8 s in the goal
   1 look                       from    0.6 s  0.3 s
   2 handle and door            from    0.9 s  0.0 s
   3 hinge and door model       from    0.9 s
  last line: hinge: handle + measured offset [0.1   0.365 0.   ] (door frame) = [0.789  0.4022 0.3107]
  WAITING after look: arm at the look pose, jaws open, nothing has moved: stop, or cancel the goal
  step.py continue look 1-f36fd61979c496a981c52759f8cbcf56-9e794736be8b2670   or   step.py stop look 1-f36fd61979c496a981c52759f8cbcf56-9e794736be8b2670
sent 'continue look 1-f36fd61979c496a981c52759f8cbcf56-9e794736be8b2670'; the displayed wait ended or changed. Check the action result.
```

## RAMMS station and room stills

One offscreen RAMMS Unreal Editor import of the SIM2 capture bundle produced
the three RGB stills. It used a disposable project copy under
`/mnt/data/ws13-sim/sim3-render` and a read-only warm shader cache. The
final run peaked at 3,987 MiB total GPU use, including the desktop session.
The earlier starts stopped at loader setup, cold shader compilation and a
relocated bundle path before producing any stills. The bundle launcher now
finds its job relative to the generated script.

| Photo and RAMMS capture | Size | Visible differences |
| --- | ---: | --- |
| [Fridge station](media/ramms-fridge.jpg) | 172 kB | The render has warmer, more uniform wood and less mottled grain. The dark door reads slightly lighter and smoother. |
| [Microwave station](media/ramms-microwave.jpg) | 188 kB | The cream housing is close by eye. The rendered window is much more opaque, the cavity brighter, and the backsplash softer and bluer. Reflections on the chrome and glass are simplified. |
| [Whole set](media/ramms-whole.jpg) | 160 kB | The available real scene-camera crop shows both stations. The RAMMS overview also shows the chair and provisional room. The real view has lab fixtures and countertop objects absent from the model. |

Cabinet stain and grain, the fridge's black finish and handle tape,
microwave cream, bezel, smoked glass, chrome and tape, butcher-block counter,
backsplash, floor and wall pigments, and chair upholstery, rubber and metal
are all set by eye. Gloss, reflectivity, lighting temperature and exposure
are approximate. Room dimensions and station-to-station placement remain
provisional. The whole-set pair uses two distinct viewpoints and cannot
validate room placement. These stills exercise station RGB capture. Camera
depth readback and live perception with RAMMS remain untested here.

## Durable data on muk

Moved 16 GiB from the two WS13 scratch roots into `~/ws13-sim-data`,
including 8.8 GiB of recordings, the Foxglove exports and the 2.7 GiB
staged stack. The model, RAMMS manifests and planner socket settings now
refer to the durable root. The older logs retain their original path text.
`WS13_WORK` is the data root override. Both old WS13 roots in `/tmp`
were absent after verification.

With `WS13_WORK` unset, `sim list` reported all six recordings as
`ready`. `sim play open-004` regenerated the comparison at the new
location and printed:

```text
Node arm log alignment: -94 ms (tool RMS 0.2 mm)
VIZ1 stages: 20261201_013230_open-stage.mcap, clock adjustment -5 h
Foxglove → Open local file → /home/swapnil/ws13-sim-data/play/20261201_013230_open-955563b7185b.mcap
Foxglove → Layouts → Import from file → /home/swapnil/ws13-sim-data/play/20261201_013230_open-955563b7185b.json
```

The layout JSON parsed and the exported MCAP passed CRC validation across
4,881 messages on 15 channels. Each wrist view had 100 frames and each
scene view had 103. The relocated stack passed CPU readiness and a second
tue3 Plan 2 dry open with the default `desktop` planner setting. That
one-command dry run chose the same 45° front route, with the plant at
0.00° at result. Verification used the mounted home filesystem during
the existing boot.

## Process cleanup

Every candidate and the dry step ran on a fresh isolated graph on muk.
Each GPU launch was preceded by `nvidia-smi`, `free -g` and `docker ps`.
The desktop planner peaked at 1,200 MiB sampled process usage. Its
launcher was stopped after each run, including the final post-move dry
run. The RAMMS editor ran only during the separate render window.

Both hosts were checked with `pgrep` and `docker ps` after the runs and
again at the end. No task-started planner, tunnel, UnrealEditor,
ShaderCompileWorker, render_physics.py, simulated device, camera or ROS
container remained. Per-run logs, untrimmed step transcripts, cleanup
checks and the three raw RGB captures are under
`~/ws13-sim-data/sim3/evidence/` on muk.
