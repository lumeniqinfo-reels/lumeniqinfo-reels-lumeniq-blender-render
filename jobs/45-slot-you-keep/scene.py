# "Pick a posting slot you keep": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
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
S1, S2, S3, S4, S5, S6, S7, LOGO = 0.0, T(3.185), T(4.455), T(5.845), T(8.291), T(10.448), T(13.0), 16.45
random.seed(45)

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

# ------------------------------------------------------------------ palette (evening barbershop: deep teal walls, checker floor, brass, red leather, warm lamps)
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.7, 0.72, 1)
M = dict(
    tileA=mat('tileA', (0.9, 0.88, 0.82), 0.35),
    tileB=mat('tileB', (0.05, 0.06, 0.07), 0.35),
    wall=mat('wall', (0.06, 0.3, 0.32), 0.8),
    wainscot=mat('wainscot', (0.9, 0.86, 0.76), 0.6),
    brass=mat('brass', (0.95, 0.68, 0.3), 0.25, 1.0),
    chrome=mat('chrome', (0.85, 0.87, 0.9), 0.15, 1.0),
    leather=mat('leather', (0.62, 0.06, 0.07), 0.45),
    wood=mat('wood', (0.38, 0.22, 0.12), 0.55),
    mirror=mat('mirror', (0.6, 0.75, 0.78), 0.05, 1.0),
    lamp=mat('lamp', (1.0, 0.82, 0.55), 0.4, emit=6.0),
    neon=mat('neon', (1.0, 0.35, 0.6), 0.3, emit=8.0),
    poleR=mat('poleR', (0.85, 0.08, 0.1), 0.35, emit=0.6),
    poleW=mat('poleW', (0.97, 0.97, 0.97), 0.35, emit=0.6),
    poleB=mat('poleB', (0.1, 0.25, 0.8), 0.35, emit=0.6),
    clockR=mat('clockR', (0.9, 0.18, 0.12), 0.35),
    face=mat('face', (0.98, 0.96, 0.9), 0.4, emit=0.4),
    paper=mat('paper', (0.97, 0.95, 0.9), 0.6, emit=0.25),
    calhead=mat('calhead', (0.9, 0.18, 0.12), 0.5, emit=0.3),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 1.0),
    goldf=mat('goldf', (1.0, 0.75, 0.2), 0.3, emit=2.5),
    star=mat('star', (1.0, 0.82, 0.3), 0.3, emit=3.0),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.97, 0.97, 0.96), 0.5, emit=0.3),
    photoA=mat('photoA', (0.75, 0.88, 0.9), 0.5, emit=0.3),
    sky=mat('sky', (0.55, 0.8, 1.0), 0.5, emit=0.6),
    night=mat('night', (0.08, 0.1, 0.3), 0.5, emit=0.4),
    sun=mat('sun', (1.0, 0.8, 0.2), 0.4, emit=3.0),
    moon=mat('moon', (0.95, 0.95, 0.85), 0.4, emit=2.0),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    grey=mat('grey', (0.72, 0.74, 0.78), 0.5, emit=0.3),
    bar=mat('bar', (0.35, 0.37, 0.4), 0.5, emit=0.2),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    red=mat('red', (0.92, 0.15, 0.15), 0.4, emit=0.8),
    heart=mat('heart', (1.0, 0.25, 0.4), 0.4, emit=1.2),
    blue=mat('blue', (0.2, 0.5, 1.0), 0.4, emit=1.0),
    skin=mat('skin', (0.55, 0.34, 0.2), 0.55),
    hair=mat('hair', (0.04, 0.03, 0.03), 0.6),
    smock=mat('smock', (0.08, 0.08, 0.1), 0.7),
    shirt=mat('shirt', (0.95, 0.93, 0.88), 0.6),
    pants=mat('pants', (0.3, 0.25, 0.2), 0.6),
    cape=mat('cape', (0.92, 0.92, 0.95), 0.6),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.12, 0.02, 0.02), 0.5),
)
SKINS = [mat('sk%d' % i, c, 0.55) for i, c in enumerate([(0.85, 0.62, 0.48), (0.42, 0.25, 0.15), (0.62, 0.42, 0.28), (0.26, 0.15, 0.1), (0.95, 0.75, 0.6)])]
TOPS = [mat('top%d' % i, c, 0.6) for i, c in enumerate([(0.95, 0.6, 0.15), (0.3, 0.55, 0.85), (0.85, 0.3, 0.4), (0.35, 0.7, 0.45)])]

