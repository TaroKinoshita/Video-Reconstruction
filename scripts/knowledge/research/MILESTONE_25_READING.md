# Priority reading milestone: 25%

2026-12-06. Forty new entire articles read in four bounded groups.

Scope: full source text, including warnings, tables and captions. Supplied figures are queued separately; no new API, numeric or rendering validation is claimed. Source statements below are paraphrased; explicit project implications are labeled inference. Local source hashes and headings are in the reading ledger.

The milestone is 247/987 initial-priority full-text articles (25.03%), not weighted completion of all research or a model-quality result.

## Group 1: Editing UVs

Source: `modeling/meshes/uv/editing.html`

UV editing separates vertex/island transforms, packing, seam flags, pinning and unwrap. Pixel operations need an image; rounding follows snapping. Rip Move conflicts with UV Sync. Packing distinguishes concave/convex/bounds, scaling/rotation, pin locks, overlap preservation, margin method and target region. Fraction margins have extra computation cost; no measured performance claim here. Align Rotation Auto/Edge can reverse orientation, Geometry uses positive geometric extent toward V. Copy/Paste uses topology matching and an instance-local clipboard. Export defaults to 3D-selected faces, not UV-only selection; tile export and evaluated-mesh options alter scope. The introductory 0–1 export statement needs qualification by Export Tiles. Constrain Bounds uses nearest UDIM tile. Live Unwrap in UV Editor differs from 3D Viewport Live Unwrap.

## Group 1: UDIMs

Source: `modeling/meshes/uv/workflows/udims.html`

UDIM starts at 1001, ten columns, then 1011 above 1001; formula 1001+u+10v. UVTILE names use u(u+1)_v(v+1). Different tile resolutions are allowed; suggested 4k/2k/1k are examples, not reconstruction presets. Save images before removing tiles; unfilled tiles are not saved. Source inconsistency: Tiles panel calls the main index 1000 while workflow/formula say 1001; retain as unresolved UI wording and verify actual API before generation.

## Group 1: Data Transfer Modifier

Source: `modeling/modifiers/modify/data_transfer.html`

Data Transfer modifier requires explicit source, data type/domain, mapping, source layer and destination matching. Missing layers are not generated automatically; generated layers survive modifier removal. Topology mapping needs equal element count AND ordering. Object Transform chooses world placement versus coincident default transforms. UV island precision trades computation for avoiding mixed islands. Max Distance/Ray Radius do not apply to Topology mapping. Closest midpoint/corner/normal and projected/interpolated mappings are distinct. Threshold modes reinterpret Mix Factor; boolean AND/OR depend on threshold and initial destination flags.

## Group 1: Transfer Mesh Data

Source: `scene_layout/object/editing/link_transfer/transfer_mesh_data.html`

Transfer Mesh Data operator takes active source to selected destinations. Create Data is explicit; Auto Transform is an estimate, not guaranteed alignment. Freeze Operator prevents expensive reruns while editing settings. Topology mapping requires count/order correspondence; other mappings need distance/ray/mix/layer policies. Face corners allow multiple UVs at a shared mesh vertex. Do not equate operator Create Data with modifier auto-generation.

## Group 1: Transfer Mesh Data Layout

Source: `scene_layout/object/editing/link_transfer/transfer_mesh_data_layout.html`

Transfer Mesh Data Layout transfers layer structure rather than certifying value transfer. Exact Match may DELETE destination layers. Source Active/All and destination Name/Order matching must be explicit. Active source/selected destinations in Object Mode.

## Group 1: Link Data

Source: `scene_layout/object/editing/link_transfer/link_data.html`

Link Data can share object datablocks, materials, animation, collections and linking collections, or replace modifier/constraint stacks. Shared data edits propagate; make single user when independent geometry is required. Copy UV Maps needs matching geometry AND face order; use transfer for noncorresponding meshes. Link Collections moves membership, not simply arbitrary independent copies. Copy Light/Shadow Linking replaces assigned collections.

## Group 1: Geometry Data

