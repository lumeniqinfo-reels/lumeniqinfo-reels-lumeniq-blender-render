# "Copy the structure, not the content": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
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
S1, S2, S3, S4, S5, S6, S7, S8, LOGO = 0.0, T(1.844), T(3.344), T(4.407), T(7.782), T(8.886), T(9.906), T(12.034), 15.15
random.seed(42)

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



# ------------------------------------------------------------------ palette (warm candle workshop: terracotta wall, honey wood, lavender rival, teal Mira)
def glassmat(name, tint, alpha=0.15):
    m = mat(name, tint, 0.05)
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
M = dict(
    floor=mat('floor', (0.5, 0.32, 0.18), 0.6),
    wall=mat('wall', (0.78, 0.47, 0.36), 0.9),
    trim=mat('trim', (0.96, 0.9, 0.8), 0.6),
    wood=mat('wood', (0.6, 0.38, 0.18), 0.55),
    bench=mat('bench', (0.72, 0.5, 0.28), 0.5),
    sky=mat('sky', (1.0, 0.92, 0.8), 0.5, emit=3.0),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 1.0),
    goldf=mat('goldf', (1.0, 0.75, 0.2), 0.3, emit=2.5),
    star=mat('star', (1.0, 0.82, 0.3), 0.3, emit=3.0),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screenR=mat('screenR', (0.96, 0.95, 0.94), 0.5, emit=0.25),
    screenM=mat('screenM', (0.96, 0.95, 0.94), 0.5, emit=0.25),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    check=mat('check', (0.15, 0.75, 0.4), 0.3, emit=1.5),
    red=mat('red', (0.92, 0.15, 0.15), 0.4, emit=0.8),
    heart=mat('heart', (1.0, 0.25, 0.4), 0.4, emit=1.2),
    lav=mat('lav', (0.55, 0.38, 0.85), 0.45),
    lavbg=mat('lavbg', (0.86, 0.78, 0.98), 0.5, emit=0.3),
    teal=mat('teal', (0.08, 0.58, 0.55), 0.45),
    sage=mat('sage', (0.5, 0.72, 0.45), 0.45),
    cream=mat('cream', (0.98, 0.9, 0.72), 0.45),
    wax=mat('wax', (0.98, 0.95, 0.88), 0.5),
    amber=glassmat('amber', (1.0, 0.65, 0.25), 0.35),
    flame=mat('flame', (1.0, 0.6, 0.12), 0.3, emit=6.0),
    tealbg=mat('tealbg', (0.75, 0.93, 0.9), 0.5, emit=0.3),
    skin=mat('skin', (0.5, 0.31, 0.2), 0.55),
    hair=mat('hair', (0.16, 0.08, 0.04), 0.6),
    top=mat('top', (0.97, 0.93, 0.84), 0.6),
    cardi=mat('cardi', (0.92, 0.66, 0.12), 0.8),
    apron=mat('apron', (0.35, 0.2, 0.12), 0.7),
    pants=mat('pants', (0.15, 0.15, 0.22), 0.6),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.35),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.12, 0.02, 0.03), 0.4),
    rim=mat('rim', (0.1, 0.06, 0.04), 0.3, 0.6),
)
DIMM = glassmat('dim', (0.02, 0.02, 0.03), 0.0)
BUBC = [(0.98, 0.55, 0.5), (0.5, 0.75, 0.98), (0.98, 0.8, 0.3), (0.55, 0.88, 0.6), (0.8, 0.6, 0.98)]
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

def heartshape(s, m, parent=None):
    pts = []
    for k in range(28):
        a_ = 2 * math.pi * k / 28
        pts.append((s * 16 * math.sin(a_) ** 3 / 16, s * (13 * math.cos(a_) - 5 * math.cos(2 * a_) - 2 * math.cos(3 * a_) - math.cos(4 * a_)) / 16))
    return flatmesh(pts, s * 0.35, m, parent)