# ------------------------------------------------------------------ the shop
for i in range(-8, 9):                                                         # checker floor
    for j in range(-3, 6):
        cube((i * 0.5, j * 0.5, -0.02), (0.25, 0.25, 0.02), M['tileA'] if (i + j) % 2 == 0 else M['tileB'])
cube((0, 2.6, 4), (30, 0.1, 4), M['wall'])
cube((0, 2.48, 0.5), (30, 0.04, 0.5), M['wainscot'])
cube((0, 2.45, 1.0), (30, 0.06, 0.025), M['wood'])
# barber station: counter + mirror + lamps
cube((1.7, 2.2, 0.85), (1.1, 0.28, 0.05), M['wood'], None, bevel=0.02)
cube((1.7, 2.22, 0.42), (1.05, 0.24, 0.4), M['wood'])
cube((1.7, 2.53, 2.0), (0.75, 0.02, 0.85), M['mirror'])
for (x, z, sx, sz) in ((1.7, 2.87, 0.8, 0.04), (1.7, 1.13, 0.8, 0.04), (0.92, 2.0, 0.04, 0.87), (2.48, 2.0, 0.04, 0.87)):
    cube((x, 2.5, z), (sx, 0.04, sz), M['brass'])
for x in (0.75, 2.65):
    ico((x, 2.4, 2.45), 0.09, M['lamp'], None, sub=2); cyl((x, 2.5, 2.45), 0.03, 0.2, M['brass'], None, rot=(math.pi / 2, 0, 0))
for k, x in enumerate((1.0, 1.25, 1.5, 2.3, 2.5)):                            # bottles on the counter
    cyl((x, 2.25, 0.98), 0.05, 0.22 + 0.06 * (k % 2), [M['poleB'], M['brass'], M['leather'], M['chrome'], M['poleB']][k], None, verts=10)
# neon sign "OPEN"
lb = label(None, 'OPEN', 0.32, (-0.3, 2.53, 3.25), M['neon'])
# the barber pole (stripes scroll by spinning)
POLE = empty((-2.55, 2.4, 2.0))
cyl((0, 0, 0.6), 0.12, 0.06, M['chrome'], POLE, verts=16); cyl((0, 0, -0.6), 0.12, 0.06, M['chrome'], POLE, verts=16)
POLE_IN = empty((0, 0, 0), POLE)
for k in range(12):
    d = cyl((0, 0, -0.55 + 0.1 * k), 0.1, 0.035, [M['poleR'], M['poleW'], M['poleB'], M['poleW']][k % 4], POLE_IN, verts=16, rot=(math.radians(28), 0, 0))
# wall clocks (decor)
def clockface(loc, r, parent=None, body=None):
    e = empty(loc, parent)
    cyl((0, 0, 0), r, 0.08, body or M['wood'], e, verts=24, rot=(math.pi / 2, 0, 0))
    cyl((0, -0.045, 0), r * 0.86, 0.02, M['face'], e, verts=24, rot=(math.pi / 2, 0, 0))
    for k in range(12):
        a_ = 2 * math.pi * k / 12
        cube((r * 0.72 * math.sin(a_), -0.06, r * 0.72 * math.cos(a_)), (0.012 * r / 0.3, 0.005, 0.03 * r / 0.3), M['ink'], e, rot=(0, a_, 0))
    hh, mm = empty((0, -0.07, 0), e), empty((0, -0.075, 0), e)
    cube((0, 0, r * 0.25), (0.02 * r / 0.3, 0.006, r * 0.26), M['ink'], hh)
    cube((0, 0, r * 0.35), (0.013 * r / 0.3, 0.006, r * 0.38), M['red'], mm)
    return e, hh, mm
WCLK = [clockface((x, 2.53, 3.0), 0.16) for x in (-1.25, -0.8)]
# the barber chair (for the last shot)
CH = empty((1.7, 1.2, 0))
cyl((0, 0, 0.05), 0.35, 0.1, M['chrome'], CH, verts=16); cyl((0, 0, 0.3), 0.07, 0.45, M['chrome'], CH, verts=12)
cube((0, 0, 0.62), (0.34, 0.32, 0.1), M['leather'], CH, bevel=0.05)
cube((0, 0.3, 1.05), (0.34, 0.07, 0.42), M['leather'], CH, bevel=0.05)
for dx in (-0.36, 0.36): cube((dx, -0.02, 0.86), (0.05, 0.28, 0.04), M['chrome'], CH)
cube((0, -0.42, 0.25), (0.22, 0.1, 0.03), M['chrome'], CH)
# the waiting bench + customers
cube((-2.85, 2.0, 0.48), (1.15, 0.28, 0.05), M['wood'], None, bevel=0.02)
for x in (-3.9, -1.8): cube((x, 2.0, 0.24), (0.05, 0.25, 0.24), M['wood'])
cube((-2.85, 2.28, 0.85), (1.15, 0.04, 0.32), M['wood'])

