# WS13 CLOSE1 · Fridge close from the post-hook park

The existing close did not shut the twin from either tested post-hook state. The action completed both trajectories at speed 0.3, but the door stayed at 48.96° at tonight's park and 50.82° at the 12:45 park. The arm did not return to home. Neither run tested real closing force, hinge friction, cabinet placement or seal engagement.

## Existing close on 6e1567b

Both starts used the measured home joints and open jaws, with the twin door at 94°. The 12:45 park used the `open-102` look [0.743, 0.039, 0.247] m, inward yaw +2.6°. Tonight's park used [0.760, −0.065, 0.365] m, inward yaw −3.5°. The mount heights inferred from the taped bar midpoint were 0.623 m and 0.505 m respectively. The close received the saved planner door geometry at each corresponding park, with the cabinet bay and 40 mm directed inflation. The manual seed emulates the saved state of the open. The base remained parked and relocalization was disabled. The physical cabinet used the zero-setback model and the planner used the measured armrest and exact joint goals from deployments dev `6d39293`.

| Park | Selected plan | Planner requests | Wall time, goal to result | Physical contact pairs during the motion | Measured end |
| --- | --- | --- | --- | --- | --- |
| Tonight | Push starts 128° round the hinge, at radius 45 cm, z 0.420 m, +45° hand turn and 45° down. Push 48° round, then withdraw. | 11 joint, 9 pose, 5 blend. 20 free-space plans and 3 local-leg attempts in the node summary. | About 166 s, including 34 s of execution. | Left coupler on the bar. Legacy twin armrest box intersected the arm already at home. | 48.96°, maximum joint error from home 58.10°. |
| 12:45 | Push starts 112° round the hinge, radius 50 cm, z 0.452 m, +45° hand turn. Push 45° round, then withdraw. | 5 joint, 4 pose, 6 blend. 9 free-space plans and 4 local-leg attempts in the node summary. | About 50 s, including 20 s of execution. | Left follower, coupler and pad on the slab. Same legacy armrest intersection at home. | 50.82°, maximum joint error from home 47.68°. |

The cyclic trace replay found no arm contact with the cabinet, strips or fridge body in these two runs. The twin model still contained the legacy `chair_seat_scan_05` box, which intersected the upper arm by up to 6.7 mm at the start. The revised planner seat had already removed this overlap in its collision model. Contact and angle are measurements from the twin. Push start and target angles, clearances in the cuRobo world, and action success are planner or controller results.

Starting from the default 45° target, the legacy close relies on continued door motion after the hand withdraws. The twin applies Coulomb hinge friction and a narrow, triangular closing torque near the stop, based on the measured opening force curve. These baseline runs used the staged 0.6× plant calibration (1.75 N·m Coulomb friction, 14.81 N·m restoring torque peak at 2.53°, zero beyond 3.31°). The door never reached that range. The model has no separately calibrated latch, closing-force curve or magnetic-seal hysteresis. The 26–40 N measured to break the real seal on opening gives no validated closing threshold.

The run directories on muk are `~/ws13-sim-data-close/run.FtakJJoN` and `~/ws13-sim-data-close/run.MsM2kSy5`. They contain the action logs and cyclic traces. The planner and graph were stopped after each baseline.
