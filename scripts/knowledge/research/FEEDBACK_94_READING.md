# Blender 5.2 Texture Paint and Vertex Paint

F94 covers all 11 Texture Paint articles, all eight Vertex Paint articles, and seven distinct supplied figures. [Article findings](feedback_94_readings.json)

## Texture Paint

1. **Verify the canvas before painting.** Unwrap the mesh and select both the intended image and UV map. Material mode uses a detected paint slot. Single Image uses the selected canvas with the active UV layer. The Texture Slots figure shows the Single Image workflow. If a stroke appears in the Image Editor but on the wrong material area, inspect the UV layout and material image assignment.
2. **Check projection and masks before increasing brush strength.** For a face partly behind the perspective view, zoom out or switch to orthographic. For low-poly faces angled away, check Normal Falloff. Check Occlude, Backface Culling, and the stencil mask's own UV layer. Projective Fill can ignore the usual visibility and culling checks, so inspect the back of the model after using it.
3. **Distinguish UV seam padding from overlapping islands.** Seam Bleed adds padding beyond island boundaries to address sampling artifacts. If islands share texels, painting may also affect other faces, especially when a stroke projects onto both. Use Image Editor Tiling for strokes that wrap across the image's opposite edges.
4. **Save the image data.** The Image menu asterisk indicates unsaved pixels. Save Image, Save As, or use Save All Images to save external canvases or repack edited images. For an external edit, save the file there and reload it in Blender. The manual also describes Quick Edit for viewport snapshots and Apply Camera Image for projection from the active camera.

The brush reference distinguishes the 2D clone source and pixel-based blur controls from projective clone sources in 3D. The mask figure shows how to select a stencil image and its UV layer independently of the paint canvas.

## Vertex Paint

- If the painted result is missing in Solid Shading, choose **Attribute** as the viewport color type and confirm the active Color Attribute. To use it in a shader, connect a **Color Attribute** node. Texture Paint produces image pixels; Vertex Paint writes mesh color attributes that interpolate across the mesh.
- Use **Vertex Color from Weight** to convert the active group into grayscale. **Dirty Vertex Colors** builds a concavity-based gradient with optional convex highlights. Preserve settings across objects by disabling its per-object Normalize when consistent contrast matters.
- Use **Set Vertex Colors** for a flat fill. **Affect Alpha** sets full opacity. Both paint modes distinguish a normal color sample from a merged viewport sample that includes lighting and shading. Vertex Paint also documents averaging multiple colors by dragging when the sampler is invoked from its menu.

The notes come from the supplied manual and figures. No paint, save/reopen, or projection test was performed.