# ------------------------------------------------------------------ the giant phone on a tool trolley
PC = Vector((0.35, 0.4, 1.8)); TILT = math.radians(-10)
PHN = empty(PC); PHN.rotation_euler = (TILT, 0, 0)
cube((0, 0, 0), (0.5, 0.03, 0.88), M['phone'], PHN, bevel=0.06)
cube((0, -0.032, 0), (0.47, 0.002, 0.84), M['screen'], PHN)
CART = empty((0, 0, 0))
cube((PC.x, 0.5, 0.86), (0.55, 0.3, 0.025), M['chrome'], CART); cube((PC.x, 0.5, 0.35), (0.5, 0.26, 0.02), M['chrome'], CART)
for dx in (-0.5, 0.5):
    for dy in (0.25, 0.75): cyl((PC.x + dx, dy, 0.44), 0.02, 0.86, M['chrome'], CART, verts=8)
for k in range(3): cube((PC.x - 0.3 + 0.25 * k, 0.6, 0.4), (0.06, 0.12, 0.04), [M['poleB'], M['leather'], M['brass']][k], CART)
def ph2w(v):
    v = Vector(v); c, s = math.cos(TILT), math.sin(TILT)
    return PC + Vector((v.x, v.y * c - v.z * s, v.y * s + v.z * c))
NRM = (ph2w((0, -1, 0)) - PC).normalized(); UPV = (ph2w((0, 0, 1)) - PC).normalized()

# screen A: the post composer (haircut photo, greyed POST button, little clock)
UIA = empty((0, -0.04, 0), PHN); UIA['bs'] = (1, 1, 1)
cube((0, 0, 0.3), (0.42, 0.004, 0.42), M['photoA'], UIA)
ico((0, -0.01, 0.28), 0.17, SKINS[2], UIA, sub=2, scale=(1, 0.3, 1.1))          # a fresh fade in the photo
ico((0, -0.02, 0.37), 0.175, M['hair'], UIA, sub=2, scale=(1.04, 0.3, 0.6))
cube((0, -0.01, 0.06), (0.22, 0.004, 0.08), M['shirt'], UIA)
SKY = empty((0.0, -0.01, 0.62), UIA)
SUN = cyl((0.25, -0.012, 0.0), 0.12, 0.01, M['sun'], UIA, verts=20, rot=(math.pi / 2, 0, 0)); SUN.location = (0.22, -0.012, 0.56); SUN['bs'] = (1, 1, 1)
NBG = cube((0, -0.003, 0.3), (0.42, 0.004, 0.42), M['night'], UIA); NBG['bs'] = tuple(NBG.scale)
MOON = empty((0.22, -0.012, 0.56), UIA); MOON['bs'] = (1, 1, 1)
cyl((0, 0, 0), 0.12, 0.01, M['moon'], MOON, verts=20, rot=(math.pi / 2, 0, 0))
cyl((0.07, -0.006, 0.045), 0.085, 0.01, M['night'], MOON, verts=20, rot=(math.pi / 2, 0, 0))
cube((0, -0.003, -0.25), (0.4, 0.004, 0.035), M['bar'], UIA); cube((-0.1, -0.003, -0.35), (0.3, 0.004, 0.025), M['grey'], UIA)
BTN = empty((0, -0.008, -0.6), UIA)
cube((0, 0, 0), (0.36, 0.006, 0.1), M['grey'], BTN, bevel=0.03)
label(BTN, 'POST', 0.11, (0, -0.012, -0.005), M['white'])
SC, SC_H, SC_M = clockface((0.0, -0.02, 0.0), 0.075, UIA, body=M['ink']); SC.location = (0.32, -0.02, -0.6); SC.rotation_euler = (0, 0, 0)
SC['bs'] = (1, 1, 1)
# screen B: the empty profile, drafts piling up
UIB = empty((0, -0.04, 0), PHN); UIB['bs'] = (1, 1, 1)
cyl((-0.27, -0.005, 0.66), 0.11, 0.01, M['poleR'], UIB, verts=20, rot=(math.pi / 2, 0, 0))
cube((0.07, -0.003, 0.7), (0.2, 0.004, 0.025), M['bar'], UIB); cube((0.02, -0.003, 0.62), (0.15, 0.004, 0.02), M['grey'], UIB)
TILES = []
for r_ in range(3):
    for c_ in range(3):
        tl = cube((-0.3 + 0.3 * c_, 0, 0.32 - 0.3 * r_), (0.135, 0.004, 0.135), M['grey'], UIB); TILES.append(tl)
