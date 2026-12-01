# WS13-SIM2 · Playback and the kitchen twin

Run from `~/ws13-sim` on muk. The commands select ROS domain 46 and use CPU
software rendering.

```sh
ws13-sim/bin/sim list
ws13-sim/bin/sim play open-001
ws13-sim/bin/sim up
ws13-sim/bin/sim goal open-004
ws13-sim/bin/sim down
ws13-sim/bin/sim check open-003
```

`play` prints the MCAP to open and the ready-to-import Foxglove layout. The two
columns put the recorded and twin wrist and scene cameras on one seekable
clock, alongside joints, jaw, wrench when present, and the fridge node's log.
All six recordings exported and passed ROS 2 MCAP decoding and CRC validation on muk. `play open-001` printed:

```text
Node arm log alignment: -97 ms (tool RMS 0.1 mm)
VIZ1 stages: 20261201_004345_open-stage.mcap, clock adjustment -5 h
Foxglove → Open local file → /tmp/ws13-sim2/play/20261201_004345_open-b68258a87ff0.mcap
Foxglove → Layouts → Import from file → /tmp/ws13-sim2/play/20261201_004345_open-b68258a87ff0.json
```

| Recording | Real/twin wrist frame pairs | Real/twin scene frame pairs | Raw hand-wrench samples |
| --- | ---: | ---: | ---: |
| open-001 | 223 | 228 | — |
| open-002 | 175 | 179 | — |
| open-003 | 106 | 108 | — |
| open-004 | 100 | 103 | — |
| open-003-full | 1,225 | 1,837 | 5,955 |
| open-004-full | 1,187 | 1,779 | 5,769 |

For the four small bags, matching the tool trajectory in the arm log to bag
TF shifted the arm-log clock by −89 to −97 ms from bag start and left a
0.1–0.2 mm position residual at matched samples. VIZ1's standalone stage
files assumed the chair log used Eastern time. The comparison aligns their
stage messages and embedded header stamps to the bag clock with a −5 h
correction. The original stage files are unchanged.

All four small bags include both cameras and TF. All four lack joint states,
jaw, wrench, and ROS log topics. Their run folders supply joints and jaw from
`arm.npz` and logs from `console.log`. The raw hand wrench exists in the two full-rate bags for opens 003 and 004.
The VIZ1 tab includes its derived door-frame wrench for all four opens from
the separate kit captures used by VIZ1. Its stage screenshots are staged on
muk alongside the exported layouts.

`up` leaves the stack running. Its readiness check observed seven arm joints
and one finger joint, wrist and scene 640 × 400 colour/depth with stamped TF,
and a ready fridge action. With VIZ1 revision `8fb3609`, `goal open-004` printed:

```text
Run folder: /tmp/ws13-sim2/run.OfRQApIQ/data/runs/20261201_051602_open
05:16:02 INFO detections agree to 0.0 cm, doors to 0 deg, after 2 look(s); no hinge detected
05:16:07 ERROR no /rammp_curobo/set_world service in 5 s -- is the driver up?
Foxglove → Open local file → /tmp/ws13-sim2/play/20261201_051602_open-2534472455ba.mcap
```

The goal file contains the two live look overlays and status transitions,
along with the goal's original camera images and twin frames. `down` printed:

```text
pgrep: no simulation device or camera for /tmp/ws13-sim2/run.OfRQApIQ
docker ps: no simulation containers for /tmp/ws13-sim2/run.OfRQApIQ
```

`check` regenerated six real-versus-twin camera views, and the open-003
reference extracted 392 tracked swing samples. For a bag
without reference annotations, `sim check open-004-full` extracted nine
RGB-D frames and 427 swing samples. It outputs the images with depth and
closed-door model render pairs. Add an annotation JSON to score pixel edges.

## Accuracy after each change

| Measurement | SIM1 | Height only | Height plus Handle5 CAD |
| --- | ---: | ---: | ---: |
| Wrist fit height delta, open-004 looks 1 / 2, mm | +25.6 / +23.9 | +16.9 / +15.1 | +0.9 / −0.8 |
| Wrist fit RMS, mm | 2.97 | 2.97 | 2.65 |
| Scene closed door edge RMS, px / cm | 12.0 / 3.88 | 11.3 / 3.69 | 11.3 / 3.69 |
| Scene bar axis RMS, px / cm | 0.7 / 0.17 | 0.7 / 0.17 | 0.7 / 0.17 |
| Scene cabinet edge RMS, px / cm | 9.4 / 3.09 | 8.8 / 2.92 | 8.8 / 2.92 |
| Scene open body RMS, px / cm | 8.1 / 2.66 | 6.9 / 2.28 | 6.9 / 2.28 |
| Wrist look bar axis RMS, px / cm | 7.1 / 0.86 | 7.1 / 0.86 | 7.1 / 0.86 |
| Wrist approach early / mid / late bar axis RMS, px | 2.7 / 14.0 / 29.6 | 2.7 / 14.0 / 29.6 | 2.7 / 14.0 / 29.6 |

Floor, stand and taped bar heights give different constraints. The stand
remains 431.8 mm. The bar remains 870 mm, the middle of the 863.6–876.3 mm tape
range. SIM1 inferred the arm mount at 564.1 mm from the parked pose's 305.9 mm
bar point. The two comparable open-004 archived depth fits put that point at
296.8 and 298.5 mm. Applying their mean to the taped height put the mount at
572.4 mm, still an inference. The remaining 15–17 mm fit offset was removed by replacing
the approximate handle surface in the simulated depth.

