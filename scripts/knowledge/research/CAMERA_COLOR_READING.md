# Camera projection and color-management fundamentals — Batch 05A

Date: 2026-12-05. Whole text read for nine new pages, including the short Color
Management contents/index page. Eight substantive articles: Cameras, Cycles
Cameras, Color Spaces, Displays and Views, OpenColorIO, System Configuration,
Output Format and Emission. All supplied raster figures reviewed. Camera,
Color Spaces and Displays/Views retain SVG diagrams pending visual review under
the previously recorded viewer limitation; those three pages are not counted
as complete text-and-figure reviews. External videos/configurations were not opened.

Runtime: Blender 5.2.0 LTS. File-wide working space was inspected as Linear
Rec.709 and left unchanged. Only temporary scenes/cameras/display-view settings
were changed; no OS display, monitor calibration or Blender global preferences
were modified. Preserve a matched reconstruction camera rather than replacing
it with a generic attractive photographic composition.

## Perspective, sensor dimensions and the actual output frame

Sources: `render/cameras.html`, `render/output/properties/format.html`.

- Perspective makes distant objects smaller and parallel lines converge.
  Focal length controls field of view together with sensor fit/dimensions; it
  does not specify the complete camera or perspective by itself.
- Actual camera enum PERSP/ORTHO/PANO/CUSTOM. Lens units MILLIMETERS/FOV change
  entry/display representation; RNA angular values are radians. Diagnostic
  lengths 35/70 mm and sensor width 36 mm are controls, not inferred film metadata.
- Sensor Fit AUTO follows the relevant output proportions; HORIZONTAL uses
  explicit width, VERTICAL height, deriving the other rendered extent from the
  output aspect. Include resolution and pixel aspect in the camera contract.
- Native `calc_matrix_camera` projections were checked at 480 × 400, square
  pixels, HORIZONTAL fit, width 36, height 24, camera (0,-6,1.3). A one-unit segment
  at Y=0 spans about 0.162037 of frame width at 35 mm, 0.324074 at 70 mm.
  Moving objects is not needed to explain that 2× framing change.
- Setting both lens 70 and sensor width 72 recovers the 35/36 projection at
  the same pose. This is a numerical ratio control, not a recommendation to
  invent a 72 mm sensor when fitting an actual unknown camera.
- At 70 mm with camera Y=-12, the segment on Y=0 matches the 35 mm/Y=-6 width,
  but foreground/background proportions differ. Near/far one-unit segment
  ratio is 2.0 in the initial setup versus 1.4 after the dolly. The corresponding
  render shows the foreground orange prop smaller relative to the blue posts.
  Matching one depth plane does not match the whole 3D scene.
- A volumetric prop has faces off that reference plane, so matching a plane
  analytically does not guarantee every silhouette pixel of a thick prop matches.
- In this setup `camera.angle_y` is about 0.660595 rad (37.849 degrees), while
  `camera.view_frame(scene=...)` gives vertical render-frame FOV about 0.809784
  rad (46.397 degrees). Horizontal values agree around 0.950022 rad. Do not treat
  camera.angle_y alone as the final rendered vertical FOV under arbitrary aspect/
  sensor fit. Use the actual frame/projection with the intended output settings.
- Pixel Aspect X=2 changed the vertical projection in the native matrix probe.
  Non-square pixels are not a decorative image-resize option. Resolution
  Percentage preserves proportions when uniformly scaling a test render; a
  render region/crop changes delivered framing differently.
- Format source also distinguishes resolution, percentage, region and Crop to
  Region. FPS divided by FPS Base is effective rate. No animation/timing or
  cropped-region experiment was run; those settings were read as prerequisites.

## Shift, orientation, orthographic projection and clipping

Source: `render/cameras.html`; all nine raster camera figures reviewed.

- Lens shift is an off-center crop of a larger perspective field, not a rotation
  of the camera. It reframes while retaining the current orientation's convergence
  structure. It cannot remove arbitrary convergence already caused by a tilt.
