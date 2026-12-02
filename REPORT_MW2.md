# WS13-MW2 | Checked microwave hook open

**The complete checked 60° microwave hook planned and ran in the twin from two parks at the 623 mm December 1 mount height and the same two parks at the 572.4 mm nominal height.** The smallest powered mesh clearance from finger to face was **12.64 mm**. All four actions approached, pulled firmly to 8°, regrasped lightly, pulled to release, withdrew 50 mm, and finished at home. Kinematic replay of the preflight trajectories reached **59.98–60.00°**. The powered traces had clearance to the door face, countertop, counter case, microwave shell and modeled chair.

## Checks at the shallow bar

The microwave profile uses a centred insertion, 5° tool tilt, 12° end lag and a **5 mm minimum face clearance**. Its window uses a finite door face and conservative tool-frame boxes around the 2F-85 links and pads throughout the jaw stroke. The node checks the straight approach, both pull trajectories and the withdrawal, including interpolated joint states. It checks the gripper at the measured grasp, regrasp and release poses as well. The bounds subtract 2.5 mm between samples. In the four successful preflights, the analytic lower bound during the swing was 6.40–6.42 mm. The mesh distances below are independent MuJoCo measurements.

The node preserves cuRobo's cabinet, shell, countertop, counter case, chair and self-collision checks. The door stays padded outside the small hand window. Gen3 arm link spheres also check the whole slab at the inferred door angle with the existing 20 mm obstacle padding and 5 mm sphere buffer. The 2F-85 envelope supplies the face check inside the window. The normal fridge settings retain their original path and padded proxy. The opt-in model is specific to the Gen1.5 arm and Robotiq 2F-85.

Withdrawal uses a fixed door angle from the final `hand_angle` reading before the jaws open. The node preflights the 50 mm withdrawal and the configured Gen1.5 home coordinates with all obstacles, including the handle, in the home scene. In powered execution it rechecks both motions from the actual released wrist pose against the saved release angle. The final pull and withdrawal use the same analytic gate if the wrist settles and needs a replan.

The staged twin had the earlier chair survey box `chair_seat_scan_05`. Its front was 72 mm too far forward and it overlapped the upper arm by 6.73 mm at home. The December 1 Gen1.5 planner configuration already replaced this box with a measured armrest pad and an estimated support bracket. The microwave case builder now uses those same physical dimensions for the pad and bracket. The planner's chair layers are the deployed ones.

## Complete opens

The park is the **front of the closed bar** in `arm_mount` in metres. Every action used speed 0.3 and a grasp 35 mm above the bar midpoint. The clearance columns are minima on the **powered** traces, sampled every five cyclic states. The joint margin is the smallest margin to a bounded J2/J4/J6 stop. First motion is the time from node action entry to the first sampled arm joint moving by 0.1°, measured at about 25 Hz. Planner counts give joint requests, pose requests and blends or validations, excluding world loads. Each preflight used 2 / 1 / 40. The powered requests include the release-state recheck.

| Mount | Bar front (m) | Target / lag | Grasp offset | Powered requests J / P / B | Finger / counter / case / shell (mm) | Joint margin | First motion | Replay final door angle |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 623 mm | [0.850, 0.150, 0.2634] | 60° / 12° | +35 mm | 3 / 1 / 43 | 12.85 / 127.96 / 60.97 / 43.73 | 13.48° | 8.87 s | 59.999° |
| 623 mm | [0.850, 0.200, 0.2634] | 60° / 12° | +35 mm | 3 / 1 / 43 | 12.64 / 127.98 / 61.03 / 43.72 | 13.48° | 9.03 s | 59.993° |
| 572.4 mm | [0.850, 0.150, 0.3140] | 60° / 12° | +35 mm | 3 / 1 / 43 | 13.02 / 127.92 / 61.01 / 43.72 | 13.48° | 10.79 s | 59.999° |
| 572.4 mm | [0.850, 0.200, 0.3140] | 60° / 12° | +35 mm | 3 / 1 / 43 | 13.08 / 127.93 / 61.06 / 43.73 | 12.59° | 9.40 s | 59.984° |

