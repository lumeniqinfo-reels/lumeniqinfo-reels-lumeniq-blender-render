# "Pick your covers" (choose a cover for every reel so the grid reads like a menu): procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
# Shots follow the voice-over clock: T(o) = o/1.12 + 0.15 (o = seconds in the raw ElevenLabs take).
import bpy, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
T = lambda o: o / 1.12 + 0.15
S1, S2, S3, S4, S5, S6, LOGO = 0.0, T(3.44), T(6.32), T(10.32), T(12.32), T(13.52), 15.45
random.seed(39)

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RES[0], RES[1], 100
sc.render.fps = FPS; sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.8'))
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.85, 0.74, 0.62, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35

def mat(name, color, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def emit_of(m): return m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
def flat(o):
    for p in o.data.polygons: p.use_smooth = False
    return o
def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o
def put(o, m=None, parent=None):
    if m: o.data.materials.append(m)
    if parent: o.parent = parent
    return o
def cube(loc, scale, m=None, parent=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = scale
    if bevel:
        bm = o.modifiers.new('b', 'BEVEL'); bm.width = bevel; bm.segments = 3
        bpy.ops.object.transform_apply(scale=True)
    return put(o, m, parent)
def cyl(loc, r, depth, m=None, parent=None, verts=10, rot=(0, 0, 0), r2=None, sm=False):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    return put(smooth(o) if sm else flat(o), m, parent)
def ico(loc, r, m=None, parent=None, sub=1, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc); o = bpy.context.object; o.scale = scale
    return put(flat(o), m, parent)
def uvs(loc, r, m=None, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=loc); o = bpy.context.object; o.scale = scale
    return put(smooth(o), m, parent)
def torus(loc, R, r, m=None, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=24, minor_segments=8)
    return put(smooth(bpy.context.object), m, parent)
def empty(loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new('e', None); sc.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

def flatmesh(verts, thick, m, parent=None):
    """an extruded flat shape in the XZ plane (front faces -Y)"""
    me = bpy.data.meshes.new('fm'); me.from_pydata([(x, 0, z) for x, z in verts], [], [list(range(len(verts)))]); me.update()
    o = bpy.data.objects.new('fm', me); sc.collection.objects.link(o)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = thick; so.offset = 0
    return put(o, m, parent)

def label(parent, txt, size, loc, m):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = size; cu.extrude = 0.012
    o = bpy.data.objects.new('t', cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (math.pi / 2, 0, 0)
    return put(o, m, parent)


# ------------------------------------------------------------------ palette (daylight pottery studio: plaster, clay, glazes)
M = dict(
    floor=mat('floor', (0.42, 0.37, 0.33), 0.75),
    wall=mat('wall', (0.26, 0.4, 0.31), 0.9),
    trim=mat('trim', (0.93, 0.88, 0.8), 0.6),
    wood=mat('wood', (0.45, 0.27, 0.14), 0.6),
    sky=mat('sky', (0.85, 0.93, 1.0), 0.5, emit=3.0),
    metal=mat('metal', (0.7, 0.72, 0.74), 0.3, 0.9),
    stand=mat('stand', (0.12, 0.33, 0.36), 0.45, 0.3),
    clay=mat('clay', (0.36, 0.2, 0.11), 0.28),
    clay2=mat('clay2', (0.27, 0.15, 0.08), 0.35),
    teal=mat('teal', (0.05, 0.5, 0.52), 0.15),
    cobalt=mat('cobalt', (0.08, 0.2, 0.62), 0.15),
    cream=mat('cream', (0.92, 0.88, 0.78), 0.2),
    mustard=mat('mustard', (0.88, 0.62, 0.12), 0.2),
    terra=mat('terra', (0.72, 0.32, 0.17), 0.35),
    rose=mat('rose', (0.85, 0.4, 0.45), 0.2),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.96, 0.95, 0.93), 0.5, emit=0.2),
    bar=mat('bar', (0.55, 0.55, 0.58), 0.5, emit=0.2),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    avatar=mat('avatar', (0.55, 0.58, 0.62), 0.5, emit=0.25),
    ripple=mat('ripple', (1.0, 0.85, 0.3), 0.3, emit=4.0),
    check=mat('check', (0.15, 0.75, 0.4), 0.3, emit=1.5),
    flash=mat('flash', (1.0, 1.0, 1.0), 0.3, emit=6.0),
    skin=mat('skin', (0.6, 0.38, 0.25), 0.55),
    hair=mat('hair', (0.08, 0.04, 0.025), 0.45),
    scarf=mat('scarf', (0.95, 0.68, 0.12), 0.5),
    shirt=mat('shirt', (0.2, 0.36, 0.62), 0.6),
    apron=mat('apron', (0.6, 0.27, 0.15), 0.7),
    pants=mat('pants', (0.1, 0.13, 0.24), 0.6),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.35),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.12, 0.02, 0.03), 0.4),
)
PASTEL = [(0.98, 0.74, 0.58), (0.68, 0.88, 0.78), (0.8, 0.74, 0.95), (0.98, 0.9, 0.55), (0.66, 0.82, 0.98),
          (0.98, 0.72, 0.78), (0.78, 0.86, 0.62), (0.93, 0.83, 0.7), (0.98, 0.62, 0.5)]
