# "One reel, one idea" (cut a crammed reel down to one idea): procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
# Shots follow the voice-over clock: T(o) = o/1.18 + 0.15 (o = seconds in the raw ElevenLabs take).
import bpy, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
T = lambda o: o / 1.18 + 0.15
S1, S2, S3, S4, S5, S6, S7, S8, LOGO = 0.0, T(2.8), T(6.24), T(8.32), T(10.24), T(11.6), T(14.0), T(15.92), 16.35
random.seed(41)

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
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.75'))
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.85, 0.75, 1)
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


# ------------------------------------------------------------------ palette (sunny juice bar: mint walls, citrus, orange stripes)
def glassmat(name, tint):
    m = mat(name, tint, 0.05)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Alpha'].default_value = 0.12
    return m
M = dict(
    floor=mat('floor', (0.62, 0.55, 0.45), 0.7),
    wall=mat('wall', (0.42, 0.68, 0.58), 0.9),
    trim=mat('trim', (0.95, 0.92, 0.85), 0.6),
    wood=mat('wood', (0.55, 0.36, 0.2), 0.55),
    counter=mat('counter', (0.96, 0.94, 0.88), 0.4),
    stripe=mat('stripe', (0.98, 0.45, 0.12), 0.5),
    sky=mat('sky', (0.85, 0.93, 1.0), 0.5, emit=3.0),
    metal=mat('metal', (0.78, 0.8, 0.82), 0.22, 1.0),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 1.0),
    star=mat('star', (1.0, 0.82, 0.3), 0.3, emit=3.0),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.96, 0.95, 0.92), 0.5, emit=0.2),
    bar=mat('bar', (0.55, 0.55, 0.58), 0.5, emit=0.2),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    avatar=mat('avatar', (0.55, 0.58, 0.62), 0.5, emit=0.25),
    check=mat('check', (0.15, 0.75, 0.4), 0.3, emit=1.5),
    mango=mat('mango', (1.0, 0.38, 0.0), 0.25, emit=0.8),
    mango2=mat('mango2', (1.0, 0.75, 0.15), 0.3),
    leaf=mat('leaf', (0.2, 0.6, 0.2), 0.5),
    berry=mat('berry', (0.6, 0.1, 0.35), 0.4),
    lime=mat('lime', (0.55, 0.85, 0.2), 0.4),
    red=mat('red', (0.9, 0.2, 0.2), 0.4),
    tag=mat('tag', (0.95, 0.3, 0.35), 0.5),
    menuc=mat('menuc', (0.98, 0.95, 0.85), 0.5, emit=0.15),
    disco=mat('disco', (0.85, 0.85, 0.95), 0.1, 1.0),
    glass=glassmat('glass', (0.92, 0.97, 1.0)),
    skin=mat('skin', (0.3, 0.17, 0.1), 0.55),
    hair=mat('hair', (0.04, 0.03, 0.025), 0.6),
    band=mat('band', (0.98, 0.5, 0.15), 0.5),
    tee=mat('tee', (0.95, 0.42, 0.35), 0.6),
    apron=mat('apron', (0.15, 0.45, 0.3), 0.7),
    pants=mat('pants', (0.12, 0.13, 0.2), 0.6),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.35),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.12, 0.02, 0.03), 0.4),
)
BUBC = [(0.98, 0.55, 0.5), (0.5, 0.75, 0.98), (0.98, 0.8, 0.3), (0.55, 0.88, 0.6), (0.8, 0.6, 0.98), (0.98, 0.6, 0.8)]
VM = [mat('v%d' % i, c, 0.5, emit=0.5) for i, c in enumerate(BUBC)]

def tube(p, q, r, m, parent=None, verts=8):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl((p + q) / 2, r, d.length, m, parent, verts=verts, sm=True)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o
def starshape(r, m, parent=None):
    pts = []
    for k in range(10):
        a_ = math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * 0.45
        pts.append((rr * math.cos(a_), rr * math.sin(a_)))
    return flatmesh(pts, r * 0.25, m, parent)

