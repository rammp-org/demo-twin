# WS13-MW3 · Microwave hook with corrected gripper geometry

| Measure | MW2 | MW3 |
| --- | --- | --- |
| Bar on stock pad flat | Centre 0.4–1.0 mm inboard of the distal lip. About 9.4–10.0 mm of the 18 mm bar section overlapped the flat. | Centre about 14.6 mm inboard of the lip. All 18 mm of the section overlaps the flat. |
| Minimum powered fingertip-to-face clearance | 12.64 mm in the original physical twin | 10.26 mm with stock contacts and 10.14 mm with GRIP1 contacts in the corrected twin |
| Conservative swing face gate | 6.40–6.42 mm | 5.19–5.20 mm |
| Registered parks with a checked plan at 60° | 9 / 36 | 9 / 36 |
| Registered parks with a checked plan at 75° | 0 / 36 | 0 / 36 |
| Controlled open angle | 60° in four powered runs | 60° in four stock and four GRIP1-contact runs |

The stock geometry for the real hand supports a 60° microwave hook at the registered gap, and the corrected twin completed that open under both contact profiles.

The fitted tip dimensions, actual gap and bar section, hinge registration, latch release force and real grip under load remain unmeasured. The user confirms a bolted, pull-to-open appliance. This is not a clearance for the chair.

## Grasp geometry

All hand dimensions use tool Z, measured forward from `arm_tool_frame`. GEOM1 located that frame 134.0 mm past the flange and 120.0 mm past the chassis using the chair's URDF and recorded TF. REV17 independently reproduced that datum. GEOM1's stock pad flat spans 4.4–42.4 mm at the recorded fridge jaw state, with a midpoint of 23.4 mm, an open tip at 29.35 mm and the palm front 30.0 mm behind the tool. REV17's exact 25.4 mm stock jaw gap gives 4.59–42.59 mm and a 42.60 mm tip. Its distal 5 mm has up to 6.24 mm of thickness across the jaw axis, dropping to 4.39 mm at the extreme tip. Solving the same linkage for the microwave's 18 mm circular section gives a flat at 4.95–42.95 mm and a tip at 42.96 mm. The collision envelope covers up to 43.5 mm for intermediate closure, including the slightly longer stock reach before the hard stop.

These are stock CAD and linkage dimensions. The published TF fixes the model datum. The fitted tips and pad flats have no verified CAD or caliper measurements, so the actual pad midpoint, length, thickness and palm have no independent error bars. GEOM1's wrist image resolves axial tip length to about ±8 mm, and its fridge bar-front estimate has about ±4 mm of image uncertainty. REV17 confirms that estimate and allows several millimetres of approach bias. The 0.2 mm difference at the fridge bar and the roughly 0.6 mm shift for the microwave bar are jaw-state effects in the stock models. They do not bound fitted part variation or microwave registration error.

MW2’s shared nominal fingertip value is 62 mm, and its checked-hook path uses swept boxes reaching 55 mm. The original physical twin also mounted the chassis 10.8 mm farther forward. The MW1 model places the 18 mm bar's centre 29.1 mm from the face and its rear 20.1 mm from the face. At the level MW2 bite the bar's centre is 42 mm past the tool. Allowing for 5° pitch and the stock jaw-state range, its centre is about 0.4–1.0 mm from the distal lip. Its nominal axial section overlaps about 9.4–10.0 mm of the flat, or 52–56% of the bar section and 25–26% of the pad length. A circular bar touches near its lateral tangency, so the overlap fraction measures insertion and does not measure the loaded contact area. At the closed door the MW2 pose leaves about 41 mm from the open tips to the face, 27 mm from the tips closed on the bar, and 62 mm from the palm to the bar front. The actual 6.24 mm stock distal thickness projects only up to 1.3 mm across the gap at 12° of lag. At square approach, the gap limits the extent of the fingertip behind the bar along tool Z.

