# SPDX-License-Identifier: GPL-3.0-or-later
"""String Lights and Garlands: click from wall to wall and the lights hang."""
import math
import bpy
import gpu
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty, PointerProperty
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from . import build as B
from .chains import chains

STYLE = [("BULBS", "Bulbs", "Round bulbs in sockets, as in a beer garden"), ("FAIRY", "Fairy lights", "Many tiny lights"), ("LANTERNS", "Paper lanterns", "Round paper lanterns"),
         ("ICICLES", "Icicle lights", "Short strands that hang down, for eaves"), ("FLAGS", "Bunting", "Pointed flags"), ("GARLAND", "Fir garland", "Fir twigs with small lights"), ("CABLE", "Cable only", "A plain cable or rope")]
COLORS = [("WARM", "Warm white", ""), ("WHITE", "Cold white", ""), ("MULTI", "Christmas colours", "Red, green, blue, yellow and pink"), ("PARTY", "Party", "Strong colours, for flags and lanterns"),
          ("PASTEL", "Pastel", "Soft colours"), ("OWN", "Own colour", "")]
PLAY = [("STEADY", "Steady", ""), ("TWINKLE", "Twinkle", "Each light gets dark for a moment"), ("CHASE", "Running", "The light runs along the line")]
SKIP = {"rna_type", "name", "on", "points", "seed", "closed"}
Z = Vector((0, 0, 1))
_quiet = False


def _changed(self, _context):
    if not _quiet and isinstance(self.id_data, bpy.types.Object) and self.on:
        B.rebuild(self.id_data)


def _style_changed(self, context):
    global _quiet
    if _quiet:
        return
    _quiet = True
    try:
        self.spacing, self.wire = B.STYLES[self.style]
        if self.style in {"FLAGS", "LANTERNS"} and self.colors in {"WARM", "WHITE", "MULTI"}:
            self.colors = "PARTY"
        elif self.style not in {"FLAGS", "LANTERNS"} and self.colors in {"PARTY", "PASTEL"}:
            self.colors = "WARM"
    finally:
        _quiet = False
    _changed(self, context)


class STRINGS_point(bpy.types.PropertyGroup):
    at: FloatVectorProperty(size=3)


class STRINGS_settings(bpy.types.PropertyGroup):
    on: BoolProperty()
    points: CollectionProperty(type=STRINGS_point)
    closed: BoolProperty()
    style: EnumProperty(name="Style", items=STYLE, update=_style_changed)
    slack: FloatProperty(name="Slack", default=.08, min=0, soft_max=.4, max=2, subtype="FACTOR", update=_changed, description="How deep it hangs between two points, as a part of their distance")
    spacing: FloatProperty(name="Spacing", default=.35, min=.01, soft_max=2, max=100, unit="LENGTH", update=_changed, description="From one light or flag to the next")
    size: FloatProperty(name="Size", default=1, min=.1, soft_max=3, max=50, update=_changed, description="1 is the real size")
    wire: FloatProperty(name="Cable", default=.006, min=.0005, soft_max=.05, max=2, unit="LENGTH", precision=4, update=_changed, description="Thickness of the cable")
    colors: EnumProperty(name="Colours", items=COLORS, update=_changed)
    color: FloatVectorProperty(name="Own colour", subtype="COLOR", size=3, default=(1, .1, .3), min=0, max=1, update=_changed)
    wire_color: FloatVectorProperty(name="Cable colour", subtype="COLOR", size=3, default=(.012, .014, .012), min=0, max=1, update=_changed)
    on_light: BoolProperty(name="Lights on", default=True, update=_changed)
    power: FloatProperty(name="Brightness", default=4, min=0, soft_max=100, max=10000, update=_changed)
    play: EnumProperty(name="Play", items=PLAY, update=_changed)
    mess: FloatProperty(name="Untidy", default=.5, min=0, max=1, subtype="FACTOR", update=_changed, description="How differently the pieces hang")
    seed: IntProperty(name="Seed", default=1, min=0, update=_changed)
    detail: IntProperty(name="Detail", default=2, min=1, max=3, update=_changed, description="1 for the background, 3 for close-ups")


def current(context):
    ob = context.object
    return ob if ob and ob.type == "MESH" and ob.strings.on else None


