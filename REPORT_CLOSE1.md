# WS13 CLOSE1 · Fridge close from the post-hook park

The parked outer-face push on `db50559` shut the twin from 94° at tonight's nominal park at all three cabinet setbacks. Across the complete sweep, **222 of 243 cases seated at 0° and verified closure**. The remaining 21 refused before motion. Every case ended at home, with zero arm contacts outside the door slab. Nominal closes took 37.3–39.1 s including planning and depth confirmation, above the 30 s aim. Real closing force, hinge friction, cabinet placement and seal engagement remain unvalidated.

The existing close returned success at both parks with the door still open. It left the arm at the push retreat pose.

## Existing close on 6e1567b

Both starts used the measured home joints and open jaws, with the twin door at 94°. The 12:45 park used the `open-102` look [0.743, 0.039, 0.247] m, inward yaw +2.6°. Tonight's park used [0.760, −0.065, 0.365] m, inward yaw −3.5°. The mount heights inferred from the taped bar midpoint were 0.623 m and 0.505 m respectively. The close received the saved planner door geometry at each corresponding park, with the cabinet bay and 40 mm directed inflation. The manual seed emulates the saved state of the open. The base remained parked and relocalization was disabled. The physical cabinet used the zero-setback model and the planner used the measured armrest and exact joint goals from deployments dev `6d39293`.

| Park | Selected plan | Planner requests | Wall time, goal to result | Physical contact pairs during the motion | Measured end |
| --- | --- | --- | --- | --- | --- |
| Tonight | Push starts 128° round the hinge, at radius 45 cm, z 0.420 m, +45° hand turn and 45° down. Push 48° round, then withdraw. | 11 joint, 9 pose, 5 blend. 20 free-space plans and 3 local-leg attempts in the node summary. | About 166 s, including 34 s of execution. | Left coupler on the bar. Legacy twin armrest box intersected the arm already at home. | 48.96°, maximum joint error from home 58.10°. |
| 12:45 | Push starts 112° round the hinge, radius 50 cm, z 0.452 m, +45° hand turn. Push 45° round, then withdraw. | 5 joint, 4 pose, 6 blend. 9 free-space plans and 4 local-leg attempts in the node summary. | About 50 s, including 20 s of execution. | Left follower, coupler and pad on the slab. Same legacy armrest intersection at home. | 50.82°, maximum joint error from home 47.68°. |

The cyclic trace replay found no arm contact with the cabinet, strips or fridge body in these two runs. The twin model still contained the legacy `chair_seat_scan_05` box, which intersected the upper arm by up to 6.7 mm at the start. The revised planner seat had already removed this overlap in its collision model. Contact and angle are measurements from the twin. Push start and target angles, clearances in the cuRobo world, and action success are planner or controller results.

Starting from the default 45° target, the legacy close relies on continued door motion after the hand withdraws. The twin applies Coulomb hinge friction and a narrow, triangular closing torque near the stop, based on the measured opening force curve. These baseline runs used the staged 0.6× plant calibration (1.75 N·m Coulomb friction, 14.81 N·m restoring torque peak at 2.53°, zero beyond 3.31°). The door never reached that range. The model has no separately calibrated latch, closing-force curve or magnetic-seal hysteresis. The 26–40 N measured to break the real seal on opening gives no validated closing threshold.

The run directories on muk are `~/ws13-sim-data-close/run.FtakJJoN` and `~/ws13-sim-data-close/run.MsM2kSy5`. They contain the action logs and cyclic traces. The planner and graph were stopped after each baseline.

## Parked outer-face push

`ws11/close1` adds the opt-in `parked_face_push` to the existing close action. It approaches the outside with the open, empty hand clear of the bar, follows the outside face to zero, withdraws straight out and returns to the exact measured initial joint configuration. The initial and return plans include the door and handle. The press and withdrawal allow intended contact with the moving slab. The body and cab3 bay remain in every world, with the planner's measured chair layers. The physical twin also uses the revised deployments armrest proxy for these trials.

