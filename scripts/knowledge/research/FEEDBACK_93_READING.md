# Blender 5.2 mesh Weight Paint

F93 covers all ten Mesh Weight Paint articles and 17 distinct supplied figures. [Article findings](feedback_93_readings.json)

## Check a deformation in pose

1. Put the armature in Pose Mode, disable Lock Object Modes, and put the mesh in Weight Paint. With Bone Selection enabled, select the bone for the group you want to inspect. Use the armature's In Front display if the mesh obscures the controls.
2. Check group membership and numeric weight separately. The color figures show the default blue-to-red range and the optional black for unreferenced vertices. Inspect the active group and neighboring deform groups, along with any selection mask that limits the edit.
3. For an abrupt transition near a joint, enable vertex selection and use Smooth on the affected vertices and intended group subset. The connected-neighbor examples include a 0.25 result from weights of 1, 0, 0 and 0 at factor 1, and a 0.5 transition at a loop bordered by weights of 1 and 0. Compare the edited zone in a bent pose.

## Apply the right operation

| Goal | Operator or setting |
|---|---|
| Give each vertex a total deform influence of one | Use Normalize All for the intended group subset and review locks first. Auto Normalize maintains totals during painting. Normalize scales the highest value in the active group to one and keeps that group's ratios. |
| Balance a joint without shifting selected support bones | Lock the support groups. Lock Relative displays the balance among the unlocked groups. Multi-Paint edits the combined selected weight while preserving ratios; seed all-zero vertices with a small Smooth pass before painting them. |
| Copy left-side weights to a right-side bone | Check rest-pose symmetry or topology correspondence. With Mirror Weights, selecting both paired vertices exchanges weights. One-sided selection copies to the selected side. Flip Group Names changes the group's side assignment. Mirror Vertex Groups is the separate painting option. |
| Clean weak assignments before export | Clean removes memberships below a cutoff. Keep Single preserves at least one group assignment, so still verify that the remaining group is a useful deform influence. Limit Total removes the weakest weights until the limit is reached. Recheck the affected pose. |
| Transfer weights between aligned meshes | Select the visible source meshes then the destination as active in Weight Paint. Verify mapping and group matching. Invoke Transfer Weights again after edits. Adjust Last Operation re-runs the earlier operation from its original state and can discard intervening work. |
| Set a falloff across a larger area | Use linear or radial Gradient. Set the initial weight and lower Strength to blend with the current values. Confirm the selected vertices before applying. |

The manual's figures clarify Invert as `1 - weight`. The Symmetry page has a Vertex Paint mode label despite its location, and the usage page's single-bone selection note does not describe the separate Multi-Paint workflow. These findings are based on the saved English manual and figures. No deformation was generated in Blender.
