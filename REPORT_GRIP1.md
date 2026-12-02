# WS13 GRIP1 · Fridge hook grip

The updated twin supports rehearsal of the tested 20 mm opens and subsequent parked close, and the two false holds at 12 mm leave grip changes unqualified.

| Run and chair settings | Chair outcome, tool-based angle, jaw fraction | Twin before, physical angle, jaw fraction | Updated contact trial, physical angle, jaw fraction |
| --- | --- | --- | --- |
| 105 · 0 mm, 65°, single 0.15 pinch | Slipped at 39.3°, .734 → .790 | Lost on the seal at 1.2°, .728 → .806 | Slipped at 35.4°, .710 → .785 |
| 118 · 12 mm, 55°, 0.02 regrip | Held to 92.4°, .716 → .716, then back-off stopped short | Held to 93.2°, .720 → .708 | Held to 92.2°, .706 → .672 |
| 122 · 12 mm, 65°, 0.02 regrip | Slipped at about 89–90°, .729 → .786 | Slipped at 88.6°, .720 → .779 | **False hold** to 93.0°, .706 → .694 |
| 123 · 12 mm, 65°, 0.02 regrip | Slipped at about 84–85°, .734 → .790 | Slipped at 87.8°, .720 → .782 | **False hold** to 93.0°, .706 → .693 |
| 126 · 20 mm, 65°, 0.02 regrip | Opened and returned home at 93.3°, .694 → .707 | Empty pinch, 2.4°, .983 | Opened and returned home at 93.7°, .710 → .731 |
| 127 · 20 mm, 65°, 0.02 regrip | Opened and returned home at 92.8°, .703 → .712 | Empty pinch, 4.1°, .997 | Opened and returned home at 93.6°, .710 → .743 |
| 129 · 20 mm, 65°, 0.01 regrip | Opened and returned home at 93.0°, .694 → .707 | Empty pinch, 4.1°, .998 | Opened and returned home at 93.6°, .709 → .740 |

Twin angles are the largest measured hinge angles before release or after the grip stop settled. The real angles are the capability's estimates from the hand. Two-stage jaw entries run from the light grip to pull exit. Empty-pinch entries are the first closure measurement. The same updated model ran all seven cases. It uses the measured chassis and bar geometry, the round-ended collision pads from the existing Robotiq CAD, 2 ms rigid-link constraints, and a trial pad coefficient of 0.30. The checked-in default receives the chassis and bar corrections. The contact profile remains opt-in.

![Chair and twin jaw closure for all seven runs](grip1/closure-traces.png)

## Replay method

I took the agreed handle point and yaw from each chair console log and the initial joints, action arguments, speed and jaw commands from its archive. The same explicitly selected lag, depth, tilt, firm arc, squeeze and pull gains were used on both sides of each comparison. Run 105 uses the single pinch and the earlier 25° tilt. Run 118 uses 55° lag with 12 mm depth. Runs 122 and 123 use 65° lag with 12 mm depth. Runs 126, 127 and 129 use 65° lag with 20 mm depth, the 8° firm pull and 0.02, 0.02 and 0.01 regrip respectively.

The two twin columns use the production driver, desktop cuRobo and capability `d5457a6` in the isolated graph. The recorded-look adapter passes the archived perception result at the look boundary to remove a separate registration error. The production planner, checks, actions, driver and control gains are the same across simulated variants. Close runs live depth. A test with normal simulated look fitting displaced the run-126 estimate by 6 mm in X and 16 mm in Z and changed the observed failure from the end of the arc to 40° at the same geometry and friction. That run is kept as a sensitivity example outside the table.

For additional open-loop diagnosis, [recorded_replay.py](grip1/recorded_replay.py) prescribes the chair's measured arm motion while jaws and door evolve under physics. A scripted arm can recapture or push the door after the simulated grip has already failed, so only the powered results count in the comparison. The powered trace retains simulated door angle, controller mode, joint and grip state at the 1 kHz cyclic rate. The trials use MuJoCo 3.17.0. [Fixture preparation](grip1/prepare_cases.py) and [contact trial generation](grip1/contact_trial.py)

## Geometry and jaw signal

Run 126's `/tf_static` and the deployed Gen1.5 kinematic model place the Robotiq chassis 14.0 mm past the flange. The physical twin placed it at 24.8 mm. The models label their origins differently. The MuJoCo mount carrier lies 3.8 mm behind its chassis, and the two chassis origins have the same driver-pivot coordinates (30.601 mm lateral, 54.904 mm forward). Setting the mount carrier to 71.725 mm on bracelet −Z puts the chassis at 14.0 mm past the flange. The production wrist camera and 134 mm tool site remain at their measured transforms. The corrected stack puts the closed pad tip near 176 mm past the flange, close to the 162.8 mm nominal gripper envelope plus the 14 mm puck. [Robotiq 2F-85 instruction manual, mechanical specifications](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_TM_InstructionManual_20200211.pdf#page=97)

