# Development task D01 — small editable cabinet

Run only when the user requests the development test. This is a new development
fixture, not a held-out film task. Same user prompt, model/version, execution
tools, limits and output views apply to both conditions. No prior output may be
read by the other condition. Knowledge is available only in the assisted condition.

Build an original freestanding cabinet, approximately 1.2 m wide, 0.45 m deep,
0.9 m tall. Dimensions are project task choices, not manual defaults. Include a
closed cabinet carcass, two independently editable doors, separate handles and
feet, a simple floor slab, camera and Area light. Use plain procedural materials;
wood direction should agree across the chosen large panels. Use geometry for
handle silhouette and visible edge rounding. Preserve object editability.

Deliver front three-quarter and rear three-quarter PNG views at 640x480, plus
an editable .blend. At most four render invocations, including repair views.
Report actual version, engine, unit scale, prop names/datablock ownership,
boundary/nonmanifold counts for intended solid parts, bevel stack settings,
coordinate/material bindings and any unknowns. Reopen the file and verify the
same object identities and critical settings. Do not infer closure from volume.

Record measured elapsed time, token/cost information if available, tool calls,
render count, card revisions and evidence accesses. Save each run in a NEW
directory under `runs/knowledge_pilot/`; never overwrite an earlier condition.

Assess after both runs: separate editable parts, closed intended solids, front
and back completeness, useful edge highlights at output size, coherent material
scale/direction, readable handles/contact shadows, successful saved-file reopen,
and remaining visible failures. Keep numeric validity and visual quality separate.
Use anonymous image labels for human comparison. One pair is a development
signal; it is not evidence of improvement for arbitrary videos.
