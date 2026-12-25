# Blender 5.2 Rigify setup and rig types

F89 reviews 12 English articles and 22 distinct supplied figures. The batch covers the introduction, generation and fitting basics, Feature Sets, and all seven pages of the bundled Rig Types reference. [Article findings](feedback_89_readings.json)

## Fit the meta-rig and set the target before generating

- Use the editable meta-rig to record the fitted rest position and component settings. Pose-mode fitting needs Apply Pose as Rest Pose before generation. Connected children cannot translate independently in Pose Mode.
- Keep the rig and meta-rig visible for regeneration. The illustrated Advanced panel exposes Target Rig, Rig UI Script and Widgets Collection. Confirm Target Rig before regenerating, since an empty target creates another object even when the name matches.
- Bind and verify the mesh separately. The generated DEF bone collection identifies deform bones. When upgrading a legacy face, check existing poses and animation in addition to skinning compatibility.

## Check topology and alignment before diagnosing controls

- The arm and leg figures show the intended connected chains. The leg uses an unconnected child of the foot as its heel pivot. Fit its width and floor contact from two views and give the elbow and knee a slight initial bend in the intended plane.
- Face illustrations locate lid, mouth, and jaw loops, the eye pivot, and bridging bones. Preserve coincident heads and tails at merge points. The modular eye requires paired upper and lower skin chains with shared corners. The jaw requires top/bottom and left/right chain segments for each lip loop.
- The finger figures show how to place joints on knuckle edge loops and leave spacing between palm heads. Verify curl with the finger master after generation. Finger IK is designed to temporarily pin a fingertip while preserving the FK starting shape. The Separate IK Toe option enables accurate IK-FK snapping across leg poses.
- The illustrated composite spine changes its chain partition when head or tail is enabled. Its tail points in the reverse direction to the standalone tail. For spline tentacles with direct tip control, the manual specifies End Twist Estimate for rotations beyond 180 degrees.

The limb diagrams still display the compatibility wrapper `limbs.super_limb`. The current prose documents `limbs.arm`, `limbs.leg` and the paw variants separately. The finger section's link text names `basic.raw_copy` for the held-object parent while its link target and tag documentation point to `basic.pivot`. The findings record the documented tag behavior without treating that cross-reference as runtime evidence. No rig generation or animation test was performed.