# ------------------------------------------------------------------ the candle workshop
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 1.9, 6), (30, 0.1, 6), M['wall'])
cube((0, 1.78, 0.12), (30, 0.03, 0.12), M['trim'])
JARC = [M['lav'], M['teal'], M['cream'], M['sage'], M['wax']]
def jar(loc, r, h, wm, parent=None, lit=True):
    e = empty(loc, parent)
    cyl((0, 0, h / 2), r, h, M['amber'], e, verts=14, sm=True)
    cyl((0, 0, h * 0.4), r * 0.9, h * 0.8, wm, e, verts=14, sm=True)
    f = ico((0, 0, h * 0.8 + r * 0.45), r * 0.3, M['flame'], e, sub=1, scale=(1, 1, 1.9)) if lit else None
    return e, f
SHELF_F = []
for side in (-1, 1):                                                        # candle shelves on both outer walls
    for j, z in enumerate((3.75, 2.95, 2.15)):
        x0 = side * 2.35
        cube((x0, 1.65, z), (0.5, 0.17, 0.025), M['wood'], None)
        for k in range(4):
            _, f = jar((x0 - 0.36 + 0.24 * k, 1.62, z + 0.025), 0.07, 0.16, JARC[(j + k + side) % 5])
            SHELF_F.append(f)
# workbench
cube((0.0, -0.2, 1.05), (1.4, 0.4, 0.04), M['bench'], None, bevel=0.02)
cube((0.0, -0.55, 0.52), (1.36, 0.04, 0.5), M['wood'])
for x in (-1.25, 1.25): cube((x, -0.2, 0.52), (0.06, 0.36, 0.5), M['wood'])
for z in (1.95, 1.3):                                                         # candle shelves under the phones
    cube((0, 1.65, z), (1.05, 0.15, 0.025), M['wood'], None)
    for k in range(8):
        _, f = jar((-0.88 + 0.25 * k, 1.62, z + 0.025), 0.075, 0.17 if k % 3 else 0.22, JARC[(k + int(z * 10)) % 5])
        SHELF_F.append(f)
BENCH_F = []
for (x, wm, r, h) in ((-1.0, M['teal'], 0.09, 0.2), (-0.78, M['sage'], 0.07, 0.15), (0.85, M['cream'], 0.09, 0.22), (1.07, M['teal'], 0.07, 0.15)):
    _, f = jar((x, -0.25, 1.09), r, h, wm); BENCH_F.append(f)
cyl((0.55, -0.15, 1.2), 0.11, 0.22, M['dark'], None, verts=16)               # melting pot
tube((0.66, -0.15, 1.27), (0.8, -0.15, 1.3), 0.015, M['dark'])

# ------------------------------------------------------------------ the two giant phones (rival left, Mira right)
RP, MP = Vector((-0.5, 1.7, 3.0)), Vector((0.5, 1.7, 3.0))
def phone(loc, scr):
    e = empty(loc)
    cube((0, 0, 0), (0.44, 0.03, 0.82), M['phone'], e, bevel=0.06)
    cube((0, -0.032, 0), (0.41, 0.002, 0.78), scr, e)
    for k in range(4): cyl((-0.27 + 0.18 * k, -0.04, -0.7), 0.028, 0.01, M['white'], e, verts=12, rot=(math.pi / 2, 0, 0))
    return e
RPh, MPh = phone(RP, M['screenR']), phone(MP, M['screenM'])
def content_card(parent, loc=(0, 0, 0)):
    """the rival's reel: a lavender candle on a lilac card"""
    e = empty(loc, parent)
    cube((0, -0.035, 0.08), (0.37, 0.004, 0.6), M['lavbg'], e)
    cyl((0, -0.06, -0.05), 0.15, 0.42, M['lav'], e, verts=18, sm=True)
    cyl((0, -0.06, 0.17), 0.005, 0.06, M['dark'], e, verts=6)
    f = ico((0, -0.06, 0.25), 0.04, M['flame'], e, sub=1, scale=(1, 1, 2.0))
    for k in range(3): cube((-0.2 + 0.2 * k, -0.04, -0.4), (0.07, 0.004, 0.012), M['white'], e)
    return e, f
