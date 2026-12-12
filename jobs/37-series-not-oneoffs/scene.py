# "Make it a series" (series beat one-offs): procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
# Shots follow the voice-over clock: T(o) = o/1.10 + 0.15 (o = seconds in the raw ElevenLabs take).
import bpy, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
T = lambda o: o / 1.10 + 0.15
S1, S2, S3, S4, S5, S6, LOGO = 0.0, T(2.64), T(4.56), T(8.76), T(10.64), T(13.2), 15.1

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
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.6'))
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.03, 0.04, 0.06, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5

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

# ------------------------------------------------------------------ palette
M = dict(
    floor=mat('floor', (0.5, 0.5, 0.52), 0.6),
    wall=mat('wall', (0.42, 0.66, 0.74), 0.85),
    tile=mat('tile', (0.85, 0.92, 0.94), 0.4),
    steel=mat('steel', (0.72, 0.74, 0.77), 0.22, 1.0),
    wood=mat('wood', (0.36, 0.2, 0.09), 0.55),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.3),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.95, 0.93, 0.88), 0.4, emit=0.35),
    rec=mat('rec', (1.0, 0.08, 0.05), 0.3, emit=6.0),
    gold=mat('gold', (1.0, 0.62, 0.1), 0.3, 0.3, emit=0.6),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.3),
    b1=mat('b1', (0.95, 0.4, 0.5), 0.4), b2=mat('b2', (0.3, 0.75, 0.55), 0.4), b3=mat('b3', (1.0, 0.8, 0.3), 0.4),
    coat=mat('coat', (0.96, 0.9, 0.78), 0.8), coat2=mat('coat2', (0.55, 0.36, 0.2), 0.8), coat3=mat('coat3', (0.25, 0.25, 0.28), 0.8),
    nose=mat('nose', (0.03, 0.02, 0.02), 0.3),
    tongue=mat('tongue', (0.95, 0.4, 0.45), 0.4),
    skin=mat('skin', (0.45, 0.27, 0.16), 0.55),
    hair=mat('hair', (0.03, 0.02, 0.015), 0.45),
    scrubs=mat('scrubs', (0.1, 0.35, 0.7), 0.5),
    apron=mat('apron', (0.15, 0.15, 0.18), 0.6),
    pants=mat('pants', (0.1, 0.1, 0.14), 0.6),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    lamp=mat('lamp', (1.0, 0.9, 0.7), 0.3, emit=6.0),
    tok1=mat('tok1', (1.0, 0.36, 0.5), 0.4, emit=0.8),
    tok2=mat('tok2', (1.0, 0.82, 0.25), 0.4, emit=0.8),
    tok3=mat('tok3', (0.3, 0.85, 0.8), 0.4, emit=0.8),
    grey=mat('grey', (0.6, 0.6, 0.62), 0.6, emit=0.1),
)

# ------------------------------------------------------------------ grooming salon
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 3.0, 6), (30, 0.1, 6), M['wall'])
for x in range(-5, 6):                                               # tiled lower wall
    for z in range(3):
        cube((x * 0.62, 2.88, 0.3 + z * 0.62), (0.29, 0.03, 0.29), M['tile'])
for x in (-1.6, 1.8):                                                # shelves with shampoo bottles
    cube((x, 2.7, 3.2), (0.9, 0.22, 0.04), M['wood'])
    for k in range(4):
        m = (M['b1'], M['b2'], M['b3'], M['b1'])[k]
        cyl((x - 0.6 + k * 0.4, 2.7, 3.42), 0.09, 0.4, m, verts=10)
        cyl((x - 0.6 + k * 0.4, 2.7, 3.68), 0.03, 0.12, M['white'], verts=8)
