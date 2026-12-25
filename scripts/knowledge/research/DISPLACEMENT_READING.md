# Shader displacement, adaptive geometry and diagnostic data

Batch 05C, 2026-12-06 JST. English research notes, not a feature certification.

## Reading boundary

Four new entire-text articles: Cycles Render Subdivision, Vector Displacement,
Geometry shader input and Render Passes. The first has no figures; all four raster
figures across Vector Displacement and Geometry were inspected. Render Passes has
two SVG combining diagrams still visually pending. Reused the previously reviewed
Subdivision Surface modifier, Material Displacement and scalar Displacement pages;
their rereading adds no new article count. No compositor article is counted.

Sources, relative to the offline manual root:

- `render/cycles/render_settings/subdivision.html`
- `render/shader_nodes/displacement/vector_displacement.html`
- `render/shader_nodes/input/geometry.html`
- `render/layers/passes.html`
- Reused: `modeling/modifiers/generate/subdivision_surface.html`,
  `render/materials/components/displacement.html`,
  `render/shader_nodes/displacement/displacement.html`.

## Mechanisms and prerequisites

A scalar Displacement node feeds Material Output Displacement. Height minus
Midlevel, multiplied by Scale, provides displacement along the normal. Texture
coordinates, texture scale and mesh density are separate decisions. The default
material method is BUMP: merely wiring displacement does not prove a moved surface.
True displacement needs sufficient geometry; BOTH combines geometry with shading
detail. The manual's suggested memory balance is conditional: at very fine actual
subdivision, keeping bump can add cost. No memory/speed comparison was measured here.
Image-based height should be data rather than display color; the source recommends
16/32-bit floating maps for true displacement and Cubic interpolation to reduce
stepping. Those image-map recommendations were not independently rendered here.
Unique displacement per Cycles instance is documented as unsupported; no instance
experiment was performed in this batch.

Object-space scalar displacement follows owner scale; World-space displacement
ignores that scale for the displacement amount. This does not undo the owner's
transform of its original mesh. Therefore scaling a plane's local Z=.3 by 2 first
puts it at world Z=.6, before adding displacement. Negative/nonuniform rotated
transforms, custom Normal input and animated deformation remain untested.

Vector Displacement differs from scalar height: it can offset in arbitrary
directions. Object maps interpret RGB as XYZ; tangent maps use R=tangent,
G=normal, B=bitangent. Do not copy normal-map decoding assumptions onto these maps.
Tangent maps follow deformation per source; Object maps suit static meshes.
Runtime also exposes WORLD space, beyond the prose's Object/Tangent discussion.
Vector Midlevel defaults to 0; scalar Midlevel defaults to .5. The supplied vector
node figure displays Scale 1, but a newly created 5.2.0 node defaults to about .01.
Set intended values explicitly: a source illustration is not an API-default test.
The bust figure demonstrates smooth base, regular and exaggerated vector relief;
it is documentation evidence, not our own displacement-map validation.

## Adaptive subdivision is geometry, not ray sampling

In Blender 5.2.0, the Subsurf modifier owns `use_adaptive_subdivision`,
`adaptive_space`, `adaptive_pixel_size`, `adaptive_object_edge_length`.
PIXEL targets screen-space polygons; OBJECT targets object-space edge length.
The manual requires/recommends OBJECT for instanced meshes: PIXEL uses the original
object's camera-relative position. Multi-view may be inconsistent. Neither
instancing nor multi-view/animation was tested here.

Scene Cycles `dicing_rate` and `preview_dicing_rate` multiply target size;
`max_subdivisions` caps tessellation even when the target requests finer detail.
`offscreen_dicing_scale` trades off outside-camera geometry against reflection/
shadow quality. `dicing_camera` is present and can stabilize the subdivision
reference for a moving render camera per source. Only existence was checked for
the camera pointer; crawling/offscreen behavior was not rendered.
The old `scene.cycles.feature_set` attribute is absent on this installation;
do not add an old Experimental-feature toggle without checking the actual API.

## Independent numerical and visual evidence

