# Pipeline test: a spinning cube. usage: python scene.py frames START END [--res W H] [--samples S]
import bpy, sys, os, math
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [270, 480]
S = int(a[a.index('--samples') + 1]) if '--samples' in a else 8
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = S
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.fps = 60
bpy.ops.mesh.primitive_cube_add(); cube = bpy.context.object
m = bpy.data.materials.new('m'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, .36, .54, 1); cube.data.materials.append(m)
bpy.ops.object.light_add(type='AREA', location=(3, -3, 5)); bpy.context.object.data.energy = 800
bpy.ops.object.camera_add(location=(0, -7, 1.5), rotation=(math.radians(80), 0, 0)); sc.camera = bpy.context.object
for f in range(F0, F1 + 1):
    sc.frame_set(f); cube.rotation_euler = (0.3, 0, f * 0.05)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f); bpy.ops.render.render(write_still=True)
