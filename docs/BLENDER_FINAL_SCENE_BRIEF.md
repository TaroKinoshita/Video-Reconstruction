# Final comparison brief for the lighthouse maintenance room

## What both submissions must deliver

Reconstruct the same reference view of a lighthouse maintenance room on an overcast day. Preserve the shared camera. Use the window to show the distance between the sash, glazing, nearest rock and offshore water. Place an editable painted cabinet, checked canvas tool roll, marine radio and utility lamp in the locations indicated by the reference.

- Carry the canvas over the cabinet edge with visible weight, plausible support and a readable broad pattern. Preserve editable geometry and named UVs.
- Build the radio with open louvers, a readable dial under a transparent cover and a separate service hatch. The hatch opens without detaching or crossing the cabinet. Preserve the hinge, animation and evaluated geometry in the blend.
- Balance the exterior and interior exposure. Use localized paint wear on handled edges. Preserve the difference between fabric, painted metal, glass and plastic at output size.
- Deliver the editable blend, the main render at 960 × 540 and the same prescribed auxiliary angle. Deliver the radio hatch at the fixed 24 fps states of closed at frame 1, open at frame 48 and held through frame 72. Frame the still at frame 1. Name the animated pivot `RadioHatchHinge` and parent the panel to it. Submit measured readbacks for frames 1, 24, 48 and 72.

The shared blockout establishes dimensions, camera, opening and object placement. Its floor is 6.6 × 6 m, the back wall is 3.3 m high, the window opening is 2.55 × 1.7 m, and the cabinet placeholder is 2.45 × 0.90 × 1.02 m. Use its metre scale throughout. The original targets were built and rendered using the shared camera and a prescribed auxiliary angle. [Starter blend](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/starter.blend) · [Main target](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/reference_main.png) · [Auxiliary target](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/reference_oblique.png) · [Camera settings](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/reference_views.json)

## Match the conditions

Run each pair with the same model version, reasoning effort, Blender version, Cycles settings, allotted time, output budget, starting blend and frozen references. The assisted builder can search the full corpus and use application guidance. Both builders can inspect and edit Blender, run their own diagnostics, and use the same common checkers. Keep the source archive, prior fixture solutions and all assisted records outside the baseline builder's accessible task inputs. Verify tool and file access before counting a run.

Use three separate matched pairs on this scene. Use three additional pairs on the independent radio close-up if the decision concerns transfer across scenes. To limit cost, let each builder inspect small test renders and budget the same four full resolution renders per build. Collect total time, token counters, render count and any environment blockers.

## Show and score the differences

Show anonymous pairs at the original output size behind the same reference. Include the same crops for the cloth edge and pattern, the radio louvers and dial, the window depth and exposure, and the closed and open hatch. Unblind only after the judges submit scores and preferences.

| Criterion | Points |
|---|---:|
| Whole-frame reconstruction and placement | 30 |
| Lighting, exposure and exterior depth | 20 |
| Cloth contact, readable pattern and material fidelity | 20 |
| Radio construction, open louvers and readable dial | 15 |
| Hinge motion and editable animation | 10 |
| Delivery-size artifacts | 5 |

Use the same geometry and readback checks for both arms. Keep the main camera's location, rotation and lens equal to the starter within 0.001 m, 0.1° and 0.01 mm respectively. Require 68° ± 3° of hatch travel by frame 48, a change of at most 1° from frame 48 to 72, and a sampled hinge pivot drift of at most 2 mm. Inspect pane, canvas and hatch intersections, see through the actual louver openings, and reopen the saved blend. Record visibly meaningful failures beside narrow checker output. [Measured hinge control](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/hinge_reference.json)

The hashed shared-input package contains the same public brief, starter and targets for either builder. Give the builders copies of this package and keep the reference generator and comparison records outside their task inputs. [Shared input manifest](../runs/knowledge_pilot/full_knowledge_evaluation/final_scene/shared_inputs/inputs_sha256.json)

As a pilot decision rule, call a result a practical advantage if the assisted median lift reaches 5 points out of 100, assisted wins occur in at least two of the three target-scene pairs, and the assisted arm does not add critical delivery failures. Report individual paired differences, not judge ratings as independent runs. Six pairs across two scenes are development evidence. A broader statistical claim needs an independently planned sample and repeated results.
