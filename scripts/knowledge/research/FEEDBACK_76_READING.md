# Blender 5.2 manual close reading, batch 76

Reviewed on 2026-12-14 JST. This batch covers 32 articles and three supplied figures, completing the EEVEE and Workbench sections. See the [article findings](feedback_76_readings.json) and [figure manifest](evidence/feedback_76_figures_5_2_0.json).

## Interior lighting and reflections in EEVEE

- Diagnose missed reflections in this order. Check whether the point is visible in the screen depth buffer, whether its material participates, and which probe can supply missing data. Compare a smooth planar reflection with a sphere fallback and use baked volume probes for diffuse interior light.
- Align volume grids to rooms and refine areas where light changes quickly. Test capture validity and local sample placement when light leaks into an occluded area. Normal, View and Facing bias solve different interpolation problems and can introduce artifacts when overused.
- Preserve the distinction between clamping and intensity. Clamping suppresses fireflies but can also reduce highlights. Direct and indirect intensity scale already-clamped contributions. Check the effect on highlights and bounce separately.
- For depth of field through blended materials, the documented path is sample-based depth of field with Max Size at zero to disable the post-process method. Inspect sample patterning and highlight shapes separately.

## Preview and final evaluation

- A Workbench preview can isolate geometry with random object colors, controlled studio light and ridge or valley shading. Final material and light response need evaluation in the intended render engine.
- Check EEVEE's supported nodes before carrying over a Cycles material. The snapshot lists restrictions for Bevel, IES Texture, Light Path and several BSDFs, along with limits on screen-space transmission.
- The EEVEE viewport figure illustrates the result of interactive shading and contains older controls. Use the evaluated 5.2 runtime when exact panel placement matters.

## Point to verify in the runtime

The Raytracing overview describes the Light Probe method as using spheres and planes. The Plane article says planes only work with Screen-Trace. Keep both statements in the evidence and verify planars on the target build before turning either wording into a setup instruction.
