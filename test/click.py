"""Real mouse clicks. blender --factory-startup --enable-event-simulate -p 50 50 1100 750 -P click.py -- outdir"""
import bpy, sys, traceback, os
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import string_lights as A; A.register()
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.filepaths.temporary_directory = out  # keeps the owner's recovery file
log = open(os.path.join(out, 'click.txt'), 'w'); say = lambda *a: (print(*a, file=log), log.flush())
R = lambda: [o for o in bpy.data.objects if o.strings.on]
def run():
    w = bpy.context.window_manager.windows[0]; a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); r = next(r for r in a.regions if r.type == 'WINDOW')
    from bpy_extras.view3d_utils import location_3d_to_region_2d as L
    ctx = lambda: bpy.context.temp_override(window=w, area=a, region=r)
    def at(p): q = L(r, a.spaces.active.region_3d, Vector(p)); return int(r.x + q.x), int(r.y + q.y)
    def send(t, x, y, **k): w.event_simulate(t, 'PRESS', x=x, y=y, **k); yield; w.event_simulate(t, 'RELEASE', x=x, y=y, **k); yield; yield
    def click(p): x, y = at(p); w.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y); yield; yield from send('LEFTMOUSE', x, y)
    with ctx():
        bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
        for x in (-2, 2): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 1)); bpy.context.object.scale = (.3, 2, 2)
        rv = a.spaces.active.region_3d; rv.view_perspective = 'PERSP'; rv.view_location = (0, 0, 1); rv.view_distance = 7; rv.view_rotation = (Vector((0, 0, 0)) - Vector((.6, -3, 1.2))).to_track_quat('-Z', 'Y'); bpy.ops.ed.undo_push(message='scene')
    yield; yield
    Q = [(-2, -1, 1.5), (2, -1, 1.5), (2, -1, .6), (-2, -1, .6)]; mid = at((0, 0, 3.2))
    with ctx(): bpy.ops.strings.hang('INVOKE_DEFAULT')
    yield; yield from click(Q[0]); assert not R(); yield from click(Q[1]); assert len(R()) == 1; o = R()[0]; gap = .035 + .003; P = [o.matrix_world @ Vector(p.at) for p in o.strings.points]; say([[round(c, 2) for c in p] for p in P]); assert all(abs(p.y + 1 + gap) < .005 and abs(p.z - 1.5) < .03 for p in P)
    x, y = at(Q[2]); w.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y); yield; yield
    with ctx(): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'preview.png'))
    yield from click(Q[2]); assert len(o.strings.points) == 3; yield from send('BACK_SPACE', *mid); assert len(o.strings.points) == 2; say('backspace')
    yield from send('LEFTMOUSE', *mid); assert len(o.strings.points) == 2; say('empty sky ignored')
    yield from click(Q[2]); yield from click(Q[3]); assert len(o.strings.points) == 4; yield from click(P[0]); assert o.strings.closed and len(o.strings.points) == 4; say('ring closed')
    yield from click(Q[2]); yield from click(Q[3]); assert len(R()) == 2; yield from send('SPACE', *mid); yield from click((-2, -1, 1)); yield from click((2, -1, 1)); assert len(R()) == 3; say('new line with space')
    with ctx(): bpy.ops.screen.screenshot(filepath=os.path.join(out, 'click.png'))
    yield; yield from send('RET', *mid); yield; assert bpy.context.object in R() and len(R()) == 3
    with ctx(): bpy.ops.ed.undo()
    yield; yield; assert not R(), len(R()); say('undo')
    with ctx(): bpy.ops.ed.redo()
    yield; yield; assert len(R()) == 3; say('redo')
    with ctx(): bpy.ops.strings.hang('INVOKE_DEFAULT')
    yield; yield from click(Q[0]); yield from click(Q[1]); assert len(R()) == 4; yield from send('ESC', *mid); assert len(R()) == 3; say('esc'); say('ALL OK')
g = run()
def tick():
    try: next(g); return .1
    except StopIteration: pass
    except Exception: say(traceback.format_exc())
    bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick, first_interval=1.5)
