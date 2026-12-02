# WS13-MW1 | Microwave hook opening

**Verdict — the checked hook does not open this microwave in the tested configuration.** All 12 matched hook goals and 19 follow-up goals refused before motion. Reach alone was sufficient at some parks, but the padded door proxy blocked the swing or the withdrawal. The modeled rear gap is 20.1 mm, and an 8 mm deeper bite can leave only **6.5 mm** between the tips and the face. The 20 mm fridge bite intersects the modeled closed door. The centered grip reached 74.64° in an isolated servo probe, which does not establish a checked or chair-ready route.

## Existing microwave open

The microwave capability moves to a camera view pose, uses scene or boxer geometry to crop the wrist depth, and fits two agreeing observations of the door plane and protruding vertical bar. It grasps across the bar from the front and searches 45–75° arcs, then either leaves the hand holding the bar or, with `push_open: true`, opens the jaw, withdraws, turns the hand down above the door, reaches behind it and pushes toward 90°. The exact approach and swing run against checked joints, with the swing and push speed scales at 0.5 of their respective base scales. The configured force 0.4 replaced 0.25 after slipping. The optional push remains off by default in the node because its up-and-back move hit the scene camera in an earlier run. The 10-07 stiff-swing fit put the pivot 16 mm behind the face and 21 mm outside the visible edge, with 0.6 mm circle-fit RMS and a 360 mm radius. The code pulls directly from closed and has no button action or separate unlatched sensor. The close documentation records a successful latch in a test and asks the operator to verify it visually. This establishes how the reference capability was used, while the button behavior of the appliance currently on the counter remains a hardware question.

## What the twin represents

The twin uses the CAD counter and cases and puts the microwave face an estimated 130 mm back from the counter front and its hinge-side edge about 690 mm from the counter left. The 768.4 mm countertop height comes from CAD. The November 30 tape measured the 463.6 × 308.0 × 254.0 mm body, 379.4 mm door width, 27 mm slab, 18 mm bar thickness, and 38.1 mm face-to-**front** standoff. The depth is interpreted as overall depth with the door closed. The height excludes the 10 mm estimated feet. The hinge depth was taped at about 12.7 mm. The hinge pivot sits an estimated 10 mm inside the hinge-side edge of the door, giving a 332.9 mm along-door radius to the bar centre line. The twin hinges the slab about the vertical axis, limits travel to 120°, and gives the shell, frame and cylindrical bar collision geometry. It models the two bar mounts and the door-open key visually. There is no latch detent, button joint or measured hinge torque. The appliance body is fixed to the world, so its feet cannot slip, rotate or tip.

The bar centre is 29.1 mm out from the modeled face and the rear gap is **20.1 mm**. With a 5° tool tilt in the 2F-85 model, a centred insertion leaves about 16.6 mm to the face at the closed door, 8 mm deeper leaves about 8.6 mm, and a 20 mm insertion penetrates the face by about 3.4 mm. Bar shape, tape, posts, door curvature and flex all affect the minimum actual gap.

For a container test I assumed a 150–200 mm wide container entering roughly square to the face and used 75° as a candidate target. At 60°, the projection of the 379 mm slab onto the entrance width is roughly 190 mm, falling to 98 mm at 75° and 33 mm at 85°. The actual access also depends on cavity trim, container depth and the angle of insertion. Confirm the needed opening with the intended container.

## Geometry with 6° joint clearance

The sweep teleports the chair to each square park in the CAD bay and solves the measured Gen1.5 tool pose at 2° door increments. It continues each of 17 candidate joint seeds from the preceding waypoint, enforces 6° inside the bounded J2/J4/J6 stops, and checks collisions on the arm and jaw meshes. It starts at the grasp, so it cannot certify the line-up, torque behavior or withdrawal. A missing solution means this finite sweep stopped at a joint guard or lost the pose tolerance. The detailed CSVs give the largest angle found for each park, depth and height. The chosen path can have a larger IK-only angle than its collision-free angle.

