# Local plaster wear and editable wall details

Seven new shader articles were read with all 15 supplied figures. The source
panels show that Brightness/Contrast and Hue/Saturation use compositor
illustrations. Treat them as conceptual references for a material and verify
shader sockets before reuse. The Attribute example labels the scalar output
Fac. The script used the installed socket name Factor successfully in Cycles.
AO and shader bevel were reviewed for applicability and cost caveats.

The original comparison uses one plaster wall, a floor, skirting, switch
plate and rocker. Local Z controls the height mask. Noise breaks up the mask
and an Object Attribute reads the scalar custom property WearAmount. Only
this property changes across the three renders. Lighting and camera are fixed.

The clean wall appears uniform apart from lighting. At 0.55, the darker color
is subtle above the skirting. At 1, the mottled strip is more visible. The
lower wall region changed by mean absolute display RGB differences of 6.21
and 12.61 levels out of 255 compared with clean. The upper region stayed
within 0.004 levels on average. These are pixel-region comparisons at one
resolution and view. They indicate localization and response to the control.

The saved file reopened at WearAmount 0.55 with distinct mesh data for all
five components and zero nonmanifold edges in each base mesh. The fixture
validates one color-wear mechanism. Surface flaking, relief, wall corners,
physical weathering and Claude scene quality remain to be tested. The Blender
thumbnail cache write failed while the local PNG and blend outputs succeeded.
