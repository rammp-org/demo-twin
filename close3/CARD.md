# Parked fridge close on ws11/close3

Use this card in the isolated twin and for independent review. Keep powered chair trials on hold. Confirm capability revision `301c255` in the launch log and the GRIP1 corrected gripper and bar geometry in the twin.

Start at the unchanged park of the completed Hook Open. The deployed Gen1.5 home joints are `[0.4711, -2.0048, 3.1208, -2.1846, 0.0614, -1.1793, 1.2785]`. Confirm a steady door at 80–100°, fully open empty jaws, the surveyed cabinet bay and armrest layers, and fresh scene RGB-D, arm feedback and cuRobo. Keep the bay and arm sweep clear.

## Dry goal

Send the `close` action with the following parameters.

```json
{
  "execute": false,
  "parked_face_push": true,
  "close_to_deg": 0,
  "chair_back": 0,
  "drive_base": false,
  "relocalize": false,
  "speed": 0.3
}
```

Confirm `executed:false`, the fresh angle and bay depth in the log, and a checked nominal route through the pad view, open-door approach, entry, press, withdrawal and home. The arm stays at home during the dry goal. The powered action measures the open pads at the view pose and checks the resulting route before going to the door.

## Powered twin goal

Set `execute:true` with the other parameters unchanged. The node also needs `allow_execute:true`.

Watch the arm present the open pads to the scene camera, observe reach, approach outside the bar, push the outer face, slow near the gasket, withdraw straight out and return home. The press uses joint impedance with an 18 N driver wrench limit, reduced to 12 N near seating. A loss of contact load in the terminal region ends the push. This is a driver estimate. Evaluate the maximum physical hand-to-door load separately from the 1 kHz plant trace. Use Stop for unexpected movement, contact, obstruction, or unreliable feedback.

Require both independent home depth bursts with the identified bar and closed face before recording `closed`. `close_unverified` leaves the door state unknown. The raw plant angle is independent of the planner and verifier.

## Recovery

Wait for the stopped goal to become terminal. Secure the door and check the arm, jaws, view and actual position. Take the same parked-close parameters with `"close_recover":true`. Send it dry with `"execute":false` to check the path. Send it powered in the twin with `"execute":true` only when that path is clear.

Recovery plans from settled measured joints and a fresh door angle. Watch the hand unload and clear the panel before it returns home. If the angular envelope permits the spring, bar or another solid to intersect the route, the arm holds. Keep the arm stopped and use the site's supported recovery procedure. Generic home and Hook Open release-only goals do not provide this door and bay clearance check.
