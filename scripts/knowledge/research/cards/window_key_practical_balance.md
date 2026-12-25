# Balance window shadow softness and the practical lamp

- Start from a fixed-camera render with an unobstructed path through the window. Keep the Sun rotation, strength, fill and view transform fixed for the softness test.
- Match the reference's shadow edge. Adjust the Sun angular diameter with `SunLight.angle` in radians. A larger diameter spreads the transition where the rays pass the aperture and mullions.
- Compare the floor just inside and outside the same patch edge. If the floor pattern turns into a broad wash, reduce the angle and render again. Keep the window and curtain silhouettes in view.
- Switch the separate point light off and on with the shade material fixed. Compare the bright shade, the nearby wall and a distant wall in the same framing.
- If the shade reads as lit but the wall or table reads too dark, diagnose the practical light's contribution before lifting global exposure or fill.
- In this room, 0.8° retained sharper mullion shadows than 9°. At matched angle, the lamp-wall mean moved from about 55 to 146 on an 8-bit RGB scale when the 32 W Point was enabled. The emissive shade stayed near 177.
- Scope. Blender 5.2.0 LTS, Cycles CPU, open curtains, unglazed aperture and fixed AgX. Match angles and power to the reference and the actual scene scale. The broad Sun setting is a deliberately exaggerated comparison.
- See `../FEEDBACK_11_READING.md` for controls, measurement regions and saved-scene evidence.
