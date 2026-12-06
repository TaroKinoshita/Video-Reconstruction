# Window view: painted city backdrop, hazy layers, soft focus, no shadow
Source: 3DCodeFactory scene 205 make_window_view (look check passed); rewritten, rendered in Blender 5.2.0
Cycles: wall_window.py -> cards_test/wall_window.png. Fixes "window is blown-out white / blank block".
Method (image 1200x900, plane ~12 x 9 m about 8 m behind the window):
1. Sky: vertical gradient blue-grey (top) to warm (horizon) + sun glow gaussian (a soft hot spot) for low sun.
2. Three building layers far -> near: tops at 0.30/0.42/0.55 of the height, random widths; each layer mixed
   with the sky by haze 0.55 / 0.3 / 0.08 (far is paler).
3. Windows per building: own spacing (12-20 px x 16-26 px), darker panes x0.45, ~12% lit warm (1, 0.78, 0.45).
4. Soft focus: 3 passes of a 5-point box blur (2 px) - the view is out of focus behind old glass.
5. Plane material: image -> Emission strength ~1.5 (it is the light level outside); visible_shadow = False
   so the backdrop never shades the room; the sun light does the room's sun patch.
Pitfalls: same window grid on every building reads as a texture; a sharp view looks pasted on; an emissive
backdrop that is too bright burns out - keep its strength so the frame reads; never place it close to glass.