# round mirror
torus((-0.2, 2.85, 4.4), 0.55, 0.06, M['wood'], rot=(math.pi / 2, 0, 0))
cyl((-0.2, 2.88, 4.4), 0.52, 0.02, M['tile'], verts=32, rot=(math.pi / 2, 0, 0), sm=True)
TABLE_Z = 1.2
cube((0.25, 0, TABLE_Z), (1.15, 0.55, 0.05), M['steel'], bevel=0.03)
cube((0.25, 0, TABLE_Z + 0.06), (1.1, 0.5, 0.012), M['coat3'])     # rubber mat
cyl((0.25, 0, TABLE_Z / 2), 0.1, TABLE_Z, M['steel'], verts=12)
cube((0.25, 0, 0.04), (0.6, 0.4, 0.04), M['steel'])
# grooming arm (the L-post)
cyl((1.2, 0.3, TABLE_Z + 0.8), 0.03, 1.6, M['steel'], verts=8)
cyl((0.95, 0.3, TABLE_Z + 1.6), 0.03, 0.5, M['steel'], verts=8, rot=(0, math.pi / 2, 0))
# dryer on a stand, left
cyl((-1.7, -0.2, 0.9), 0.035, 1.8, M['steel'], verts=8)
dry = empty((-1.7, -0.2, 1.9))
cube((0, 0, 0), (0.25, 0.18, 0.18), M['b2'], dry, bevel=0.05)
cyl((0.35, 0, 0), 0.1, 0.3, M['b2'], dry, verts=12, rot=(0, math.pi / 2, 0))
dry.rotation_euler = (0, 0, math.radians(-20))
for x in (-2.2, 0.2, 2.6):
    cyl((x, -0.2, 6.6), 0.01, 2.4, M['dark'], verts=6)
    cyl((x, -0.2, 5.25), 0.35, 0.3, M['white'], verts=16, r2=0.12)
    uvs((x, -0.2, 5.08), 0.13, M['lamp'])

# ------------------------------------------------------------------ Omar
def head_parts(parent):
    ico((0, 0, 0), 0.33, M['skin'], parent, sub=2)
    ico((0, 0.06, 0.14), 0.34, M['hair'], parent, sub=2, scale=(1.02, 1, 0.7))
    cube((0, -0.22, 0.24), (0.24, 0.08, 0.05), M['hair'], parent, rot=(math.radians(15), 0, 0))
    ico((0, -0.12, -0.2), 0.27, M['hair'], parent, sub=1, scale=(1.05, 0.8, 0.6))    # beard
    eyes = [ico((dx, -0.31, 0.02), 0.042, M['eye'], parent, sub=1) for dx in (-0.11, 0.11)]
    for dx in (-0.11, 0.11): cube((dx, -0.31, 0.11), (0.07, 0.015, 0.018), M['hair'], parent)   # brows
    mouth = ico((0, -0.33, -0.13), 0.05, M['tongue'], parent, sub=1, scale=(1.5, 0.5, 0.35))
    for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], parent, sub=1)            # ears
    return eyes, mouth
