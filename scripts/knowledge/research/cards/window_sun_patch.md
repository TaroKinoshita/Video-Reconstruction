# Place a window sun patch and preserve dark areas

- Start with a modeled room and an open path through the window. Keep the floor, mullions and important furnishings editable.
- Pick where sunlight should land in the camera. Use a point in the aperture and the intended floor or furniture target to define the incoming direction.
- For a Sun light, orient local -Z along that direction. In Python use `direction.to_track_quat('-Z', 'Y')`. Inspect the result with a test render.
- To estimate a floor hit, solve for where the straight ray reaches the floor. Check the corners of the aperture and actual frame depth, then render.
- The fixture used directions proportional to (0.57, -1, -0.60) and (0.10, -1, -0.60). The second shifted the floor patch toward screen left.
- Check the ray path outside first. An early tall facade intercepted the window light. Test exterior geometry together with the intended sun path.
- Give a practical lamp its own local pool. The fixture used an emissive shade and a separate warm point light with fixed strength across all variants.
- Set broad fill from the intended shadow floor. Compare one bright floor sample and one unlit floor sample with exposure locked.
- At 42 W fill the test patch was visibly distinct. At 270 W the dark wall rose from about 50 to 124 on an 8-bit RGB mean and the floor contrast narrowed.
- If furnishings disappear in the dark, raise fill in small steps and recheck patch contrast. Verify practical lamp contribution separately.
- Scope. Blender 5.2.0 LTS and Cycles CPU. Wattage, direction, dimensions and exposure are fixture choices. Glazing and a convincing daylight exterior need their own checks.
- See `../FEEDBACK_04_READING.md` for render evidence and the exact sample regions.