PM = [mat('p%d' % i, c, 0.6, emit=0.1) for i, c in enumerate(PASTEL)]
MUDC = [(0.3, 0.19, 0.11), (0.38, 0.24, 0.14), (0.24, 0.15, 0.09), (0.34, 0.22, 0.13), (0.28, 0.18, 0.12),
        (0.36, 0.25, 0.16), (0.26, 0.16, 0.1), (0.32, 0.2, 0.12), (0.4, 0.26, 0.15)]
MM = [mat('m%d' % i, c, 0.9) for i, c in enumerate(MUDC)]
MB = [mat('mb%d' % i, (c[0] * 1.5, c[1] * 1.45, c[2] * 1.4), 0.9) for i, c in enumerate(MUDC)]

def tube(p, q, r, m, parent=None, verts=8):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl((p + q) / 2, r, d.length, m, parent, verts=verts, sm=True)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o

def pot(kind, s, m, parent=None, loc=(0, 0, 0)):
    """glazed pottery, base at local z = -0.2*s-ish, facing -Y"""
    e = empty(loc, parent); e.scale = (s, s, s)
    if kind == 'bowl':
        cyl((0, 0, 0), 0.32, 0.4, m, e, verts=24, r2=0.7, sm=True)
        torus((0, 0, 0.2), 0.69, 0.04, m, e)
        cyl((0, 0, 0.19), 0.62, 0.02, M['clay2'], e, verts=24, sm=True)
    elif kind == 'mug':
        cyl((0, 0, 0), 0.34, 0.72, m, e, verts=20, sm=True)
        torus((0.42, 0, 0.02), 0.2, 0.06, m, e, rot=(math.pi / 2, 0, 0))
        torus((0, 0, 0.36), 0.33, 0.035, m, e)
    elif kind == 'vase':
        uvs((0, 0, -0.1), 0.42, m, e, scale=(1, 1, 1.05))
        cyl((0, 0, 0.5), 0.17, 0.5, m, e, verts=20, r2=0.26, sm=True)
        torus((0, 0, 0.75), 0.25, 0.04, m, e)
    elif kind == 'plate':
        cyl((0, 0, 0), 0.62, 0.07, m, e, verts=28, rot=(math.pi / 2, 0, 0), sm=True)
        torus((0, -0.04, 0), 0.42, 0.03, M['cream'] if m is not M['cream'] else M['terra'], e, rot=(math.pi / 2, 0, 0))
    else:  # cup
        cyl((0, 0, 0), 0.24, 0.5, m, e, verts=20, r2=0.36, sm=True)
        torus((0, 0, 0.25), 0.35, 0.03, m, e)
    return e

