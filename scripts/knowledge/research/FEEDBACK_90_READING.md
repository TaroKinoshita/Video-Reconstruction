# Blender 5.2 custom meta-rigs and generated controls

F90 completes the Rigify add-on reference. Both remaining English articles and all 33 distinct supplied figures were reviewed. [Article findings](feedback_90_readings.json)

## Build and configure the meta-rig

1. Use Edit Mode to insert a sample or build chains with connected bones. Parent separate sub-rigs using Keep Offset and assign the type to the first bone of each chain in Pose Mode. Compare the required topology with the sample before generation. The human and cat illustrations show how different characters use the same sub-rig components.
2. If replacing the default root, create a parentless bone named `root` with `basic.raw_copy` or no Rigify type. Check settings after generation. The manual describes common inheritance of FK locks, widgets and custom properties and of deform parenting and B-Bone settings, with exceptions per sub-rig.
3. Validate Collection References before and after joining meta-rig armatures, and again between renaming collections and joining if both operations are needed. The layout figures show how UI Row controls placement, UI Title controls the display label, and row zero hides the collection without a visibility button. Color sets and selection sets are configured by collection.
4. For a driven pose, set the normal action's control, transform channel, coordinate space and input range. Compare the computed Default Frame with the intended neutral pose. For a corrective driven by two actions, list it below both triggers and consider the pose where both reach the end. Corrective progress is the product of the two trigger progresses, so it remains at the start if either trigger is at its start.

## Operate the generated animation controls

| Task | Documented control and behavior |
|---|---|
| Blend a normal limb between IK and FK | The slider runs from IK at 0 to FK at 1. The main snap button handles the current frame and honors Auto Keying. Action works across keyed frames under Rig Bake Settings. Clear deletes keys on the corresponding controls in the bake interval. |
| Change the space of an IK control | The parent switch operator preserves world position and orientation. The raw dropdown can cause a jump. Use the bake operator for a preserving switch across a range. |
| Snap a foot that uses heel roll | The illustrated With Roll operator infers heel rotation from a ground plane based on the current IK control orientation. This keeps roll and rock on the heel control where possible. |
| Pin a fingertip | Pose the finger with FK first, snap the optional tip control, then blend in Finger IK. The finger master curls the chain through local Y scale. |
| Change the number of active spline tentacle controls | Use the plus/minus operators when animating the count. They key the count with Constant interpolation and position and key the relevant end control at its hidden position. Direct Tip Control uses End Twist Estimate when rotation exceeds the automatic range. Spline IK-to-FK snaps are approximate and the UI has no range-bake button for them. |
| Set head, neck, or tail follow | Head and neck interpolate from Torso to Chest. Tail interpolates from Torso to Hips. The torso itself has a switchable parent. |
| Aim eyes or move the mouth | The common eye target has a switchable parent and individual targets can affect the iris or pupil according to weighting. Eyelids Follow and optional Eyelids Attached are separate. Mouth Master transforms the lips independently of the jaw, while Mouth Lock suppresses lip opening driven by jaw motion. |

The supplied panels show controls for particular generated rigs. Optional controls depend on sub-rig generation settings. This batch uses manual and figure evidence and includes no Blender execution or animation creation.
