# Microwave hook operator card

## Park and set up

At the December 1 mount height of **623 mm**, aim for the front of the closed bar at **[0.850, 0.150, 0.2634] m** in `arm_mount`. Use **±10 mm in X and Y** around that target as the parking tolerance. The production dry plan passed at all nine 10 mm grid points covering that box. Square the chair to the door. In `arm_mount`, +X goes into the microwave, +Y is the chair's left, and +Z is up. Begin from the Gen1.5 fridge look posture with the jaws open.

Use the [shallow-bar hook profile](hook.yaml) in a separate fridge-engine process with the microwave's registered dimensions and cabinet bay. The profile uses a centred bite, 5° tilt, an 8° firm pull, 0.02 light squeeze, 1.5 pull damping and 12° end lag at a 60° target. The goal places the grasp **35 mm above the bar midpoint**. Its withdrawal and home are both checked before the first movement. The YAML starts with execution disabled.

## Measure and check before a powered run

- With the door closed, tape the smallest gap **from the back of the bar to the door face** at the grasp height. The modeled gap is 20.1 mm. **Hold if the gap is under 15 mm** or the fingers would land on a bar mount. Use the measured bar thickness, face standoff and hinge registration to run the dry goal.
- Confirm the microwave is bolted to the counter before applying any arm load. Hand-open the empty appliance by pulling the bar alone and measure the peak breakaway force with a spring scale in the arm's initial pull direction. **Hold for review if the latch needs 40 N or more**, binds, or needs a button. The 40 N commissioning ceiling comes from the high end of earlier fridge breakaway measurements. The microwave latch force is a separate measurement.
- After completing the measurements, run the dry goal from the actual park. Require the stationary hook selection and `OPEN OK (dry run)` with the home preset configured. Monitor with a hand on the stop. Enable execution on the microwave process for the attended powered run.

## Dry goal

```json
{
  "engine_id": "fridge",
  "action_id": "open",
  "params_json": {
    "execute": false,
    "speed": 0.3,
    "push_open": true,
    "base_moves": false,
    "profile": "hook",
    "hook_fallback": false,
    "grasp_offset_m": 0.035
  }
}
```

## Powered goal

```json
{
  "engine_id": "fridge",
  "action_id": "open",
  "params_json": {
    "execute": true,
    "speed": 0.3,
    "push_open": true,
    "base_moves": false,
    "profile": "hook",
    "hook_fallback": false,
    "grasp_offset_m": 0.035
  }
}
```

## Watch and recover

The door should unlatch in the firm 8° stroke. The arm pauses while the jaws loosen and reclose, resumes to about 60°, releases and backs away before home. Watch the fingertips at the face, the counter lip, the case and the door's movement after release. Stop for fingertip contact, case movement, unexpected resistance or motion, loss of grip, or a stalled arm. The node also stops if residual opening force at the regrasp exceeds 13 N.

A dry refusal leaves the arm in place. A stop after grasp can leave the hand holding the bar. Stabilize the situation before restoring control. Use the dry `release_only` request to check the exterior withdrawal from the stopped pose, then use its attended powered form if it plans and the door angle is known. If it refuses, keep the arm stopped for supervised release. Verify the hand and door are clear before requesting home.

[Twin results and transfer bundle](../REPORT_MW2.md)