# ------------------------------------------------------------------ studio
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 1.9, 6), (30, 0.1, 6), M['wall'])
cube((0, 1.78, 0.12), (30, 0.03, 0.12), M['trim'])
# window, top left: frame + daylight panes
cube((-1.45, 1.79, 3.55), (0.62, 0.02, 0.75), M['sky'])
for x in (-2.07, -1.45, -0.83): cube((x, 1.76, 3.55), (0.035, 0.03, 0.78), M['trim'])
for z in (2.8, 3.55, 4.3): cube((-1.45, 1.76, z), (0.65, 0.03, 0.035), M['trim'])
cube((-1.45, 1.66, 2.74), (0.75, 0.14, 0.04), M['trim'])                 # sill
SH = [((-1.45, 2.0), [('vase', M['teal']), ('bowl', M['cream']), ('mug', M['mustard']), ('cup', M['cobalt'])]),
      ((-1.45, 1.3), [('bowl', M['terra']), ('vase', M['cobalt']), ('plate', M['rose'])]),
      ((1.75, 3.5), [('mug', M['teal']), ('vase', M['mustard']), ('cup', M['rose'])]),
      ((1.75, 2.6), [('plate', M['cobalt']), ('bowl', M['teal']), ('vase', M['cream'])]),
      ((1.75, 1.7), [('cup', M['terra']), ('mug', M['cream']), ('bowl', M['mustard'])])]
for (x, z), items in SH:
    cube((x, 1.65, z), (0.62, 0.17, 0.025), M['wood'])
    for k, (kind, m) in enumerate(items):
        px = x - 0.4 + 0.8 * k / max(1, len(items) - 1)
        pot(kind, 0.16, m, None, (px, 1.62, z + 0.025 + (0.1 if kind != 'plate' else 0.1)))

# ------------------------------------------------------------------ the giant phone with her profile grid
P = Vector((0.55, 1.0, 2.6))
cube(P, (0.5, 0.03, 0.95), M['phone'], bevel=0.07)
cube(P + Vector((0, -0.032, 0)), (0.465, 0.002, 0.91), M['screen'])
cyl(P + Vector((-0.3, -0.04, 0.68)), 0.1, 0.02, M['terra'], verts=24, rot=(math.pi / 2, 0, 0), sm=True)   # her avatar
pot('vase', 0.08, M['cream'], None, P + Vector((-0.3, -0.06, 0.67)))
for dz, w in ((0.73, 0.2), (0.66, 0.14), (0.59, 0.17)): cube(P + Vector((0.08 + w - 0.2, -0.04, dz)), (w, 0.004, 0.016), M['bar'])
cube(P + Vector((0, -0.04, 0.5)), (0.42, 0.003, 0.03), M['terra'], bevel=0.02)   # follow button
for k in range(4): cyl(P + Vector((-0.33 + 0.22 * k, -0.04, -0.81)), 0.035, 0.01, M['bar'], verts=12, rot=(math.pi / 2, 0, 0))
TW, TH, GAP = 0.29, 0.36, 0.012
TILEPOS = [Vector((P.x + (c - 1) * (TW + GAP), P.y - 0.05, P.z + 0.27 - r * (TH + GAP))) for r in range(3) for c in range(3)]
TITLES = ['BOWLS', 'MUGS', 'VASES', 'PLATES', 'GLAZES', 'CUPS', 'TEAPOTS', 'JUGS', 'TOOLS']
KINDS = ['bowl', 'mug', 'vase', 'plate', 'bowl', 'cup', 'vase', 'mug', 'cup']
GLZ = [M['teal'], M['cobalt'], M['mustard'], M['cream'], M['rose'], M['teal'], M['cobalt'], M['terra'], M['mustard']]
MUD, COV = [], []
for k, g in enumerate(TILEPOS):
    e = empty(g)                                                       # mud tile: blurry brown frames
    cube((0, 0, 0), (TW / 2, 0.01, TH / 2), MM[k], e)
    for j in range(3):
        b = uvs((random.uniform(-0.07, 0.07), -0.012, random.uniform(-0.1, 0.1)), random.uniform(0.05, 0.09),
                MB[k] if j != 1 else M['clay2'], e, scale=(random.uniform(0.9, 1.6), 0.05, random.uniform(0.7, 1.3)))
    MUD.append(e)
    c = empty(g)                                                       # cover tile: one pot + a short title
    cube((0, 0, 0), (TW / 2, 0.01, TH / 2), PM[k], c)
    pot(KINDS[k], 0.13 if KINDS[k] != 'plate' else 0.11, GLZ[k], c, (0, -0.06, 0.03 if KINDS[k] != 'plate' else 0.05))
    cube((0, -0.02, -0.125), (0.12, 0.006, 0.036), M['white'], c)
    label(c, TITLES[k], 0.05, (0, -0.032, -0.127), M['ink'])
    c.rotation_euler = (0, 0, math.pi)
    COV.append(c)
