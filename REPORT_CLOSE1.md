# WS13 CLOSE1 · Fridge close from the post-hook park

The parked outer-face push shut the twin from 94° at tonight's nominal park. The door settled at 0° after withdrawal, the arm returned to the starting home joints, and physical contact was confined to the slab. The speed-0.3 trial took about 34 s including preflight. Real closing force, hinge friction, cabinet placement and seal engagement remain unvalidated.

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

The controller cannot determine the final door angle or whether the real seal stays seated. The dry action uses the same checked route and issues zero motion. [Operator card](close1/CARD.md)