The four powered actions finished in 53.9–57.1 s. The node read 59.9° from the hand before release in every run. The free twin hinges finished at 75.05°, 75.18°, 73.68° and 75.12° in table order after drifting while the arm withdrew and went home. The replay uses the checked production joints and the angle inferred from the held point, then holds that angle through release and home. In replay, finger-to-face clearance was 12.82–12.84 mm. Home joint error was below 0.001° in the powered traces. Arm-to-chair mesh clearance was 38.76 mm in both kinds of runs. The contacts were the intended pad-to-bar pinch and the inherited door-frame-to-shell overlap described in MW1. The production node ran with the same nominal observation injection as MW1, so the timing and placement results depend on accurate station registration.

The closure trace is low-confidence for hardware. In all four runs the twin reported 0.823 after firm grasp, about 0.796 after the light regrasp and 0.796 at release. The twin under-reported grip retention on the known-good real fridge hook. It also has a free hinge and omits the microwave's latch breakaway load. The user confirmed that pulling this microwave's bar opens it and that the body will be bolted to the counter. Before powered use, confirm the bolts are installed and measure the rear gap at the chosen grasp height and the force needed to break the latch. [Powered actions, checked replay and mesh traces](mw2/powered-results.json)

## Parking range

The registered MW1 grid has X 0.60–0.85 m and Y 0.10–0.35 m at 50 mm steps. Each case began from the same Gen1.5 look joints and used the centred bite, +35 mm grasp and 12° lag. The **60° target passed at 9 of 36 parks**. The **75° target passed at 0 of 36 parks** with that profile. At 75°, nine cases refused the approach and 23 hit the J6 guard in the swing. The other four refused local swing IK or the joint-step guard. The passing 60° parks had these X/Y values. [All 72 registered-grid results](mw2/registered-grid.json)

| X (m) | Passing Y (m) at 60° |
| ---: | --- |
| 0.700 | 0.200 |
| 0.750 | 0.150, 0.200 |
| 0.800 | 0.100, 0.150, 0.200 |
| 0.850 | 0.100, 0.150, 0.200 |

At the first powered park all nine 10 mm-spaced fine-grid points passed, covering X 0.840–0.860 m and Y 0.140–0.160 m. This supports a ±10 mm parking target at the registered height and square yaw. Run the dry plan at the actual stop. [Fine-grid cases](mw2/local-parks.json)

## Tests and transfer

- Final fridge regression suite `-k fridge tests/arm` reported **376 passed, 14 skipped**. The microwave UI and door-planning suites reported **57 passed**.
- All **30 focused hook tests** passed, including five new cases for positive clearance, rejection between sampled endpoints, rejection before motion with fingertip contact, a fixed withdrawal angle, and the padded non-hand check. The earlier fixture assertions stayed the same. The tests ran in `rammp-arm-test:dev` with 4 CPUs and 8 GB.
- The capability commit is `5910a37` on `ws11/mw1`. The verified incremental handoff is `/mnt/data/ws11-fridge-monday/chair-transfer-20261201/ws11-mw2-5910a37.bundle`, based on MW1 `87eb835`. [Operator card](mw1/CARD.md)

The desktop planner peak sampled GPU allocation was 1,178 MiB. The launcher checked capacity before starting each peer. Final process and container checks on the desktop and Muk found no remaining MW2 jobs.

## Reproduce

The [single-case launcher](mw1/run_case.sh) accepts `hook` for a powered twin action and `hook-dry` for dry preflight. `today` selects the 623 mm build and `nominal` selects the 572.4 mm build. Use the GPU-host socket configuration from the [stack guide](stack/README.md) and the isolated microwave paths. The observation, validated trajectory and driven trace live in the per-case Muk run directory. The [replay tool](mw2/replay.py) checks the saved preflight and can measure the driven trace with `--powered`.

```sh
ws13-sim/mw1/run_case.sh "$GPU_HOST_CONFIG" mw2-power-today-a .85 .15 0 .035 hook 60 12 today
ws13-sim/mw2/grid.sh "$GPU_HOST_CONFIG"
```
