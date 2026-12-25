# Pattern pitch and cloth relief

Seven new shader utility articles were read in full. Figures await inspection.
The notes cover scalar mapping and clamp semantics, color and vector mixing,
coordinate construction and rotation, radial tiling and socket conversion.
Radial Tiling can align or rescale motifs within radial sectors. The tested
pattern uses an original periodic atlas generated from an analytic rosette.

Three Blender 5.2.0 LTS Cycles CPU renders record a room-scale view and a
matched detail pair with Bump connected and disconnected. The room-scale rug
shows a readable ornamental field and border. The same demonstrator motif
repeats on the wall at a different physical pitch. Both packed atlases and
named UV links survived reopening. Room projection, repeat pitch and cloth
relief are separate artistic controls.

The matched 800 × 600 details differed by a mean 0.60 of 255 RGB levels across
the image. The 95th percentile absolute channel difference was 2 levels.
Fine relief looks subtle here. The hard analytical edges show raster steps at
close range. The border also truncates some outer motifs. Inspect both effects
before using this pattern in a close shot. Textile construction, wall corner
matching, animation and scene quality improvement remain unverified.

The two cards are `ornamental_rug` and `printed_wallpaper`. The pattern script
and saved scene are reproducible from the measurement manifest. Blender logged
failures writing user thumbnail and extension caches. Project artifacts and
the saved-file reopen succeeded.