def lines(context):
    return [o for o in context.selected_objects if o.type == "MESH" and o.strings.on]


def _object_mode(context):
    if context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")


def _select(context, obs):
    for o in context.selected_objects:
        o.select_set(False)
    for o in obs:
        if o.visible_get():
            o.select_set(True)
            context.view_layer.objects.active = o


def copy_settings(src, s):
    global _quiet
    _quiet = True
    try:
        for k in s.bl_rna.properties.keys():
            if k not in SKIP:
                setattr(s, k, getattr(src, k))
    finally:
        _quiet = False


def set_points(ob, pts, closed=False):
    """World points. The origin goes to the first one."""
    global _quiet
    ob.location = pts[0]
    s = ob.strings
    s.points.clear()
    for p in pts:
        s.points.add().at = Vector(p) - Vector(pts[0])
    s.closed = closed
    B.rebuild(ob)


def make(context, pts, closed=False, slack=None, src=None):
    global _quiet
    src = src or (current(context) or context.scene).strings
    ob = bpy.data.objects.new("String Lights", bpy.data.meshes.new("String Lights"))
    context.collection.objects.link(ob)
    s = ob.strings
    copy_settings(src, s)
    _quiet = True
    try:
        s.seed = context.scene.strings.seed
        context.scene.strings.seed += 1
        if slack is not None:
            s.slack = slack
    finally:
        _quiet = False
    s.on = True
    for name in B.MATS:
        ob.data.materials.append(B.material(name))
    set_points(ob, pts, closed)
    return ob


def ours(ob):
    return ob.type == "MESH" and ob.original.strings.on


def _hit(context, region, rv3d, xy):
    """(point, normal, corners of the face) under the mouse, or None. Our lines are looked through."""
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, xy)
    start = view3d_utils.region_2d_to_origin_3d(region, rv3d, xy)
    deps = context.evaluated_depsgraph_get()
    for _ in range(100):
        ok, p, n, face, ob, m = context.scene.ray_cast(deps, start, d)
        if not ok:
            return None
        if not ours(ob):
            n = n.normalized() if n.dot(d) < 0 else -n.normalized()
            me = ob.data
            return p, n, [m @ me.vertices[i].co for i in me.polygons[face].vertices] if ob.type == "MESH" and 0 <= face < len(me.polygons) else []
        start = p + d * .001
    return None


