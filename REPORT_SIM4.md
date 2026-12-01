# WS13-SIM4 · The CAD kitchenette and the December 1 collision

**The twin reproduces the right-strip collision and the driver’s `PATH_TOLERANCE_VIOLATED` when the node plans from the recorded look.** In the executed-joint replay, the nominal twin first touches the right strip at **53.253 s**, about **0.30–0.42 s** before the real torque and tracking departure. The tool was **84 mm** from the recorded stop at that first touch. The real arm kept loading for about **2.1 s**. In the powered twin, the stop occurs 19 s into the reach-around, as it did on the chair, with the tool about **232 mm** from the chair’s stop, mostly higher. With the cabinet in its world, the patched node refuses at the left-side door sweep **before motion**. The nominal cabinet also predicts an upper-strip clip in the successful r1 run. Its photographic registration remains uncertain.

## CAD geometry in both simulators

[kitchen.yaml](env/kitchen.yaml) reads the [CAB2 bay](env/cad/bay.yaml), a verbatim copy of the STEP-derived measurements and the taped fridge face-frame additions. The shared box resolver gives **16 CAD panels, six taped strips and one inferred left-wall allowance**. The generator emits a visual asset and a MuJoCo box collider for each, then exports the same station meshes and transforms to RAMMS. The counter case starts where the fridge case ends in the CAD. The only station placement estimate is the microwave’s position on the countertop.

| Dimension | Previous twin | CAD twin | Change |
| --- | ---: | ---: | ---: |
| Fridge case depth | 610.0 mm | 558.8 mm | −51.2 mm |
| Fridge case inside width | 511.2 mm | 558.8 mm | +47.6 mm |
| Fridge opening at the trim | 511.2 mm | 511.2 mm | 0 |
| Fridge case height, including cap | 1886.0 mm | 1790.7 mm | −95.3 mm |
| Fridge support top | 431.8 mm | 431.8 mm | 0 |
| Upper plywood underside | 1330.0 mm | 1346.2 mm | +16.2 mm |
| Upper visible rail underside | 1330.0 mm | 1311.3 mm | −18.7 mm |
| Countertop width × depth | 1200 × 640 mm | 1181.1 × 533.4 mm | −18.9 × −106.6 mm |
| Countertop top | 800.0 mm | 768.4 mm | −31.6 mm |
| Counter case height, including cap | 2000.0 mm | 1790.7 mm | −209.3 mm |

The 19.05 mm deep face strips stand proud of the case front. The upper strip hangs 34.925 mm below the shelf underside. The door face is nominally flush with the strips and the straight slab approximates the real curved face. The right counter side starts 38.1 mm behind the fridge case front and the two adjacent side panels total 25.4 mm. The taped bar-to-hinge distance places the closed door 39.6 mm farther along station Y than the previous free-edge estimate did. All panel thickness, height, extent and placement changes and the added CAD surfaces are in the [dimension ledger](env/cad/dimensions.md).

## Executed joints

The nominal December 1 plant uses the measured look `[0.743, 0.039, 0.247]` m and inward yaw +2.6°. The taped 870 mm bar height puts the arm mount at **623 mm**, 50.6 mm above the previous twin’s 572.4 mm estimate. The generator also accepts an individual look file to compute the height for a different run. Feeding the recorded encoder joints and linked jaw angle back into MuJoCo reproduces logged FK within 2.6 mm for r2 and 3.0 mm for r1. For this fixed-fixture replay the moving door contacts are disabled and velocities come from the unwrapped joint samples. The normal forces below are the model’s single-contact solver readings at the prescribed state. Once forced to intersect, the solver can return very large forces. These readings have no calibration against real cabinet impact loads.

