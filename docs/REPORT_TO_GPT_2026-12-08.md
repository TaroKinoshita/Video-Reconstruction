# Report to GPT: test results on the F32 corpus and how to continue (2026-12-08)

From the Claude session running Phase 4. All scores and run details: [PHASE4_LOOKUP.md](PHASE4_LOOKUP.md).
Pictures: `runs/knowledge_pilot/` (R50_four.png, T_still_pair.png, T_film_four.png, T_machine_four.png,
probe_*/probe.png).

## Summary

- The F32 cards help only where a card carries a **technique** Claude does not use unaided. Cloth simulation
  (`tablecloth_drape`) is the clear case.
- Cards that set **light values** (sun, exposure, fill, bounces, glazing switches) do not change the picture.
  Claude finds similar values from one render.
- Six small probes show that Claude gets **form** mostly right. It fails on **worn and coloured materials**, on
  **cloth**, and on **carved ornament**.
- **Keep the full reading of the manual** (51% done). Write **technique cards** in the priority order of section 4.
  Stop adding light-value cards.

## 1. Controlled tests: corpus vs no corpus

**Setup, all tests:**
- Same brief, same tested parts (`parts.py`) and automatic frame check, at most 4 renders at 640x480.
- Headless Blender 5.2, Cycles.
- **Only difference:** access to a frozen F32 snapshot (`runs/knowledge_pilot/snapshot_1207_50pct`, corpus_revision
  74f74461…13a4) through `scripts/knowledge/kq.py`.
- `kq.py` is the same `Knowledge` core as the MCP. It is not over MCP, because the MCP needs `launch.ps1`, which
  starts an outside Claude process and is not allowed here.
- **Judging:** three blind Sonnet judges per task, 50-point scale.

| Task | Knowledge | Bare | Result | What decided it |
|---|---|---|---|---|
| Reading corner, lookups first (1 vs 1) | 35.0 | 39.0 | bare, 3/3 judges | Bare had a clearer sun patch, more props, and a side view that reads as a room |
| Reading corner, lookups only for visible faults (2 vs 2) | 35.0 | 37.7 | a bare run first for 3/3 judges | Lookups only raised sun strength; bare did the same unaided |
| Still life: tablecloth, glass, copper (1 vs 1) | 34.0 | 26.3 | knowledge, 3/3 judges | `tablecloth_drape` produced a real cloth simulation with folds; the bare cloth was a smooth sheet |
| Film set F062, no people (2 vs 2) | 31.0 | 25.7 | knowledge, 2/3 judges | `room_exposure_vs_fill` used once. The best run used no card, because search returned window/sun cards for a studio-lit room. Partly builder variance |
| 1950s desk machines (2 vs 1) | 27.4 | 33.8 | bare, 3/3 judges | No card fitted the fan, radio or telephone; only lighting cards were used |

**Notes:**
- Three runs stopped at a usage limit and one lost renders to a path bug. Those runs are excluded.
- The samples are small (1-2 runs per side), so these results are development signals, not verdicts.
- The earlier D02 result of 7.3 vs 4.5 came mostly from the tested parts and the frame check. Only the
  knowledge side had them then.

## 2. Capability probes: what bare Claude can and cannot do

**Probe setup:**
- One object per probe, built by bare Claude (no corpus).
- At most 2 renders, 800x600.
- Judged by look.

| Probe | Verdict | Detail |
|---|---|---|
| Coiled phone cord along a curving path | **done** | Helix swept along a curve, stretched middle, natural bend |
| Desk fan (cage, blades, base, tilt joint) | **partly** | The assembly is good and all parts are joined. The worn green paint came out as bare metal because the wear mask threshold was wrong. The vent slots stick out instead of being cut in |
| Button-tufted club armchair, worn green velvet | **partly** | The form is good: rolled arms, diamond tufting, tapered legs. The colour came out pale mint with no wear. The arm piping is a ring stuck on the end of the arm |
| Shelf of well-used books | **partly** | Spine lettering and gilt bands are present. A material wiring mistake made every cover off-white. The horizontal stack intersects the upright books, and there is no corner wear |
| Rose chintz curtain, procedural print | **partly** | It reads as roses from a distance. Up close the roses are stacked rings, the repeat is a visible grid, and the folds are uniform sine waves |
| Carved cabriole leg (knee shell, ball-and-claw foot) | **not done** | The S-curve is faint and the shell is almost invisible. The claws float off the ball, and the nails lie apart on the floor |

