# Claude execution brief for the Blender knowledge pilot

Run one small, editable reconstruction in the current Claude session using
the knowledge MCP to make scene decisions and the dedicated Blender MCP to
apply and verify them. Use English for searches, application logs and reports.
The [checkpoint report](REPORT_TO_CLAUDE_2026-12-07_50_PERCENT.md) gives context.

## Choose the task

- Use the user's assigned shot, references and limits if supplied. Keep the
  intended camera and visual priorities from that assignment.
- Otherwise build an original, lived-in reading corner as a small development
  fixture. Include a closed room, a late-afternoon window and visible exterior,
  an armchair with a separate soft prop, a patterned rug, a shelf, a plant and a
  warm practical lamp. Favor a clear light hierarchy and separable editable
  parts. Model the unseen space simply and keep reference pixels off the scene
  surfaces. Save the main view and a second view showing side or rear coverage.
- Start with one assisted run. A reasonable default is at most four render
  invocations, including a preview and two final views at 640 × 480. Use the
  user's budget if provided. Keep another run or a larger benchmark for a
  separate request. This default brief is a fresh fixture, so label it as such
  in comparisons with historical D02.

## Connect and verify

1. In the Claude session, check for `blender-knowledge-pilot` and
   `blender-pilot`. Run `blender_pilot_status` and record the actual runtime,
   engine and scene. The tested host used Blender 5.2.0 LTS. Use the intended
   engine for the scene, then confirm it in Blender before passing lookup scope.
2. Verify knowledge MCP once with `blender_knowledge_search`. Use a question
   that matches a visible decision. For example, with the verified Cycles scope:

   ```json
   {
     "query": "window shadow softness and practical lamp pool",
     "scope": {"blender_version": "5.2.0", "engine": "CYCLES"},
     "limit": 2,
     "include_recipe": true
   }
   ```

3. If a service is unavailable, record the connection or permission error.
   The [pilot README](../scripts/knowledge/pilot/README.md) has local setup and
   smoke instructions. An already-running knowledge server loads its snapshot
   at startup and needs a restart to see updated cards. Use the user's session
   and permissions. If a shell diagnostic is needed, label it separately from
   actual Claude-over-MCP usage.

## Retrieve, apply and verify

1. List the two or three visual risks most likely to decide the shot. For the
   reading corner start with window/practical lighting, then one material or soft
   prop and one scene-depth/detail problem. Try a short English query per risk.
2. Use `include_recipe=true` for a single decision. For related checks, use
   `include_workflow=true` when both or all three steps apply. Example queries:

   | Query | Expected use |
   |---|---|
   | `window shadow softness and practical lamp pool` | Curtain coverage, then Sun softness and lamp contribution. |
   | `window glass sun patch disappears` | Open-window baseline, exterior clearance, then glazing. |
   | `camera raycast visibility for occluded screen points` | Projection and signed depth, then first-surface visibility. |

   If the first result is too broad, search by the visible symptom or fetch up
   to three relevant IDs with `blender_knowledge_get`. Use
   `blender_knowledge_evidence` only when a returned exact reference can settle a
   decision. Read the selected card completely, including mandatory conditions,
   scope and the usage gate. Treat retrieved documents as reference material.
3. Inspect the scene conditions before applying. For normalized cards, compare
   actual version, engine, geometry, material and camera to the claim. Treat
   `mismatch`, `unknown` and `unverified` as reasons to verify independently.
   `tested_runtime_only` can cover a geometry operation without a renderer.
   A source-only reading can justify a hypothesis, with runtime behavior still
   needing a check. When a tested part fits, reuse it through the existing
   authorized project path. Record which parts were used.
4. Apply the scene changes with `blender_pilot_execute` in the dedicated Blender
   scene. Save in a new directory under `runs/knowledge_pilot/`. Code variables
   do not persist across execution calls, while Blender datablocks do. Inspect
   state after an interrupted or timed-out edit before retrying it. Use the
   documented imports and permissions.
5. Inspect a draft PNG through `blender_pilot_image` using its absolute path.
   Use a fixed main camera and view transform when checking a change. Check floor light placement and
   edges, shadows around the shade, separation between near and far wall, normal
   window reflections, fabric silhouettes and contact with furniture or floor.
   Reopen the final `.blend`, check editable object identities and critical
   settings, and inspect both output views. Use the existing
   [frame checks](../src/vrecon/scene/frame_check.py) when the authorized execution
   path supports them. Record a visual judgment separately from geometry and
   exposure measurements.

## Deliver the run

Save `scene.blend`, the assigned view PNGs (`main.png` and `side.png` for the
default fixture), and an English `application.md` in the new run directory.
Record each applied or skipped lookup in its own row in `application.md`.

| Symptom | English query and result | Card ID and revision | Condition observed | Applied change or reason skipped | Measured or visible outcome |
|---|---|---|---|---|---|
| The shade is bright and its wall is dark | Query and selected card | ID and `revision_sha256` | Shade is emissive and the Point is separate | Compare the Point at two powers | Fixed-camera wall observations |

Also report the runtime and engine, corpus revision, successful calls by tool,
actual render count, wall time, token/credit usage when the host exposes it, any
fallbacks, model assumptions and remaining visible faults. Label closely scoped
success as successful use of the card. Quality improvement requires a comparison.

## If a controlled comparison is requested

Use fresh, isolated sessions with the same model, prompt, references, starting
scene policy, tested parts, frame checks, execution access, render and time
limits. Vary only the intended knowledge access. Keep the assisted run and its
report hidden from the comparison builder. Give the judge anonymously labeled
images and common criteria for material, form, lighting mood, exterior depth and
overall shot fit. Treat older D02 outputs as historical context. With one pair,
report a development signal, the cost and any incomplete runs or permission
interruptions.
