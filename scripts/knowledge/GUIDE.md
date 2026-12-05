# How good scenes are built (read from finished Blender scenes)
Before using a Blender feature, read its manual page: scripts/knowledge/MANUAL_NOTES.md (basics) and manual.py find/show (any page).
1. Plan first: list every object a photo of this place would show: large, medium, small (30-80 things). Real sizes in metres. Choose the camera like a photographer: eye height or lower, 28-50 mm, something near in the foreground, depth behind, no flat wall straight on.
2. No object is one box. Furniture = case + plinth + moulded top (3-6 steps in the profile) + recessed or raised panels + handles + gaps between parts. Bevel every edge (2-8 mm). Round things are lathed with a real profile. Legs taper or curve.
3. Soft things: cloth has folds of unequal width that deepen towards the hem, thickness, and a seam or hem. Cushions bulge, sag where used, have piping.
4. Plants: stems first (curves), then leaves along the stems. A leaf has a pointed outline, a folded middle, a hanging tip. Vary size, turn, colour. Flowers are rings of petals. Hundreds of leaves, not dozens.
5. Materials: never one flat colour. One pattern drives colour (2-3 near tones), roughness and bump together. Wood = broad rings + fine fibres along the grain, boards separate and of different tone. Walls: large faint stains. Metal and glass need something bright to reflect.
6. Patterns (prints, signs, books, labels) are drawn: text objects, or an image painted with numpy.
7. Nothing is new or perfectly placed: turn things 2-15 degrees, vary heights, stack, lean, leave one drawer open. Things touch what they stand on; no floating, no sinking.
8. Light tells the time of day: one clear main source with a direction and a soft shadow, a weak opposite colour as fill, small practical lamps that glow. Dark corners are good. Keep whites below clipping.
9. Fill the empty surfaces: walls get trim, switches, pictures; floors get boards, rugs, dust; outside the window is something.
10. Care follows the LOD the check measures (lod.json: how much of the picture each thing really covers).
   LOD 1 (over 4%): real parts, mouldings, handles, gaps, bevel 2-3 segments, patterned material with bump, small things on it.
   LOD 2 (0.8-4%): main parts and silhouette right, bevel 1-2 segments, material with colour variation.
   LOD 3 (under 0.8%): simple shape of the right size and colour, soft edges. U (never seen): simplest closed shape that makes the place plausible
   from other angles; no fine leaves, carving or patterns. Spend the effort on LOD 1 first.
# Questions before you stop (answer from your picture, fix every "no")
Is it clear at first sight what place and time this is? Does every large thing have visible parts and edges that catch light? Is anything floating, sinking or cutting through? Is any large surface plain? Are there three sizes of things? Does cloth look like cloth, plants like plants? Is the light directional, and is nothing burnt out or lost in black? Would a photographer choose this frame?