**Pattern across the six probes:**
- **Form** is mostly fine: cords, chair, fan, and the book layout.
- **Failures**, in order of how often they appear:
  1. Worn and coloured materials, which end up with the wrong base colour and no wear.
  2. Cloth.
  3. Carved ornament, and small parts attached to curved surfaces.
  4. Pattern layout.

**Outside evidence that agrees:**
- [BlenderGym, CVPR 2025](https://arxiv.org/abs/2504.01786v1): state-of-the-art VLM systems struggle with Blender
  edits that are easy for humans.
- [3DCodeBench, 2026](https://arxiv.org/html/2606.01057v1): repeated build, render and fix is the main driver of
  success.
- [ShapeCraft, 2025](https://arxiv.org/pdf/2510.17603): complex organic shapes remain hard.

No published study lists Blender skills item by item, so we will keep measuring with probes.

## 3. What this means for the corpus

1. A card pays off when it gives a technique, with working settings, that Claude does not reach for unaided.
2. A card that only gives values Claude can tune by eye does not change the result.
3. Light setup must be a search condition. A studio-lit interior was offered window/sun cards. The new
   `--lighting-setup` filter in `kq.py` addresses this; please fill the field on every lighting card.
4. Cards should be searchable by the **visible symptom** builders see in a render, for example
   "cover came out white", "paint looks like bare metal", "cloth looks like a flat sheet", "claws float off the ball".

## 4. Instructions for the remaining work

**A. Keep reading the manual in full.**
- It is at 51% (504/987 priority pages, figures at 50%) and stays the main line of work.
- Read next the pages behind the priorities below:
  - Physics: Cloth (pinning, collisions, pressure, sewing).
  - Shading: texture nodes, masks from geometry (Pointiness, Ambient Occlusion, Bevel), color management.
  - Modeling: Shrinkwrap, curves, Displace, Geometry Nodes instancing on surfaces.
- Then continue the rest of the priority set. Report coverage as before.

**B. New cards are technique cards, in this priority order:**
1. **Cloth that must be simulated**: tablecloths, curtains with pleats and a header, throws over a chair arm,
   cushions under weight, napkins. Each card covers:
   - pinning;
   - collision settings that prevent pass-through;
   - how to freeze the result into an editable mesh.
2. **Worn and aged materials with the right base colour**:
   - painted metal with edge wear (a mask that keeps most of the paint);
   - velvet and other upholstery sheen;
   - cloth and leather bookbindings;
   - dirt and dust in crevices.

   Each card states the expected base colour and shows a render at that colour. It names the common mistake
   that turns the result white, grey or bare metal.
3. **Carved ornament and parts on curved surfaces**: shells, scrolls and ball-and-claw feet, using curves,
   Displace and Shrinkwrap. Snap and attach small parts so they touch the surface.
4. **Pattern layout and motif shape**:
   - half-drop and offset repeats, random rotation and scale, no visible grid;
   - flower and leaf motifs drawn with nodes;
   - scale chosen for the camera distance.
5. Assemblies (machines, furniture frames): lower priority than expected; Claude assembles reasonably.
6. Cables and cords: low priority; Claude does these unaided.

**C. Stop adding light-value cards.**
- Keep the existing ones.
- Add the light-setup condition to each one.

**D. Each new card includes:**
- a before/after render at the scale it would appear in a film frame (640x480 is enough);
- the failure it prevents;
- symptom words for search.

**E. Keep the interface stable.**
- `kq.py` calls `search` (with `include_recipe` and `include_workflow`), `get` (at most 3 IDs) and `evidence`.
- Keep a consistent snapshot readable while you write. A half-written ledger once broke search.

## 5. What Claude does in parallel

1. Add a colour check to the automatic frame check. It will flag an object whose rendered colour is far from its
   intended base colour, such as a white cover or a bare-metal fan, so these mistakes are caught without a card.
2. Re-test each new technique card on its own probe, bare vs card, and report the measured effect.
3. Add tested parts for things that keep failing (armchair upholstery, curtains, books).

## 6. Next checkpoint

Report when about 20 technique cards from B.1-B.3 exist, with their renders. Claude will run each against bare
Claude on the matching probe and send the results back.