The figures below project the stock finger surfaces onto the microwave's face normal, with 5° tilt and zero lag at the closed door. Depth is positive into the face from the configured 23.4 mm pivot. The exact stock 18 mm jaw state's pad midpoint is 23.95 mm, so the +3.9 mm limit is about 4.4 mm deeper than its exact midpoint. The axial overlap uses the model's 18 mm bar section.

| Pose or limit | Depth | Open tip to face | Tip on the bar to face | Axial section over the flat |
| --- | ---: | ---: | ---: | --- |
| Configured stock pad pivot | 0 mm | 22.4 mm | 8.9 mm | 18 of 18 mm on the closed flat |
| Deepest at 5 mm, jaws on bar | +3.9 mm | 18.6 mm | 5.0 mm | 18 of 18 mm on the closed flat, spanning 47% of its length |
| Deepest at 5 mm, jaws open | +17.4 mm | 5.0 mm | −8.6 mm | 18 mm overlaps the open flat axially, with the jaws apart |

Projecting GEOM1's rounded axial reaches alone at 5° gives caps of +18.2 mm open and +5.2 mm on the bar. For that axial approximation, the available depth is the 29.1 mm centre-to-face distance plus `(pad midpoint − tip reach) × cos(5°)` minus the 5 mm reserve. The table adds tilted tip-corner support and uses the 18 mm jaw state. At the closed-jaw limit the bar centre is still about 14.5 mm from the pad root. Palm to bar front is about 43.5 mm at centre and 39.6 mm at the closed-jaw depth limit. At the open-only limit, the approximately 13.6 mm forward sweep reaches the face with the jaws still about 71 mm apart. Closing at the stock centred pose fits at zero lag. At 12° lag, the exact stock tip on the 18 mm section has about 6.7 mm of clearance at centred depth before tracking and sampling margins. The checked path uses the whole jaw sweep and subtracts the existing 2.5 mm interpolation allowance, so the tested profile takes the bar 5 mm shallower than the 23.4 mm pivot. Its centre remains about 14.6 mm inboard of the distal lip and the rear of its 18 mm section leaves about 5.6 mm of pad flat.

[MW1 registration](REPORT_MW1.md) · [MW2 setup](REPORT_MW2.md) · [GEOM1](/mnt/data/ws11-fridge-geom1/REPORT.md) · [REV17](/mnt/data/ws11-fridge-rev17/REPORT.md)

## What changed

The checked round-bar profile opts into `open_hand_geometry: chair_urdf` in the fridge engine used by the microwave. Its stock description supplies the 23.4 mm grasp and tilt pivot, the swept hand boxes for the signed face check and the extents of the padded door window. I checked triangle vertices and intersections with the box section planes at 321 jaw states from 0 to 0.8 rad. The depth bound keeps the bar section over the pad flat, and the trajectory check still uses the 5 mm face minimum and its original interpolation allowance. `nominal_0923` is the default and restores the MW2 grasp, checked window and original envelope. The standalone microwave control and shared close keep their established parameters.

Sim commit `53a5e44` takes both changes in GRIP1's `04a5005`. The generated Robotiq mount carrier moves from −82.525 to −71.725 mm on bracelet Z, putting the chassis 14.0 mm past the flange while preserving the tool and camera frames. The generator also takes the taped printed fridge bar depth remapping. That edit applies to the fridge and leaves the microwave's registered section and hinge intact. MW3 applies the identical mount translation to each existing generated MW2 microwave fixture and preserves the remaining plant geometry. The trial contact profile uses GRIP1's rounded pads, 2 ms linkage constraints and μ 0.30 on the microwave contact surfaces. Its free microwave hinge is shared with the stock case, since the microwave has no measured latch or hinge load for calibration. [GRIP1](/mnt/data/atdev-muk/ramms-manipulation-sim/ws13-sim/REPORT_GRIP1.md)