At tonight's nominal park, speed 0.3, the selected push was 32 cm from the hinge, at arm-mount height 0.645 m, with a 20° nose-down tool facing into the closed fridge. It used two joint plans, two contact-path legs, and three blend validation requests. The node reported 3.1 s of preflight and 30.3 s of planned motion. The physical hinge settled at 0.000° and stayed there for the remainder of the trace. Maximum terminal joint error from home was 0.00003°. The measured door contacts were on the slab with the coupler, follower and pads. No arm contact with the cabinet, front strips, body or chair was observed in the cycle trace. This result is in `~/ws13-sim-data-close/run.KZLvDR35`.

The first prototype used the re-registered midday door model. With the geometry actually saved by the Hook Open, it selected a lower contact pose and left the door at 4.02°. The new depth verifier reported `close_unverified`, measuring +4.01° and a 32 mm free-edge offset in `run.j7h1sUBG`. Refining the approach joints and subdividing the entry to contact recovered the upper placement. The final motion also turns oblique fallback pushes toward the closed-face normal as they finish.

The final build with the saved Hook geometry used two joint plans and three blend requests at the nominal park. The plan ran 31.7 s of motion. Both post-close bursts measured +0.97° and +6 mm relative to the model plane, with 12 of 12 patches supported. The ground truth hinge was 0.000° and home error was below 0.001°. The full cyclic trace contains only the four intended gripper-to-slab pairs. See `~/ws13-sim-data-close/run.w1CYywgj`.

After withdrawal and return, the parked close checks the actual arm joints and uses two independent bursts of four fresh fixed-scene RGB-D frames. It fits the door face in a 4-by-3 patch grid that excludes edges and requires depth coverage near both ends. A patch contributes its median depth and must appear in at least two frames of each burst. Both fits require residuals at most 10 mm, angle within 2° and projected free-edge offset within 15 mm. A powered parked Hook Open can record the closed patch offsets before it moves, so the close can compare against the observed closed face rather than the nominal plane. Missing coverage or a mismatch after the motion returns `close_unverified`. Success records the closed state, and the old starting angle is cleared when powered close begins. This measures geometric closure after release. The physical seal and holding force need a separate observation.

Three archived pre-open scene views from chair run 126 produced two usable views for a closed reference. Two disjoint bursts of four held-out views of the closed door passed against that reference. Their angles were −0.44° and −1.82°, with free-edge offsets −0.5 and −4.5 mm. Individual views were noisy and intermittently lacked coverage. Three archived views after the open and home had insufficient closed-face coverage and were rejected. This exercises closure verification on real camera data, with the closed observations taken before the open. The real arm has yet to execute this close.

Static rendered twin depth also passed at 0° and was rejected at 2.5°, 4°, 49° and 51°. At 49° and 51° the expected closed face lacked depth coverage. At 4° the fit measured +4.00° and a 32 mm free-edge offset.

The exact dry goal checked the same path, with two joint plans and three blend requests in 3.73 s. It returned `executed:false`. The door stayed at 94° throughout the trace, and the arm stayed at home. See `run.HW0v4uJS`. [Operator card](close1/CARD.md)

## Complete robustness sweep

All 243 powered cases ran on `db50559`. The physical door started at 80°, 94° or 100° with the arm at home and empty jaws. Each angle and setback used the full 27-park grid across arm-mount handle x and y offsets of −3, 0 and +3 cm and inward yaw offsets of −3°, 0° and +3°. The planner started from the saved Hook geometry re-registered to each park and retained the 40 mm directed cab3 envelope throughout. The twin varied the physical door-face setback behind the cabinet strips by 0, 2 or 4 cm.

Seated means the final two seconds of the measured MuJoCo trace stayed within 0.25° of closed. Home means every measured joint finished within 1° of the home preset. Passing also requires successful scene-depth verification and no measured arm contact except with the outer slab. Contact was checked over the cyclic trace. [All 243 case outcomes](close1/sweep.csv)