# the clay splat (shot 1) and its drips
def blob(r, m, sc_):
    o = ico((0, 0, 0), r, m, None, sub=2, scale=sc_)
    for v in o.data.vertices: v.co *= random.uniform(0.75, 1.2)
    return smooth(o)
SPLAT = blob(0.2, M['clay'], (1.0, 0.12, 0.8))
DRIPS = [blob(0.05, M['clay'], (0.6, 0.3, 1.0)) for _ in range(3)]
DROPS = [blob(random.uniform(0.025, 0.045), M['clay'], (1, 1, 1)) for _ in range(14)]
DD = [Vector((math.cos(a_), random.uniform(-0.6, -0.2), math.sin(a_))).normalized() * random.uniform(0.6, 1.2)
      for a_ in [2 * math.pi * k / 14 + random.uniform(-0.2, 0.2) for k in range(14)]]
FLY = blob(0.11, M['clay'], (1, 1, 1))

# ------------------------------------------------------------------ the potter's wheel
WG = empty((-0.3, -0.38, 0))
cyl((0, 0, 0.45), 0.22, 0.9, M['stand'], WG, verts=12)
cyl((0, 0, 0.03), 0.42, 0.06, M['stand'], WG, verts=12)
cyl((0, 0, 0.96), 0.44, 0.14, M['metal'], WG, verts=24, sm=True)
torus((0, 0, 1.03), 0.44, 0.03, M['metal'], WG)
HEADW = empty((0, 0, 1.04), WG)
cyl((0, 0, 0), 0.3, 0.04, M['metal'], HEADW, verts=24, sm=True)
LUMP = empty((0, 0, 0.16), HEADW)
blob_l = ico((0, 0, 0), 0.17, M['clay'], LUMP, sub=2, scale=(1.05, 1.05, 1.0)); smooth(blob_l)
torus((0.015, 0, 0.03), 0.165, 0.018, M['clay2'], LUMP)
cube((0.12, -0.1, 0.05), (0.03, 0.01, 0.06), M['clay2'], LUMP)       # a finger groove, so the spin reads
VASE6 = pot('vase', 0.3, M['teal'], HEADW, (0, 0, 0.16))

# ------------------------------------------------------------------ Rosa (the potter)
ros = empty((-0.35, 0.5, 0))
body = empty((0, 0, 0), ros)
for dx in (-0.15, 0.15):
    cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
    cube((dx, -0.06, 0.05), (0.1, 0.17, 0.05), M['dark'], body, bevel=0.03)
