# WS13-SIM1 · Kitchen twin and robot stack

**On muk, the real ws11/tue fridge action server and Kinova cyclic driver came up against MuJoCo.** Both simulated OAK camera streams published 640 × 400 colour, depth and intrinsics with stamped optical TF. The chair base exposes parked odometry and accepts the recorded stationary profile. The full chair goal still needs live cuRobo, SAM 3 and the orchestrator on a compatible NVIDIA host. The graph submitted the unchanged `20261201_013230_open/run.json` in CPU dry mode. Two agreeing live-depth looks with the recorded wrist mask returned [0.6825, 0.0378, 0.3179] m in arm_mount, +0.3° yaw and 2.9 mm fit RMS. The node reached `/rammp_curobo/set_world`, then refused with zero plans and no motion because the planner was absent. The experiment uses real chair configuration and an amd64 runtime staged from the earlier rehearsal because the Orin images target arm64.

**Against the recording, the calibrated scene camera gave 12.0 px / 3.88 cm RMS for the door outline, 0.7 px / 0.17 cm for the handle, 9.4 px / 3.09 cm for the cabinet and 8.1 px / 2.66 cm for the visible open fridge body.** At the wrist look pose, the handle was 7.1 px / 0.86 cm off. The closest approach frame was 29.6 px / 0.97 cm off. The room envelope, counter placement and several cabinet dimensions remain provisional. A measured room sketch and a scene-camera registration image would remove the largest ambiguities.

## Dimensions and provenance

| Dimension | Value in the twin | Source | Estimated error or limitation |
| --- | --- | --- | --- |
| Closed door width | 447.7 mm | 11-30 tape | About 2 mm, tape reading estimate |
| Stand and lower door gap | 431.8 mm and 19.1 mm | 11-30 tape | About 3 mm each |
| Closed bar centre above the floor | 870 mm | Middle of the 863.6–876.3 mm tape range | ±6.4 mm within recorded range |
| Handle straight length, thickness and front standoff | 215.9, 19.1 and 81.0 mm | 11-30 tape, clarified 61.9 mm clearance behind bar | About 2–4 mm, tape reading estimate |
| Hinge pin relative to handle front | 100.0 mm behind and 365.1 mm along | Tape, 19 mm pin recess plus 81 mm standoff | About 3–6 mm in tape; live arc estimates below |
| Door slab and body depth | 44.5 mm slab, 368.3 mm shell without door | 11-30 tape | About 3–5 mm |
| Side walls and opening | 47.6 mm wall, 511.2 mm opening, 31.75 mm side gap each | 11-30 tape, centred from user specification | About 3 mm in opening and unmeasured centring error |
| Front setback and cabinet envelope | 10 mm inset, 610 mm deep, 1886 mm high, 60 mm gap above fridge | WS11 photo estimates | Inset roughly ±10 mm; envelope gaps ±30–80 mm pending tape |
| Fridge overall height | 838.2 mm | Older rig constant reused by WS11 builder | Unverified, roughly ±30 mm |
| Microwave body and handle | 463.6 × 308.0 × 254.0 mm body, 18 mm bar, 38.1 mm standoff | 11-30 tape | Tape readings within a few mm; whether depth includes door and height excludes feet is assumed |
| Counter and stations | 800 mm counter top, microwave pin at [−0.11, 1.25, 0] m in fridge world, parallel fronts | Provisional estimates from the open-003 image and WS11 source | Unmeasured; allow at least 5–10 cm and several degrees before using for planning |
| Room | 8 × 8 × 3 m, painted walls, concrete floor | Illustrative WS11 room inherited as a placeholder | No room survey |
| Arm mount and park | 30° mount pitch, 564.1 mm origin height, bar at [0.6822, 0.0381, 0.3059] m in arm_mount, +0.30° door yaw | Deployment mount, 11-30 repeated look and taped bar height | 13 mm range bias between the two accepted SAM proposals, 8.4 mm z range across ten look goals, floor height inferred |
| Scene and wrist cameras | OAK optical TF and recorded 640 × 400 camera matrices | Chair calibration and open-003/open-004 CameraInfo | Published TF matches the calibration. Systematic image alignment error and stereo depth bias remain below |
| Door dynamics | Existing MJCF inertial defaults, configurable hinge and driver fields | WS11 station builder; REPLAY1 owns the force fit | No seal or pad-force parity claimed |

Five measurements to collect next:

1. Measure the hinge pin and both cabinet front corners in one floor plan alongside the microwave hinge, counter corners and room walls. Include two diagonals and a wide photo showing the chair and both stations.
2. Measure the arm_mount height above the floor at the park mark, and mark the wheel or axle location and chair yaw relative to the fridge front.
3. Tape the actual slab height, top clearance, side gaps and face inset at both cabinet stiles. Include a square-on shot with the tape across both stiles.
4. With the fridge open past 90°, measure hinge-pin-to-door-edge offset and show the top and bottom pin axes, door liner, and body lip in one photo each.
5. Capture a rigid ChArUco board in view of both cameras at the look pose and at two different approach ranges, with one board edge against the cabinet front. This helps distinguish camera extrinsics from geometry.

## What the cameras saw

