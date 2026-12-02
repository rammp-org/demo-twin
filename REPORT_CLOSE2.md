# WS13 CLOSE2 · Parked fridge close

| Review finding | Capability change | Twin evidence |
| --- | --- | --- |
| HIGH 1 · Moving panel and bar | `close_door.py:725`, `face_push_clearance.py:118`, `door_sweep.py:240`. Joint samples on all five independently retimed legs are checked against the panel and bar. The panel contact allowance covers open pads, followers and couplers inside a 220 × 200 mm patch with 20 mm maximum model overlap. The bar blocks all links. Cabinet, chair and self-collision checks remain in cuRobo. Independent swept checks cover the panel and bar against the bay, body and chair. | Nominal physical geometry replay at 0, 2 and 4 cm. See the per-link slab and bar table. |
| HIGH 2 · Load and stale geometry | `close_door.py:679`, `:821`, `:833`, `:865`, `close_verification.py:140`. Cap joint impedance, supervise its tracking and wrench, slow the release into the gasket capture region and check the deployed home, gripper, angle and bay from fresh feedback. | Nominal three setbacks, hinge-stop, shifted-chair, wrong-angle, and gasket sensitivity runs. |
| HIGH 3 · Cancel and recovery | `close_door.py:927`, `:947`, `node.py:1125`. Persist interruption before motion, refuse ordinary motion while interrupted and plan a checked recovery from the settled arm state using fresh door angle and a collision envelope. | Five phase-specific cancel injections and recovery outcomes. |
| HIGH 4 · Verification identity | `close_verification.py:74`, `:203`, `:237`, `:255`, `node.py:1457`. Final verification requires absolute closed-plane tolerances, a bar with three supported height sections, unobstructed depth and two independent bursts. A failed verification records unknown door state. | Rebound, occluder, and ajar injections plus closed depth observations. |

**Hold powered chair trials.** The three nominal closes seated on the original twin. All three finished **4.51–4.73° ajar** on the corrected hand and bar geometry and returned `close_unverified`. Checked recovery returned home after four canceled phases and refused during the sampled press interruptions. This is a candidate for a second independent review.

## Complete 243-case comparison on the original twin

The fixed build verified **15 of 243** cases, refused **189** before movement and returned `close_unverified` in **39** after movement. The baseline verified 222 and refused 21. All 21 previous refusals stayed refusals. The comparison uses the original physical hand mount and original printed-bar depth scaling, the same geometry used in the nominal, recovery and fault campaign below. The GRIP1 update was applied only after the last original-grid run. [All 243 case comparisons, exact refusal reasons and contact pairs](close2/sweep-comparison.csv)

| Setback | Initial angle | CLOSE1 verified | CLOSE2 verified | CLOSE2 refused before motion | CLOSE2 unverified after motion |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 cm | 80° | 27 | 9 | 1 | 17 |
| 0 cm | 94° | 26 | 6 | 3 | 18 |
| 0 cm | 100° | 21 | 0 | 23 | 4 |
| 2 cm | 80° | 27 | 0 | 27 | 0 |
| 2 cm | 94° | 26 | 0 | 27 | 0 |
| 2 cm | 100° | 21 | 0 | 27 | 0 |
| 4 cm | 80° | 27 | 0 | 27 | 0 |
| 4 cm | 94° | 26 | 0 | 27 | 0 |
| 4 cm | 100° | 21 | 0 | 27 | 0 |

Of the 168 new pre-motion refusals, 148 used the unchanged, mismatched saved bay at the 2 or 4 cm physical setback, 16 could not confirm the open door and bay in fresh depth at 0 cm, and four could not plan the checked approach or contact motion. The CSV records the reported reason for each. Across all cases, 182 refused on scene evidence and seven on planning. At the measured nominal park the two deeper fixtures also ran with a matching bay survey. Those calibrated runs are outside this grid.

The plant seated 48 doors at 0 cm. In 33 of those cases the arm withdrew, but the return gate could not locate the door and the arm held at stand-off. Six other powered cases returned home and reported `close_unverified` with the physical door still ajar. No action verified a door that the plant showed as ajar. All 54 attempts that moved the arm contacted the slab with both pads. The left coupler and follower also contacted in 43 cases each. The right coupler contacted in 11. No other arm contact pair appeared.

