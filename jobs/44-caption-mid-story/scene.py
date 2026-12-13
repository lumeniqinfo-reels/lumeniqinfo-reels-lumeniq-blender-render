# "Start your caption mid-story": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
# Shots follow the voice-over clock: T(o) = o + 0.15 (o = seconds in the raw voice take).
import bpy, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
T = lambda o: o + 0.15
S1, S2, S3, S4, S5, S6, S7, S8, LOGO = 0.0, T(2.448), T(4.038), T(5.769), T(8.225), T(9.803), T(11.02), T(12.967), 16.42
random.seed(44)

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
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.95, 0.82, 0.7, 1)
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

def glassmat(name, tint, alpha=0.15):
    m = mat(name, tint, 0.05)
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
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

def heartshape(s, m, parent=None):
    pts = []
    for k in range(28):
        a_ = 2 * math.pi * k / 28
        pts.append((s * 16 * math.sin(a_) ** 3 / 16, s * (13 * math.cos(a_) - 5 * math.cos(2 * a_) - 2 * math.cos(3 * a_) - math.cos(4 * a_)) / 16))
    return flatmesh(pts, s * 0.35, m, parent)


# ------------------------------------------------------------------ palette (sunny greenhouse plant shop: sage-white glass, terracotta pots, greens)
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.85, 0.92, 0.82, 1)
M = dict(
    floor=mat('floor', (0.62, 0.36, 0.24), 0.7),
    wall=mat('wall', (0.5, 0.66, 0.55), 0.85),
    glass=mat('glass', (0.72, 0.88, 0.85), 0.3, emit=0.7),
    frame=mat('frame', (0.95, 0.95, 0.92), 0.5),
    wood=mat('wood', (0.6, 0.4, 0.22), 0.6),
    bench=mat('bench', (0.7, 0.5, 0.3), 0.55),
    soil=mat('soil', (0.22, 0.13, 0.08), 0.9),
    pot=mat('pot', (0.78, 0.4, 0.24), 0.7),
    pot2=mat('pot2', (0.92, 0.88, 0.8), 0.6),
    g1=mat('g1', (0.12, 0.5, 0.22), 0.6),
    g2=mat('g2', (0.3, 0.65, 0.25), 0.6),
    g3=mat('g3', (0.08, 0.38, 0.3), 0.6),
    brown=mat('brown', (0.4, 0.27, 0.1), 0.8),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 1.0),
    goldf=mat('goldf', (1.0, 0.75, 0.2), 0.3, emit=2.5),
    star=mat('star', (1.0, 0.82, 0.3), 0.3, emit=3.0),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.97, 0.97, 0.96), 0.5, emit=0.3),
    photoA=mat('photoA', (0.85, 0.93, 0.98), 0.5, emit=0.3),
    photoB=mat('photoB', (0.98, 0.92, 0.82), 0.5, emit=0.3),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    grey=mat('grey', (0.42, 0.44, 0.48), 0.5, emit=0.2),
    bar=mat('bar', (0.35, 0.37, 0.4), 0.5, emit=0.2),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    red=mat('red', (0.92, 0.15, 0.15), 0.4, emit=0.8),
    heart=mat('heart', (1.0, 0.25, 0.4), 0.4, emit=1.2),
    yellow=mat('yellow', (1.0, 0.78, 0.15), 0.45, emit=0.25),
    ring=mat('ring', (0.3, 0.7, 1.0), 0.3, emit=2.0),
    skin=mat('skin', (0.42, 0.25, 0.15), 0.55),
    hair=mat('hair', (0.04, 0.03, 0.03), 0.6),
    tee=mat('tee', (0.97, 0.95, 0.9), 0.6),
    apron=mat('apron', (0.16, 0.42, 0.3), 0.75),
    pants=mat('pants', (0.25, 0.22, 0.3), 0.6),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.2, 0.04, 0.04), 0.5),
)
SKINS = [mat('sk%d' % i, c, 0.55) for i, c in enumerate([(0.85, 0.62, 0.48), (0.42, 0.25, 0.15), (0.62, 0.42, 0.28), (0.26, 0.15, 0.1), (0.95, 0.75, 0.6)])]
GREENS = [M['g1'], M['g2'], M['g3']]

