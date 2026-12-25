# Camera and color pipeline pitfalls, questions and mechanisms

Blender 5.2.0, Batch 05A. Sources/API/evidence scope: `CAMERA_COLOR_READING.md`.

| Trigger | Visible symptom / cause | Repair |
|---|---|---|
| Focal length treated as complete camera metadata | Wrong framing despite a plausible mm value | Record sensor fit/size, output/pixel aspect, pose and shift together. |
| Camera moved to compensate for a lens change | Center framing close, foreground/background proportions wrong | Fit pose and projection separately; matching one depth plane is insufficient. |
| `camera.angle_y` assumed to be rendered vertical FOV | Incorrect projection under another aspect/fit | Use actual view_frame/native projection for intended output; tested discrepancy retained. |
| Tilt used interchangeably with shift | Vertical lines converge when a level reference should not | Match intended orientation and use shift only for the corresponding off-center frame. |
| Shift expected to fix an existing arbitrary tilt | Convergence remains | Solve pose; shift does not rotate the viewing axes back to level. |
| Old `focus_distance` serialized while Focus Object is active | Wrong reconstruction of intended focus | Record active focus mechanism, target and pose, then aperture; the numeric distance may be inactive. |
| Orthographic used because a reference looks compressed | Depth ratios/parallax fail | Use the appropriate projection; a longer perspective lens at a changed pose is a different model. |
| Exposure judged by final PNG byte ratios | Incorrect brightness calibration | Exposure scales pre-view values; compare linear data with view/encoding metadata fixed. |
| Every color difference blamed on material or lights | Repeated material edits mask view mismatch | Fix input/working/display/view interpretation first; preserve a linear intermediate. |
| Display PNG treated as full radiance data | Clipped bright values cannot be separated | Retain scene-linear high-precision EXR and deliberately apply the view on export. |
| File-wide working space changed casually | Datablock colors/rendering shift across the file | Choose early and assess conversion explicitly; no global conversion is part of this batch. |
| Static RNA enum list used as complete view inventory | Valid AgX/ACES views appear absent | Use actual current settings/controlled temporary assignment; dynamic enums were not fully enumerated statically. |
| False Color source table assumed to be measured raw thresholds | Misclassified clipping | Validate the actual pipeline; observed gray 1/4/16 map to orange/red/white in this test. |
| Camera background photo treated as reconstructed environment | Other views fail or unseen surroundings disappear | Preserve actual editable geometry; reference overlays are not scene geometry. |

## Render-based questions: each no has a repair

1. Do foreground and background scale/overlap like the reference, not only the
   central subject? If no, revisit pose/depth and projection rather than only lens.
2. Are intended vertical/horizontal convergence patterns correct?
   If no, distinguish rotation, shift and scene geometry before changing props.
3. Does the focal subject remain sharp while the intended other depths blur?
   If no, inspect focus target/distance, enabled DOF and aperture under matched pose.
4. Are important highlights distinguishable where the intended delivery needs
   them? If no, inspect linear data, exposure/view and output encoding, not only lights.
5. Are colors being compared under the same known view/display conditions?
   If no, fix that contract before attributing differences to a material.
6. Does the image retain the intended appearance when saved and reopened?
   If no, inspect source/output spaces and view application. Current checks cover
   this Blender EXR/PNG path, not every player, monitor, HDR or codec workflow.
7. Is the reconstruction still valid from required additional views?
   If no, repair scene geometry/camera fitting; a reference backdrop or DOF blur
   cannot certify unseen surroundings. This batch is a controlled fixture only.

## Proposed mechanisms — not production implementation

- A camera contract should contain native projection, sensor fit/size, output and
  pixel aspect, pose, shift, clipping and active focus controls. Project landmarks
  from that contract rather than copying one mm value between scenes.
- Fit/validate multi-depth landmark relationships before optional presentation
  views. Preserve the reference-matched camera when applying object-level LOD.
- Color QC should retain linear EXR plus exact display/view/look/exposure/gamma/
  white-balance/config metadata. Multiple display variants can reuse one linear
  render, as demonstrated here; no production cache/invalidation system exists yet.
- Separate actual renderer invocations from display exports in evaluation counts.
  Seven chart views are not seven new light-transport experiments or better
  reconstruction quality. Keep comparison bytes distinct from radiance values.
- An output audit can flag obvious clipping and pipeline inconsistency, but
  physical display calibration, exact False Color thresholds and cross-app HDR
  compatibility need their own validation; no automatic fix is implemented.
