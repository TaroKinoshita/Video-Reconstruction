# Blender 5.2 manual close reading, batch 74

Reviewed on 2026-12-13 JST. The remaining 32 articles complete the 62-article Video Editing chapter. Evidence includes 18 raster figures and the strip schematic inspected from its SVG geometry and labels. See the [article findings](feedback_74_readings.json) and [figure manifest](evidence/feedback_74_figures_5_2_0.json).

## Import plates and preserve timing

- Check source FPS, scene FPS and Adjust Playback Rate as separate decisions. Movie strips can import independently timed audio and video streams. Images imported as a forced sequence allow mixed file names and types. Use the numbered sequence workflow if gaps need to keep their frame slots.
- Check fit, crop, transform filtering, source color space and alpha interpretation before comparing a plate to a reconstruction. The Strip Properties article documents how Auto switches among Nearest, Cubic Mitchell, Box and Bilinear and how soft offsets and hold offsets interact.
- Keep externally referenced movies with the project. The directory diagram illustrates separate locations for footage, sound, source project files, renders and documentation.

## Select the processing space

- The Compositor Strip article explicitly places its effect after strip transforms in screen space. A Compositor Modifier runs before transforms in the strip's local image space. A custom compositor transition requires a Color first group output and a Float input for its fader.
- The Alpha Over example and the instructions for both alpha effects show why source selection order and opacity ownership matter. Use the source's actual alpha mode when checking a fringe.
- Check the exact overlap before building a transition. Cross describes extending end and start frames across a gap, which can cause a pause. Wipe requires the intersection and changes duration by changing source bounds. Sound Crossfade writes volume animation onto two audio strips.

## Organize and compare shots

- The Multicam example shows separate previews per source channel and a selector output. Sync the tracks before cutting and keep the selector above the inputs.
- The Storyboarding template gives shot scenes their own camera and drawings while the Edit scene holds the master timeline. Sync Scene connects shot selection to the corresponding scene. This documents the workflow for referencing existing shot scenes.

Evidence comes from the manual and its supplied examples.
