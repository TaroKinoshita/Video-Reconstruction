# Blender 5.2 manual: the basics that matter for building scenes in code

Read once at the start; for anything else, look the page up for the task at hand:
`python -I -X utf8 scripts/knowledge/manual.py find "$K/manual" WORDS` then `... show "$K/manual" PAGE`.
The manual describes the interface; option names map to bpy properties (check with `dir()` if unsure).
Pages read for these notes (2026-12-05): mesh structure, normals, modifiers (intro, bevel, subdivision, solidify,
weighted normal, array, mirror, boolean, displace), transforms, origin, collections, linked duplicates,
Principled BSDF, noise, Voronoi, texture coordinates, displacement, bevel node, lights, world,
colour management (views), cameras, geometry-node instances, reducing noise.

## Shape
- Keep the base mesh simple and editable; add detail with the modifier stack (non-destructive). Order matters, top to bottom:
  mirror before subdivision, bevel before weighted normal. Do not apply modifiers unless needed (editability is a project rule).
- Hard objects (furniture, doors, frames): Bevel modifier, small width (mm), `limit_method='ANGLE'` so only sharp edges round,
  2-3 segments, `harden_normals=True`, then a Weighted Normal modifier (`keep_sharp=True`). Flat faces stay flat, edges catch light.
- Soft or organic objects: Subdivision Surface. It rounds everything: hold edges with extra loops or edge creases.
  Viewport level below render level. Bad (flipped) normals stop smoothing: recalculate them.
- Thin things (cloth, paper, leaves, walls from a plane): Solidify. Its thickness follows local coordinates:
  with non-uniform object scale the thickness differs per side. Put the size into the mesh, keep object scale 1.
- Symmetric things: model half, Mirror modifier (axis through the object origin; or a mirror object).
- Repeats (rails, tiles, books, chairs in a row): Array. In 5.2 Array has line/circle/curve shapes and random offset,
  rotation and scale with a seed (the old one is "array legacy": check which type bpy gives you before use).
- Holes and cut-outs: Boolean. Only manifold (closed) meshes are reliable. `solver='EXACT'` for overlaps, 'MANIFOLD' fastest.
- Surface relief: Displace modifier (texture value minus midlevel times strength; needs enough vertices).
  Small detail: bump in the material; big detail: real displacement; both together is the usual balance.

## Objects and organisation
- Object origin = where the object is and what it turns around. Put it where it makes sense to edit
  (a chair at the floor centre, a door at its hinge). Location/rotation/scale are the editable handles; keep scale 1.
- Same part several times (table legs, wheels, glasses): linked duplicates share one mesh (`obj.data` shared),
  each with its own transform. One edit changes all; still separate objects.
- Collections only organise (no transform). Group by role (structure, furniture, props, lights, people).
  A collection can be excluded per view layer, made a holdout, or "indirect only" (lights the scene, not seen).
- Many copies of small things: instances (geometry nodes Instance on Points, or collection instances).
  Geometry is stored and processed once per unique mesh; realize only when each copy must differ.

## Material (Principled BSDF, based on OpenPBR)
- Inputs used most: Base Color, Roughness (0 mirror .. 1 matte), Metallic (0 or 1), IOR (1.5 glass),
  Subsurface Weight (skin, wax, milk; Random Walk (Skin) for skin in Cycles), Transmission Weight (glass, liquid),
  Coat (varnish, lacquer, car paint), Sheen (cloth fuzz, dust), Emission Color/Strength, Thin Wall (paper, leaves, curtains).
- Keep base colours at 0.8 or below: near-1.0 colours add noise and look unreal.
- Noise texture: Detail = octaves, Roughness = sharper peaks. Pitfall: evaluated at whole-number coordinates it gives 0.5
  everywhere (objects on a grid get the same value): offset or rotate the coordinates, or use White Noise for per-object values.
  Slightly tilted planes show banding: rotate the coordinates by an odd angle.
- Voronoi: cells (stones, tiles, hammered metal); Distance to Edge gives grout lines.
- Texture coordinates: Generated (0-1 over the undeformed bounding box), Object (stays with the object; good for
  procedural wood and stone), UV (needs a UV map), Window/Camera for screen-space effects.
- Bevel shader node rounds edges in shading only, Cycles only, about 20% slower: prefer the Bevel modifier.

## Light
- Point (bulb), Spot (cone; Blend softens the cone edge, not the shadow), Area (window, screen, tube; size softens shadows),
  Sun (direction only, location ignored). Bigger light = softer shadow and dimmer per area.
- Power in watts of radiant power, not bulb watts: candle 0.05 W, 800 lm LED 2.1 W, 1000 lm bulb 2.9 W,
  PAR38 flood 4 W (area disk), fluorescent tube 4.5 W (area rectangle), car headlight 22 W.
  Sun strength: clear 1000, cloudy 500, overcast 200, moon 0.001 (W/m2). Then set exposure, as a camera would.
- Light colour: use Temperature (Kelvin). At equal power green looks brightest, blue darkest.
- World: background colour, sky or HDRI (Environment Texture node). A world volume blocks the sun and world light:
  for fog put a volume in a box around the scene.
- Daylight interiors: light comes through openings and is hard to find: use light portals in the window (look it up), denoise.

## Camera and picture
- Focal length vs field of view; to match a measured camera set sensor fit and sensor width together with the lens.
- Lens shift moves the frame without tilting: verticals stay vertical (architecture). Rotating the camera tilts them.
- Clip start/end bound what is visible directly; keep a sensible range.
- Depth of field: focus object or distance, f-stop (lower = more blur).
- Colour management: view AgX for realistic renders (Filmic is deprecated), Standard when the look must stay as authored,
  Khronos PBR Neutral to keep base colours faithful. False Color view checks exposure. Exposure is in stops.

## Render quality (Cycles)
- Noise comes from small bright spots seen indirectly. Fewer bounces for diffuse, more for glossy and glass.
- Filter Glossy and "no caustics" reduce fireflies; clamp indirect light only; Light Falloff smooth for lights close to surfaces;
  turn off Multiple Importance on weak glowing objects; denoise at the end.

## For level of detail (LOD)
- Subdivision viewport/render levels, bevel segments and array counts are the knobs that scale detail with importance.
- Cycles adaptive subdivision subdivides by distance to the camera (pixel size): detail where the camera is close.