# ------------------------------------------------------------------ the juice bar
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 1.9, 6), (30, 0.1, 6), M['wall'])
cube((0, 1.78, 0.12), (30, 0.03, 0.12), M['trim'])
cube((-1.45, 1.79, 3.55), (0.62, 0.02, 0.75), M['sky'])
for x in (-2.07, -1.45, -0.83): cube((x, 1.74, 3.55), (0.035, 0.03, 0.78), M['trim'])
for z in (2.8, 3.55, 4.3): cube((-1.45, 1.74, z), (0.65, 0.03, 0.035), M['trim'])
cube((-1.45, 1.66, 2.74), (0.75, 0.14, 0.04), M['trim'])
FR = [M['mango2'], M['lime'], M['berry'], M['mango'], M['red'], M['lime']]
for j, z in enumerate((3.5, 2.6, 1.7)):                                 # fruit shelves, right wall
    cube((1.75, 1.65, z), (0.62, 0.17, 0.025), M['wood'])
    for k in range(5):
        ico((1.3 + 0.22 * k, 1.6, z + 0.1), 0.09, FR[(j * 2 + k) % 6], None, sub=2)
# counter with orange stripes
CT = empty((0, 0, 0))
cube((0.0, -0.2, 1.05), (1.15, 0.38, 0.04), M['counter'], CT, bevel=0.02)
cube((0.0, -0.52, 0.52), (1.12, 0.05, 0.5), M['counter'], CT)
for k in range(9): cube((-1.0 + 0.25 * k, -0.58, 0.52), (0.05, 0.01, 0.5), M['stripe'], CT)
for (x, m_) in ((-0.85, M['mango2']), (-0.72, M['lime']), (-0.95, M['mango'])):
    ico((x, -0.25, 1.17), 0.08, m_, CT, sub=2)

# ------------------------------------------------------------------ the giant phone
P = Vector((0.55, 1.0, 2.6))
cube(P, (0.5, 0.03, 0.95), M['phone'], bevel=0.07)
cube(P + Vector((0, -0.032, 0)), (0.465, 0.002, 0.91), M['screen'])
for k in range(4): cyl(P + Vector((-0.33 + 0.22 * k, -0.04, -0.81)), 0.035, 0.01, M['bar'], verts=12, rot=(math.pi / 2, 0, 0))