| Executed run | First arm-to-cabinet contact in MuJoCo | Contact point in arm_mount | Normal force at first sample | Deepest overlap |
| --- | --- | --- | ---: | ---: |
| r2 `174451`, stopped | 53.253 s, right coupler on right front strip | [0.832, −0.119, 0.284] m | 7.2 N | 30.8 mm at the final sample, right coupler on the strip |
| r1 `172118`, completed | 100.845 s, left pad box on upper front strip | [0.817, 0.208, 0.736] m | 33.6 N | 22.6 mm at 101.589 s, left pad box on the strip |

R2 first touches the plywood right side at 53.419 s with the right pad. At the last sample, the right spring link also intersects that panel by 4.8 mm. The twin’s first strip-contact tool position is `[0.809, −0.158, 0.227]` m. At the recorded stop it is `[0.838, −0.090, 0.266]` m, with the deepest strip contact near `[0.845, −0.092, 0.334]` m. The prescribed-position coupler contact reads 337 N there. In r1 the arm clears the plywood shelf and the side strip. CAB2’s independent collision-sphere check reported 25.5 mm overlap with the plywood and 36.4 mm with the upper strip. The two methods agree on the upper-strip risk and disagree on plywood contact. [Replay implementation](env/replay_contacts.py)

### Evidence for the real contact onset

The r2 after-motion plan aligns to the early encoder trajectory at 36.866 s using a wrapped seven-joint residual. At 53.503 s, J1/J3/J6 efforts were +2.0/−1.1/+2.2 N·m and J6 tracking error was −0.60°. By 53.629 s the efforts were +0.64/−3.0/+3.56 N·m, and they continued departing from the previous trend. J6 error passed −1.23° at 53.885 s and reached −14.55° at the stop, where J6 effort was +10.64 N·m. The sustained torque and tracking break brackets likely contact at **53.55–53.67 s**. The source has no synchronized contact sensor or streamed command record. The tracking errors use the aligned archived plan.

There was no comparable break in r1 around the predicted upper-strip clip. During 100.76–102.12 s, J6 effort followed its existing decline from 2.68 to 1.77 N·m while J6 position error stayed near 0.6–0.7°. The other joints continued their free-motion trends. The visual mesh triangles themselves enter the nominal model boxes. At its first contact the r2 visual coupler enters the strip by about 0.55 mm. At the stop the coupler and spring-link triangles reach nearly the strip’s midplane. In r1 the follower and silicone-pad visual meshes also reach that depth at the deepest modeled clip. Thick proxy pad boxes alone cannot account for the discrepancies. The visual check uses the same CAD gripper geometry as the twin and does not measure the installed hardware. [Plan alignment](accuracy/sim4/track.py) · [Visual mesh check](accuracy/sim4/mesh_overlap.py)

### One contact-aligned registration for both runs

A contacts-only rigid search found a candidate **+34 mm inward along arm X, +14 mm along arm Y, and +0.4° inward yaw**, with no height change. The candidate was selected by smallest XY shift on a 2 mm grid while matching r2’s onset bracket and clearing r1. Over the tested grid, feasible candidates span **+30 to +40 mm X, +10 to +34 mm Y, and −1.1° to +0.4° yaw change**. These are sampled bounds, with Y reaching the search boundary. The full replays confirm that the named candidate clears r1 and first touches r2 at **53.586 s**, on the right strip with the right pad. The resulting r2 tool position is about 61 mm from the eventual stop. This variant is an experimental arm-to-bay transform. The nominal CAD remains the default. [Contact-aligned variant](env/cad/contact-aligned-20261201.json)

