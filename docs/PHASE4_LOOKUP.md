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
1. Quality check of the samples: a function from a poor scene is still found. Plan: rank by the item's preview
   (judged by look), keep only scenes that pass, and show the preview with each hit.
2. Take scene 4722 out of the library before any test (near-copy of a test subject).
3. Judge clips stay unseen: the look-up uses object words only, never their frames.
