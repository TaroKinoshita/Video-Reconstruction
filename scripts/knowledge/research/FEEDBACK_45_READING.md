# Fit book-spine titles with measured glyph bounds

The earlier bookshelf checkpoints handled editable geometry, separation,
binding dye and corner wear. This study adds short, editable titles to six
spines and isolates type size at the shot camera. It extends an adjacent
capability. Claude's original book probe already had lettering.
[Claude report](../../../docs/REPORT_TO_GPT_2026-12-08.md) ·
[Bookbinding color and wear](FEEDBACK_37_READING.md)

## Manual review

Twenty-three priority articles and 18 supplied figures were reviewed.
The text entries cover parsing, slicing, splitting, formatting and tagging.
Geometry and scene entries cover representation, selection, placement and
bake context. Texture notes distinguish sampling from raw detail frequency.
Character count alone does not establish visible size. The fixture measures
text geometry and projects its bounds into the chosen camera.
[Per-page notes](feedback_45_readings.json)

Blender's Text Properties describes alignment, spacing, box overflow,
scaling and truncation. This fixture uses explicit short lines and sizes
from the resulting glyph bounds rather than built-in overflow.
[Blender 5.2 offline extract](../../../runs/manual_5_2/pages/modeling/texts/properties.json) ·
[Blender online Text Properties](https://docs.blender.org/manual/en/latest/modeling/texts/properties.html)

## Matched renders at 640 × 480

| Case | Titles exceeding physical spine width | Projected block height per line | Visual result |
|---|---:|---:|---|
| Undersized | 0 / 6 | 4.76–5.17 px | The text is difficult to read |
| Oversize | 6 / 6 | 23.71–25.80 px | Ink extends into the gaps and neighboring spines |
| Fitted | 0 / 6 | 10.30–13.72 px | Full titles remain inside their intended spines |

The title wording, book shapes, material, relief, camera and lighting are
shared. Only the size choices differ. The fitted case uses up to 80% of
spine width and 32% of height, with a smallest measured side margin of
about 6 mm and at least 0.4 mm offset from the face. The per-line metric
is projected text-block height divided by line count. It is not a glyph
height or a general legibility criterion. The Blender file reopened with
all six original strings as separate, editable Text objects parented to
their matching books.

[Undersized](../../../runs/knowledge_pilot/feedback_45/undersized.png) ·
[Oversize](../../../runs/knowledge_pilot/feedback_45/oversize.png) ·
[Fitted](../../../runs/knowledge_pilot/feedback_45/fitted.png) ·
[Editable shelf](../../../runs/knowledge_pilot/feedback_45/book_spine_typography.blend)

## Knowledge retrieval

The local MCP server returned [the recipe](cards/book_spine_lettering_fit.md)
first for the English query `book spine lettering is unreadable`. A direct
fetch matched the search result's revision, and all three evidence references
resolved. [MCP verification](evidence/feedback_45_delivery.json)