Source: `modeling/meshes/properties/custom_data.html`

Geometry Data clear operations lose attribute values. Sculpt mask/face-set clearing, Skin data and custom split normal data have separate roles. Spatial reorder preserves visible geometry/topology but changes vertex/face indices and may break index-dependent scripts/rig/shape-key workflows. Avoid automatic reorder on bound/deforming assets; source performance claims not benchmarked here.

## Group 1: Object Data

Source: `modeling/meshes/properties/object_data.html`

Object Data exposes mesh datablock, groups, shape keys, UV maps, color and generic attributes. Attribute domain and storage type matter: point versus face corner and byte versus float color are not interchangeable. Converting/duplicating may change domain/type. Generic attribute UI excludes built-ins/vertex groups. Generated texture space is not an explicit UV layout. Remesh uniformity does not certify deformation topology.

## Group 1: Normal Edit Modifier

Source: `modeling/modifiers/normals/normal_edit.html`

Normal Edit generates/mixes custom normals, not silhouette geometry. Radial target is optional; Directional requires a target, with Parallel changing convergence to origin-to-origin direction. Multiply is component-wise, not cross product. Max Angle limits normal deviation; Lock Polygon Normals guards polygon flipping. Offset eligibility depends on mode/target. Foliage camera-facing normals are a shading trick, not physical scattering.

## Group 1: Shrinkwrap Modifier

Source: `modeling/modifiers/deform/shrinkwrap.html`

Shrinkwrap chooses nearest surface, projected axis, nearest vertex or target-normal projection. Project misses retain original positions; inspect all vertices, not only successful hits. Axis is local; none means normals, both signs choose closest hit; distance limit, cull/invert-cull and auxiliary target alter eligibility. Nearest Vertex lacks Snap Mode. Offsets along projection, outward direction or smooth normal differ. Inside/Outside classification is unstable near sharp angles and is only crude collision detection. Target Normal Project is slower and treats boundary edges specially; not a closure guarantee.

## Group 2: Simple Deform Modifier

Source: `modeling/modifiers/deform/simple_deform.html`

Simple Deform uses LOCAL axes, origin and extent, optionally a control object. Twist/Bend angle differs from Taper/Stretch factor. Bend selected-axis/bending-axis pairs and degenerate planes can produce no deformation; changing global axis alone is insufficient. Controller rotation/location/scale all affect result. Limits restrict the deform axis; orthogonal locks do not apply to Bend. Vertex weights control influence.

## Group 2: Curve Modifier

Source: `modeling/modifiers/deform/curve.html`

Curve deformation depends on GLOBAL placement relative to the curve. Start with sensible geometry origin and coincident object/curve origins; choose signed dominant axis explicitly. Translation along that axis traverses the path; perpendicular translation changes distance. Ends continue along tangent, not clamped. 3D curve tilt/radius can twist/scale the result; weighted restriction/inversion matters.

## Group 2: Lattice Modifier

Source: `modeling/modifiers/deform/lattice.html`

Lattice permits shared cage deformation across separate objects, with optional vertex-group influence and Strength. Source says texture coordinates are retained; this does not certify unchanged apparent texel dimensions after deformation (inference). Modifier is reversible while retained. Particle use requires Lattice after Particle System; do not generalize this stack order to every consumer.

## Group 2: Mesh Deform Modifier

Source: `modeling/modifiers/deform/mesh_deform.html`

Mesh Deform needs a closed cage with outward normals AND an actual Bind; adding the modifier alone does nothing. Precision/Dynamic are fixed at binding and may increase time/memory substantially. Save a copy before expensive binding. Unbind restores driven geometry but leaves cage in its current form. Strong global cage changes can artifact even at high precision; interior subsidiary cages can add control.

## Group 2: Surface Deform Modifier

Source: `modeling/modifiers/deform/surface_deform.html`

