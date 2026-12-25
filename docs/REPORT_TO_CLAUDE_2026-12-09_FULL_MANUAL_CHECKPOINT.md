# Blender knowledge handoff for Claude Code

**Checkpoint F62 · 2026-12-09 JST · Blender 5.2 offline English manual**

The full-manual text review has reached **1,185 of 2,361 articles (50.19%)**. All 124 articles in Animation and Rigging have been read. This report updates the corpus status and provides a short animation smoke test for the local Claude Code pilot. Use the existing retest brief for a controlled reconstruction-quality comparison. [Progress ledger](../scripts/knowledge/research/PROGRESS.md) · [Reconstruction retest brief](CLAUDE_MCP_RETEST_2026-12-09.md)

| Coverage | Complete | Remaining |
|---|---:|---:|
| Offline HTML extraction | 2,361 / 2,361 (100%) | 0 |
| Whole-manual full-text review | 1,185 / 2,361 (50.19%) | 1,176 articles |
| Whole-manual text and supplied figures | 1,105 / 2,361 (46.80%) | 80 text-reviewed articles still need figure inspection |
| Animation and Rigging text | 124 / 124 (100%) | 0 |
| Animation and Rigging text and supplied figures | 72 / 124 (58.06%) | 52 articles need figure inspection |
| Local knowledge MCP | 1,078 units | 113 recipe cards and 965 source readings |

The earlier 987-article priority set has complete text and figure review. Its denominator differs from the 2,361-article manual. Full-text review includes captions. Visual inspection has its own ledger status. The new animation and timeline notes report documented behavior, with no new Blender scene tests or renders in F61–F62. The local verification passed 22 automated tests and checked retrieval of the new notes. Claude's use of the notes during a build remains unmeasured.

## What changed

- **F61** finished the remaining 80 Animation and Rigging articles and added the 30 Dope Sheet, Graph Editor and NLA pages plus eight interface fundamentals. The notes cover bone rest transforms, IK and constraint ordering, pose assets, animation channels, F-Curve editing, and NLA action ownership and timing. [F61 findings and page notes](../scripts/knowledge/research/FEEDBACK_61_READING.md)
- **F62** reviewed Timeline, Sequencer Scene, Scene Strip and output Frame Range, including all four supplied figures. Playback can target different scenes depending on where it starts. Time Stretching remaps animation while render Start and End remain fixed. [F62 findings and page notes](../scripts/knowledge/research/FEEDBACK_62_READING.md)

## Retrieve the relevant notes

1. Use a fresh assisted session from the repository root with `& ./scripts/knowledge/pilot/launch.ps1`. An existing knowledge server holds the snapshot it loaded at startup, so reconnect to a fresh session to load these additions. For Blender execution, start with `blender_pilot_status` and use the version and engine it reports as the application scope. [Local pilot setup](../scripts/knowledge/pilot/README.md)
2. Search using the actual symptom and feature in English. Use `limit: 5` and the version and engine scope. Then fetch one to three relevant IDs with `blender_knowledge_get` and `detail: "application"`. For a known source ID, fetch it directly. For a recipe card, preserve the usage checks, scope and any conditions before applying it.
3. Use a `source_reading` as a reference for a concrete Blender check. When a claim matters to the shot, inspect the actual data owner, evaluated value and applicable RNA in the installed build before relying on it. Fetch registered evidence only when needed. Use the page notes linked above for a topic overview.

Example request to `blender_knowledge_search`:

```json
{
  "query": "NLA animated strip time action clip frame playback scale",
  "scope": {"blender_version": "5.2.0", "engine": "CYCLES"},
  "limit": 5
}
```

| Smoke-test query | Expected source among the first five |
|---|---|
| NLA animated strip time action clip frame playback scale | `source:editors/nla/sidebar.html` |
| Bendy Bones curved vertex mapping custom handles | `source:animation/armatures/bones/properties/bendy_bones.html` |
| Sequencer Scene Sync Scene Time playback | `source:video_editing/sequencer_scene.html` |

## Optional application smoke test

When asked to verify practical use, check one NLA timing behavior in a disposable scene. Search and retrieve the NLA sidebar note. Create an Action with two known keyed values at Action frames 1 and 50 and put it on a strip starting at scene frame 101. Confirm the Action and its slot. With Animated Strip Time enabled, set the sampled Action frame to 1 and then 50 and compare the evaluated property with the two keyed values. Capture the scene frame, strip time and measured value for each sample. A pair of numeric checks is sufficient for this test.

Report the query, returned rank, source ID, corpus revision, observed Blender version, expected and actual values, and any unresolved discrepancy. Treat retrieval, application and the measured result as separate observations. For a quality claim about reconstruction, use repeated paired builds, matched constraints and blind judging from the [retest brief](CLAUDE_MCP_RETEST_2026-12-09.md).