def item(kind):
    e = empty((0, 0, 0))
    if kind == 'menu':
        cube((0, 0, 0), (0.15, 0.01, 0.2), M['menuc'], e)
        label(e, 'MENU', 0.07, (0, -0.015, 0.12), M['ink'])
        for k in range(4): cube((0, -0.012, 0.03 - 0.06 * k), (0.1, 0.004, 0.012), M['bar'], e)
    elif kind == 'tag':
        flatmesh([(-0.13, 0.07), (0.07, 0.07), (0.14, 0.0), (0.07, -0.07), (-0.13, -0.07)], 0.02, M['tag'], e)
        torus((0.06, -0.012, 0), 0.025, 0.008, M['white'], e, rot=(math.pi / 2, 0, 0))
        for k in range(2): cube((-0.05, -0.014, 0.025 - 0.05 * k), (0.06, 0.004, 0.01), M['white'], e)
    elif kind == 'clock':
        cyl((0, 0, 0), 0.13, 0.03, M['white'], e, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
        torus((0, 0, 0), 0.13, 0.015, M['red'], e, rot=(math.pi / 2, 0, 0))
        cube((0, -0.02, 0.04), (0.008, 0.004, 0.05), M['ink'], e); cube((0.03, -0.02, 0), (0.035, 0.004, 0.008), M['ink'], e)
    elif kind == 'disco':
        o = ico((0, 0, 0), 0.12, M['disco'], e, sub=2)
        cyl((0, 0, 0.16), 0.006, 0.08, M['dark'], e, verts=6)
    elif kind == 'fruit':
        ico((0, 0, 0), 0.08, random.choice([M['lime'], M['berry'], M['mango2']]), e, sub=2)
        cube((0.02, 0, 0.09), (0.03, 0.005, 0.015), M['leaf'], e, rot=(0, 0.5, 0))
    return e
KINDS = ['menu', 'tag', 'clock', 'disco', 'fruit', 'fruit', 'menu', 'fruit', 'tag']
ITEMS = [item(k) for k in KINDS]
SPOT = [Vector((-0.22, -0.08, 0.45)), Vector((0.2, -0.08, 0.5)), Vector((0.24, -0.08, 0.05)), Vector((-0.2, -0.1, 0.0)),
        Vector((0.0, -0.1, 0.72)), Vector((-0.3, -0.1, -0.4)), Vector((0.12, -0.09, -0.45)), Vector((0.32, -0.1, -0.3)), Vector((-0.05, -0.1, 0.25))]
ROT = [random.uniform(-0.35, 0.35) for _ in ITEMS]
BURST = [Vector((math.cos(a_) * 0.95, -random.uniform(0.4, 0.9), math.sin(a_) * 0.9)) for a_ in [2 * math.pi * k / 9 + 0.4 for k in range(9)]]
# the one-idea screen: a single mango glass + its name
ONE = empty(P + Vector((0, -0.05, 0.1)))
cube((0, 0.012, 0.1), (0.42, 0.004, 0.62), M['mango2'], ONE)
cyl((0, -0.06, 0.12), 0.15, 0.5, M['glass'], ONE, verts=20, sm=True)
cyl((0, -0.06, 0.06), 0.135, 0.36, M['mango'], ONE, verts=20, sm=True)
cyl((0.07, -0.06, 0.45), 0.012, 0.4, M['red'], ONE, verts=8, rot=(0, 0.3, 0))
cube((0, -0.02, -0.33), (0.3, 0.006, 0.07), M['white'], ONE)
label(ONE, 'MANGO POUR', 0.08, (0, -0.032, -0.335), M['ink'])
STARS = [starshape(random.uniform(0.05, 0.09), M['star']) for _ in range(8)]

# ------------------------------------------------------------------ blender jar + the glass on the counter
_pre = set(bpy.data.objects)
JB = Vector((0.05, -0.3, 1.09))
cube(JB + Vector((0, 0, 0.06)), (0.15, 0.15, 0.07), M['dark'], None, bevel=0.03)
cyl(JB + Vector((0.0, -0.15, 0.06)), 0.03, 0.02, M['red'], verts=12, rot=(math.pi / 2, 0, 0))
JAR = empty(JB + Vector((0, 0, 0.42)))                                   # pivot at the jar's middle
cyl((0, 0, 0), 0.13, 0.5, M['glass'], JAR, verts=16, r2=0.17, sm=True)
LID = cyl((0, 0, 0.27), 0.18, 0.05, M['dark'], JAR, verts=16)
LIQ = cyl((0, 0, -0.06), 0.12, 0.34, M['mango'], JAR, verts=16, r2=0.15, sm=True)
LIQ['bs'] = tuple(LIQ.scale)
GL = Vector((0.45, -0.32, 1.07))
cyl(GL + Vector((0, 0, 0.17)), 0.085, 0.34, M['glass'], verts=20, sm=True)
GFILL = empty(GL + Vector((0, 0, 0.01)))
cyl((0, 0, 0.15), 0.075, 0.3, M['mango'], GFILL, verts=20, sm=True)
STRAW = tube(GL + Vector((0.03, 0, 0.1)), GL + Vector((0.07, 0, 0.5)), 0.01, M['red'])
STREAM = cyl((0, 0, 0), 0.025, 1.0, M['mango'], None, verts=10, sm=True)
STREAM.rotation_mode = 'QUATERNION'
FG = [o for o in bpy.data.objects if o not in _pre]

# ------------------------------------------------------------------ Tara (the juice bar owner)
tar = empty((-0.35, 0.5, 0))
body = empty((0, 0, 0), tar)
for dx in (-0.15, 0.15):
    cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.33, 0.4, M['pants'], body, verts=10, r2=0.32)
cyl((0, 0, 1.84), 0.31, 0.8, M['tee'], body, verts=10, r2=0.38)
cube((0, -0.33, 1.5), (0.26, 0.03, 0.55), M['apron'], body)
cube((0, -0.36, 1.55), (0.12, 0.01, 0.08), M['mango2'], body)            # apron pocket
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.06, 0.12), 0.35, M['hair'], head, sub=2, scale=(1.05, 1, 0.65))
ico((0, 0.05, 0.42), 0.26, M['hair'], head, sub=2)                       # puff
torus((0, 0.0, 0.2), 0.335, 0.045, M['band'], head, rot=(math.radians(-12), 0, 0))
for dx in (-0.33, 0.33):
    ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
    torus((dx * 1.05, -0.02, -0.1), 0.04, 0.01, M['gold'], head, rot=(0, math.pi / 2, 0))
