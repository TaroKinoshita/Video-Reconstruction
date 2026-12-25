# Batch 05A — Camera projection, focus and linear-to-display color

Date: 2026-12-05. Status: this bounded investigation is complete. Overall research,
camera fitting, advanced color/HDR and the production knowledge system remain open.

## Reading and efficient scope

Nine new whole-text pages read: Cameras, Cycles Cameras, Color Spaces, Displays
and Views, OpenColorIO, System Configuration, Output Format, Emission and the
short Color Management contents/index page. All raster figures inspected. Three
articles retain SVG diagrams visually pending and are not counted as completed
text/figure reviews. External videos, shared configs and system settings were not used.

Reused the scene lifecycle/image ownership helpers and original comparison-sheet
builder. Native camera-matrix assertions isolate projection mechanisms before
rendering. Color view variants reuse one linear render, saving six redundant
light-transport runs. Actual render and display-export counts remain separate.

## Findings that materially affect generated scenes

1. At fixed pose/sensor, 35→70 mm doubles projected width. Doubling sensor width
   as well restores the original projection; a focal-length number alone is not
   a complete camera specification.
2. Doubling camera distance with the lens matches one depth plane while changing
   near/far scale ratio from 2.0 to 1.4 in the probe. The corresponding render
   changes foreground mass relative to the posts; fitting only a center subject
   does not fit the full scene.
3. Camera `angle_y` (about 37.849 degrees) differed from actual output-frame
   vertical FOV (46.397 degrees) under the tested HORIZONTAL fit and 480/400
   square-pixel aspect. Native projection/frame calculation includes the output.
4. Shift retained a level camera's parallel verticals; upward tilt introduced
   convergence. Shift does not undo an arbitrary existing camera rotation.
5. Focus-object DOF softened other depths while keeping the near prop relatively
   sharp. Its retained manual distance is inactive; serialize the actual mechanism.
   F-stop 0.7 is deliberately exaggerated, not a production recommendation.
6. One isolated emission chart produced a 32-bit linear EXR whose sample values
   match 0.01/0.18/1/4/16 within 1e-4. Seven display views/settings were exported
   from the same Render Result, with original EXR samples unchanged afterward.
7. Standard maps linear gray 1 and 4 both to 255 in the tested SDR PNG; AgX maps
   them to 197/233. AgX Exposure +1 changes the 0.18 patch from code 118 to 154,
   not a doubling of final PNG bytes. Gamma 2 is a different operation.
8. Static RNA enumeration returned NONE for some dynamic color controls, while
   actual temporary assignments accepted the expected AgX/Standard/Neutral/
   ACES2/False Color/Raw views. Do not equate that static enum list with support.
9. The source False Color table must not be blindly used as verified raw-linear
   clipping thresholds: actual gray 1/4/16 exported orange/red/white in this
   pipeline. Further threshold/transform calibration remains pending.

## Evidence and limits

Seven camera renders: Cycles CPU, 480 × 400, 32 samples, four threads, seed 0,
denoising and AgX. One chart render: one sample, no denoising, zero bounces,
isolated emission patches. Seven sRGB 8-bit chart PNG exports add no new renders.
In total **eight renderer invocations, 14 final PNG presentations and one linear
EXR**. Five comparison sheets plus the False Color PNG were visually inspected.

New code: `src/vrecon/scene/manual_camera_color.py`. Actual schemas, projection
assertions, linear samples, source/file hashes, encoded PNG center samples and
clean-state evidence are retained in the four `evidence/camera_color_*_5_2_0.json`
files. Encoded byte comparisons are not physical luminance or a calibrated monitor.

No panorama/custom camera render, tracking/distortion fit, physical monitor/HDR
calibration, white-balance sweep, config conversion, clipping-indirect experiment
or external-player/video test was performed. The chart does not establish material
albedo accuracy or film reconstruction quality. System/working-space guidance
was read as versioned documentation, not applied as user-machine changes.

Original Scene, empty filepath, three objects and file-wide Linear Rec.709 working
space were preserved; no owned research scenes/data/images remained. No film
frames, external assets/configs, downloads, paid services, external Claude, V2V,
commit or push. The separate Claude comparison stays paused.

## Deliverables and cumulative checkpoint

`CAMERA_COLOR_READING.md` retains detailed prerequisites/options/source distinctions;
`CAMERA_COLOR_PITFALLS.md` includes failure/repair pairs, visual questions and
unimplemented production proposals. Three cards added: camera projection,
camera focus and linear color output. Existing notes now include the measured
FOV/shift and linear-versus-display distinctions.

Cumulative: **84 full-text pages, 72 complete text-and-figure reviews,
87 actual final diagnostic renderer invocations, 93 final display PNGs and
26 cards (each at most 30 lines)**. Initial-priority text coverage **80/987
(8.11%)**, with 68/987 including all figures. Counts include short index pages;
they do not represent weighted overall work completion. Extraction remains
2,361/2,361 complete.

Next bounded batch: 05B, world/environment and remaining light/sampling
prerequisites. Retain advanced camera/color, material, SVG and Cloth cases in
the ledger rather than implying complete feature certification.
