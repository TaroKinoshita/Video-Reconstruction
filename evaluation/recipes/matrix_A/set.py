"""Matrix rooftop, written by an LLM (Claude Opus 5.5) from the film frames; positions read off the measured cameras.
Axes: u right, v forward along the roof (cut 4's first camera looks along +v), z up, metres."""
import math
import random


def build(h):
    random.seed(4)
    h.origin((-1.3, -1.66), -14.5)
    M = h.mat
    slab = M("roof_slab", (0.10, 0.165, 0.13), 0.85, noise=0.22, scale=2.5)
    seam = M("seam", (0.028, 0.038, 0.034), 0.95)
    conc = M("parapet", (0.23, 0.27, 0.19), 0.85, noise=0.25, scale=0.8)
    conc_d = M("parapet_dark", (0.12, 0.14, 0.11), 0.9, noise=0.3, scale=1.5)
    paint = M("helipad_paint", (0.05, 0.20, 0.16), 0.8, noise=0.2)
    mark = M("helipad_mark", (0.42, 0.55, 0.48), 0.7)
    steel = M("steel", (0.10, 0.12, 0.12), 0.45, metal=0.6)
    glass = M("glass", (0.0, 0.15, 0.125), 0.3, spec=0.2, noise=0.12, scale=0.12)
    mull = M("mullion", (0.09, 0.20, 0.13), 0.6)
    pillar = M("pillar", (0.33, 0.36, 0.20), 0.8, noise=0.1)
    rust = M("rust", (0.045, 0.02, 0.013), 0.85, noise=0.8, scale=2.5)
    frame = M("rust_frame", (0.02, 0.011, 0.008), 0.8)
    wall = M("old_wall", (0.20, 0.24, 0.19), 0.9, noise=0.5, scale=1.2)
    red = M("red_valve", (0.35, 0.01, 0.015), 0.5)

    # roof deck: one slab, seams every 2.4 m
    h.box("Deck", (-16, -16, -0.5, 14, 18.6, 0), slab)
    s = [(u - .012, -16, 0, u + .012, 18.3, .003) for u in [k * 2.4 - 4.1 for k in range(0, 8)]]
    s += [(-4.1, v - .012, 0, 14, v + .012, .003) for v in [k * 2.4 - 14.6 for k in range(0, 14)]]
    h.boxes("DeckSeams", s, seam)
    h.boxes("Grate", [(3.5, 8 + i * .12, .0, 4.85, 8.05 + i * .12, .02) for i in range(14)], seam)

    # left: raised helipad platform with its edge
    h.box("HelipadBody", (-15.5, 5.2, 0, -4.35, 18.0, .42), paint)
    h.boxes("HelipadEdge", [(-4.6, 5.0, 0, -4.1, 18.0, .46), (-15.5, 4.8, 0, -4.1, 5.3, .46)], conc, bevel=.03)
    h.boxes("HelipadDashes", [(-5.6, 5.8 + i * 1.1, .42, -5.35, 6.4 + i * 1.1, .425) for i in range(11)]
            + [(-14.5 + i * 1.1, 6.0, .42, -13.9 + i * 1.1, 6.25, .425) for i in range(8)], mark)
    h.mesh("VentRamp", [(-4.7, 13.2, .46), (-3.6, 13.2, 0), (-3.6, 14.6, 0), (-4.7, 14.6, .46),
                        (-4.7, 13.2, 0), (-4.7, 14.6, 0), (-4.2, 13.2, .5), (-4.2, 14.6, .5)],
           [(6, 1, 2, 7), (0, 6, 7, 3), (4, 1, 6, 0), (5, 3, 7, 2)], conc_d)
    h.boxes("VentPost", [(-4.35, 16.6, 0, -4.05, 16.9, .95), (-4.45, 16.5, .95, -3.95, 17.0, 1.06)], conc, bevel=.02)

    # far and right edges of the roof, railing, the long steel arm
    h.boxes("Parapets", [(-4.1, 18.0, 0, -1.4, 18.6, .34), (-2.0, 17.2, 0, -1.4, 18.6, .34),
                         (-1.4, 18.0, 0, 14, 18.6, .34), (4.9, -16, 0, 5.4, 18.3, .42)], conc, bevel=.03)
    h.boxes("FarBlocks", [(-2.6, 18.1, .34, -1.8, 18.6, .62), (3.2, 18.1, .34, 5.0, 18.6, .55)], conc_d)
    rail = [[(5.15, a, .42), (5.15, a, 1.12), (5.15, b, 1.12), (5.15, b, .42)] for a, b in ((9.2, 11.4), (11.6, 14.2), (14.4, 17.6))]
    rail += [[(5.15, 9.2, .8), (5.15, 17.6, .8)]] + [[(5.15, v, .42), (5.15, v, 1.12)] for v in (10.3, 12.5, 13.4, 15.5, 16.6)]
    h.tube("Railing", rail, .028, steel)
    h.mesh("SteelArm", [(3.2, 21, .55), (9, 10, 1.55), (9, 10, 1.83), (3.2, 21, .8), (3.2, 21.3, .55), (9, 10.4, 1.55), (9, 10.4, 1.83), (3.2, 21.3, .8)],
           [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 4, 5, 1), (0, 3, 7, 4), (1, 5, 6, 2)], steel)

    # glass tower across the street: front, angled right part, bevelled left corner
    def facade(name, a, b, z0, z1, nu, dz):
        (x0, y0), (x1, y1) = a, b
        L = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        g = h.group(name)
        h.box(name + "_glass", (x0, y0, z0, x0 + L, y0 + .3, z1), glass, g, yaw=yaw, pivot=(x0, y0, 0))
        v = [(x0 + L * i / nu - .02, y0 - .07, z0, x0 + L * i / nu + .02, y0, z1) for i in range(nu + 1)]
        v += [(x0, y0 - .05, z0 + dz * j - .02, x0 + L, y0, z0 + dz * j + .02) for j in range(int((z1 - z0) / dz))]
        ob = h.boxes(name + "_mullions", v, mull, g)
        from mathutils import Matrix, Vector
        p = Vector((x0, y0, 0))
        ob.matrix_local = Matrix.Translation(p) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Translation(-p)

    facade("TowerFront", (-9.4, 30), (6.2, 30), -20, 26, 20, 1.75)
    facade("TowerLeft", (-11.2, 31.2), (-9.4, 30), -20, 26, 2, 1.75)
    facade("TowerRight", (6.2, 30), (11.4, 35.6), -20, 26, 8, 1.75)
    h.box("TowerPillar", (-4.75, 29.5, -20, -3.65, 30.2, 26), pillar, bevel=.05)
    h.boxes("TowerCorner", [(6.0, 29.8, -20, 6.4, 30.3, 26)], mull)

    # apartment block on the right with balconies
    ap = M("apartment", (0.17, 0.19, 0.18), 0.9)
    apd = M("apartment_dark", (0.04, 0.05, 0.055), 0.8)
    h.box("Apartment", (16.5, 52, -30, 20.5, 60, 7.5), ap)
    h.boxes("ApartmentTop", [(17.2, 53, 7.5, 19.2, 58, 8.6)], ap)
    h.boxes("Balconies", [(19.6, 51.0, z, 21.6, 59, z + .35) for z in [-20 + 1.5 * i for i in range(18)]], ap)
    h.boxes("ApartmentWindows", [(16.8 + i * 1.0, 51.96, z, 17.5 + i * 1.0, 52, z + .8) for i in range(3)
                                 for z in [-20 + 1.5 * k for k in range(18)]], apd)

    # behind Neo: rusty lift house, plastered wall, pipe, valve
    h.box("LiftHouse", (1.15, -6.6, 0, 3.75, -3.4, 5.2), rust)
    h.boxes("LiftHouseFrame", [(1.1 + i * .66, -3.4, 0, 1.18 + i * .66, -3.32, 5.2) for i in range(5)]
            + [(1.1, -3.4, z, 3.8, -3.33, z + .07) for z in (.6, 2.0, 3.4, 4.8)]
            + [(1.08, -6.6 + i * .8, 0, 1.16, -6.5 + i * .8, 5.2) for i in range(5)], frame)
    h.box("OldWall", (3.75, -6.6, 0, 9.5, -3.9, 3.35), wall)
    h.boxes("OldWallParts", [(3.75, -3.95, 3.1, 9.5, -3.6, 3.4), (4.3, -3.92, 1.2, 5.5, -3.86, 2.6)], wall, bevel=.02)
    h.box("OldWallOpening", (4.4, -3.9, 1.3, 5.4, -3.84, 2.5), apd)
    h.tube("LiftPipe", [(1.0, -3.5, 0), (1.0, -3.5, 4.9), (1.0, -4.4, 5.1)], .06, steel)
    h.box("Valve", (.78, -3.3, 1.1, 1.02, -3.05, 1.75), red, bevel=.05)
    h.boxes("BackParapet", [(-16, -16.4, 0, 14, -15.9, .6)], conc, bevel=.03)

    # city far away: low blocks on a plain, a few towers behind Neo
    city = h.group("City")
    plain = M("plain", (0.16, 0.22, 0.19), 1.0, noise=0.3, scale=.02)
    h.box("CityGround", (-900, -900, -41, 900, 900, -40), plain, city)
    tone = [M(f"city{i}", (.20 + .05 * i, .27 + .05 * i, .24 + .05 * i), 1.0) for i in range(3)]
    for k, m in enumerate(tone):
        items = []
        for _ in range(260):
            a, r = random.uniform(math.radians(95), math.radians(445)), random.uniform(130, 700)
            x, y = r * math.sin(a), r * math.cos(a)
            if y > 0.3 * abs(x):  # ahead of the roof the film shows only haze
                continue
            w, dpt, hh = random.uniform(6, 22), random.uniform(6, 22), random.uniform(6, 30) * (1.15 if r > 300 else 1)
            items.append((x, y, -40, x + w, y + dpt, -40 + hh))
        h.boxes(f"CityBlocks{k}", items, m, city)
    hotel = M("hotel", (.42, .47, .41), .9)
    h.boxes("Hotel", [(-28, -190, -40, -10, -175, 11), (-25, -188, 11, -14, -177, 14)], hotel, city)
    h.boxes("HotelWindows", [(-27.5, -174.98, z, -10.5, -174.9, z + 1.1) for z in [-30 + 2.6 * i for i in range(16)]], apd, city)
    h.boxes("Offices", [(-9.5, -200, -40, 2, -186, 6)], tone[0], city)

    # helicopter hovering left of the roof
    heli = h.group("Helicopter")
    blue = M("heli_blue", (.012, .035, .10), .35, spec=.6)
    import bpy
    for nm, loc, sc_ in (("HeliBody", (-12.5, 19, 3.1), (1.5, 2.6, 1.25)), ("HeliTail", (-13.6, 23.4, 3.6), (.3, 3.2, .32))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
        o = bpy.context.object
        o.name = nm
        for c in list(o.users_collection):
            c.objects.unlink(o)
        heli.objects.link(o)
        o.parent, o.location, o.scale = h.root, loc, sc_
        o.data.materials.append(blue)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    h.boxes("HeliRotor", [(-18.5, 18.85, 4.75, -6.5, 19.15, 4.8), (-12.6, 18.9, 4.1, -12.4, 19.1, 4.8)], steel, heli)
    h.tube("HeliSkids", [[(-13.5, 17, 1.35), (-13.5, 21, 1.35)], [(-11.5, 17, 1.35), (-11.5, 21, 1.35)]]
           + [[(x, y, 1.35), (x * .5 - 6.25, y, 2.2)] for x in (-13.5, -11.5) for y in (18, 20)], .05, steel, heli)
    h.only_in(heli, [4])

    # smoke from the blast, as a soft volume: behind Neo, thicker while he walks out of it (cut 1)
    def smoke(name, b, dens, cuts):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        new = nt.nodes.new
        vol, tc, no, mp, sp, hr, mu, gr = (new("ShaderNodeVolumePrincipled"), new("ShaderNodeTexCoord"), new("ShaderNodeTexNoise"),
                                           new("ShaderNodeMapRange"), new("ShaderNodeSeparateXYZ"), new("ShaderNodeMapRange"),
                                           new("ShaderNodeMath"), new("ShaderNodeMath"))
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = .55, 5
        nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], sp.inputs[0])
        mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value = .38, .62
        hr.inputs["From Min"].default_value, hr.inputs["From Max"].default_value = b[5], 0.6
        mu.operation = gr.operation = "MULTIPLY"
        gr.inputs[1].default_value = dens
        nt.links.new(no.outputs["Fac"], mp.inputs["Value"])
        nt.links.new(sp.outputs["Z"], hr.inputs["Value"])
        nt.links.new(mp.outputs[0], mu.inputs[0])
        nt.links.new(hr.outputs[0], mu.inputs[1])
        nt.links.new(mu.outputs[0], gr.inputs[0])
        nt.links.new(gr.outputs[0], vol.inputs["Density"])
        vol.inputs["Color"].default_value = (.80, .97, .86, 1)
        vol.inputs["Emission Color"].default_value = (.34, .60, .46, 1)
        em = new("ShaderNodeMath")
        em.operation, em.inputs[1].default_value = "MULTIPLY", .75
        nt.links.new(gr.outputs[0], em.inputs[0])
        nt.links.new(em.outputs[0], vol.inputs["Emission Strength"])
        nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
        ob = h.box(name, b, m)
        h.only_in(ob, cuts)

    smoke("SmokeBlast", (-11, -3.2, 0, 11, 3.4, 1.75), .34, [1])
    smoke("SmokeLeft", (-11, -9, 0, 11, -1.6, 2.6), .22, [4])
    for c in (2, 3):  # only the gun is sharp
        dof = h.cams[c].data.dof
        dof.use_dof, dof.focus_distance, dof.aperture_fstop = True, .36, 13
    h.sc.eevee.volumetric_end = 60
    h.sc.eevee.volumetric_tile_size = "4"

    # pistols: in the agent's hand (cut 0), in Neo's hands at the start of cut 1, dropped on the floor (cut 7)
    import numpy as np
    from mathutils import Matrix, Vector
    gunm = M("gun", (.012, .013, .014), .35, metal=.5)

    def pistol(name):
        g = h.boxes(name, [(-.016, -.03, .02, .016, .19, .055), (-.013, -.03, -.09, .013, .02, .02), (-.005, .02, -.025, .005, .07, -.018)], gunm, bevel=.004)
        g.parent = None
        return g

    def in_hand(name, cut, wrist, elbow, mid, until=None, aim=None):
        g = pistol(name)
        a, n = h.slots[cut]
        K, ts = h.d[f"kp_{cut}"], h.d[f"body_{cut}_t"]
        g.rotation_mode = "QUATERNION"
        for k, t in zip(K, ts):
            y = Vector((k[wrist] - k[elbow]).tolist()).normalized()
            if aim is not None:
                y = (aim - Vector(k[mid].tolist())).normalized()
            x = y.cross(Vector((0, 0, 1))).normalized()
            R = Matrix((x, y, x.cross(y))).transposed()
            g.location = Vector(((k[mid] * .6 + k[wrist] * .4)).tolist()) + R @ Vector((0, .05, .04))
            g.rotation_quaternion = R.to_quaternion()
            g.keyframe_insert("location", frame=a + int(t))
            g.keyframe_insert("rotation_quaternion", frame=a + int(t))
        h.only_in(g, [cut])
        if until is not None:
            for at in ("hide_render", "hide_viewport"):
                setattr(g, at, True)
                g.keyframe_insert(at, frame=a + until)

    in_hand("AgentPistol", 0, 41, 8, 29)
    in_hand("CloseupPistol2", 2, 41, 8, 29, aim=Vector(h.d["cam_2"][0][:3, 3].tolist()))
    in_hand("CloseupPistol3", 3, 41, 8, 29, aim=Vector(h.d["cam_3"][0][:3, 3].tolist()))
    in_hand("NeoPistolR", 1, 41, 8, 29, until=10)
    in_hand("NeoPistolL", 1, 62, 7, 50, until=10)
    f = 39.007 / 36 * 1280
    C = h.d["cam_7"][50]
    for nm, (px, py), yaw in (("FloorPistolL", (360, 490), -60), ("FloorPistolR", (940, 485), 100)):
        w_ = C[:3, :3] @ np.array([(px - 640) / f, -(py - 267) / f, -1])
        p = C[:3, 3] - C[2, 3] / w_[2] * w_
        g = pistol(nm)
        g.matrix_world = Matrix.Translation((*p[:2].tolist(), .02)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "Y")
        h.only_in(g, [7])

    # sky and light: flat green-white overcast
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    nt = w.node_tree
    tc, sp, rp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB"))
    nt.links.new(tc.outputs["Generated"], sp.inputs[0])
    nt.links.new(sp.outputs["Z"], rp.inputs[0])
    e = rp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (.46, .76, .58, 1)
    e[1].position, e[1].color = 0.6, (.60, .93, .72, 1)
    nt.links.new(rp.outputs[0], nt.nodes["Background"].inputs[0])
    lp, mr = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMapRange")  # dimmer as light than as picture
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .55, 1.0
    nt.links.new(lp.outputs["Is Camera Ray"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], nt.nodes["Background"].inputs[1])
    h.sc.world = w
    li = bpy.data.lights.new("Sun", "SUN")
    li.energy, li.angle, li.color = 2.2, math.radians(25), (.93, 1, .93)
    o = bpy.data.objects.new("Sun", li)
    h.col.objects.link(o)
    o.rotation_euler = (math.radians(38), math.radians(-20), 0)
    h.sc.view_settings.view_transform = "Standard"