Surface Deform transfers target MESH deformation after Bind, not later object transforms. Target cannot have >2 faces per edge, concave faces, doubles or collinear-edge faces. No equivalent restriction is stated for driven mesh. Sparse Bind records only currently nonzero group members; additions require rebind. Target/Falloff fixed after binding. Large surface separation increases artifacts; low falloff smoother but may artifact.

## Group 2: Cast Modifier

Source: `modeling/modifiers/deform/cast.html`

Cast projects toward Sphere/Cylinder/Cuboid using LOCAL coordinates; inspect/apply transforms deliberately, especially cylinders. Factor 0 retains coordinates, 1 reaches cast, extrapolation can distort. Radius restricts influence; Size controls target, optionally from Radius. Cylinder leaves Z unchanged. Control object origin and transforms influence projection; smoothing changes geometry, not only normals.

## Group 2: Smooth Modifier

Source: `modeling/modifiers/deform/smooth.html`

Smooth averages topologically connected neighbor positions without adding vertices. It changes geometry, unlike shade smooth. Axis/group/factor/repeat govern scope; outside [0,1] can distort. Repeated smoothing may alter silhouette; no volume guarantee documented.

## Group 2: Smooth Corrective Modifier

Source: `modeling/modifiers/deform/corrective_smooth.html`

Corrective Smooth compares deformation against a rest state, usually after Armature. Original Coordinates requires matching input vertex count; constructive modifiers before it require Bind Coordinates. Only Smooth previews the internal smoother, not full correction. Pin Boundaries, length-weight method and Scale address distinct concerns; volume loss can remain. High/negative factors can distort.

## Group 2: Smooth Laplacian Modifier

Source: `modeling/modifiers/deform/laplacian_smooth.html`

Laplacian Smooth uses curvature flow for reconstructed-surface noise. Repeat 0 disables smoothing; large factors/repeats cost time and remove detail, negative repeated values may amplify noise. Border control is separate because boundary curvature flow differs. Preserve Volume reduces shrinkage, not proof of exact volume. Normalized depends on face sizes; disabling can spike. Source axis caption discrepancy (XY filename vs XZ caption) remains unverified pending figures.

## Group 2: Multiresolution Modifier

Source: `modeling/modifiers/generate/multiresolution.html`

Multires cannot move after topology/object-data changing modifiers as ordinary stack operations do. Later deformers affect subdivision levels. Catmull-Clark/Simple/Linear, Apply Base/Conform Base differ. Reshape needs matching topology AND vertex indices. Rebuild only available before generated levels; Delete Higher is destructive. Displacement external .btx is a dependency. Baking compares viewport/render levels; source requires viewport 0, highest desired render level, UVs and selected Image Texture target. Use Non-Color and sufficient precision for displacement, not universal base-color advice. UV Smooth Keep Corners text and Keep Boundaries overlap in wording; verify actual enums/behavior before recipes.

## Group 3: Decimate Modifier

Source: `modeling/modifiers/generate/decimate.html`

Decimate Collapse ratio is based on TRIANGLES, not necessarily reported polygon count when Triangulate is off. Symmetry/group affect collapse. Un-Subdivide expects grid-like topology; later edits can prevent reversal, typically two iterations per subdivision. Planar delimiters preserve normal/material/seam/sharp/UV boundaries. Source says dissolve angles higher than limit; treat comparator as unverified, not implement blindly. Edit Mode does not show the result like most modifiers.

## Group 3: Remesh Modifier

Source: `modeling/modifiers/generate/remesh.html`

Remesh rebuilds topology; introductory all-quads claim is qualified by Voxel Adaptivity introducing triangles. Blocks/Smooth/Sharp share octree-style controls; Voxel uses OpenVDB and volume-oriented reconstruction. Remove Disconnected may remove thin legitimate parts. Flat input needs thickness, e.g. Solidify before Remesh. Input shading flags not preserved; no UV/ID/rig preservation guarantee inferred.

## Group 3: Mask Modifier

Source: `modeling/modifiers/generate/mask.html`

Mask uses selected vertex group or active Pose bone group; normal behavior shows group members, inversion reverses. Threshold hides weights <= value. Smooth cuts faces at a weight contour; it does not cap or certify closed geometry (inference). Do not use as deletion of unseen room structure in the final editable scene.