The straight Handle5 CAD section is 25.40 mm across and 18.68 mm front to back before registration. The original depth scaling squeezed it to 17.50 mm. The revised transform uses the mid-height section and the 19.10 mm tape result and produces 19.04 × 25.40 mm in the generated model. The small residual comes from using the frontmost mesh point for the whole-handle registration. Two archived wrist-depth frames independently put the exposed bar front 75–79 mm ahead of the fitted face, depending on the door-plane fitting crop. Near the bar the upper quantile was about 80–81 mm. This supports the taped 81 mm standoff to within a few millimetres and leaves the standoff itself at the taped value. The back surface is occluded in those frames.

The simulated parallel linkage already moves the pads forward as it closes. In free motion, gap is 85.10 mm and proximal pad edge 115.85 mm ahead of its mount when open. At the 0.70 command those values are 25.14 and 128.50 mm. A gap conversion alone cannot fix the original 20 mm grasp. In a frozen run-126 pose the stock twin made one-pad contact near closure 0.71, drove the bar away and ended near 1.0. The calibrated chassis position made the same probe settle with bilateral contact. In the powered trials the original 20 mm grasps reached 0.983–0.998 and stopped before the pull.

The original collision boxes use a 22 mm width all the way to the tips. The existing Robotiq pad and silicone CAD narrows to about 12 mm at the distal end of the 37.5 mm pad. The optional collision meshes retain the two monitored pad halves and use the convex shape of the backing and silicone in each half.

The cyclic-device adapter reports the split tendon angle divided by 0.8. Run 126 reports 0.690 after the firm pinch and 0.694–0.707 after regrasp. In a fixed-arm twin grasp with bilateral contact, reducing only the closed-link constraint time constant from 5 to 2 ms reduces closure from 0.737 to 0.720 at 0.5 force, and from 0.721 to 0.711 at 0.02 force. The measured model constraint error falls from about 0.55 to 0.21 mm at the firm pinch. This is a numerical correction for the rigid link connections at the adapter's 1 ms step. The pad contact compliance itself stays at 4 ms. The model still has a loaded closure error. The jaw signal keeps the same tendon-to-closure conversion. [MuJoCo constraint stabilization](https://mujoco.readthedocs.io/en/stable/XMLreference.html#option-flag)

With the two geometry corrections alone and the inherited contact settings, all three 20 mm grasps capture the bar at about 0.735. Run 126 completes, and runs 127 and 129 reach about 93° before closure alarms. That default build also falsely holds the two shallow runs. The contact trial in the table keeps the deeper grips through release and exposes the remaining shallow failure.

## Squeeze and friction

The archived grip command is a dimensionless motor setting. The existing nominal force law uses the manufacturer's 20–235 N range and predicts per-pad force of 22.15 N at 0.01, 24.30 N at 0.02 and 127.5 N at 0.5. This treats the command as a linear interpolation over a datasheet range. The manufacturer measures substantial speed and material effects at a given force setting. The chair did not have a force gauge, and the real controller's roughly 0.05 A holding current cannot identify normal force. In the calibrated twin the two pads together carry about 46–52 N during regrasp and about 250 N in the firm pinch. The archived driver wrench projected into the run-126 tool's pad plane had roughly 14–17 N of shear late in the pull, with a few newtons of observer error. This supports exploring effective friction around 0.30–0.35 under the nominal 49 N squeeze. It does not identify a silicone-to-print material coefficient. The original 0.16 setting was inherited from the earlier Standard/Side replay. The rounded-pad trial at μ 0.22, near the lower observer-error bound, still held both shallow cases and completed both fast 20 mm cases. The false holds persisted across that friction range. [REPLAY1 contact calibration](../ws11-fridge/REPORT_REPLAY1.md)

The Robotiq manual describes self-locking and firmware re-grasp. Run 126 commonly holds 0.694 across the middle of the light arc, while the twin's same nominal light grip can be pried open by about 0.04 of stroke. A one-way tendon brake tested that mismatch in isolation. The prototype engages after a simulated motor stall and locks a lower bound on its traveled closure, still permits further closure, and unlocks on an opening command. It changed some alarms but continued to falsely hold the shallow cases. The prototype remains a scratch trial. [Robotiq instruction manual, force control and re-grasp](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_TM_InstructionManual_20200211.pdf#page=43)

