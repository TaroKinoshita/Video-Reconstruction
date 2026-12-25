# Blender 5.2 Movie Clip Editor and editor references

F103 covers 18 English articles and 20 distinct supplied figures. The Movie Clip Editor is fully reviewed, along with the remaining top-level editor articles. [Article findings](feedback_103_readings.json)

## Inspect tracking and masking

- Use **Clip** to place and check tracks, **Graph** to inspect marker speed changes, and **Dope Sheet** to check keyframe coverage. Toggle Lock Selection follows a marker in the viewport. The Track lock is the control that prevents editing it.
- Use marker **Path** to see red past and blue future positions. The **3D Markers** overlay uses different colors for a different purpose: green indicates a reprojected point near the observed marker and red indicates a larger discrepancy. Use **Info** to confirm whether a marker is tracked, keyframed or disabled.
- A different RGB combination can make a feature easier to see. Set the actual tracking channels in the Track panel. Display-only options include undistortion, stabilization and aspect ratio. Build and select the appropriate proxy, with the original or undistorted variant chosen to match the display setting. The proxy figure shows that building a resolution and selecting it are separate operations.
- In Mask mode, leave **Spline** visible to edit. Use **Alpha Channel** to inspect a grayscale matte and **Combined** to judge its boundary against the footage.

## Check which data an editor is showing

| Editor | Scope to verify |
|---|---|
| Compositor | Scene node tree or reusable node group. Pin preserves the shown tree when the active scene changes. |
| Geometry Node Editor | Modifier versus Tool, active or pinned group, and supported object types and modes for a Tool. |
| Shader Editor | Object material slot, World, or Freestyle Line Style. A pinned material can remain visible after selecting a different object. |
| Spreadsheet | Original, Evaluated, or Viewer Node; then component, domain and Viewer Item. Use row filters for the displayed domain. |
| Properties | Active or pinned data-block, visible tabs and Outliner sync. The header's data context path identifies the owner. |
| Drivers | The graph shows input-to-output mapping. Use the Drivers tab to inspect source variables and the intermediate value. |
| File Browser | The calling operator decides whether one file or several are used. Single-path actions use the active item. |
| Info, Console, Text | Info displays operators and messages. Console supports interactive inspection and history. Text stores editable scripts or notes and shows internal or external save state. |

The manual figures show the different clip headers, the Drivers mapping, and the Spreadsheet context and filter panels. No footage, tracking solve, or Blender operation was modified or run in this batch.
