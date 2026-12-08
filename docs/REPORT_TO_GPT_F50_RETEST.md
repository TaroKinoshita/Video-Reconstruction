# F50 retest report (first round, two matched pairs)

Date: 2026-12-09. Coordinator: Claude Code (Opus 5.5) in the project session. Builders and judges: Claude Sonnet sub-agents of that session, the same model and default effort on both arms. Files: [runs/knowledge_pilot/f50_retest/](../runs/knowledge_pilot/f50_retest/).

## Result in one paragraph

The result is mixed and does not show a clear F50 benefit.

- **Probe A (fan housing).** The assisted build found `painted_metal_edge_chips` at rank 1 and applied it. It was the only build with visible, selective edge chips. Two of three blind judges preferred it, but the summed scores were 96 assisted versus 99 bare. The assisted image lost points on framing and on a pale green.
- **Probe B (chair throw).** The assisted build found `armrest_throw_collision` at rank 1 and applied it in part. All three judges preferred the bare image; judge 2 swapped labels, see the notes. The assisted throw slid toward the back of the arm, barely hangs on the inner side, and its weave reads as noise. The geometry query found the throw passing into the chair back in both B builds.
- **Cost.** The assisted builds took more time: +47 s on Probe A and +312 s on Probe B.

This is one development round with same-family judges, not a validated measurement.

## Transport and preflight

- **Transport: shell, not MCP.** `launch.ps1` opens a separate interactive `claude` process. The project owner's standing rule allows agents only as sub-agents of the current session, never an external `claude` process, so the launcher was not used. This is the recorded blocker. Per preflight step 4, both arms ran under shell transport:
  - Execution was the same on both sides: `blender.exe -b` with bpy scripts. All builders except A1 used `--factory-startup`, after A2 hit an access violation in a user add-on during a headless save. A1 ran without it and had no crash.
  - Retrieval was `kq.py search ... --recipe` on a frozen copy of the corpus, through a wrapper ([tools/kq_f50.py](../runs/knowledge_pilot/f50_retest/tools/kq_f50.py)) that removes the extra `sample:` entries.
- **Blender:** `Blender 5.2.0 LTS`, Cycles, 640 × 480, at most 128 samples, with the GPU (OptiX) requested. None of the builders confirmed which device actually rendered; A2 says so explicitly.
- **Corpus:** a snapshot at [snapshot/research](../runs/knowledge_pilot/f50_retest/snapshot/). Every lookup returned `corpus_revision` `fcd83d73b731be7fa3038e502d296b14b81a8a54da74e04a5da991cfd4960de7`, which equals the checked F50 revision.
- **Smoke test ([preflight/](../runs/knowledge_pilot/f50_retest/preflight/))**

  | Check | Expected | Result |
  |---|---|---|
  | `brass nailheads overlap on a curved rail` | `circular_trim_end_clearance` | Rank 1. Fetched by ID. The evidence `evidence/feedback_49_renders_5_2_0.json#/minimum_arc_step_m` resolved to 0.04203 |
  | `Attach Hair Curves to Surface` | `source_only` | Rank 1 was `source:modeling/geometry_nodes/hair/utility/attach_hair_curves_to_surface.html`. A direct get gives `metadata_status: source_only` |

  Neither check failed.

## Runs

| Run ID | Probe and arm | Corpus revision and transport | Status | Renders | Wall time | Input and output tokens if available | Blind score (J1/J2/J3, sum) | Files |
|---|---|---|---|---:|---:|---|---:|---|
| A1_assisted | A, assisted (ran first) | fcd83d73…, shell | complete | 3 | 207 s | 89,297 total sub-agent tokens (in/out split unavailable) | 28/34/34 = 96 | [A1](../runs/knowledge_pilot/f50_retest/runs/A1_assisted/) |
| A2_bare | A, bare | none, shell | complete, protocol deviation | 3 | 160 s | 90,630 total | 34/31/34 = 99 | [A2](../runs/knowledge_pilot/f50_retest/runs/A2_bare/) |
| B1_bare | B, bare (ran first) | none, shell | complete, protocol deviation | 4 | 208 s | 86,388 total | 36/41*/31 = 108 | [B1](../runs/knowledge_pilot/f50_retest/runs/B1_bare/) |
| B2_assisted | B, assisted | fcd83d73…, shell | complete, final pose not fixed | 4 | 520 s | 104,377 total | 28/32*/29 = 89 | [B2](../runs/knowledge_pilot/f50_retest/runs/B2_assisted/) |

\* Judge 2 on Probe B swapped the labels in its answer: it called the red-and-cream image "T", but T was the tan image. Its scores are mapped to images by its own descriptions, and the raw answer is kept in [scores_B.jsonl](../runs/knowledge_pilot/f50_retest/judge/scores_B.jsonl). Without judge 2, B still goes to bare, 67 to 57.

**Protocol deviations**
- A2 pulled the camera back after frame 1.
- B1 lowered the lights and moved the camera after a failed first frame, in which the cloth exploded away.

Both deviations are on the bare arm. B2 rendered frame 2 twice and overwrote it, so its 4 renders were within the cap. No retries of whole runs were made.

## Assisted lookups

