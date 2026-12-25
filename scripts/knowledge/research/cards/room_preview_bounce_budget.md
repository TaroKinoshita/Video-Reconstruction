# Reduce room-preview samples before changing diffuse bounce depth

- Render a reference at settings suitable for judging the shot. Lock camera, resolution, exposure, seed, denoising and the light settings.
- Test a lower Cycles sample cap with the same bounce limits. Compare a distant wall, local practical pool, floor patch and underlit prop before compensating with scene lights.
- If a speed target still requires reducing diffuse bounces, compare that change at the same sample cap. Diffuse depth changes which indirect paths contribute. Total, glossy, transmission and transparent limits are separate controls.
- In this room, 32 to 8 samples at four diffuse bounces reduced one CPU render from about 12.7 s to 4.6 s. Whole-frame RGB absolute mean difference was about 0.9 levels on an 8-bit scale. At 8 samples, one and zero diffuse bounces gave differences of 2.7 and 9.5 respectively.
- Use a higher-sample comparison before judging fine detail, specular noise or animation. Check the actual speed and appearance in your scene; a static, denoised preview is a limited reference.
- Scope. Blender 5.2.0 LTS, Cycles CPU, 640 × 480 still, AgX, adaptive sampling and denoising enabled. Timings are single observations and include image output.
- See `../FEEDBACK_15_READING.md` for the four matched cases.
