"""All styles in one picture. blender -b --factory-startup -P look.py -- out.png"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mathutils import Vector
import string_lights as A; A.register()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = bpy.context; sc = C.scene
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, .6, 1.5)); C.object.scale = (9, .2, 6); m = bpy.data.materials.new('w'); m.diffuse_color = (.3, .3, .3, 1); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.18, .16, .15, 1); C.object.data.materials.append(m)
for i, st in enumerate(('BULBS', 'FAIRY', 'LANTERNS', 'ICICLES', 'FLAGS', 'GARLAND', 'CABLE')):
    sc.strings.style = st; z = 3.55 - i * .5 - (.0 if i < 3 else .35)
    for o in C.selected_objects: o.select_set(False)
    C.view_layer.objects.active = None; o = A.make(C, [(-2.6, .2, z), (0, .2, z), (2.6, .2, z)], slack=.05); print(st, len(o.data.polygons), o.data['pieces'], round(o.data['length'], 2))
c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c; c.location = (0, -6, 1.75); c.rotation_euler = (1.5708, 0, 0); c.data.lens = 40
sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.35, .45, .7, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5
sc.view_settings.view_transform = 'AgX'; sc.eevee.use_raytracing = True; sc.render.resolution_x, sc.render.resolution_y = 1700, 1250; sc.render.filepath = os.path.abspath(sys.argv[-1]); bpy.ops.render.render(write_still=True)