RC, RCF = content_card(RPh)
CC, CCF = content_card(MPh)                                                 # her exact copy
GC, GCF = content_card(None)                                                # a flying ghost of the copy
STAMP = empty((0, -0.24, -0.4), MPh)
cube((0, 0, 0), (0.24, 0.01, 0.085), M['red'], STAMP, bevel=0.02)
label(STAMP, 'COPY', 0.11, (0, -0.015, -0.005), M['white'])
STAMP.rotation_euler = (0, math.radians(-10), 0)
DIM = cube((0, -0.25, 0), (0.42, 0.002, 0.8), DIMM, MPh)
DIM['bs'] = tuple(DIM.scale)

# the structure: three gold slot frames with tags (one set flies from the rival to Mira, one set stays on the rival for the hero)
SLOT_Z = (0.47, 0.0, -0.47)
TAGS = ('?', 'REVEAL', 'CLOSE-UP')
def slotframe(i, parent=None):
    e = empty((0, 0, 0), parent)
    w, h, th = 0.36, 0.2, 0.016
    for (x, z, sx, sz) in ((0, h, w + th, th), (0, -h, w + th, th), (-w, 0, th, h), (w, 0, th, h)):
        cube((x, 0, z), (sx, 0.012, sz), M['goldf'], e)
    tg = empty((-0.19, -0.02, 0.09), e)
    cube((0, 0, 0), (0.15 if i else 0.06, 0.008, 0.05), M['white'], tg, bevel=0.015)
    label(tg, TAGS[i], 0.055 if i else 0.08, (0, -0.012, -0.004), M['ink'])
    return e, tg
FRM = [slotframe(i) for i in range(3)]                                      # the flying set (world space)
RFR = [slotframe(i, RPh) for i in range(3)]                                  # the rival's set, hero shot
for i, (f, tg) in enumerate(RFR): f.location = (0, -0.05, SLOT_Z[i])
MC = []                                                                      # her own candles, one per slot
for i, wm in enumerate((M['teal'], M['sage'], M['cream'])):
    e = empty((0.14, -0.07, SLOT_Z[i] - 0.13), MPh)
    _, f = jar((0, 0, 0), 0.085, 0.19, wm, e)
    MC.append((e, f))

# hearts bursting out of the rival's reel; mini phones for the spread; viewers; badge; X; stars
HEARTS = [heartshape(random.uniform(0.12, 0.2), M['heart']) for _ in range(12)]
HDIR = [Vector((math.cos(a_) * 1.1, -random.uniform(0.5, 1.1), math.sin(a_) * 1.0 + 0.2)) for a_ in [2 * math.pi * k / 12 + 0.3 for k in range(12)]]
for h_ in HEARTS: h_.rotation_euler = (0, 0, 0)
MINI = []
for k in range(11):
    a_ = math.radians(-60 + 300 * k / 10)
    e = empty((MP.x + 1.15 * math.cos(a_), 1.72, MP.z + 1.35 * math.sin(a_)))
    cube((0, 0, 0), (0.13, 0.012, 0.24), M['phone'], e, bevel=0.02)
    cube((0, -0.013, 0), (0.115, 0.002, 0.22), M['tealbg'], e)
    cyl((0, -0.03, -0.03), 0.045, 0.12, M['teal'], e, verts=12, sm=True)
    ico((0, -0.03, 0.06), 0.017, M['flame'], e, sub=1, scale=(1, 1, 1.9))
    e['bs'] = (1.45, 1.45, 1.45); MINI.append((e, a_))
def viewer(m, bub):
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.075, 0.03, m, e, verts=20, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.03, 0.018), 0.026, M['white'], e); uvs((0, -0.03, -0.035), 0.04, M['white'], e, scale=(1, 0.4, 0.5))
    b = empty((0.0, -0.02, 0.2), e)
    cube((0, 0, 0), (0.17, 0.01, 0.07), M['white'], b, bevel=0.03)
    flatmesh([(-0.03, -0.06), (0.03, -0.06), (-0.04, -0.12)], 0.01, M['white'], b)
    label(b, bub, 0.062, (0, -0.02, -0.005), M['ink'])
    e.scale = (0, 0, 0); return e, b
