"""Background art for the pitch deck. No words are drawn here: slide text stays real text.

    blender -b --factory-startup -P scenes.py -- <out folder> <phone screenshot> [scene ...]
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(ARGS[0])
SCREEN = ARGS[1]
ONLY = ARGS[2:]


def rgb(code, a=1.0):
    """sRGB hex to the linear values Blender works in."""
    out = []
    for i in (0, 2, 4):
        c = int(code[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, a)


VIOLET, BLUE, LAV, TEAL, CORAL, WHITE, AMBER = "5535E8", "4D8DFF", "A795FF", "35E0B0", "FF5C7A", "F4F2FF", "FFC861"


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 2400, 1350
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = rgb("07061A")
    cam = bpy.data.cameras.new("c")
    cam.lens = 50
    ob = bpy.data.objects.new("c", cam)
    scene.collection.objects.link(ob)
    ob.location = (0, -20, 0)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    scene.camera = ob
    return scene, ob


_mats = {}


def glow(colour, strength=1.0, alpha=1.0):
    key = (colour, round(strength, 2), round(alpha, 2))
    if key in _mats:
        try:
            _mats[key].name
            return _mats[key]
        except ReferenceError:
            pass
    m = bpy.data.materials.new(f"{colour}-{strength}-{alpha}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = rgb(colour)
    em.inputs[1].default_value = strength
    if alpha < 1:
        mix = nt.nodes.new("ShaderNodeMixShader")
        clear = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix.inputs[0].default_value = alpha
        nt.links.new(clear.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        m.surface_render_method = "BLENDED"
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    _mats[key] = m
    return m


def strand(points, colour, radius=0.012, strength=1.0, alpha=1.0, taper=True):
    cu = bpy.data.curves.new("s", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    n = len(points) - 1
    for i, (p, co) in enumerate(zip(sp.points, points)):
        p.co = (*co, 1)
        p.radius = (0.15 + 0.85 * math.sin(math.pi * (0.04 + 0.92 * i / n)) ** 0.5) if taper else 1
    cu.materials.append(glow(colour, strength, alpha))
    ob = bpy.data.objects.new("s", cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


_balls = {}


def dot(at, r, colour, strength=1.0, alpha=1.0):
    """Every dot of one colour and strength shares a mesh, which keeps thousands of them quick."""
    key = (colour, round(strength, 1), round(alpha, 2))
    if key not in _balls:
        phi = (1 + 5 ** 0.5) / 2
        v = [Vector(p).normalized() for p in ((-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0), (0, -1, phi), (0, 1, phi),
                                              (0, -1, -phi), (0, 1, -phi), (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1))]
        f = ((0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
             (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1))
        me = bpy.data.meshes.new("d")
        me.from_pydata([tuple(p) for p in v], [], f)
        me.materials.append(glow(colour, key[1], key[2]))
        _balls[key] = me
    ob = bpy.data.objects.new("d", _balls[key])
    ob.location = at
    ob.scale = (r, r, r)
    bpy.context.scene.collection.objects.link(ob)


def ring(at, big, small, colour, strength=1.0, alpha=1.0, turn=0.0, tilt=0.0):
    """A ring standing up and facing the camera, turned about the upright axis."""
    pts = []
    for i in range(161):
        a = 2 * math.pi * i / 160
        v = Vector((math.cos(a) * big, 0, math.sin(a) * big))
        v = Vector((v.x * math.cos(turn) - v.y * math.sin(turn), v.x * math.sin(turn) + v.y * math.cos(turn), v.z))
        v = Vector((v.x, v.y * math.cos(tilt) - v.z * math.sin(tilt), v.y * math.sin(tilt) + v.z * math.cos(tilt)))
        pts.append(tuple(v + Vector(at)))
    strand(pts, colour, small, strength, alpha, taper=False)


def smooth(a, b, t):
    t = min(1, max(0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def wave(x0, x1, base, amp, freq, phase, depth=0.0, envelope=None, n=260):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        e = envelope(t) if envelope else 1.0
        z = base(t) + e * amp * math.sin(freq * x + phase) * (0.65 + 0.35 * math.sin(0.7 * x + phase * 2))
        y = depth + e * 0.5 * math.cos(freq * 0.6 * x + phase)
        pts.append((x, y, z))
    return pts


def slab(at, w, h, d, corner, material, turn=0.0):
    """A rounded upright slab: the phone body and its screen."""
    verts = []
    steps = 12
    for cx, cz, start in ((w / 2 - corner, h / 2 - corner, 0), (-w / 2 + corner, h / 2 - corner, 90),
                          (-w / 2 + corner, -h / 2 + corner, 180), (w / 2 - corner, -h / 2 + corner, 270)):
        for i in range(steps + 1):
            a = math.radians(start + 90 * i / steps)
            verts.append((cx + math.cos(a) * corner, cz + math.sin(a) * corner))
    n = len(verts)
    pts = [(x, -d / 2, z) for x, z in verts] + [(x, d / 2, z) for x, z in verts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new("p")
    me.from_pydata(pts, [], faces)
    me.update()
    uv = me.uv_layers.new(name="uv")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.x / w + 0.5, v.z / h + 0.5)
    me.materials.append(material)
    ob = bpy.data.objects.new("p", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    ob.rotation_euler = (0, 0, turn)
    return ob


def phone(at, height, turn):
    img = bpy.data.images.load(SCREEN)
    w, h = img.size
    width = height * w / h
    m = bpy.data.materials.new("screen")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs[0], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])
    body = slab(at, width + 0.22, height + 0.22, 0.22, 0.36, glow("17152F", 1.0), turn)
    rim = slab((at[0], at[1] + 0.06, at[2]), width + 0.3, height + 0.3, 0.1, 0.4, glow(LAV, 0.9), turn)
    front = Vector((math.sin(turn), -math.cos(turn), 0)) * 0.13
    slab(tuple(Vector(at) + front), width, height, 0.01, 0.26, m, turn)
    return body, rim


def stars(count, spread_x=9, spread_z=5, colour=LAV, seed=3):
    random.seed(seed)
    for _ in range(count):
        dot((random.uniform(-spread_x, spread_x), random.uniform(2, 9), random.uniform(-spread_z, spread_z)),
            random.uniform(0.006, 0.022), colour, random.uniform(0.3, 1.0))


def hero():
    random.seed(1)
    for i in range(46):
        col = random.choice([VIOLET, VIOLET, BLUE, LAV, LAV])
        ph, off = random.uniform(0, 6.3), random.uniform(-1, 1)
        strand(wave(-8.5, 2.5, lambda t, o=off: o * 2.2 * (1 - smooth(0.25, 1.0, t)) - 2.35 * (1 - smooth(0.2, 0.9, t)) + o * 0.14,
                    random.uniform(0.12, 0.5), random.uniform(0.9, 2.2), ph, random.uniform(-0.6, 0.6),
                    envelope=lambda t: 1 - 0.93 * smooth(0.45, 1.0, t)), col, random.uniform(0.006, 0.02), random.uniform(0.7, 1.6))
    for r, a in ((2.6, 0.5), (3.2, 0.28), (3.85, 0.14)):
        ring((4.0, 1.0, 0.0), r, 0.008, LAV, 1.0, a)
    phone((4.0, -0.6, -0.05), 6.3, math.radians(-17))
    stars(260)


def ringing():
    """One phone lit among many, its calls going unanswered."""
    random.seed(7)
    for k in range(7):
        ring((3.3, 0, -0.1), 0.85 + 0.55 * k, 0.014 - 0.0012 * k, CORAL, 1.3, max(0.07, 0.75 - 0.11 * k))
    slab((3.3, 0, -0.1), 1.05, 2.05, 0.18, 0.22, glow("FF5C7A", 0.95), math.radians(-14))
    slab((3.27, -0.14, -0.1), 0.9, 1.88, 0.02, 0.18, glow("2A0F2A", 1.0), math.radians(-14))
    ring((3.25, -0.25, -0.1), 0.2, 0.035, CORAL, 1.5)
    for i in range(20):
        ph = random.uniform(0, 6.3)
        strand(wave(-8.5, 2.3, lambda t: -2.6 + 0.3 * math.sin(t * 3), random.uniform(0.08, 0.35), random.uniform(1.2, 2.6), ph,
                    envelope=lambda t: 1 - 0.8 * smooth(0.7, 1, t)), random.choice([CORAL, VIOLET, VIOLET]),
               random.uniform(0.004, 0.012), random.uniform(0.4, 1.0))
    stars(180)


def fork():
    """The caller changes their mind: the first request stops, the second goes through."""
    random.seed(11)
    split = lambda t: smooth(0.28, 0.72, t)
    for i in range(22):
        ph, o = random.uniform(0, 6.3), random.uniform(-0.16, 0.16)
        strand(wave(-8.5, -1.4, lambda t, o=o: -1.1 + o, random.uniform(0.05, 0.22), random.uniform(1.4, 2.6), ph),
               random.choice([BLUE, LAV, VIOLET]), random.uniform(0.006, 0.016), 1.2)
    for i in range(16):
        ph, o = random.uniform(0, 6.3), random.uniform(-0.13, 0.13)
        pts = wave(-1.6, 3.2, lambda t, o=o: -1.1 + o + 1.25 * smooth(0, 0.8, t), random.uniform(0.03, 0.12), 2.0, ph)
        cut = int(len(pts) * random.uniform(0.62, 0.92))
        strand(pts[:cut], CORAL, random.uniform(0.005, 0.012), 0.9, 0.55)
        for _ in range(5):
            x, y, z = pts[min(len(pts) - 1, cut + random.randint(2, 40))]
            dot((x + random.uniform(-0.1, 0.25), y, z + random.uniform(-0.3, 0.3)), random.uniform(0.008, 0.028), CORAL, 1.0, 0.8)
    for i in range(20):
        ph, o = random.uniform(0, 6.3), random.uniform(-0.12, 0.12)
        strand(wave(-1.6, 5.4, lambda t, o=o: -1.1 + o - 1.4 * smooth(0, 0.6, t), random.uniform(0.02, 0.14), 1.7, ph,
                    envelope=lambda t: 1 - smooth(0.5, 1, t) * 0.95), TEAL, random.uniform(0.006, 0.016), 1.3)
    ring((5.7, 0, -2.5), 0.55, 0.05, TEAL, 1.4)
    ring((5.7, 0, -2.5), 0.82, 0.008, TEAL, 1.0, 0.5)
    strand([(5.42, 0, -2.5), (5.62, 0, -2.72), (6.0, 0, -2.28)], WHITE, 0.055, 1.2, taper=False)
    stars(200)


def gate():
    """The ring between the AI and the diary."""
    random.seed(5)
    gx, turn = 2.4, math.radians(58)
    ring((gx, 0, -0.35), 2.35, 0.085, TEAL, 1.25, turn=turn)
    ring((gx, 0, -0.35), 2.68, 0.012, TEAL, 1.0, 0.6, turn=turn)
    ring((gx, 0, -0.35), 1.98, 0.008, LAV, 1.0, 0.45, turn=turn)
    for i in range(26):
        ph, o = random.uniform(0, 6.3), random.uniform(-1, 1)
        strand(wave(-8.5, 8.5, lambda t, o=o: -0.35 + o * 1.5 * (1 - smooth(0.15, 0.62, t)) * 1.0 + o * 0.16, random.uniform(0.04, 0.25),
                    random.uniform(0.9, 2.0), ph, envelope=lambda t: 1 - 0.85 * smooth(0.35, 0.62, t)),
               TEAL if i % 3 == 0 else random.choice([BLUE, LAV, VIOLET]), random.uniform(0.005, 0.015), 1.15)
    for i in range(7):
        z = -3.1 + random.uniform(-0.35, 0.35)
        pts = wave(-8.5, gx - 1.3 - random.uniform(0, 0.7), lambda t, z=z: z + 1.0 * smooth(0.55, 1, t), 0.12, 1.6, random.uniform(0, 6))
        strand(pts, CORAL, 0.01, 1.0, 0.8)
        dot(pts[-1], 0.07, CORAL, 1.4)
    stars(220)


def checks():
    """Fourteen gates in a row, one for each check of the demo salon agent. It goes through all of them or none."""
    random.seed(9)
    for i in range(14):
        x = -6.5 + i * 1.0
        ring((x, 0, -1.55), 0.82, 0.03, TEAL, 1.15, turn=math.radians(66))
        dot((x, 0, -2.75), 0.07, TEAL, 1.5)
    for i in range(14):
        o = random.uniform(-0.3, 0.3)
        strand(wave(-8.5, 8.5, lambda t, o=o: -1.55 + o, random.uniform(0.02, 0.14), random.uniform(1.5, 3.0), random.uniform(0, 6)),
               random.choice([BLUE, LAV, VIOLET]), random.uniform(0.005, 0.012), 1.2)
    stars(160)


def town():
    """Every light is a small business with a phone."""
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = (0, -20, 5.2)
    cam.rotation_euler = (math.radians(77), 0, 0)
    random.seed(21)
    for _ in range(2600):
        x, y = random.uniform(-26, 26), random.uniform(-8, 46)
        if abs(x) < 0.7 + max(0, y) * 0.01:
            continue
        col = random.choice([VIOLET, VIOLET, BLUE, LAV, LAV, AMBER])
        dot((x, y, -3.4 + random.uniform(-0.2, 0.2)), random.uniform(0.018, 0.06), col, random.uniform(0.5, 1.6))
    for _ in range(46):
        x, y = random.uniform(-10, 10), random.uniform(-4, 14)
        dot((x, y, -3.25), 0.085, TEAL, 1.8)
        strand([(x, y, -3.25), (x, y, -2.6 + random.uniform(0, 0.5))], TEAL, 0.008, 1.0, 0.7, taper=False)


def horizon():
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = (0, -20, 2.0)
    random.seed(13)
    for i in range(70):
        x0 = random.uniform(-13, 13)
        ph = random.uniform(0, 6.3)
        pts = []
        for k in range(161):
            t = k / 160
            y = -10 + 90 * t
            x = x0 * (1 - smooth(0, 0.85, t)) + 0.35 * math.sin(y * 0.16 + ph) * (1 - t)
            pts.append((x, y, -2.6 + 0.08 * math.sin(y * 0.5 + ph)))
        strand(pts, random.choice([VIOLET, BLUE, LAV, LAV, TEAL]), random.uniform(0.008, 0.022), random.uniform(0.8, 1.6))
    for r, a in ((2.6, 0.55), (5.0, 0.25), (8.0, 0.12)):
        ring((0, 80, -1.0), r * 1.6, 0.09, LAV, 1.0, a)
    stars(300, 30, 16)


SCENES = {"hero": hero, "ringing": ringing, "fork": fork, "gate": gate, "checks": checks, "town": town, "horizon": horizon}

for name, build in SCENES.items():
    if ONLY and name not in ONLY:
        continue
    _mats.clear()
    _balls.clear()
    scene, _ = fresh()
    build()
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    if name == "hero":
        # A second pass with only the phone screen lit, so the glow can be kept off the real screenshot.
        black, white = glow("000000"), glow("FFFFFF")
        for ob in scene.collection.objects:
            if ob.type in {"MESH", "CURVE"}:
                keep = ob.data.materials[0].name == "screen"
                ob.data.materials[0] = white if keep else black
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
        scene.render.filepath = str(OUT / "hero_mask.png")
        bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)