# ------------------------------------------------------------------ the greenhouse
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 2.6, 6), (30, 0.1, 6), M['wall'])
for x in (-2.4, -1.2, 0.0, 1.2, 2.4):                                         # big window panes
    cube((x, 2.48, 3.1), (0.55, 0.02, 1.6), M['glass'])
    for z in (1.5, 4.7): cube((x, 2.46, z), (0.6, 0.03, 0.03), M['frame'])
    cube((x, 2.46, 3.1), (0.55, 0.03, 0.015), M['frame'])
def plant(loc, s=1.0, kind=0, parent=None):
    e = empty(loc, parent)
    cyl((0, 0, 0.13 * s), 0.14 * s, 0.26 * s, M['pot'] if kind != 2 else M['pot2'], e, verts=12, r2=0.11 * s)
    cyl((0, 0, 0.255 * s), 0.13 * s, 0.02, M['soil'], e, verts=12)
    n = 6 if kind == 0 else 4
    for k in range(n):
        a_ = 2 * math.pi * k / n + random.uniform(-0.3, 0.3)
        r = random.uniform(0.1, 0.18) * s; h = random.uniform(0.35, 0.6) * s
        tube((0, 0, 0.25 * s), (r * math.cos(a_), r * math.sin(a_), h), 0.012 * s, M['g3'], e)
        lf = ico((r * math.cos(a_) * 1.2, r * math.sin(a_) * 1.2, h + 0.03 * s), 0.13 * s, random.choice(GREENS), e, sub=1,
                 scale=(1.0, 0.35, 0.6) if kind != 1 else (0.5, 0.5, 1.4))
        lf.rotation_euler = (random.uniform(-0.4, 0.4), 0, a_)
    return e
for side in (-1, 1):                                                          # plant shelves on both sides
    x0 = side * 2.3
    for z in (0.9, 1.75, 2.6):
        cube((x0, 2.0, z), (0.7, 0.3, 0.025), M['wood'])
        for k in range(3): plant((x0 - 0.45 + 0.45 * k, 2.0, z + 0.025), random.uniform(0.7, 0.9), random.randint(0, 2))
    for xs in (-0.7, 0.7): cube((x0 + xs, 2.0, 1.4), (0.025, 0.3, 1.4), M['wood'])
for x in (-1.5, -0.4, 0.7, 1.7):                                              # hanging plants
    z = random.uniform(4.0, 4.4)
    tube((x, 1.6, z + 0.3), (x, 1.6, 6.0), 0.004, M['wood'])
    e = plant((x, 1.6, z), 0.8, 1)
    for k in range(3):                                                         # trailing vines
        a_ = 2 * math.pi * k / 3
        for j in range(4): ico((x + 0.12 * math.cos(a_), 1.6 + 0.12 * math.sin(a_), z - 0.08 - 0.13 * j), 0.05, M['g2'], None, sub=1, scale=(1, 0.5, 0.8))
for (x, y) in ((-2.0, 1.2), (2.0, 1.0), (-2.6, 0.2)): plant((x, y, 0), 1.6, 0)   # big floor plants
# the potting bench
cube((0, 0.3, 0.88), (1.5, 0.6, 0.04), M['bench'], None, bevel=0.02)
for x in (-1.4, 1.4):
    for y in (-0.22, 0.82): cube((x, y, 0.44), (0.05, 0.05, 0.44), M['wood'])