DRAFTS = []
for k in range(4):
    d = empty((0, -0.03 - 0.02 * k, 0), UIB)
    cube((0, 0, 0), (0.3, 0.008, 0.16), M['paper'], d, bevel=0.02)
    cube((0, -0.01, 0), (0.17, 0.004, 0.06), M['red'], d, rot=(0, math.radians(-8), 0))
    label(d, 'DRAFT', 0.075, (0, -0.02, -0.005), M['white']).rotation_euler = (math.pi / 2, math.radians(-8), 0)
    d['bs'] = (1, 1, 1); DRAFTS.append(d)
# screen C (last shot): the Friday post with hearts
UIC = empty((0, -0.04, 0), PHN); UIC['bs'] = (1, 1, 1)
cube((0, 0, 0.2), (0.42, 0.004, 0.5), M['photoA'], UIC)
label(UIC, 'FRIDAY CUTS', 0.1, (0, -0.01, 0.6), M['ink'])

# the giant alarm clock (the scroll-stopper)
AC = empty((0, 0, 0))
ACB, AC_H, AC_M = clockface((0, 0, 0), 0.42, AC, body=M['clockR'])
for dx in (-1, 1):
    ico((dx * 0.27, 0.02, 0.42), 0.15, M['brass'], AC, sub=2, scale=(1, 1, 0.75))
    cyl((dx * 0.3, 0.02, -0.4), 0.035, 0.18, M['brass'], AC, verts=8, rot=(0, math.radians(dx * 30), 0))
cyl((0, 0.02, 0.5), 0.035, 0.12, M['brass'], AC, verts=8); ico((0, 0.02, 0.58), 0.05, M['brass'], AC, sub=1)
AC['bs'] = (1, 1, 1)
ZAPS = []                                                                     # ringing lines around the bells
for k in range(6):
    z = cube((0, 0, 0), (0.12, 0.015, 0.015), M['goldf']); z['bs'] = tuple(z.scale); ZAPS.append(z)

# the wall calendar
CAL = empty((-1.85, 2.5, 2.35))
cube((0, 0, 0), (0.62, 0.02, 0.72), M['paper'], CAL)
cube((0, -0.025, 0.62), (0.62, 0.01, 0.1), M['calhead'], CAL)
cyl((-0.35, -0.03, 0.74), 0.03, 0.1, M['chrome'], CAL, verts=8); cyl((0.35, -0.03, 0.74), 0.03, 0.1, M['chrome'], CAL, verts=8)
for c_, d_ in enumerate('MTWTFSS'):
    label(CAL, d_, 0.075, (-0.51 + 0.17 * c_, -0.03, 0.42), M['ink'] if c_ != 4 else M['red'])
CELL = lambda r_, c_: Vector((-0.51 + 0.17 * c_, -0.03, 0.22 - 0.2 * r_))
for r_ in range(4):
    for c_ in range(7):
        cube(CELL(r_, c_), (0.075, 0.006, 0.085), M['white'] if c_ != 4 else M['grey'], CAL)
TICKS = []
for r_ in range(4):
    tk = empty(CELL(r_, 4) + Vector((0, -0.02, 0)), CAL)
    cyl((0, 0, 0), 0.07, 0.02, M['goldf'], tk, verts=20, rot=(math.pi / 2, 0, 0))
    cube((-0.022, -0.015, -0.01), (0.025, 0.006, 0.01), M['ink'], tk, rot=(0, math.radians(45), 0))
    cube((0.018, -0.015, 0.008), (0.045, 0.006, 0.01), M['ink'], tk, rot=(0, math.radians(-50), 0))
    tk['bs'] = (1, 1, 1); TICKS.append(tk)
STK = empty(CELL(0, 4) + Vector((0.06, -0.06, 0.05)), CAL)                     # the slot sticker he slaps on
cube((0, 0, 0), (0.24, 0.015, 0.09), M['goldf'], STK, bevel=0.03)
label(STK, 'FRI 6 PM', 0.085, (0, -0.02, -0.005), M['ink'])
STK['bs'] = (1, 1, 1)
SIGN = empty((-1.85, 2.4, 3.42))                                              # the takeaway sign above the calendar
cube((0, 0, 0), (0.78, 0.02, 0.2), M['ink'], SIGN, bevel=0.03)
for (x, z, sx, sz) in ((0, 0.2, 0.78, 0.012), (0, -0.2, 0.78, 0.012), (-0.78, 0, 0.012, 0.2), (0.78, 0, 0.012, 0.2)):
    cube((x, -0.025, z), (sx, 0.008, sz), M['goldf'], SIGN)