The corrected grasp moves the tool about 13.5 mm farther into the door at 5° pitch for the selected depth. With MW2's 50 mm withdrawal, the first corrected 60° preflight at the primary park refused home because the release pose still overlapped the padded handle by 6 mm. MW3 restores the prior nominal tool standoff by withdrawing 63.6 mm before reintroducing the full padded handle in the home scene. The signed face and collision checks still cover withdrawal, and the measured release state still triggers a fresh withdrawal and home check.

## Matched powered opens

Each run used the production approach, 8° firm pull, 0.02 light regrip, 60° target, release, exterior withdrawal and home. The grasp height was +35 mm with 5° tilt, 12° end lag and speed 0.3. Each preflight made 2 joint plans, 1 pose plan and 40 blend or validation requests. Each powered run made 3 / 1 / 43, including the release-state recheck. World loads are excluded.

| Contact | Mount (mm) | Bar front X / Y / Z (m) | Finger / counter / case / shell min (mm) | J2 / J4 / J6 margin (°) | Physical hinge near release |
| --- | ---: | --- | --- | --- | ---: |
| Stock | 623 | 0.8500 / 0.1500 / 0.2634 | 10.33 / 126.77 / 60.96 / 40.96 | 13.48 / 16.69 / 15.22 | 59.85° |
| Stock | 623 | 0.8500 / 0.2000 / 0.2634 | 10.26 / 126.80 / 61.01 / 40.95 | 13.48 / 16.70 / 15.22 | 59.84° |
| Stock | 572.4 | 0.8500 / 0.1500 / 0.3140 | 10.41 / 126.76 / 60.99 / 40.96 | 13.48 / 16.70 / 15.22 | 59.85° |
| Stock | 572.4 | 0.8500 / 0.2000 / 0.3140 | 10.45 / 126.76 / 61.04 / 40.95 | 13.48 / 16.70 / 14.49 | 59.85° |
| Trial | 623 | 0.8500 / 0.1500 / 0.2634 | 10.34 / 126.72 / 60.96 / 41.41 | 13.48 / 16.69 / 15.22 | 60.07° |
| Trial | 623 | 0.8500 / 0.2000 / 0.2634 | 10.28 / 126.75 / 61.01 / 41.40 | 13.48 / 16.70 / 15.21 | 60.07° |
| Trial | 572.4 | 0.8500 / 0.1500 / 0.3140 | 10.34 / 126.71 / 60.99 / 41.40 | 13.48 / 16.70 / 15.22 | 60.09° |
| Trial | 572.4 | 0.8500 / 0.2000 / 0.3140 | 10.14 / 126.71 / 61.04 / 41.40 | 13.48 / 16.70 / 14.49 | 60.16° |

All eight actions completed. The checked joint replay reached 59.993–60.000°, and the node read 59.9° from the tool before release. The swept stock hand gate during the swing was 5.19–5.20 mm after the sampling allowance. The mesh entries use every fifth 1 kHz cyclic sample, and the joint margins use the full trace. The physical hinge angle is taken near the onset of jaw opening, at the last sample within 0.002 of the reported hold closure before the jaws opened. Home joint error was below 0.001°. [Powered traces and checked replay summaries](mw3/powered-results.json)

The stock model closed to 0.822 on the firm grip and settled at 0.796 after the light regrip. The GRIP1 contact trial read 0.802 and 0.789. Both profiles held the bar to release in all four matched twin runs. The door then drifted to 72.1–75.3° with stock contacts and 63.6–66.7° in the trial. The controlled opening ended at 60°. Both models have an unloaded latch and a free hinge. GRIP1 still falsely held two shallow real-fridge slips with its trial profile. Treat these results as integration rehearsal and a contact-model sensitivity observation. Neither closure trace establishes retention through this microwave’s actual latch load.

## Parking map

Both registered grids used the 623 mm mount, square yaw, the same Gen1.5 look joints, X 0.60–0.85 m and Y 0.10–0.35 m in 50 mm steps. Both used the same nominal fused bar observation as MW2. The entire approach, firm stroke, light stroke, withdrawal and home had to plan. The passing 60° parks match the MW2 map. [Registered plan results](mw3/registered-grid.json)