def under_mouse(context, region, rv3d, xy, gap):
    """Place for the line under the mouse: a little in front of the surface, corners of faces close to the mouse first. None in the empty sky."""
    first = _hit(context, region, rv3d, xy)
    hits = [first] + [_hit(context, region, rv3d, xy + Vector((8 * x, 8 * y))) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    near = []
    for h in hits:
        for v in h[2] if h else ():
            q = view3d_utils.location_3d_to_region_2d(region, rv3d, v)
            if q and (q - xy).length < 10:
                near.append(((q - xy).length, v, h[1]))
    if near:
        _, v, n = min(near, key=lambda t: t[0])
        return v + n * gap
    return first[0] + first[1] * gap if first else None


class STRINGS_OT_hang(bpy.types.Operator):
    bl_idname = "strings.hang"
    bl_label = "Hang by Clicking"
    bl_description = "Click from point to point, on walls, roofs, trees or poles. The line hangs between them"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == "VIEW_3D"

    def invoke(self, context, _event):
        _object_mode(context)
        self.area = context.area
        self.src = (current(context) or context.scene).strings
        # The active object may be changed by undo or removed: keep its settings in the scene
        if self.src != context.scene.strings:
            copy_settings(self.src, context.scene.strings)
            self.src = context.scene.strings
        self.pts, self.hover, self.ob, self.made = [], None, None, []
        self.lines = bpy.types.SpaceView3D.draw_handler_add(self._draw, (context,), "WINDOW", "POST_PIXEL")
        context.window.cursor_modal_set("CROSSHAIR")
        self._text()
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _text(self):
        self.area.header_text_set("Click where it hangs   |   Backspace: one point back   |   Space: begin a new line   |   Enter or right click: done   |   Esc: cancel")

    def _draw(self, context):
        if context.area != self.area:
            return
        def flat(p):
            q = view3d_utils.location_3d_to_region_2d(context.region, context.region_data, p)
            return (q.x, q.y, 0) if q else None
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        shader.bind()

        def dot(p, size, colour):
            c = flat(p)
            if c:
                ring = [(c[0] + size * math.cos(a), c[1] + size * math.sin(a), 0) for a in (math.tau * i / 16 for i in range(16))]
                shader.uniform_float("color", colour)
                batch_for_shader(shader, "TRIS", {"pos": [q for i in range(16) for q in (c, ring[i], ring[(i + 1) % 16])]}).draw(shader)
        for p in self.pts:
            dot(p, 5, (1, .55, .1, 1))
        if self.hover is not None:
            dot(self.hover, 5, (1, 1, 1, .9))
            if self.pts:
                way = [flat(p) for p in B.path([self.pts[-1], self.hover], self.src.slack)]
                if all(way) and len(way) > 1:
                    gpu.state.line_width_set(2)
                    shader.uniform_float("color", (1, .55, .1, 1))
                    batch_for_shader(shader, "LINES", {"pos": [q for a, b in zip(way, way[1:]) for q in (a, b)]}).draw(shader)
                    gpu.state.line_width_set(1)
        gpu.state.blend_set("NONE")

    def _show(self, context, closed=False):
        if len(self.pts) < 2:
            self._drop()
        elif self.ob is None:
            self.ob = make(context, self.pts, closed, src=self.src)
        else:
            set_points(self.ob, self.pts, closed)

    def _drop(self):
        if self.ob:
            me = self.ob.data
            bpy.data.objects.remove(self.ob)
            bpy.data.meshes.remove(me)
            self.ob = None

    def cancel(self, context):
        self._end(context, False)

    def _keep(self):
        if self.ob:
            self.made.append(self.ob)
        self.ob, self.pts = None, []

    def _end(self, context, keep):
        bpy.types.SpaceView3D.draw_handler_remove(self.lines, "WINDOW")
        context.window.cursor_modal_restore()
        self.area.header_text_set(None)
        self.area.tag_redraw()
        if keep:
            self._keep()
        else:
            self._drop()
            while self.made:
                self.ob = self.made.pop()
                self._drop()
        if not self.made:
            return {"CANCELLED"}
        _select(context, [self.made[-1]])
        return {"FINISHED"}

    def modal(self, context, event):
        press = event.value in {"PRESS", "DOUBLE_CLICK"}
        if press and event.type == "ESC":
            return self._end(context, False)
        if press and event.type in {"RIGHTMOUSE", "RET", "NUMPAD_ENTER"}:
            return self._end(context, True)
        if press and event.type == "SPACE":
            self._keep()
            self.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if press and (event.type == "BACK_SPACE" or (event.type == "Z" and (event.ctrl or event.oskey))):
            if self.pts:
                self.pts.pop()
                self._show(context)
                self.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type not in {"LEFTMOUSE", "MOUSEMOVE"} or self.area.spaces.active.type != "VIEW_3D":
            return {"PASS_THROUGH"}
        x, y = event.mouse_x, event.mouse_y
        region = next(r for r in self.area.regions if r.type == "WINDOW")
        rv3d = self.area.spaces.active.region_3d
        xy = Vector((x - region.x, y - region.y))
        inside = [r.type for r in self.area.regions if r.width > 1 and r.height > 1 and r.x <= x < r.x + r.width and r.y <= y < r.y + r.height] == ["WINDOW"]
        first = view3d_utils.location_3d_to_region_2d(region, rv3d, self.pts[0]) if len(self.pts) > 2 else None
        ring = first is not None and (first - xy).length < 10
        if event.type == "MOUSEMOVE":
            self.hover = None if not inside else self.pts[0].copy() if ring else self._spot(context, region, rv3d, xy)
            self.area.tag_redraw()
            return {"PASS_THROUGH"}
        if not press or not inside:
            return {"PASS_THROUGH"}
        if ring:
            self._show(context, True)
            self._keep()
        else:
            p = self._spot(context, region, rv3d, xy)
            if p is None:
                self.report({"WARNING"}, "Nothing there to hang it on. Click on an object")
            elif not self.pts or (p - self.pts[-1]).length > .01:
                self.pts.append(p)
                self._show(context)
        self.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def _spot(self, context, region, rv3d, xy):
        s = self.src
        return under_mouse(context, region, rv3d, xy, s.wire * .5 + {"BULBS": .035, "LANTERNS": .16, "GARLAND": .05}.get(s.style, .01) * s.size)


class STRINGS_OT_along(bpy.types.Operator):
    bl_idname = "strings.along"
    bl_label = "Along Curves or Edges"
    bl_description = "Along the selected curves, or the selected edges in Edit Mode. The line follows them without slack"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "EDIT_MESH" or (context.mode == "OBJECT" and any(o.type == "CURVE" for o in context.selected_objects))

    def execute(self, context):
        src = (current(context) or context.scene).strings
        found = []
        if context.mode == "EDIT_MESH":
            obs = list(context.objects_in_mode)
            bpy.ops.object.mode_set(mode="OBJECT")
            for ob in obs:
                if ours(ob):
                    continue
                V = ob.data.vertices
                for part, closed in chains([tuple(e.vertices) for e in ob.data.edges if e.select]):
                    found.append(([ob.matrix_world @ V[i].co for i in part], closed))
        else:
            for ob in [o for o in context.selected_objects if o.type == "CURVE"]:
                # Only the line itself, without its thickness
                cu = ob.data.copy()
                cu.bevel_depth = cu.extrude = cu.offset = 0
                cu.bevel_mode, cu.bevel_object, cu.taper_object, cu.fill_mode = "ROUND", None, None, "FULL" if cu.dimensions == "3D" else "NONE"
                cu.dimensions, keep = "3D", cu.dimensions
                tmp = bpy.data.objects.new("tmp", cu)
                me = tmp.to_mesh()
                V = [ob.matrix_world @ v.co for v in me.vertices]
                for part, closed in chains([tuple(e.vertices) for e in me.edges]):
                    found.append(([V[i] for i in part], closed))
                tmp.to_mesh_clear()
                bpy.data.objects.remove(tmp)
                bpy.data.curves.remove(cu)
        made = [make(context, pts, closed and len(pts) > 2, 0, src) for pts, closed in found if len(pts) > 1]
        if not made:
            self.report({"WARNING"}, "Select a curve, or edges in Edit Mode")
            return {"CANCELLED"}
        _select(context, made)
        return {"FINISHED"}


class STRINGS_OT_wind(bpy.types.Operator):
    bl_idname = "strings.wind"
    bl_label = "Wind Around Selected"
    bl_description = "Winds a line around the selected objects from bottom to top: trees, poles, columns"
    bl_options = {"REGISTER", "UNDO"}
    gap: FloatProperty(name="Between turns", default=.3, min=.02, soft_max=2, unit="LENGTH")
    low: FloatProperty(name="Start", default=.05, min=0, max=1, subtype="FACTOR", description="Part of the height where it starts")
    high: FloatProperty(name="End", default=.97, min=0, max=1, subtype="FACTOR")

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and any(o.type == "MESH" and not o.strings.on for o in context.selected_objects)

    def execute(self, context):
        src = (current(context) or context.scene).strings
        obs = {o for o in context.selected_objects if o.type == "MESH" and not o.strings.on}
        deps = context.evaluated_depsgraph_get()
        P = [o.matrix_world @ Vector(c) for o in obs for c in o.evaluated_get(deps).bound_box]
        lo, hi = [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]
        mid = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0))
        far = math.hypot(hi[0] - lo[0], hi[1] - lo[1]) / 2 + .1
        tall = (hi[2] - lo[2]) * (self.high - self.low)
        turns = tall / self.gap
        if tall <= 0 or turns > 300:
            self.report({"WARNING"}, "Too many turns. Make the distance between them larger")
            return {"CANCELLED"}
        n = max(2, int(turns * 28))
        away = src.wire * .5 + (.02 if src.style == "GARLAND" else .006) * src.size
        pts = []
        for i in range(n + 1):
            a, z = math.tau * turns * i / n, lo[2] + (hi[2] - lo[2]) * self.low + tall * i / n
            out = Vector((math.cos(a), math.sin(a), 0))
            start, reach = mid + out * far + Z * z, far
            while reach > 1e-4:
                ok, p, _, _, ob, _ = context.scene.ray_cast(deps, start, -out, distance=reach)
                if not ok:
                    break
                if ob.original in obs:
                    pts.append(p + out * away)
                    break
                reach -= (p - start).length + 1e-3
                start = p - out * 1e-3
        # Where branches have gaps the line stays outside, as a real one would
        if len(pts) < 3:
            self.report({"WARNING"}, "Nothing to wind around")
            return {"CANCELLED"}
        smooth = []
        for i, p in enumerate(pts):
            near = [(q - mid).to_2d().length for q in pts[max(0, i - 3):i + 4]]
            r = max((p - mid).to_2d().length, sum(near) / len(near))
            d = (p - mid).to_2d().normalized()
            smooth.append(Vector((mid.x + d.x * r, mid.y + d.y * r, p.z)))
        _select(context, [make(context, smooth, False, 0, src)])
        return {"FINISHED"}


