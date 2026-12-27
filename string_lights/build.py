# SPDX-License-Identifier: GPL-3.0-or-later
"""Makes the mesh of one line: the wire and what hangs on it."""
import math
import random
import bpy
from mathutils import Matrix, Vector

Z = Vector((0, 0, 1))
COLOR, POWER, BLINK = "String Color", "String Power", "String Blink"
MATS = ("Wire", "Light", "Cloth", "Green")
# Distance between two pieces, thickness of the wire
STYLES = {"BULBS": (.35, .006), "FAIRY": (.1, .002), "LANTERNS": (.9, .003), "FLAGS": (.24, .004), "GARLAND": (.12, .008), "ICICLES": (.14, .003), "CABLE": (1, .012)}
WARM, WHITE = (1, .43, .085), (.72, .84, 1)
MULTI = [(1, .06, .03), (.05, .75, .12), (.06, .20, 1), (1, .50, .03), (.95, .08, .50)]
PARTY = [(.80, .06, .05), (.95, .55, .04), (.05, .38, .22), (.03, .22, .52), (.90, .84, .72)]
PASTEL = [(.90, .45, .45), (.95, .74, .42), (.50, .74, .60), (.42, .62, .82), (.75, .55, .78)]
LIMIT = 20000


def path(points, slack, closed=False):
    """The line with its hanging bows, as dense points."""
    pts = [Vector(p) for p in points]
    if closed and len(pts) > 2:
        pts.append(pts[0].copy())
    out = pts[:1]
    for a, b in zip(pts, pts[1:]):
        d = b - a
        if d.length < 1e-6:
            continue
        drop = slack * d.length
        n = 1 if drop < 1e-5 else max(8, min(40, int(d.length * 8)))
        for i in range(1, n + 1):
            t = i / n
            out.append(a + d * t - Z * (4 * drop * t * (1 - t)))
    return out


class _Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.s, self.c, self.p, self.b = [], [], [], [], [], [], []

    def add(self, verts, faces, mat, color, power=0.0, blink=0.0, smooth=True):
        n = len(self.v)
        self.v += verts
        self.f += [tuple(i + n for i in f) for f in faces]
        self.m += [mat] * len(faces)
        self.s += [smooth] * len(faces)
        self.c += [(*color, 1)] * len(verts)
        self.p += [power] * len(verts)
        self.b += [blink] * len(verts)


