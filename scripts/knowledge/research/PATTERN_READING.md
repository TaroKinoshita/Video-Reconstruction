# Material patterns and coordinate transforms — Batch 04D

Read in English on 2026-12-06. Target manual 5.2; live Blender 5.2.0 LTS,
Cycles CPU, Linear Rec.709 working space. Full text of seven articles and all
18 unique raster figures inspected. Four new articles; three full revisits.
No production knowledge server or model-quality comparison was run.

## Reading and source boundaries

New: Brick Texture, Gradient Texture, Mix Color, and the interface Color Ramp
widget reference. Revisited: Mapping, Map Range, and shader Color Ramp. The
widget is a narrow prerequisite outside the initial priority prefixes. Embedded
Color Ramp/Mix examples include older compositor screenshots; these were read
and inspected as documentation, not implemented as a compositing workflow.
The Mix screenshot shows Float/Vector/Color; actual API also exposes Rotation.
Figure labels and socket names must not override inspected runtime identifiers.

## Brick pattern

Brick Color1/Color2 select alternating colors; Mortar is separate. Scale affects
the entire coordinate pattern; Brick Width and Row Height are relative to that
scale. Mortar Size zero removes mortar; Mortar Smooth softens its transition.
Bias favors a color, and offset/squash frequencies control periodic row changes.
The example shows the joint pattern rather than independent mesh bricks.

Runtime inputs are `Color1`, `Color2` (no spaces), `Mortar`, `Vector`, `Scale`,
`Mortar Size`, `Mortar Smooth`, `Bias`, `Brick Width`, `Row Height`. Factor's
display name is `Factor`, identifier `Fac`. In the explicit constant-coordinate
test (Scale 1, width .5, height .25, mortar .02, smooth 0, offset 0), Factor
was 1 at (0,0,0), 0 at (.25,.125,0). At that interior, Bias -1 yielded Color1,
Bias +1 Color2. These are selected samples, not exhaustive boundary/random tests.

For recessed joints, use a positive brick-interior height (`1-Factor`) or an
equivalent explicit polarity convention. The three planar comparisons retain
the same four vertices/one face. Bump changes shading normals only. Color is
linked separately; Factor remaps roughness .5–.85 as an arbitrary diagnostic,
not a measured clay/mortar preset. Offset .5 gives alternating rows in displays.

## Mapping and coordinate ownership

Point transforms coordinates S then R then T; a larger coordinate scale makes
the visible sampled pattern smaller, and positive coordinate translation moves
the sampled pattern oppositely. Texture applies the inverse transformation,
supporting intuitive visible texture placement/size. Vector omits translation;
Normal uses inverse transpose with normalization. Rotation follows XYZ; Python
Euler values are radians. Location exists only for Point/Texture, and disappears
from runtime inputs for Vector/Normal. An initial atlas setup assumed Location
existed for all modes and failed before rendering; corrected by checking inputs.

With p=(.2,.3,.4), T=(.1,.2,.3), Rz=pi/2, S=(2,3,4), decoded results matched:

| Mode | Output |
|---|---|
| Point | (-.8,.6,1.9) |
| Texture | (.05,-.0333333,.025) |
| Vector | (-.9,.4,1.6) |
| Normal | (-1,1,1)/sqrt(3) |

The Mapping source example rotates a Position-driven Checker field 45 degrees.
Display controls instead use explicit Object coordinates, a unit-scale 2 by 1.2
plane, and Mapping Scale (2,2,2). Texture mode visibly produces larger bricks
than Point. Do not copy these values as SI brick dimensions without defining
coordinate source, transforms, UV/projection and axis conventions. Curved/side
surfaces, seams, nonuniform Object transforms and zero scales are untested here.

## Gradient, remapping and typed mixing

Gradient defaults to Generated coordinates when Vector is unconnected. Its
seven documented shapes use X, XY average, inverse vector length, or angle
around Z as appropriate. The montage illustrates all types in object space.
The text describes Linear as directly outputting X. **In this runtime probe**,
Factor at X=-.5/.25/1.5 was 0/.25/1: do not rely on an unbounded coordinate
pass-through. Radial at (0,1,0) was .75; no full phase/seam test was performed.
Use explicit Separate XYZ if unbounded coordinate extraction is required
(recommendation; that alternative was not rendered in this batch).

Map Range supports scalar/vector types and Linear, Stepped, Smoothstep,
Smootherstep; Steps matters for Stepped. Clamp limits to the target range.
The documentation example remaps Noise to -1..1. Our scalar linear test maps
1.5 from 0..1 to .2..8: clamp on .8, off 1.1. Degenerate/reversed intervals,
vector mode and all interpolation modes were read/API-enumerated, not sampled.

Modern `ShaderNodeMix` has Float, Vector, Color and Rotation types; Vector can
use uniform/nonuniform factors. Color exposes blend operations. Clamp Factor
and Clamp Result serve different roles. Our Float A=.2/B=.8/Factor=1.5 produced
.8 with Clamp Factor on, 1.1 off. No test claim for all Color blend operations,
Rotation, vector factors, alpha blending or Clamp Result. Select active enabled
typed sockets: Factor/A/B/Result labels are duplicated across types. The older
compositor blend/contrast/watermark illustrations are not current shader APIs.

## Color Ramp

Factor selects along stop positions; stop alpha and Color output are distinct.
The widget provides adding/removing/reordering stops, positions/colors, RGB/HSV/
HSL modes and RGB interpolation variants or hue-direction choices. UI tools
and every interpolation/hue mode remain documentation-only in this batch.
RGB Linear, left blue alpha0/right red alpha1 at Factor .25 yielded Color
(.25,0,.75), Alpha .25. Connecting Color to an emission color did not create a
transparency setup. The manual's mask/colorization figures use compositor
outputs, and should not be copied as a shader transparency recipe.

## Verification, retrieval and limits

One 500x400 emission atlas covered 18 constant conditions. Signed/HDR values
were encoded as .5+.1*value and decoded from 32-bit **linear EXR** center pixels
before display conversion; all expected values matched within 1e-4. The PNG is
only an inspected presentation of encoded values, not the numerical evidence.
Three 480x360,16-sample planar material renders and a labeled comparison were
inspected. Four actual render invocations; four display PNGs. No excluded render
trials; one pre-render setup error. Source-only features above are not promoted
to tested claims. All temporary research IDs removed; original Scene, empty
filepath, three Objects and Linear Rec.709 retained.

Routine model payload: `cards/brick_pattern.md` and mandatory conditions in
`pattern_recipe_metadata_v1.json`. Optional deeper reading is this note; optional
raw API, linear pixels, figures and render hashes are in linked evidence. This
division reduces routine context; no retrieval relevance/model benefit is measured.

Visual checks: Is spacing/orientation appropriate? If no, inspect coordinate
source and Mapping mode before changing scale. Are joints shaded with intended
polarity? If no, inspect Factor and Height links. Are silhouette/contact gaps
needed? If yes, add editable geometry rather than increasing Bump. Does a mask
change the intended channel only? If no, separate color/roughness/height/alpha.

Proposed production builder (unimplemented): require coordinate convention,
reference dimensions, joint polarity and geometry LOD before constructing the
graph; resolve sockets by active type and preserve a separate editable wall/prop.
Next reading should broaden hard-surface mesh operations rather than add more
material parameter variants without a reconstruction failure requiring them.
