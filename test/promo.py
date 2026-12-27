"""Listing pictures. blender -b --factory-startup -P promo.py -- shot outdir"""
import bpy, sys, os, math
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); up = os.path.dirname(here); sys.path[:0] = [here] + [os.path.join(up, k) for k in ('scale-people', 'doors-windows', 'railings-fences', 'roofs')]
from mathutils import Vector
import roofs as A, doors_windows as D, string_lights as G; A.register(); D.register(); G.register()
from scale_people import figure as F
shot, out = sys.argv[sys.argv.index('--') + 1:][:2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene; OR = (.90, .20, .03, 1)
def mat(n, c, r=.85):
    k = bpy.data.materials.new(n); k.use_nodes = True; b = k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return k
CREAM, OCHRE, WHITE, SAGE, GRASS, PATH, CLAY = mat('a', (.80, .70, .54)), mat('b', (.70, .40, .15)), mat('c', (.82, .80, .75)), mat('d', (.42, .50, .38)), mat('e', (.17, .25, .07), .95), mat('f', (.50, .47, .42)), mat('g', (.80, .78, .74))
def box(x0, x1, y0, y1, z0, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = C.object; o.scale = (x1-x0, y1-y0, z1-z0); o.data.materials.append(m); C.view_layer.update(); return o
def house(pts, h, m, z=0, t=.3):
    """One mesh of walls along a plan (counter-clockwise)."""
    q = A.S.grow([tuple(p) for p in pts], [-t] * len(pts))[0]; n = len(pts); me = bpy.data.meshes.new('house')
    v = [(*p, z) for p in pts] + [(*p, z + h) for p in pts] + [(*p, z) for p in q] + [(*p, z + h) for p in q]
    f = [x for i in range(n) for j in [(i + 1) % n] for x in [(i, j, n + j, n + i), (2*n + j, 2*n + i, 3*n + i, 3*n + j), (n + i, n + j, 3*n + j, 3*n + i), (j, i, 2*n + i, 2*n + j)]]
    me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new('house', me); sc.collection.objects.link(o); C.view_layer.update(); return o
def roof(obs, cover='TILES', **k):
    for o in C.selected_objects: o.select_set(False)
    for o in obs: o.select_set(True)
    C.view_layer.objects.active = obs[0]; assert bpy.ops.roofs.add() == {'FINISHED'}; r = C.object; r.roofs.cover = cover
    for a, b in k.items(): setattr(r.roofs, a, math.radians(b) if a == 'pitch' else b)
    m = r.data.materials[2] = obs[0].data.materials[0]; C.view_layer.update(); return r
def put(style, wall, p, n=(0, -1, 0), **k):
    S = sc.doors_windows; D._apply_style(S, style)
    for a, b in k.items(): setattr(S, a, b)
    C.view_layer.update(); sp = D.find_spot(C, wall, Vector(p), Vector(n), S); assert sp and sp.fits, (style, p); o = D.make(C, S, sp); C.view_layer.update(); return o
def one(x, y, z=0, yaw=0, **k): return F.add(C, location=(x, y, z), turn=math.radians(yaw), **k)
def cam(loc, at, lens=35, ortho=None):
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = loc; c.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    if ortho: c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
def sun(x, z, e):
    l = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); l.data.energy = e; l.data.angle = .03; l.rotation_euler = (math.radians(x), 0, math.radians(z)); sc.collection.objects.link(l)
def world(c, s):
    sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background']; b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = s
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.eevee.taa_render_samples = 48
try: sc.eevee.use_raytracing = True
except AttributeError: pass
W = sc.strings
def hang(st, pts, closed=False, **k):
    W.style = st; W.play = 'STEADY'; W.power = 4; W.size = 1; W.detail = 2; W.mess = .5
    for a, b in k.items(): setattr(W, a, b)
    for o in C.selected_objects: o.select_set(False)
    C.view_layer.objects.active = None; return G.make(C, pts, closed)
def lamp(p, e, r=.15, c=(1, .55, .22)):
    l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'POINT')); l.data.energy = e; l.data.shadow_soft_size = r; l.data.color = c; l.location = p; sc.collection.objects.link(l)
