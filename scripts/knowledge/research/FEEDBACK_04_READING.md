# Window light placement, fill and bounded haze

Seven new shader articles were read in full. Supplied figures are queued for
review. The Volume Scatter article supports using a volume closure with density
and phase controls. The tested Sun and practical sources use the existing light
documentation. The card settings are choices for this original fixture.

The room has a ceiling, floor, walls and a framed aperture. The first setup
placed a tall outer wall directly on the incoming light path. Its window-key
render showed no floor patch. The corrected setup exposed the aperture and
used a smaller render budget for all four final cases. The final window looks
out to a dark world. A believable exterior and glazing are later work.

The Sun direction changed the floor patch's placement under identical camera,
fill and practical lighting. Raising the Area fill from 42 W to 270 W made
the chair easier to read and brightened the shadowed wall. The mean RGB
difference between fixed lit and nearby dark floor boxes fell from about 51
to 30 levels out of 255. This is display RGB in the saved PNG, with a locked
view transform. It is not a calibrated ratio of incident light.

Bounded haze produced a small visual difference. The mean absolute channel
difference across the frame was about 1.3 levels out of 255. Single CPU runs
took about 9.2 s clear and 17.5 s with haze. These timings describe this fixture
and machine. The haze was disabled before saving the default room, then the
scene was reopened and the stored fill and haze visibility were checked.
