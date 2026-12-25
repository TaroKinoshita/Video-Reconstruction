# Animation and interface reading checkpoint

The full-text review adds 118 Blender 5.2 articles. It completes the
124-article Animation and Rigging chapter, adds all 30 articles under
Dope Sheet, Graph Editor and Nonlinear Animation, and covers eight
interface articles on selection, tools, operators, undo, areas and workspaces.
The [source notes](feedback_61_readings.json) preserve the findings by page.

## Checks for reconstruction work

- **Bone setup.** Check rest axes, roll and connectivity before binding or
  copying poses. Rest edits affect existing poses. A pose pasted by bone
  name can look different when the destination's rest axes or parent poses
  differ. When duplicating a connected chain, check the relationship to
  its parent outside the chain.
- **Rig solves.** Confirm which solver owns the affected bones. Standard IK
  takes precedence over overlapping Spline IK. For curved Bendy Bones,
  compare vertex mapping on the rest shape and check whether the intended
  constraint can consume the target's full curved transform.
- **Tracked footage.** A camera solve, a tracked object solve and following
  a single marker require different inputs. Compare Follow Track's
  aspect-ratio mode and distortion handling with the camera background
  before judging screen-space alignment.
- **Timing and editing.** Use the Dope Sheet for timing across channels and
  the Graph Editor to inspect curve values, interpolation and modifiers.
  Cleaning equal-valued keys can change curve shape. For NLA, compare the
  action-local time, scene strip bounds, playback scale and blend settings
  at both boundaries. Check for shared actions before making strip-local
  changes.
- **Operator context.** Verify the current editor, mode, owner and pointer
  location before interpreting a shortcut. Toolbar and menu selection
  start with different selection behavior. Adjust Last Operation reruns
  the current operator with the chosen parameters.

The reading includes captions. Visual inspection remains pending for 224
distinct figures across 77 of these articles. No scene tests or renders
were performed in this batch.