cube((0, 0.3, 0.25), (1.45, 0.55, 0.02), M['wood'])
for (x, y, s, k) in ((-0.55, -0.05, 0.7, 0), (1.15, 0.05, 0.6, 2), (1.2, 0.55, 0.75, 1), (-0.35, 0.65, 0.55, 2)): plant((x, y, 0.92), s, k)
for k in range(9): ico((random.uniform(-0.9, 1.2), random.uniform(-0.2, 0.3), 0.93), random.uniform(0.02, 0.05), M['soil'], None, sub=1, scale=(1, 1, 0.4))
WC = empty((-1.15, 0.1, 0.92))                                                # watering can
cyl((0, 0, 0.14), 0.12, 0.28, M['ring'], WC, verts=14); tube((0.1, 0, 0.12), (0.32, 0, 0.3), 0.022, M['ring'], WC)
torus((0, 0, 0.32), 0.08, 0.015, M['ring'], WC, rot=(math.pi / 2, 0, 0))

# ------------------------------------------------------------------ the phone on an easel, tilted back toward the camera
PC = Vector((0.35, 0.32, 1.62)); TILT = math.radians(-35)
PHN = empty(PC); PHN.rotation_euler = (TILT, 0, 0)
cube((0, 0, 0), (0.5, 0.03, 0.88), M['phone'], PHN, bevel=0.06)
cube((0, -0.032, 0), (0.47, 0.002, 0.84), M['screen'], PHN)
tube((PC.x - 0.3, 0.75, 0.92), (PC.x - 0.3, 0.45, 1.6), 0.02, M['wood']); tube((PC.x + 0.3, 0.75, 0.92), (PC.x + 0.3, 0.45, 1.6), 0.02, M['wood'])
cube((PC.x, 0.0, 0.95), (0.55, 0.06, 0.03), M['wood'])                       # easel lip
def ph2w(v):
    v = Vector(v); c, s = math.cos(TILT), math.sin(TILT)
    return PC + Vector((v.x, v.y * c - v.z * s, v.y * s + v.z * c))
NRM = (ph2w((0, -1, 0)) - PC).normalized(); UPV = (ph2w((0, 0, 1)) - PC).normalized()

def fern(parent, loc, droop, mfr):
    e = empty(loc, parent)
    flatmesh([(-0.11, 0.0), (0.11, 0.0), (0.085, -0.16), (-0.085, -0.16)], 0.01, M['pot'], e).location = (0, -0.01, -0.02)
    for k in range(7):
        a_ = math.radians(-75 + 25 * k)
        fr = empty((0, -0.015, 0.0), e)
        L = 0.3 if k in (2, 3, 4) else 0.24
        pts = [(0, 0)] + [(0.035 * math.sin(math.pi * j / 6), L * j / 6) for j in range(1, 7)] + [(-0.035 * math.sin(math.pi * j / 6), L * j / 6) for j in range(5, 0, -1)]
        flatmesh(pts, 0.008, mfr, fr)
        fr.rotation_euler = (0, a_ * (1 + 0.8 * droop) + (math.copysign(droop * 1.6, a_) if abs(a_) > 0.05 else droop * 0.5), 0)
    return e
def post(kind):
    e = empty((0, -0.04, 0), PHN)
    cube((-0.33, 0, 0.77), (0.035, 0.004, 0.035), M['g2'] if kind == 0 else M['pot'], e)          # avatar + name
    cube((-0.15, 0, 0.77), (0.12, 0.004, 0.018), M['bar'], e)
    cube((0, 0, 0.36), (0.45, 0.004, 0.36), M['photoA'] if kind == 0 else M['photoB'], e)
    fern(e, (0, -0.005, 0.2), 0.0 if kind == 0 else 0.6, M['g1'] if kind == 0 else M['brown'])
    for k in range(3): cube((-0.36 + 0.09 * k, -0.002, -0.05), (0.025, 0.004, 0.025), M['grey'], e)  # like/comment/share
    t1 = label(e, 'Hello everyone!' if kind == 0 else 'This fern was nearly dead', 0.07, (-0.41, -0.01, -0.16), M['ink'])
    t1.data.align_x = 'LEFT'
    mr = label(e, '... more', 0.065, (-0.41, -0.01, -0.27), M['grey']); mr.data.align_x = 'LEFT'
    e['bs'] = (1, 1, 1)
    return e, t1, mr
