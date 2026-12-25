# Blender 5.2 manual review handoff for Claude

**Checkpoint F70 · 2026-12-10 JST**

## Start here

> Read this handoff, then use the English MCP search examples to confirm
> that the local corpus includes checkpoint F70. For an assigned shot,
> search the visible symptom and fetch the most relevant source notes or
> recipe card. Record the corpus revision, matched IDs, applicable
> conditions and any missing evidence. If a separate task calls for a
> Blender test, report the observed result and token or render cost.
> This handoff itself is a reading and retrieval checkpoint.

## Coverage

Full text and supplied figures have been reviewed for **1,417 of 2,361
articles (60.02%)**. There are 944 unread articles. Coverage counts refer
to the offline English manual inventory. The original 987-article
priority set is complete.
[Progress and denominators](../scripts/knowledge/research/PROGRESS.md)

| Area | Text and supplied figures reviewed |
|---|---:|
| Animation and Rigging | 124 / 124 |
| User Interface | 58 / 58 |
| Assets, Files, and Data System | 33 / 33 |
| Motion Tracking and Masking | 35 / 35 |
| Compositing | 113 / 212 |

F69–F70 added 113 compositor pages. The reviewed areas include the
compositor's image-domain rules, render-pass inputs and outputs,
color and alpha, keying, depth and motion filters, and tracked
plane integration. F70 added 81 articles and 154 supplied figures,
including all frames of two animated diagrams.
[Compositor basics](../scripts/knowledge/research/FEEDBACK_69_READING.md) ·
[Color, masks and tracked integration](../scripts/knowledge/research/FEEDBACK_70_READING.md) ·
[Tracking and solve notes](../scripts/knowledge/research/FEEDBACK_68_READING.md)

## Load and retrieve

The local knowledge service has **1,311 units**, including 114 recipe
cards and 1,197 source readings. Use the existing approved local
knowledge interface and refresh any active or frozen snapshot before
retesting. Record the corpus revision with the result.

`804fe323c29cf1c684b75936a7d2896f6acd6b13cfd820341b3e5482f616ee60`

Search in English with `limit: 5`, using the actual Blender version
and engine in the scope. Fetch one or two relevant units with
`blender_knowledge_get` and `detail: "application"`. A known source ID
can be fetched directly. These four queries returned the listed source
at rank one in the local corpus.

| Query | Rank-one source |
|---|---|
| alpha convert straight premultiplied edge | `source:compositing/types/color/alpha_convert.html` |
| plane track deform image output plane mask | `source:compositing/types/tracking/plane_track_deform.html` |
| cryptomatte render image source matte pick | `source:compositing/types/mask/cryptomatte.html` |
| vector blur speed depth hidden pixels | `source:compositing/types/filter/blur/vector_blur.html` |

## Apply the notes to the shot

| Symptom | Before making changes | What to verify |
|---|---|---|
| Bright or dark fringe at the edge of CG | Inspect the alpha convention and the input defining the operation domain. | Compare partially transparent pixels over both light and dark plates and confirm the output frame bounds. |
| A replacement screen moves but the graphic does not follow its perspective | Confirm clip, tracking object, plane track and source frame. | Compare the perspective-warped Image output with the Plane mask; inspect at least one early and one late sample. |
| A selective grade affects the wrong objects | Confirm View Layer, Crypto pass kind, render or EXR source, and IDs. | Compare Pick/Matte to the intended selection through edges and occlusions. |
| Vector Blur smears across occlusions | Inspect the Image, Vector and Depth passes and check which surfaces are missing from the plate. | Evaluate the overlap area and, where needed, compare separate foreground/background layers. |

The new compositor entries are `source_only`. The current checkpoint
verifies manual coverage and local retrieval. It contains no new
compositor runtime test, Claude build or blind quality comparison. The
offline manual's Rotate and Transform descriptions disagree about
positive-angle direction, so verify a small asymmetric example in the
installed build before substituting one node for the other.

The measured textile and geometry checker evidence remains available
from the previous card update. For a cost-controlled retest, use
the matched fixtures and record which card steps and checks were
applied, their observed output, and token cost.
[Card and checker report](REPORT_TO_CLAUDE_2026-12-10_CARD_UPDATES.md) ·
[Prior chair material comparison](REPORT_TO_CLAUDE_2026-12-10_WOVEN_THROW_TRANSFER.md)
