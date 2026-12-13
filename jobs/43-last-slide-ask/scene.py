# "Put your ask on the last slide": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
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
S1, S2, S3, S4, S5, S6, S7, S8, LOGO = 0.0, T(2.238), T(3.539), T(5.547), T(6.565), T(8.273), T(10.374), T(12.496), 15.95
random.seed(43)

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


# ------------------------------------------------------------------ palette (cosy used-bookshop: dusty blue wall, honey wood, colourful spines, a gold-and-red "pretty cover")
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.82, 0.95, 1)
M = dict(
    floor=mat('floor', (0.42, 0.26, 0.15), 0.6),
    wall=mat('wall', (0.26, 0.38, 0.5), 0.9),
    trim=mat('trim', (0.93, 0.9, 0.82), 0.6),
    wood=mat('wood', (0.56, 0.34, 0.16), 0.55),
    counter=mat('counter', (0.66, 0.44, 0.24), 0.5),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 1.0),
    goldf=mat('goldf', (1.0, 0.75, 0.2), 0.3, emit=2.5),
    star=mat('star', (1.0, 0.82, 0.3), 0.3, emit=3.0),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.96, 0.95, 0.94), 0.5, emit=0.25),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    grey=mat('grey', (0.55, 0.57, 0.6), 0.5, emit=0.2),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    red=mat('red', (0.8, 0.1, 0.12), 0.45),
    cream=mat('cream', (0.99, 0.94, 0.82), 0.5, emit=0.35),
    lamp=mat('lamp', (1.0, 0.85, 0.55), 0.3, emit=5.0),
    skin=mat('skin', (0.44, 0.27, 0.17), 0.55),
    beard=mat('beard', (0.8, 0.79, 0.76), 0.7),
    cap=mat('cap', (0.3, 0.27, 0.24), 0.8),
    shirt=mat('shirt', (0.78, 0.36, 0.16), 0.7),
    vest=mat('vest', (0.18, 0.42, 0.28), 0.85),
    pants=mat('pants', (0.16, 0.15, 0.2), 0.6),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.35, 0.1, 0.08), 0.5),
)
BOOKC = [(0.85, 0.25, 0.2), (0.15, 0.45, 0.75), (0.95, 0.75, 0.2), (0.2, 0.6, 0.4), (0.6, 0.3, 0.65), (0.95, 0.5, 0.3), (0.9, 0.88, 0.8), (0.12, 0.2, 0.35)]
BM = [mat('b%d' % i, c, 0.6) for i, c in enumerate(BOOKC)]
BG = [mat('bg%d' % i, c, 0.5, emit=0.3) for i, c in enumerate([(0.98, 0.86, 0.8), (0.8, 0.9, 0.98), (0.99, 0.94, 0.75), (0.82, 0.95, 0.86), (0.99, 0.93, 0.84)])]
VM = [mat('v%d' % i, c, 0.5, emit=0.5) for i, c in enumerate([(0.98, 0.55, 0.5), (0.5, 0.75, 0.98), (0.98, 0.8, 0.3), (0.55, 0.88, 0.6), (0.8, 0.6, 0.98)])]

# ------------------------------------------------------------------ the bookshop
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 1.9, 6), (30, 0.1, 6), M['wall'])
cube((0, 1.78, 0.12), (30, 0.03, 0.12), M['trim'])
def books(x0, x1, y, z, depth=0.13, lean=True):
    x = x0
    while x < x1 - 0.05:
        w = random.uniform(0.035, 0.06); h = random.uniform(0.17, 0.27)
        if x + 2 * w > x1: break
        r = (0, math.radians(random.choice((0, 0, 0, 8)) if lean else 0), 0)
        b = cube((x + w, y, z + h), (w, depth, h), random.choice(BM), None, rot=r)
        if random.random() < 0.5: cube((0, -1.01, 0.4), (1.02, 0.02, 0.06), M['gold'], b)   # a gold band on some spines
        x += 2 * w + 0.008
for side in (-1, 1):                                                         # tall bookcases on both outer walls
    x0 = side * 2.4
    cube((x0, 1.72, 2.4), (0.62, 0.16, 0.02), M['wood']); cube((x0, 1.72, 4.6), (0.62, 0.16, 0.02), M['wood'])
    for xs in (-0.62, 0.62): cube((x0 + xs, 1.65, 2.5), (0.03, 0.2, 2.5), M['wood'])
    for z in (0.5, 1.25, 2.0, 2.75, 3.5, 4.25):
        cube((x0, 1.65, z), (0.62, 0.2, 0.02), M['wood'])
        books(x0 - 0.58, x0 + 0.58, 1.66, z + 0.02)
