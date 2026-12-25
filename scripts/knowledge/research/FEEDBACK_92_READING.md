# Blender 5.2 Add-ons chapter completion

F92 covers the last four English articles and 16 distinct supplied figures in the Add-ons chapter. The chapter now includes all 19 articles. [Article findings](feedback_92_readings.json)

## Node Wrangler for material and node work

| Task | Documented operation and check |
|---|---|
| Connect nodes across a large graph | Use Alt-RMB drag for inferred sockets and Shift-Alt-RMB drag to choose exact sockets. The Lazy Connect figure illustrates the loose start and end points. |
| Build a material from texture files | Select Principled BSDF and use Shift-Ctrl-T. The PBR figure shows the resulting image nodes and shader wiring. Inspect socket assignments and color spaces, especially when filenames use unfamiliar tags. The add-on preferences control the match rules. |
| Add mapping nodes | Ctrl-T creates a coordinate and mapping setup. A preselected texture only gets the upstream nodes. A background shader gets an Environment Texture. |
| Inspect a channel | Shader uses Shift-Ctrl-LMB and can cycle outputs. Geometry Nodes uses Shift-Alt-LMB for geometry; use its Viewer node to inspect other types. Restore or verify the final output after previewing. |
| Merge or edit links | Automatic Merge chooses by output type. Z-Combine and Alpha Over are compositor operations; other editors fall back to automatic Mix. Swap Links can lose connections when the source nodes have different connected output counts. Detach Outputs leaves linked inputs intact. |
| Review image inputs | Reload Images refreshes the tree's files. Add Multiple Images creates one node per file; Add Image Sequence infers the sequence from one selected file. Verify the start frame and path mode when using a sequence. |

The menu figure shows both the quick menu and sidebar as entry points. The link figure distinguishes swapping between two selected nodes from changing or cycling inputs on one node. The same article documents node labels, copying settings, batch operation/factor changes, frames, reroutes, alignment and compositor backdrop reset.

## VR location scouting

The controller diagram separates live capture from playback. In live mode the Viewfinder can change focal length, toggle depth of field, select focus and step through aperture values. Playback can show the captured shot in VR as a camera overlay. In the desktop **Review VR Captures** tool, use Up and Down to browse, **C** to create a camera and **M** to create a marker. The desktop sidebar and overlay figures show capture management and review independently of the in-headset controls.

A landmark defines the base pose of the viewer. Selecting it exposes settings, and activating it applies the pose. Use Scene Camera, Custom Object, or Custom Pose based on what should establish that origin. The action maps and viewport feedback figures show how to configure controller support, view markers, or mirror the VR perspective. The text under **Positional** describes rotation-only behavior without identifying which state it applies to, so the exact toggle behavior needs live verification.

## UI translation maintenance

The brief page identifies the bundled translation tool and its entry points for maintaining PO files and script translations. It delegates procedure to a separate Developer Handbook page. The local snapshot review did not extend to that external guide.

The batch used the supplied Blender 5.2 text and figures. It did not exercise the node operators or initialize a headset.
