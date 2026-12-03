You have only the film frames. You make everything: the camera, its movement and lens (`h.cams[0]`: it starts still, 1.5 m high,
looking along +y with a 35 mm lens; call `h.cams[0].animation_data_clear()` first, then set or key it), the surroundings, and the
people with their movement over the frames. Set `h.pivot = (x, y, z)` to the main person's middle: the turned view orbits about it.