PA, PA1, PAM = post(0)
PB, PB1, PBM = post(1)
for o in (PB1, PBM): o['bs'] = (1, 1, 1)
XBARS = []                                                                     # the caption expanding after "more"
for j in range(4):
    b = cube((-0.41 + 0.33, -0.01, -0.29 - 0.11 * j), (0.33 if j < 3 else 0.2, 0.004, 0.02), M['bar'], PB)
    b['bs'] = tuple(b.scale); XBARS.append(b)
MORE_W = lambda: ph2w((-0.3, -0.06, -0.27))

# the giant waving hello-hand, fingers that swipe and tap, ripples, hearts, the hello sticker, gold frame, stars
def hand(m, parent=None):
    e = empty((0, 0, 0), parent)
    cube((0, 0, 0), (0.17, 0.06, 0.18), m, e, bevel=0.05)
    for k in range(4):
        cyl((-0.12 + 0.08 * k, 0, 0.27 + (0.03 if k in (1, 2) else 0)), 0.04, 0.22 + (0.05 if k in (1, 2) else 0), m, e, verts=8, sm=True)
    cyl((0.21, 0, 0.0), 0.045, 0.2, m, e, verts=8, rot=(0, math.radians(-50), 0), sm=True)
    return e
HH = hand(M['yellow']); HH['bs'] = (1, 1, 1)
def finger(m):
    e = empty((0, 0, 0))
    cyl((0, 0, 0.35), 0.065, 0.7, m, e, verts=10, sm=True)
    uvs((0, 0, 0.0), 0.065, m, e)
    cube((0, -0.04, 0.06), (0.04, 0.02, 0.05), SKINS[4] if m != SKINS[4] else SKINS[0], e, bevel=0.015)
    e.rotation_mode = 'QUATERNION'; e['bs'] = (1, 1, 1)
    return e
FING = [finger(SKINS[i]) for i in range(5)]
RINGS = []
for i in range(5):
    r = torus((0, 0, 0), 0.08, 0.012, M['ring'])
    r.rotation_mode = 'QUATERNION'; r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(NRM); r['bs'] = (1, 1, 1); RINGS.append(r)
HEARTS = [heartshape(random.uniform(0.07, 0.12), M['heart']) for _ in range(10)]
STK = empty((0, 0, 0))
cube((0, 0, 0), (0.42, 0.02, 0.13), M['yellow'], STK, bevel=0.05)
label(STK, 'Hello everyone!', 0.1, (0, -0.03, -0.01), M['ink'])
XM = empty((0, -0.06, 0), STK)
for r_ in (25, -25): cube((0, 0, 0), (0.5, 0.02, 0.04), M['red'], XM, rot=(0, math.radians(r_), 0))
GFR = empty((0, -0.05, -0.21), PB)
for (x, z, sx, sz) in ((0, 0.13, 0.46, 0.014), (0, -0.13, 0.46, 0.014), (-0.46, 0, 0.014, 0.13), (0.46, 0, 0.014, 0.13)):
    cube((x, 0, z), (sx, 0.01, sz), M['goldf'], GFR)
TAG = empty((0.18, -0.06, -0.05), PB)
cube((0, 0, 0), (0.2, 0.01, 0.055), M['goldf'], TAG, bevel=0.025)
label(TAG, 'START HERE', 0.055, (0, -0.015, -0.005), M['ink'])
for o in (GFR, TAG): o['bs'] = (1, 1, 1)
STARS = [starshape(random.uniform(0.05, 0.08), M['star']) for _ in range(8)]

