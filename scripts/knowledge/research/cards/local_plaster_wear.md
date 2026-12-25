# Local plaster wear above editable skirting

- Start with a wall mesh at actual dimensions and choose where wear should collect.
- Put the wall origin and scale in a known frame. For a 2.4 m wall centered vertically at local Z zero, height above bottom is Z + 1.2 m.
- Build a low-wall mask with `max(0, 1 - height / reach)`. Clamp both ends when the material can sample below the planned origin.
- Multiply the mask by a soft Noise field. Use the result to mix clean plaster with a restrained darker, warmer color.
- Fixture reach was 0.55 m and Noise Scale 5 with Detail 2. Retune at the intended wall and camera scale.
- Multiply by a per-object float `WearAmount` in the range [0,1]. Bind it through `ShaderNodeAttribute` with `attribute_type='OBJECT'` and its Factor output.
- Test values 0, 0.55 and 1 while holding lighting and camera fixed. Check that the upper wall stays stable as the lower wall changes.
- Keep skirting and switch parts as separate objects. Geometry establishes the trim edge and switch silhouette.
- Important LOD. Add distinct chip/repair masks and inspect close-ups. Ordinary LOD. Use the localized tone change. Background LOD. Retain the trim silhouette and omit fine detail.
- If the stain looks like a straight painted stripe, soften the falloff and vary the breakup or support region.
- Scope. Blender 5.2.0 LTS and Cycles CPU. The tested wall has color variation only. Roughness, chips, cracking and damp damage require separate tests.
- Evidence and reference notes are in `../FEEDBACK_03_READING.md`.