label(SIGN, 'SAME SLOT', 0.13, (0, -0.03, 0.06), M['goldf'])
label(SIGN, 'EVERY WEEK', 0.11, (0, -0.03, -0.11), M['white'])
SIGN['bs'] = (1, 1, 1)
STARS = [starshape(random.uniform(0.05, 0.08), M['star']) for _ in range(8)]
HEARTS = [heartshape(random.uniform(0.06, 0.1), M['heart']) for _ in range(12)]
for o in STARS + HEARTS: o['bs'] = (1.0, 1.0, 1.0)

# ------------------------------------------------------------------ people
def person(loc, skin, top, hairm=None, seated=False, parent=None, legs=None):
    legs = legs or M['pants']
    e = empty(loc, parent); b = empty((0, 0, 0), e)
    if seated:
        for dx in (-0.13, 0.13):
            cyl((dx, -0.22, 0.55), 0.1, 0.45, legs, b, verts=8, rot=(math.pi / 2, 0, 0))
            cyl((dx, -0.45, 0.28), 0.09, 0.5, legs, b, verts=8)
        z0 = 0.55
    else:
        for dx in (-0.14, 0.14): cyl((dx, 0, 0.55), 0.11, 1.1, M['pants'], b, verts=8)
        z0 = 1.1
    cyl((0, 0, z0 + 0.38), 0.3, 0.76, top, b, verts=10, r2=0.34)
    cyl((0, 0, z0 + 0.82), 0.09, 0.12, skin, b, verts=8)
    h = empty((0, 0, z0 + 1.1), b)
    ico((0, 0, 0), 0.29, skin, h, sub=2)
    ico((0, 0.05, 0.08), 0.31, hairm or M['hair'], h, sub=2, scale=(1.03, 1.02, 0.8))
    for dx in (-0.1, 0.1): ico((dx, -0.27, 0.03), 0.035, M['eye'], h, sub=1)
    cube((0, -0.275, -0.13), (0.06, 0.02, 0.016), M['mouthm'], h)
    ico((0, -0.3, -0.03), 0.045, skin, h, sub=1)
    return e, b, h
DENIM = mat('denim', (0.12, 0.18, 0.35), 0.7)
CUST = []                                                                     # four regulars on the bench, each with a phone
for k, x in enumerate((-3.55, -3.05, -2.55, -2.05)):
    e, b, h = person((x, 2.05, 0), SKINS[(k * 2) % 5], TOPS[k], seated=True, legs=DENIM)
    ph = empty((0, -0.42, 0.95), b)
    cube((0, 0, 0), (0.07, 0.012, 0.13), M['phone'], ph, bevel=0.015)
    cube((0, -0.013, 0), (0.06, 0.002, 0.115), M['goldf'], ph)
    ph.rotation_euler = (math.radians(-35), 0, 0)
    for dx in (-0.08, 0.08): cyl((dx, -0.3, 0.85), 0.05, 0.3, SKINS[(k * 2) % 5], b, verts=6, rot=(math.radians(70), 0, 0))
    bub = empty((0, -0.1, 2.1), e)
    cube((0, 0, 0), (0.2, 0.015, 0.08), M['white'], bub, bevel=0.03)
    cube((-0.15, -0.02, 0), (0.035, 0.006, 0.035), M['red'], bub)
    label(bub, 'NEW', 0.06, (0.04, -0.02, -0.005), M['ink'])
    bub['bs'] = (1, 1, 1)
    CUST.append((e, b, h, bub))
SEAT, SB, SH = person((1.7, 1.15, 0.12), SKINS[4], M['cape'], hairm=mat('hairb', (0.35, 0.2, 0.08), 0.6), seated=True)   # in the chair
cyl((0, -0.05, 0.75), 0.42, 0.7, M['cape'], SB, verts=12, r2=0.2)

