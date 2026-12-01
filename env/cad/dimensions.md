# CAD cabinet dimensions

The twin imports the same bay data the workstation used for the collision check. Fixed boxes are the 16 STEP panels, six tape-derived face strips, and an inferred left-wall allowance. Depths below are measured from the CAD fridge case front. The microwave's offsets on the countertop remain photo estimates. The fridge's free-edge offset from the handle changes from 43.0 to 82.6 mm (+39.6 mm), to match the collision checker's centred door and hinge-on-edge approximation.

| Dimension | Previous station | CAD union | Change in mm |
| --- | ---: | ---: | ---: |
| Fridge carcass outer width | 606.4 | 584.2 STEP / 596.9 with inferred left wall | −22.2 / −9.5 |
| Fridge carcass inner width | 511.2 | 558.8 | +47.6 behind front stiles |
| Fridge front opening | 511.2 | 511.2 | 0 |
| Fridge side/shelf thickness | 47.6 | 12.7 | −34.9 |
| Fridge taped face strip width | 47.6 for stiles | 47.6 stiles and horizontal face strips | same width, horizontal strips now represented |
| Left plywood wall thickness | legacy 47.6 on all depths | 25.4 inferred (STEP 12.7 + 12.7 allowance) | −22.2 |
| Side strip depth | full 610.0 legacy wall | 19.05, proud | −590.95 |
| Closed door setback from front lip | 10.0 assumed | 0 nominal, −5 to +16 range | −10.0 |
| Closed door setback from CAD front | used lip as front (10.0) | −19.05 nominal | −29.05 |
| Side strip inner overhang from CAD plywood | no separate strip | 23.8 effective; independent tape 22.225 | new overlay |
| Fridge case depth | 610.0 | 558.8 | −51.2 |
| Fridge case height including cap | 1886.0 | 1790.7 | −95.3 |
| Fridge back thickness | 12.0 | 12.7 | +0.7 |
| Fridge back lower edge | 52.4 | 0.0 | −52.4 |
| Lowest shelf top | 100.0 | 114.3 | +14.3 |
| Fridge support shelf top | 431.8 | 431.8 | 0 |
| Upper shelf underside | 1330.0 | 1346.2 | +16.2 |
| Upper shelf face strip underside | 1330.0 legacy shelf front | 1311.275 | −18.725 |
| Upper shelf front setback | 0 | 0 behind CAD front, 19.05 behind strip face | new distinction |
| Front rail on lower fridge support | no separate rail | 47.625 drop from 431.8 mm deck top | new overlay, flush to shelf top |
| Countertop width | 1200.0 | 1181.1 | −18.9 |
| Countertop depth | 640.0 | 533.4 | −106.6 |
| Countertop thickness | 35.0 | 44.5 | +9.5 |
| Countertop height | 915.0 (twin 800.0) | 768.4 | −146.6 (twin −31.6) |
| Counter intermediate shelf top | 620.0 (twin 500.0) | 520.7 | −99.3 (twin +20.7) |
| Counter case height including top | 2000.0 | 1790.7 | −209.3 |
| Counter side thickness | generic 45.0 frame post | 12.7 sheet | −32.3 relative to post |
| Counter case side depth and front setback | placeholder open frame | 520.7 / 38.1 | new CAD surfaces |
| Countertop front setback from fridge case | twin −3.7 from old case front | +12.7 from plywood; +31.75 from face-strip front | +16.4 from plywood / +35.45 from strip face |
| Counter side material between openings | separate estimated wall and frame | 25.4 | 12.7 + 12.7 adjoining sheets |

The counter adds a 12.7 mm back at depth 546.1–558.8, a toe kick at depth 139.7–152.4 and height 0–101.6, a bottom shelf at height 101.6–114.3, an under-counter top at 711.2–723.9, and an upper cap at 1778.0–1790.7 and depth 273.0–558.8. The main shelves span depth 38.1–546.1. These replace the approximate frame, solid base envelope and short backsplash.

The twin translation of the microwave station changes by −45.45 mm in X and +5.95 mm in Y. This places the countertop front at X = −12.75 mm and left edge at Y = 515.95 mm in fridge-hinge-floor coordinates. The twin inherits the CAD countertop and middle shelf heights. Both station builders produced loadable MuJoCo models on a scratch copy.

## Differences specific to the previous twin

These values compare the generated manifests at SIM3 commit `9777469` with
the CAD build. Heights are from the floor. Station X points out of the fridge
and station Y points toward the counter. The zero is the floor under the
fridge hinge.

| Dimension or position | Previous twin, mm | CAD twin, mm | Change, mm |
| --- | ---: | ---: | ---: |
| Fridge case centre along Y | 184.25 | 223.85 | +39.60 |
| Fridge left opening edge along Y at the front | −71.35 | −31.75 | +39.60 |
| Fridge right opening edge along Y at the front | 439.85 | 479.45 | +39.60 |
| Fridge case plywood front along X | 29.00 | −0.05 | −29.05 |
| Fridge opening lip front along X | 29.00 | 19.00 | −10.00 |
| Fridge case back exterior along X | −581.00 | −558.85 | +22.15 |
| Fridge back upper edge | 1886.00 | 1778.00 | −108.00 |
| Fridge side upper edge | 1886.00 | 1778.00 | −108.00 |
| Fridge lowest shelf underside | 52.40 | 101.60 | +49.20 |
| Fridge support shelf underside | 384.20 | 419.10 | +34.90 |
| Fridge upper shelf top | 1377.60 | 1358.90 | −18.70 |
| Fridge case cap underside | 1838.40 | 1778.00 | −60.40 |
| Fridge shelves, X span | 598.00 | 546.10 | −51.90 |
| Fridge shelves, Y span | 511.20 | 558.80 | +47.60 |
| Countertop front along X | 32.70 | −12.75 | −45.45 |
| Countertop back along X | −607.30 | −546.15 | +61.15 |
| Countertop left edge along Y | 510.00 | 515.95 | +5.95 |
| Countertop right edge along Y | 1710.00 | 1697.05 | −12.95 |
| Countertop underside | 765.00 | 723.90 | −41.10 |
| Counter lower/intermediate shelf underside | 482.00 | 508.00 | +26.00 |
| Microwave hinge X / Y | −110 / 1250 | −155.45 / 1215.95 | −45.45 / −34.05 |
| Microwave appliance deck / shell base | 800 / 810 | 768.4 / 778.4 | −31.6 / −31.6 |
| Microwave appliance left edge from counter left edge | 730 | 690 | −40 |
| Microwave door face behind counter front | 130 | 130 | 0 |
| Gap from fridge case plywood to counter side, lateral | 2.55 | 0 | −2.55 |

The legacy counter had a 20 mm strip at left and a 45 mm post at right.
The CAD counter uses two 12.7 mm full-depth sides, a 12.7 mm back and a
rear top cap. The 1 mm backsplash finish is a render surface on the CAD back
between the 768.4 mm countertop and 1778 mm underside of the upper cap.
The previous render used an illustrative 12 mm backsplash from 780 to
1600 mm. The 25.4 mm divider is the combined thickness of the two adjacent
CAD sides. The six taped face strips and the left-wall allowance have their
individual bounds in [bay.yaml](bay.yaml).
