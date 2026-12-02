# Fridge close · attended chair commissioning

Use the CLOSE1 bundle on top of chair build `6e1567b`. The candidate pushes the door's outer face with an open, empty hand and returns to the measured starting joints. Begin at the **home preset after a completed Hook Open**, with the chair still on tonight's park and the door steady at 90–95°. The action uses the door and bay geometry saved by that open.

On the twin at tonight's nominal park, all three setback cases seated the model door at 0°, returned to home and verified closure with scene depth in 37–39 s. Contact was confined to the outer slab. The sweep also found planner refusals at some shifted parks, especially at 100° open. The real seal, friction and placement still need an attended check. [CLOSE1 report](../REPORT_CLOSE1.md)

## Preparation

- Import the thin bundle from `/mnt/data/ws11-fridge-monday/chair-transfer-20261201/ws11-close1-db50559.bundle` into a checkout that already contains `6e1567b`. Fetch `refs/heads/ws11/close1` and verify revision `db50559`. Build the fridge image with the existing Hook4 commissioning recipe and verify the running fridge container uses the new image ID.
- Keep the measured armrest and exact joint goals from planner config `6d39293`. Use cab3 profile `/config/robot/cabinet-bay-20261201.yaml` with `cabinet_inflation_m: 0.04`, directed inflation, zero side counters and base motion disabled. Confirm the actual bay, strips and fridge setback at the park.
- Check the steady door angle and the empty, open jaws independently. The seven home joints in radians are `[0.4711, -2.0048, 3.1208, -2.1846, 0.0614, -1.1793, 1.2785]`. Keep the arm, door and chair sweep clear, with the stop operator at the physical control.
- Prefer a fresh Hook Open with the new build from a physically closed door. It records a scene depth reference before motion. A saved open from the old build can still plan a dry close. Powered verification without the reference uses the model face and may report `close_unverified` if the real depth and model disagree.
- Put this card, the goal JSON files and `chair-goal.sh` in the same directory on the commissioning host. Run the dry goal first. Confirm `executed:false` and the `parked face push` line in the fridge log. The dry plan checks the outside approach, push to shut, straight withdrawal and return to the starting joints. Compare the reported placement and planner world with the real bay.

## Goals

```bash
bash chair-goal.sh dry
bash chair-goal.sh powered
```

Both commands send a direct fridge `close` action with these parameters. Set `execute` to `false` for dry or `true` for powered. The powered commissioning node also needs `allow_execute: true`.

```json
{
  "execute": false,
  "parked_face_push": true,
  "close_to_deg": 0,
  "chair_back": 0,
  "relocalize": false,
  "speed": 0.3,
  "drive_base": false,
  "base_moves": false
}
```

The transfers use a driver speed fraction of 0.3. The contact leg uses the close action's existing scaled local speed. The goal uses the saved door angle. If the door or chair moved since open, re-establish the geometry before sending either goal.

## Watch the motion

1. The empty hand approaches the outside of the open door. Watch the hand, wrist and elbow around the free edge, handle, front strips and armrest.
2. The hand presses the outer face while the door follows it toward zero. Stop if contact shifts to the bar or an edge, the door stops following the hand, the arm scrapes anything, or the base moves.
3. The hand backs straight away from the face and the arm returns to home. Success requires two fresh scene depth measurements of the released door within the closed-face tolerances. Each measurement combines four frames. Verify the arm is back at the listed joint pose and check the real seal by confirming the door stays flush after unloading.

## Stop and recover

Use the demonstrated Stop or e-stop immediately for unexpected motion, contact, tracking error or missing feedback. After motion ends, verify the chair, door, jaws and arm independently and note the driver and action terminal states. Secure the door under the site procedure. Keep the sweep clear and wait for the previous action to reach a terminal state before supervised recovery.

- A stopped Close pushes with open jaws. If the arm is clear of the door, the operator can request the `home` preset at speed 0.3 after clearing the stop per site procedure and confirming the return path is clear for the actual door angle.
- `close_unverified` means the trajectory finished but the close could not confirm home or the closed face. Independently check the door and home. Start from a fresh verified open before another powered Close.
- If a prior Hook Open stopped with the jaws on the bar, use `bash chair-goal.sh release` under the site's held-gripper procedure. Expect the jaws to open and the hand to back off about 5 cm if the retreat plans. Verify physical clearance before requesting home.
- If the hand or door is trapped, feedback is uncertain, or recovery is refused, leave the assembly stopped and use the supported site recovery. Reset the physical door and park before starting again from a new supervised open.

```bash
ros2 action send_goal --feedback /go_to_preset rammp_arm_interfaces/action/GoToPreset \
  '{preset_name: home, sender_id: ws11_close1_recovery, speed_scale: 0.3}'
```