- With the test camera level, `shift_y=0.16` keeps the projected vertical line's
  X coordinate constant from bottom to top. Tilting upward toward (0,0,2.3)
  changes that X from about 0.670426 to 0.656865. Rendered blue posts remain
  parallel with shift but visibly converge with tilt. The two compositions are
  close controls, not claimed to be pixel-identical framing.
- Shift units depend on fit/aspect interpretation: in this HORIZONTAL 480/400
  case shift_y 0.16 moves projected Y by about 0.192 of frame height. Do not
  promise that every shift value is the same fraction of each image axis.
- Orthographic equal-width segments at Y=-2 and Y=2 have identical projected
  widths. `ortho_scale` controls apparent extent; moving the camera along its
  view axis does not create perspective depth scaling. It is not a substitute
  for perspective simply because a reference looks compressed.
- Clip Start/End bounds direct visibility. The source notes off-range objects
  can still affect indirect light; do not delete surrounding geometry or infer
  its shadow/reflection contribution from direct visibility alone. No separate
  clipped-indirect-light render was performed.
- Extreme clipping spans can reduce raster depth precision more than ray-traced
  rendering; use values appropriate to the scene. The 0.1/100 diagnostic range
  is not a universal best range or a performance benchmark.

## Depth of field and camera display controls

Source: `render/cameras.html`.

- `camera.dof.use_dof` enables focus blur. Focus Object determines the focal
  target and deactivates the manual Focus Distance control. `focus_distance`
  can retain an old numeric value while a focus object is active; record which
  mechanism is actually used rather than serialize only that number.
- The matched 70 mm scene with DOF disabled/enabled focuses an Empty at
  (0,-2,1.3), keeping the near orange prop relatively sharp while blue posts
  soften. `aperture_fstop=0.7` is an exaggerated diagnostic, not a recommended
  lens aperture or inference about the film. Blur does not demonstrate correct
  optical distortion, motion blur, shutter, ISO or production focus fitting.
- Aperture blades >=3 produce polygonal bokeh; rotation changes orientation;
  ratio 1 is undistorted, below/above 1 changes anamorphic elongation direction
  according to the source. Those controls were read/schema-checked but not swept.
- Camera viewport Size, Show Limits/Mist/Sensor/Name, Passepartout and composition
  guides are viewing aids, not changes to camera geometry or an automatic scene
  reconstruction quality metric. Camera visualization size has no render effect.
- Safe/title/action margins and center-cut guides address delivery framing.
  The source's broadcast-standard/legal notes are not current legal advice or
  a target delivery specification for this project; no broadcast compliance claim.
- Background images can be fit/crop/stretch, offset/rotate/scale/flip and shown
  front/back for reference. They are not scene geometry or a substitute for
  modeled unseen surroundings. This investigation adds no film image, backdrop
  projection, proxy clip or camera-background reference asset.

## Panoramic and custom cameras: source and API scope

Sources: `render/cameras.html`, `render/cycles/object_settings/cameras.html`.

- Panoramic projections are Cycles-specific and unavailable in ordinary Solid
  preview according to the page. A normal perspective camera is not a panoramic
  camera with only a shorter lens value.
- Equirectangular spans 360/180 degrees, supports latitude/longitude limits and
  can represent an environment map; the source gives its default orientation
  convention. Equiangular Cubemap Face distributes resolution more evenly but
  has no those longitude/latitude limits. No environment map was rendered here.
- Fisheye Equisolid considers sensor size and focal length; Equidistant uses
  the whole sensor and is a projection model rather than a calibrated real lens.
  Polynomial fisheye maps radius through a fourth-degree angular polynomial;
  it can model real fisheye/perspective lenses but needs fitted coefficients.
- Mirror Ball is another projection, not an ordinary shaded sphere in a scene.
  Runtime panorama enum additionally includes CENTRAL_CYLINDRICAL, absent from
  this article's list; presence is not visual validation or a version-history claim.
- CUSTOM is a current camera type and uses OSL-defined behavior per source.
  No custom OSL, external scripts, panoramic fitting or tracking code was run.