for z in (1.95, 1.3):                                                         # shelves under the phone
    cube((0.3, 1.65, z), (1.05, 0.15, 0.025), M['wood'])
    books(-0.72, 1.32, 1.66, z + 0.025, 0.1)
# the counter, with stacks of books and a little lamp
cube((-0.2, -0.2, 1.05), (1.6, 0.4, 0.04), M['counter'], None, bevel=0.02)
cube((-0.2, -0.55, 0.52), (1.56, 0.04, 0.5), M['wood'])
for x in (-1.65, 1.25): cube((x, -0.2, 0.52), (0.06, 0.36, 0.5), M['wood'])
for (x, n) in ((-0.15, 4), (0.95, 3)):
    z = 1.09
    for k in range(n):
        h = random.uniform(0.03, 0.045)
        cube((x + random.uniform(-0.03, 0.03), -0.25, z + h), (0.2 - 0.015 * k, 0.15, h), BM[(k * 3 + n) % 8], None, rot=(0, 0, math.radians(random.uniform(-8, 8))))
        z += 2 * h + 0.004
cyl((0.45, -0.15, 1.1), 0.09, 0.03, M['ink'], None, verts=14)               # desk lamp
tube((0.45, -0.15, 1.1), (0.5, -0.12, 1.42), 0.012, M['ink'])
cyl((0.55, -0.12, 1.43), 0.11, 0.12, M['vest'], None, verts=14, r2=0.05, rot=(math.radians(25), 0, 0))
ico((0.55, -0.15, 1.38), 0.04, M['lamp'], None, sub=1)

# ------------------------------------------------------------------ the giant phone and the carousel
P = Vector((0.3, 1.7, 3.0))
PHN = empty(P)
cube((0, 0, 0), (0.44, 0.03, 0.82), M['phone'], PHN, bevel=0.06)
cube((0, -0.032, 0), (0.41, 0.002, 0.78), M['screen'], PHN)
for k in range(4): cube((-0.27 + 0.18 * k, -0.04, 0.66), (0.06, 0.003, 0.012), M['grey'], PHN)   # a little header
CZ = 0.1                                                                     # card centre height on the screen
DOTS = []
for k in range(5):
    d = uvs((-0.12 + 0.06 * k, -0.045, CZ - 0.5), 0.016, M['grey'], PHN); d['bs'] = (1, 1, 1); DOTS.append(d)
GDOT = uvs((0.12, -0.05, CZ - 0.5), 0.024, M['goldf'], PHN); GDOT['bs'] = (1, 1, 1)

def book_icon(parent, loc, s, bm, title=True):
    e = empty(loc, parent)
    cube((0, 0, 0), (0.13 * s, 0.02, 0.18 * s), bm, e, bevel=0.01 * s)
    cube((-0.105 * s, -0.021, 0), (0.018 * s, 0.003, 0.18 * s), M['ink'], e)                  # spine shadow
    if title:
        cube((0.01 * s, -0.022, 0.07 * s), (0.08 * s, 0.003, 0.018 * s), M['white'], e)
        cube((0.01 * s, -0.022, 0.025 * s), (0.055 * s, 0.003, 0.01 * s), M['white'], e)
    return e
def card(k):
    e = empty((0, 0, 0))
    cube((0, 0, 0), (0.37, 0.006, 0.37), BG[k], e)
    if k < 4:
        book_icon(e, (0.0, -0.02, 0.0), 1.45, BM[(0, 1, 3, 4)[k]])
    else:                                                                     # the pretty cover: red cloth, gold frame, gold star
        b = book_icon(e, (0.0, -0.02, 0.0), 1.6, M['red'], title=False)
        for (x, z, sx, sz) in ((0, 0.22, 0.17, 0.012), (0, -0.22, 0.17, 0.012), (-0.16, 0, 0.012, 0.22), (0.17, 0, 0.012, 0.22)):
            cube((x + 0.01, -0.025, z), (sx, 0.004, sz), M['gold'], b)
        starshape(0.075, M['gold'], b).location = (0.01, -0.03, 0.04)
    e['bs'] = (1, 1, 1)
    return e
