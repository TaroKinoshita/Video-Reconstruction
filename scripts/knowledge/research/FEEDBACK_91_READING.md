# Blender 5.2 glTF 2.0 import and export

F91 covers the full glTF 2.0 add-on article and all 28 distinct supplied figures in the local English manual. [Article findings](feedback_91_readings.json)

## Scene and geometry

| Export decision | What to check |
|---|---|
| Scene scope | Selection, visibility, renderability, active scene and collection filters can exclude objects. Nested collections are a separate option under Active Collection. In collection export, the collection center option uses the center of mass of root objects, and collection properties become scene extras. |
| Mesh data | Curves require mesh conversion. Export triangulates polygons, and UV discontinuities and flat-shaded edges can add exported vertices. Apply Modifiers uses the evaluated mesh. Export UVs, normals, tangents, underscore-prefixed custom attributes, lines and points as needed. |
| Hierarchy and instances | GPU instances must share mesh data and one parent, have no children, and use the extension without per-instance material variation. Geometry Nodes instance export is marked experimental. Flattening can help with matrices that cannot decompose into translation, rotation and scale. Full collection hierarchy represents collections as empties and exports each object once. |
| Lighting | Enable Punctual Lights to send point, spot and sun lights. Area lights and World lighting are omitted. The documented light-node contribution depends on the Blender engine; EEVEE uses light fields. The target viewer's lighting and exposure affect appearance. |
| Packaging | Use GLB for one binary deliverable, or ship separate glTF, BIN and textures together. Embedded glTF is Base64 text and must be enabled in preferences. Separate export's Keep Original can select only one image when the format expects packed channels. |

## Material checks

- The bottle figure identifies separate base color, metallic, roughness, emission, occlusion and normal contributions. The node diagrams show the recognized Principled BSDF inputs. For a packed ORM image, use Non-Color with red to Occlusion on `glTF Material Output`, green to Roughness and blue to Metallic. The AO hookup can export independently of Blender's displayed shader result.
- Use a Non-Color, tangent-space normal map with +Y orientation. The illustrated Normal Map node also exports strength. The Mapping example shows UV Map into Mapping into Image Texture. The transform supports XY translation and scaling and Z rotation. Texture mode requires uniform XY scaling.
- Alpha equals one for Opaque, becomes binary for Mask through Round or an explicit cutoff, and supports partial transparency in Blend. Backface Culling for the camera is the inverse of glTF's double-sided flag. Glass usually retains opaque alpha while using Transmission. Volume requires transmission and uses Volume Absorption for color and inverse attenuation distance; a thickness texture uses green. Dispersion additionally requires volume.
- The extension diagrams illustrate packed clearcoat, sheen roughness, anisotropy and iridescence. Clearcoat uses red for amount and green for roughness; sheen roughness uses alpha. The anisotropy Tangent socket setup uses the same UV map as the normal map. For material variants, assign the default materials with Assign as Original. Confirm extension and texture-format support in the intended viewer. A WebP-only export has no PNG/JPEG fallback; the additional WebP options support a fallback workflow. UDIM tiles are split on export and must share one UV map.
- Vertex Color in Material mode follows the Base Color multiplier hookup; Active and Name can force a color attribute export. Material Placeholder preserves slots, whereas No Export merges primitives and loses slot information. Use the viewport material option when base color, roughness and metalness are sufficient.

## Animation transfer

| Goal | Documented mode or setting |
|---|---|
| Deliver named clips as a library | **Actions** exports active or stashed actions. With the version change described for Blender 4.4, action-based merging is the default and uses the shared action with slots. Use the explicit NLA Track Name merge setting when combining by track name. |
| Deliver current active actions as one clip | **Active Actions merged** combines active actions and ignores NLA organization. |
| Retain evaluated strip behavior | **NLA Tracks** handles strip modifiers or multiple actions on one track. **Scene** exports evaluated motion as viewed, merged or per object. |
| Deliver constraint-driven movement | **Bake All Objects Animations** covers constrained objects without their own animation. Only Actions and Active Actions merged support unsampled export. Check sampling rate when the motion needs regular evaluation. |
| Deliver driven expressions | Export Shape Keys and Shape Keys Animations. A mesh with bone-driven shape keys must be a direct child of the armature supplying the driving bones for sampling. |
| Preserve baseline poses and timing | Check object rest frame, armature rest position, playback range, frame shifting or cropping, and the action filter separately. Reset bones or morph values between actions if some clips leave them unkeyed. Retain constant channels when a target depends on them. |

The fox figure illustrates the NLA **Solo** workflow for imported clips. The animation switcher shown in Preferences coordinates Solo across participating tracks. The article describes both per-object stashed animation parts and one action with multiple slots, and its Actions section retains older name-merging text alongside a Blender 4.4 behavior note. Check the actual slots, track names, merge setting and clip playback when doing a round-trip. Physics, material and light properties are outside the documented animation channels.

Some illustrations show older add-on UI versions. The findings use the supplied 5.2 text and figures as documentation evidence. This batch includes no round-trip or target-viewer test.