omar = empty((-0.3, 0.95, 0))
body = empty((0, 0, 0), omar)
for dx in (-0.15, 0.15): cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.34, 0.4, M['pants'], body, verts=10, r2=0.33)
cyl((0, 0, 1.84), 0.33, 0.8, M['scrubs'], body, verts=10, r2=0.4)
cube((0, -0.32, 1.55), (0.29, 0.03, 0.44), M['apron'], body)
cyl((0, 0, 2.32), 0.1, 0.2, M['skin'], body, verts=8)
head = empty((0, 0, 2.74), body)
eyes, mouth = head_parts(head)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.4, 0, 2.17), body)
    cyl((0, 0, -0.4), 0.09, 0.8, M['scrubs'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
hp = empty((0, -0.05, -0.97), arms[1])                                # phone in his right hand (shot 1)
cube((0, 0, 0), (0.17, 0.02, 0.33), M['phone'], hp, bevel=0.03)
cube((0, -0.021, 0), (0.15, 0.002, 0.31), M['screen'], hp)
clip = empty((0, -0.02, -0.98), arms[0])                              # clippers in his left hand (shot 3)
cube((0, 0, 0), (0.06, 0.06, 0.16), M['b1'], clip, bevel=0.03)
cube((0, 0, -0.19), (0.065, 0.03, 0.035), M['steel'], clip)

# ------------------------------------------------------------------ dogs
def make_dog(parent, coat, fluffy, seed=1):
    d = empty((0, 0, 0), parent)
    ico((0, 0, 0.42), 0.26, coat, d, sub=2, scale=(1.5, 0.85, 0.85))
    for x in (-0.24, 0.24):
        for y in (-0.11, 0.11): cyl((x, y, 0.17), 0.055, 0.34, coat, d, verts=8)
    hd = empty((0.4, -0.04, 0.7), d)
    ico((0, 0, 0), 0.19, coat, hd, sub=2)
    ico((0.12, -0.12, -0.05), 0.09, coat, hd, sub=1, scale=(1.1, 1.3, 0.8))           # snout (toward camera)
    ico((0.17, -0.22, -0.02), 0.035, M['nose'], hd, sub=1)
    for dx in (-0.06, 0.1): ico((dx, -0.17, 0.06), 0.03, M['eye'], hd, sub=1)
    for dx in (-0.15, 0.15): ico((dx, 0.0, -0.04), 0.07, coat, hd, sub=1, scale=(0.5, 0.6, 1.3))   # ears
    tongue = ico((0.13, -0.2, -0.12), 0.035, M['tongue'], hd, sub=1, scale=(1, 0.5, 1.3))
    tail = empty((-0.38, 0, 0.55), d)
    cyl((0, 0, 0.12), 0.035, 0.26, coat, tail, verts=8).rotation_euler = (0, math.radians(-30), 0)
    ico((-0.07, 0, 0.25), 0.07, coat, tail, sub=1)
    fl = []
    if fluffy:
        rnd = random.Random(seed)
        for k in range(46):
            u = rnd.uniform(0, 2 * math.pi); v = rnd.uniform(-1.2, 1.3)
            if k < 34: c = Vector((0.5 * math.cos(u) * math.cos(v * 0.9), 0.32 * math.sin(u) * math.cos(v * 0.9), 0.45 + 0.3 * math.sin(v * 0.9)))
            else: c = Vector((0.4, -0.04, 0.72)) + Vector((0.26 * math.cos(u) * math.cos(v), 0.24 * math.sin(u) * math.cos(v), 0.24 * math.sin(v)))
            o = ico(c, rnd.uniform(0.12, 0.18), coat, d, sub=1)
            fl.append(dict(o=o, c=c, ph=rnd.uniform(0, 6.28), dir=c.normalized()))
    return dict(e=d, head=hd, tail=tail, fluff=fl, tongue=tongue)
DOG = make_dog(None, M['coat'], True, 7); DOG['e'].location = (0.35, 0.0, TABLE_Z + 0.07)
DOG['e'].rotation_euler = (0, 0, math.radians(-12))

# ------------------------------------------------------------------ props
tri = empty((1.75, -0.7, 0)); tri.scale = (0, 0, 0)                   # phone on a tripod, recording (shot 3)
for k in range(3):
    a_ = 2 * math.pi * k / 3
    l = cyl((0.25 * math.cos(a_), 0.25 * math.sin(a_), 0.85), 0.02, 1.75, M['dark'], tri, verts=6)
    l.rotation_euler = (math.radians(-8) * math.sin(a_), math.radians(8) * math.cos(a_), 0)
tph = empty((0, 0, 1.95), tri); tph.scale = (0.8, 0.8, 0.8)
cube((0, 0, 0), (0.17, 0.02, 0.33), M['phone'], tph, bevel=0.03)
recdot = uvs((0.08, -0.03, 0.25), 0.035, M['rec'], tph)
tph.rotation_euler = (0, 0, math.radians(200))
def badge(parent, txt, loc, w=0.55):
    b = empty(loc, parent)
    cube((0, 0, 0), (w, 0.05, 0.19), M['gold'], b, bevel=0.06)
    label(b, txt, 0.24, (0, -0.07, -0.005), M['ink'])
    return b
TITLE = empty((0.35, -0.9, 3.6))
cube((0, 0, 0), (1.05, 0.05, 0.24), M['white'], TITLE, bevel=0.07)
label(TITLE, 'FLUFF RESCUE', 0.27, (0, -0.07, -0.01), M['ink'])
PART1 = badge(None, 'PART 1', (0.35, -0.9, 3.05))
TITLE.scale = PART1.scale = (0, 0, 0)
# the floating "video" that vanishes (shot 1)
VID = empty((0, 0, 0))
cube((0, 0, 0), (0.34, 0.03, 0.62), M['phone'], VID, bevel=0.05)
cube((0, -0.032, 0), (0.3, 0.003, 0.58), M['screen'], VID)
vd = make_dog(VID, M['coat'], False); vd['e'].location = (-0.05, -0.12, -0.25); vd['e'].scale = (0.55, 0.55, 0.55)
VID.scale = (0, 0, 0)
puffs = [ico((0, 0, 0), 0.06, M['grey'], None, sub=1) for _ in range(10)]
for p in puffs: p.scale = (0, 0, 0)
burst = [ico((0, 0, 0), random.uniform(0.07, 0.12), M['coat'], None, sub=1) for _ in range(16)]
random.seed(37)
BURST = [dict(o=o, d=Vector((random.choice((-1, 1)) * random.uniform(0.7, 1.7), random.uniform(-1.4, -0.2), random.uniform(-0.1, 0.9))), t0=0.05 + 0.03 * k) for k, o in enumerate(burst)]

# ------------------------------------------------------------------ phones (his posts)
def make_phone(loc):
    e = empty(loc)
    cube((0, 0, 0), (0.62, 0.07, 1.22), M['phone'], e, bevel=0.08)
    cube((0, -0.072, 0), (0.56, 0.004, 1.15), M['screen'], e)
    return e
def post(loc, coat, fluffy, part=None):
    p = make_phone(Vector(loc))
    dd = make_dog(p, coat, fluffy, seed=int(loc[0] * 10) + 50); dd['e'].location = (-0.1, -0.35, -0.55); dd['e'].scale = (1.05, 1.05, 1.05)
    dd['e'].rotation_euler = (0, 0, math.radians(-10))
    b = badge(p, 'PART %d' % part, (0, -0.15, 0.85), 0.45) if part else None
    p.scale = (0, 0, 0)
    return dict(e=p, b=b, base=Vector(loc))
ONE = [post((-1.5, -2.3, 2.7), M['coat2'], True), post((0.0, -2.3, 2.5), M['coat3'], True), post((1.5, -2.3, 2.75), M['coat'], True)]
ONE_TILT = [(-14, 9), (8, -6), (-6, 12)]
S4P = [post((-0.85, -2.3, 2.6), M['coat'], False, 1), post((0.85, -2.3, 2.6), M['coat2'], False, 2)]
S5P = [post((x, -2.3, z), (M['coat'], M['coat2'], M['coat3'], M['coat'])[i], False, i + 1) for i, (x, z) in enumerate(((-0.72, 3.55), (0.72, 3.55), (-0.72, 1.85), (0.72, 1.85)))]

# ------------------------------------------------------------------ viewers
tokens = []
for k in range(14):
    e = empty((0, 0, 0)); m = (M['tok1'], M['tok2'], M['tok3'])[k % 3]
    uvs((0, 0, 0.13), 0.1, m, e); uvs((0, 0, -0.06), 0.16, m, e, scale=(1, 0.6, 0.75))
    e.scale = (0, 0, 0)
    tokens.append(dict(e=e, ph=random.uniform(0, 6.28), x=random.uniform(-0.55, 0.55), z=random.uniform(-0.2, 0.5),
                       side=random.choice((-1, 1)), x7=random.uniform(-2.4, 2.4), z7=random.uniform(4.3, 5.6)))

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -7, 7), (math.radians(55), 0, math.radians(-30)), 1500, 5, (1.0, 0.92, 0.82))
area((5, -4, 4), (math.radians(70), 0, math.radians(55)), 450, 3, (0.75, 0.88, 1.0))
area((0, 2.0, 7), (math.radians(-35), 0, 0), 400, 6, (1.0, 0.85, 0.7))
for x in (-2.2, 0.2, 2.6):
    bpy.ops.object.light_add(type='POINT', location=(x, -0.2, 4.9)); bpy.context.object.data.energy = 140; bpy.context.object.data.color = (1, 0.88, 0.7)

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
def lerp(a, b, x): return a + (b - a) * x
def vlerp(a, b, x): return Vector(a).lerp(Vector(b), x)
def show(o, s=1.0): o.scale = (s, s, s) if s > 0.002 else (0, 0, 0)