CARDS = [card(k) for k in range(5)]
# the back of the last card: the question slide
QB = empty((0, 0.012, 0), CARDS[4]); QB.rotation_euler = (0, 0, math.pi)
cube((0, 0, 0), (0.37, 0.006, 0.37), M['cream'], QB)
Q1 = label(QB, 'WHICH ONE', 0.115, (0, -0.02, 0.22), M['ink'])
Q2 = label(QB, 'SHOULD I HOLD?', 0.085, (0, -0.02, 0.09), M['red'])
QBK = []
for i, bm in enumerate((BM[1], BM[3], BM[5])):
    e = empty((-0.22 + 0.22 * i, -0.02, -0.16), QB)
    book_icon(e, (0, 0, 0), 0.75, bm)
    label(e, str(i + 1), 0.07, (0, -0.03, -0.2), M['ink'])
    e['bs'] = (1, 1, 1); QBK.append(e)
for o in (Q1, Q2): o['bs'] = tuple(o.scale)
# gold frame for the hero (around the last card)
GFR = empty((0, 0, 0))
for (x, z, sx, sz) in ((0, 0.4, 0.42, 0.02), (0, -0.4, 0.42, 0.02), (-0.4, 0, 0.02, 0.4), (0.4, 0, 0.02, 0.4)):
    cube((x, 0, z), (sx, 0.012, sz), M['goldf'], GFR)
ARROW = empty((0, 0, 0))
flatmesh([(0.0, 0.0), (0.22, 0.17), (0.22, 0.07), (0.55, 0.07), (0.55, -0.07), (0.22, -0.07), (0.22, -0.17)], 0.04, M['goldf'], ARROW)
ATAG = empty((0.36, -0.04, -0.26), ARROW)
cube((0, 0, 0), (0.24, 0.01, 0.07), M['white'], ATAG, bevel=0.03)
label(ATAG, 'ASK HERE', 0.07, (0, -0.02, -0.005), M['ink'])

# viewers riding the carousel, an empty comment bar, comment bubbles
def viewer(m):
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.085, 0.03, m, e, verts=20, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.03, 0.02), 0.03, M['white'], e); uvs((0, -0.03, -0.04), 0.045, M['white'], e, scale=(1, 0.4, 0.5))
    e.scale = (0, 0, 0); return e
VS = [viewer(VM[i]) for i in range(5)]
NOC = empty((0, 0, 0))
cube((0, 0, 0), (0.28, 0.01, 0.06), M['white'], NOC, bevel=0.03)
label(NOC, 'no comments', 0.06, (0, -0.02, -0.005), M['grey'])
BTXT = ('THE RED ONE!', 'HOLD NO. 2', 'THE BLUE ONE', 'SAVE ME 3!', 'NO. 1 PLEASE', 'THE GREEN ONE')
BUBS = []
for j, txt in enumerate(BTXT):
    e = empty((0, 0, 0))
    cube((0, 0, 0), (0.33, 0.01, 0.075), M['white'], e, bevel=0.035)
    side = -1 if j % 2 == 0 else 1
    flatmesh([(-0.05 * side, -0.06), (0.02 * side, -0.06), (-0.09 * side, -0.13)], 0.01, M['white'], e)
    book_icon(e, (-0.25, -0.02, 0), 0.32, BM[(0, 1, 1, 5, 3, 3)[j]], title=False)
    label(e, txt, 0.058, (0.05, -0.02, -0.004), M['ink'])
    e.scale = (0, 0, 0); BUBS.append(e)
STARS = [starshape(random.uniform(0.05, 0.09), M['star']) for _ in range(8)]
SPARK = [starshape(random.uniform(0.03, 0.05), M['star']) for _ in range(5)]

# ------------------------------------------------------------------ Arun (the bookseller)
AX = -1.05
arun = empty((AX, 0.55, 0))
body = empty((0, 0, 0), arun)
for dx in (-0.15, 0.15):
    cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.36, 0.4, M['pants'], body, verts=10, r2=0.35)
