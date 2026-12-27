"""Installs the zip and uses every button. blender -b -P ops.py -- zip"""
import bpy, bmesh, sys, math, os, traceback, hashlib, time
from mathutils import Vector, Matrix
def main():
    z = sys.argv[-1]; bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True); A = sys.modules['bl_ext.user_default.string_lights']; B = A.build
    C = bpy.context; sc = C.scene
    def wipe():
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    def pick(*O):
        for o in C.selected_objects: o.select_set(False)
        for o in O: o.select_set(True)
        if O: C.view_layer.objects.active = O[0]
        C.view_layer.update()
    ours = lambda: [o for o in bpy.data.objects if o.type == 'MESH' and o.strings.on]
    look = lambda o: hashlib.md5(str([tuple(round(c, 5) for c in v.co) for v in o.data.vertices]).encode()).hexdigest()
    def closed(o, what):
        b = bmesh.new(); b.from_mesh(o.data); e = sum(not x.is_manifold for x in b.edges); v = b.calc_volume(signed=True)
        # every island on its own faces outwards
        seen = set(); bad = 0
        for f in b.faces:
            if f in seen: continue
            todo, part = [f], []; seen.add(f)
            while todo:
                g = todo.pop(); part.append(g)
                for ed in g.edges:
                    for h in ed.link_faces:
                        if h not in seen: seen.add(h); todo.append(h)
            mid = sum((g.calc_center_median() for g in part), Vector()) / len(part); vol = sum(g.normal.dot(g.calc_center_median() - mid) * g.calc_area() for g in part) / 3; bad += vol < -1e-12
        b.free(); assert e == 0, (what, 'open edges', e); assert not bad, (what, 'inside out', bad)
    P = [(0, 0, 3), (2, 0, 3), (4, 1, 3.5)]
    for q in (1, 2, 3):
        for st in B.STYLES:
            wipe(); sc.strings.style = st; sc.strings.detail = q; o = A.make(C, P); closed(o, (st, q)); n = o.data['pieces']; L = o.data['length']; assert len(o.data.polygons) and all(x == x for v in o.data.vertices for x in v.co)
            if q == 2:
                want = 0 if st == 'CABLE' else math.floor(L / o.strings.spacing + 1e-6); assert n == want, (st, n, want); print(st, 'pieces', n, 'length', round(L, 2), 'faces', len(o.data.polygons)); assert len(o.data.materials) == 4 and set(p.material_index for p in o.data.polygons) <= {0, 1, 2, 3}
            # the ends hang where they were put, the bow is as deep as asked
            C.view_layer.update(); W = [o.matrix_world @ v.co for v in o.data.vertices]
            for p in (P[0], P[-1]): assert min((w - Vector(p)).length for w in W) < max(.02, o.strings.wire)
    sc.strings.detail = 2; wipe(); sc.strings.style = 'CABLE'; sc.strings.slack = .1; o = A.make(C, [(0, 0, 0), (4, 0, 0)]); low = min(v.co.z for v in o.data.vertices); assert abs(low + .4 + .006) < .002, low; o.strings.slack = 0; assert abs(min(v.co.z for v in o.data.vertices) + .006) < 1e-3; print('bow depth right')
    # steep, straight up, double points, two at one place
    for pts in ([(0, 0, 0), (0, 0, 3)], [(0, 0, 3), (0, 0, 0), (1, 0, 0)], [(0, 0, 0), (0, 0, 0), (1, 0, 1)]):
        for st in B.STYLES: wipe(); sc.strings.style = st; o = A.make(C, pts, slack=.05); assert len(o.data.polygons); closed(o, (st, pts))
    wipe(); o = A.make(C, [(0, 0, 0), (0, 0, 0)]); assert len(o.data.polygons) == 0; print('steep and double points')
    # ring: as many gaps as pieces
    wipe(); sc.strings.style = 'FLAGS'; o = A.make(C, [(0, 0, 3), (3, 0, 3), (3, 3, 3), (0, 3, 3)], True); closed(o, 'ring'); assert o.data['length'] > 12; print('ring', o.data['pieces'])
    # style change sets spacing, colours; attributes and blinking
    o.strings.style = 'BULBS'; assert abs(o.strings.spacing - .35) < 1e-6 and o.strings.colors == 'WARM'
    val = lambda n: [x.value for x in o.data.attributes[n].data]
    assert max(val(B.POWER)) > 3 and max(val(B.BLINK)) == 0; o.strings.play = 'TWINKLE'; b = [x for x in val(B.BLINK) if x]; assert b and 1 <= min(b) and max(b) < 2; o.strings.play = 'CHASE'; b = {round(x, 2) for x in val(B.BLINK) if x}; assert b == {3, 3.25, 3.5, 3.75}, b; o.strings.on_light = False; assert max(val(B.POWER)) == 0; o.strings.on_light = True; o.strings.play = 'STEADY'
    o.strings.colors = 'OWN'; o.strings.color = (0, 1, 0); c = [tuple(round(k, 2) for k in x.color[:3]) for x in o.data.attributes[B.COLOR].data]; assert (0, 1, 0) in c; print('colours and blinking')
    ma = bpy.data.materials['String Lights Light']; sc.frame_set(1); a = ma.node_tree.nodes['Speed'].outputs[0].default_value; sc.frame_set(25); d = ma.node_tree.evaluated_get(C.evaluated_depsgraph_get()).nodes['Speed'].outputs[0].default_value; assert abs(d - 25 / 48) < 1e-3, d; print('clock runs')
    # same, other, own material, plain, save
    pick(o); p2 = A.make(C, P); pick(o, p2); o.strings.style = 'GARLAND'; o.strings.slack = .3; bpy.ops.strings.same(); assert p2.strings.style == 'GARLAND' and abs(p2.strings.slack - .3) < 1e-6 and len(p2.strings.points) == 3 and not p2.strings.closed; n = look(o); bpy.ops.strings.shuffle(); assert look(o) != n
    m = bpy.data.materials.new('mine'); o.data.materials[3] = m; o.strings.size = 1.5; assert o.data.materials[3] == m
    f = os.path.join(bpy.app.tempdir, 'x.blend'); n = look(o); name = o.name; bpy.ops.wm.save_as_mainfile(filepath=f); bpy.ops.wm.open_mainfile(filepath=f); o = bpy.data.objects[name]; assert o.strings.on and look(o) == n; o.strings.size = 1; assert look(o) != n; print('same, other, own material, saved and opened')
    C2 = bpy.context; sc = C2.scene
    for x in C2.selected_objects: x.select_set(False)
    o.select_set(True); C2.view_layer.objects.active = o; bpy.ops.strings.plain(); n = look(o); o.strings.size = 2; assert look(o) == n and not o.strings.on; print('plain')
    # wind round a cone (tree), a pole, two things together
    for name, add in (('cone', lambda: bpy.ops.mesh.primitive_cone_add(radius1=.8, radius2=.05, depth=2, location=(3, 2, 1))), ('pole', lambda: bpy.ops.mesh.primitive_cylinder_add(radius=.1, depth=3, location=(0, 0, 1.5)))):
        for x in list(bpy.data.objects): bpy.data.objects.remove(x)
        add(); t = bpy.context.object; sc.strings.style = 'FAIRY'; c0 = t.location.copy(); assert bpy.ops.strings.wind(gap=.2) == {'FINISHED'}; o = bpy.context.object; assert o != t and o.strings.on and o.strings.slack == 0; closed(o, name)
        W = [o.matrix_world @ v.co for v in o.data.vertices]; R = [((w - c0).to_2d().length, w.z) for w in W]; off = [r - (.8 - .75 * h / 2 if name == 'cone' else .1) for r, h in R]; print('wind', name, 'distance from the surface', round(min(off), 3), round(max(off), 3)); assert min(off) > -.02 and max(off) < .08
    # curves and edges
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    bpy.ops.curve.primitive_bezier_circle_add(radius=2, location=(1, 0, 2)); c = bpy.context.object; c.data.bevel_depth = .3; nc = len(bpy.data.curves); assert bpy.ops.strings.along() == {'FINISHED'}; o = bpy.context.object; assert o.strings.closed and abs(o.data['length'] - 4 * math.pi) < .15, o.data['length']; assert len(bpy.data.curves) == nc
    c.select_set(True); o.select_set(False); bpy.context.view_layer.objects.active = c; c.data.splines[0].use_cyclic_u = False; bpy.ops.strings.along(); assert not bpy.context.object.strings.closed
    bpy.ops.mesh.primitive_plane_add(size=2); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); assert bpy.ops.strings.along() == {'FINISHED'}; o = bpy.context.object; assert o.strings.closed and abs(o.data['length'] - 8) < 1e-3; print('curves and edges')
    t = time.time(); o.strings.style = 'GARLAND'; a = time.time() - t; o.strings.points[2].at = (100, 0, 0); t = time.time(); B.rebuild(o); print('garland 8 m', round(a, 2), 's;', round(o.data['length']), 'm', round(time.time() - t, 2), 's', len(o.data.polygons), 'faces')
    bpy.ops.preferences.addon_disable(module='bl_ext.user_default.string_lights'); print('ALL OK')
try: main()
except Exception: traceback.print_exc(); sys.stdout.flush(); os._exit(1)