## Group 3: Wireframe Modifier

Source: `modeling/modifiers/generate/wireframe.html`

Wireframe requires FACES, not loose edges. Replace Original changes retained surface; Boundary includes island edges. Even/Relative thickness differ; skinny faces can spike. Group Factor 1 ignores weights, Factor 0 permits zero thickness. Zero thickness still creates coincident geometry. Crease Edges intended for later subdivision; check actual topology/material offset, not just displayed lines.

## Group 3: Mesh to Volume Modifier

Source: `modeling/modifiers/generate/mesh_to_volume.html`

Mesh to Volume belongs to a VOLUME object and discards existing grids, creating density. Source mesh remains a dependency. Density and interior band width differ. Voxel Amount adapts to changing diagonal; fixed Voxel Size avoids frame-varying resolution. Instancing can package movement; this is not an invertible mesh conversion.

## Group 3: Volume to Mesh Modifier

Source: `modeling/modifiers/generate/volume_to_mesh.html`

Volume to Mesh converts one SCALAR grid (e.g. density); verify grid name/type. Grid resolution, approximate amount or fixed size differ. Threshold defines inside voxels and extracted boundary; adaptivity reduces detail, smooth shading only changes shading. No topology/volume round-trip guarantee.

## Group 3: Scatter on Surface Modifier

Source: `modeling/modifiers/generate/scatter_on_surface.html`

Scatter on Surface distinguishes density per area and total amount; Poisson minimum distance can limit count. Selection/distribution/image masks need coordinate context. Keep Surface, Scatter on Instances and Realize Instances affect ownership/output/memory; realizing gives combined geometry, not independent prop objects. Object/Collection vs Geometry input, child picking/reset transforms, alignment axis and independent seeds must be explicit. Viewport visibility percentage is not final instance count. API not verified for this asset-backed modifier.

## Group 3: Vertex Weight Edit Modifier

Source: `modeling/modifiers/modify/weight_edit.html`

Weight Edit maps weights, applies influence/mask, then optional membership add/remove. Values clamp to [0,1]. Global Influence 0 does NOT prevent adding/removing group members. Default Weight for absent members, strict add/remove thresholds and normalization differ. Vertex-group and texture masks are mutually exclusive. Weight Paint may show evaluated weights; disable modifier to inspect originals.

## Group 3: Vertex Weight Mix Modifier

Source: `modeling/modifiers/modify/weight_mix.html`

Weight Mix writes group A using group B or default constant. Vertex Set determines membership scope, and All/B/union may add members. Replace/add/subtract/multiply/divide/difference/average/min/max clamp to [0,1]. Inversion/defaults/normalization change numeric meaning; no division-by-zero behavior certified. Influence links to common Weight Edit settings.

## Group 3: Vertex Weight Proximity Modifier

Source: `modeling/modifiers/modify/weight_proximity.html`

Weight Proximity Object mode uses origin-to-origin distance, equal for all affected vertices; Geometry uses per-vertex distance to chosen elements, taking minimum if multiple types. Geometry-less target falls back to origin. Lowest maps to 0, Highest to 1; reversed limits reverse mapping. Falloff/random/median/normalization/influence alter results; group creation not implied.

## Group 4: Introduction

Source: `render/materials/introduction.html`

Materials are shareable datablocks and can be assigned per mesh part. Surface, volume and displacement are separate outputs. Bump changes normal appearance; true displacement changes shape. Principled families cover common substances; shader nodes and material settings are two views of the same data. Energy conservation can be broken by >1 colors or additive shaders; source's bounded-color/mix guidance is not validation of arbitrary custom networks.

## Group 4: Settings

Source: `render/materials/settings.html`

Material Settings separates renderer-specific algorithms, material pass index and Solid viewport display. Viewport Color/Metallic/Roughness do not configure a rendered node material. Material Index pass excludes Volume Objects. EEVEE/Cycles settings require their own pages and engine applicability.

