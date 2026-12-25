# Wood/light pitfalls, visual questions, and mechanism proposals

## Pitfalls

| ID | Trigger / symptom | Response | Evidence scope |
|---|---|---|---|
| W01 | Same material has different physical grain spacing on differently sized objects | Distinguish Generated texture-space normalization from an explicitly scaled object/UV field | Texture Coordinate and UVs & Texture Space; differing-object-size runtime test pending |
| W02 | Mapping rotation does not rotate anisotropic grain as expected | Respect Point's scale/rotate order; use an explicit orientation-before-frequency chain when intended | Mapping; 90-degree orientation comparison rendered |
| W03 | Copies on a grid all get the same noise value | Inspect sampled coordinates, scale, dimensions, fractal type, detail, and distortion; use suitable offsets or White Noise for discrete randomness | Noise integer-grid example; documentation/figure review, not a new shader-sampling test |
| W04 | Noise output is assumed to be 0–1 in all modes | Specify normalized fBM or provide a deliberate range/clamp strategy for the chosen mode | Noise / Normalize; FBM+normalize used in rendered graph |
| W05 | Bump looks like deep geometry but silhouette stays flat | Reduce normal perturbation when appropriate, or construct editable geometry for silhouette-changing detail | Bump; unchanged evaluated vertex/face counts and diagnostic images |
| W06 | A plausible ring/stripe generator is claimed to be accurate wood | Judge grain, cut, irregularity, scale, and finish; retain failed trials and distinguish a mechanism from a species model | Initial periodic trial and revised render; species accuracy untested |
| W07 | Area size edit unexpectedly changes brightness | Explicitly manage `normalize`; keep numeric energy, exposure, position, and camera settings visible in evidence | Light Objects / Normalize; four-way comparison rendered |
| W08 | A claimed doubled light output is checked by doubling PNG pixel values | Separate linear illumination from nonlinear AgX/display values and other scene contributions | Light Objects / Exposure; brighter +1-light-exposure image, no radiometric proof claimed |
| W09 | Old `Fac`, `Image`, or shortened UI labels are used as shader socket keys | Inspect actual target-version sockets; Wave uses `Detail Roughness`, shader factors use `Factor` in this runtime | Recorded Blender 5.2.0 node/socket schema |
| W10 | Math graph export identifies inputs only by display name | Record socket index/identifier; all three Multiply Add inputs display `Value` here | Supplemental RNA query: Value / Value_001 / Value_002 |
| W11 | A Portal is treated as an extra emitting window light | Keep actual environment/opening/light design explicit; benchmark portal sampling separately | Cycles / Portals; documented, performance not tested |
| W12 | A Cycles light shader is expected to behave the same in EEVEE | Branch on engine capability; EEVEE ignores these light node trees | Cycles / Nodes / Limitations; EEVEE documentation read, no EEVEE runtime test |

## Render questions and repairs

1. Is grain direction appropriate on each visible part, including its end?
   If no, fix the part's local frame and coordinate transformation order.
2. Is the grain irregular enough to avoid an unintended repetitive stripe pattern?
   If no, inspect the cut pattern, distortion, scale, and broad/fine contributions.
3. Do wood highlights remain coherent rather than looking scratched or crumpled?
   If no, inspect the height field, bump strength/distance, roughness, and filtering.
4. Does the side/back view remain a textured solid rather than a camera-facing image?
   If no, fix geometry and material coordinates; do not conceal it with one camera.
5. Do the intended source's shadow direction and softness agree?
   If no, fix position/orientation/extent/distance before adjusting exposure.
6. After enlarging a light, is the illumination still consistent with the intended change?
   If no, inspect normalization and distinguish geometry-induced illumination
   changes from an unintended total-output change.
7. Are reflections and bright areas readable without obscuring essential material detail?
   If no, inspect source placement, roughness, and light/view exposure separately.

## Reusable mechanism proposals

These are proposals, not new MCP endpoints or proven film-scene quality gains.

- **Versioned node construction:** resolve/validate actual socket identifiers,
  enum values, dynamic input availability, and engine before building a node group.
- **Part-local grain frame:** assign each editable part an intended grain axis
  and coordinate scale, then inspect top/side/end views. Explicitly decide how
  pattern scale should behave when the part's dimensions change.
- **Separate material channels:** share a broad field where useful but map color,
  roughness, and height independently. A printed stain must not automatically
  become a deep groove merely because it has strong color contrast.
- **Explicit light output policy:** record normalization, shape, dimensions,
  energy, light exposure, and scene exposure together. A shadow-size adjustment
  must not silently change the intended brightness policy.
- **Keep rejected trials:** retain the periodic-grain draft and its parameters
  beside the revision. A valid node graph is insufficient evidence of a good
  material; visual checking must be part of the production mechanism.

## Limits

Sources and exact reading coverage are in `WOOD_LIGHT_READING.md` and the ledger.
The recorded low-resolution static renders do not prove close-up realism,
animation stability, species/finish accuracy, noise/performance improvements,
EEVEE equivalence, or that detail survives V2V.