| Distribution of per-case cyclic peak force | Median | 90th | 95th | 99th | Maximum |
| --- | ---: | ---: | ---: | ---: | ---: |
| All 243 cases, including motionless refusals | 0.00 N | 10.20 N | 10.57 N | 16.17 N | 18.24 N |
| The 54 cases that moved | 10.16 N | 14.85 N | 16.09 N | 17.25 N | 18.24 N |

The original-geometry sweep passed the force criterion. Its placement and return-visibility limits substantially reduced usable coverage. The highest cyclic peak was in `d00-x-3-y-3-yaw-3-a100`, which left the physical door at 4.73° and reported `close_unverified`.

## Peak force and gasket behavior

The 1.5° commanded contact endpoint uses 320/50 N·m/rad joint stiffness caps and 39/9 N·m total torque clips across proximal/distal groups. The tracking caps are 0.055/0.10 rad. In the last 9° the speed fraction decreases to 0.14 of the contact cap. The tool path maintains at least 1 mm nominal clearance from the rigid closed-face plane in the last 10°. The contact guard stops on the driver's external-force estimate at 18 N or when its age exceeds 120 ms. The 18 N threshold leaves about 11 N above the estimate from the twin's 1.75 N·m running hinge friction at the shortest candidate lever. The three nominal peaks are physical measurements sampled at the 1 ms plant cycle.

The 30 N acceptance criterion is based on the approximately 26 N peak measured during hardware opening. It is a twin qualification target. The contact observer runs with 25 rad/s gain, corresponding to a 40 ms first-order time constant, and ROS publishes the wrench around 50 Hz. A short impact can be strongly attenuated or pass between publishes. In early nominal runs, 76–87 N peaks lasted only a few plant cycles above 18 N at the rigid stop and the ROS wrench guard remained below its trip threshold. The capture motion avoids commanding preload into that rigid stop.

Controlled nominal runs start with the same saved door angle and matching surveyed bay profiles. The baseline sweep provided identical saved bay boxes across the three physical setbacks. The case-by-case comparison preserves those original inputs, including mismatched bay registrations at the deeper setbacks.

| Setback | Nominal twin run | Final hinge | Home joint error | Peak hand-to-door force |
| ---: | --- | ---: | ---: | ---: |
| 0 cm | `run.HFNJJrhl` | 0.000° | <0.001° | 9.19 N |
| 2 cm | `run.XzvqUPed` | 0.000° | <0.001° | 9.36 N |
| 4 cm | `run.w27isi1H` | 0.000° | <0.001° | 9.34 N |

All three verified over two independent depth bursts. Physical contact pairs were the left coupler, left follower, and both distal pads with the slab. The nominal arm plan carried the tool along a 33 cm lever. [Per-link minimum distances to the physical slab and bar at 1 ms resolution](close2/nominal-clearance.csv). The closest bar distance across the three runs was 83.65 mm on approach. Slab overlap during the press peaked at 0.348 mm on the left coupler. The zero-setback repeat `run.MSCYbj3f` verified on the final close trajectory at 9.67 N. Exact dry goal `run.pWm6Wbqa` returned `executed:false`, holding home with the door at 94°.

The moving panel and bar are tested by separating axes between the angle-sampled boxes, with a half-step travel allowance. The modeled body mating check excludes a thickness-sized hinge strip and 2 mm rear seam. The bay and chair checks use the full moving slab. The collision proxy's 20 mm allowance covers distal pad, follower and coupler geometry at the pushing station. Only an interrupted unloading retreat can preserve a measured model overlap of up to 40 mm inside that patch, accounting for plane-angle uncertainty. It has to move away and end clear. In the zero-setback run the planned contact endpoint was 1.5° and the measured hinge was near 3.3° at withdrawal. The simulated restoring torque seated the released door. The angle read from the camera belongs to the planner's model. The angle, joint error, link clearance and force replayed from the MuJoCo cycle belong to the physical twin.

## GRIP1 geometry reruns