W_VAN, W_SERIES, W_FLUFF, W_PART1, W_BACK, W_PART2, W_RETURN = T(1.52), T(5.68), T(6.64), T(7.6), T(9.2), T(9.6), T(12.24)
TRIM0, TRIM1 = S3 + 0.25, T(7.4)

def shot_cam(t):
    if t < S2:   # Omar films the fluffy dog; fur bursts, his video vanishes
        x = eo(prog(t, -0.2, S2 + 0.2)); return vlerp((0.6, -5.4, 2.65), (0.45, -4.7, 2.6), x), vlerp((0.1, 0.4, 2.25), (0.1, 0.4, 2.3), x), 36
    if t < S3:   # one-offs: three lonely posts drop away
        x = eio(prog(t, S2, S3 - S2)); return vlerp((0, -8.6, 2.8), (0, -8.0, 2.75), x), vlerp((0, -2.3, 2.55), (0, -2.3, 2.55), x), 27
    if t < S4:   # he grooms on camera; the series gets a name and PART 1
        x = eio(prog(t, S3, S4 - S3)); return vlerp((1.1, -5.6, 2.6), (0.7, -4.9, 2.55), x), vlerp((0.25, 0.2, 2.3), (0.35, 0.0, 2.45), x), 32
    if t < S5:   # viewers watch part 1, then hop to part 2
        x = eio(prog(t, S4, S5 - S4)); return vlerp((0, -7.6, 2.75), (0, -7.0, 2.75), x), vlerp((0, -2.3, 2.6), (0, -2.3, 2.6), x), 30
    if t < S6:   # takeaway: PART 1 2 3 4, viewers ride along
        x = eio(prog(t, S5, S6 - S5)); return vlerp((-0.35, -6.6, 2.85), (0.3, -6.2, 2.8), x), vlerp((-0.05, -2.3, 2.7), (0.05, -2.3, 2.7), x), 30
    x = eo(prog(t, S6, LOGO - S6))  # wide salon, Omar waves, the dog wags
    return vlerp((1.2, -7.6, 2.6), (0.6, -6.6, 2.6), x), vlerp((0.0, 0.5, 2.5), (0.0, 0.5, 2.5), x), 30

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    # ---- Omar
    armL = armR = (0, 0, 0); show(hp, 0); show(clip, 0)
    head.rotation_euler = (0, 0, 0); mouth.scale = (1.5, 0.5, 0.35); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    if t < S2:               # filming the dog, then his video vanishes
        s = spring(t, -0.25, 12, 0.5)
        armR = (math.radians(-125 * s), 0, math.radians(30 * s)); armL = (math.radians(-35 * s), 0, math.radians(-10))
        show(hp, 1); oh = eio(prog(t, W_VAN, 0.3))
        mouth.scale = (1.6, 0.5, 0.5) if t < W_VAN else (0.9, 0.5, 1.2)
        head.rotation_euler = (math.radians(-10 * oh), 0, math.radians(-12 + 8 * oh))
    elif S3 <= t < S4:       # trimming with the clippers, glancing to the camera
        r = spring(t, S3 - 0.2, 10, 0.6)
        sw = math.sin(2 * math.pi * 1.6 * (t - S3))
        armL = (math.radians(-62 * r + 8 * sw), 0, math.radians((-30 + 14 * sw) * r))
        armR = (math.radians(-40 * r), 0, math.radians(20 * r))
        show(clip, 1)
        head.rotation_euler = (math.radians(14 * (1 - eio(prog(t, W_FLUFF - 0.2, 0.3)))), 0, math.radians(18 * (1 - eio(prog(t, W_FLUFF - 0.2, 0.3)))))
        mouth.scale = (1.8, 0.5, 0.6) if t > W_FLUFF else (1.3, 0.5, 0.35)
    elif t >= S6:            # waving
        w = spring(t, S6 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(140 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S6))) * w), 0)
        armL = (math.radians(-55), 0, 0); mouth.scale = (1.8, 0.5, 0.6)
    else:
        armL = (0, math.radians(8), 0); armR = (0, math.radians(-8), 0); mouth.scale = (1.6, 0.5, 0.45)
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR
    bpy.context.view_layer.update()
    if t < S2:
        from mathutils import Euler
        want = Euler((0, 0, math.radians(-12))).to_quaternion()
        hp.rotation_euler = (arms[1].matrix_world.to_quaternion().inverted() @ want).to_euler()
        bpy.context.view_layer.update()
    if S3 <= t < S4:
        clip.rotation_euler = (0, 0, 0)

    # ---- the dog: fluffy until trimmed, then neat; tail wags; tongue out when happy
    DOG['tail'].rotation_euler = (math.radians(15 * math.sin(2 * math.pi * (3.0 if t > TRIM1 else 1.2) * t)), 0, math.radians(20 * math.sin(2 * math.pi * 2.0 * t)))
    DOG['head'].rotation_euler = (0, 0, math.radians(10 * math.sin(2 * math.pi * 0.7 * t)))
    show(DOG['tongue'], 1 if t > TRIM1 else 0)
    n = len(DOG['fluff'])
    for k, f in enumerate(DOG['fluff']):
        tk = TRIM0 + (TRIM1 - TRIM0) * k / n
        o = f['o']
        if t < S3 or t < tk:
            puff = 1 + 0.05 * math.sin(3 * t + f['ph'])
            if t < 0.9: puff *= 1 + 0.25 * math.exp(-5 * max(0, t - 0.05))
            o.location = f['c']; o.scale = (puff, puff, puff)
        else:
            u = t - tk
            if u > 0.6: o.scale = (0, 0, 0)
            else:
                o.location = f['c'] + f['dir'] * 0.9 * u + Vector((0, -0.3 * u, -2.0 * u * u))
                s = 1 - eio(u / 0.6); o.scale = (s, s, s)
    # fur burst in the first second (the surprise)
    for b in BURST:
        u = t - b['t0']
        if 0 < u < 1.6 and t < S2:
            p = Vector((0.35, -0.1, TABLE_Z + 0.6)) + b['d'] * eo(clamp(u / 0.7)) + Vector((0, 0, -0.5 * max(0, u - 0.5) ** 2))
            b['o'].location = p; show(b['o'], 1.2 * back(clamp(u / 0.2)) * (1 - clamp((u - 1.1) / 0.5)))
        else: show(b['o'], 0)

    # ---- his video pops out of the phone and vanishes (shot 1)
    if t < S2:
        ph = hp.matrix_world.translation
        up = eo(prog(t, 0.45, 0.5)); van = eio(prog(t, W_VAN, 0.35))
        VID.location = ph + Vector((-0.15 * up, -0.4 * up, 0.85 * up))
        VID.rotation_euler = (0, math.radians(-10 + 360 * van), math.radians(-10))
        show(VID, 1.0 * back(prog(t, 0.45, 0.35)) * (1 - van))
        for k, p in enumerate(puffs):
            u = t - W_VAN - 0.2
            if 0 < u < 0.9:
                a_ = 2 * math.pi * k / len(puffs)
                p.location = VID.location + Vector((0.6 * eo(clamp(u / 0.5)) * math.cos(a_), 0, 0.6 * eo(clamp(u / 0.5)) * math.sin(a_)))
                show(p, 1.2 * (1 - clamp(u / 0.9)))
            else: show(p, 0)
    else:
        show(VID, 0)
        for p in puffs: show(p, 0)

    # ---- one-offs (shot 2): each post pops in alone and drops away
    for i, P in enumerate(ONE):
        if S2 <= t < S3:
            t0 = S2 + 0.05 + 0.4 * i; s = back(prog(t, t0, 0.3)); fall = eio(prog(t, t0 + 0.75, 0.45))
            show(P['e'], s * (1 - 0.3 * fall))
            rx, rz = ONE_TILT[i]
            P['e'].location = P['base'] + Vector((0, 0.5 * fall, -2.4 * fall))
            P['e'].rotation_euler = (math.radians(70 * fall), math.radians(rx), math.radians(rz))
        else: show(P['e'], 0)

    # ---- shot 3: tripod phone, series title, PART 1
    show(tri, 1 if S3 <= t < S4 else 0); recdot.hide_render = (int(t * 2.5) % 2 == 1)
    if S3 <= t < S4:
        show(TITLE, back(prog(t, W_FLUFF - 0.05, 0.35))); show(PART1, back(prog(t, W_PART1 - 0.05, 0.35)))
        TITLE.rotation_euler = (0, math.radians(3 * math.sin(2 * t)), 0); PART1.rotation_euler = (0, math.radians(-4 * math.sin(2.3 * t)), 0)
    else: show(TITLE, 0); show(PART1, 0)

    # ---- shot 4: viewers on PART 1, then they hop to PART 2
    for i, P in enumerate(S4P):
        if S4 <= t < S5: show(P['e'], back(prog(t, (S4 - 0.05) if i == 0 else (W_PART2 - 0.2), 0.35)))
        else: show(P['e'], 0)
    # ---- shot 5: PART 1-4 in a row, viewers ride along
    for i, P in enumerate(S5P):
        if S5 <= t < S6: show(P['e'], 0.65 * back(prog(t, S5 + 0.05 + 0.22 * i, 0.3)))
        else: show(P['e'], 0)

    for k, tk_ in enumerate(tokens):
        e = tk_['e']
        if S4 <= t < S5:
            a0 = S4 + 0.1 + 0.04 * k
            home1 = S4P[0]['base'] + Vector((tk_['x'], -0.9, tk_['z'] - 1.45))
            home2 = S4P[1]['base'] + Vector((tk_['x'], -0.9, tk_['z'] - 1.45))
            arrive = eo(prog(t, a0, 0.35)); start = home1 + Vector((tk_['side'] * 4.5, 0, 0))
            hop = eio(prog(t, W_PART2 + 0.05 + 0.025 * k, 0.4))
            p = start.lerp(home1, arrive).lerp(home2, hop) + Vector((0, 0, 0.7 * math.sin(math.pi * hop) + 0.05 * math.sin(5 * t + tk_['ph'])))
            e.location = p; e.rotation_euler = (0, 0, 0); show(e, 0.75 * back(prog(t, a0, 0.25)))
        elif S5 <= t < S6:
            # each viewer hops 1 -> 2 -> 3 -> 4 on its own clock
            ph = (t - S5 - 0.3) * 1.6 - k * 0.12
            if ph < 0: show(e, 0); continue
            seg = min(3, int(ph)); f = ph - int(ph) if ph < 3 else 1.0
            if ph >= 3: seg, f = 3, 0.0
            a_ = S5P[seg]['base'] if ph >= 3 else S5P[seg]['base'].lerp(S5P[min(3, seg + 1)]['base'], eio(f))
            hgt = 0.0 if ph >= 3 else 0.6 * math.sin(math.pi * f)
            e.location = a_ + Vector((0.18 * math.sin(k), -0.6, -0.55 + 0.08 * (k % 4) + hgt)); e.rotation_euler = (0, 0, 0)
            show(e, 0.42)
        elif t >= S6:
            t7 = S6 + 0.1 + k * 0.08
            if t >= t7:
                u = t - t7; s = 0.7 * back(clamp(u / 0.35))
                e.location = Vector((tk_['x7'], -0.9, tk_['z7'] + 0.2 * math.sin(2 * math.pi * 0.6 * u + tk_['ph']))); e.rotation_euler = (0, 0, 0); show(e, s)
            else: show(e, 0)
        else: show(e, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
