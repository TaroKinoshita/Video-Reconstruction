# Cloth-surface and normal-data pitfalls, questions and mechanisms

Blender 5.2.0, Batch 04C. Sources/API/render scope: `CLOTH_NORMAL_READING.md`.

| Trigger | Visible symptom / cause | Repair |
|---|---|---|
| Sheen treated as fiber geometry | Fuzzy highlights but smooth outline/no actual threads | Build required folds/seams/fibers separately; sheen changes reflection response. |
| Base Roughness confused with Sheen Roughness | Adjusting the wrong lobe | Set the intended Principled layer explicitly; matched sphere sweep inspected. |
| Lower opacity used as diffuse cloth transmission | Sharp background or disappearing sheet | Choose diffuse transmission when supported by appearance; don't substitute Transparent blindly. |
| Mixed Translucent recipe treated as a measured fabric | Brightness mistaken for calibrated transmittance | Record component colors, mix probability, lights and geometry; fit/validate separately. |
| RGB normal map loaded as sRGB color | Direction values altered; shifted/biased highlights | Use Non-Color for the data image; wrong-color-space comparison rendered. |
| OpenGL/DirectX convention mismatched | Wrong green-axis response | Match the known map convention, avoiding a second manual green flip. Biased fixture pair inspected. |
| Image UV differs from tangent UV | Incorrect orientation/highlights despite valid map names | Set both to the same intended layout; mismatched-basis comparison rendered. |
| Strong normal mapping expected to fix outline | Highlights change, flat silhouette remains | Add actual geometry for required silhouette/grooves; all normal cases stayed four vertices/one face. |
| Same image datablock reused with conflicting interpretations | Changing one node's image color-space affects other uses | Deliberately separate datablocks when needed; own/clean test images rather than mutate existing assets. |
| Tangent node inserted as if it were the normal conversion | Wrong vector role/anisotropy wiring | Distinguish anisotropic tangent direction, image coordinates and RGB-to-normal conversion. |
| Smart image filtering assumed universally supported | Unsupported sampling expectation | Read the Cycles/OSL precondition; choose/test suitable interpolation rather than trusting its name. |
| Normal-map Base copied into true displacement without matching bake | Incorrect combined normal response | Distinguish Original/Displaced basis; this combination remains runtime-pending. |
| Mix Shader called a physical top layer by default | Wrong layering interpretation | Treat its factor as BSDF selection probability; use appropriate layered models for coats/sheen. |

## Render-based questions: each no has a repair

1. Does fiber-like reflection suit the intended finish without washing out the
   base? If no, adjust the sheen layer's weight/roughness/tint under fixed lighting.
2. Are macro folds, hems and required silhouette details actually present?
   If no, edit/simulate geometry; neither Sheen nor Normal Map creates them.
3. Does backlighting illuminate the sheet while preserving the intended diffuse
   appearance? If no, distinguish diffuse transmission, straight transparency,
   opaque shading and the actual light placement before changing opacity.
4. Are expected bumps/directions lit consistently with the intended map?
   If no, inspect data color-space, convention and UV/tangent agreement first.
5. Does the material still look correct along seams and from required angles?
   If no, inspect UVs, tangents, encoding and geometry. Current single-quad tests
   do not establish seams, mirrored islands or all-view/deformation correctness.
6. Are intended grooves or folds visible in silhouette/contact shadows?
   If no, add real geometry where needed instead of increasing normal strength.
7. Can a convention error be distinguished using the test pattern?
   If no, use a directionally asymmetric control; symmetric periodic patterns
   can hide an error behind similar-looking phase-shifted highlights.

## Proposed mechanisms — not production implementation

- Material texture contracts should include semantic role, encoding convention,
  color-space, UV layer and normal basis rather than only an image filename.
  Validate compatible combinations before assigning a generic shader graph.
- Separate detail budgets for silhouette/folds, surface normal variation, sheen
  and diffuse transmission. They solve different visual requirements and should
  not be one generic "fabric detail" slider.
- Use a small asymmetric normal fixture as a renderer/asset ingestion check.
  The original fixtures and render procedure exist; automated pixel acceptance
  thresholds, cross-OCIO/platform tests and production ingestion are unbuilt.
- Keep image interpretation changes scoped to owned datablocks. A knowledge
  tool should report why sharing an image can propagate color-space changes.
- A curtain builder should distinguish its geometry/simulation specification
  from the surface-material recipe. The static analytic sheet here demonstrates
  shader differences, not collision, caching or production fold generation.
