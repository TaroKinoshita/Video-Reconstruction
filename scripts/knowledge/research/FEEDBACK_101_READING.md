# Blender 5.2 viewport display, navigation, and previews

F101 reviews 21 English articles and 22 distinct supplied figures in the 3D Viewport reference. [Article findings](feedback_101_readings.json)

## Diagnose a viewport discrepancy

| Symptom | Check |
|---|---|
| An object disappeared in one viewport | Check Local View, Local Collections, object-type visibility, and clipping. Object-type filtering uses evaluated geometry. Alt-B clipping also affects selection, snapping and strokes. |
| Materials or lighting differ between views | Solid uses Workbench and viewport color sources. Material Preview uses EEVEE and can substitute HDRI or virtual lights. Check Scene Lights, Scene World, pass selection and viewport compositing. Rendered uses the scene render engine. |
| The camera view changed while navigating | Check Camera to View and any camera parent lock. Align Active Camera to View explicitly changes the camera transform. Numpad5 changes the viewport projection; rendered orthographic projection is a camera lens setting. |
| Only part of a frame renders | Inspect both render borders. A region drawn in camera view affects the final render. A region drawn outside it belongs to that viewport. Alt-B clipping is a separate 3D volume. |
| Viewport preview looks different from the final image | Viewport Preview and Playblast use the current view and supported viewport engines. The three manual figures compare Solid, Material Preview and a final Cycles render. Playblast on Keyframes repeats the last rendered image between sampled frames. |

The manual figures show Local View isolating one object, a clipping volume remaining in place after orbiting, and gizmos with distinct axis and plane handles. For mesh inspection, use Face Orientation to locate visible back faces. In Edit Mode, use Global Transform Space when measurements should account for object scale. For rigging, Active and All Zero Weights inspect different group scopes, and weight contours reveal subtle gradients.

The batch covers the supplied manual and figures. No viewport operation or animation was executed.