VS = [viewer(VM[i], 'SEEN IT') for i in range(4)]
BADGE = empty((0, 0, 0))
cyl((0, 0, 0), 0.16, 0.04, M['check'], BADGE, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
flatmesh([(-0.08, 0.0), (-0.03, -0.06), (0.08, 0.07), (0.06, 0.09), (-0.03, -0.02), (-0.06, 0.02)], 0.02, M['white'], BADGE).location = (0, -0.03, 0)
XM = empty((0, 0, 0))
for r_ in (45, -45): cube((0, -0.05, 0), (0.3, 0.02, 0.045), M['red'], XM, rot=(0, math.radians(r_), 0))
STARS = [starshape(random.uniform(0.05, 0.09), M['star']) for _ in range(8)]

# ------------------------------------------------------------------ Mira (the candle maker)
MX = -1.35
mira = empty((MX, 0.55, 0))
body = empty((0, 0, 0), mira)
for dx in (-0.15, 0.15):
    cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.33, 0.4, M['pants'], body, verts=10, r2=0.32)
cyl((0, 0, 1.84), 0.33, 0.8, M['cardi'], body, verts=10, r2=0.39)
cube((0, -0.34, 1.95), (0.1, 0.02, 0.32), M['top'], body)                   # the top under her open cardigan
cube((0, -0.35, 1.45), (0.27, 0.03, 0.5), M['apron'], body)
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.04, 0.1), 0.36, M['hair'], head, sub=2, scale=(1.08, 1.05, 0.78))  # bob cap
for dx in (-0.3, 0.3):
    ico((dx, 0.07, -0.1), 0.24, M['hair'], head, sub=1, scale=(0.42, 1.0, 1.15))  # bob sides