def wind(o, st, gap, **k):
    W.style = st
    for a, b in k.items(): setattr(W, a, b)
    for q in C.selected_objects: q.select_set(False)
    o.select_set(True); C.view_layer.objects.active = o; C.view_layer.update(); assert bpy.ops.strings.wind(gap=gap) == {'FINISHED'}; return C.object
def fir(x, y, h):
    V, Fc = [], []; n = 40; import random; q = random.Random(4)
    for i in range(7):
        z0 = h * (.12 + i * .125); r0 = h * .30 * (1 - i / 7.6); z1 = z0 + h * .25; c = len(V)
        V += [(math.cos(math.tau * j / n) * r0 * (1 if j % 2 else .8) * q.uniform(.93, 1.05), math.sin(math.tau * j / n) * r0 * (1 if j % 2 else .8) * q.uniform(.93, 1.05), z0 - (.04 * h if j % 2 else 0)) for j in range(n)] + [(0, 0, min(h, z1)), (0, 0, z0 + .05 * h)]
        Fc += [(c + j, c + (j + 1) % n, c + n) for j in range(n)] + [(c + (j + 1) % n, c + j, c + n + 1) for j in range(n)]
    me = bpy.data.meshes.new('fir'); me.from_pydata(V, [], Fc); me.materials.append(mat('fir', (.018, .075, .03), .9)); o = bpy.data.objects.new('fir', me); sc.collection.objects.link(o); o.location = (x, y, 0); box(x - .1, x + .1, y - .1, y + .1, 0, h * .2, WOOD); return o