- Using each run’s console look instead of the common look changes r2’s first contact by less than one sample and leaves r1’s 22.4 mm overlap. Varying yaw from +1.5° to +3.0° moves the r2 onset by at most 42 ms from nominal. A 5 mm side-strip shift likewise moves it about one sample.
- The door inset range lets the cabinet move up to 16 mm farther behind the handle-based prediction. That alone leaves 12.7 mm of r1 upper-strip overlap and only delays the r2 strip contact to 53.294 s. R1 clears at about +31 mm in depth with the other axes nominal. Moving the bay vertically by +30 mm still leaves 14.4 mm of upper-strip overlap and barely changes r2.
- The fitted 34 mm depth shift exceeds the door inset allowance. The handle midpoint and depth-fit convention, the assumed 81 mm standoff and differences between the curved local door face and the flat reference could share the remaining depth error. The 14 mm lateral shift exceeds the taped ±5 mm strip slop. Door centring is constrained by the roughly 32 mm door-to-strip gaps and the 511.2 mm opening. Independently, the next section’s camera scores disagree on whether to prefer the shifted bay.
- The contact-aligned r2 leaves **22.4 mm of modeled right-follower overlap at the stop**. With a lateral-only shift chosen to match onset, the remaining overlap is 19–23 mm. The roughly 2.1 s of elevated torque supports continued loading and motion along a surface after first contact. Some compliance in the finger, arm or cabinet is plausible. Taking the full 22 mm as elastic compression of the rubber pad and screwed plywood alone is implausible. The residual also depends on how the convex contact normal represents overlapping shapes, actual finger geometry and the unmeasured local strip pose. The available camera frames do not resolve deflection at contact.

## Camera checks

All rows are calibrated line RMS in pixels. On November 30, the same RGB-D samples and annotations were scored against the previous and CAD twins. The vertical edges are the case opening, the horizontal edges are the upper rail and support. The previous box edges are their corresponding proxies.

| November 30 feature | Previous | CAD |
| --- | ---: | ---: |
| Scene look, cabinet vertical edges | 11.62 | 21.35 |
| Scene look, horizontal strips | 6.22 | 10.45 |
| Wrist look, right stile | 6.71 | 24.91 |
| Wrist approach early / mid / late, right stile | 14.40 / 27.42 / 29.26 | 22.46 / 23.07 / 41.82 |

The December 1 raw run folders contain arm, plan and text archives. The available photos are a shared pre-run scene/wrist look and separate scene end JPEGs. These were scored with the same `sim check` projection using the Gen1.5 camera calibration, without depth or archived TF. Wrist projection uses the logged look joints. Both geometry versions use the December 1 height and nominal yaw. No camera data was used to choose the contact-aligned transform.

| December 1 frame and feature | Previous | Nominal CAD | Contact-aligned |
| --- | ---: | ---: | ---: |
| Shared scene look, cabinet verticals | 4.69 | 14.89 | 20.10 |
| Shared scene look, upper strip | 20.54 | 13.43 | 8.89 |
| R1 scene end, cabinet vertical | 3.32 | 14.25 | 18.02 |
| R1 scene end, upper strip | 20.67 | 13.54 | 8.98 |
| R2 scene end, cabinet vertical | 3.32 | 14.25 | 18.02 |
| R2 scene end, upper strip | 20.86 | 13.72 | 9.15 |
| Shared wrist look, stile interior seam | 12.29 | 14.78 | 6.39 |
| Shared wrist look, stile outside edge | 6.22 | 20.21 | 7.97 |
| Shared wrist look, handle-axis control | 2.33 | 2.33 | 4.83 |

The contact-aligned model improves the rail and right wrist stile projections and worsens the scene verticals and handle control. The JPEGs do not support using it as the measured default. November 30 strip/vertical scores correspond to scene RMS **1.99/3.93 cm** before and **3.37/6.89 cm** after. December 1 shared scene strip/vertical scores are **6.54/1.58 cm** before, **4.32/4.80 cm** nominal CAD, and **2.98/6.80 cm** for the experimental variant. These centimetre equivalents use projected depth and focal length. [JPEG annotations](accuracy/sim4/today-annotations.json)

## Full chair stack in the twin

`sim list` shows `open-101` and `open-102` as `arm-log`. Both cases use their actual seven-joint starts and the measured December 1 park. The existing 0.6-speed force calibration, the nearest available REPLAY1 case, models the 0.5× goal. The profile uses front grasp, parked base, 45° held pull, `open_push_first: [0.25, 0, 1]` and `open_release_replan: same` for r2. The isolated graph loads tue4 `93f1679`, the production driver and the cuRobo peer. Only the scratch builds use the two experiment patches. The recorded-look experiment lets both live fits run, then supplies the measured handle and yaw to the node’s geometry stage.

