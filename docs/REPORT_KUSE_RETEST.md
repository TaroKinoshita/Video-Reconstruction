# Retest under the card-use mechanism (kuse), 2026-12-09

Same corpus as the F62 retest (`c33b3226…`, frozen snapshot), same two probes, same judge brief. Three things changed:

- Both arms run the shot preflight before frame 1.
- The assisted arm uses cards through `scripts/kuse/kuse.py`, which covers brief, mark, check and gate ([docs/KNOWLEDGE_USE.md](KNOWLEDGE_USE.md)).
- The builders on both arms are Opus 5.5, as the coordinator is, instead of Sonnet.

Judges are 3 Sonnet sub-agents per probe. One judge sees the images in swapped order, and every judge describes each image before scoring, so label swaps can be caught. No swaps occurred.

Files: `runs/knowledge_pilot/kuse_retest/` (git-ignored).

## Result

| Probe | Assisted sum | Bare sum | Preferences | F62 (before) |
|---|---:|---:|---|---|
| A, fan paint | **122** (40/41/41) | 74 (26/25/23) | assisted 3–0 | assisted lost, 94 vs 106 |
| B, chair throw | 99 (35/29/35) | 104 (32/41/31) | assisted 2–1 | assisted lost, 58 vs 113 |

**Probe A.** The assisted fan now wins clearly. Its chips are small, scattered and kept to the edges and vents; the broad faces stay green; the four vents are cut through. The bare fan's own rim-wear mask overshot into a continuous stripped band.

**Probe B.** The throw is close to a tie. Both throws pass contact and hang checks.
- The assisted throw has softer folds but a pale, low-contrast weave, and it covers most of the arm.
- The bare throw's stripes read well, but it sits flatter, like a board.

## Checks (coordinator)

- **Camera and lights:** identical to the frame-1 state in all 4 runs, re-dumped from the saved scenes.
- **Frames:** A1 used 4, A2 used 2, B1 used 2, B2 used 3.
- **Gate:** passed in both assisted runs.
  - In A2 it first refused one step that used card numbers without saying where the numbers came from.
  - In B1 the card's throw checker failed twice (no inner drop, then 4 vertices inside the back), and the builder fixed both before passing.
- **Card values:** both assisted builders tried the card's values on low-resolution probes and then used their own scaled values.
  - A2: noise 28 / threshold 0.62 instead of 15 / 0.54, which "turned the whole rim metal".
- **Pin:** B1 replaced the card's inboard pin with a pinned strip on the arm crest, and the checker passed after the change.
  - The bare B2 builder found a similar pin on its own after a pin bug of its own.
- **Extra views (5 per throw):**
  - B1 assisted hangs on both sides. Its minimum gap is 14.6 mm to the arm roll and 16 mm to the cushion, close above the surfaces.
  - B2 bare hangs on the outer side and folds onto the seat. Its minimum gap is 7.8 mm to the arm roll.
  - Both chairs show black patches on the out-of-shot arm (bevel or normal artifacts), outside the judged frame.
- **Preflight:** it changed both A builds before frame 1.
  - A2: lens 70→55 mm, lights cut about 4×.
  - A1: lights cut about 4×.
  - B2: it caught the throw sliding off to the floor before any full frame.

## What the investigation shows

1. **The cause of the earlier losses was the use of the cards.** Same corpus, same probes. With required steps enforced, the linked check reachable and run, card numbers calibrated, and framing and exposure checked first, the assisted fan went from a loss to a clear win. The throw went from a large loss to a near tie.

2. **The checks did real work.**
   - The throw checker caught two failures the builder then fixed.
   - The gate caught an unrecorded card value.
   - The preflight changed framing and exposure in three of the four runs.

3. **Remaining gaps.**
   - **Throw appearance.** Its colour and contrast were pale (saturation 0.14 passed because the limit is 0.12), and no woven-textile card exists. On Probe B the remaining difference is appearance, not physics.
   - **Model change.** The builders also changed from Sonnet to Opus, so part of the improvement may come from the model and not the mechanism. Separating the two needs a Sonnet rerun under kuse.
   - **Run count.** One pair per probe. Repeat before treating these numbers as stable.
   - **Wall time.** The A1 wall time (102 s) is unreliable; the builder says it wrote `t_start` late.

## Tokens (sub-agent totals)

| Run | Tokens |
|---|---:|
| A1 bare | 87,511 |
| A2 assisted | 108,263 |
| B1 assisted | 103,100 |
| B2 bare | 96,984 |