cyl((0, 0, 1.84), 0.37, 0.8, M['shirt'], body, verts=10, r2=0.4)
cyl((0, 0, 1.8), 0.385, 0.66, M['vest'], body, verts=10, r2=0.41)                     # knitted vest
for z in (1.62, 1.82, 2.0): ico((0, -0.4, z), 0.022, M['gold'], body, sub=1)          # buttons
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, -0.05, -0.17), 0.3, M['beard'], head, sub=1, scale=(1.0, 0.85, 0.75))          # big grey beard
moust = cube((0, -0.31, -0.07), (0.13, 0.04, 0.03), M['beard'], head, bevel=0.02)
mouth = cube((0, -0.315, -0.135), (0.07, 0.02, 0.018), M['mouthm'], head); mouth['bs'] = (0.07, 0.02, 0.018)
cyl((0, 0.02, 0.24), 0.35, 0.12, M['cap'], head, verts=14, r2=0.3)                     # flat cap
cube((0, -0.3, 0.2), (0.24, 0.12, 0.018), M['cap'], head, rot=(math.radians(-12), 0, 0))  # brim
for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
eyes = [ico((dx, -0.31, 0.05), 0.038, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
brows = [cube((dx, -0.31, 0.135), (0.075, 0.02, 0.022), M['beard'], head) for dx in (-0.12, 0.12)]
ico((0, -0.34, -0.01), 0.055, M['skin'], head, sub=1, scale=(0.9, 1, 1.1))             # nose
arms = []
for side in (-1, 1):
    pv = empty((side * 0.42, 0, 2.17), body)
    cyl((0, 0, -0.22), 0.1, 0.45, M['shirt'], pv, verts=8)
    cyl((0, 0, -0.62), 0.085, 0.42, M['shirt'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
HB = empty((0, -0.12, -0.98), arms[0])                                               # the book he is holding for someone
cube((0, 0, 0), (0.15, 0.05, 0.2), BM[1], HB, bevel=0.01)
cube((0, 0, 0), (0.155, 0.055, 0.015), M['cream'], HB)                                # string
tg = empty((0.12, -0.07, -0.12), HB)
cube((0, 0, 0), (0.09, 0.006, 0.04), M['cream'], tg, bevel=0.01)
label(tg, 'HOLD', 0.05, (0, -0.01, -0.004), M['red'])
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
W_SLIDE, W_LEFT = T(1.461), T(2.589)
W_PRETTY, W_COVER = T(4.289), T(4.631)
W_ASK, W_WHICH, W_SHOULD, W_HOLD = T(6.198), T(6.585), T(7.007), T(7.392)
W_COMMENTS, W_TITLES = T(8.483), T(9.436)
W_ASK2, W_LAST2 = T(10.795), T(11.295)
SWIPES = (0.95, 1.18, 1.41, 1.64)
for o in CARDS + VS + BUBS + STARS + SPARK + [NOC, GFR, ARROW, HB]:
    if 'bs' not in o: o['bs'] = tuple(o.scale) if o.scale.length > 0.01 else (1.0, 1.0, 1.0)

def shot_cam(t):
    if t < S2:   # Arun + phone: the carousel bursts out and gets swiped to the end
        x = eo(prog(t, 0, S2)); return vlerp((-0.32, -2.75, 2.6), (-0.3, -2.55, 2.62), x), vlerp((-0.32, 1.0, 2.42), (-0.3, 1.0, 2.47), x), 26
    if t < S3:   # the phone: everyone leaves
        x = eio(prog(t, S2, S3 - S2)); return vlerp((P.x, -1.75, 3.1), (P.x, -1.6, 3.1), x), vlerp((P.x, 1.7, 3.08), (P.x, 1.7, 3.08), x), 30
    if t < S4:   # close: just a pretty cover
        x = eio(prog(t, S3, S4 - S3)); return vlerp((P.x, -1.0, 3.02), (P.x, -0.85, 3.02), x), vlerp((P.x, 1.7, 3.0), (P.x, 1.7, 3.0), x), 30
    if t < S5:   # Arun flips the last slide
        x = eio(prog(t, S4, S5 - S4)); return vlerp((-0.32, -2.5, 2.65), (-0.3, -2.35, 2.67), x), vlerp((-0.32, 1.0, 2.5), (-0.3, 1.0, 2.52), x), 26
    if t < S6:   # close: the question slide
        x = eio(prog(t, S5, S6 - S5)); return vlerp((P.x, -0.95, 3.02), (P.x, -0.82, 3.02), x), vlerp((P.x, 1.7, 3.0), (P.x, 1.7, 3.0), x), 30
    if t < S7:   # comments pour in around the phone
        x = eo(prog(t, S6, S7 - S6)); return vlerp((P.x, -1.55, 3.12), (P.x, -1.95, 3.12), x), vlerp((P.x, 1.7, 3.1), (P.x, 1.7, 3.1), x), 28
    if t < S8:   # hero: the last slide is where the ask goes
        x = eio(prog(t, S7, S8 - S7)); return vlerp((0.15, -2.05, 2.85), (0.2, -1.85, 2.9), x), vlerp((0.15, 1.7, 3.05), (0.2, 1.7, 3.05), x), 28
    x = eo(prog(t, S8, LOGO - S8))  # wide: he waves, holding a book for someone
    return vlerp((-0.38, -3.15, 2.45), (-0.36, -2.95, 2.45), x), vlerp((-0.38, 1.0, 2.3), (-0.36, 1.0, 2.35), x), 26

def scroll(t):
    return sum(eio(prog(t, s0, 0.2)) for s0 in SWIPES)

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    on_set = t < S2 or S4 <= t < S5 or t >= S8
    arun.location.x = AX if on_set else -30.0
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    show(mouth, (1, 1, 1)); moust.location.z = -0.07
    for b in brows: b.location.z = 0.135
    show(HB, 1 if t >= S8 else 0)
    if t < S2:               # startled: his carousel explodes out of the phone
        s_ = spring(t, 0.02, 14, 0.4)
        armL = (math.radians(-30 * s_), math.radians(55 * s_), 0); armR = (math.radians(-30 * s_), math.radians(-55 * s_), 0)
        show(mouth, (0.7, 1, 3.2)); head.rotation_euler = (math.radians(-6 * s_), 0, math.radians(25 * s_))
        for b in brows: b.location.z = 0.18
        if t > W_SLIDE: head.rotation_euler = (0, 0, math.radians(25))
    elif S4 <= t < S5:       # reaches out and flips the last slide
        r = spring(t, S4 + 0.05, 10, 0.6)
        armR = (math.radians(-20 * r), math.radians(-120 * r), 0); head.rotation_euler = (0, 0, math.radians(22 * r))
        show(mouth, (1.3, 1, 1.4))
    elif t >= S8:            # waving, the held book in the other hand
        w = spring(t, S8 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(158 * w + 14 * math.sin(2 * math.pi * 2.6 * (t - S8))) * w), 0)
        armL = (math.radians(-70), math.radians(15), 0); show(mouth, (1.4, 1, 1.6))
        head.rotation_euler = (0, 0, math.radians(-6))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR

    # ---- the carousel: burst (fan), gather into a strip, swiped to the end
    s = scroll(t)
    fan_u = eo(prog(t, -0.12, 0.42)); gat = eio(prog(t, 0.55, 0.3))
    for k, c in enumerate(CARDS):
        strip = P + Vector(((k - s) * 0.86, -0.07, CZ))
        sc_strip = 1 - 0.2 * clamp(abs(k - s))
        if t < S2:
            a_ = math.radians(-50 + 25 * k)
            fan = P + Vector((1.0 * math.sin(a_) * fan_u, -0.4 - 0.1 * k, CZ + 0.15 + 0.75 * math.cos(a_) * fan_u))
            c.location = fan.lerp(strip, gat)
            c.rotation_euler = (0, a_ * 0.7 * (1 - gat), 0)
            show(c, (0.62 * back(clamp(fan_u * 1.3)) * (1 - gat) + sc_strip * gat))
        elif k < 4:
            if S7 <= t < S8 or t >= S8:   # hero/wide: the earlier slides peek out behind the phone
                c.location = P + Vector((-0.75 + 0.13 * k, 0.07 + 0.005 * k, CZ + 0.04 * (3 - k)))
                c.rotation_euler = (0, math.radians(10 - 5 * k), 0)
                show(c, 0.85 * back(prog(t, S7 + 0.05 * k, 0.25)) if t < S8 else 0.85)
            else: show(c, 0)
        else:
            u = eio(prog(t, W_ASK - 0.25, 0.5)) if t >= S4 else 0.0
            c.location = P + Vector((0, -0.07 - 0.3 * math.sin(math.pi * u), CZ))
            c.rotation_euler = (0, 0, math.pi * u)
            pulse = 1 + (0.05 * math.sin(math.pi * prog(t, W_LAST2 - 0.05, 0.35)) if S7 <= t < S8 else 0)
            show(c, pulse)
    for k, d in enumerate(DOTS):
        show(d, 1.6 if k == min(4, int(round(s))) else 1.0)
    show(GDOT, back(prog(t, W_LAST2 - 0.05, 0.25)) if S7 <= t < S8 else (1 if t >= S8 else 0))

    # ---- viewers ride along, then leave
    for i, v in enumerate(VS):
        bx = P.x - 0.5 + 0.25 * i
        hop = sum(math.sin(math.pi * prog(t, s0 + 0.02 * i, 0.2)) for s0 in SWIPES)
        if t < S3:
            u = eo(prog(t, W_LEFT - 0.3 + 0.07 * i, 0.55))
            v.location = Vector((bx + 1.7 * u, P.y - 0.45, P.z + 0.98 + 0.08 * hop + 0.6 * u * u + 0.02 * math.sin(4 * t + i)))
            show(v, back(prog(t, 0.3 + 0.06 * i, 0.25)) * (1 - u))
        else: show(v, 0)

    # ---- shot 3: just a pretty cover (sparkles, no comments)
    for k, sp in enumerate(SPARK):
        if S3 <= t < S4:
            a_ = 2 * math.pi * k / 5 + 0.6
            sp.location = P + Vector((0.42 * math.cos(a_), -0.2, CZ + 0.42 * math.sin(a_)))
            sp.rotation_euler = (0, 2 * t + k, 0)
            tw = 0.6 + 0.4 * math.sin(9 * t + 2 * k)
            show(sp, back(prog(t, W_PRETTY - 0.1 + 0.05 * k, 0.25)) * tw)
        else: show(sp, 0)
    if S3 <= t < S4:
        NOC.location = P + Vector((0.08, -0.16, CZ - 0.3)); NOC.rotation_euler = (0, 0.06 * math.sin(5 * t), 0)
        show(NOC, back(prog(t, W_COVER - 0.05, 0.25)))
    else: show(NOC, 0)

    # ---- shot 5: the question slide fills in on the words
    show(Q1, back(prog(t, W_WHICH - 0.08, 0.22)) if t >= S5 else 0)
    show(Q2, back(prog(t, W_SHOULD - 0.08, 0.22)) if t >= S5 else 0)
    for i, b in enumerate(QBK):
        show(b, back(prog(t, W_HOLD - 0.05 + 0.1 * i, 0.22)) if t >= S5 else 0)

    # ---- shot 6: the comments pour in, each naming a book
    for j, b in enumerate(BUBS):
        tp = W_COMMENTS - 0.12 + 0.19 * j
        if S6 <= t < S7 and t >= tp:
            side = -1 if j % 2 == 0 else 1
            u = eo(prog(t, tp, 0.3))
            b.location = P + Vector((side * (0.45 + 0.37 * u), -0.35, 0.62 - 0.36 * (j // 2) - (0.15 if side > 0 else 0) - 0.2 * (1 - u)))
            b.rotation_euler = (0, 0.05 * math.sin(4 * t + j), 0)
            show(b, back(prog(t, tp, 0.25)))
        else: show(b, 0)

    # ---- shot 7: gold frame on the last slide, an arrow, stars
    if t >= S7:
        GFR.location = P + Vector((0, -0.11, CZ))
        show(GFR, back(prog(t, W_ASK2 - 0.1, 0.25)) * (1 + 0.04 * math.sin(6 * t)) if t < S8 else 1)
        ARROW.location = P + Vector((0.47 + 0.05 * math.sin(7 * t), -0.2, CZ))
        show(ARROW, back(prog(t, W_LAST2 - 0.15, 0.25)) if t < S8 else 0)
    else: show(GFR, 0); show(ARROW, 0)
    for k, s_ in enumerate(STARS):
        if S7 <= t < S8:
            a_ = 2 * math.pi * k / 8 + 0.8 * t
            s_.location = P + Vector((0.62 * math.cos(a_), -0.25, CZ + 0.62 * math.sin(a_)))
            s_.rotation_euler = (0, 3 * t + k, 0); show(s_, back(prog(t, W_ASK2 - 0.1 + 0.04 * k, 0.25)))
        else: show(s_, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