After completing the original 243-case sweep, I regenerated four new plants with sim/env `04a5005`. The Robotiq chassis moved 10.8 mm toward the flange and the printed bar section changed from 17.50 mm to 19.04 mm front-to-back, retaining the taped 25.40 mm width. The tool and camera frames, planner model, driver, motion gains, cabinet measurements and allowed-contact check used the corresponding original inputs. These reruns use the geometry corrections only. [GRIP1 geometry measurements](REPORT_GRIP1.md)

| Case | Original twin hinge and peak | Corrected twin hinge and peak | Corrected action | Corrected run |
| --- | --- | --- | --- | --- |
| Nominal, 0 cm | 0.000°, 9.67 N | 4.728°, 9.10 N | `close_unverified`, home | `run.5E75JnH3` |
| Nominal, 2 cm | 0.000°, 9.36 N | 4.510°, 8.92 N | `close_unverified`, home | `run.WcYkAUfq` |
| Nominal, 4 cm | 0.000°, 9.34 N | 4.734°, 8.89 N | `close_unverified`, home | `run.9mHsYTdJ` |
| Mechanical stop at 30° | 29.964°, 22.99 N | 29.963°, 23.41 N | `stopped`, held in the press | `run.9GL4xlNu` |

The left pad's median physical slab contact moved 8.4–9.0 mm farther from the hinge and 1.7–1.9 mm lower across the nominal reruns. The left coupler moved 8.4–8.5 mm farther from the hinge and 2.1 mm lower. The right pad's radial median moved at most 0.6 mm. The left follower's median also changed with the distribution of contact phases. Contact pairs stayed on the same four permitted distal surfaces. The corrected stop tripped at an 18.9 N wrench estimate and the largest joint moved approximately 0.38° after the watch logged its trip. The three revised nominal closes stayed outside the twin's 3.31° capture range. This is a seating failure even though the force criterion was met. [Physical contact locations by link, run and geometry](close2/corrected-contact-points.csv)

## Fault injections

| Injection | Result and measured behavior |
| --- | --- |
| Mechanical stop at 30° | `run.D0epRKrc`. Wrench estimate 19.0 N crossed the 18 N threshold. Driver preempted the press and the action reported `stopped`. Cyclic force peaked at 22.99 N. Hinge settled at 29.96° and maximum joint travel after the trip was approximately 0.38° by cycle and log alignment. |
| Door begins 10° too closed | `run.3rNX3nrm`. Fresh scene fit reported 84.0° against saved 94.0°. Refused before motion. |
| Chair shifted 3 cm | `run.V4c8EEK6`. The saved bay match failed. Refused before motion. |
| 5° rebound after withdrawal | `run.TDRScVpb`. The return planned using the observed pose. The arm reached home, the hinge held 5.0° and final depth reported `close_unverified`. |
| Foreground over the closed panel after withdrawal | `run.nMLt0iMV`. The hinge seated and the occluder was placed after withdrawal. Return observation could not identify the door and the action reported `close_unverified` while holding at the checked stand-off. |
| Foreground over the seated panel after home | `run.ELr527yK`. The hinge and arm reached their intended endpoints before the visual-only obstruction entered. The final observation reported `close_unverified`. |
| 4° ajar with mechanical limit | `run.YufrMt9z`. The arm withdrew and checked its return from a 4.0° observation. It reached home, and the final burst reported `close_unverified`. |

## Gasket sensitivity at the zero-setback nominal park

| Plant change | Run | Result | Final measured hinge | Peak cyclic force |
| --- | --- | --- | ---: | ---: |
| Closing-torque peak ×0.5 | `run.VVZB0j27` | Verified, home | 0.000° | 9.35 N |
| Closing-torque peak ×1.5 | `run.cO5WqUJB` | Verified, home | 0.000° | 9.48 N |
| Capture range 2° | `run.9oIYqNdA` | `close_unverified`, home | 3.080° | 9.70 N |
| Coulomb hinge friction ×1.5 | `run.zdszgir2` | Verified, home | 0.000° | 11.92 N |