eyes = [ico((dx, -0.31, 0.03), 0.042, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
brows = [cube((dx, -0.31, 0.15), (0.07, 0.015, 0.018), M['hair'], head) for dx in (-0.12, 0.12)]
mouth = ico((0, -0.31, -0.16), 0.05, M['mouthm'], head, sub=1, scale=(1.4, 0.5, 0.4))
arms = []
for side in (-1, 1):
    pv = empty((side * 0.39, 0, 2.17), body)
    cyl((0, 0, -0.2), 0.1, 0.4, M['tee'], pv, verts=8)
    cyl((0, 0, -0.6), 0.085, 0.45, M['skin'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
HG = empty((0, 0, -0.98), arms[0])                                       # the glass she holds at the end
cyl((0, -0.1, 0.12), 0.08, 0.3, M['glass'], HG, verts=16, sm=True)
cyl((0, -0.1, 0.1), 0.07, 0.24, M['mango'], HG, verts=16, sm=True)

# ------------------------------------------------------------------ viewers, bubbles, check badge
def viewer(m, bub):
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.075, 0.03, m, e, verts=20, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.03, 0.018), 0.026, M['white'], e); uvs((0, -0.03, -0.035), 0.04, M['white'], e, scale=(1, 0.4, 0.5))
    b = empty((0.0, -0.02, 0.2), e)
    cube((0, 0, 0), (0.17 if bub != '?' else 0.08, 0.01, 0.07), M['white'], b, bevel=0.03)
    flatmesh([(-0.03, -0.06), (0.03, -0.06), (-0.04, -0.12)], 0.01, M['white'], b)
    label(b, bub, 0.08 if bub == '?' else 0.065, (0, -0.02, -0.005), M['ink'])
    e.scale = (0, 0, 0); return e, b
VQ = [viewer(VM[i], '?') for i in range(5)]
VA = [viewer(VM[i], 'MANGO!') for i in range(4)]
BADGE = empty((0, 0, 0))
cyl((0, 0, 0), 0.16, 0.04, M['check'], BADGE, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
flatmesh([(-0.08, 0.0), (-0.03, -0.06), (0.08, 0.07), (0.06, 0.09), (-0.03, -0.02), (-0.06, 0.02)], 0.02, M['white'], BADGE).location = (0, -0.03, 0)

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -5, 6), (math.radians(55), 0, math.radians(-38)), 1100, 4, (1.0, 0.9, 0.75))      # sunny key
area((4.5, -3, 4), (math.radians(70), 0, math.radians(58)), 380, 3, (0.85, 0.9, 1.0))       # fill
area((0, -6, 2.5), (math.radians(90), 0, 0), 220, 6, (1.0, 0.97, 0.92))                       # front fill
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
for o in [LID]: o['bs'] = tuple(o.scale)

W_EVERY, W_MENU, W_PRICE, W_HOURS, W_DANCE = T(1.76), T(2.8), T(3.8), T(4.32), T(5.2)
W_NOBODY, W_REM = T(6.24), T(6.64)
W_CUT, W_ONE, W_THING = T(8.72), T(9.28), T(9.52)
W_MANGO, W_POUR = T(10.4), T(10.8)
W_ASK, W_NAME = T(12.32), T(13.12)
W_IDEA = T(15.04)
POPT = {0: W_MENU, 1: W_PRICE, 2: W_HOURS, 3: W_DANCE}

def shot_cam(t):
    if t < S2:   # Tara behind the counter; her reel bursts with stuff
        x = eo(prog(t, -0.3, S2 + 0.3)); return vlerp((0.5, -2.7, 2.25), (0.4, -2.45, 2.25), x), vlerp((0.25, 0.6, 2.25), (0.25, 0.6, 2.3), x), 30
    if t < S3:   # close: menu, prices, hours, a dance crammed on screen
        x = eio(prog(t, S2, S3 - S2)); return vlerp((P.x, -1.25, P.z), (P.x, -1.05, P.z + 0.02), x), vlerp(P, P + Vector((0, 0, 0.02)), x), 35
    if t < S4:   # viewers drift past, confused
        x = eio(prog(t, S3, S4 - S3)); return vlerp((P.x + 0.1, -1.45, P.z - 0.05), (P.x, -1.35, P.z), x), vlerp(P, P, x), 33
    if t < S5:   # everything flies into her blender
        x = eio(prog(t, S4, S5 - S4)); return vlerp((0.05, -3.1, 2.2), (0.05, -2.85, 2.2), x), vlerp((0.05, 0.3, 2.0), (0.05, 0.3, 2.0), x), 30
    if t < S6:   # close: the mango pour
        x = eio(prog(t, S5, S6 - S5)); return vlerp((0.3, -2.1, 1.85), (0.3, -1.9, 1.8), x), vlerp((0.3, -0.3, 1.55), (0.3, -0.3, 1.5), x), 32
    if t < S7:   # the one-idea reel: people ask for it by name
        x = eio(prog(t, S6, S7 - S6)); return vlerp((P.x, -1.8, P.z - 0.2), (P.x, -1.95, P.z - 0.2), x), vlerp(P - Vector((0, 0, 0.2)), P - Vector((0, 0, 0.2)), x), 33
    if t < S8:   # takeaway: low hero angle, check badge
        x = eio(prog(t, S7, S8 - S7)); return vlerp((P.x + 0.4, -1.1, 1.85), (P.x + 0.3, -1.0, 1.9), x), vlerp(P - Vector((0, 0, 0.15)), P - Vector((0, 0, 0.15)), x), 30
    x = eo(prog(t, S8, LOGO - S8))  # wide: she waves with the mango glass
    return vlerp((0.1, -3.2, 2.45), (0.1, -2.95, 2.45), x), vlerp((0.1, 0.6, 2.2), (0.1, 0.6, 2.25), x), 30

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    on_set = not (S2 <= t < S4 or S5 <= t < S8)
    tar.location.x = -0.35 if on_set else -30.0
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    mouth.scale = (1.4, 0.5, 0.4)
    for b in brows: b.location.z = 0.15
    show(HG, 1 if t >= S8 else 0)
    if t < S2:               # startled as her own reel explodes
        s_ = spring(t, 0.05, 14, 0.4)
        armL = (math.radians(-30 * s_), math.radians(55 * s_), 0); armR = (math.radians(-30 * s_), math.radians(-55 * s_), 0)
        mouth.scale = (0.9, 0.5, 1.3); head.rotation_euler = (math.radians(-6 * s_), 0, math.radians(18 * s_))
        for b in brows: b.location.z = 0.2
    elif S4 <= t < S5:       # she points at the blender, then slaps the lid on
        r = spring(t, S4, 10, 0.6); slap = spring(t, W_THING - 0.25, 14, 0.5)
        armR = (math.radians(-60 * r - 20 * slap), math.radians(-35 * r + 15 * slap), 0); armL = (math.radians(-20), math.radians(10), 0)
        head.rotation_euler = (math.radians(8), 0, math.radians(-25 * r)); mouth.scale = (1.9, 0.5, 0.55)
    elif t >= S8:            # waving, mango glass in the other hand
        w = spring(t, S8 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(135 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S8))) * w), 0)
        armL = (math.radians(-70), math.radians(15), 0); mouth.scale = (1.9, 0.5, 0.6)
        head.rotation_euler = (0, 0, math.radians(6))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR

    # ---- clutter items: burst out (shot 1), crammed on screen (2-3), sucked into the blender (4)
    jar_top = JB + Vector((0, 0, 0.75))
    for k, it in enumerate(ITEMS):
        sp = P + SPOT[k]
        it.rotation_euler = (0, ROT[k] + 0.08 * math.sin(7 * t + k), 0)
        if t < S2:
            u = eo(prog(t, 0.0, 0.5))
            it.location = P + Vector((0, -0.1, 0)) + BURST[k] * (0.1 + 0.9 * u) + Vector((0, 0, 0.04 * math.sin(4 * t + k)))
            it.rotation_euler = (0, t * 2 + k, 0); show(it, back(prog(t, 0.0, 0.3)) * 1.35)
        elif t < S4:
            pt = POPT.get(k, S2 - 0.01)
            jit = 0.012 * math.sin(23 * t + 3 * k) if t < S3 else 0.0
            it.location = sp + Vector((jit, 0, jit))
            fade = 1.0 if t < S3 else 1.0 - 0.15 * eio(prog(t, W_REM, 0.5))
            show(it, (1.15 * back(prog(t, pt, 0.25)) if t >= pt else 0) * fade)
        elif t < S5:
            ta = W_CUT - 0.25 + 0.04 * k
            u = eio(prog(t, ta, 0.45))
            it.location = sp.lerp(jar_top, u) + Vector((0, -0.5, 0.75)) * math.sin(math.pi * u)
            it.rotation_euler = (0, 6 * u + k, 0); show(it, (1.25 + 0.6 * math.sin(math.pi * u) - 1.0 * u) if u < 0.98 else 0)
        else: show(it, 0)
    show(ONE, eo(prog(t, S6, 0.25)) if t >= S6 and t < S8 else 0)
    for k, s_ in enumerate(STARS):
        if S7 <= t < S8:
            a_ = 2 * math.pi * k / 8 + 0.8 * t
            s_.location = P + Vector((0.62 * math.cos(a_), -0.15, 0.1 + 0.85 * math.sin(a_)))
            s_.rotation_euler = (0, 3 * t + k, 0); show(s_, back(prog(t, W_IDEA - 0.3 + 0.04 * k, 0.25)))
        else: show(s_, 0)

    # ---- blender jar: lid slams, it whirs, then pours mango into the glass
    full = t >= W_THING
    show(LIQ, 1 if full else 0)
    lid_d = 0.4 * (1 - eo(prog(t, W_THING - 0.2, 0.18))) if S4 <= t < S5 else 0.0
    LID.location.z = 0.27 + lid_d
    shake = 0.012 * math.sin(60 * t) if W_THING < t < S5 else 0.0
    if S5 <= t < S6:
        tilt = eio(prog(t, W_MANGO - 0.3, 0.45))
        JAR.location = (JB + Vector((0, 0, 0.42))).lerp(Vector((0.2, -0.3, 1.88)), tilt)
        JAR.rotation_euler = (0, math.radians(108) * tilt, 0)
        show(LIQ, (1, 1, 1 - 0.4 * prog(t, W_POUR, 0.9)))
        bpy.context.view_layer.update()
        sp_ = JAR.matrix_world @ Vector((0, 0, 0.27))
        flow = prog(t, W_POUR - 0.15, 0.15)
        if flow > 0:
            end = sp_.lerp(GL + Vector((0, 0, 0.1)), flow)
            d = end - sp_
            STREAM.location = (sp_ + end) / 2; STREAM.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
            STREAM.scale = (1, 1, d.length)
        else: STREAM.scale = (0, 0, 0)
        GFILL.scale = (1, 1, 0.02 + 0.98 * eio(prog(t, W_POUR, 1.0)))
    else:
        JAR.location = JB + Vector((shake, 0, 0.42)); JAR.rotation_euler = (0, 0, 0); STREAM.scale = (0, 0, 0)
        GFILL.scale = (1, 1, 1.0 if t >= S6 else 0.02)
    show(STRAW, 1 if t >= S6 else 0)
    for o in FG: o.hide_render = S6 <= t < S7

    # ---- viewers: shot 3 drift past with "?"; shot 6 gather with "MANGO POUR!"
    for i, (v, b) in enumerate(VQ):
        u = t - (W_NOBODY - 0.2) - 0.3 * i
        if S3 <= t < S4 and 0 <= u < 1.6:
            z = P.z + (0.45, -0.1, 0.25, -0.45, 0.05)[i]
            v.location = Vector((P.x - 0.95 + 1.9 * (u / 1.6), P.y - 0.3, z + 0.03 * math.sin(5 * u)))
            show(v, 1.4 * back(clamp(u / 0.2))); b.rotation_euler = (0, 0.2 * math.sin(6 * u), 0)
        else: show(v, 0)
    for i, (v, b) in enumerate(VA):
        ta = W_ASK - 0.6 + 0.2 * i
        if S6 <= t < S7 and t >= ta and i < 3:
            u = eo(prog(t, ta, 0.4))
            end = Vector((P.x + (-0.42, 0.0, 0.42, 0.0)[i], P.y - 0.3, P.z - 1.12 + 0.015 * math.sin(4 * t + i)))
            v.location = vlerp(end + Vector((0, -0.2, -0.6)), end, u)
            show(v, 1.0 * back(prog(t, ta, 0.25)))
        else: show(v, 0)
    if S7 <= t < S8:
        BADGE.location = P + Vector((0.36, -0.15, 0.5)); show(BADGE, 1.2 * back(prog(t, W_IDEA - 0.2, 0.3)))
    else: show(BADGE, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