class STRINGS_OT_shuffle(bpy.types.Operator):
    bl_idname = "strings.shuffle"
    bl_label = "Hang Differently"
    bl_description = "Other angles, lengths and colours of the pieces of all selected lines"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(lines(context))

    def execute(self, context):
        for ob in lines(context):
            ob.strings.seed += 101
        return {"FINISHED"}


class STRINGS_OT_same(bpy.types.Operator):
    bl_idname = "strings.same"
    bl_label = "Same for All Selected"
    bl_description = "Gives the settings of the active line to the other selected ones"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and current(context) is not None and len(lines(context)) > 1

    def execute(self, context):
        src = current(context)
        for ob in lines(context):
            if ob != src:
                copy_settings(src.strings, ob.strings)
                B.rebuild(ob)
        return {"FINISHED"}


class STRINGS_OT_plain(bpy.types.Operator):
    bl_idname = "strings.plain"
    bl_label = "Make Plain Mesh"
    bl_description = "Ends the settings, so that you can model on by hand"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(lines(context))

    def execute(self, context):
        for ob in lines(context):
            ob.strings.on = False
        return {"FINISHED"}


class STRINGS_PT_main(bpy.types.Panel):
    bl_label = "String Lights and Garlands"
    bl_idname = "STRINGS_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Lights"

    def draw(self, context):
        lay = self.layout
        ob = current(context)
        col = lay.column(align=True)
        col.scale_y = 1.3
        col.operator("strings.hang", icon="ADD")
        col.operator("strings.wind", icon="FORCE_VORTEX")
        col.operator("strings.along", icon="CURVE_DATA")
        s = (ob or context.scene).strings
        lay.label(text=f"Settings of {ob.name}" if ob else "Settings for the next one", icon="OBJECT_DATA" if ob else "SETTINGS")
        col = lay.column()
        col.use_property_split = True
        col.use_property_decorate = False
        col.prop(s, "style")
        col.prop(s, "slack")
        if s.style != "CABLE":
            col.prop(s, "spacing")
            col.prop(s, "size")
            col.prop(s, "colors")
            if s.colors == "OWN":
                col.prop(s, "color")
        col.prop(s, "wire")
        col.prop(s, "wire_color")
        if s.style not in {"FLAGS", "CABLE"}:
            col.prop(s, "on_light")
            sub = col.column()
            sub.active = s.on_light
            sub.prop(s, "power")
            sub.prop(s, "play")
        col.prop(s, "mess")
        col.prop(s, "detail")
        if ob:
            col.prop(s, "seed")
            unit = context.scene.unit_settings
            long = bpy.utils.units.to_string(unit.system, "LENGTH", ob.data.get("length", 0) * unit.scale_length, precision=3) if unit.system != "NONE" else f"{ob.data.get('length', 0):.2f}"
            lay.label(text=f"{long} long" + (f", {ob.data.get('pieces', 0)} pieces" if s.style != "CABLE" else ""))
            col = lay.column(align=True)
            col.operator("strings.shuffle", icon="FILE_REFRESH")
            col.operator("strings.same", icon="DUPLICATE")
            col.operator("strings.plain", icon="MESH_DATA")


CLASSES = (STRINGS_point, STRINGS_settings, STRINGS_OT_hang, STRINGS_OT_along, STRINGS_OT_wind, STRINGS_OT_shuffle, STRINGS_OT_same, STRINGS_OT_plain, STRINGS_PT_main)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Object.strings = PointerProperty(type=STRINGS_settings)
    bpy.types.Scene.strings = PointerProperty(type=STRINGS_settings)


def unregister():
    del bpy.types.Scene.strings
    del bpy.types.Object.strings
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