# ------------------------------------------------------------------ Priya (the plant-shop owner)
PX = -1.0
pri = empty((PX, 0.95, 0))
body = empty((0, 0, 0), pri)
for dx in (-0.15, 0.15): cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.32, 0.4, M['pants'], body, verts=10, r2=0.31)
cyl((0, 0, 1.84), 0.32, 0.8, M['tee'], body, verts=10, r2=0.37)
cube((0, -0.33, 1.55), (0.27, 0.03, 0.58), M['apron'], body)
for dx in (-0.2, 0.2): cube((dx, -0.32, 2.1), (0.02, 0.03, 0.16), M['apron'], body)   # apron straps
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.05, 0.08), 0.35, M['hair'], head, sub=2, scale=(1.04, 1.02, 0.85))        # hair cap
ico((0, 0.12, 0.42), 0.16, M['hair'], head, sub=1)                                  # high bun
cube((0, -0.27, 0.22), (0.25, 0.06, 0.05), M['hair'], head, rot=(0, math.radians(8), 0))
for dx in (-0.33, 0.33):
    ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
    torus((dx * 1.08, -0.02, -0.12), 0.045, 0.01, M['gold'], head, rot=(0, math.pi / 2, 0))   # hoop earrings
eyes = [ico((dx, -0.31, 0.04), 0.04, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
brows = [cube((dx, -0.31, 0.135), (0.07, 0.015, 0.016), M['hair'], head) for dx in (-0.12, 0.12)]
mouth = cube((0, -0.315, -0.15), (0.07, 0.02, 0.018), M['mouthm'], head); mouth['bs'] = (0.07, 0.02, 0.018)
ico((0, -0.34, -0.03), 0.05, M['skin'], head, sub=1, scale=(0.9, 1, 1.1))
arms = []
for side in (-1, 1):
    pv = empty((side * 0.38, 0, 2.17), body)
    cyl((0, 0, -0.22), 0.1, 0.45, M['tee'], pv, verts=8)
    cyl((0, 0, -0.62), 0.085, 0.42, M['skin'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
HP = plant((0, -0.15, -1.05), 0.9, 0, arms[0])                                      # the revived fern she holds at the end
HP['bs'] = (1, 1, 1)
# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -5, 6), (math.radians(55), 0, math.radians(-38)), 1000, 4, (1.0, 0.86, 0.68))     # warm key
area((4.5, -3, 4), (math.radians(70), 0, math.radians(58)), 360, 3, (0.9, 0.9, 1.0))         # cool fill
area((0, -6, 2.5), (math.radians(90), 0, 0), 230, 6, (1.0, 0.95, 0.9))                        # front fill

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

# ------------------------------------------------------------------ timeline (word times from the voice take, + 0.15 lead)
W_HELLO = T(1.79)
W_TAPPED, W_MORE = T(2.87), T(3.273)
W_MID = T(5.01)
W_THIS, W_DEAD, W_CAME = T(5.789), T(6.786), T(7.414)
W_EVERY, W_MORE2 = T(8.245), T(9.03)
W_SKIP, W_HELLO2 = T(9.823), T(10.325)
W_START, W_MIDSTORY = T(11.04), T(12.002)
for o in HEARTS + STARS + [STK, XM]:
    o['bs'] = (1.0, 1.0, 1.0)

def wide(t, t0, t1):
    x = eo(prog(t, t0, t1 - t0))
    return vlerp((-0.22, -2.6, 2.55), (-0.2, -2.4, 2.55), x), vlerp((-0.22, 0.5, 1.75), (-0.2, 0.5, 1.78), x), 25
def onphone(t, t0, t1, d0, d1, dz=0.08, lens=30):
    x = eio(prog(t, t0, t1 - t0)); d = d0 + (d1 - d0) * x
    look = ph2w((0, 0, dz))
    return look + NRM * d + Vector((0, 0, 0.05)), look, lens

def shot_cam(t):
    if t < S2: return wide(t, 0, S2)
    if t < S3: return onphone(t, S2, S3, 2.5, 2.3, -0.2)
    if t < S4: return wide(t, S3, S4)
    if t < S5: return onphone(t, S4, S5, 1.6, 1.45, -0.25)
    if t < S6: return onphone(t, S5, S6, 2.2, 2.35, -0.35)
    if t < S7: return onphone(t, S6, S7, 2.6, 2.45, 0.1)
    if t < S8: return onphone(t, S7, S8, 1.9, 1.75, -0.22)
    return wide(t, S8, LOGO)

def press_finger(f, tip, approach, depth):
    f.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(approach)
    f.location = tip + approach * depth

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    on_set = t < S2 or S3 <= t < S4 or t >= S8
    pri.location.x = PX if on_set else -30.0
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    show(mouth, (1.1, 1, 1.0))
    for b in brows: b.location.z = 0.135
    show(HP, 1 if t >= S8 else 0)
    if t < S2:               # waves hello along with her caption
        w = spring(t, 0.0, 12, 0.5)
        armL = (0, math.radians((150 + 15 * math.sin(2 * math.pi * 2.4 * t)) * w), 0)
        head.rotation_euler = (0, 0, math.radians(18)); show(mouth, (1.0, 1, 1.8))
        for b in brows: b.location.z = 0.16
    elif S3 <= t < S4:       # points at the phone: a new post
        r = spring(t, S3 + 0.05, 10, 0.6)
        armR = (math.radians(-20 * r), math.radians(-115 * r), 0); head.rotation_euler = (0, 0, math.radians(22 * r))
    elif t >= S8:            # waving, the revived fern in the other hand
        w = spring(t, S8 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(158 * w + 14 * math.sin(2 * math.pi * 2.6 * (t - S8))) * w), 0)
        armL = (math.radians(-70), math.radians(15), 0); show(mouth, (1.1, 1, 1.4))
        head.rotation_euler = (0, 0, math.radians(-6))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR

    # ---- shots 1-2: the giant hello-hand pops out and waves, then droops; a thumb scrolls past
    if t < S3:
        pop = back(prog(t, -0.15, 0.4))
        droop = eio(prog(t, W_MORE - 0.3, 0.5)) if t >= S2 else 0
        HH.location = PC + NRM * 0.5 + UPV * (0.55 - 0.5 * droop) + Vector((0.12, 0, 0))
        HH.rotation_euler = (TILT * 0.4 + 1.2 * droop, 0.45 * math.sin(2 * math.pi * 2.2 * t) * (1 - droop), 0)
        show(HH, 1.15 * pop * (1 - 0.35 * droop) * (1 - prog(t, S3 - 0.25, 0.25)))
    else: show(HH, 0)
    scroll = eio(prog(t, W_TAPPED - 0.02, 0.4)) if t >= S2 else 0
    PA.location = (0, -0.04, 1.9 * scroll)
    show(PA, 1 - prog(scroll, 0.25, 0.45) if t < S4 else 0)
    show(PAM, 1 + 0.15 * math.sin(math.pi * prog(t, W_MORE - 0.1, 0.3)))

    # ---- shot 3: a new post slides in; shot 4: its mid-story caption
    u = eo(prog(t, S3 + 0.15, 0.45)) if t >= S3 else 0
    PB.location = (0, -0.04, -1.9 * (1 - u))
    show(PB, (0.4 + 0.6 * u) if t >= S3 else 0)
    show(PB1, back(prog(t, W_THIS - 0.08, 0.22)) if t >= S4 else 0)
    expand = eo(prog(t, W_MORE2 - 0.1, 0.35)) if t >= S5 else 0
    show(PBM, back(prog(t, W_CAME, 0.22)) * (1 - prog(expand, 0, 0.3)) if t >= S4 else 0)
    for j, b in enumerate(XBARS):
        s_ = eo(prog(t, W_MORE2 - 0.1 + 0.08 * j, 0.3)) if t >= S5 else 0
        show(b, (s_, 1, 1) if s_ > 0.01 else 0)

    # ---- fingers: one lazy scroll (shot 2), then everyone taps "more" (shot 5)
    mw = MORE_W()
    app = (NRM * 0.85 + Vector((0, 0, -0.55))).normalized()
    for i, f in enumerate(FING):
        if i == 0 and S2 <= t < S3:
            a = prog(t, W_TAPPED - 0.25, 0.7)
            tip = ph2w((0.12, -0.05, -0.55 + 1.1 * eio(prog(a, 0.25, 0.6))))
            press_finger(f, tip, app, 0.9 * (1 - math.sin(math.pi * clamp(a))) + 0.02)
            show(f, 1 if 0 < a < 1 else 0)
        elif S5 <= t < S6:
            tp = W_EVERY - 0.15 + 0.17 * i
            a = prog(t, tp, 0.4)
            side = Vector(((-0.08, 0.06, -0.03, 0.09, 0.0)[i], 0, (0.0, 0.03, -0.03, 0.02, 0.0)[i]))
            press_finger(f, mw + side, (app + Vector(((-0.3, 0.25, -0.15, 0.35, 0.05)[i], 0, 0))).normalized(), 0.9 * (1 - math.sin(math.pi * a)) + 0.03)
            show(f, 1 if 0 < a < 1 else 0)
        else: show(f, 0)
    for i, r in enumerate(RINGS):
        tp = W_EVERY - 0.15 + 0.17 * i + 0.2
        a = prog(t, tp, 0.4)
        if S5 <= t < S6 and 0 < a < 1:
            r.location = mw + NRM * 0.03; show(r, 0.4 + 1.6 * eo(a))
        else: show(r, 0)
    for k, h_ in enumerate(HEARTS):
        tp = W_MORE2 + 0.05 * k
        a = prog(t, tp, 1.0)
        if S5 <= t < S6 and t >= tp:
            ang = -1.2 + 2.4 * k / 9
            h_.location = ph2w((0.35 * math.sin(ang) * (0.4 + a), -0.15 - 0.3 * a, 0.35 + 0.5 * a))
            h_.rotation_euler = (TILT, 0.4 * math.sin(4 * t + k), 0)
            show(h_, back(clamp(a * 4)) * (1 - prog(a, 0.7, 0.3)))
        else: show(h_, 0)

    # ---- shot 6: skip the hello (the sticker gets an X and drops)
    if S6 <= t < S7:
        fall = eio(prog(t, W_HELLO2 + 0.3, 0.45))
        STK.location = PC + NRM * 0.65 + UPV * 0.25 + Vector((0, 0, -1.2 * fall))
        STK.rotation_euler = (TILT, math.radians(-6 - 30 * fall), 0)
        show(STK, back(prog(t, S6 + 0.02, 0.25)) * (1 - 0.5 * fall))
        show(XM, back(prog(t, W_HELLO2 - 0.12, 0.18)))
    else: show(STK, 0); show(XM, 0)

    # ---- shot 7: start mid-story (gold frame on the opening line, START HERE)
    show(GFR, back(prog(t, W_START - 0.1, 0.25)) * (1 + 0.04 * math.sin(6 * t)) if t >= S7 else 0)
    show(TAG, back(prog(t, W_MIDSTORY - 0.25, 0.25)) if t >= S7 else 0)
    for k, s_ in enumerate(STARS):
        if S7 <= t < S8:
            a_ = 2 * math.pi * k / 8 + 0.8 * t
            s_.location = ph2w((0.6 * math.cos(a_), -0.2, -0.15 + 0.45 * math.sin(a_)))
            s_.rotation_euler = (TILT, 3 * t + k, 0); show(s_, back(prog(t, W_START - 0.1 + 0.04 * k, 0.25)))
        else: show(s_, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