cyl((0, 0, 1.3), 0.33, 0.4, M['pants'], body, verts=10, r2=0.32)
cyl((0, 0, 1.84), 0.31, 0.8, M['shirt'], body, verts=10, r2=0.38)
cube((0, -0.32, 1.45), (0.27, 0.03, 0.55), M['apron'], body)
for (x, z, r) in ((-0.1, 1.2, 0.05), (0.12, 1.55, 0.04), (0.02, 1.0, 0.06), (-0.15, 1.7, 0.03)):
    ico((x, -0.35, z), r, M['clay'], body, sub=1, scale=(1, 0.3, 0.8))  # clay smudges
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.05, 0.1), 0.34, M['hair'], head, sub=2, scale=(1.03, 1, 0.68))
ico((0, 0.2, 0.36), 0.15, M['hair'], head, sub=1)                    # bun
SC = torus((0, 0.02, 0.16), 0.33, 0.05, M['scarf'], head, rot=(math.radians(-14), 0, 0))
cube((0.1, 0.33, 0.2), (0.06, 0.08, 0.03), M['scarf'], head, rot=(0, 0, 0.5))
for dx in (-0.13, 0.13): torus((dx, -0.33, 0.02), 0.085, 0.014, M['dark'], head, rot=(math.pi / 2, 0, 0))   # round glasses
cube((0, -0.34, 0.03), (0.05, 0.01, 0.01), M['dark'], head)
eyes = [ico((dx, -0.31, 0.02), 0.038, M['eye'], head, sub=1) for dx in (-0.13, 0.13)]
brows = [cube((dx, -0.31, 0.14), (0.07, 0.015, 0.018), M['hair'], head) for dx in (-0.13, 0.13)]
mouth = ico((0, -0.31, -0.16), 0.05, M['mouthm'], head, sub=1, scale=(1.4, 0.5, 0.4))
for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.39, 0, 2.17), body)
    cyl((0, 0, -0.2), 0.1, 0.4, M['shirt'], pv, verts=8)
    cyl((0, 0, -0.6), 0.085, 0.45, M['skin'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
HB = pot('bowl', 0.28, M['teal'], None)                               # the bowl she holds up (shot 3)

# ------------------------------------------------------------------ shot 3: the cover card
CARD = empty((0, 0, 0))
cube((0, 0, 0), (0.4, 0.02, 0.5), PM[0], CARD, bevel=0.03)
CORN = []
for sx in (-1, 1):
    for sz in (-1, 1):
        e = empty((sx * 0.47, -0.04, sz * 0.57), CARD)
        cube((-sx * 0.08, 0, 0), (0.1, 0.012, 0.018), M['white'], e); cube((0, 0, -sz * 0.08), (0.018, 0.012, 0.1), M['white'], e)
        CORN.append(e)
FLASH = cube((0, -0.06, 0), (0.42, 0.005, 0.52), M['flash'], CARD)
TBAR = empty((0, -0.05, -0.36), CARD)
cube((0, 0, 0), (0.3, 0.012, 0.075), M['white'], TBAR, bevel=0.02)
label(TBAR, 'BOWLS', 0.11, (0, -0.02, -0.005), M['ink'])
CARD.scale = (0, 0, 0)

# ------------------------------------------------------------------ viewers, taps, check badge
def viewer():
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.075, 0.03, M['avatar'], e, verts=20, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.03, 0.018), 0.026, M['white'], e); uvs((0, -0.03, -0.035), 0.04, M['white'], e, scale=(1, 0.4, 0.5))
    e.scale = (0, 0, 0); return e
VW = [viewer() for _ in range(6)]
RIP = [torus((0, 0, 0), 1.0, 0.06, M['ripple'], None, rot=(math.pi / 2, 0, 0)) for _ in range(4)]
for r in RIP: r.scale = (0, 0, 0)
BADGE = empty((0, 0, 0))
cyl((0, 0, 0), 0.16, 0.04, M['check'], BADGE, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
flatmesh([(-0.08, 0.0), (-0.03, -0.06), (0.08, 0.07), (0.06, 0.09), (-0.03, -0.02), (-0.06, 0.02)], 0.02, M['white'], BADGE).location = (0, -0.03, 0)
BADGE.scale = (0, 0, 0)

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -5, 6), (math.radians(55), 0, math.radians(-38)), 1100, 4, (1.0, 0.86, 0.7))      # warm daylight key
area((4.5, -3, 4), (math.radians(70), 0, math.radians(58)), 380, 3, (0.8, 0.88, 1.0))       # soft cool fill
area((0, -6, 2.5), (math.radians(90), 0, 0), 200, 6, (1.0, 0.95, 0.9))                       # front fill
area((-1.45, 1.2, 3.6), (math.radians(-90), 0, 0), 260, 1.4, (0.9, 0.95, 1.0))              # window spill

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam_data.sensor_width = 36
tgt = empty((0, 0, 2.6))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d)
def eo(x): return 1 - (1 - x) ** 3
def eio(x): return x * x * (3 - 2 * x)
def back(x, s=1.6): x -= 1; return 1 + x * x * ((s + 1) * x + s)
def spring(t, t0, k=14.0, z=0.45):
    if t <= t0: return 0.0
    u = t - t0; w = k * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * k * u) * (math.cos(w * u) + z / math.sqrt(1 - z * z) * math.sin(w * u))
