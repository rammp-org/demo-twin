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

With the GPU host running its cuRobo socket peer, the powered launch was
`ws13-sim/bin/sim up --planner desktop` followed by
`ws13-sim/bin/sim goal open-004`. The original speed-1 chair goal completed
all motion stages. The end of the command output was:

```text
{'ros_status': 4, 'result_status': 0, 'error_code': '', 'recoverable': False, 'suggestions': []}
MuJoCo door at result: 87.61° (plant time 66.74 s)
Run folder: /tmp/ws13-sim2/run.Z9mRdUET/data/runs/20261201_093755_open
09:39:04 INFO PUSH-OPEN DONE
Foxglove → Open local file → /tmp/ws13-sim2/play/20261201_093755_open-6dd2659723d4.mcap
pgrep: no simulation device or camera for /tmp/ws13-sim2/run.Z9mRdUET
docker ps: no simulation containers for /tmp/ws13-sim2/run.Z9mRdUET
```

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
front standoff and 12.7 mm taped plate. The initial
contact boxes used the 25.4 mm CAD bar width and 19.1 mm taped bar thickness.
The final physics also uses the 16 convex contact hulls from the REPLAY1
bench. The hulls use the same station transform as the visual CAD. The STL is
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

The sim used the production Kinova driver and the fridge capability with
VIZ1 hooks. The recorded masks consumed live twin depth. The production
fridge action received the unchanged chair goal JSON directly, with the
base parked and arbitration disabled in the sim graph. The cuRobo core
ran in one RTX 3090 container after 04:30 EST and served the real action
and world requests over the forwarded Unix socket. Live SAM 3 and the
orchestrator are separate host paths. [GPU and WSL2 setup](stack/README.md)

The active archived-mask perception read z = 311.0 mm after agreement. The
sub-millimetre wrist-fit residuals above come from a geometry mask on the
same rendered depth. The real archive mask can still cover mismatched pixels.

### What changed during the run

The first two attempts inherited the staged SIM1 side-grasp setting. The
first stopped on driver contact enforcement during the pull. The second,
with the recorded chair's contact-observe setting, lost the grip and
stopped short in the push. Loading the recorded `auto` grasp and its
previously successful seed reproduced the chair's front candidate.
That third attempt and the hull-only retry both slipped near 9.46° of
physical door travel and reached `PATH_TOLERANCE_VIOLATED` during the push.
The node inferred about 46° from the moving hand. MuJoCo and the jaw
showed the door and hand separating.

A parked-arm MuJoCo collision sweep reproduced the hard stop at **9.46°**.
The approximate left carcass collider contacted its own slab and trim
where the hinge relief should be. The final model excludes the door against
its own shell colliders, matching the REPLAY1 treatment of this mating
pair. Door-to-cabinet and arm-to-shell contacts remain enabled. The same
sweep found no enabled fridge-door contact over 0–120° and **24.3 mm**
minimum cabinet clearance. The microwave still has a separate internal
shell/frame contact at 40° in the sweep.

### Completed open-004

The final run picked the same +25° front grasp, hand up, 8 cm line-up and
45° held pull as the chair. The preflight accepted 16 cuRobo plans in both
runs. Simulation reused its prevalidated post-release route. The chair
replanned after release.

| Capability timing span | Chair open-004 | SIM2 |
| --- | ---: | ---: |
| Initial observation | 2.54 s | 1.17 s |
| Preflight search | 32.86 s | 24.69 s |
| Approach | 5.89 s | 5.84 s |
| Jaw close | 1.19 s | 0.85 s |
| Impedance pull | 8.91 s | 8.84 s |
| Release | 1.79 s | 1.81 s |
| Reentry planning | 30.01 s | 0.00 s |
| Back-off, round the door, and push | 22.35 s | 23.88 s |

| Measured result | Chair open-004 | SIM2 |
| --- | ---: | ---: |
| Fitted hinge in arm_mount XY | [0.7767, 0.3993] m | [0.7839, 0.4024] m |
| Held-arc radius / fit RMS | 0.382 m / 1.3 mm | 0.385 m / 0.1 mm |
| Held swing angle inferred from hand | 45.7° | 45.2° |
| Tangential seal peak | 30.2 N | 28.2 N |
| Running opening / radial-away force | 2.28 / −9.48 N | 0.95 / −2.08 N |
| Final independent door angle | Visually open, angle unmeasured | 87.61° |

The SIM2 seal figure is a 51 ms moving mean of the summed hand-to-door
contact forces projected into the opening direction during the initial
breakaway. The running comparison uses the available held pull and, on
SIM2, the 10°–38° window. The chair values come from REPLAY1's
baseline-corrected wrist wrench. The radial load remains too small for
force parity. The SIM2 hinge reached a physical peak and settled angle
of 87.61° against the commanded 90°. The hand withdrew to 84.9 mm
from the physical door. Its jaw held at about 0.74 through the pull before
opening for the push.

The result JSON, full contact trace and VIZ1 outputs live on muk under
`/tmp/ws13-sim2/run.Z9mRdUET`. The device writes `trace.npz` and `hand.npz`
at graph disconnect. The recorded chair reference is
`/tmp/ws13-sim2/replay1/cases/open-004.json`.

### Verification and cleanup

All powered attempts used the same planner process, with a 4,096 MiB Torch
allocator cap and **1,196 MiB** peak sampled total process usage. No other
compute process or WS11 container was present at launch. The GPU process
and SSH forward ended after the successful attempt. The final `pgrep`
and `docker ps` checks on both hosts found no WS13 graph, C++ driver, device,
camera renderer, GPU planner or tunnel left running. The stale Unix socket
pathname was removed once its listener had exited.

Foxglove Web reached its sign-in gate in Chrome on muk. The six recordings
were decoded with the ROS 2 MCAP reader, including every VIZ1 stage channel.
The interactive import remains unverified.

## RAMMS

The corrected kitchen exported assets and prepared the CPU-side RAMMS editor
capture bundle at `/tmp/ws13-sim2/ramms` on muk. The existing WS11 desktop editor
launcher budgets about 7 GB of GPU memory, above this task's 6 GB ceiling.
RAMMS capture and the three photo-versus-render panels remain pending a
compatible render host. No RAMMS editor was started for this task.