| Setback (cm) | Start angle (deg) | Cases | Seated | Home | Unexpected arm contact | Passed | Refused before motion |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 80 | 27 | 27 | 27 | 0 | 27 | 0 |
| 0 | 94 | 27 | 26 | 27 | 0 | 26 | 1 |
| 0 | 100 | 27 | 21 | 27 | 0 | 21 | 6 |
| 2 | 80 | 27 | 27 | 27 | 0 | 27 | 0 |
| 2 | 94 | 27 | 26 | 27 | 0 | 26 | 1 |
| 2 | 100 | 27 | 21 | 27 | 0 | 21 | 6 |
| 4 | 80 | 27 | 27 | 27 | 0 | 27 | 0 |
| 4 | 94 | 27 | 26 | 27 | 0 | 26 | 1 |
| 4 | 100 | 27 | 21 | 27 | 0 | 21 | 6 |

The same seven angle-and-park combinations refused at each setback. The 94° refusal combined +3 cm x, +3 cm y and −3° yaw. The six 100° refusals clustered at negative yaw and positive y. Across all 21 refusals, 15 exhausted approach plans and six failed cuRobo validation of the press. These are planner refusals. The plant confirmed home and zero unexpected arm contact in all 21. A separate static check at the 4 cm setback detected the door trim touching the left stile from 98.5° to 100°. That contact was between the appliance and bay.

Verified runs took 30.24–52.00 s wall time, with a 36.40 s median. All 222 settled to less than 0.001° from closed and returned within 0.001° of home. At the unshifted 94° park, the 0, 2 and 4 cm cases finished in 39.07, 38.72 and 37.32 s.

## Hook Open round-trip boundary

The round trip did not reach Close on the standard twin. The first Hook grasp at 20 mm deeper read 0.989 closure and was refused as empty. Using the recorded look at the geometry boundary still read 0.983. The plant door reached only 1.4° and 2.4° during those pinches.

A physics-only 8 mm gripper setback made the recorded chair grasp and the twin grasp both hold in static replay. In the full twin stack it held through the firm pull and the regrip at 0.02, then slipped near the end. With the standard pad friction the plant ended at 88.51° and the node inferred 87.5°. Increasing pad friction from 0.16 to 0.25 in a sensitivity run moved that boundary to 89.83° in the plant and 88.9° in the node. Neither run reached home via a successful Hook Open. The controlled close trials seed the actual post-open conditions directly, with the real home joints and a door angle set in the plant.

On the chair the four Hook Opens that started with the 20 mm depth completed at about 93–94° and returned to home. Closure increased by about 0.009–0.013 across the light pull. The twin's depth sensitivity and late drift point to pad or bar geometry, jaw dynamics and contact friction as likely contributors. The grasp model does not reproduce the chair's grip reliably enough to qualify a round trip.

Round-trip run directories on muk are `run.7dlGfpt7`, `run.9Zakt1st`, `run.6yVK7X6n` and `run.84sF2yNJ`, beneath `~/ws13-sim-data-close`.

## Tests and transfer

On `db50559`, `rammp-arm-test:dev` ran `python3 -m pytest -q -p no:cacheprovider -k fridge tests/arm` on muk. The result was **382 passed, 14 skipped, 68 deselected**. The added checks cover a cabinet-aware checked return, refusal for a changed park or missing bay, missing depth, 5° and the 49°/51° failure cases, and correction of a biased scene depth using the pre-open reference.

The thin bundle `ws11-close1-db50559.bundle` verifies against prerequisite `6e1567b`. It is staged with the operator script and exact goals in `/mnt/data/ws11-fridge-monday/chair-transfer-20261201/`. [Operator card](close1/CARD.md)

The experiments used separate muk roots `~/ws13-sim-close` and `~/ws13-sim-data-close`, a localhost-only ROS domain 46, and one desktop planner per powered case. The host retains model paths, the node's action and planning logs, goal status, and physics-rate arm and door traces. The test slices and graph were pinned to separate CPU sets. During an early pilot interruption, an incorrect pause check briefly allowed a second CLOSE1 planner to start. It was stopped, and the runner now locks the desktop planner and checks for leftover containers before launch, confirms the forwarded socket, and serializes the muk graph.

The final cleanup check found no CLOSE1 runner, tunnel or container on either host. Desktop CLOSE1 artifacts used 1.2 GB. No chair or Jetson commands were issued.