| Insertion past pad center | Grasp above bar middle | At least 60° | At least 75° | At least 85° | Highest clear angle |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 mm | 0 mm | 10 | 3 | 0 | 82° |
| 0 mm | 35 mm | 8 | 2 | 0 | 80° |
| 8 mm | 0 mm | 5 | 0 | 0 | 74° |
| 8 mm | 35 mm | 5 | 1 | 0 | 76° |
| 20 mm | 0 mm | 0 | 0 | 0 | Face contact at grasp |
| 20 mm | 35 mm | 0 | 0 | 0 | Face contact at grasp |

Each row uses the 94° target and 65° lag on 126 parks. The search grid spans X 0.40–0.80 m and Y −0.20–+0.45 m at 50 mm steps, with the bar at Z 0.314 m. A 75° target with lag scaled to 46° completed at one of 63 grid points at each of two settings. At **[0.800, 0.150, 0.314] m**, +35 mm height and 8 mm insertion, the minimum margins were 13.1° to a bounded joint stop, **6.5 mm finger-to-face**, 127.0 mm to the countertop, 73.1 mm to the counter case and over 300 mm to the fridge-case/strip colliders. At [0.700, 0.200, 0.314] m at the bar center with no extra insertion the same target just reached the 6° joint guard. At a 10 mm pitch, three of 81 parks around the first centered-grip candidate reached 75°, spanning X 0.700–0.710 m and Y 0.190–0.200 m. Four of 81 around the deeper, higher grip candidate reached 75°, spanning X 0.770–0.810 m and Y 0.120–0.170 m. The latter includes [0.800, 0.170, 0.314] m with 22.0° joint margin and 6.5 mm finger clearance. The passing points are sparse inside these extents, so the bounding boxes are not parking tolerances.

On the smaller 56-park alternate-lag grid, lags 40° and 55° never reached 85°. Lag 75° reached 94° at [0.700, 0.200, 0.314] m at the bar middle with 6.0° joint margin, leaving about 7.0 mm to the face with no extra insertion and 2.5 mm with 8 mm insertion. Lag 85° yielded footholds in the 85° band with smaller face margins. These are kinematic solutions, with independent MuJoCo clearance checks between the imposed hand and door poses. In the same model with the arm stationary, the door frame contacts its own shell starting at 40°, up to 0.71 mm penetration. That contact is inherited from the modeled frame/shell collision shapes, including the estimated hinge-side offset.

[65° lag grid](mw1/geometry-94-lag65.csv) · [75° target grid](mw1/geometry-75-lag46.csv) · [40° lag](mw1/geometry-94-lag40.csv) · [55° lag](mw1/geometry-94-lag55.csv) · [75° lag](mw1/geometry-94-lag75.csv) · [85° lag](mw1/geometry-94-lag85.csv) · [P1 fine grid](mw1/geometry-75-P1-fine.csv) · [P2 fine grid](mw1/geometry-75-P2-fine.csv)

### December 1 height registration

The matrix above and the first powered cases use the default 572.4 mm arm-mount height. I also generated the December 1 registration, whose inferred mount height is 623 mm. The same microwave's bar sits at Z 0.2634 m in arm_mount in that build, 50.6 mm lower than in the nominal one. The later registered grid used 36 square parks per depth/height pair.

| Insertion / height offset | 60° goal, lag 36° completed | 75° goal, lag 46° completed |
| --- | ---: | ---: |
| 0 / 0 mm | 5 / 36 | 0 / 36 |
| 0 / +35 mm | 6 / 36 | 1 / 36 |
| +8 / 0 mm | 9 / 36 | 1 / 36 |
| +8 / +35 mm | 10 / 36 | 1 / 36 |