def tube(pts, r, sides):
    """Closed tube along points."""
    pts = [p for i, p in enumerate(pts) if i == 0 or (p - pts[i - 1]).length > 1e-6]
    if len(pts) < 2:
        return [], []
    V, F = [], []
    side = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        d = d.normalized() if d.length > 1e-9 else (pts[i] - pts[i - 1]).normalized()
        if side is None:
            side = d.cross(Z if abs(d.z) < .95 else Vector((1, 0, 0))).normalized()
        else:
            q = side - d * side.dot(d)
            side = q.normalized() if q.length > 1e-6 else d.orthogonal().normalized()
        up = d.cross(side)
        V += [p + (side * math.cos(a) + up * math.sin(a)) * r for a in (math.tau * k / sides for k in range(sides))]
    for i in range(len(pts) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            F.append((i * sides + k, i * sides + j, (i + 1) * sides + j, (i + 1) * sides + k))
    F.append(tuple(range(sides))[::-1])
    F.append(tuple(range((len(pts) - 1) * sides, len(pts) * sides)))
    return V, F


def lathe(profile, n):
    """Round body from (radius, z), top to bottom. Ends with radius 0 become points."""
    V, F, rings = [], [], []
    for r, z in profile:
        if r < 1e-9:
            rings.append([len(V)])
            V.append(Vector((0, 0, z)))
        else:
            rings.append(list(range(len(V), len(V) + n)))
            V += [Vector((r * math.cos(a), r * math.sin(a), z)) for a in (math.tau * k / n for k in range(n))]
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            if len(a) == 1:
                F.append((a[0], b[k], b[j]))
            elif len(b) == 1:
                F.append((a[k], b[0], a[j]))
            else:
                F.append((a[k], b[k], b[j], a[j]))
    if len(rings[0]) > 1:
        F.append(tuple(rings[0]))
    if len(rings[-1]) > 1:
        F.append(tuple(rings[-1])[::-1])
    return V, F


def _bodies(q):
    n = {1: 6, 2: 12, 3: 20}[q]
    big = {1: 12, 2: 24, 3: 36}[q]
    return {
        "socket": lathe([(.012, .012), (.016, .004), (.016, -.034), (.013, -.040)], n),
        "bulb": lathe([(.012, -.036), (.016, -.050), (.026, -.070), (.030, -.088), (.027, -.105), (.016, -.118), (0, -.123)] if q < 3 else [(.012, -.036), (.0135, -.044), (.017, -.053), (.0215, -.062), (.0258, -.071), (.0288, -.080), (.030, -.089), (.0292, -.098), (.0265, -.107), (.0215, -.115), (.0145, -.1205), (.007, -.1232), (0, -.124)], n),
        "tiny": lathe([(0, .008), (.0045, .003), (.0055, -.004), (.004, -.012), (0, -.016)], max(4, n // 2)),
        "lantern": lathe([(.05, .125)] + [(.15 * math.cos(a) * (1 + (.03 if i % 2 else -.02) * (q > 1)), .135 * math.sin(a)) for i, a in enumerate(math.radians(d) for d in ((60, 30, 0, -30, -60) if q == 1 else range(66, -67, -12)))] + [(.05, -.125)], big),
        "cap": lathe([(.052, .136), (.052, .122)], big),
        "foot": lathe([(.052, -.122), (.052, -.134)], big),
    }


class _Along:
    """Places at a distance along the line."""
    def __init__(self, pts):
        self.pts, self.at = pts, [0.0]
        for a, b in zip(pts, pts[1:]):
            self.at.append(self.at[-1] + (b - a).length)
        self.length, self.i = self.at[-1], 0

    def __call__(self, d):
        while self.i < len(self.pts) - 2 and self.at[self.i + 1] < d:
            self.i += 1
        while self.i > 0 and self.at[self.i] > d:
            self.i -= 1
        a, b = self.pts[self.i], self.pts[self.i + 1]
        w = self.at[self.i + 1] - self.at[self.i]
        return a.lerp(b, max(0, min(1, (d - self.at[self.i]) / w)) if w > 1e-9 else 0), (b - a).normalized()


def _tilt(r, much):
    return Matrix.Rotation(r.uniform(0, math.tau), 3, "Z") @ Matrix.Rotation(r.gauss(0, 1) * much, 3, "X") @ Matrix.Rotation(r.uniform(0, math.tau), 3, "Z")


def fill(s, points):
    """(mesh data, number of pieces, length)."""
    M = _Mesh()
    r = random.Random(s.seed)
    pts = path(points, s.slack, s.closed)
    if len(pts) < 2:
        return M, 0, 0
    line = _Along(pts)
    q, k = s.detail, s.size
    sides = {1: 3, 2: 5, 3: 8}[q]
    wire = tuple(s.wire_color)
    M.add(*tube(pts, s.wire * .5, sides), 0, wire)
    B = _bodies(q)
    tones = {"WARM": [WARM], "WHITE": [WHITE], "MULTI": MULTI, "PARTY": PARTY, "PASTEL": PASTEL, "OWN": [tuple(s.color)]}[s.colors]
    power = s.power if s.on_light else 0

    def put(name, m, mat, color, glow=0.0, blink=0.0, smooth=True):
        V, F = B[name]
        M.add([m @ v for v in V], F, mat, color, glow, blink, smooth)

    def when(i, total):
        """0: steady, else the time at which it is dark, 1..2 twinkles and 3..4 runs along the line."""
        if s.play == "TWINKLE":
            return 1 + r.random() * .999
        if s.play == "CHASE":
            return 3 + (i % 4) / 4
        return 0.0
    count = 0
    n = int(min(LIMIT, max(1, math.floor(line.length / s.spacing + 1e-6)))) if s.style != "CABLE" else 0
    first = (line.length - (n - 1) * s.spacing) / 2 if n else 0
    # A closed ring has no ends
    step = s.spacing
    if s.closed and n:
        step, first = line.length / n, 0
    for i in range(n):
        p, d = line(first + step * i)
        tone = tones[i % len(tones)]
        scale = Matrix.Scale(k, 4)
        if s.style == "BULBS":
            m = Matrix.Translation(p - Z * s.wire * .4) @ _tilt(r, .10 * s.mess).to_4x4() @ scale
            put("socket", m, 0, wire)
            put("bulb", m, 1, tone, power, when(i, n))
        elif s.style == "FAIRY":
            put("tiny", Matrix.Translation(p) @ _tilt(r, .3 + 1.2 * s.mess).to_4x4() @ scale, 1, tone, power * 1.5, when(i, n))
        elif s.style == "LANTERNS":
            grow = k * (1 + r.uniform(-.3, .3) * s.mess)
            drop = (.05 + r.random() * .25 * s.mess) * k
            c = p - Z * (drop + .136 * grow)
            m = Matrix.Translation(c) @ _tilt(r, .04 * s.mess).to_4x4() @ Matrix.Scale(grow, 4)
            top = m @ Vector((0, 0, .13))
            M.add(*tube([p, top], max(.0008, s.wire * .3), 3), 0, wire)
            put("lantern", m, 1, tone, power * .18, when(i, n))
            put("cap", m, 0, wire)
            put("foot", m, 0, wire)
        elif s.style == "FLAGS":
            _flag(M, line, first + step * i, k, tone, r, s, q)
        elif s.style == "ICICLES":
            _icicle(M, B, p, k, tones, r, s, power, when, i, wire)
        elif s.style == "GARLAND":
            put("tiny", Matrix.Translation(p + _ring(d, r) * .06 * k) @ _tilt(r, 1).to_4x4() @ Matrix.Scale(k * 1.2, 4), 1, tone, power * 1.5, when(i, n))
        count += 1
    if s.style == "GARLAND":
        _needles(M, line, k, r, s, q)
    return M, count, line.length


def _ring(d, r):
    a = r.uniform(0, math.tau)
    x = d.orthogonal().normalized()
    return x * math.cos(a) + d.cross(x) * math.sin(a)


def _flag(M, line, at, k, tone, r, s, q):
    """A pointed flag sewn to the line, bent a little by the wind."""
    w, h, t = .20 * k, .26 * k, .0012 * k
    a, _ = line(max(0, min(line.length, at - w / 2)))
    b, _ = line(max(0, min(line.length, at + w / 2)))
    x = b - a
    if x.length < 1e-6:
        return
    flat = Vector((x.x, x.y, 0))
    out = Z.cross(flat).normalized() if flat.length > 1e-6 else Vector((0, 1, 0))
    blow = r.gauss(0, .16) * s.mess
    curl = r.gauss(0, .10) * s.mess
    rows = {1: 1, 2: 4, 3: 8}[q]
    V = []
    for face in (1, -1):
        for i in range(rows + 1):
            f = i / rows
            half = (1 - f) * .5 + .012 * f
            for u in (-half, 0, half):
                V.append(a.lerp(b, .5 + u) - Z * h * f * math.cos(blow) + out * (h * math.sin(blow) * f + curl * h * f * (1 - (2 * u) ** 2) * math.sin(f * 3) + t * face * .5))
    m = 3 * (rows + 1)
    F = []
    for i in range(rows):
        for j in range(2):
            c = i * 3 + j
            F.append((c, c + 1, c + 4, c + 3))
            F.append((m + c, m + c + 3, m + c + 4, m + c + 1))
    edge = [0, 1, 2] + [3 * i + 2 for i in range(1, rows + 1)] + [3 * rows + 1] + [3 * i for i in range(rows, 0, -1)]
    for c, e in zip(edge, edge[1:] + edge[:1]):
        F.append((c, m + c, m + e, e))
    M.add(V, F, 2, tone)


def _icicle(M, B, p, k, tones, r, s, power, when, i, wire):
    """A strand that hangs down with small lights."""
    long = k * (.08 + .52 * (r.random() if s.mess > 0 else .5) * (.4 + .6 * abs(math.sin(i * 1.7))))
    M.add(*tube([p, p - Z * long], max(.0008, s.wire * .35), 3), 0, wire)
    n = max(1, int(long / (.07 * k)))
    V, F = B["tiny"]
    for j in range(n):
        m = Matrix.Translation(p - Z * long * (j + 1) / n) @ _tilt(r, .6 * s.mess).to_4x4() @ Matrix.Scale(k, 4)
        M.add([m @ v for v in V], F, 1, tones[(i + j) % len(tones)], power * 1.5, when(i + j, n))


def _needles(M, line, k, r, s, q):
    """Fir twigs: short stems all round, each with flat needles."""
    gap = {1: .022, 2: .009, 3: .006}[q] * max(k, .2)
    n = min(LIMIT, int(line.length / gap))
    V, F, C = [], [], []
    for i in range(n):
        p, d = line((i + .5) * line.length / n)
        way = (_ring(d, r) + d * r.uniform(.3, 1.0)).normalized()
        far = k * r.uniform(.055, .115)
        green = r.uniform(.55, 1.25)
        for j in range(5):
            root = p + way * far * j / 5.5
            turn = _ring(way, r)
            tip = root + (way * .8 + turn * (.75 if j < 4 else .1)).normalized() * k * r.uniform(.035, .055)
            wide = way.cross(turn).normalized() * k * .0065
            c = len(V)
            thick = (tip - root).cross(wide).normalized() * k * .0015
            V += [root - wide, root + wide, root + thick, tip]
            F += [(c, c + 2, c + 1), (c, c + 1, c + 3), (c + 1, c + 2, c + 3), (c + 2, c, c + 3)]
            C += [(.02 * green, .105 * green, .026 * green, 1)] * 4
    M.v, base = M.v + V, len(M.v)
    M.f += [tuple(i + base for i in f) for f in F]
    M.m += [3] * len(F)
    M.s += [False] * len(F)
    M.c += C
    M.p += [0.0] * len(V)
    M.b += [0.0] * len(V)


def rebuild(ob):
    s = ob.strings
    M, count, length = fill(s, [p.at for p in s.points])
    me = ob.data
    me.clear_geometry()
    me.from_pydata(M.v, [], M.f)
    me.polygons.foreach_set("material_index", M.m)
    me.polygons.foreach_set("use_smooth", M.s)
    for name, kind, data, key in ((COLOR, "FLOAT_COLOR", [x for c in M.c for x in c], "color"), (POWER, "FLOAT", M.p, "value"), (BLINK, "FLOAT", M.b, "value")):
        me.attributes.new(name, kind, "POINT").data.foreach_set(key, data)
    me.update()
    me["pieces"], me["length"] = count, length


def material(kind):
    name = "String Lights " + kind
    ma = bpy.data.materials.get(name)
    if ma and ma.get("strings"):
        return ma
    ma = bpy.data.materials.new(name)
    ma["strings"] = 1
    if bpy.app.version < (5, 0, 0):
        ma.use_nodes = True
    ma.diffuse_color = {"Wire": (.02, .02, .02, 1), "Light": (1, .7, .35, 1), "Cloth": (.8, .2, .1, 1), "Green": (.03, .14, .04, 1)}[kind]
    T = ma.node_tree
    N, L = T.nodes, T.links
    bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    tone = N.new("ShaderNodeAttribute")
    tone.attribute_name, tone.location = COLOR, (-900, 200)
    L.new(tone.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = {"Wire": .45, "Light": .45, "Cloth": .85, "Green": .6}[kind]
    if kind != "Light":
        return ma

    def attr(n, y):
        a = N.new("ShaderNodeAttribute")
        a.attribute_name, a.location = n, (-900, y)
        return a.outputs["Fac"]

    def math_(op, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                L.new(x, n.inputs[i])
        n.location = (-650, -300)
        return n.outputs[0]
    clock = N.new("ShaderNodeValue")
    clock.name = clock.label = "Speed"
    clock.location = (-1300, -300)
    # A plain expression: Blender runs it without asking for permission
    drive = clock.outputs[0].driver_add("default_value").driver
    drive.type, drive.expression = "SCRIPTED", "frame / 48"
    b = attr(BLINK, -200)
    phase = math_("FRACT", b)
    turn = math_("FRACT", math_("ADD", clock.outputs[0], phase))
    # Twinkle: a short dip. Chase: one of four lamps is on
    dip = math_("ADD", .08, math_("MULTIPLY", math_("ABSOLUTE", math_("SUBTRACT", turn, .5)), 1.84))
    run = math_("ADD", .04, math_("MULTIPLY", math_("LESS_THAN", turn, .5), .96))
    chase = math_("GREATER_THAN", b, 2.5)
    twinkle = math_("SUBTRACT", math_("GREATER_THAN", b, .5), chase)
    steady = math_("SUBTRACT", 1, math_("ADD", chase, twinkle))
    level = math_("ADD", steady, math_("ADD", math_("MULTIPLY", twinkle, dip), math_("MULTIPLY", chase, run)))
    L.new(tone.outputs["Color"], bsdf.inputs["Emission Color"])
    L.new(math_("MULTIPLY", attr(POWER, 0), level), bsdf.inputs["Emission Strength"])
    return ma