def vlerp(a, b, x): return Vector(a).lerp(Vector(b), x)
def show(o, s=1.0):
    b = o.get('bs', (1.0, 1.0, 1.0))
    if not isinstance(s, (tuple, list)):
        s = (s, s, s) if s > 0.002 else (0, 0, 0)
    o.scale = (b[0] * s[0], b[1] * s[1], b[2] * s[2])
for o in [SPLAT, FLASH] + DRIPS: o['bs'] = tuple(o.scale)

W_MUD, W_GRID, W_NOBODY = T(1.92), T(2.76), T(4.88)
W_COVER, W_BOWL, W_SHORT, W_TITLE = T(7.12), T(8.56), T(9.2), T(9.64)
W_MENU, W_COVERS = T(11.52), T(12.64)
HIT = 0.2                                                             # the clay hits the phone

def shot_cam(t):
    if t < S2:   # close on Rosa at the wheel; the clay flies into her grid
        x = eo(prog(t, -0.3, S2 + 0.3)); return vlerp((0.4, -2.3, 2.0), (0.3, -2.05, 2.05), x), vlerp((0.2, 0.6, 2.05), (0.2, 0.6, 2.1), x), 30
    if t < S3:   # her grid: blurry brown frames, viewers scroll past
        x = eio(prog(t, S2, S3 - S2)); return vlerp((P.x, -1.25, P.z), (P.x, -1.05, P.z + 0.02), x), vlerp(P, P + Vector((0, 0, 0.02)), x), 35
    if t < S4:   # she holds up one bowl; it lands on a cover with a short title
        x = eio(prog(t, S3, S4 - S3)); return vlerp((0.15, -2.95, 2.35), (0.25, -2.7, 2.4), x), vlerp((0.25, 0.3, 2.35), (0.25, 0.3, 2.4), x), 30
    if t < S5:   # every tile flips to a cover: the grid reads like a menu
        x = eio(prog(t, S4, S5 - S4)); return vlerp((P.x, -1.05, P.z), (P.x, -1.2, P.z), x), vlerp(P, P, x), 35
    if t < S6:   # takeaway: low hero angle on the finished grid
        x = eio(prog(t, S5, S6 - S5)); return vlerp((P.x + 0.45, -1.0, 1.75), (P.x + 0.35, -0.9, 1.8), x), vlerp(P + Vector((0, 0, 0.05)), P + Vector((0, 0, 0.05)), x), 30
    x = eo(prog(t, S6, LOGO - S6))  # wide: she waves beside her new grid
    return vlerp((0.2, -3.0, 2.55), (0.15, -2.7, 2.55), x), vlerp((0.15, 0.6, 2.45), (0.15, 0.6, 2.5), x), 30

