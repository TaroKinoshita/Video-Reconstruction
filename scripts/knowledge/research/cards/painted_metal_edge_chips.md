# Keep the base color when chipping painted metal

- Use when worn paint looks like bare metal or a painted machine comes out grey.
- Start with two Principled closures. Put the intended dielectric paint first (Metallic 0) and exposed metal second (Metallic 1) in a Mix Shader. Factor 0 keeps paint; 1 reveals metal.
- Use two material slots that share the same graph. Give body faces an Edge Band value of 0. Assign the second slot to new bevel faces and give it an Edge Band value of 1.
- Feed explicit object-local coordinates (Generated in the tested housing) to normalized 3D Noise. Compare Fac with a threshold and multiply the comparison by Edge Band. Feed this final mask into Mix Shader.
- On the test housing, a 14 mm bevel, Noise Scale 15 and threshold 0.54 produced intermittent chips. Set the bevel width from the object dimensions and judge chip size at the intended camera. Choose a stable coordinate basis for linked or differently sized parts.
- Compare intact paint, the mask on its own if troubleshooting, and final wear in the same lit view. A low threshold with every face eligible can make the whole housing metal. Confirm both the factor polarity and the material assigned to the plain faces.
- **Required before final render.** Run the [chip checker and command example](../../../../docs/CHECK_PAINTED_METAL_EDGE_CHIPS.md) with a diagnostic from the final material and camera. Broad-face coverage verifies that the wear left the main paint intact, even if specular highlights look grey.
- The target paint was green (scene-linear RGB 0.057, 0.235, 0.077). The center of the face retained the intact-paint appearance at 640 × 480 while broken highlights exposed metal around the edges.
- Scope. Blender 5.2.0 LTS and Cycles CPU. The bevel defines chip eligibility on a hard-surface housing. Corrosion, primer layers and wear across curved un-beveled faces need different masks.
- See `../FEEDBACK_34_READING.md` for the fixed-camera comparison and editable scene.