The twin has one restoring-torque curve. Closing-side seal hysteresis and latch behavior remain unvalidated. These sensitivity runs identify the stated model cases where the arm releases before the gasket can seat the panel. Real hinge friction, compliant gasket capture, close-side force and the deployed camera's view of the bar and door remain for a separate attended review. The original-geometry Hook Open round trip was limited by the grip failure documented in CLOSE1. GRIP1 has a round trip with its optional grip profile and an earlier close build. [CLOSE1 round-trip results](REPORT_CLOSE1.md) · [GRIP1 round trip](REPORT_GRIP1.md)

## Interrupted motion

The marker survives a process restart and prevents normal fridge motion. It is written before the driver goal and tracks each leg. Recovery restarts from measured stationary joints. It observes the settled panel, checks straight withdrawal and a full-world return for the measured angle envelope, then reobserves before returning if it withdrew. The marker clears only after reaching home and acquiring a fresh angle there. Recovery assumes a secured door and uses the camera's measured angle with an explicit envelope.

Every cancel reached ROS canceled status. Every immediate standard Open and Close returned `close_recovery_required`. The jaws stayed open throughout.

| Leg canceled | Twin run | Hinge at cancel | Recovery result |
| --- | --- | ---: | --- |
| Approach | `run.IcVZFFkr` | 94.000° | Checked return from measured rest. Home within 0.607°. |
| Entry | `run.nIE2THc5` | 94.000° | Straight withdrawal and checked return. Home within 0.607°. |
| Press | `run.RYiu904k` | 92.530° | Held and returned `refused`. The modeled left spring lacked sufficient clearance in the checked angular envelope. |
| Withdrawal | `run.g2JRKuQ4` | 0.000° | Straight withdrawal from the interruption, then checked return. Home within 0.607°. |
| Return | `run.CKAdv72C` | 0.000° | Checked return from measured rest. Home within 0.607°. |

Other press cancellations, including mid-arc `run.cAgyjmoQ`, also refused a checked recovery. A stopped hand in these configurations still needs supported site recovery. The numerical gate uses a finer angular and joint sampling bound when unloading an existing overlap within the permitted distal patch. The retreat must increase clearance, and the whole hand must clear at the endpoint. The higher model-only allowance for initial distal overlap accounts for the motion of the slab within the observed angle envelope. The spring remains a solid obstacle.

## Build, regression and operator card

The capability candidate is `ws11/close2` at `f6850ae`, based on `5f7b651`. The diff leaves `open_door.py`, `planning.py`, `constants.py`, and `capability_engine/` unchanged. Node routing keeps the ordinary Open and Close paths when the parked option is absent and there is no outstanding interrupted-close record. The shared snapshot helper retains its existing defaults. The optional pre-open closed reference now requires absolute face and handle evidence. [Operator card and exact goals](close2/CARD.md)

| Isolated pytest suite | Passed | Skipped |
| --- | ---: | ---: |
| `-k fridge tests/arm` | 450 | 14 |
| `capability_engine/test` | 291 | 2 |
| `capabilities/fridge/test` | 205 | 2 |

Each suite ran in a named `close2-*` container with `--network none`, four CPUs, 8 GB and a read-only source mount. The full capability build used the production driver's existing binary in the twin. No driver change, chair action, Jetson action, or branch push occurred.

## Remaining hardware questions

The corrected twin leaves the door ajar at the nominal park. The real gasket capture range, closing-side force, hinge behavior and the scene camera's view of the closed bar and panel need separate qualification. The empty-hand preflight uses jaw position and motor effort. An object resting loosely in an open hand could evade that estimate, so the card requires an operator's empty-hand check. The angular envelope can also prevent automatic retreat from a loaded press. Keep the supported site recovery available.

MuJoCo cyclic traces, rendered observations, and driver logs are under `~/ws13-sim-data-close` on muk. The production stack used isolated ROS domain 46 and one desktop cuRobo planner per run. The sampled desktop planner peak was 1,176 MiB and desktop scratch was 1.3 GB. Final `pgrep` and `docker ps` checks found no CLOSE2 processes or containers on either host. The runs used the test branch only, with no push or command to the chair or its Jetson. A second independent review is still required before any powered chair trial.
