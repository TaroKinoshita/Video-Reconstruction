# Phase 4, step 1: look up (調べる) — what is there, 2026-12-06

Aim of Phase 4 (docs/PLAN_v3.md): build each object with knowledge, look up -> build (LOD) -> check, and beat bare
Claude by eye. The bare baselines (docs/EVAL_SET.md) all share three weaknesses; this maps each to the knowledge
that answers it.

| Weakness of bare Claude | Where the knowledge is | State |
|---|---|---|
| Flat materials (one colour per surface) | 3DCodeFactory sample functions (`look_up.py`): wood, fabric, plaster, brick, metal, skin each give 5+ functions; MANUAL_NOTES.md "Material"; GUIDE.md rule 5; research cards (materials, wood light, displacement) | there; samples not yet quality-checked |
| No detail (boxes, no edges) | GUIDE.md rules 2-4 and 10 (LOD); MANUAL_NOTES.md "Shape"; samples (mouldings, raised doors, lathed profiles); research cards (bevel/normals, curves, cushion, drape) | there |
| Box people | Phase 6 people builder (already working); the samples helped people little (HANDOFF_2026-12-05) | not from look-up |

Sources:
- Blender manual: `scripts/knowledge/manual.py find/show` (all 2,361 pages offline) and `MANUAL_NOTES.md`.
- 3DCodeFactory (Apache-2.0): code of the Blender items in `%LOCALAPPDATA%/vrecon/knowledge/src`, searched by
  `look_up.py LIB WORDS`. 483 of about 4,187 items were collected when the fetch stopped (8 refusals in a row);
  restarted 2026-12-06 with `code.py "$K" all` (goes on where it stopped, user's OK of 12-05).
- Research corpus `scripts/knowledge/research/` (cards with conditions and tested evidence): written by another
  agent, still growing; read only from here (`MODEL_USE_GUIDE.md` first).
- GPT notes: the user hands them over later.

Open before building:
1. Quality check of the samples (2026-12-06: 1,008 scenes judged, 171 fail; first 320 by eye, next 688 by a Sonnet sub-agent): `previews.py "$K"` fetches each collected scene's
   preview and makes sheets of 24; judged by eye, 55 of 320 failed (toy/cartoon look, diorama on a plinth, no
   materials, almost empty, too dark). The list is `scripts/knowledge/sample_check.json`; `look_up.py` skips those
   scenes and marks hits whose look is not checked yet (about 200 previews did not download; new scenes keep
   arriving). Run `previews.py` again and add new fails to the list before a test.
2. Scene 4722 (near-copy of a test subject) is in the fail list, so it is never found.
3. Judge clips stay unseen: the look-up uses object words only, never their frames.

## First test of the GPT knowledge pilot at 25% (2026-12-06)
Task D01 (scripts/knowledge/pilot/DEV_TASK.md, cabinet 1.2 x 0.45 x 0.9 m), two sub-agents of this session, same prompt,
same headless Blender 5.2.0 + Cycles, 4 renders each. B also had the knowledge service from the shell
(`runs/knowledge_pilot/kit/kq.py`, the same `vrecon.knowledge_mcp.Knowledge` the MCP server uses). Outputs:
runs/knowledge_pilot/D01_A (bare), D01_B (knowledge), D01_pair_top1_bottom2.png (top B, bottom A).
- Look: no visible gain. Both are clean closed cabinets with bevels, two doors, bar handles, feet. B's wood is
  wavy (looks drawn); A's straight grain looks more like real veneer. A's top is burnt out in the rear view.
- Checks: both 0 open / 0 non-manifold edges and reopen fine. B used 5 cards (hard_panel, procedural_wood,
  hinged_door, area_light, normal_geometry_policy); they shaped settings, not the look. B: ~15 tool calls, 186 s,
  111k tokens; A: ~10, 147 s, 93k.
- Reading: a single plain cabinet is too easy: bare Claude already bevels, splits parts and gets grain direction right.
  The weaknesses seen in the film baselines (flat materials, no detail in a full room) are not tested by D01.
  One pair is a development signal only. Next test should be a cluttered room corner judged by look.

## Second test: lived-in reading corner (D02, 2026-12-06)
Same setup as D01; a closed room corner, late afternoon, film-like, 6 renders each, 960x540 Cycles. Outputs:
runs/knowledge_pilot/D02_A (bare), D02_B (knowledge), D02_pair_top1_bottom2.png (top A bare, bottom B knowledge),
D02_blind/ (X = B, Y = A, given to a blind judge sub-agent).
- Blind judge: knowledge wins, slightly. Knowledge better on materials (floor, rug, curtain fabric), soft things
  (simulated cushion, draped throw, pleated curtains) and detail (fuller bookshelf). Bare better on mood and light
  (warmer, more like a film), but loses half the room to darkness. My own look agrees.
- Cards that changed what is seen: pressure_cushion, tablecloth_drape + cloth_cache_static_pose (soft things),
  backlit_sheet (curtains glowing in the sun), procedural_wood, sheen_surface, procedural_sky. These are the weak
  points of the film baselines (flat materials, no soft detail).
- Both still fail the same way: rug patterns fake (dots / plain oval), plant leaves flat ovals, plain walls,
  window outside weak. No card helped there (plants, rug patterns, wall wear are thin in the 25% corpus).
- Cost: knowledge 708 s, 164k tokens, ~19 tool calls; bare 439 s, 115k tokens, ~12.
- One pair: a development signal, not proof. It says the knowledge works where it has cards, and not yet on mood.

## Third run: knowledge + sample code (D02_C, 2026-12-07)
Same D02 prompt; the builder also had `look_up.py` (3DCodeFactory functions, failed-look scenes excluded).
runs/knowledge_pilot/D02_C, D02_BC_top_B_bottom_C.png, D02_blind2/ (P = C, Q = B).
- Blind judge: knowledge-only (B) wins clearly. C looks like a clean stylised/game render: evenly lit, plain rug,
  slab throw, flat walls. C has a real sun patch with window-bar shadows and a fuller bookshelf.
- The builder used one sample function (bookshelf filling) and listed but skipped the plant/rug ones; it read the
  pressure_cushion card but did not run the cloth sim. 230 s, 109k tokens (it spent less than B).
- Reading: the samples did not fill the gaps (plants, rug, walls) because the builder did not use them. Having more
  sources did not make it work harder. The run-to-run spread is large: one run per condition cannot separate a
  small effect from luck. Before more source tests, the builder needs a fixed procedure (per main object: look up,
  then use or say why not) and 2-3 runs per condition.

## Three runs each: bare vs fixed procedure (2026-12-07)
Procedure: runs/knowledge_pilot/kit/PROCEDURE.md (list main things; per thing one card + one sample search, written
in lookup.md; simulate soft things when a card says so; one clear sun patch; re-search for the 3 worst faults).
Bare: D02_A, D02_A2, D02_A3. Procedure: D02_P1, D02_P2, D02_P3. Blind scores 1-10 by one Sonnet judge on all six at
once (D02_blind3/, key D02_blind3_key.txt):
| run | score | note |
|---|---|---|
| P1 | 7 (1st) | warm glow, believable lamp, full shelf; cushion a flat disc (4 of 6 renders: the 5th run was refused by the permission check) |
| A  | 7 (2nd) | moody, cinematic, but very dark, side view mostly black |
| P3 | 6 | coherent room, sun patch; flat walls |
| P2 | 6 | card tool broke during the run (GPT was rewriting the corpus); lumpy throw, floating books |
| A3 | 5 | cold window, floating slab, stiff throw |
| A2 | 4 | blown window, striped floor, toy-like |
- Mean: procedure 6.3, bare 5.3. Procedure runs are steadier (6-7) than bare (4-7); the best bare run ties the best.
- What the procedure made happen: real cushion/throw simulations, a planned sun patch (window_sun_patch card),
  backlit curtains. Samples were still mostly listed and not opened.
- Problems of the test: one judge; P2 ran without cards; parallel runs locked look_up's index.db ("database is
  locked"). Procedure runs cost more: 10-19 min and 100-125k tokens vs about 3 min and 90k for bare.
- Reading: a small, steady gain (about 1 point of 10) with the procedure; not yet a clear win. Rugs, plants, walls,
  window views are still weak in every run.

## Cards from good sample scenes for the gaps (2026-12-07)
The tests showed the same failures with and without GPT's cards: plants, rug patterns, walls, window views.
Builders do not open long sample code, so the method was taken out of look-checked sample scenes, rewritten,
rendered and looked at, and written as short cards: scripts/knowledge/sample_cards/ (houseplant, ornamental_rug,
aged_plaster_wall, window_view; each with its test script and render). `scripts/knowledge/kq.py` (the shell
access used by the test builders; runs/knowledge_pilot/kit/kq.py forwards to it) searches GPT's corpus and these
cards together; IDs "sample:NAME". GPT's folder is not touched.
Findings while testing (in the cards): a generated bpy image renders grey unless saved; Boolean apply can leave
an empty material slot 0 (wall rendered grey); numpy float64 into foreach_set fails.
look_up.py: one indexer at a time (lock file; others search what is indexed), so parallel builders no longer hit
"database is locked".
Not yet checked: whether builders use these cards and whether the room-corner test improves.

## Parts + automatic check: clear gain (2026-12-07)
Procedure v2 (runs/knowledge_pilot/kit/PROCEDURE2.md): frame-rules card first; tested parts
(src/vrecon/scene/parts.py: houseplant, rug, aged_wall_material, window_view) called instead of written; a card
search per other main thing; after each render `src/vrecon/scene/frame_check.py` (floating by surface contact,
flat-colour objects over 3% of the frame, burnt, dark, flat) and its faults fixed first. GPT's corpus frozen for
the test (runs/knowledge_pilot/snapshot_1207_0216; 7 entries pointing to unlisted pages dropped).
Runs D02_Q1-Q3 vs the three bare runs D02_A, A2, A3. Three blind Sonnet judges, each with its own shuffle
(D02_blind4_1..3, key D02_blind4_key.json). Picture: D02_bare_vs_parts.png (top bare, bottom parts).
| run | judges | mean |
|---|---|---|
| Q2 | 8, 7.5, 8 | 7.8 |
| Q1 | 7.5, 8, 7 | 7.5 |
| Q3 | 7, 7, 6 | 6.7 (builder stalled after its 3rd render pair; scored as saved) |
| A  | 6, 6, 5 | 5.7 |
| A2 | 4, 4, 4 | 4.0 |
| A3 | 3.5, 3, 5 | 3.8 |
- Every judge put all three parts runs above all three bare runs. Mean 7.3 vs 4.5 (procedure v1 was 6.3 vs 5.3).
- All parts were used in all runs; frame_check ended with 0 faults in Q1 and Q2 (it caught a floating lamp
  shade in both, fixed). Cost: 6-9 min, about 110k tokens per run (bare about 3 min, 90k).
- Left weak in every run: armchair (bevelled boxes), cushion, curtains glowing too orange, floor planks regular,
  picture blank or noisy, book spines plain. Next parts in that order.
- Caveats: one invented brief, Sonnet judges, n = 3. Not yet a film shot (the Phase 4 exit condition).

## 2026-12-07: 50% corpus (F32), controlled pair, parts and frame check given to BOTH
- Same brief (CLAUDE_MCP_TEST_BRIEF default reading corner), same parts (houseplant, rug, aged_wall_material,
  window_view), same frame_check, 4-render limit, 640x480. Only difference: R50_A had the frozen F32 corpus
  (runs/knowledge_pilot/snapshot_1207_50pct, via kq.py shell adapter, not MCP); R50_B had none.
- Cost: A about 12 min / 180k tokens / 4 renders (10 searches, 6 gets); B about 8.5 min / 140k tokens / 3 renders.
- Three blind Sonnet judges (R50_blind, key R50_blind_key.json): all three picked the BARE run.
  Totals bare vs knowledge: 39-36, 39-36, 39-33 (mean 39.0 vs 35.0 out of 50).
- Reasons given: bare had a clearer sun patch with bar shadows, fuller props (picture, mug, book), a side view
  that reads as a room; the knowledge run's side view was mostly empty wall and its sun patch weak.
  The knowledge run had better curtains and throw.
- Reading: with parts and check shared, the corpus gave no visible gain on this brief (one pair = signal only).
  The earlier 7.3 vs 4.5 came mostly from the parts and the check, not from the cards. Picture: R50_pair.png.

## 2026-12-07: knowledge ON DEMAND (look up only for visible faults after a first build), 2 vs 2
- Kit: runs/knowledge_pilot/kit/BRIEF_R50.md (both) + kit/KNOWLEDGE_ON_DEMAND.md (knowledge runs only): build first
  without lookups, then search by visible symptom, card values only as a start, max ~8 calls.
- Runs: bare R50_B (earlier), R50_B2; knowledge R50_C1 (3 calls, 8 min), R50_C2 (6 calls, 10 min). B2 6 min.
- Three blind Sonnet judges ranked all four (R50_blind2, key R50_blind2_key.json). Totals out of 50:
  R50_B 40/37/39 (mean 38.7), R50_B2 32/40/38 (36.7), R50_C1 38/37/34 (36.3), R50_C2 35/31/35 (33.7).
  Bare mean 37.7 vs knowledge 35.0. A bare run was ranked first by every judge.
- What the lookups changed: sun strength up (both C runs; bare runs did the same without cards), a sun-ray clear-path
  check (C2), a cool window fill. No card covered armchair, composition, props or a lived-in look.
- Conclusion: with the order fixed, the F32 corpus still gives no visible gain on this brief. Not a usage problem only:
  the deciding things (composition, props, mood) are not in the cards. Picture: runs/knowledge_pilot/R50_four.png.

## 2026-12-08: three tasks chosen where cards should help (knowledge on demand vs bare, blind, 3 Sonnet judges)
Kit: runs/knowledge_pilot/kit/BRIEF_T.md + TASK_{still,machine,film}.md (+ KNOWLEDGE_ON_DEMAND.md for K runs); blind.py.
- Film set F062 (dev clip, no people; judges saw the film frame). K1,K2 vs B1,B2. Totals out of 50:
  K1 35/26/25, K2 39/31/30, B1 34/34/26, B2 19/21/20. Mean K 31.0 vs B 25.7. Best run: K2 for 2 of 3 judges.
  K2 used no card (search gave window-light cards, unfit for a studio room); K1 used room_exposure_vs_fill.
- Desk machines: K1,K2 vs B1 (B2 stopped by the usage limit after its preview; excluded). K 24.5/26.3/31.5 vs B1 37/29/35.5.
  Bare better: B1 had the best hard-surface forms. Cards used were lighting only (no fan/radio/phone card fit).
- Still life: K1 vs B3 (B1 lost renders to a relative-path bug; K2 and B2 stopped by the usage limit). K 38/31/33 vs B 29/22/28.
  Knowledge better: tablecloth_drape gave a real cloth simulation (judges: folds, light shaft); bare cloth was a smooth sheet.
- Reading: the corpus helps where a card matches an object that needs a specific technique (cloth simulation), and
  where a room exposure card fits; it does not help on objects with no card (machines) or on generic rooms.
  Small samples (1-2 runs per side); a development signal, not a verdict.
