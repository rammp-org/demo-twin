# MW3 microwave hook operator card

Commissioning reference for the Gen1.5 stock 2F-85 model and the bolted microwave. This card provides no chair clearance.

## Park and set up

Square the chair to the closed door. At the 623 mm mount height, aim for the **front of the bar** at **[0.850, 0.150, 0.2634] m** in `arm_mount`. +X points into the microwave, +Y to the chair's left and +Z up. Use the **±10 mm X/Y parking tolerance** tested at that mount height and recheck the dry goal at the actual park. Start from the Gen1.5 fridge look posture with jaws open. Use the microwave's registered bay with the separate fridge-engine [MW3 profile](hook.yaml). The parameter file starts with execution disabled.

The stock pad pivot is 23.4 mm ahead of the tool. `open_grasp_deeper_m: -0.005` takes a bite 5 mm toward the tips from that pivot, with the bar section still over the flat. Aim **35 mm above the bar midpoint**. Use the 5° tilt, 8° firm pull, 0.02 light squeeze, 1.5 pull damping, **12° end lag** and **0.3 speed**. Retain the 5 mm signed face gate, the 63.6 mm checked withdrawal and the home check.

## Measure before an attended try

- With the door closed, measure the **minimum rear gap from the back of the bar to the door face** to 1 mm at and around the selected grasp height. The twin uses 20.1 mm. **Hold below 15 mm**, if a jaw could land on a bar mount, or if the recomputed path cannot retain 5 mm of fingertip clearance over the jaw sweep. The 15 mm hold is a floor and the checked path can require a larger gap.
- Record the bar's section across the jaws and front to back, the face-to-bar-front standoff, the distances from the bar midpoint and bar centreline to the hinge axis, and the door thickness. Use the measurements and the actual mount and bay registration in the dry goal.
- Confirm the microwave is bolted to the counter and that the door releases by pulling the bar alone. Hand-open the empty microwave with a **luggage scale** in the initial pull direction. Record peak latch-release force. **Hold at 40 N or more**, or if the appliance binds or needs a button.
- With the arm parked, measure the fitted open/closed tip reaches, pad flats and distal thickness on both fingers and confirm the tool-to-chassis datum. Reconcile any difference with the stock envelope and verify position uncertainty at the parked height before trusting the face gate.
- Require `OPEN OK (dry run)` from the actual park for the stationary hook, including withdrawal and home. Check the registered obstacles and retain supervision at the stop throughout any authorized attended trial.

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

After the measurements and holds are satisfied and the actual-park dry goal passes, enable execution on the separate MW3 process and use the same request with `execute: true` for the first attended trial.

## Watch and recover

The latch should release in the firm 8° stroke. Expect a pause for the light regrip, then a pull to about 60°, release, withdrawal and home.

Stop for contact at the face, case or counter, case movement, unexpected resistance, grip creep, an arm stall or unexpected door motion after release. The node also stops if residual opening force at regrasp exceeds 13 N. A dry refusal leaves the arm in place. After a stop with the bar held, stabilize the situation and use a dry `release_only` request at a known door angle to check the exterior withdrawal. Keep the arm stopped for supervised release if that request refuses.

[MW3 evidence](../REPORT_MW3.md)
