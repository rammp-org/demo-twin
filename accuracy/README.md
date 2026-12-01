# Geometry validation

Run on a CPU host with `numpy scipy opencv-python-headless rosbags` installed. The sampler opens the ROS 2 recording directly and does not start ROS or write into the recording.

```sh
python ws13-sim/accuracy/read_bag.py "$BAG" "$OUT/samples"
python ws13-sim/accuracy/measure.py "$OUT/samples" "$ANNOTATIONS" \
  --kitchen "$BUILD/kitchen.json" --parts "$BUILD/ramms/fridge/manifest.json" --out "$OUT/accuracy"
```

For a new bag, create annotations against the JPEGs from the first command, using the frame names and exact header stamps in `samples.json`. Label only visible straight portions of the edges. The JSON's `frames` maps each frame label to a `stamp`, and `edges` maps the named model edge to its two measured image pixels. See `edges()` in `measure.py` for the names. Set `endpoints: true` when both model segment ends are unambiguously visible. Set `register: true` on the first closed scene image to fit optical yaw and pitch to its door edges. An annotation may include interior depth rectangles `[x0, y0, x1, y1]` tagged with the relevant manifested part names and whether the surface is trustworthy. Keep rectangles several pixels away from occlusion boundaries.

The result reports line-normal RMS and 95th percentile in pixels and in depth-scaled centimetres in the optical plane. Centimetres here describe an image-plane discrepancy at that range. Independent 3D evidence comes from the camera depth comparison and the stamped tool arc. The scene rotation fit absorbs camera pointing, fridge placement and shape into two angle parameters. Its closed-door residual is conditional on that fit. The bar, cabinet and open carcass are held out of registration. The raw calibrated projections retain the actual mount and parked model. A separate check compares the calibrated camera poses with the recording's TF.

Mean depth reliability is assessed per patch. Signed depth error is observed minus predicted depth along the optical axis. Depth on the black closed door is included as a diagnostic for the stereo failure documented by REAL1. The fitted hinge uses the recorded tool point during the held swing, excluding the first three degrees where the seal deforms. A contact tool point has different radial offset from the pin than the physical bar front.

The overlay files place real image labels beside the projected edges. They can reveal clipping or questionable annotations before interpreting a scalar score.

For the published data, use the small run bag together with REAL1's decoded full-rate timeline.

```sh
D=ws13-sim/accuracy
REAL=/mnt/data/ws11-fridge-chair-data/20261130
RUN=$REAL/all/20261201_012650_open
TIMELINE=/mnt/data/ws11-fridge-real1/open-003-speed06-202643
python "$D/read_bag.py" "$RUN/bag" "$OUT/samples" \
  --timeline "$TIMELINE" --select "$D/run-003-annotations.json"
python "$D/measure.py" "$OUT/samples" "$D/run-003-annotations.json" \
  --kitchen "$BUILD/kitchen.json" --parts "$BUILD/ramms/fridge/manifest.json" --out "$OUT/accuracy"
ws13-sim/env/python.sh "$D/render_pairs.py" "$OUT/samples" --build "$BUILD" --out "$OUT/renders"
```

`render_pairs.py` uses the generated MuJoCo cameras and the nearest recorded seven arm joints. It saves per-camera RGB and optical-depth comparisons and checks the simulated camera pose against the bag TF.