| X (m) | Passing bar-front Y (m) at 60° |
| ---: | --- |
| 0.700 | 0.200 |
| 0.750 | 0.150, 0.200 |
| 0.800 | 0.100, 0.150, 0.200 |
| 0.850 | 0.100, 0.150, 0.200 |

All passing 60° parks made 2 / 1 / 40 joint, pose and blend or validation requests. Their checked mesh replays gave a 10.11 mm minimum fingertip clearance, a 126.96 mm minimum countertop clearance and a 61.17 mm minimum counter-case clearance. Their minimum bounded joint margins ranged from 7.87° to 13.48°. There were 36 refusals at 75° (9 approach, 22 J6 guard, 5 local IK). The fine grid passed all nine 10 mm-spaced points over X 0.840–0.860 m and Y 0.140–0.160 m. This supports the sampled ±10 mm parking tolerance at the primary park and 623 mm mount. [Fine-grid checks](mw3/local-parks.json) · [Operator card](mw3/CARD.md)

## Tests and replay

The capability changes are local on `ws11/mw3`, based on `5910a37`. The corrected [profile](mw3/hook.yaml) is opt-in. To reproduce MW2, select `nominal_0923`, set the old zero-depth grasp, and use the original generated MW2 fixture. The checked microwave opens use the fridge-engine hook path in a separate process. The standalone microwave capability is the legacy control.

For MW3, stage the capability checkout and simulation helpers in private Muk scratch using the inherited MW2 runtime, diagnostic cuRobo configuration, generated fixtures and recorded-look adapter. Put GRIP1's `contact_trial.py` beside the case preparer. The [matrix launcher](mw3/matrix.sh) takes both stock and trial runs at the matched parks and mount heights, plus the registered grids and the fine grid. Its desktop config uses the [stack guide](stack/README.md), a private reverse socket, the named `mw3-planner` launcher and the `MW3_REMOTE_*` paths. The planner launcher uses the original stack script with its container name set to `mw3-planner`. The staged stack runner names the graph `mw3-stack-*`.

```sh
ws13-sim/mw3/matrix.sh "$GPU_HOST_CONFIG"
```

Muk lacks `/mnt/data`, so its runtime scratch and raw traces live in `/tmp/ws11-fridge-mw3`. Each case's `run.path` points to its action logs, checked path and sampled trace. Desktop scratch and the orchestration log live in `/mnt/data/ws11-fridge-mw3`. The predecessor's MW2 stage and generated fixtures remain available at their original locations. The runs used ROS domain 47 and isolated ROS graphs. No commands went to the chair or its Jetson.

| Isolated suite | Passed | Skipped |
| --- | ---: | ---: |
| `capabilities/fridge/test` | 211 | 2 |
| `capabilities/microwave/test` | 42 | 0 |
| `capability_engine/test` | 286 | 2 |
| `tests/arm` | 445 | 14 |

The test image was `rammp-arm-test:dev`, with `--network none`, 4 CPUs, 8 GB and a read-only capability checkout. The envelope regression checks the forward jaw sweep and the arm test checks the stock grasp transform, the depth bound and nominal rollback.

Muk used 12 CPU cores of affinity and niced processes. The ROS graph had a 12 GB container cap. During a powered case the device and two renderers together sampled 1.71 GiB of RSS. Only one MW3 GPU planner ran at a time. The runner gave the designated `ws13-planner-*` containers priority, stopped preempted attempts, and retried their cases. Some dry runs shared the desktop GPU with the differently named `sclose1` planner. Peak sampled allocation was 1,176 MiB for MW3 and 2,631 MiB total on the GPU. Final scratch use was 2.0 MiB on the desktop and 551 MiB on Muk. The runner checked the case processes and containers on both hosts after each twin run. The final `pgrep` and `docker ps` checks found no MW3 processes or containers on either host.