## Linear working space, input interpretation and display output

Sources: `render/color_management/color_spaces.html`, `.../displays_views.html`,
`.../opencolorio.html`, `.../system_configuration.html`; contents page also read.

- Scene-linear values are used for rendering/compositing and are distinct from
  perception, image encodings and target displays. Correct image input spaces,
  working space and display/view choices are separate parts of the pipeline.
- Current file scope is `bpy.data.colorspace.working_space`, observed Linear
  Rec.709. It affects all datablocks, shader/compositor/geometry processing and
  links/appends. Choose deliberately early; converting a completed file is
  approximate and may need fixes. It was never mutated for this research.
- Linear Rec.2020/ACEScg support broader-gamut work; ACES2065-1 targets interchange/
  archival with AP0 rather than ACEScg's AP1 working primaries. D60/D65 white
  points, linear/log/display encodings serve distinct roles; a matching label
  is not evidence that an input image should use it.
- The full built-in lists were read: SDR/HDR displays, camera-native inputs,
  linear primaries, ACEScc/cct/AgX/Filmic log, utility gamma spaces, view-inverse
  spaces, Non-Color and Working Space. No input-camera decoding or gamut-changing
  workflow was validated. Non-Color remains necessary for normal/displacement data.
- Intermediate OpenEXR stores scene-linear high-precision data; a display PNG
  may contain the view transform and clip/compress highlights. "View as Render"
  controls viewing a loaded intermediate; "Save as Render" applies view processing
  for display export. Applying a second view to already transformed input risks
  a mismatched pipeline (inference), not a permission to alter the user's assets.
- File working space and the target display are not the same. Displays include
  sRGB/P3/Rec.1886/Rec.2020 and HDR PQ/HLG. A display transform cannot recover
  gamut discarded earlier in the scene or guarantee a calibrated physical screen.

## Views, exposure, gamma and white balance

Source: `render/color_management/displays_views.html`.

- Standard performs display conversion without additional tone mapping. AgX
  compresses broad dynamic range/desaturates bright colors; Filmic is documented
  as deprecated. ACES 1.3/2.0 are distinct options; source describes 2.0's gentler
  rolloff/gamut mapping. These are choices to hold consistent, not a universal
  ranking of reconstruction quality from their names.
- Khronos PBR Neutral targets base-color fidelity under grayscale lighting in
  well-exposed product scenes with mostly small bright specular areas. An
  emission chart does not validate this product/material-fidelity guarantee.
- False Color is an intensity diagnostic, not a final material palette or normal
  color rendering. Raw skips color conversion and is intended for inspection,
  not general final export. Raw assignment was accepted but not exported here.
- Look is another artistic operation. Exposure is applied before conversion as
  `value * 2**stops`; Gamma is an additional post-conversion correction, not the
  same operation. Correct display transforms already include their needed transfer.
- White balance uses illuminant temperature/tint and a near-blackbody white pick;
  arbitrary saturated colors cannot all be neutralized by that picker. Current
  properties are `use_white_balance`, `white_balance_temperature`,
  `white_balance_tint`, `white_balance_whitepoint`; guessed short `temperature`
  and `tint` names were not exposed on the view settings in this runtime.
- Dynamic color enums did not enumerate via the ordinary static RNA query
  (`NONE` was returned despite a current AgX value). Actual assignments in a
  temporary scene accepted AgX, Standard, Khronos PBR Neutral, ACES 2.0,
  False Color and Raw. Do not infer unsupported views solely from that static list.

## One linear render, seven display exports

- Original 12-patch emission geometry uses input linear RGB/Strength 1, no
  surface reflection, zero bounces, one Cycles sample and no denoising. It is a
  numerical color-pipeline fixture, not a photographed ColorChecker or material.
- Saved a 32-bit OpenEXR, reloaded it into an owned image, and checked patch
  centers against known inputs including 0.01, 0.18, 1, 4 and 16. Maximum error
  stays under 1e-4. This verifies preserved linear samples in the tested setup,
  not a radiometric calibration or monitor profile.