cube((0, -0.27, 0.22), (0.27, 0.05, 0.06), M['hair'], head)                  # fringe
for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
eyes = [ico((dx, -0.31, 0.03), 0.04, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
for dx in (-0.12, 0.12): torus((dx, -0.33, 0.03), 0.075, 0.011, M['rim'], head, rot=(math.pi / 2, 0, 0))  # round glasses
cube((0, -0.335, 0.04), (0.045, 0.008, 0.008), M['rim'], head)
brows = [cube((dx, -0.31, 0.135), (0.07, 0.015, 0.016), M['hair'], head) for dx in (-0.12, 0.12)]
mouth = ico((0, -0.31, -0.16), 0.05, M['mouthm'], head, sub=1, scale=(1.4, 0.5, 0.4))
arms = []
for side in (-1, 1):
    pv = empty((side * 0.4, 0, 2.17), body)
    cyl((0, 0, -0.22), 0.1, 0.45, M['cardi'], pv, verts=8)
    cyl((0, 0, -0.62), 0.085, 0.42, M['skin'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
HG = empty((0, -0.1, -0.98), arms[0])                                        # the candle she holds at the end
_, HGF = jar((0, 0, 0), 0.08, 0.18, M['teal'], HG)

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
FLAMES = [f for f in SHELF_F + BENCH_F + [RCF, CCF, GCF, HGF] + [f for _, f in MC] if f]
for f in FLAMES: f['bs'] = tuple(f.scale)

W_RIVAL, W_BLEW = T(0.235), T(1.214)
W_COPIED, W_EXACT = T(2.13), T(2.702)
W_CARED = T(3.785)
W_SHAPE, W_Q, W_REV, W_CLOSE = T(5.44), T(5.804), T(6.444), T(7.008)
W_OWN, W_CANDLES = T(8.02), T(8.257)
W_SPREAD = T(9.332)
W_STRUCT, W_NOT, W_CONTENT = T(10.398), T(10.914), T(11.356)
WORD_TAG = (W_Q, W_REV, W_CLOSE)

def slot_world(i, ph=MP): return ph + Vector((0, -0.05, SLOT_Z[i]))

def shot_cam(t):
    if t < S2:   # Mira and the rival's phone: it bursts with hearts
        x = eo(prog(t, -0.3, S2 + 0.3)); return vlerp((-0.95, -2.45, 2.6), (-0.95, -2.2, 2.6), x), vlerp((-0.95, 1.0, 2.6), (-0.95, 1.0, 2.65), x), 30
    if t < S3:   # both phones: she copies it, stamp
        x = eio(prog(t, S2, S3 - S2)); return vlerp((0.0, -1.5, 2.55), (0.0, -1.35, 2.55), x), vlerp((0, 1.7, 2.55), (0, 1.7, 2.55), x), 30
    if t < S4:   # close on her phone: viewers pass, SEEN IT
        x = eio(prog(t, S3, S4 - S3)); return vlerp((MP.x, -1.0, MP.z - 0.25), (MP.x, -1.15, MP.z - 0.25), x), vlerp(MP - Vector((0, 0, 0.25)), MP - Vector((0, 0, 0.25)), x), 30
    if t < S5:   # both phones: the shape lifts off the rival's reel and lands on hers
        x = eio(prog(t, S4, S5 - S4)); return vlerp((0.0, -1.55, 2.55), (0.0, -1.35, 2.55), x), vlerp((0, 1.7, 2.55), (0, 1.7, 2.55), x), 30
    if t < S6:   # close: her own candles fill the slots
        x = eio(prog(t, S5, S6 - S5)); return vlerp((MP.x, -1.0, MP.z - 0.3), (MP.x, -0.85, MP.z - 0.3), x), vlerp(MP - Vector((0, 0, 0.3)), MP - Vector((0, 0, 0.3)), x), 30
    if t < S7:   # pull back: it spreads to phone after phone
        x = eo(prog(t, S6, S7 - S6)); return vlerp((MP.x, -0.9, MP.z - 0.1), (MP.x, -2.0, MP.z - 0.1), x), vlerp(MP - Vector((0, 0, 0.1)), MP - Vector((0, 0, 0.1)), x), 26
    if t < S8:   # hero: same structure on both phones, not the same content
        x = eio(prog(t, S7, S8 - S7)); return vlerp((0.2, -1.7, 2.1), (0.1, -1.5, 2.15), x), vlerp((0, 1.7, 2.75), (0, 1.7, 2.75), x), 30
    x = eo(prog(t, S8, LOGO - S8))  # wide: she waves with a lit candle
    return vlerp((-0.85, -3.1, 2.45), (-0.85, -2.85, 2.45), x), vlerp((-0.85, 1.0, 2.4), (-0.85, 1.0, 2.45), x), 30

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    on_set = t < S2 or t >= S8
    mira.location.x = MX if on_set else -30.0
    RPh.location = RP if not (S3 <= t < S4 or S5 <= t < S7) else RP + Vector((-30, 0, 0))
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    mouth.scale = (1.4, 0.5, 0.4)
    for b in brows: b.location.z = 0.135
    show(HG, 1 if t >= S8 else 0)
    if t < S2:               # startled: the rival's reel explodes with hearts
        s_ = spring(t, 0.05, 14, 0.4)
        armL = (math.radians(-30 * s_), math.radians(55 * s_), 0); armR = (math.radians(-30 * s_), math.radians(-55 * s_), 0)
        mouth.scale = (0.9, 0.5, 1.3); head.rotation_euler = (math.radians(-6 * s_), 0, math.radians(25 * s_))
        for b in brows: b.location.z = 0.18
    elif t < S3:             # points at her own phone as the copy lands
        r = spring(t, W_COPIED - 0.1, 10, 0.6)
        armR = (math.radians(-20 * r), math.radians(-120 * r), 0); head.rotation_euler = (0, 0, math.radians(-25 * r))
        mouth.scale = (1.9, 0.5, 0.6)
    elif S4 <= t < S5:       # reaches to the rival's phone, then to hers
        a1 = spring(t, S4 + 0.1, 10, 0.6) * (1 - eio(prog(t, W_SHAPE + 0.1, 0.4)))
        a2 = spring(t, W_SHAPE + 0.2, 10, 0.6)
        armL = (math.radians(-15 * a1), math.radians(125 * a1), 0); armR = (math.radians(-15 * a2), math.radians(-125 * a2), 0)
        head.rotation_euler = (0, 0, math.radians(25 * a1 - 25 * a2)); mouth.scale = (1.6, 0.5, 0.7)
    elif S7 <= t < S8:       # proud, looking at her phone
        armL = (math.radians(-10), math.radians(20), 0); head.rotation_euler = (0, 0, math.radians(-15)); mouth.scale = (1.9, 0.5, 0.6)
    elif t >= S8:            # waving, candle in the other hand
        w = spring(t, S8 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(135 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S8))) * w), 0)
        armL = (math.radians(-70), math.radians(15), 0); mouth.scale = (1.9, 0.5, 0.6)
        head.rotation_euler = (0, 0, math.radians(6))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR

    # flames flicker
    for k, f in enumerate(FLAMES):
        fl = 1 + 0.12 * math.sin(17 * t + 2.3 * k) + 0.06 * math.sin(29 * t + k)
        b_ = f['bs']; f.scale = (b_[0] * (2 - fl), b_[1], b_[2] * fl)

    # ---- shot 1: the rival's reel bursts with hearts
    pop = back(prog(t, 0.0, 0.3)) if t < S2 else 1.0
    RPh.scale = (1, 1, 1) if t >= S2 else tuple([0.92 + 0.08 * pop] * 3)
    for k, h_ in enumerate(HEARTS):
        if t < S2 + 0.3:
            u = eo(prog(t, -0.3 + 0.03 * k, 1.4))
            h_.location = RP + Vector((0, -0.1, 0)) + HDIR[k] * (0.15 + 1.2 * u) + Vector((0, 0, -0.25 * u * u))
            h_.rotation_euler = (0, 0.6 * math.sin(3 * t + k), 0)
            show(h_, back(prog(t, -0.2 + 0.03 * k, 0.25)) * (1 - prog(t, 1.4, 0.5)))
        else: show(h_, 0)

    # ---- shot 2: the exact copy flies over and gets stamped
    if S2 <= t < S3 + 0.01 and t < W_COPIED + 0.5:
        u = eio(prog(t, W_COPIED - 0.15, 0.55))
        GC.location = vlerp(RP + Vector((0, -0.05, 0)), MP + Vector((0, -0.05, 0)), u) + Vector((0, -0.6 * math.sin(math.pi * u), 0.35 * math.sin(math.pi * u)))
        GC.rotation_euler = (0, 0.4 * math.sin(math.pi * u), 0)
        show(GC, 1 if 0 < u < 0.99 else 0)
    elif S7 <= t < S8 and t >= W_NOT - 0.2:   # hero: the content hovers between the phones and gets an X
        GC.location = Vector((0.0, 1.15, 4.12)); GC.rotation_euler = (0, 0.12 * math.sin(3 * t), 0)
        show(GC, 0.36 * back(prog(t, W_NOT - 0.2, 0.25)) * (1 - prog(t, S8 - 0.3, 0.3)))
    else: show(GC, 0)
    cc_on = (W_COPIED + 0.38 <= t < W_SHAPE + 0.05)
    show(CC, (1 - eio(prog(t, W_SHAPE - 0.2, 0.25))) if cc_on else 0)
    show(STAMP, back(prog(t, W_EXACT - 0.05, 0.2)) * 1.0 * (1 - eio(prog(t, W_SHAPE - 0.2, 0.25))) if W_EXACT - 0.05 <= t < W_SHAPE + 0.05 else 0)
    if W_EXACT - 0.05 <= t < W_EXACT + 0.25: STAMP.location.y = -0.24 - 0.25 * (1 - eo(prog(t, W_EXACT - 0.05, 0.15)))
    else: STAMP.location.y = -0.24

    # ---- shot 3: nobody cared (viewers drift past, the screen dims)
    DIMM.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.45 * eio(prog(t, W_CARED - 0.2, 0.5)) if S3 <= t < S4 else 0.0
    show(DIM, 1 if S3 <= t < S4 else 0)
    for i, (v, b) in enumerate(VS):
        u = t - (S3 - 0.05) - 0.22 * i
        if S3 <= t < S4 and 0 <= u < 1.3:
            z = MP.z + (0.25, -0.2, 0.05, -0.45)[i]
            v.location = Vector((MP.x - 0.75 + 1.5 * (u / 1.3), MP.y - 0.35, z + 0.03 * math.sin(5 * u)))
            show(v, 1.2 * back(clamp(u / 0.2))); b.rotation_euler = (0, 0.15 * math.sin(6 * u), 0)
        else: show(v, 0)

    # ---- shots 4-7: the structure (gold slot frames) lifts off the rival's reel and lands on hers
    for i, (f, tg) in enumerate(FRM):
        if t < S4: show(f, 0); continue
        appear = back(prog(t, S4 + 0.25 + 0.08 * i, 0.25))
        ta = W_SHAPE - 0.25 + 0.12 * i
        u = eio(prog(t, ta, 0.55))
        f.location = slot_world(i, RP).lerp(slot_world(i, MP), u) + Vector((0, -0.7, 0.3)) * math.sin(math.pi * u)
        f.rotation_euler = (0, 0.5 * math.sin(math.pi * u), 0)
        pulse = 1 + (0.06 * math.sin(math.pi * prog(t, W_STRUCT - 0.05, 0.35)) if S7 <= t < S8 else 0)
        on = S4 <= t < S8
        show(f, appear * (1 + 0.15 * math.sin(math.pi * u)) * pulse if on else 0)
        tag_on = t >= WORD_TAG[i] - 0.05 or t >= S5
        show(tg, back(prog(t, WORD_TAG[i] - 0.05, 0.22)) if tag_on else 0)
    for i, (f, tg) in enumerate(RFR):
        on = S7 <= t < S8
        pulse = 1 + 0.06 * math.sin(math.pi * prog(t, W_STRUCT - 0.05, 0.35))
        show(f, back(prog(t, S7 + 0.05 + 0.06 * i, 0.25)) * pulse if on else 0); show(tg, 1)
    for i, (e, fl) in enumerate(MC):
        tp = (W_OWN - 0.12, W_OWN + 0.12, W_CANDLES + 0.08)[i]
        show(e, back(prog(t, tp, 0.25)) if S5 <= t < S8 and t >= tp - 0.001 else 0)
    show(RC, 1)

    # ---- shot 6: it spreads (mini phones light up around hers)
    for k, (e, a_) in enumerate(MINI):
        tp = W_SPREAD - 0.25 + 0.06 * k
        show(e, 0.85 * back(prog(t, tp, 0.25)) if S6 <= t < S7 and t >= tp else 0)
    emit_of(M['screenM']).default_value = 0.25 + (0.5 * math.sin(math.pi * prog(t, W_SPREAD - 0.3, 0.6)) if S6 <= t < S7 else 0)

    # ---- shot 7: check badge on her phone, X on the copied content, stars
    if S7 <= t < S8:
        BADGE.location = MP + Vector((0.34, -0.12, 0.72)); show(BADGE, 1.1 * back(prog(t, W_STRUCT + 0.05, 0.3)))
        XM.location = Vector((0.0, 1.05, 4.12)); show(XM, 0.36 * back(prog(t, W_CONTENT - 0.15, 0.22)) * (1 - prog(t, S8 - 0.3, 0.3)))
    else: show(BADGE, 0); show(XM, 0)
    for k, s_ in enumerate(STARS):
        if S7 <= t < S8:
            a_ = 2 * math.pi * k / 8 + 0.8 * t
            s_.location = MP + Vector((0.6 * math.cos(a_), -0.2, 0.95 * math.sin(a_)))
            s_.rotation_euler = (0, 3 * t + k, 0); show(s_, back(prog(t, W_STRUCT - 0.1 + 0.04 * k, 0.25)))
        else: show(s_, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
