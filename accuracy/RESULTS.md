# Fridge geometry against the 11–30 recordings

The calibrated kitchen matches the scene-camera bar axis to **0.7 px (0.17 cm)** RMS. In the same frame the **door outline is 12.0 px (3.88 cm)** and the **cabinet edges are 9.4 px (3.09 cm)** off. The exposed fridge body is **8.1 px (2.66 cm)** off in a later frame. At the wrist the bar is **0.26–0.97 cm** off along the sampled approach, even as the pixel error grows up to 29.6 px at close range. These are image-plane discrepancies at the model's projected range.

The survey priorities are the real cabinet opening and appliance inset, the pin's position from the edges of the door, and the camera-to-cabinet and chair-to-floor transforms measured with an independent reference.

| Recording and feature | Calibrated RMS, px / cm | Scene registration diagnostic, px / cm |
| --- | ---: | ---: |
| Scene look, door outline | 12.0 / 3.88 | 8.1 / 2.21 |
| Scene look, handle straight section | 0.7 / 0.17 | 11.9 / 2.98 |
| Scene look, cabinet edges | 9.4 / 3.09 | 5.8 / 1.55 |
| Scene open, visible outer carcass edges | 8.1 / 2.66 | 5.0 / 1.61 |
| Wrist look, bar / door free edge / right stile | 7.1 / 0.86 · 8.0 / 0.99 · 6.7 / 0.84 | — |
| Wrist early approach, same edges | 2.7 / 0.26 · 15.6 / 1.66 · 14.4 / 1.39 | — |
| Wrist mid approach, same edges | 14.0 / 0.87 · 35.2 / 2.50 · 27.4 / 1.99 | — |
| Wrist late approach, same edges | 29.6 / 0.97 · 52.2 / 2.53 · 29.3 / 1.31 | — |

RGB and depth came from run `20261201_012650_open` and the same run's full-rate `open-003-speed06-202643` supplied joint samples and phase times. CameraInfo gave 640×400 pinhole images with zero distortion for both cameras. All six scored colour and depth pairs shared a capture stamp. Nearest recorded joint stamps were within 10 ms. Each edge uses twelve samples along a manually labelled visible section. On the wrist only the door's free edge and right cabinet stile remain consistently visible. The open fridge outline is read near the white liner's boundary where it meets the black body, which adds ambiguity to the body score. Model surfaces come from the generated fridge manifest.

MuJoCo's wrist transform from recorded joint angles agreed with bag TF within **0.60 mm and 0.044°** across the four scored wrist frames. The scene transform matched the bag to numerical precision. The comparison verifies the numerical calibration and arm kinematics. Physical camera pointing was tested by fitting two angles to the closed scene door edges while holding the camera centre fixed. Applying +1.82° optical yaw and +0.92° pitch improves the door, cabinet and body edge scores and worsens the held-out handle. REAL1's earlier contrast registration inferred about 7 cm of pointing displacement using its closed-face outline assumptions. This fit moves the projected bar by about 3.5 cm. The differences and the residuals support a combined camera/scene discrepancy. An independent surveyed target is needed to assign a physical angular error to the camera alone.

## Depth and hinge

On the right wood stile, calibrated depth RMSE is **0.68 cm** with the door closed and **0.85 cm** with it open, over 1,040 points each. Open fridge liner depth is **1.88 cm** RMS over 881 points where the selected real ROI intersects the model liner. Registration increases the matched open-liner area to 2,414 points and its discrepancy to 2.96 cm RMS. Wrist bar patch RMSE is **0.17, 0.13 and 0.76 cm** at look, early and mid approach. The late view places the model bar at 12.6 cm, below the 18 cm stereo validation threshold. The isolated readings greater than 18 cm disagree with that surface and are excluded. The closed black door is a stereo failure case, comparing to the model at **9.05 cm RMS** and **16.4 cm absolute 95th percentile** with calibrated pointing. Door-registered absolute 95th percentile is **12.4 cm**, consistent with REAL1's warning. The trusted patches were selected away from boundaries and checked at multiple poses. Optical z is measured separately from the image-plane scores.

The model hinge in `arm_mount` XY is **[0.7841, 0.4027] m**. The fridge node's real held-arc fit is **[0.7849, 0.4188] m**, 1.61 cm away, with a reported 0.399 m tool radius over 44°. A robust circle fit on bag TF excluding the first 3° gives [0.7968, 0.4314] m, **3.14 cm** from the model. The model-axis radial RMS is **2.67 mm**, against **0.99 mm** about the fitted axis on the same samples. Cutting the first 1°, 3° or 8° puts the fit **2.44–4.99 cm** from the model. Held tool position, door seal motion and the short arc limit hinge identification. The physical bar’s model radius is 0.3785 m. Tool contact geometry makes its measured path radius a separate quantity.

## Comparisons

- [Scene look RGB](../media/accuracy/scene_look_rgb.jpg) and [optical depth](../media/accuracy/scene_look_depth.jpg)
- [Wrist look RGB](../media/accuracy/wrist_look_rgb.jpg) and [optical depth](../media/accuracy/wrist_look_depth.jpg)
- [Wrist mid approach RGB](../media/accuracy/wrist_approach_mid_rgb.jpg)
- [Scene look projection](../media/accuracy/scene_look_projection.jpg), [open-body projection](../media/accuracy/scene_open_projection.jpg) and [wrist look projection](../media/accuracy/wrist_look_projection.jpg)
- [Raw metrics, including individual edges and pixel coverage](metrics.json)

MuJoCo RGB is visibly smoother in light and material than the recording, especially the black bar, the specular door and the cluttered worktop. These frames establish geometric alignment. End-to-end SAM 3 image detection remains untested in this comparison.
