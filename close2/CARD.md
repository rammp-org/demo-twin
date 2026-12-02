# Parked fridge close on ws11/close2

Use this card for twin testing and independent review. The corrected twin left all three nominal doors ajar. Keep the powered goal on the twin pending the independent review and hardware qualification.

Verify the running fridge image ID and source revision against `ws11/close2` at `f6850ae`, based on hook6 `5f7b651`. Keep the deployed Gen1.5 home preset and measured armrest collision layers. The bay profile must match the actual relative positions of the cabinet stiles, hinge and door face. The side-counter stand-ins remain at zero when a measured cabinet bay is supplied. Verify the scene RGB-D stream, arm-mount calibration and planner connection.

Start with the chair stationary at the park of the completed Hook Open. Confirm the door is steady at 80–100°, the arm is at home, and the jaws are open and empty. The deployed home joints in radians are `[0.4711, -2.0048, 3.1208, -2.1846, 0.0614, -1.1793, 1.2785]`. Leave `open_record_closed_face` at its default for ordinary opens. An optional pre-open capture needs a visibly closed door and a clear view of the bar and panel.

## Send the dry goal first

The direct fridge action is `close`. Use these action parameters.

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

Confirm `executed:false` and the `parked face push` log. The dry goal checks the live home, jaws, bay and starting angle, then plans the outside approach, entry, swing, straight withdrawal and return. Check the predicted placement and world against the observed bay. The dry goal ends with the arm and door stationary.

For a powered twin run, set `execute` to `true`. The node must also have `allow_execute:true`. Keep the sweep clear. Watch the wrist around the bar and the cabinet stiles, the door following the hand, the hand backing off along the face normal, and the arm returning to home. The contact phases use lower joint stiffness and tighter tracking tolerances. The push slows as it approaches the gasket capture region and withdraws from there. The load watch uses an 18 N driver wrench threshold. The wrench trip threshold and the physical contact force are separate measurements. Use Stop immediately for unexpected movement, noise, contact, loss of feedback, or a door that binds.

Closure requires fresh depth and the bar at the closed location after the arm returns home. Confirm the real seal and hinge behavior independently when hardware commissioning is authorized.

## Stop and recover

Wait for the stopped action to reach a terminal state. Secure the door and check the jaws, arm, actual angle and bay. If the arm can move safely under site procedure, send the same parked `close` goal with `"close_recover":true`, first dry and then powered when authorized. Recovery observes the door and checks the withdrawal and return from the measured settled joints against its angle envelope. A refusal or uncertain scene means leave the arm stopped and use the site's supported recovery procedure. A generic preset and the Hook Open `release_only` goal are for different situations.

`close_unverified` leaves the door angle unknown. Check the physical door and the arm position, then use checked recovery to re-establish the state before another move.