def tile_flip(k):
    return S4 + 0.08 + 0.13 * k

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    on_set = not (S2 <= t < S3 or S4 <= t < S6)
    ros.location.x = -0.35 if on_set else -30.0
    WG.location.x = -0.3 if on_set else -30.0
    armL = armR = (0, 0, 0); show(HB, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    mouth.scale = (1.4, 0.5, 0.4)
    for b in brows: b.location.z = 0.14
    HEADW.rotation_euler = (0, 0, 9.0 * t)
    show(LUMP, 1 if t < S6 else 0); show(VASE6, 0.3 if t >= S6 else 0)
    if t < S2:               # hands on the clay; the clay flies off; she flinches
        sh = spring(t, HIT, 16, 0.4)
        armR = (math.radians(-48 + 30 * sh), math.radians(22 - 60 * sh), 0)
        armL = (math.radians(-48 + 20 * sh), math.radians(-22 + 30 * sh), 0)
        if t > HIT:
            mouth.scale = (0.9, 0.5, 1.3) if t < W_GRID - 0.2 else (1.9, 0.5, 0.45)
            for b in brows: b.location.z = 0.19 if t < W_GRID - 0.2 else 0.15
            lk = eio(prog(t, HIT, 0.25)) * (1 - eio(prog(t, W_GRID - 0.3, 0.3)))
            head.rotation_euler = (math.radians(6 * lk), 0, math.radians(28 * lk))
    elif S3 <= t < S4:       # she holds up a finished bowl
        r = spring(t, S3 - 0.15, 10, 0.6)
        armR = (math.radians(-70 * r), math.radians(-55 * r), 0); armL = (math.radians(-15), 0, math.radians(-6))
        lk = eio(prog(t, W_BOWL - 0.1, 0.3))
        head.rotation_euler = (0, 0, math.radians(24 * lk))
        mouth.scale = (1.9, 0.5, 0.55) if t > W_COVER else (1.3, 0.5, 0.4)
    elif t >= S6:            # waving
        w = spring(t, S6 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(135 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S6))) * w), 0)
        armL = (math.radians(-40), math.radians(20), 0); mouth.scale = (1.9, 0.5, 0.6)
        head.rotation_euler = (0, 0, math.radians(6))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR
    bpy.context.view_layer.update()
    if S3 <= t < S4:         # bowl in her raised hand, then it flies onto the cover card
        hand = arms[1].matrix_world @ Vector((0, 0, -0.86)) + Vector((0, -0.12, 0.2))
        card = Vector((0.52, -0.5, 2.55))
        f = eio(prog(t, W_BOWL - 0.25, 0.4))
        HB.location = hand.lerp(card + Vector((0, -0.08, 0.05)), f) + Vector((0, 0, 0.35 * math.sin(math.pi * f)))
        HB.rotation_euler = (0, 0, math.radians(-15 + 15 * f)); show(HB, 0.28 + 0.06 * f)

    # ---- shot 1: clay flies off the wheel, splats on the grid, drips
    imp = P + Vector((-0.2, -0.075, 0.33))
    if t < S2:
        u = prog(t, -0.08, HIT + 0.08)
        src = Vector((-0.3, -0.38, 1.25))
        FLY.location = src.lerp(imp, u) + Vector((0, 0, 0.7 * math.sin(math.pi * u)))
        FLY.rotation_euler = (t * 9, t * 6, 0); show(FLY, 1 if u < 1 else 0)
        g = prog(t, HIT, 0.1)
        slide = 0.12 * eio(prog(t, HIT + 0.4, 2.0))
        SPLAT.location = imp + Vector((0, 0, -slide)); show(SPLAT, (back(g, 2.2), 1, back(g, 2.2)) if g > 0 else 0)
        for k, d in enumerate(DRIPS):
            dg = eio(prog(t, HIT + 0.3 + 0.25 * k, 1.2))
            d.location = imp + Vector((-0.12 + 0.12 * k, -0.01, -0.12 - 0.2 * dg - slide)); show(d, (1, 1, 0.4 + 2.2 * dg) if dg > 0 else 0)
        for k, d in enumerate(DROPS):
            v = t - HIT
            if 0 <= v < 0.6:
                d.location = imp + DD[k] * eo(clamp(v / 0.45)) * 0.7 + Vector((0, 0, -1.2 * v * v)); show(d, 1 - clamp((v - 0.4) / 0.2))
            else: show(d, 0)
    else:
        show(FLY, 0)
        for d in DRIPS + DROPS: show(d, 0)
        # the splat stays on the phone until the grid is fixed
        if t < S4: SPLAT.location = imp + Vector((0, 0, -0.12)); show(SPLAT, 1)
        else: show(SPLAT, 0)
        for k, d in enumerate(DRIPS):
            if t < S4: d.location = imp + Vector((-0.12 + 0.12 * k, -0.01, -0.32 - 0.12)); show(d, (1, 1, 2.6))

    # ---- tiles: mud until shot 4, then each flips to a cover
    for k in range(9):
        tf = tile_flip(k); f = eio(prog(t, tf, 0.28)) if t >= S4 else 0.0
        g = TILEPOS[k] + Vector((0, -0.2 * math.sin(math.pi * f), 0))
        MUD[k].location = g; COV[k].location = g
        MUD[k].rotation_euler = (0, 0, math.pi * f); COV[k].rotation_euler = (0, 0, math.pi * f - math.pi)
        pop = 1.0
        show(MUD[k], 1 if f < 0.5 else 0); show(COV[k], pop if f >= 0.5 else 0)
        # wobbly blur on the mud tiles in shot 2
        for j, ch in enumerate(MUD[k].children[1:]):
            ch.location.x += 0.0
    # ---- viewers: in shot 2 they scroll straight past; in shots 4-5 they stop and tap
    for i, v in enumerate(VW):
        if S2 <= t < S3:
            u = t - (W_NOBODY - 0.55) - 0.22 * i
            if 0 <= u < 1.0:
                row = TILEPOS[(i % 3) * 3]
                v.location = Vector((P.x - 0.85 + 1.7 * u, P.y - 0.25, row.z + 0.05 * math.sin(6 * u)))
                show(v, 0.9 * back(clamp(u / 0.15)))
            else: show(v, 0)
        elif S4 <= t < S6 and i < 4:
            tgt_k = (1, 4, 6, 8)[i]; ta = S4 + 0.75 + 0.22 * i
            u = eo(prog(t, ta, 0.35))
            end = TILEPOS[tgt_k] + Vector((0.07, -0.25, -0.05))
            v.location = vlerp(end + Vector((0.9 if i % 2 else -0.9, -0.3, -0.4)), end, u)
            show(v, 0.9 * back(prog(t, ta, 0.2)) if t >= ta else 0)
        else: show(v, 0)
    for i, r in enumerate(RIP):
        tgt_k = (1, 4, 6, 8)[i]; ta = S4 + 0.75 + 0.22 * i + 0.38
        u = t - ta
        if S4 <= t < S6 and 0 <= u < 0.45:
            r.location = TILEPOS[tgt_k] + Vector((0, -0.08, 0)); s = 0.05 + 0.18 * eo(u / 0.45)
            show(r, (s, s, s)); r.data.materials[0]  # keep
        else: show(r, 0)
    # check badge on the grid in the takeaway shot
    if S5 <= t < S6:
        BADGE.location = P + Vector((0.42, -0.12, 0.82)); show(BADGE, 1.3 * back(prog(t, W_COVERS - 0.2, 0.3)))
    else: show(BADGE, 0)

    # ---- shot 3: the cover card (viewfinder corners + flash, bowl lands, title slams on)
    if S3 <= t < S4:
        CARD.location = Vector((0.52, -0.5, 2.55)); CARD.rotation_euler = (0, math.radians(2 * math.sin(2 * t)), math.radians(-6))
        show(CARD, 0.78 * back(prog(t, W_COVER - 0.25, 0.3)))
        for k, c in enumerate(CORN): show(c, back(prog(t, W_COVER - 0.1 + 0.04 * k, 0.2)))
        fl = prog(t, W_COVER + 0.05, 0.25); show(FLASH, 1 if 0 < fl < 1 else 0)
        emit_of(M['flash']).default_value = 6.0 * (1 - fl)
        dt = eo(prog(t, W_SHORT - 0.1, 0.22))
        TBAR.location = Vector((0, -0.05, -0.36 + 0.8 * (1 - dt))); show(TBAR, 1 if t >= W_SHORT - 0.1 else 0)
    else: show(CARD, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