The combined setup keeps the calibrated REPLAY1 hinge/seal torque curves. The closest existing speed case supplies the seal and Coulomb hinge parameters. The data expose a credibility limit beyond the shape and servo. Although the last planned light-pull joints agree with the archived target within 0.17° for the tested two-stage cases, aligned at the same tool-arc coordinate the simulated hand is around 16 mm farther in and 20–26 mm lower near 85° in runs 122 and 127. In a separate check on 1,096 stationary, open-jaw samples, mean absolute wrist torque differences between the measurements and twin gravity were 0.17–0.28 N·m. A fit to a single extra wrist payload was nonphysical. The observed tracking and contact mismatch cannot be assigned to a measured payload correction.

## Continuous open–close replay

The updated rounded-pad profile completed a continuous round trip from the recorded run-127 look. Open reached 93.59° at the simulated hinge and its home action completed. The unchanged parked face push at `d5457a6` ran on the same graph using the state saved by Open. Both live-depth bursts passed at +0.95° and +6 mm free-edge offset with 12 of 12 patches. The physical hinge seated at 0.000° and remained there for the last two seconds. The stock seat proxy made up to 0.17 mm of contact with the arm in the home region, and the final joints were at most 1.87° from home.

A separate run-126 round trip used the chassis correction, 2 ms links and μ 0.30 with the original bar section and collision pads. It opened to 93.04° and closed to 0.000°. Both depth bursts passed at +1.05° and +6 mm with all 12 patches. The final home error was 1.86° with the legacy seat.

With the updated rounded-pad profile at the run-126 look, Open completed in both the legacy and revised Gen1.5 seat fixtures. The subsequent closes returned `close_unverified`, with +4.38° and +32 mm in scene depth. In the revised-seat trial, the physical hinge settled at 3.34° and the final joints were within 0.001° of home. The round trip can exercise and detect a seating failure at a recorded park. These results leave the existing close's robustness across parks unresolved. [Existing parked close verification](REPORT_CLOSE1.md)

## Limits

The result supports integration rehearsal from a recorded park through opening, release, return and close. The shallow false holds, excessive mid-pull jaw opening and residual closure drift leave hand-angle, level-grasp and regrip-force comparisons unqualified. In the updated shallow trials, the right pad sustains contact within 0.12 mm of its distal edge from about 80° to 92°, with about 48–49 N of summed pad normal force. In the updated run 127 at 90°, the contacts lie about 15–18 mm behind the two pad tips. The contact locations distinguish the two depth settings. The traction at the fingertip still lets the twin falsely carry the shallow pulls. In an intermediate 20 mm trial, run 129's grip alarm fired while both pads remained in contact with roughly 48 N of summed pad normal force. A closure alarm can therefore occur earlier than physical loss in the twin. The chair's actual light and firm normal forces, exact slip threshold, pad wear and material condition, and grip near the bar's bends remain unmeasured by this exercise.

## Evidence paths

Raw stage logs, cyclic traces, goals, and jaw logs are under `~/ws13-sim-data-grip1` on muk. The desktop scratch is `/mnt/data/ws11-fridge-grip1`. The archive source is `/mnt/data/ws11-fridge-chair-data/20261201/ws11-runs-full`, with the synchronized RGB-D and wrench bag for run 126 in the sibling `bags` directory.

| Run | Original twin directory suffix | Updated contact trial directory suffix |
| ---: | --- | --- |
| 105 | `8NlKwqk7` | `odSbivQq` |
| 118 | `zCQjJl8m` | `zHmETUPR` |
| 122 | `cgy3lWRl` | `i80qhQyw` |
| 123 | `BZb71S4O` | `yCqclUfJ` |
| 126 | `cJr3T8Zj` | `aFsOG9rb` |
| 127 | `8UyDuUJB` | `vUVkuDLT` |
| 129 | `QEaDPaRn` | `RNF5Ygnb` |

The updated run-127 round trip is `run.8bvcMNKu`. The first run-126 round trip is `run.imY3QNxD`. The updated run-126 trials are `run.h5tSW5uF` with the legacy seat and `run.F3ds1vRy` with the revised seat. The launcher used a private muk tree, ROS domain 60, an isolated container network and one niced desktop planner. The end checks found no remaining GRIP1 processes or containers on either machine. The muk clone and data totaled 11.71 GB and desktop scratch was approximately 0.55 GB. Monitored finishing trials peaked at 1,174 MiB for the GRIP1 planner. No commands were issued to the chair or its Jetson.