## Group 4: Light Linking

Source: `render/lights/light_linking.html`

Light Linking controls receivers; Shadow Linking controls blockers independently. Included-only restricts to inclusions, excluded-only affects everything else, mixed means includes minus excludes. Emissive meshes support linking only in Cycles; Grease Pencil unsupported. Dedicated collections avoid accidentally coupling layout membership. Light tree improves sampling; shadow linking may cost extra rays. Artistic linking changes physical light behavior.

## Group 4: Performance

Source: `render/cycles/render_settings/performance.html`

Cycles Performance trades speed/memory, not universal faster presets. CPU thread caps, tiling and texture caching affect different resources. .tx auto-generation writes caches near images by default; cache clearing deletes generated data. Tile defaults/examples are manual values, not measured hardware advice. Spatial/Curves/Compact BVH and time steps trade build/memory/traversal; acceleration panel absent with OptiX. Persistent Data preserves one view layer while shared objects can persist. Viewport pixel size and compositor denoise device/precision/quality are distinct from final sampling.

## Group 4: Simplify

Source: `render/cycles/render_settings/simplify.html`

Simplify has separate viewport/render limits for subdivision, children and textures. Viewport Volume Resolution primarily reduces memory; viewport Normals can skip custom/corner-normal computation and mislead inspection. Culling is scene-enabled but also needs per-object participation. Do not discard off-camera structure merely to improve speed; reflections/shadows and alternate views need checks (project inference). Grease Pencil controls are outside project priority but article read.

## Group 4: Volumes

Source: `render/cycles/render_settings/volumes.html`

Cycles volumes default to unbiased null scattering, potentially noisier; Biased enables ray marching. Step Rate/Max Steps apply ONLY to biased mode. Larger steps lose detail, and Max Steps can truncate integration; do not propose step controls without checking algorithm. The source sentence about increasing procedural-detail step size should be tested before adopting a preset.

## Group 4: Film

Source: `render/cycles/render_settings/film.html`

Film Exposure changes render data; color-management Exposure changes view transform. Pixel filter/width trade detail and aliasing; Box labeled no filter, Blackman-Harris default. Transparent background and Transparent Glass differ; Roughness Threshold keeps rougher glass opaque. These are compositing controls, not proof of physically transparent geometry.

## Group 4: Object

Source: `render/cycles/object_settings/object_data.html`

Cycles object ray visibility is per ray type and inherited by instances. Camera invisibility is not removal from diffuse/glossy/shadow rays. Shadow Catcher exact pass differs from viewport approximation and can retain indirect interactions. Object culling requires scene Simplify. Motion Blur switch affects object contribution, not camera/focal blur; topology-changing deformation cannot correctly blur. Geometry vs Shading shadow-terminator offsets differ; shading offset changes energy. MNEE is limited refractive shadow caustics with caster/receiver/light flags, smooth normals, up to 6 caster surfaces, ignores volume/bump/normal maps and has unsupported device cases. Bevel/AO nodes invalid in the stated active caustic configuration.

## Group 4: Checker Texture Node

Source: `render/shader_nodes/textures/checker.html`

Checker defaults to Generated coordinates when unconnected; an existing UV layer alone does not establish UV sampling. Explicit Vector and Scale determine pattern, precision problems can occur. Factor mask identifies Checker 1. Source Scale explanation mixes face and UV bounding boxes; do not infer metric cell size without coordinate/scale tests.

## Group 4: Gabor Texture Node

Source: `render/shader_nodes/textures/gabor.html`

Gabor: 2D ignores Z, 3D costs more. Scale scales all coordinates; Frequency changes perpendicular band rate; Anisotropy controls directionality and Orientation is angle vs unit vector. Phase removes random intensity and may suit sand; Intensity identifies low-intensity singularities and can mask them. High frequency reduces contrast/interleaving; increase Scale first per source. Isotropic use may favor cheaper Noise. Output synthesis needs normalized phase handling; no runtime shader validation yet.