The real printed handle's local CAD is 247.65 mm tall and 63.5 mm wide. SIM1's
model used a 275 × 85 mm plate and added rounded ends to the taped 215.9 mm
straight section. That produced a 271 mm overall bar/contact envelope.
SIM2 uses the deployed Handle5 STL for rendering with the 81 mm taped
front standoff and 12.7 mm taped plate. The reduced contact boxes use the
25.4 mm CAD bar width and 19.1 mm taped bar thickness. The STL is
`b530b3510c77cb59ed60929c0d3aa7dd9a42bc507e3a2d2aecba3f17968a9596`.
In the open-003 wrist comparison the complete visible handle extends roughly
187 pixels vertically on the recording. The old model extends 211 pixels and
the corrected model 188 pixels by visual reading of the outer endpoints.
The bar projection metric uses the straight section's line-normal residual,
so it is almost insensitive to this length and vertical shift.
[SIM1 RGB](media/accuracy/wrist_look_rgb.jpg) · [SIM2 RGB](media/accuracy/wrist_look_sim2_rgb.jpg)

[SIM1 metrics](accuracy/metrics.json) · [Height-only metrics](accuracy/sim2/height-only.json) ·
[Final geometry metrics](accuracy/sim2/height-and-handle.json) ·
[Height-only wrist fits](accuracy/sim2/height-fit.json) · [Final wrist fits](accuracy/sim2/cad-fit.json)

## REPLAY1 contact calibration

The calibrated device applies the measured piecewise seal torque and the
per-case Coulomb hinge friction. The two friction surfaces that contact
during the pinch now both use the REPLAY1 fitted sliding coefficient 0.16.
The door has a 5 kg effective moving mass at the outer slab. This follows
REPLAY1's assumed slab mass and is unaudited by physical weighing.

| Goal speed | Seal peak | Angle at peak | Torque zero by | Running Coulomb torque |
| --- | ---: | ---: | ---: | ---: |
| 0.2 | 9.69 N·m | 1.72° | 2.07° | 0.77 N·m |
| 0.6 | 14.81 N·m | 2.53° | 3.31° | 1.75 N·m |
| 1.0 | 11.20 N·m | 2.06° | 2.65° | 0.85 N·m |

A CPU test sampled the actual MuJoCo passive torque at the closed stop,
half-peak angle, peak, release and after release for all three cases. It
read `[0, 5.60, 11.20, 0, 0]` N·m for speed 1.0. The speed 0.2 and 0.6
tests read their configured 9.69 and 14.81 N·m peaks. The same test checked
the actual moving-body mass and friction on pads and handle. These are
implementation checks of the imported curve. The force at the hand is a
separate contact outcome.

REPLAY1's bench validation failed. Its side grasp dropped at 35 N against
24 N measured, its preload was about 2 N against 18–31 N real, and its
radial load was in the opposite direction. Its Standard pushes ended at
84.6–85.4° with the 106.7 mm planner slab and 69.9 mm physical slab/liner.
These limits and the calibration source sit next to the parameters in
[env/kitchen.yaml](env/kitchen.yaml). SIM2 keeps the taped physical geometry
and the chair's planning parameters.

On muk, `sim goal open-003` switched from the default open-004 case, restarted
at its recorded joints and used the 0.6-speed force profile before reaching
world update. The original case JSON files, archived masks, stage timings,
fitted hinge and force samples are staged under
`/tmp/ws13-sim2/replay1/cases`. The original goal JSON controls the attempt.
The stack independently records contact force in `hand.npz` beside
`trace.npz` when the graph disconnects.

## Powered open

CPU preflight reached world update after both live-depth fits agreed.
`/rammp_curobo/set_world` was unavailable in the CPU-only graph. It submitted
zero plans and refused before motion. The recorded-mask stack preflight read z = 311.0 mm after two archived looks. The geometry-mask accuracy
numbers in the table use a different mask on the same simulated depth. The
archived mask can cover mismatched pixels, so the accuracy numbers do not
imply sub-millimetre parity under the recorded-mask configuration.
The GPU route places the planner ROS
adapter in the simulated graph and sends requests through a forwarded Unix
socket. The [stack guide](stack/README.md) contains WSL2 and RTX 5090 setup.

The real speed-1 run recorded 32.9 s plan, 5.5 s approach, 8.3 s held pull to
45°, and 21.9 s after release through push. The logged held hinge was
[x = 0.088, y = 0.360] m on the per-run comparison frame, with 1.3 mm radial
RMS. Use those figures only once corresponding simulated stages are logged.

The ROS-to-planner adapter passed a local socket transport check on muk.
The probe logged `model 0`, `world 5`, and `world 1`, including the original
fridge collision world and the restore. Its intentional refusal exercised
the error path before motion. The live benchmark cuRobo backend remains
subject to the 04:30 EST desktop window.

Foxglove Web reached its sign-in gate in Chrome on muk. The workspace has no
signed-in Foxglove session available for a layout import test.

## RAMMS

The corrected kitchen exported its assets and prepared the RAMMS editor
capture bundle at `/tmp/ws13-sim2/ramms` on muk. The existing WS11 editor
launcher budgets about 7 GB of GPU memory. Desktop RAMMS capture requires a
verified configuration within the 6 GB limit.