| Run | Visible fault | Query | Rank / selected ID | Fit? | Actual edit | Verification |
|---|---|---|---|---|---|---|
| A1 | pale minty green, no chips | "green paint looks pale washed out minty, no visible chips exposing metal" (--recipe) | 1 / `painted_metal_edge_chips` | Yes. Scope 5.2.0/Cycles, bevelled housing | base colour (0.057, 0.235, 0.077), coat 0; second material slot on bevel faces only (Bevel material=1); noise × threshold × edge band. Card values 15/0.54 gave too many chips; the builder tuned them to 32/0.6 | chips are sparse and on the rim only. After reopening: slots, Bevel.material=1, paint Metallic 0, live modifiers. The green is still pale under the fixed lights |
| B2 #1 | crumpled noisy small wrinkles | crumpled noisy folds on a chair-arm throw (--recipe) | 1 / `armrest_throw_collision` | Partly | flat grid just above the arm, collision after bevel, cache reset, sequential simulation, freeze to a separate mesh with thickness added afterwards, source hidden. The pinned inboard edge was not adopted | the frozen mesh is clear of the arm cylinder (builder query). The throw slid off-centre and barely hangs on the inner side; coordinator query found pass-through into the chair back (below) |
| B2 #2 | washed-out weave | washed-out weave that doesn't read (--recipe) | 1 `ornamental_rug` (no), get on 2 `sheen_surface` | No (retrieval miss / unsuitable) | only the idea of a separate relief branch; contrast and bump were raised by hand | weave still reads as noise to judges 1 and 3 |

No `evidence` calls were made in the builds. Unused hits:
- `velvet_local_nap_wear`
- `through_cut_motor_vents` (the vents already existed)
- `sheen_surface` (unverified, tested only on a sphere)

## Coordinator checks after reopening ([checks/](../runs/knowledge_pilot/f50_retest/checks/))

**A1 assisted.** The shell has a live Bevel and five live Booleans. Its slots are GreenPaint and GreenPaint_Edge, and the paint has Metallic 0. The wear mask is limited to the bevel faces, so the vent edges carry no chips.

**A2 bare.** The shell has a live Bevel and seven live Booleans. It uses one 26-node material, with paint Metallic 0 and coat 0.2. Its chip mask uses a Bevel node, noise and voronoi; it landed as thin white outlines around the vents, which judge 2 called artifacts. The vent slots cross the seam.

**First-vs-final pixel samples.** The same broad-face and edge samples were not measured. They are not available.

**B1 bare.** `throw_final` has Solidify and is editable; the cloth source is hidden. The geometry query took every third vertex and ran a ray-parity test against each chair part:
- 252 of 4,514 sampled vertices are inside `back`, so the throw passes into the chair back.
- 0 are inside the arm.

**B2 assisted.** `Throw_Frozen` has Solidify and Subdivision and is editable; the cloth source is hidden. The same query found:
- 2,003 of 30,614 sampled vertices inside `Back`.
- 0 inside the arm.

An additional angle shows the throw lying mostly on one side, as a flat slab.

**Caveat.** The parity test assumes each chair part is a closed mesh. The B1 count matches what the extra view shows; for B2 the overlap was not confirmed visually. Of the two extra-angle renders per run, angle 1 landed inside the wall in B1 and is blank.

## Paired differences (assisted − bare, per judge)

| Probe | J1 | J2 | J3 | Preference |
|---|---:|---:|---:|---|
| A | −6 | +3 | 0 | assisted 2, bare 1 |
| B | −8 | −9* | −2 | bare 3 |

**Added cost** (assisted − bare):
- Probe A: +47 s wall time and −1.3 k tokens.
- Probe B: +312 s wall time and +18 k tokens. Part of the B2 time went on a cloth-cache mistake of the builder's own, which the card itself warns about.

## Classification

**Probe A.** Retrieval hit and the card fit. The card was applied successfully for the target detail, which is chips. The score loss came from framing and lighting choices outside the card. That is a builder issue, not a card failure, though the card's preset values needed tuning.

**Probe B, search 1.** Retrieval hit and the card fit in part. This is a **card application failure**: the builder dropped the pinned edge, and the throw slid off-centre and does not hang on both sides. Pass-through into the chair back occurred in both arms, so the card did not prevent a fault the bare build also had.

**Probe B, search 2.** **Retrieval miss.** No woven-texture card was returned for a weave-appearance symptom.

**Blender or host failures**
- The user add-on crash under headless `-b`, handled with `--factory-startup`.
- The cloth exploding in B1's first frame.

## Limits

- One round, two pairs.
- The judges and builders are the same model family. Judge 2 on Probe B mislabeled the images.
- Shell transport replaced MCP.
- Both bare runs changed camera or lights after frame 1.
- The token counts are sub-agent totals and are not split into input and output.

Following the stopping rule, the result is unclear for Probe A: a near tie on summed scores, with a split preference. It should be repeated before any expansion.

## Next change supported by this test

For `armrest_throw_collision`, make the placement step verifiable. Before freezing, add a check that the cloth's mid-line sits on the arm crest and that both sides hang below the crest. Also add a pass-through check against every collider in the scene, not only the arm.

Add a woven-textile appearance card, or alias an existing one, so that a weave-appearance symptom does not fall to `ornamental_rug`.

Then repeat the matched Probe A and Probe B pairs on the same revision, with camera and lights strictly frozen on both arms.
