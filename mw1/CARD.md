# Microwave hook commissioning card

**Hold powered testing.** The complete hook preflight refused in every tested case, including the 60° candidates. The closest checked candidate completed swing validation, then refused the 50 mm withdrawal. There is no vetted dry-and-powered goal pair for this station.

## Setup to verify

- The [hook profile](hook.yaml) starts with execution disabled. It belongs in a separate fridge-engine process with its own data volume and cabinet profile. The [twin bay file](mw1-bay.yaml) uses estimated microwave placement. Register the real counter and hinge before attempting a complete dry plan.
- Start by measuring the **minimum rear gap behind the bar** at the intended height. Also measure bar depth, width and straight length, pivot depth and lateral position, and the lip and cabinet edges relative to the pivot. The modeled rear gap is 20.1 mm. The tested 8 mm bite left only **6.5 mm** to the face in some routes. Keep the centered bite for the next commissioning check.
- At the December 1 inferred mount height, the best checked 60° stroke started with the bar front at **[0.850, 0.150, 0.2634] m** in arm_mount and the grasp **35 mm above** the bar middle. In that frame +X goes into the appliance, +Y points to the chair's left and +Z goes up. The test used speed 0.3, 5° tilt, 24° final lag, an 8° firm stroke, 0.02 light regrip and damping 1.5. Its withdrawal failed validation. The unapproved settings and exact simulation request are preserved with the [test results](follow-up-results.json).
- With the cavity empty, check whether a person can unlatch it by pulling the bar alone. Measure breakaway force and the force at which the case first moves or lifts. Confirm the case remains stable before enabling an arm trial.

## Stop and recovery for a future cleared trial

Keep a hand on the stop. Watch the tips at the door face, the microwave feet, the counter lip and the elbow. After the firm stroke the door should have moved, the case should be still, and the jaws should loosen and re-close on the bar. Stop for case movement, uneven resistance, fingertip contact with the face, unexpected arm posture, loss of grip or a stalled arm.

A preflight refusal leaves the arm where it is. A stop after the firm grasp can leave it holding the door. Stabilize the door and case before restoring control. The existing `release_only` recovery plans a checked exterior withdrawal from the stopped state. If it cannot plan from that state, keep the arm stopped for supervised release. Verify the hand is clear before requesting home.

[Evaluation and bundle provenance](../REPORT_MW1.md)