With a centered grip, the largest margin found for the 60° path was 35.6° at [0.850, 0.200, 0.2634] m. The centered 75° candidate at [0.700, 0.150, 0.2634] m and +35 mm height had 6.0° joint margin, 13.3 mm finger-to-face and 102 mm countertop clearance. The deeper 75° case at [0.850, 0.100, 0.2634] m, bar mid-height, had 23.0° joint margin and 6.5 mm finger-to-face clearance. [Registered 60° map](mw1/geometry-today-60.csv) · [Registered 75° map](mw1/geometry-today-75.csv)

## Checked hook actions

At speed 0.3 the node refused before motion in all 12 cases of the 75° target, 46° lag matrix. All 12 physical hinges remained at 0.0°. The jaw stayed open and there were no sampled arm-to-fixture contacts. This matrix held the square parks, Gen1.5 look joints and nominal depth observation constant across routes. It used the real capability, cuRobo, driver and MuJoCo. A nominal closed-bar observation is injected where the normal detector would return its fused look. Each route still applies its own hinge estimate. The result measures the motion stack conditional on a good look.

P1 is [0.700, 0.200, 0.314] m, P2 [0.800, 0.150, 0.314] m and P3 [0.650, 0.200, 0.314] m in arm_mount. Time is action send to result. Planner requests count joint and pose plans plus blend/validation calls, excluding world loads.

| Park | Insertion | Height offset | Wall time | Requests | First refusal |
| --- | ---: | ---: | ---: | ---: | --- |
| P1 | 0 mm | +0 mm | 7.2 s | 39 | 63° virtual door segment |
| P1 | 0 mm | +35 mm | 8.0 s | 39 | 63° virtual door segment |
| P1 | 8 mm | +0 mm | 6.5 s | 30 | 45° virtual door segment |
| P1 | 8 mm | +35 mm | 6.2 s | 30 | 45° virtual door segment |
| P2 | 0 mm | +0 mm | 7.6 s | 39 | 63° virtual door segment |
| P2 | 0 mm | +35 mm | 8.0 s | 39 | 63° virtual door segment |
| P2 | 8 mm | +0 mm | 6.4 s | 30 | 45° virtual door segment |
| P2 | 8 mm | +35 mm | 8.3 s | 30 | 45° virtual door segment |
| P3 | 0 mm | +0 mm | 3.2 s | 2 | cuRobo DT_EXCEPTION on line-up |
| P3 | 0 mm | +35 mm | 9.8 s | 39 | 63° virtual door segment |
| P3 | 8 mm | +0 mm | 2.4 s | 2 | J4 at −142° in straight-in approach |
| P3 | 8 mm | +35 mm | 6.6 s | 30 | 45° virtual door segment |

The first plan probe exposed a fridge-specific 50 mm recess applied to a 27 mm slab. That produced a negative-width box before cuRobo could validate. The branch retains a 2 mm back slice when the door is thin. In the completed matrix, 10 of 12 plans reached the moving-door validation and hit that remaining scene proxy. Instrumentation on P3 measured 3.172 mm maximum padded-sphere penetration on the 63° segment and 0.401 mm on the 45° segment, both in `obj_door0_recessed`. The minimum remaining joint margins in those refused states were 30.7° and 28.4°. These are cuRobo's collision-sphere measurements, after its 20 mm obstacle padding.

A repeat at P1 recorded the actual seven rejected states. The 63° segment's maximum overlap was 3.315 mm and minimum joint margin was 27.2°. With those exact joint vectors and the door at the checked angle, the physical twin gave 14.3 mm minimum hand-to-face clearance, 191.7 mm to the countertop and 238.5 mm to the counter case. In the December 1 build, the centered 60° attempt at [0.850, 0.200, 0.2634] m stopped on a 0.591 mm proxy overlap in the 58° segment with 47.9° joint margin. Its exact refused poses still left 13.4 mm to the face, 182.3 mm to the countertop and 229.9 mm to the counter case. For these states the refusal comes from the padded contact proxy, while the independent physical meshes retain clearance. [Per-state planner and mesh measurements](mw1/refusal-clearance.json)