# ------------------------------------------------------------------ Sami (the barber)
SX = -0.95
sam = empty((SX, 0.85, 0))
body = empty((0, 0, 0), sam)
for dx in (-0.15, 0.15): cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.33, 0.4, M['pants'], body, verts=10, r2=0.32)
cyl((0, 0, 1.84), 0.33, 0.8, M['shirt'], body, verts=10, r2=0.39)
cube((0, -0.34, 1.6), (0.3, 0.03, 0.62), M['smock'], body)
for dx in (-0.21, 0.21): cube((dx, -0.33, 2.1), (0.025, 0.03, 0.16), M['smock'], body)
cube((0.16, -0.38, 1.85), (0.07, 0.01, 0.09), M['brass'], body)                     # comb in the smock pocket
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.06, 0.13), 0.34, M['hair'], head, sub=2, scale=(1.02, 1.0, 0.7))          # short fade
cube((0, -0.05, 0.32), (0.22, 0.2, 0.06), M['hair'], head, bevel=0.04)              # pompadour
ico((0, -0.1, -0.18), 0.3, M['hair'], head, sub=2, scale=(1.0, 0.85, 0.55))         # beard
for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
eyes = [ico((dx, -0.31, 0.06), 0.04, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
brows = [cube((dx, -0.31, 0.155), (0.075, 0.018, 0.02), M['hair'], head) for dx in (-0.12, 0.12)]
ico((0, -0.345, -0.02), 0.055, M['skin'], head, sub=1, scale=(0.9, 1, 1.1))
cube((0, -0.33, -0.1), (0.13, 0.03, 0.03), M['hair'], head)                         # moustache
mouth = cube((0, -0.36, -0.18), (0.06, 0.02, 0.018), M['mouthm'], head); mouth['bs'] = (0.06, 0.02, 0.018)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.39, 0, 2.17), body)
    cyl((0, 0, -0.18), 0.105, 0.36, M['shirt'], pv, verts=8)
    cyl((0, 0, -0.6), 0.088, 0.5, M['skin'], pv, verts=8)
    ico((0, 0, -0.87), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
SCIS = empty((0, -0.05, -1.0), arms[1])                                              # scissors in his right hand
for r_ in (14, -14):
    cube((0, 0, -0.12), (0.012, 0.01, 0.13), M['chrome'], SCIS, rot=(0, math.radians(r_), 0))
SCIS['bs'] = (1, 1, 1)
# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -5, 6), (math.radians(55), 0, math.radians(-38)), 1100, 4, (1.0, 0.8, 0.6))     # warm key
area((4.5, -3, 4), (math.radians(70), 0, math.radians(58)), 420, 3, (0.7, 0.85, 1.0))         # cool fill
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
W_POST = T(2.49)
W_MORNING, W_NIGHT = T(3.205), T(3.789)
W_NOTHING, W_UP = T(4.475), T(5.155)
W_PICKED, W_SLOT, W_EVERY, W_FRIDAY = T(6.23), T(6.855), T(7.142), T(7.481)
W_PEOPLE, W_WAITED = T(8.623), T(9.049)
W_KEEP, W_BEATS, W_PERFECT = T(11.038), T(11.289), T(11.791)

def wide(t, t0, t1):
    x = eo(prog(t, t0, t1 - t0))
    return vlerp((-0.25, -2.85, 2.5), (-0.22, -2.6, 2.45), x), vlerp((-0.3, 0.5, 2.05), (-0.28, 0.5, 2.05), x), 24
def onphone(t, t0, t1, d0, d1, dz=0.08, lens=30):
    x = eio(prog(t, t0, t1 - t0)); d = d0 + (d1 - d0) * x
    look = ph2w((0, 0, dz))
    return look + NRM * d + Vector((0, 0, 0.05)), look, lens
def oncal(t, t0, t1, d0, d1, dz=0.0, dx=0.0, lens=30):
    x = eio(prog(t, t0, t1 - t0)); d = d0 + (d1 - d0) * x
    look = CAL.location + Vector((dx, 0, dz))
    return look + Vector((0.15, -d, 0.1)), look, lens
def bench(t, t0, t1):
    x = eio(prog(t, t0, t1 - t0))
    return vlerp((-2.5, -1.2, 1.55), (-2.65, -0.95, 1.5), x), vlerp((-2.8, 2.0, 1.45), (-2.8, 2.0, 1.45), x), 26
def finale(t, t0, t1):
    x = eo(prog(t, t0, t1 - t0))
    return vlerp((0.75, -1.9, 2.3), (0.8, -1.7, 2.25), x), vlerp((1.15, 1.2, 1.75), (1.15, 1.2, 1.75), x), 26

def shot_cam(t):
    if t < S2: return wide(t, 0, S2)
    if t < S3: return onphone(t, S2, S3, 2.5, 2.3, 0.05)
    if t < S4: return onphone(t, S3, S4, 2.6, 2.45, 0.1)
    if t < S5: return oncal(t, S4, S5, 3.0, 2.8, 0.0, 0.4, 28)
    if t < S6: return bench(t, S5, S6)
    if t < S7: return oncal(t, S6, S7, 3.3, 3.05, 0.5)
    return finale(t, S7, LOGO)

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    # ---- Sami
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    show(mouth, (1.1, 1, 1.0)); show(SCIS, 0)
    for b in brows: b.location.z = 0.155; b.rotation_euler = (0, 0, 0)
    sam.location = (SX, 0.85, 0); sam.rotation_euler = (0, 0, 0)
    if t < S2:               # hovers over POST, pulls back, stares up at the ringing clock
        hov = 0.5 + 0.5 * math.sin(2 * math.pi * 0.9 * t - 1.2)
        r = spring(t, 0.0, 10, 0.6)
        armR = (math.radians(-25 * r), math.radians(-(70 + 25 * hov) * r), 0)
        head.rotation_euler = (math.radians(-16), 0, math.radians(14))
        show(mouth, (0.8, 1, 2.2))
        for b, sgn in zip(brows, (1, -1)): b.location.z = 0.18; b.rotation_euler = (0, math.radians(14 * sgn), 0)
    elif S4 <= t < S5:       # walks to the calendar and slaps the sticker on
        sam.location = (-0.62, 2.3, 0); sam.rotation_euler = (0, 0, math.radians(10))
        slap = eio(prog(t, W_SLOT - 0.35, 0.33)); back_ = eio(prog(t, W_FRIDAY + 0.2, 0.4))
        armL = (math.radians(-10), math.radians(150 - 25 * slap + 60 * back_ * 0 - 0 * back_), 0)
        if t > W_FRIDAY + 0.2: armL = (0, math.radians(125 - 95 * back_), 0)
        head.rotation_euler = (math.radians(-6), 0, math.radians(-12))
        show(mouth, (1.2, 1, 1.3))
    elif t >= S7:            # snips, then waves
        sam.location = (1.15, 1.6, 0); sam.rotation_euler = (0, 0, math.radians(-35))
        sn = math.sin(2 * math.pi * 3.0 * t)
        if t < S7 + 1.6:
            armR = (math.radians(-60), math.radians(-60 + 6 * sn), 0); show(SCIS, 1)
            for c_ in SCIS.children: pass
            head.rotation_euler = (math.radians(12), 0, math.radians(30))
        else:
            w = spring(t, S7 + 1.6, 10, 0.5)
            armL = (0, math.radians((155 * w + 14 * math.sin(2 * math.pi * 2.6 * (t - S7))) * w), 0)
            armR = (math.radians(-60), math.radians(-30), 0); show(SCIS, 1)
            show(mouth, (1.3, 1, 1.6)); head.rotation_euler = (0, 0, math.radians(15))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR
    SCIS.rotation_euler = (0, math.radians(8 * math.sin(2 * math.pi * 6 * t)), 0)

    # ---- phone + trolley only on the phone shots and the opener
    on_phone = t < S4
    PHN.location = PC if on_phone else Vector((0, -30, 0)); CART.location = (0, 0, 0) if on_phone else (0, -30, 0)
    show(UIA, 1 if t < S3 else 0)
    ux = eo(prog(t, S3, 0.35))
    show(UIB, 1 if S3 <= t < S4 else 0)
    UIB.location = (0, -0.04, -1.8 * (1 - ux))
    show(UIC, 0)
    # small clock on the composer spins; sun / moon flip
    SC_M.rotation_euler = (0, 9 * t, 0); SC_H.rotation_euler = (0, 0.75 * t, 0)
    s_sun = back(prog(t, W_MORNING - 0.12, 0.22)) * (1 - prog(t, W_NIGHT - 0.15, 0.15)) if t >= S2 else (1 if t < S2 else 0)
    show(SUN, s_sun if t < S2 or t < W_NIGHT else 0)
    show(NBG, (1, 1, eo(prog(t, W_NIGHT - 0.12, 0.2))) if t >= W_NIGHT - 0.12 and t < S3 else 0)
    show(MOON, back(prog(t, W_NIGHT - 0.05, 0.22)) if t >= S2 else 0)
    BTN.location = (0, -0.008, -0.6 + 0.01 * math.sin(20 * t) * (1 if t < S2 else 0))
    # drafts pile up, tiles stay empty
    for k, d in enumerate(DRAFTS):
        tp = W_NOTHING - 0.1 + 0.22 * k
        a = prog(t, tp, 0.3)
        d.location = (0.05 * (-1) ** k, -0.03 - 0.02 * k, -1.0 + (0.85 + 0.09 * k) * eo(a))
        d.rotation_euler = (0, math.radians((-1) ** k * (6 + 4 * k)), 0)
        show(d, back(clamp(a * 1.3)) if S3 <= t < S4 and t >= tp else 0)
    for k, tl in enumerate(TILES):
        tl.scale = (0.135 * (1 + 0.06 * math.sin(6 * t + k)), 0.004, 0.135)

    # ---- the giant alarm clock: bursts in, rings, then calms down beside the calendar
    if t < S2:
        pop = back(prog(t, -0.25, 0.4))
        AC.location = Vector((-0.05, 0.7, 3.38))
        AC.rotation_euler = (0, math.radians(9 * math.sin(2 * math.pi * 9 * t)), 0)
        show(AC, 1.25 * pop)
        AC_M.rotation_euler = (0, 14 * t, 0); AC_H.rotation_euler = (0, 1.4 * t, 0)
    elif S6 <= t < S7:
        AC.location = CAL.location + Vector((1.05, -0.15, 0.1)); AC.rotation_euler = (0, 0, 0)
        show(AC, 0.55 * back(prog(t, S6 + 0.05, 0.3)))
        settle = eo(prog(t, S6, 0.8))
        AC_M.rotation_euler = (0, (1 - settle) * 20 + math.pi * 2 * 0, 0); AC_H.rotation_euler = (0, math.pi * settle + (1 - settle) * 3, 0)
    else: show(AC, 0)
    for k, z in enumerate(ZAPS):
        if t < S2:
            side = -1 if k < 3 else 1; j = k % 3
            a_ = math.radians(side * (25 + 25 * j))
            rr = 0.85 + 0.08 * math.sin(30 * t + k)
            z.location = AC.location + Vector((rr * math.sin(a_), -0.1, 0.25 + rr * math.cos(a_)))
            z.rotation_euler = (0, a_ + math.pi / 2, 0)
            show(z, (1 if (int(t * 12) + k) % 2 else 0.6) * prog(t, 0.05, 0.1))
        else: show(z, 0)

    # ---- calendar: the sticker slaps on, Fridays tick off (shot 4), sign (shot 6)
    show(STK, back(prog(t, W_SLOT - 0.05, 0.22)) if t >= S4 else 0)
    for r_, tk in enumerate(TICKS):
        tp = (W_EVERY + 0.1 + 0.18 * r_) if t < S6 else (S6 + 0.15 + 0.12 * r_)
        show(tk, back(prog(t, tp, 0.22)) * (1 + 0.08 * math.sin(6 * t + r_)) if t >= S4 + 0.3 and (S4 <= t < S5 or S6 <= t < S7) and r_ >= 1 else 0)
    show(SIGN, back(prog(t, W_KEEP - 0.25, 0.3)) if S6 <= t < S7 else 0)
    for k, s_ in enumerate(STARS):
        if S6 <= t < S7:
            a_ = 2 * math.pi * k / 8 + 0.8 * t
            s_.location = CAL.location + Vector((0.95 * math.cos(a_), -0.25, 0.45 + 0.85 * math.sin(a_)))
            s_.rotation_euler = (math.pi / 2, 3 * t + k, 0); show(s_, back(prog(t, W_BEATS - 0.1 + 0.04 * k, 0.25)))
        else: show(s_, 0)

    # ---- the bench: regulars waiting for the Friday post
    for k, (e, b, h, bub) in enumerate(CUST):
        on = S5 <= t < S6
        e.location.x = (-3.55, -3.05, -2.55, -2.05)[k] if on else -30
        h.rotation_euler = (math.radians(-18), 0, math.radians(6 * math.sin(2 * t + k)))
        tp = W_PEOPLE - 0.1 + 0.18 * k
        show(bub, back(prog(t, tp, 0.22)) * (1 + 0.05 * math.sin(8 * t + k)) if on else 0)
        b.location.z = 0.04 * spring(t, tp, 16, 0.3) * math.exp(-3 * max(0, t - tp)) if on else 0
    for k, h_ in enumerate(HEARTS):
        tp = W_WAITED + 0.07 * k
        a = prog(t, tp, 1.1)
        if S5 <= t < S6 and t >= tp:
            x0 = (-3.55, -3.05, -2.55, -2.05)[k % 4]
            h_.location = (x0 + 0.15 * math.sin(3 * a + k), 1.55, 1.2 + 1.1 * a)
            h_.rotation_euler = (math.pi / 2, 0.4 * math.sin(4 * t + k), 0)
            show(h_, back(clamp(a * 4)) * (1 - prog(a, 0.7, 0.3)))
        else: show(h_, 0)

    # ---- finale: customer in the chair, barber pole spinning
    SEAT.location.x = 1.7 if t >= S7 else -30
    POLE_IN.rotation_euler = (0, 0, 2.5 * t)
    for (e, hh, mm) in WCLK:
        mm.rotation_euler = (0, 0.6 * t, 0); hh.rotation_euler = (0, 0.05 * t, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
