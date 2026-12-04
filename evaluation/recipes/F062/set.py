"""F062, two people dancing in a drawing room. Axes from runs/auto/F062/plan.json: x = into the wall the film looks at, y = along it, to the film's left.

Plan (S = seen large, built with care; B = seen small; U = never seen, built simply):
  room x -7.2 .. -0.25, y -6.2 .. 6.0, 3.3 m high; the garden room behind the opening, x 0 .. 2.45, one step up
  S red lacquer secretary, console table with plant, flowered curtain and pilaster, picture, chair, big plant, checkered floor, glass doors
  B radio cabinet, flowers, framed print, wall light, second curtain
  U the walls behind the camera with fireplace, sofa, door and window; ceiling; terrace behind the glass doors
"""
import bpy

TALL = 3.3


def build(h):
    h.origin((1.4, 7.05), 38)
    P, M, S, X_ = h.props, h.mat, h.stuff, h.materials
    cream, white, trim = S("wall", "plaster", (.42, .37, .31)), S("white_wood", "paint", (.50, .47, .42)), S("trim", "paint", (.44, .41, .36))
    carpet = S("carpet", "carpet", (.018, .045, .05))
    red = X_.painted(h, "red_lacquer", "lacquer", (.13, .010, .008), (.30, .13, .03), .20, .55)
    redplain, dark, seat = S("red_plain", "lacquer", (.11, .008, .007)), S("dark_wood", "wood", (.035, .014, .008)), S("red_seat", "velvet", (.30, .012, .016))
    gilt, brass, black = S("gilt", "gilt", (.34, .20, .07)), S("brass", "metal", (.5, .33, .12)), S("black_marble", "marble", (.012, .012, .013))
    green, terra = S("leaf", "leaf", (.022, .075, .018)), S("terracotta", "stone", (.30, .12, .06))
    china, glass = S("china", "ceramic", (.6, .62, .66)), M("glass", (.75, .85, .88), .05, alpha=.10)
    chintz = X_.blooms(h, "chintz", "fabric", (.22, .30, .32), [(.66, .60, .56), (.60, .52, .16), (.24, .012, .05), (.62, .30, .38), (.70, .66, .62), (.20, .01, .04)], (.07, .16, .08), .16, .46)
    shade = h.glow("shade", (1, .55, .26), 1.1)

    # the shell
    h.section("Build")
    h.box("floor_room", (-7.35, -6.35, -.1, 0.0, 6.15, 0), carpet)
    h.box("ceiling_room", (-7.35, -6.35, TALL, 0.05, 6.15, TALL + .12), S("ceiling", "plaster", (.55, .51, .45)))
    X = -.25
    P.wall(h, "wall_back", (X, 5.35), (X, .05), TALL, cream)
    P.wall(h, "wall_corner", (-1.4, 5.35), (X + .15, 5.35), TALL, cream)
    P.wall(h, "wall_return", (-1.4, 6.0), (-1.4, 5.35), TALL, cream)
    P.wall(h, "wall_window", (-7.2, 6.0), (-1.25, 6.0), TALL, cream, [(2.2, 4.0, .7, 2.6)])
    P.wall(h, "wall_fireplace", (-7.2, -6.2), (-7.2, 6.0), TALL, cream)
    P.wall(h, "wall_door", (X, -6.2), (-7.2, -6.2), TALL, cream, [(2.6, 3.6, 0, 2.2)])
    P.wall(h, "wall_back_right", (X, -3.4), (X, -6.2), TALL, cream)
    h.box("opening_beam", (X, -3.4, 2.75, X + .15, .05, TALL), cream)
    for n, p, q in (("back", (X, 5.35), (X, .5)), ("corner", (-1.4, 5.35), (X, 5.35)), ("return", (-1.4, 6.0), (-1.4, 5.35)), ("window", (-7.2, 6.0), (-1.4, 6.0)),
                    ("fireplace", (-7.2, -6.2), (-7.2, 6.0)), ("door1", (X, -6.2), (-2.85, -6.2)), ("door2", (-3.85, -6.2), (-7.2, -6.2)), ("right", (X, -3.4), (X, -6.2))):
        l = ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5
        P.strips(h, f"dado_{n}", p, q, [(0, l, 0, .16, .03), (0, l, .16, .82, .012), (0, l, .82, .88, .045)], white)
        P.strips(h, f"cornice_{n}", p, q, [(0, l, TALL - .09, TALL, .11), (0, l, TALL - .18, TALL - .09, .06)], white)
    for y, n in ((.64, "left"), (-3.55, "right")):  # fluted pilasters beside the opening
        h.boxes(f"pilaster_{n}", [(X - .07, y - .15, 0, X, y + .15, TALL - .18), (X - .11, y - .18, 0, X, y + .18, .22), (X - .11, y - .18, 2.75, X, y + .18, 2.9)]
                + [(X - .095, y - .13 + i * .065, .28, X - .07, y - .095 + i * .065, 2.7) for i in range(4)], trim, bevel=.006)
    P.strips(h, "panel_back", (X, 5.35), (X, .05), [(3.35, 3.375, 1.0, 2.95, .02), (4.35, 4.375, 1.0, 2.95, .02), (3.35, 4.375, 2.93, 2.955, .02)], white)

    # the wall the film looks at
    h.section("Furniture")
    sec = [h.boxes("secretary_chest", [(-1.02, 2.25, .06, -.30, 3.45, .78)], red, bevel=.012),
           h.boxes("secretary_feet", [(x, y, 0, x + .08, y + .12, .06) for x in (-1.0, -.4) for y in (2.27, 3.31)], redplain),
           h.boxes("secretary_hutch", [(-.72, 2.31, 1.08, -.29, 3.39, 2.28)], red, bevel=.012),
           h.boxes("secretary_doors", [(-.745, 2.35, 1.14, -.72, 2.83, 2.2), (-.745, 2.87, 1.14, -.72, 3.35, 2.2)], red, bevel=.01),
           h.boxes("secretary_drawers", [(-1.04, 2.31, .12 + .21 * i, -1.02, 3.39, .30 + .21 * i) for i in range(3)], red, bevel=.008),
           h.boxes("secretary_mouldings", [(-.78, 2.26, 2.26, -.27, 3.44, 2.33), (-.76, 2.28, 1.02, -.28, 3.42, 1.09), (-1.05, 2.22, .77, -.28, 3.48, .81)], redplain, bevel=.012),
           h.box("secretary_desk", (-1.32, 2.30, .80, -.70, 3.40, .835), redplain, bevel=.006),
           h.boxes("secretary_pulls", [(-1.06, y, .20 + .21 * i, -1.04, y + .07, .22 + .21 * i) for i in range(3) for y in (2.5, 3.13)] + [(-.765, y, 1.6, -.745, y + .02, 1.7) for y in (2.80, 2.88)], brass)]
    sec += [h.boxes("secretary_panels", [b for y0 in (2.41, 2.93) for b in ((-.757, y0, 1.22, -.744, y0 + .36, 1.25), (-.757, y0, 2.08, -.744, y0 + .36, 2.11), (-.757, y0, 1.22, -.744, y0 + .025, 2.11), (-.757, y0 + .335, 1.22, -.744, y0 + .36, 2.11))], S("gilt", "gilt", (.34, .20, .07)), bevel=.004)]
    P.pediment(h, "secretary_pediment", (-.66, 2.85, 2.33), -90, .98, .30, .12, redplain)
    sec += [P.lathe(h, f"secretary_finial{i}", [(.03, 0), (.045, .05), (.02, .09), (.005, .14)], redplain, 10, (-.68, y, 2.33)) for i, y in enumerate((2.30, 3.40))]
    V = [(-1.02, .81), (-.72, .81), (-.72, 1.06)]  # the sloping part between desk and doors
    sec += [h.mesh("secretary_slope", [(x, y, z) for y in (2.33, 3.37) for x, z in V], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], red)]
    P.whole(h, "secretary", (0, 0, 0), 0, sec)
    h.section("Decorations")
    P.whole(h, "tea_things", (0, 0, 0), 0, [
        h.box("tray", (-1.28, 2.55, .836, -1.04, 2.95, .85), brass), P.lathe(h, "teapot", [(.03, 0), (.06, .04), (.055, .09), (.02, .12), (.012, .15)], china, 12, (-1.16, 2.8, .85))]
        + [P.lathe(h, f"cup{i}", [(.018, 0), (.035, .05)], china, 10, (-1.15 - .05 * (i % 2), 2.6 + .07 * i, .85)) for i in range(2)])
    wax, silver = M("wax", (.7, .64, .5), .6), M("silver", (.6, .6, .6), .25, metal=.9)
    spines = [M(f"book{i}", c, .7) for i, c in enumerate([(.16, .03, .02), (.04, .07, .05), (.05, .05, .10), (.22, .14, .06), (.30, .25, .18)])]
    P.lathe(h, "silver_bowl", [(.03, 0), (.02, .015), (.07, .06), (.08, .075)], silver, 14, (-1.14, 3.12, .835))
    P.books(h, "desk_books", (-.80, 2.42, .835), -90, .10, spines, .17, .12)
    P.candlestick(h, "candle_desk", (-.98, 3.3, .835), silver, wax, .3)
    h.box("letters", (-1.20, 3.22, .836, -1.04, 3.34, .85), S("paper", "paper", (.62, .58, .5)), yaw=12)
    h.section("Furniture")
    P.carved_chair(h, "chair", (-1.55, 3.35, 0), 52, dark, seat, tall=1.12)

    P.whole(h, "console", (0, 0, 0), 0, [
        h.box("console_top", (-.86, .72, .84, -.27, 1.72, .885), black, bevel=.01),
        h.boxes("console_apron", [(-.82, .76, .72, -.29, 1.68, .84)] + [(-.83, .8 + .12 * i, .66, -.78, .86 + .12 * i, .73) for i in range(7)], gilt, bevel=.015),
        P.swept(h, "dolphin_body", [(-.56, 1.10, .74), (-.50, 1.02, .62), (-.52, 1.16, .50), (-.54, 1.36, .42), (-.55, 1.38, .28), (-.56, 1.24, .19), (-.58, 1.08, .20), (-.59, 1.00, .17)], [.03, .045, .06, .085, .10, .115, .09, .035], gilt, 14),
        P.swept(h, "dolphin_tail", [(-.54, .92, .72), (-.54, 1.02, .66), (-.54, 1.12, .70), (-.54, 1.24, .73)], [.01, .05, .05, .01], gilt, 10, flat=.35),
        *[P.swept(h, f"dolphin_fin{i}", [(-.56 + .08 * s, y, z), (-.56 + .14 * s, y + .03, z + .05), (-.56 + .15 * s, y + .10, z + .12)], [.02, .04, .004], gilt, 8, flat=.3) for i, (s, y, z) in enumerate(((1, 1.2, .24), (-1, 1.2, .24), (-1, 1.38, .40)))],
        h.box("console_plinth", (-.78, .94, 0, -.32, 1.50, .10), S("green_marble", "marble", (.02, .05, .03)), bevel=.01)])
    h.section("Decorations")
    P.lathe(h, "console_dish", [(.03, 0), (.06, .03), (.065, .035)], china, 14, (-.62, 1.60, .885))
    P.potted(h, "console_plant", (-.6, 1.22, .885), china, .12, .17, (.66, .86, .52), green, 300, .13, seed=4, broad=.36)
    P.picture(h, "picture_rider", (X, 1.36, 1.86), -90, .48, .70, S("frame_grey", "wood", (.36, .34, .34)), S("rider_sky", "paper", (.34, .42, .48)), .05, S("paper", "paper", (.62, .58, .5)))
    horse = [(-.13, -.02), (-.15, .04), (-.12, .05), (-.02, .03), (.05, .05), (.08, .12), (.13, .10), (.15, .05), (.11, .05), (.09, -.01), (.10, -.10), (.13, -.17), (.10, -.17), (.06, -.08), (.03, -.04),
             (-.05, -.04), (-.07, -.10), (-.06, -.18), (-.09, -.18), (-.11, -.09)]
    P.whole(h, "rider", (X - .026, 1.36, 1.86), -90, P.cutout(h, "rider", [(S("rider_ground", "paper", (.42, .36, .24)), [(-.14, -.25), (.14, -.25), (.14, -.12), (-.14, -.15)]), (S("horse", "paper", (.62, .55, .46)), horse),
             (S("rider_coat", "paper", (.38, .08, .05)), [(-.04, .02), (-.05, .12), (-.02, .16), (.02, .16), (.04, .10), (.03, .02)]), (S("rider_face", "paper", (.5, .3, .2)), [(-.02, .16), (-.02, .20), (.01, .21), (.02, .16)])]))
    P.curtain(h, "curtain_opening", (-.30, .22, .02), -75, .62, 2.85, chintz, 5)
    P.curtain(h, "curtain_opening_right", (-.30, -3.15, .02), -105, .62, 2.85, chintz, 5)

    # the corner with the radio
    h.section("Furniture")
    P.whole(h, "radio", (0, 0, 0), 0, [h.boxes("radio_feet", [(x, y, 0, x + .06, y + .06, .06) for x in (-1.34, -.70) for y in (4.85, 5.25)], dark), h.box("radio_body", (-1.36, 4.83, .05, -.62, 5.33, .92), S("ebony", "lacquer", (.010, .007, .006)), bevel=.01),
            h.boxes("radio_grille", [(-1.28 + .085 * i, 4.815, .12, -1.25 + .085 * i, 4.83, .5) for i in range(7)], S("grille", "wood", (.10, .05, .02))),
            h.box("radio_dial", (-1.28, 4.818, .58, -.70, 4.83, .80), M("dial", (.25, .19, .09), .4)), h.box("radio_top", (-1.38, 4.81, .92, -.60, 5.34, .945), S("ebony", "lacquer", (.010, .007, .006)))])
    h.section("Decorations")
    P.lathe(h, "vase", [(.05, 0), (.08, .08), (.04, .17), (.06, .22)], china, 12, (-.72, 5.08, .945))
    P.leaves(h, "flowers", (-.72, 5.08, 1.27), (.34, .34, .24), M("petals", (.65, .62, .42), .8), 90, .07, 2)
    P.picture(h, "picture_print", (-.82, 5.35, 1.69), 0, .74, .54, black, M("print", (.22, .21, .19), .9, noise=.5, scale=9), .05, S("paper", "paper", (.62, .58, .5)))
    P.wall_light(h, "wall_light", (-.78, 5.34, 2.28), 0, [(-.30, .16, .06), (0, .24, .18), (.30, .16, .06)], S("silver_arms", "metal", (.45, .42, .36)), shade, 5, drops=M("crystal", (.75, .74, .72), .05, spec=1))
    P.curtain(h, "curtain_left1", (-1.78, 5.86, .05), 0, .6, 2.9, chintz, 5)
    P.curtain(h, "curtain_left2", (-5.2, 5.86, .05), 0, .6, 2.9, chintz, 5)
    for i, x in enumerate((-4.55, -3.65)):
        P.glazed(h, f"window{i}", (x, 6.07, .7), 0, .9, 1.9, white, glass)

    # the garden room
    h.section("Build")
    tiles = P.pattern(h, "tiles", "checker", [(.045, .035, .03), (.42, .37, .29)], 2.1, .25)
    h.box("floor_garden_room", (.0, -4.0, -.1, 2.6, 1.75, .10), tiles)
    h.box("step", (-.02, -3.4, 0, .0, .05, .105), M("step", (.02, .018, .016), .4))
    h.box("ceiling_garden_room", (-.1, -4.0, 2.95, 2.7, 1.8, 3.05), M("ceiling2", (.30, .26, .20), .9))
    P.wall(h, "garden_left", (-.1, 1.7), (2.6, 1.7), 2.95, trim, z0=0)
    P.wall(h, "garden_right", (2.6, -3.9), (-.1, -3.9), 2.95, trim)
    P.wall(h, "garden_glass_wall", (2.45, 1.7), (2.45, -3.9), 2.95, white, [(.5, 5.2, .1, 2.6)])
    yellow = M("net_curtain", (.50, .36, .17), .9)
    for i in range(6):
        y = .81 - .783 * i
        P.glazed(h, f"glass_door{i}", (2.5, y, .1), -90, .77, 2.0, white, glass, 4, 2, panel=.28)
        P.glazed(h, f"fanlight{i}", (2.5, y, 2.1), -90, .77, .5, white, glass, 1, 1)
        P.curtain(h, f"net{i}", (2.68, y + .12, .12), -90, .46, 2.45 if i == 0 else 1.98, yellow, 5, .03)
    h.section("Decorations")
    P.potted(h, "big_plant", (1.72, 1.12, .10), terra, .21, .36, (1.05, 1.05, 1.6), green, 330, .25, 9, 7, .42)

    # never seen: terrace behind the doors, the rest of the room
    h.section("Outside")
    h.box("terrace", (2.6, -4.5, -.1, 6.0, 2.5, .05), S("stone", "stone", (.26, .24, .2)))
    h.box("terrace_wall", (5.9, -4.5, .05, 6.05, 2.5, 1.0), S("stone", "stone", (.26, .24, .2)))
    P.leaves(h, "hedge", (6.6, -1, 1.1), (1.0, 7.5, 2.2), green, 500, .35, 9)
    P.table(h, "terrace_table", (4.1, -.4, .05), 0, .9, .9, .74, dark, dark)
    P.chair(h, "terrace_chair", (4.1, .5, .05), 0, dark, yellow, arms=False)
    h.section("Furniture")
    marble = S("white_marble", "marble", (.55, .53, .5))
    P.whole(h, "fireplace", (-7.2, 0, 0), 90, [h.boxes("mantel", [(-.95, -.3, 0, -.62, 0, 1.05), (.62, -.3, 0, .95, 0, 1.05), (-.95, -.3, .85, .95, 0, 1.05), (-1.05, -.38, 1.05, 1.05, 0, 1.12)], marble, bevel=.01),
            h.box("hearth", (-.62, -.05, 0, .62, -.01, .85), black), h.box("hearthstone", (-1.0, -.75, 0, 1.0, -.3, .03), marble)])
    P.mirror(h, "mirror", (-7.2, 0, 1.95), 90, 1.2, 1.2, gilt)
    P.sofa(h, "sofa", (-6.6, 3.2, 0), 90, 2.0, S("sofa", "fabric", (.30, .24, .14)), dark)
    P.table(h, "coffee_table", (-5.5, 3.2, 0), 90, 1.1, .55, .45, dark, dark)
    P.whole(h, "door", (-3.35, -6.24, 0), 180, [h.boxes("door_leaf", [(-.5, -.03, 0, .5, .03, 2.2)], white), h.boxes("door_panels", [(-.36, -.045, a, .36, -.03, b) for a, b in ((.2, .9), (1.05, 2.0))], trim, bevel=.01),
            P.lathe(h, "door_knob", [(.02, 0), (.03, .03), (.01, .05)], brass, 10, (.42, -.07, 1.0))])
    P.picture(h, "picture_back", (-5.3, -6.2, 1.75), 180, 1.0, .75, gilt, M("landscape", (.16, .18, .10), .8, noise=.5, scale=4))

    armchair = S("armchair", "velvet", (.16, .06, .05))
    P.sofa(h, "armchair1", (-5.4, 4.75, 0), 20, .95, armchair, dark)
    P.sofa(h, "armchair2", (-5.0, -1.9, 0), 120, .95, armchair, dark)
    P.bookcase(h, "bookcase", (-7.2, -2.6, 0), 90, 1.5, 2.2, dark, spines, seed=3)
    P.bookcase(h, "bookcase2", (-7.2, -4.4, 0), 90, 1.5, 2.2, dark, spines, seed=8)
    P.table(h, "side_table", (-6.75, 4.75, 0), 0, .5, .5, .6, dark, dark)
    P.table(h, "hall_table", (-1.6, -5.95, 0), 180, 1.2, .4, .8, dark, dark)
    h.section("Decorations")
    P.candlestick(h, "candle1", (-7.0, -.75, 1.12), brass, wax)
    P.candlestick(h, "candle2", (-7.0, .75, 1.12), brass, wax)
    P.books(h, "table_books", (-5.45, 3.2, .45), 90, .22, spines, .2, .15, 5)
    P.lathe(h, "hall_vase", [(.06, 0), (.11, .12), (.05, .26), (.07, .3)], china, 14, (-1.6, -5.97, .8))
    P.leaves(h, "hall_flowers", (-1.6, -5.97, 1.22), (.4, .3, .28), M("petals", (.65, .62, .42), .8), 90, .08, 6)
    h.box("hearth_rug", (-6.35, -1.1, 0, -5.2, 1.1, .015), X_.blooms(h, "rug", "carpet", (.16, .03, .03), [(.30, .20, .10), (.05, .06, .10), (.36, .28, .18)], (.08, .07, .04), .2, .4))
    small = [china, brass, dark, redplain, S("paper", "paper", (.62, .58, .5)), S("jade", "ceramic", (.10, .22, .16)), S("delft", "ceramic", (.12, .18, .36))] + spines[:3]
    for n, area, z, count, keep in (("desk_small", (-1.26, 2.36, -.82, 3.36), .836, 7, [(-1.16, 2.75, .26), (-1.14, 3.12, .09), (-.98, 3.3, .06), (-.8, 2.42, .12), (-1.12, 3.28, .1)]),
                                    ("radio_small", (-1.30, 4.86, -.66, 5.28), .946, 4, [(-.72, 5.08, .12)]), ("console_small", (-.82, .78, -.32, 1.66), .886, 4, [(-.6, 1.22, .2), (-.62, 1.60, .08)]),
                                    ("coffee_small", (-5.72, 2.7, -5.28, 3.7), .451, 5, [(-5.45, 3.2, .18)]), ("mantel_small", (-7.15, -.95, -6.88, .95), 1.121, 7, [(-7, -.75, .07), (-7, .75, .07)]),
                                    ("side_small", (-6.95, 4.55, -6.55, 4.95), .601, 2, [(-6.75, 4.75, .13)]), ("hall_small", (-2.15, -6.1, -1.05, -5.8), .801, 4, [(-1.6, -5.97, .14)]),
                                    ("terrace_small", (3.7, -.8, 4.5, 0), .791, 3, [])):
        P.scatter(h, n, area, z, count, small, len(n) + count, keep=keep)
    h.box("porch_beam", (3.2, -4.1, 2.38, 3.42, 1.9, 2.60), dark)  # the edge of the porch roof, seen through the fanlights
    h.section("Lighting")
    P.standing_lamp(h, "table_lamp", (-6.75, 4.75, .6), .55, brass, shade, 12, r=.17)
    P.standing_lamp(h, "floor_lamp", (-6.7, -5.5, 0), 1.7, brass, shade, 25, r=.24)
    P.wall_light(h, "mantel_light1", (-7.19, 1.55, 1.95), 90, [(-.12, .14, .1), (.12, .14, .1)], brass, shade, 6)
    P.wall_light(h, "mantel_light2", (-7.19, -1.4, 1.95), 90, [(-.12, .14, .1), (.12, .14, .1)], brass, shade, 6)

    # light: warm studio light from the film's side and above
    P.lamp(h, "key", (-5.2, -2.2, 3.1), 1.2, 170, (1, .88, .74), (.75, .55, -.55))
    P.lamp(h, "fill", (-3.2, 2.0, 3.2), 2.5, 110, (1, .9, .8))
    P.lamp(h, "fill_back", (-3.5, -3.5, 3.2), 2.5, 90, (1, .9, .8))
    P.lamp(h, "garden_light", (1.2, -1.0, 2.9), 1.5, 45, (1, .86, .66))
    for i, y in enumerate((-2.6, 0.2)):  # daylight through the glass doors, a little on every door
        P.lamp(h, f"door_light{i}", (2.35, y, 1.6), 1.6, 14, (1, .84, .6), (-1, 0, -.15))
    P.lamp(h, "window_light", (-4.1, 5.9, 1.7), 1.5, 22, (.85, .92, 1), (0, -1, -.1))
    for n, y in (("a", 4.4), ("b", 2.7), ("c", 1.2), ("d", -.8)):  # along the wall, one by one: the film decides how strong each is
        P.lamp(h, f"wall_wash_{n}", (-2.1, y, 1.1), .9, 10, (1, .88, .76), (1, 0, 0), ("wall_", "dado", "panel", "picture", "pilaster", "skirting"))
    P.lamp(h, "corner_wash", (-.8, 4.1, 1.2), .9, 10, (1, .88, .76), (0, 1, 0), ("wall_", "dado", "panel", "picture", "pilaster"))
    P.lamp(h, "day", (5.0, -1.0, 4.5), 3, 160, (1, .85, .6), (-.6, 0, -.8))
    h.soft_edges()
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .33, .38, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .42
    h.sc.world = w
    h.sc.view_settings.view_transform = "Standard"
