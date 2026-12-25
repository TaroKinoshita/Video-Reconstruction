# Displacement failures, visual checks and proposed automation

Batch 05C. Numerical/render evidence is Cycles CPU on Blender 5.2.0 only.

| Trigger / symptom | Cause to inspect | Repair | Evidence scope |
|---|---|---|---|
| Relief shading but unchanged outline | Material still BUMP | Use true displacement when geometry is required; supply density | Numerical plane and sphere renders |
| Unexpected height after object scaling | Object-space displacement scales too | Select intended space and account for transformed base position | Z-scale-2 plane controls only |
| Dense viewport mesh but no proof of rendered displacement | Viewport snapshot excludes shader displacement | Inspect final silhouette and a linear shading-position diagnostic | Plane snapshot vs EXR readback |
| Adaptive objects differ after instancing | PIXEL bases subdivision on original owner | Use OBJECT target; validate each intended view | Manual, not an instance render |
| Fine target fails to recover relief | Maximum subdivision cap or insufficient sampling | Inspect cap, target, map frequency and view; increase only required density | Documented controls; no density sweep |
| Reflection/shadow loses off-camera relief | Offscreen Scale too coarse | Lower it selectively and inspect affected reflection/shadow | Documented; not rendered here |
| Vector map points along wrong axes | Tangent vector encoding confused with normal map | R tangent, G normal, B bitangent; check correct space | Documentation/RNA only |
| Old adaptive setup raises AttributeError | `cycles.feature_set` absent in tested version | Inspect current RNA; use actual modifier controls | Runtime existence check |
| Sample Count mistaken for geometry count | Ray count and tessellation are different | Keep separate metrics; normalized count needs max samples | Manual/schema only |
| Position/Depth edge gives implausible value | Data pass is not antialiased or opacity threshold skips surface | Sample interior pixels; record threshold and camera effects | Manual; actual pass pipeline pending |

Render questions with a repair for each "no":

1. Does required relief change the outline at the target output size? If no,
   inspect BUMP/true method, density, map scale and displacement amplitude.
2. Is the measured surface at the intended world position after owner scaling?
   If no, resolve base transform and Object/World displacement space separately.
3. Do displaced edges/shadows remain plausible in every intended alternate view?
   If no, inspect adaptive targets, offscreen rate, instances and subdivision cap.
4. Does fine shading remain stable rather than exaggerated or noisy? If no,
   reduce bump amplitude or model necessary relief; compare against a finer control.
5. Are numeric diagnostics based on linear interior data with explicit units?
   If no, replace display-byte inference with linear EXR/data and known geometry.

Proposals, **not implemented**: select relief representation from projected feature
size and silhouette needs; attach explicit density ceilings to each importance
level; recheck off-camera reflection/shadow contributors; request a version-scoped
knowledge bundle before generating adaptive code. These are engineering hypotheses,
not Blender guarantees or an implemented automatic LOD/reconstruction system.