WOOD, DECK, DARK = mat('wood', (.20, .10, .045), .7), mat('deck', (.24, .15, .09), .6), mat('dark', (.03, .035, .04), .5)
GLOW = mat('glow', (1, .6, .25)); b = GLOW.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, .55, .22, 1); b.inputs['Emission Strength'].default_value = 1.6
if shot in ('hero', 'cover'):
    box(-60, 60, -40, 60, -.2, -.02, GRASS); box(-4.6, 4.6, -5.2, 0, -.1, 0, DECK)
    h = house([(-6, 0), (6, 0), (6, 6), (-6, 6)], 3, CREAM); r = roof([h], pitch=38, overhang=.45)
    put('PANEL', h, (.6, 0, 1), casing_width=.11, width=1.05).data.materials[1] = mat('bl', (.03, .14, .20), .4)
    for x in (-3.4, 3.6): put('BARS', h, (x, 0, 1.5), width=1.7, casing=True, casing_width=.1); box(x - .84, x + .84, .24, .26, .8, 2.2, GLOW)
    P = [(x, y) for y in (-4.9, ) for x in (-4.4, 4.4)]
    for x, y in P: box(x - .05, x + .05, y - .05, y + .05, 0, 2.95, WOOD)
    for i, (a, b) in enumerate((((-4.4, -4.9), (-1.6, 0)), ((-1.6, 0), (4.4, -4.9)), ((-4.4, -4.9), (3.0, 0)), ((5.2, 0), (4.4, -4.9)))):
        z = lambda q: 2.92 if q[1] < -1 else 2.62
        yy = lambda q: q[1] if q[1] < -1 else -.06
        hang('BULBS', [(a[0], yy(a), z(a)), (b[0], yy(b), z(b))], slack=.09, spacing=.45)
    hang('BULBS', [(x, -4.9, 2.9) for x in (-4.4, 4.4)], slack=.05, spacing=.45)
    hang('ICICLES', [(-6.4, -.50, 2.62), (6.4, -.50, 2.62)], slack=0, size=1, spacing=.12, colors='WARM')
    hang('GARLAND', [(-.12, -.12, .05), (-.12, -.12, 2.22), (1.32, -.12, 2.22), (1.32, -.12, .05)], slack=0, size=1.25)
    t = fir(-3.2, -2.1, 2.3); wind(t, 'FAIRY', .22, colors='MULTI', size=1.7, spacing=.09, power=4)
    box(1.7, 3.3, -3.0, -2.2, .70, .74, WOOD); [box(x, x + .06, y, y + .06, 0, .7, WOOD) for x in (1.75, 3.19) for y in (-2.96, -2.3)]
    one(1.25, -3.2, 0, 115, kind='WOMAN', color=OR); one(3.55, -2.0, 0, 300, kind='MAN', color=(.75, .72, .66, 1)); one(-1.9, -2.5, 0, 250, kind='CHILD', color=OR)
    for x, y, z in [(-3.3, -2.7, 2.3), (-1.1, -2.5, 2.4), (1.1, -2.5, 2.4), (3.4, -2.5, 2.4), (-2.2, -4.8, 2.4), (2.2, -4.8, 2.4)]: lamp((x, y, z), 26, .5)
    for x in (-5, -2.5, 2.5, 5): lamp((x, -.9, 2.5), 6, .3)
    world((.07, .13, .32), .8); sun(60, 200, .25); cam((2.2, -11.4, 1.75), (-.25, -1.2, 1.72), 34)
    if shot == 'cover': sc.render.resolution_x = 1080; sc.camera.location = (.6, -8.6, 1.7); sc.camera.rotation_euler = (Vector((-1.05, -1.2, 1.62)) - sc.camera.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera.data.lens = 40
elif shot in ('styles', 'play'):
    N = ('BULBS', 'FAIRY', 'LANTERNS', 'ICICLES', 'FLAGS', 'GARLAND') if shot == 'styles' else ('BULBS', 'FAIRY')
    box(-9, 9, .3, .5, -2, 7, mat('wall', (.10, .115, .14), .9)); y = 4.05
    for st in N:
        kw = dict(size=1.35 if st in ('FAIRY', 'ICICLES') else 1, slack=.045)
        if shot == 'play': kw.update(play='CHASE' if st == 'BULBS' else 'TWINKLE', colors='MULTI' if st == 'FAIRY' else 'WARM', size=1.6 if st == 'BULBS' else 3.2, slack=.06, spacing=.42 if st == 'BULBS' else .2, power=4)
        if st == 'LANTERNS': kw['spacing'] = .75
        hang(st, [(x, .02, y) for x in ((-3.6, 0, 3.6) if shot == 'styles' else (-2.7, 0, 2.7))], **kw); y -= {'BULBS': .55, 'FAIRY': .5, 'LANTERNS': .95, 'ICICLES': .95, 'FLAGS': .72}.get(st, .6) if shot == 'styles' else 1.0
    lamp((-2, -4, 5), 420, 1.5, (1, .9, .8)); world((.5, .6, .8), .5); cam((0, -8, 2.08 if shot == 'styles' else 3.25), (0, 0, 2.08 if shot == 'styles' else 3.25), ortho=7.9 if shot == 'styles' else 5.9)
    if shot == 'play': sc.render.resolution_x, sc.render.resolution_y = 800, 300; sc.eevee.taa_render_samples = 16
elif shot == 'icon':
    box(-3, 3, .1, .2, -2, 2, mat('wall', (.03, .06, .13), .9)); hang('BULBS', [(-.45, 0, .16), (.45, 0, .16)], slack=.11, spacing=.19, size=1.35, wire=.012, detail=3, mess=.35, colors='WARM', power=2.6); lamp((0, -.8, .3), 6, .2); world((.4, .5, .8), .5); cam((0, -3, .02), (0, 0, .02), ortho=.62); sc.render.resolution_x = sc.render.resolution_y = 256
if shot == 'play':
    sc.render.fps = 12; sc.frame_start, sc.frame_end, sc.frame_step = 0, 44, 4; sc.render.filepath = os.path.join(os.path.abspath(out), 'play', 'f'); bpy.ops.render.render(animation=True)
else: sc.render.filepath = os.path.join(os.path.abspath(out), shot + '.png'); bpy.ops.render.render(write_still=True)