- The same Render Result was exported with `save_render(scene=temporary_scene)`
  under AgX, Standard, Neutral, ACES 2.0, False Color, AgX Exposure +1 and AgX
  Gamma 2. No seven independent light-transport renders were performed. The
  reloaded original EXR samples remain unchanged after all exports.
- All outputs target sRGB, Look None, curves/white balance disabled; PNG RGBA
  8-bit. Example center codes for grayscale input 0.18/1/4: Standard gives
  118/255/255; AgX 118/197/233; Neutral 105/239/253; ACES2 89/180/229.
  They are encoded display bytes, not linear energy or physical luminance.
- AgX +1 changes the 0.18 patch from code 118 to 154, not 236. The 2× factor
  applies before the view; gamma 2 instead gives 173. Comparing final byte
  ratios is not a correct exposure/lighting measurement.
- Source False Color table describes normalized luminance ranges. In this
  actual export, gray input 0.18 is gray, 1 orange, 4 red and 16 white. Do not
  treat the table as independently verified raw-linear clipping thresholds in
  this pipeline. Threshold calibration/transform interpretation remains pending.
- Input 16 clips to white in several SDR exports while the EXR retains 16.
  A tone-mapped view/8-bit file is not a guarantee of keeping all radiance detail.
- Emission page's Strength 1 "same color" language holds for these isolated
  linear samples; it is not a promise that final PNG bytes equal linear RGB.
  Its lighting-unit statements were read, not physically meter-calibrated here.

## OCIO and system/display limits: read only

- Source OCIO can be shared across applications using OCIO; BLENDER_OCIO limits
  override to Blender. Standard config includes essential ACES support; fuller
  external configurations were not downloaded, installed or activated.
- Roles scene_linear/data/aces_interchange/cie_xyz_d65_interchange/color_picking/
  default_sequencer/default_byte/default_float have distinct pipeline purposes.
  Config guidance covers OCIOv2 display/view separation, no-tone-map views,
  interop identifiers, ICC metadata and HDR naming/encoding. No custom config
  was authored or compatibility-tested.
- Automatic Display Emulation previews a target under OS color management;
  Off requires the chosen target and actual monitor setup to agree. Old configs
  can lack emulation support. The source's platform/Vulkan/wide-gamut/HDR steps
  were read as versioned documentation, not applied as system changes.
- Monitor capability/profile and transfer function matter. Source distinguishes
  sRGB/gamma2.2/gamma2.4 behavior, HDR headroom and 100-nit reference white. It
  says Blender clips beyond target HDR limits rather than automatically applying
  a video player's tone mapping. No hardware calibration or HDR viewing test.
- Source delivery guidance distinguishes HDR image versus video diffuse-white
  conventions (203 versus 100 nits) and bit-depth/codec/display requirements.
  Those are not validated output-delivery promises: only SDR sRGB PNG and linear
  EXR were created in this batch. No video or external-player test was run.

## Evidence and retained uncertainty

`evidence/camera_color_rna_5_2_0.json`: actual camera/DOF/view APIs, dynamic
assignment and unchanged global-working-space scope.
`.../camera_color_probe_5_2_0.json`: native projection checks with assertions.
`.../camera_color_renders_5_2_0.json`: seven camera renders and one chart render,
seven chart display exports, source/file hashes and clean original scene state.
`.../camera_color_export_samples_5_2_0.json`: display-encoded patch center samples.

Five comparison sheets plus False Color output inspected. Eight actual renders
produced 14 final PNG presentations and one linear EXR; these counts stay separate.
Original Scene/filepath/three objects and file-wide Linear Rec.709 are preserved;
all owned scenes/data/images cleaned up. No film frames, downloads, OS changes,
paid services, external Claude, V2V, commit or push.
Pending: SVGs, full camera fitting/distortion/tracking, clipping indirect effects,
panoramic/custom cameras, production DOF/bokeh, white-balance sweeps, true HDR/
gamut/config conversion and calibrated monitor/export compatibility.