Five orthographic plane renders encode Geometry Position Z as neutral emission,
write 32-bit linear EXR and reload the center RGB. This checks shading-point world
position after render-time displacement without mistaking a viewport mesh snapshot
for Cycles tessellation. Plane local Z=.3, Height=1, Midlevel=.5, Scale=.2:

| Case | Owner Z scale | Space | Expected and observed Z, rounded |
|---|---:|---|---:|
| BUMP | 1 | OBJECT | .3 |
| DISPLACEMENT | 1 | OBJECT | .4 |
| BOTH | 1 | OBJECT | .4 |
| DISPLACEMENT | 2 | OBJECT | .8 |
| DISPLACEMENT | 2 | WORLD | .7 |

Every RGB channel passed absolute error < .0001. Their viewport evaluated plane
still has 9 vertices/4 faces at the undisplaced position: that snapshot alone
would miss the true displacement. An open plane's signed-volume field is not a
physical volume. Constant height checks displacement amount, not bump derivatives,
image precision, varying-map reconstruction or Both's fine-detail behavior.

Four additional raised sphere renders use the same Object-coordinate Noise,
Scale=5, Detail=2 and displacement Scale=.22. BUMP keeps a smooth circular outline;
ordinary true displacement and adaptive PIXEL/OBJECT change the outline. The
adaptive images sample relief differently from the fixed Simple-level-2 case.
Do not rank those images as an equal-density/performance benchmark. PIXEL target=2,
OBJECT edge=.03, scene multiplier=1, maximum subdivisions=6 are bounded fixture
choices, not recommended production presets. Sphere center=.85 deliberately
separates it from the floor; this is not a grounding/contact-quality experiment.

Nine actual renders, nine PNG presentations; the five EXRs are underlying numeric
renders, not five additional invocations. CPU, four threads, 480x400, seed 0;
numeric cases 1 sample/no denoising; appearance cases fixed 32/CPU OIDN, AgX.
Adaptive ray sampling is off. No internal render-time triangle counts, memory,
timings, convergence or production detail policy were measured.

## Render data: what could be diagnosed later

Geometry Position, Normal, Tangent, True Normal and Incoming are world-space
shading data. Normal includes smooth/bump effects; True Normal represents geometry.
Volumes expose only Position/Incoming. Pointiness and Random per Island are marked
Cycles-only. The supplied Random-per-Island Array screenshot illustrates intended
behavior with an older modifier UI; it does not validate the current asset API.
Only Position Z was rendered in our own fixture.

The Render Passes article was read fully as a diagnostic prerequisite, not a
request to implement compositing or footage projection. Position/Normal are world
space. Depth/Position/ObjectIndex/MaterialIndex are not antialiased; sampling edges
as exact coordinates is unsafe. Alpha Threshold changes which surfaces write
data. Depth can be noisy with DOF/motion blur; source suggests Mist as an alternative.
UV uses the active render map in RG, B=1; motion Vector stores previous/next screen
motion and is disabled by motion blur. Sample Count is normalized by maximum
samples, so it measures rays rather than subdivision density; Render Time is CPU
only. Denoising data costs memory/time and is not free diagnostic metadata.

Light passes separate illumination and surface colors; Transparent BSDF is excluded
from Transmission. Environment is directly visible World emission. AO is grayscale.
Cryptomatte handles multiple contributors and Cycles transparency/DOF/motion blur;
Asset means shared parenting, not an Asset Library item. Two contributors fit one
Cryptomatte image. AOV names must not conflict; choose Color/Value appropriately.
Light Groups provide partial Combined illumination and can be added together.
EEVEE has different pass composition and restrictions: DOF/motion blur only Combined,
Blended only Combined/Transparent, Shader-to-RGB only Combined, at most 16 Color
and 16 Value AOVs. The two recombination SVGs and all actual pass-output workflows
remain pending. Our emission diagnostic is not a Position-pass implementation.

Evidence: `evidence/displacement_rna_5_2_0.json`,
`evidence/displacement_renders_5_2_0.json`; source code and hashes are linked there.
