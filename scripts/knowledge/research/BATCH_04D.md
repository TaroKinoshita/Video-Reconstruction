# Batch 04D — material patterns and coordinate policy

Completed 2026-12-06. Four new entire articles, three complete revisits, all
18 unique supplied raster figures. See `PATTERN_READING.md` for source details,
pitfalls, visual checks, limits and a clearly unimplemented builder proposal.

One linear emission atlas checked 18 cases; three material views checked Point/
Texture scale behavior and joint-height polarity. Four final render invocations,
four display PNGs, no excluded render trials. One missing-Location setup error
was corrected before any rendering. Original Blender scene/data restored.

Key findings: Point/Texture invert coordinate-transform effects; Brick Factor
marks mortar; Linear Gradient clamped out-of-range X in the tested runtime;
typed Mix socket labels are ambiguous without type/enabled checks. Ramp Alpha
remains separate from color and does not create shader transparency by itself.

One short card and one local metadata record added. Evidence is optional backing,
not routine payload. No server, retrieval ranking or model-quality test was run.

Next: broader mesh extrusion/inset/solidify prerequisites for closed editable
surfaces; test only material conditions needed by concrete reconstruction failures.
