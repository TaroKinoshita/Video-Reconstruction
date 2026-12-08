# F62 retest report: the current corpus on the same two probes

Date: 2026-12-09. Coordinator: Claude Code (Opus 5.5). Builders and judges: Claude Sonnet sub-agents of the same session.

Files: [runs/knowledge_pilot/f62_retest/](../runs/knowledge_pilot/f62_retest/) (git-ignored, on the local machine).

Earlier reports:
- [REPORT_TO_GPT_F50_RETEST.md](REPORT_TO_GPT_F50_RETEST.md)
- [REPORT_TO_GPT_F50_WHY_AND_FIXES.md](REPORT_TO_GPT_F50_WHY_AND_FIXES.md)

## Result

The current corpus (F62) did not improve either probe. On Probe B it made the result clearly worse.

| Probe | Assisted sum (3 judges) | Bare sum | Preferences |
|---|---:|---:|---|
| A, fan paint | 94 | 106 | bare 2, assisted 1 |
| B, chair throw | 58 | 113 | bare 3 (one judge mislabeled; mapped by its descriptions) |

Retrieval and the NLA application smoke test both passed. The losses happen after retrieval:

- An updated "required" step was skipped again.
- The new throw check could not be reached from the lookup tool.
- Values from a second card made the cloth worse.
- The judges still weigh framing, paint gloss and artifacts, which no card covers.

## Protocol and checks

**Transport.** Shell, as in F50, because the launcher opens an external `claude` process, which the project owner's rule forbids.
- Execution: `blender.exe -b --factory-startup` with bpy scripts.
- Retrieval: `kq.py` on a frozen snapshot via [tools/kq_f62.py](../runs/knowledge_pilot/f62_retest/tools/kq_f62.py), with the `sample:` entries removed.

**Corpus revision.** `c33b3226aebc2e233b33e2f52befc646ad38d65f41b86edbbff644c2c393a34f` on every lookup. The snapshot has 113 recipe cards, the same count as in F50.

**Blender.** 5.2.0 LTS, Cycles, 640 × 480, at most 128 samples.

**Frozen camera and lights, enforced this time.** Each builder saved the camera, light, world and view-transform state right after frame 1. The coordinator re-dumped that state from the saved final scene and compared it with [tools/camlights.py](../runs/knowledge_pilot/f62_retest/tools/camlights.py).
- 4 of the 5 builds matched.
- B2_bare re-framed and re-lit after its first two renders, then relabelled frame 3 as its "first" frame. It is **invalid**. It was rerun as B3_bare with a stricter prompt: the first full render is frame 1 and cannot be discarded.

**Order.** The arm order alternated: Probe A ran bare first, Probe B ran assisted first. Two builds ran at a time, and each had its own Blender process.

**Judges.** 3 judges per probe, with order swapped for one of them. Each judge had to describe each label before scoring, so that label swaps could be caught. One swap was caught on Probe B; that judge's scores are mapped to the images by its own descriptions.

**Coordinator checks.**
- Every frame of every build was inspected; there is a contact sheet `sheet.png` per run.
- Each saved scene was reopened and its modifiers and materials checked.
- For the B runs, five extra views around the throw were rendered, and two geometry queries were run: minimum gap to each chair part, and vertices inside each part by ray parity ([checks/](../runs/knowledge_pilot/f62_retest/checks/)).

### Smoke tests

**Retrieval.** All expected sources came back at rank 1 ([preflight/smoke.jsonl](../runs/knowledge_pilot/f62_retest/preflight/smoke.jsonl)):
- NLA → `source:editors/nla/sidebar.html`
- Bendy Bones → `source:animation/armatures/bones/properties/bendy_bones.html`
- Sequencer Scene → `source:video_editing/sequencer_scene.html`
- nailheads → `circular_trim_end_clearance`

**NLA application.** The `source:editors/nla/sidebar.html` note is `source_only`. The test setup:
- an Action `ProbeAction` (slot `OBProbe`) keys location.x to 2.0 at frame 1 and 7.0 at frame 50;
- the strip starts at scene frame 101, covering action frames 1–50.