| Observation | Cabinet in planner world | Outcome |
| --- | --- | --- |
| Live simulated RGB-D fit, original tue4 | Absent | Fit `[0.7536, 0.0391, 0.2661]`, 22 mm from the measured look. Chose +30° and 12 cm line-up. It grazed the upper strip in the executed-joint check and completed at 87.90°. |
| Measured look at geometry boundary | Absent | Chose the chair’s +25° grasp, 8 cm line-up and preferred 25 cm push. Two preflight plans. It reused the checked route from a well-tracked release, contacted the right strip and returned `PATH_TOLERANCE_VIOLATED` 19 s into the reach-around. The hinge stopped at 44.62°. |
| Measured look at geometry boundary | CAB2 full patch | Refused on `bay/fridge_case_left_side` during door-sweep preflight. Zero plans, no arm motion, 0.00° hinge. |
| Live simulated RGB-D fit | CAB2 full patch | The same door-sweep refusal, 0.00° hinge. |

The controlled run reproduces the hazardous route and stop mechanism with the cabinet present in the physical twin and absent from planning. It stops at `[0.817, −0.129, 0.495]` m versus `[0.838, −0.090, 0.266]` m for r2. The real release was about 43.1° and forced a replan. The simulated release was about 45.0° and allowed reuse. The first hindrance in the full patch is the conservative slab sweep, so the patched tests stop before exercising a cabinet-aware reach-around replan. The MuJoCo physical sweep first touches the left strip at 112° and is clear through the 90° goal. The microwave’s inherited internal shell/frame contact begins at 40° in its physical sweep. The experiment shows what this patch actually does from the same start that led to collision. [Observation patch](stack/recorded-look-sim.patch) · [Scratch cabinet wiring](stack/cabinet-world-sim.patch)

## RAMMS and evidence

| Updated photo and RAMMS panel | Size |
| --- | ---: |
| [Fridge station](media/ramms-fridge.jpg) | 217 kB |
| [Microwave station](media/ramms-microwave.jpg) | 179 kB |
| [Whole kitchenette and matched scene-camera view](media/ramms-whole.jpg) | 224 kB |

The render shows the lower and upper fridge openings, the stile and shelf-strip proportions, the shared divider and the recessed counter case. The real counter photo shows additional upper facing and lower posts or trim outside the handed-off STEP and fridge strip data. The room and lights, microwave placement, optical exposure, veneer tile pattern and colour, stain, grain, finish, gloss and appliance cosmetics are by eye. The tile finish is placed against the CAD back. The real photo shows a sharper, finer grout pattern and lab objects. The scene frame still shows visible offsets at the cabinet verticals and counter. RAMMS produced a 640 × 400 scene depth readback with finite metre values (0.38–4.75 m), with no time-aligned physical depth comparison for December 1. Unreal wrote all requested PNGs and the completion marker, then logged a crash during exit. All captures were readable and the editor was gone in the post-run check.

On muk, `~/ws13-sim-data/sim4` holds raw replay outputs, mesh and tracking checks, camera input JPEGs, rendering captures and resource logs. The camera metric directories under the data root are `check.PRAZadsi` and `check.9rxPb9Ux` for November 30, and `check.qakVjAwe`, `check.swyYNVlM` and `check.ZFgsnk9K` for December 1. The four stack directories in table order are `run.tqTCIxGt`, `run.odBOEbco`, `run.zsx3pQPo` and `run.aSriRoAJ`. The desktop render evidence is under `/mnt/data/ws13-sim/sim4-render`. Peak sampled planner usage was about 1.2 GiB. The editor run peaked at 4,541 MiB total device memory, including the desktop session. Both hosts passed `pgrep` and `docker ps` cleanup checks. The chair and desktop RAMMS checkout were never used.
