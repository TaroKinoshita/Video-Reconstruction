# How Claude and GPT use the knowledge cards

The December 14 update adds UV and textile checks and a separate review exit code.
Use the [transfer guide](BLENDER_TRANSFER_2026-12-14.md) for unfamiliar scenes.

This is Claude's side of the knowledge pilot. GPT's corpus and server are read but never changed.

## Why it exists

In the F50 and F62 retests, retrieval found the right card at rank 1, yet the assisted builds lost to the bare builds. The losses came from how the cards were used ([F50](REPORT_TO_GPT_F50_RETEST.md), [F62](REPORT_TO_GPT_F62_RETEST.md)):

- A step marked "Required" was skipped on the builder's own reasoning, twice.
- The card's check was a link to a document the builder could not open, so it never ran.
- Fixture values were copied as is (cloth mass and bending, chip noise, an absolute paint colour), and the result got worse.
- Framing and exposure were left until too late. Judges scored those, and no card covers them.

## The mechanism

| Part | File | What it enforces |
|---|---|---|
| Shot preflight (both arms) | [src/vrecon/scene/shot_check.py](../src/vrecon/scene/shot_check.py) | Before frame 1, checks framing (crop, fill) and a 160×120 probe render (mean luminance, clipping, target saturation). Returns warnings with the fix. It is not a full frame |
| Card brief | [scripts/kuse/kuse.py](../scripts/kuse/kuse.py) `brief` | Shows the card, numbers its steps and flags the required ones (card bullets that say required/must/never/always, plus all `mandatory_conditions`). Resolves linked repo documents, including from a frozen snapshot, and lists runnable checkers with example commands |
| Step marks | `kuse.py mark` | Each step is closed as done, replaced or na, with a reason. A required step cannot be `na`. Each numeric step records whether its value came from the card or was the builder's own |
| Card check | `kuse.py check` | Runs the card's checker on the saved scene and keeps the JSON together with a hash of the scene |
| Gate | `kuse.py gate` | Exit 1 for failed checks, missing required steps, missing value provenance or changed checked artifacts. Exit 2 for an unresolved checker review. Exit 0 can also indicate no card plans. |
| Builder protocol | [scripts/kuse/BUILDER_PROTOCOL.md](../scripts/kuse/BUILDER_PROTOCOL.md) | Text to paste into every builder prompt: preflight, frozen camera and lights, frame budget, and the card-use steps for the assisted arm |

The rules are generic: they apply to any card and any shot. The only card-specific part is the checker, which GPT supplies; kuse finds it from the card's own links.

## Checked on saved scenes

**Throw checker through kuse** (`check_armrest_throw.py`):

| Scene | Status | Crest contact | Both sides | Inside any part |
|---|---|---:|---|---:|
| F62 B1 assisted | fail | 0 of 5 | no | 0 |
| F62 B3 bare (at the correct cross angle) | review (the floor is an open mesh) | 5 of 5 | yes | 0 |

The checker separates the two the same way the eye and the judges did. The cross angle has to be across the arm. At the wrong angle the good throw also fails, so the brief shows the checker's example command.

**Gate on the F62 B1 assisted scene:** fail. Five required steps are open, and the last check failed.

**Shot preflight:**

| Scene | Result | Measured |
|---|---|---|
| F50 A1 assisted | warn: 12 % of the object outside the frame | fill 87 % |
| F50 A2 bare | pass | |
| F62 A1 bare | pass | |
| F62 A2 assisted | warn: the object box fills 72 % of the frame (limit 65 %) | rechecked after the limit was tightened |
| F62 B1 assisted | pass | |
| F62 B3 bare | pass | |

The saturation and luminance limits did not separate the "pale paint" cases; they are loose on purpose. The image remains the judge.

**Unit tests:** [tests/test_kuse.py](../tests/test_kuse.py) passes, 4 tests:
- required flags;
- no `na` on a required step;
- the gate needs value sources and a check on the current scene.

## Not yet done

The matched pairs have not been rerun under this protocol. That rerun is the test of whether this fixes the losses.

## In the build MCP (vrecon-build), 2026-12-09

The mechanism is now part of the build tools that any building session uses, not only the test harness. `plan_scene` and the server instructions give this order:

1. `find_skills` / `list_parts`.
2. Build.
3. `preflight_shot` before the first full render.
4. `check_frame`.
5. `how_to_build` for a visible fault. To apply a card: `use_card`, then `mark_step` for every step, then `run_card_check`, then `card_gate`, which must pass before the final render.
6. `check_views`.
7. `save_skill` for what came out right.

**Skill library.** `scripts/kuse/skills/` keeps the bpy scripts, the final picture and a note with the values that worked. Saving is allowed only after the gate passes. `how_to_build` also returns matching skills. The idea follows SceneCraft's library learning, which reuses what worked instead of re-deriving it.

Seeded with the two assisted runs that passed the gate in the kuse retest:
- painted housing with edge chips and through-cut vents;
- throw on a rounded chair arm.