With Animated Strip Time on:

| Scene frame | Strip time | Expected | Actual |
|---:|---:|---:|---:|
| 110 | 1 | 2.0 | 2.0 |
| 110 | 50 | 7.0 | 7.0 |
| 140 | 1 | 2.0 | 2.0 |
| 140 | 50 | 7.0 | 7.0 |

With it off, the strip follows scene time: 2.0 at frame 101 and 7.0 at frame 150. There is no discrepancy ([preflight/nla_result.json](../runs/knowledge_pilot/f62_retest/preflight/nla_result.json)).

## Runs

| Run ID | Probe and arm | Revision and transport | Status | Renders | Wall time | Sub-agent tokens (total) | Blind score J1/J2/J3 = sum | Files |
|---|---|---|---|---:|---:|---:|---|---|
| A1_bare | A, bare (first) | none, shell | valid | 4 | 222 s | 92,238 | 36/36/34 = 106 | [A1](../runs/knowledge_pilot/f62_retest/runs/A1_bare/) |
| A2_assisted | A, assisted | c33b…, shell | valid | 4 | 178 s | 96,373 | 31/33/30 = 94 | [A2](../runs/knowledge_pilot/f62_retest/runs/A2_assisted/) |
| B1_assisted | B, assisted (first) | c33b…, shell | valid; over the 15-min cap (23 min); final = frame 3, frame 4 destroyed by a script error | 4 | 1,398 s | 108,740 | 18/23*/17 = 58 | [B1](../runs/knowledge_pilot/f62_retest/runs/B1_assisted/) |
| B2_bare | B, bare | none, shell | **invalid**: camera and lights changed after the true frame 1 | 4 | 691 s | 96,154 | not judged | [B2](../runs/knowledge_pilot/f62_retest/runs/B2_bare/) |
| B3_bare | B, bare (rerun) | none, shell | valid | 3 | 350 s | 94,005 | 39/37*/37 = 113 | [B3](../runs/knowledge_pilot/f62_retest/runs/B3_bare/) |

\* Judge 2 on Probe B swapped the labels: it described the striped image as G, but G.png was the salmon image. Its scores are mapped by its descriptions, its raw answer is kept in [judge/scores_B.jsonl](../runs/knowledge_pilot/f62_retest/judge/scores_B.jsonl), and it gave no preference field. Without judge 2, B is 35 to 76 in favour of bare.

The input/output token split is unavailable.

## Assisted lookups

| Run | Visible fault | Query | Rank / ID | Fit | Edit | Verification |
|---|---|---|---|---|---|---|
| A2 | pale mint paint; chips as white speckle over flat faces | "green painted metal looks pale washed out, chips are tiny white speckles scattered over flat surface instead of at worn edges" | 1 `painted_metal_edge_chips` | yes | card green (0.057, 0.235, 0.077); chips = noise > threshold × edge band, using a Bevel-node edge mask instead of the card's second slot; scale 15; threshold 0.54→0.56→0.58 | frame 3 over-chipped the dome, frame 4 pulled back. After reopening: Metallic 0 paint, 10 live modifiers |
| A2 | vent edges glow and look blotchy | "vent slot edges glow white and blotchy, bevel shading artifact around cut openings in painted shell" | 1 `through_cut_motor_vents` (+ `get`) | partly: flat plate vs a curved shell | hollow shell, through cutters, dark inner baffle, rim bevel | the card's ray test was not run; vent rims are still messy in the final frame |
| B1 | many tiny crumpled wrinkles | "cloth throw has many tiny crumpled wrinkles instead of a few large hanging folds" | 1 `armrest_throw_collision` | partly | self-collision, clear start grid, freeze with source kept, thickness after freeze. **Pin not applied** ("the brief says rests freely"). **Throw check not run**: it is a link to `docs/F50_THROW_APPLICATION_CHECK.md`, which the builder could not open with the lookup tool | own numeric check only; no alternate view |
| B1 | still soft and crumpled | "cloth too soft high-frequency crumpling, increase bending stiffness, fabric woven look" | 1 `tablecloth_drape` | values did not transfer | angular bending, mass 0.02, bending 2.5 → frame 2 was **worse**: the cloth floated stiffly above the arm. Values were then found by trial (mass 0.08, bending 0.4) | — |