Numbers in centimetres are optical-plane errors at the projected depth. The short bag from `20261201_012650_open` supplied RGB-D and the full-rate `open-003-speed06-202643` supplied joint and phase data. The scorer compares manually identified visible edge segments with the same geometry exported to MuJoCo and RAMMS. The scene camera diagnostic fit estimates yaw and pitch from closed-door edges and holds out the bar, cabinet, and open body. See the raw and registered views, including the frames along the approach. [Accuracy workflow](accuracy/README.md) · [Camera comparisons](media/accuracy/)

| Scene feature | Calibrated RMS px / cm | After rotation fitted to door RMS px / cm |
| --- | ---: | ---: |
| Door outline | 12.0 / 3.88 | 8.1 / 2.21 |
| Handle bar | 0.7 / 0.17 | 11.9 / 2.98 |
| Cabinet edges | 9.4 / 3.09 | 5.8 / 1.55 |
| Open fridge body | 8.1 / 2.66 | 5.0 / 1.61 |

The two-angle registration used +1.82° and +0.92°. It improves the cabinet and door edge residuals but worsens the handle. This fit can absorb fridge placement and shape error as well as camera pointing. REAL1 found a roughly 7 cm correction and a 12 cm depth bias using a different slab and registration. The recorded TF and nominal calibration alone cannot identify the cause of the residual. Leave the calibrated transform unchanged in the default scene.

| Wrist frame | Handle RMS px / cm | Door free edge RMS px / cm | Stile RMS px / cm |
| --- | ---: | ---: | ---: |
| Look | 7.1 / 0.86 | 8.0 / 0.99 | 6.7 / 0.84 |
| Early approach | 2.7 / 0.26 | 15.6 / 1.66 | 14.4 / 1.39 |
| Mid approach | 14.0 / 0.87 | 35.2 / 2.50 | 27.4 / 1.99 |
| Late approach | 29.6 / 0.97 | 52.2 / 2.53 | 29.3 / 1.31 |

Trustworthy depth against the model had 0.68–0.85 cm RMS on cabinet wood and 1.88 cm RMS on visible liner (881 of 2,415 rays with valid model intersections). Wrist bar RMS was 0.17, 0.13 and 0.76 cm from look through mid approach. Late wrist bar stereo was invalid. The black closed door gave 9.05 cm RMS and 16.4 cm p95 calibrated error, with 12.4 cm p95 after image registration. Keep black-door stereo outside geometry fitting.

The hinge in arm_mount is [0.7841, 0.4027] m. The run logged [0.7849, 0.4188] m from the held hand, a 1.61 cm difference. A separate robust circle fit varied by 2.44–4.99 cm from the model as its fitting interval changed. Excluding the first 3° where the seal deforms, radial RMS is 2.67 mm about the model pin and 0.99 mm for a free fitted circle. Encoder-based fit intervals, hand motion and jaw compliance limit the pin inference. The simulated slab and handle cleared the model cabinet from 0° through 120° in 2° increments, with 24.3 mm minimum clearance at 120°.

The camera renderer placed three independent intrinsics test markers to within 0.53 px for scene and 0.27 px for wrist. Kinova flange FK from 98 joint/TF samples agreed to 0.042 mm / 0.006° p95. These checks bound implementation error in the projection and joint transforms. They do not measure camera mounting drift.

## Images and backend status

[Fridge photo and CPU render](media/fridge.jpg) · [Microwave photo and CPU render](media/microwave.jpg) · [Both stations and chair overview](media/whole.jpg) · [Real vs simulated camera frames](media/accuracy/)

MuJoCo uses procedurally textured surfaces, the registered Gen1.5 visual scan, articulated geometry and optical-axis depth. The visual scan’s below-mount geometry is stretched to the inferred floor. The separately sourced seat and base boxes provide collision. It produces clean geometric depth with the real intrinsics and optical poses. The engraved and coated surfaces, labels, reflections, and stereo errors require separate parity checks. RAMMS export creates the shared GLBs, material finishes, textures and world poses. The CPU built the editor capture bundle. Live RAMMS and SAM 3 tests were deferred under the GPU window and host availability. The CPU fit accepted both real open-004 wrist looks with their archived SAM masks and both matched simulated looks with geometry masks. Real fit RMS was 2.58–2.70 mm and the simulated fit was 2.97 mm. The fitted simulated bar point differed from the real fits by 0.6–2.7 mm forward, 4.2–4.9 mm across and 23.9–25.6 mm in height. Simulated imagery can exercise the depth fit with a supplied mask. The height error and the missing live SAM 3 comparison leave grasp detection parity unverified. [Fit results](env/perception-results.json)

## Run and handoff

`ws13-sim/README.md` documents generation, MuJoCo viewing, RGB-D, RAMMS editor capture, recorded-state loading and the accuracy command. `kitchen.json` exposes the camera matrices, world/arm transforms, taped geometry and asset manifests. SIM2 can reuse these files for bag playback without changing environment generation. On the future 5090 host, install the native cuRobo and SAM 3 peer images, and run the compatible orchestrator using the staged selected profile. Pair simulation-only DDS IPs and the shared planner-world directory with muk, then submit the saved chair goal using `remote-gpu`. Compare live SAM 3 outputs on the real and simulated wrist frames before treating the CPU masks as perception parity. Generate the RAMMS job on the render host, run it in an empty editor level and check its calibrated RGB and depth against the CPU images. The base stays parked. Planner obstacles use the chair profile and its live fridge world; the complete generated kitchen supplies physical contacts in MuJoCo. [GPU stack setup](stack/README.md) · [Render and validation commands](README.md)