At 623 mm mount height, the centered 60° path at [0.850, 0.150, 0.2634] m with +35 mm height and 24° lag passed swing validation, then all three tested tilts (−5°, 0°, +5°) refused withdrawal. At +5° the refused states overlapped the padded proxy of the door at 62° by up to 5.06 mm, with at least 46.0° joint margin. The same states separating from the physical door with an open jaw had 12.56 mm face clearance at 60° and only 3.49 mm at 62°. The ±2° end-angle allowance is meaningful here. A useful next change is a measured hand and door contact model that can allow the intended bar interaction while checking the rest of the hand, and a withdrawal verified against the measured release angle. Keep the cabinet and chair checks in place.

An isolated planner sensitivity removed padding only from the two virtual recessed door proxies. P1 passed the 75° swing checks, then its withdrawal still overlapped the unpadded 77° rear proxy by 1.34 mm and refused. Across the follow-ups, changing park, starting joints, height registration, target, lag or tilt produced no complete preflight. [Follow-up action goals, settings and results](mw1/follow-up-results.json)

## Stock microwave comparison

The stock node used the same three parks, look joints, closed observation and speed 0.3. Its deployed view planner and view motion ran from a nominal scene fit. The usual inclination, swing and optional push search followed. Each control used 120 pose requests and two joint requests. Its plane/edge calibration gave a nominal radius around 372 mm, compared with about 336 mm to the twin's cylindrical bar center. The two routes use their respective planning worlds. The physical fixtures are the same.

| Park | Stock default pull | Stock pull and push | Limiting line-up change |
| --- | ---: | ---: | --- |
| P1 | 135.0 s | 171.8 s | J7 141° default / J3 130° with push |
| P2 | 165.5 s | 147.9 s | J3 148° default / 157° with push |
| P3 | 123.7 s | 112.6 s | J3 130° for either |

All six stock goals moved to the view posture and refused before grasping. The line-up's shape cap is 60°. Each finished at a measured 0.0°, with the gripper open and no sampled unintended contacts. In the matched matrix, both the checked hook and the stock open completed zero openings. The hook reached its refusal in 2.4–9.8 s with 2–39 planner requests. The stock timings include its view move and search and exclude the post-refusal search for other parks. They are times to refusal. [Matched stock action results](mw1/stock-results.json)

## Isolated physical pull

The closure and grip observations carry low confidence for the chair. In the separate fridge-close work, replaying the exact settings from four completed real opens read as empty at the twin's first grasp. An 8 mm setback then lost the fridge bar at 87–89°, while real closure grew by only 0.009–0.013 through the successful pulls. The following observations apply to the twin's jaw, pad and handle model. Give the reach, clearance and production planning results more weight for commissioning.

A probe put the arm at the guarded grasp pose with its jaws open, then drove the same 8° firm stroke, stop and light stroke through the physical plant with a position servo. This isolates the gripper, bar and hinge from the production planner and the real hook's joint-impedance tracking. The hinge and jaw were free and the door angle came directly from MuJoCo.

| Park and bite | Light target and force | Hinge after firm pull | Closure after regrip | Final hinge | Terminal closure | Pad contacts at stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| P1 centered, mid-bar | 0.82 / 0.02 | 7.89° | 0.796 | 74.64° | 0.796 | 4 |
| P2 +8 mm, +35 mm | 0.82 / 0.02 | 7.80° | 0.797 | 54.27° | 0.810 | 4 |
| P2 +8 mm, +35 mm | 0.82 / 0.01 | 7.80° | 0.797 | 54.27° | 0.810 | 4 |
| P2 +8 mm, +35 mm | 0.82 / 0.05 | 7.80° | 0.797 | 54.17° | 0.810 | 4 |
| P2 +8 mm, +35 mm | 0.86 / 0.02 | 7.80° | 0.801 | 30.01° | 0.850 | 2 |
| P2 +8 mm, +35 mm | 0.90 / 0.02 | 7.80° | 0.801 | 28.67° | 0.854 | 2 |
| P2 +8 mm, +35 mm, shell relieved | 0.82 / 0.02 | 7.80° | 0.797 | 52.84° | 0.810 | 4 |

