"""Matrix subway platform, written by an LLM (Claude Opus 5.5) from the film frames; rows of columns, walls and floor
from the measured cameras. Axes: x across (wall at -x, track at +x), y along the platform (the agent starts at +y), metres."""
import math
import random

COLS = [2.4 + 5.9 * k for k in range(-3, 6)]  # columns along the platform
L, R, WALL, EDGE = -2.0, 2.0, -4.4, 3.4
CEIL = 3.15


def build(h):
    import bpy

    random.seed(2)
    M = h.mat
    floor = M("floor", (.105, .11, .085), .75, noise=.28, scale=1.3, spec=.35)
    conc = M("column", (.20, .20, .14), .85, noise=.4, scale=1.6)
    dirt = M("dirt", (.045, .045, .032), .9, noise=.5, scale=3)
    plaster = M("plaster", (.20, .23, .13), .85, noise=.4, scale=1.0)
    dark = M("ceiling", (.028, .030, .024), .9, noise=.5, scale=1.5)
    beam = M("beam", (.15, .15, .105), .85, noise=.45, scale=1.3)
    red = M("extinguisher", (.35, .012, .012), .4)
    rust = M("door", (.10, .035, .03), .7, noise=.6, scale=3)
    steel = M("steel", (.06, .065, .06), .45, metal=.5)
    tile = M("tile", (.26, .30, .22), .5, noise=.25, scale=2)
    teal = M("booth", (.015, .075, .07), .5)
    night = M("night", (.004, .006, .006), 1.0)
    track = M("track", (.010, .010, .009), .95)

    def glow(name, rgb, power):
        m = M(name, rgb)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*rgb, 1), power
        return m

    lamp, green, white = glow("lamp", (1.0, .62, .30), 2.2), glow("green", (.03, .6, .2), 1.2), glow("cold", (.35, .7, .85), 1.5)
    y0, y1 = -22, 36
    h.box("Platform", (-12, y0, -.9, EDGE, y1, 0), floor)
    h.boxes("Behind", [(-12.3, y0, -1, -12, y1, 7), (-12, y0, 0, WALL - .3, y0 + .2, 7), (-12, y1 - .2, 0, WALL - .3, y1, 7), (-12, y0, 4.5, WALL, y1, 4.7)], night)
    h.wild(h.box("WallBack", (-6.7, y0, 0, -6.5, y1, CEIL + .4), plaster), 7, 0, 86)  # these two are seen only while the wall is away
    h.boxes("PlatformLip", [(EDGE - .35, y0, 0, EDGE, y1, .012)], M("lip", (.26, .27, .21), .8, noise=.3))
    h.boxes("FloorJoints", [(WALL, y, 0, EDGE, y + .012, .004) for y in range(y0, y1, 2)] + [(x, y0, 0, x + .012, y1, .004) for x in (-1.2, .8)], dirt)
    h.box("TrackBed", (EDGE, y0, -1.5, 8.5, y1, -1.2), track)
    h.boxes("Rails", [(x, y0, -1.2, x + .07, y1, -1.05) for x in (4.6, 6.05)], steel)

    # columns: a stem with a ridge on every face, a base and a head, both rows
    for x, y in [(x, y) for x in (L, R) for y in COLS]:
        stem, ridge = [], []
        if True:
            stem.append((x - .24, y - .24, 0, x + .24, y + .24, CEIL - .55))
            ridge += [(x - .30, y - .10, 0, x + .30, y + .10, CEIL - .55), (x - .10, y - .30, 0, x + .10, y + .30, CEIL - .55),
                      (x - .36, y - .36, 0, x + .36, y + .36, .10), (x - .36, y - .36, CEIL - .75, x + .36, y + .36, CEIL - .55)]
        cs = [h.boxes(f"Column_{x:+.0f}_{y:.0f}", stem, conc, bevel=.03), h.boxes(f"ColumnRidge_{x:+.0f}_{y:.0f}", ridge, conc, bevel=.02)]
        if x == L and y in COLS[3:6]:  # the slow-motion camera goes round behind this row
            for o in cs:
                h.wild(o, 7, *((8, 62) if y == COLS[5] else (27, 110)))
    over = h.group("Overhead")
    h.boxes("LongBeams", [(x - .32, y0, CEIL - .55, x + .32, y1, CEIL + .1) for x in (L, R)], beam, bevel=.03, group=over)
    h.boxes("BeamLedges", [(x + s * .32 - .05, y0, CEIL - .42, x + s * .32 + .05, y1, CEIL - .30) for x in (L, R) for s in (-1, 1)], beam, group=over)
    h.boxes("CrossBeams", [(L, y - .14, CEIL - .22, R, y + .14, CEIL + .2) for y in [a + b for a in COLS for b in (0, 2.95)]], dark, group=over)
    h.box("Ceiling", (WALL - 2.2, y0, CEIL + .25, R + .6, y1, CEIL + .4), dark, group=over)
    h.tube("Pipes", [[(L + .55 + i * .16, y0, CEIL - .32 - .05 * i), (L + .55 + i * .16, y1, CEIL - .32 - .05 * i)] for i in range(3)]
           + [[(R - .6, y0, CEIL - .3), (R - .6, y1, CEIL - .3)]], .045, steel, over)

    # the wall behind the left row: plaster, darker foot, doors with frames, posters, graffiti strokes
    wg = h.group("WallSide")
    h.box("Wall", (WALL - .3, y0, 0, WALL, y1, CEIL + .3), plaster, wg)
    h.box("WallFoot", (WALL, y0, 0, WALL + .03, y1, .16), dirt, wg)
    for k, y in enumerate((3.9, 6.3, 14.3, 21.0, 27.5)):
        h.box(f"Door{k}", (WALL, y, 0, WALL + .05, y + .95, 2.1), rust, wg)
        h.boxes(f"DoorFrame{k}", [(WALL, y - .09, 0, WALL + .09, y, 2.2), (WALL, y + .95, 0, WALL + .09, y + 1.04, 2.2), (WALL, y - .09, 2.1, WALL + .09, y + 1.04, 2.2)], dirt, wg)
    poster = glow("poster", (.06, .30, .12), .25)
    for k, y in enumerate((5.35, 13.4, 22.6)):
        h.box(f"Poster{k}", (WALL, y, 1.15, WALL + .04, y + .6, 1.95), steel, wg)
        h.box(f"PosterPaper{k}", (WALL + .04, y + .05, 1.2, WALL + .05, y + .55, 1.9), poster, wg)
    paints = [M("spray_black", (.012, .014, .012)), M("spray_red", (.22, .03, .05)), M("spray_blue", (.05, .20, .26))]
    for k, p in enumerate(paints):
        lines = []
        for _ in range(26):
            y, z, n = random.choice([1.5, 3.2, 7.6, 9.3, 10.6, 16.3, 18.5, 24.5]) + random.uniform(-.8, .8), random.uniform(.5, 1.9), random.randint(5, 9)
            s, a = random.uniform(.06, .16), random.uniform(0, 6)
            lines.append([(WALL + .012, y + s * .22 * i + s * math.sin(a + i * .7), z + s * 1.3 * math.cos(a * 2 + i * .9)) for i in range(4 * n)])
        h.tube(f"Graffiti{k}", lines, .014, p, wg)
    h.boxes("FuseBox", [(WALL, 3.0, 1.55, WALL + .16, 3.3, 1.85), (WALL, 3.13, 1.85, WALL + .03, 3.17, CEIL)], steel, wg)
    ext = []
    for y in (COLS[3],):
        ext.append([(L + .36, y - .42, .95), (L + .36, y - .42, 1.45)])
    h.wild(h.tube("Extinguishers", ext, .07, red), 7, 27, 110)

    # panelled kiosk front in the left row beside the phone booth, stairs and escalator at the near end
    h.boxes("Kiosk", [(L - .25, y, 0, L + .05, y + .56, CEIL - .55) for y in [-14.8 + .6 * i for i in range(10)]], plaster, bevel=.015)
    bx, by = L - .1, -8.6
    h.boxes("PhoneBooth", [(bx + a, by + b, 0, bx + a + .08, by + b + .08, 2.45) for a in (0, .87) for b in (0, .87)]
            + [(bx, by, z, bx + .95, by + .95, z + .12) for z in (0, 2.35)]
            + [(bx + .9, by, z, bx + .95, by + .95, z + .06) for z in (.5, 1.0, 1.5, 2.0)]
            + [(bx, by + .9, z, bx + .95, by + .95, z + .06) for z in (.5, 1.0, 1.5, 2.0)], teal)
    h.box("BoothSign", (bx + .02, by + .95, 2.2, bx + .93, by + .97, 2.36), green)
    h.box("BoothGlow", (bx + .1, by + .1, 1.2, bx + .16, by + .85, 2.2), glow("booth_light", (.03, .22, .20), .6))
    h.boxes("EndWall", [(WALL, -16.2, 0, -1.2, -15.8, CEIL), (1.3, -16.2, 0, EDGE, -15.8, CEIL), (-1.2, -16.2, 2.6, 1.3, -15.8, CEIL)], tile)
    h.boxes("Stairs", [(-1.2, -16.0 - .3 * i, 0, .1, -15.7 - .3 * i, .17 * (i + 1)) for i in range(24)], steel)
    h.boxes("Escalator", [(.2, -16.0 - .3 * i, 0, 1.2, -15.7 - .3 * i, .17 * (i + 1)) for i in range(24)], track)
    h.tube("EscalatorRails", [[(x, -15.2, .95), (x, -16.0, .95), (x, -23.1, 5.0)] for x in (-1.2, .15, 1.25)], .06, steel)
    h.box("StairLight", (-1.2, -23.6, 3.5, 1.2, -23.5, 5.6), white)
    h.box("ExitSign", (-.9, -15.5, 2.7, .9, -15.4, 3.05), M("sign", (.01, .05, .05)))
    h.box("FarWall", (WALL, 31.5, 0, R + .7, 31.9, CEIL + .3), dirt)

    # the tunnel over the track: a curved wall with lit posters
    n, V, F = 14, [], []
    for i in range(n + 1):
        a = math.pi * .62 * i / n - .25
        V += [(4.6 + 3.1 * math.cos(a), y, .9 + 3.1 * math.sin(a)) for y in (y0, y1)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
    h.mesh("Tunnel", V, F, M("tunnel", (.10, .14, .12), .6, noise=.4, scale=.8))
    h.boxes("TunnelDark", [(R + .6, y0 - .3, -2, 8.5, y0, 5), (R + .6, y1, -2, 8.5, y1 + .3, 5), (R - .2, y0, CEIL + .1, 5.2, y1, CEIL + .6)], night)
    h.boxes("TunnelSignals", [(x, y0 + .05, z, x + .07, y0 + .1, z + .07) for x, z in ((3.6, .4), (4.5, .55), (5.4, .3))], lamp)
    h.box("TunnelFoot", (7.4, y0, -1.5, 7.7, y1, .2), track)
    random.seed(5)
    for k, y in enumerate([5.0 + 6.4 * i for i in range(-3, 5)]):
        h.box(f"Billboard{k}", (7.25, y, .05, 7.35, y + 4.0, 1.75), glow(f"board{k}", ((.07, .15, .17), (.30, .19, .04))[k % 2], .4))
        for j, rgb in enumerate(((.16, .02, .04), (.04, .16, .22), (.25, .28, .24), (.01, .02, .025))):  # torn paper
            V2, F2 = [], []
            for _ in range(60):
                a, b, w2, h2 = y + random.uniform(.15, 3.8), random.uniform(.15, 1.6), random.uniform(.04, .2), random.uniform(.06, .5)
                m = len(V2)
                V2 += [(7.24 - .003 * j, min(max(a + w2 * random.uniform(*u), y), y + 4), min(max(b + h2 * random.uniform(*v), .06), 1.74))
                       for u, v in (((-1, -.2), (-1, -.4)), ((.1, 1), (-1, -.2)), ((.2, 1), (.2, 1)), ((-1, .1), (.1, 1)))]
                F2.append((m, m + 1, m + 2, m + 3))
            h.mesh(f"Scraps{k}_{j}", V2, F2, glow(f"scrap{j}", rgb, .25))
        h.box(f"BoardLight{k}", (7.1, y, -.02, 7.2, y + 4.0, .03), glow("strip", (1.0, .8, .45), 2.5))

    # litter, bin
    h.boxes("Litter", [(x, y, 0, x + random.uniform(.05, .22), y + random.uniform(.05, .2), random.uniform(.01, .05))
                       for x, y in [(random.uniform(WALL + .3, EDGE - .4), random.uniform(-6, 28)) for _ in range(70)]], M("paper", (.25, .25, .2), .9))
    h.boxes("Bins", [(R - .25, 7.35, 0, R + .25, 7.85, .8)], dirt)

    # lamps: bulkhead lights on the beams and the ceiling, with real lights under them
    spots = [(0.2, y, CEIL - .3) for y in (9.5, 17, 25)] + [(L + .5, y, CEIL - .75) for y in (-2, 5, 13, 21)] + [(R + .5, 6, CEIL - .8), (R + .5, -4, CEIL - .8)]
    h.boxes("Lamps", [(x - .13, y - .28, z - .05, x + .13, y + .28, z + .05) for x, y, z in spots], lamp, bevel=.02, group=over)

    def light(name, kind, loc, power, rgb, size=.5):
        li = bpy.data.lights.new(name, kind)
        li.energy, li.color = power, rgb
        if kind == "AREA":
            li.size = size
        else:
            li.shadow_soft_size = size
        o = bpy.data.objects.new(name, li)
        o.location = loc
        h.col.objects.link(o)
        return o

    for k, (x, y, z) in enumerate(spots):
        light(f"LampLight{k}", "POINT", (x, y, z - .2), 60, (1.0, .80, .52), .15)
    for k, y in enumerate((-6, 2, 10, 18, 26)):
        light(f"TunnelFill{k}", "POINT", (4.8, y, 1.6), 45, (.35, .85, .80), .8)
    light("StairFill", "AREA", (0, -17.1, 3.2), 150, (.5, .9, 1.0), 2.0).rotation_euler = (math.radians(60), 0, 0)

    # the fight is lit green: a wall wash by the doors and a soft light over the floor, only in those cuts
    for k, (loc, e, rgb, size) in enumerate((((-2.9, 8.5, 2.6), 110, (.12, 1.0, .50), .4), ((-3.2, 13.0, 2.6), 70, (.12, 1.0, .50), .4),
                                             ((0, 11.0, 2.8), 90, (.45, 1.0, .80), 1.6))):
        h.only_in(light(f"FightLight{k}", "POINT", loc, e * .4, rgb, size), [6, 7, 8])
    h.wild(wg, 7, 20, 110)
    h.wild(wg, 8, 0, 20)
    h.wild(over, 7, 0, 42)

    # guns, flashes and the slow bullets' wakes (frames from the film)
    h.in_hand(h.pistol("Agent2"), 2, aim=(0, -8, 1.5), first=8)
    h.in_hand(h.pistol("Neo3"), 3, pid="3p1", aim=(0, 18, 1.4), first=2)
    h.flash("Flash4", 4, h.in_hand(h.pistol("Agent4"), 4), 18, .3)
    h.in_hand(h.pistol("Neo5"), 5)
    a6 = h.in_hand(h.pistol("Agent6"), 6, aim="6p1")
    n6 = h.in_hand(h.pistol("Neo6"), 6, pid="6p1", aim="6")
    h.flash("Flash6a", 6, n6, 3, .14, 2)
    h.flash("Flash6b", 6, n6, 5, .24, 3)
    h.flash("Flash6c", 6, a6, 51, .2, 2)
    n7 = h.in_hand(h.pistol("Neo7"), 7, aim="7p1")
    a7 = h.in_hand(h.pistol("Agent7"), 7, pid="7p1", aim="7")
    h.flash("Flash7", 7, a7, 86, .2, 3)
    for cut, tips, f0, f1 in ((6, n6, 8, 52), (7, a7, 0, 48), (7, n7, 0, 80)):
        _, p, y = min(tips, key=lambda q: abs(q[0] - f0))
        h.wake(f"Wake{cut}_{f1}", cut, p + y * .5, p + y * 6, f0, f1, r=.035 if cut == 6 else .018, rgb=(.05, .14, .22))
    h.in_hand(h.pistol("Neo8"), 8, pid="8p1", aim="8")
    h.in_hand(h.pistol("Agent8"), 8, aim="8p1")

    w = bpy.data.worlds.new("Dark")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.10, .15, .12, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .13
    h.sc.world = w
    h.sc.view_settings.view_transform = "Standard"
    h.sc.view_settings.look = "Medium High Contrast"
    h.sc.view_settings.exposure = .25