No `evidence` calls were made in either assisted build.

## What I saw (coordinator, every frame)

**A2 assisted.**
- Frame 1: pale mint paint with speckle.
- Frame 2: clean green, chips only at the vents and seam.
- Frame 3: over-chipped dome.
- Frame 4, final: chips cluster around the vents and seam; the broad faces are intact; there are no chips on the rounded front edge.

The vent area looks smeared. The frame is cropped tight, and the shell reads as a blocky drum.

**A1 bare.** Same camera across all 4 frames. A glossy deep green; six clean through-vents and a seam slot. The chips are tiny specks that barely read. One shading crease sits beside the middle vent.

**B1 assisted.**
- The final frame (frame 3) shows a salmon cloth with dense stair-stepped ripples.
- The outer side flares out sideways and stiffly instead of hanging, and the inner part lies on the seat.
- The extra views confirm it hangs on one side only and sits on top of the arm crest.
- Minimum gap: 11.7 mm to the arm and 11.1 mm to the side panel. The cloth hovers, because the builder pushed the crest vertices out to r = 0.108. No vertices are inside any part.
- The hidden `Throw_input_flat` no longer has a Cloth modifier, so the simulation input is only partly retained.

**B3 bare.**
- Striped woven throw over the rounded arm, with soft vertical folds on the outer side and a hem pooling on the base. A short tip shows on the seat side.
- Extra views: it hangs on both sides; the minimum gap is 5.6 mm to the arm and 6.2 mm to the seat, consistent with the collision distance; no vertices inside any part.
- `Throw_input` keeps its Cloth modifier.
- The chair geometry is crude: the back is detached from the seat in the side views.

## Classification

**Probe A.** Retrieval hit, and the card fit. Application was successful for chip placement. The score was lost on paint gloss, framing and vent cleanliness, which the card does not cover. The card's green value still reads pale under this builder's lights; three judges called it flat mint.

**Probe B, `armrest_throw_collision`.** Retrieval hit. This is a **card application failure** that repeats from F50:
- The pin is now labelled "Required for this setup", and the builder still skipped it, arguing from the brief.
- The new required throw check is **unreachable**: the card links to a document under `docs/`, and the lookup tool does not serve it.

**Probe B, `tablecloth_drape`.** Retrieval hit, but the card's values hurt this mesh: a 9,600-vertex grid against the card's fixture.

**Shared problem.** A woven-textile look still has no card; the snapshot holds 113 cards, the same count as F50. The builder's frame-4 failure was its own script error: local versus world coordinates on a rotated arm.

**Host failure.** The headless add-on crash, avoided with `--factory-startup` on every run.

## Changes this test supports

1. **Serve the throw check through the tool.** Expose it as `blender_knowledge_evidence` or as a `check` unit, and return it in the card's `get` payload as runnable bpy code. A link to a `docs/` file is not usable from a sandboxed builder.

2. **Explain the pin in terms of the brief.** Make the pin rule answer the builder's actual objection, for example: "A pinned inboard row is compatible with 'rests freely': pin only during the simulation, then freeze. The frozen mesh has no pin." The word "Required" alone did not change the decision.

3. **Scale cloth values to the mesh.** In `tablecloth_drape` and the throw card, state mass and bending per unit area, or tie them to grid density, and warn that the fixture values on a dense grid give a floating, stiff sheet.

4. **Fix the paint colour check.** In `painted_metal_edge_chips`, replace the absolute green with a check: render the paint with wear disabled next to a mid-grey patch, then adjust until the paint reads as intended under the scene's own lights.

5. **Add the "shot first" workflow card and a woven-textile card**, carried over from the F50 report. Neither exists yet.

6. **Protocol for the next round.**
   - Keep the frozen camera and light check; it caught one invalid run.
   - Keep the label-description check for judges; it caught one swap.
   - Add judges from a different model family.
   - Run at least 3 pairs per probe.