No unintended arm contact with the microwave frame, shell or either cabinet was sampled in these probes. At P2, the stationary check went from 0.818 at the firm close to 0.781 after opening the jaws by 0.04, then to 0.797 at the light reclose. Only 0.013 remained before the existing empty-position stop. During the swing, that stop fired while the pads still touched the bar. Relaxing the shell-frame contact did not recover the stroke. Larger closure targets gave more jaw travel and reached the relative slip stop sooner. The centered P1 bite gives the best observed physical retention with this schedule. The test starts at the grasp, ends on the bar, and leaves approach, withdrawal and return-home to the production planner. [Sampled physical angle and closure traces](mw1/servo-grip-traces.csv)

## What the twin cannot establish

Measure the minimum **rear bar-to-door gap** at the chosen grasp height first. Measure bar depth and width separately, the door face to both sides of the hinge, hinge-to-bar lateral distance, usable straight bar height between the mounts, and the countertop lip and nearby cabinet edges relative to the hinge. Check whether hand opening requires the button. With the cavity empty and a hand on the case, a spring scale pulled in the arm's initial direction gives the latch's breakaway force. A separate measurement of the force needed to shift the appliance on its feet determines whether it needs restraint.

A simple sliding threshold for a loose body is `μₛ m g`. For example, a 10 kg microwave starts to slide under 20–40 N if its effective static friction coefficient is below about 0.20–0.41. With a 333 mm handle radius the same pull, directed normal to the closed door, is about 6.7–13.3 N·m at the hinge. A pull near the side of the case also applies yaw torque, and a pull high above the footprint can unload the rear feet. The twin cannot certify any of these. Measure breakaway and sliding forces on the actual counter before applying the hook load. A latch that releases only by button would need one checked button press and a fresh hold plan before pulling. A latch that releases by pulling but exceeds the body's retention needs measured restraint before any powered pull.

## Capability tests and transfer

The final capability build is `ws11/mw1` at `87eb835`, on top of chair build `6e1567b`. The round-bar diameter, thin-door collision window and opening target configure the same checked hook approach, firm pull, light regrip, continuous swing and withdrawal as the fridge. The hook's default fridge target is still 94°. The existing microwave capability remains available as the control.

In `rammp-arm-test:dev`, `-k fridge tests/arm` passed 376 tests with 14 skipped and 68 deselected. The 370 baseline passes gained six cases for the geometry datum, invalid diameters, thin-door collision box and shorter target configuration. The microwave-specific UI and arm door-planning tests passed all 57 cases in the same image.

The verified incremental bundle is `/mnt/data/ws11-fridge-monday/chair-transfer-20261201/ws11-mw1-87eb835.bundle`. The [operator card](mw1/CARD.md) has the measurements, dry commissioning setup and stop procedure. There is no confirmed executable goal for the card. The exact 0.3-speed simulation requests are in the follow-up artifact.

## Reproduce the twin runs

The per-park matrix driver is [matrix.sh](mw1/matrix.sh) and the single-case launcher is [run_case.sh](mw1/run_case.sh). They use the isolated Muk checkout and data directory, a fresh cyclic plant and ROS graph per case, domain 47, and an independently restarted desktop cuRobo socket. Use the GPU-host configuration format in the [stack guide](stack/README.md), with the socket pointed into the microwave data directory. A stock test includes its normal calculated view motion with a nominal scene fit, and stops timing after refusal at the tested park instead of searching neighboring parks.

```sh
ws13-sim/mw1/matrix.sh "$GPU_HOST_CONFIG"
ws13-sim/mw1/run_case.sh "$GPU_HOST_CONFIG" p1 .70 .20 0 0 hook 75 46
```

Individual ROS logs, planner requests and cycle traces are under `~/ws13-sim-data-mw` on Muk. Each case's `run.path` names the run directory. [12-case hook results](mw1/hook-results.json)
