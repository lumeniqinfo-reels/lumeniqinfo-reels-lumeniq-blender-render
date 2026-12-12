# "Reply with reels" (answer comments with reels): procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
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
S1, S2, S3, S4, S5, S6, LOGO = 0.0, T(3.2), T(6.32), T(8.16), T(10.88), T(14.16), 15.75
random.seed(38)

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

# ------------------------------------------------------------------ palette (night workshop: warm lamps, teal shadows)
M = dict(
    floor=mat('floor', (0.16, 0.16, 0.17), 0.7),
    wall=mat('wall', (0.06, 0.2, 0.24), 0.85),
    peg=mat('peg', (0.62, 0.42, 0.24), 0.75),
    hole=mat('hole', (0.12, 0.07, 0.04), 0.8),
    door=mat('door', (0.22, 0.27, 0.33), 0.5, 0.4),
    wood=mat('wood', (0.4, 0.22, 0.1), 0.55),
    steel=mat('steel', (0.7, 0.72, 0.75), 0.25, 1.0),
    chrome=mat('chrome', (0.85, 0.86, 0.88), 0.15, 1.0),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.35),
    tyre=mat('tyre', (0.025, 0.025, 0.03), 0.7),
    frame=mat('frame', (0.05, 0.55, 0.6), 0.3, 0.2),
    tool=mat('tool', (0.75, 0.2, 0.12), 0.4),
    tool2=mat('tool2', (0.2, 0.25, 0.3), 0.35, 0.6),
    neon=mat('neon', (1.0, 0.25, 0.55), 0.3, emit=12.0),
    lamp=mat('lamp', (1.0, 0.7, 0.4), 0.3, emit=8.0),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.1, 0.12, 0.16), 0.4, emit=0.4),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    avatar=mat('avatar', (0.55, 0.58, 0.62), 0.5, emit=0.2),
    orange=mat('orange', (1.0, 0.45, 0.08), 0.35, emit=1.2),
    spark=mat('spark', (1.0, 0.75, 0.2), 0.3, emit=8.0),
    squeak=mat('squeak', (1.0, 0.9, 0.15), 0.3, emit=5.0),
    oil=mat('oil', (0.95, 0.65, 0.1), 0.15, emit=2.0),
    skin=mat('skin', (0.52, 0.32, 0.2), 0.55),
    hair=mat('hair', (0.03, 0.02, 0.015), 0.45),
    cap=mat('cap', (0.85, 0.12, 0.1), 0.5),
    shirt=mat('shirt', (0.95, 0.62, 0.12), 0.55),
    apron=mat('apron', (0.1, 0.16, 0.28), 0.6),
    pants=mat('pants', (0.08, 0.08, 0.1), 0.6),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.12, 0.02, 0.03), 0.4),
)

def tube(p, q, r, m, parent=None, verts=8):
    p, q = Vector(p), Vector(q); d = q - p
    o = cyl((p + q) / 2, r, d.length, m, parent, verts=verts, sm=True)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o

# ------------------------------------------------------------------ workshop
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 3.0, 6), (30, 0.1, 6), M['wall'])
cube((-0.2, 2.88, 3.6), (2.6, 0.03, 1.6), M['peg'])                   # pegboard
for x in range(-12, 13):
    for z in range(-7, 8):
        if (x + z) % 2 == 0: cyl((-0.2 + x * 0.2, 2.845, 3.6 + z * 0.2), 0.022, 0.01, M['hole'], verts=6, rot=(math.pi / 2, 0, 0))
def wrench(loc, s, m, rz=0):
    e = empty(loc); e.rotation_euler = (0, math.radians(rz), 0); e.scale = (s, s, s)
    cube((0, 0, 0), (0.05, 0.02, 0.38), m, e, bevel=0.02)
    torus((0, 0, 0.42), 0.09, 0.035, m, e, rot=(math.pi / 2, 0, 0)); torus((0, 0, -0.42), 0.07, 0.03, m, e, rot=(math.pi / 2, 0, 0))
    return e
for k, x in enumerate((-2.3, -2.0, -1.7, -1.4)): wrench((x, 2.8, 2.6 + 0.08 * k), 0.8 + 0.1 * k, M['tool2'])
for k, x in enumerate((1.3, 1.6, 1.9)): wrench((x, 2.8, 2.55), 0.8, M['tool'], 8 * (k - 1))
torus((-0.2, 2.8, 2.25), 0.42, 0.06, M['tyre'], rot=(math.pi / 2, 0, 0))   # spare tyre on the board
cyl((-0.2, 2.6, 5.35), 0.035, 4.8, M['neon'], verts=8, rot=(0, math.pi / 2, 0), sm=True)   # neon strip
cube((-0.2, 2.62, 5.35), (2.5, 0.02, 0.06), M['dark'])
# roll-up garage door, right
for k in range(14): cube((4.3, 2.85, 0.2 + k * 0.4), (1.5, 0.06, 0.18), M['door'], bevel=0.03)
# workbench, left
cube((-2.6, 2.1, 1.0), (1.2, 0.6, 0.06), M['wood'])
for x in (-3.6, -1.6): cube((x, 2.1, 0.5), (0.06, 0.5, 0.5), M['dark'])
cube((-2.6, 2.1, 0.55), (1.0, 0.5, 0.35), M['tool2'], bevel=0.02)
LAMPS = []
for x in (-2.0, 0.2, 2.4):                                           # pendant lamps
    cyl((x, 0.2, 6.6), 0.01, 2.4, M['dark'], verts=6)
    LAMPS.append(cyl((x, 0.2, 5.25), 0.38, 0.32, M['dark'], verts=16, r2=0.1))
    LAMPS.append(uvs((x, 0.2, 5.08), 0.13, M['lamp']))

# ------------------------------------------------------------------ the bike on a repair stand
BIKE = empty((0.95, 0.35, 1.15))
RH, FH, WR = Vector((-0.6, 0, 0.1)), Vector((0.64, 0, 0.1)), 0.46
wheels = []
for h in (RH, FH):
    w = empty(h, BIKE)
    torus((0, 0, 0), WR, 0.045, M['tyre'], w, rot=(math.pi / 2, 0, 0))
    torus((0, 0, 0), WR - 0.05, 0.012, M['chrome'], w, rot=(math.pi / 2, 0, 0))
    for k in range(8):
        a_ = 2 * math.pi * k / 8
        tube((0, 0, 0), ((WR - 0.05) * math.cos(a_), 0, (WR - 0.05) * math.sin(a_)), 0.006, M['chrome'], w, verts=4)
    cyl((0, 0, 0), 0.04, 0.12, M['chrome'], w, verts=10, rot=(math.pi / 2, 0, 0))
    wheels.append(w)
ST, HT_, HB = Vector((-0.16, 0, 0.72)), Vector((0.52, 0, 0.74)), Vector((0.47, 0, 0.5))
for p, q in ((Vector((0, 0, 0)), ST), (Vector((0, 0, 0)), HB), (ST, HT_), (HB, HT_)): tube(p, q, 0.035, M['frame'], BIKE)
for dy in (-0.05, 0.05):
    tube((0, dy, 0), RH + Vector((0, dy, 0)), 0.022, M['frame'], BIKE); tube(ST + Vector((0, dy * 0.5, 0)), RH + Vector((0, dy, 0)), 0.02, M['frame'], BIKE)
    tube(HB + Vector((0, dy * 0.6, 0)), FH + Vector((0, dy, 0)), 0.022, M['frame'], BIKE)
tube(HT_, HT_ + Vector((-0.03, 0, 0.2)), 0.025, M['dark'], BIKE)
tube(HT_ + Vector((-0.03, -0.25, 0.2)), HT_ + Vector((-0.03, 0.25, 0.2)), 0.022, M['dark'], BIKE)
tube(ST, ST + Vector((-0.03, 0, 0.12)), 0.02, M['chrome'], BIKE)
cube(ST + Vector((-0.06, 0, 0.15)), (0.14, 0.06, 0.03), M['dark'], BIKE, bevel=0.02)
RING = empty((0, -0.07, 0), BIKE)
cyl((0, 0, 0), 0.16, 0.015, M['chrome'], RING, verts=24, rot=(math.pi / 2, 0, 0))
cyl((0, -0.01, 0), 0.06, 0.02, M['dark'], RING, verts=12, rot=(math.pi / 2, 0, 0))
CRANK = empty((0, -0.1, 0), BIKE)
cube((0, 0, -0.1), (0.02, 0.015, 0.11), M['dark'], CRANK); cube((0, -0.06, -0.21), (0.06, 0.05, 0.015), M['dark'], CRANK)
cyl(RH + Vector((0, -0.07, 0)), 0.075, 0.015, M['chrome'], BIKE, verts=16, rot=(math.pi / 2, 0, 0))
# chain path: top run, round the cog, bottom run, round the ring
def chain_path():
    pts = []
    for k in range(13): a_ = math.pi / 2 + math.pi * k / 12; pts.append(RH + Vector((0.08 * math.cos(a_), 0, 0.08 * math.sin(a_))))
    for k in range(13): a_ = -math.pi / 2 + math.pi * k / 12; pts.append(Vector((0.165 * math.cos(a_), 0, 0.165 * math.sin(a_))))
    pts.append(pts[0]); L = [0.0]
    for i in range(1, len(pts)): L.append(L[-1] + (pts[i] - pts[i - 1]).length)
    return pts, L
CP, CL = chain_path()
def chain_at(s):
    s %= CL[-1]
    for i in range(1, len(CL)):
        if CL[i] >= s:
            f = (s - CL[i - 1]) / max(1e-6, CL[i] - CL[i - 1]); return CP[i - 1].lerp(CP[i], f)
    return CP[0]
LINKS = [cube((0, 0, 0), (0.016, 0.012, 0.011), M['tool2'], BIKE) for _ in range(44)]
# repair stand
tube((1.0, 0.45, 0.0), (0.85, 0.45, 1.75), 0.04, M['dark'])
tube((0.85, 0.45, 1.75), (0.82, 0.35, 1.72), 0.03, M['tool'])
for a_ in (0.4, 2.5, 4.6): tube((1.0, 0.45, 0.02), (1.0 + 0.45 * math.cos(a_), 0.45 + 0.45 * math.sin(a_), 0.02), 0.03, M['dark'])
squeaks = []
for k in range(5):
    z = flatmesh([(0, 0), (0.06, 0.08), (0.12, 0), (0.18, 0.08), (0.24, 0), (0.24, 0.035), (0.18, 0.115), (0.12, 0.035), (0.06, 0.115), (0, 0.035)], 0.015, M['squeak'])
    z.scale = (0, 0, 0); squeaks.append(z)

# ------------------------------------------------------------------ Dev (the mechanic)
dev = empty((-0.6, 0.75, 0))
body = empty((0, 0, 0), dev)
for dx in (-0.15, 0.15):
    cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
    cube((dx, -0.06, 0.05), (0.1, 0.17, 0.05), M['dark'], body, bevel=0.03)
cyl((0, 0, 1.3), 0.34, 0.4, M['pants'], body, verts=10, r2=0.33)
cyl((0, 0, 1.84), 0.33, 0.8, M['shirt'], body, verts=10, r2=0.41)
cube((0, -0.33, 1.5), (0.27, 0.03, 0.5), M['apron'], body)
cube((0, -0.36, 1.35), (0.12, 0.01, 0.09), M['tool2'], body)          # apron pocket
cyl((0, 0, 2.32), 0.1, 0.2, M['skin'], body, verts=8)
head = empty((0, 0, 2.74), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.04, 0.12), 0.335, M['hair'], head, sub=2, scale=(1.02, 1, 0.62))
CAP = empty((0, 0.02, 0.2), head)                                    # backwards cap
uvs((0, 0, 0), 0.34, M['cap'], CAP, scale=(1.0, 1.0, 0.52))
cube((0, 0.36, -0.04), (0.2, 0.14, 0.02), M['cap'], CAP, rot=(math.radians(-12), 0, 0))
eyes = [ico((dx, -0.31, 0.02), 0.045, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
brows = [cube((dx, -0.31, 0.12), (0.075, 0.015, 0.02), M['hair'], head) for dx in (-0.12, 0.12)]
cube((0, -0.32, -0.08), (0.12, 0.02, 0.025), M['hair'], head)          # moustache
mouth = ico((0, -0.31, -0.17), 0.05, M['mouthm'], head, sub=1, scale=(1.4, 0.5, 0.4))
for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.41, 0, 2.17), body)
    cyl((0, 0, -0.2), 0.1, 0.4, M['shirt'], pv, verts=8)
    cyl((0, 0, -0.6), 0.085, 0.45, M['skin'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
hp = empty((0, -0.05, -0.97), arms[1])                                # phone in his right hand
cube((0, 0, 0), (0.17, 0.02, 0.33), M['phone'], hp, bevel=0.03)
cube((0, -0.021, 0), (0.15, 0.002, 0.31), M['white'], hp)
can = empty((0, -0.05, -0.98), arms[1])                               # oil can
cyl((0, 0, 0), 0.09, 0.2, M['tool'], can, verts=12, sm=True)
cyl((0, 0, 0.13), 0.09, 0.06, M['chrome'], can, verts=12, r2=0.03)
tube((0, 0, 0.15), (0.32, 0, 0.32), 0.012, M['chrome'], can, verts=6)
drops = [uvs((0, 0, 0), 0.025, M['oil']) for _ in range(5)]
for d in drops: d.scale = (0, 0, 0)

# ------------------------------------------------------------------ comments and reels
def bubble(txt_lines=None, q=False, dots=False, size=1.0):
    e = empty((0, 0, 0))
    cube((0, 0, 0), (0.8 * size, 0.05, 0.36 * size), M['white'], e, bevel=0.12 * size)
    flatmesh([(-0.5 * size, -0.3 * size), (-0.2 * size, -0.3 * size), (-0.62 * size, -0.6 * size)], 0.08, M['white'], e)
    av = empty((-0.86 * size, -0.02, 0.36 * size), e)                 # the stranger's avatar
    cyl((0, 0, 0), 0.2 * size, 0.05, M['avatar'], av, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.04, 0.04 * size), 0.065 * size, M['white'], av); uvs((0, -0.04, -0.1 * size), 0.1 * size, M['white'], av, scale=(1, 0.4, 0.5))
    ds = []
    if dots:
        ds = [uvs((x * size, -0.07, 0), 0.07 * size, M['avatar'], e) for x in (-0.25, 0, 0.25)]
    if txt_lines:
        for i, ln in enumerate(txt_lines):
            label(e, ln, 0.19 * size, (0, -0.08, (0.11 - 0.24 * i) * size), M['ink'])
    if q: label(e, '?', 0.55 * size, (0, -0.08, -0.03), M['orange'])
    e.scale = (0, 0, 0)
    return dict(e=e, dots=ds)
def reel(icon=0, sticker=True):
    e = empty((0, 0, 0))
    cube((0, 0, 0), (0.34, 0.03, 0.62), M['phone'], e, bevel=0.05)
    cube((0, -0.032, 0), (0.3, 0.003, 0.58), M['screen'], e)
    flatmesh([(-0.09, -0.12), (-0.09, 0.12), (0.12, 0)], 0.02, M['orange'], e).location = (0.02, -0.05, -0.05)
    ic = empty((0, -0.06, -0.38), e)
    if icon == 0:
        torus((0, 0, 0), 0.11, 0.025, M['white'], ic, rot=(math.pi / 2, 0, 0))
    elif icon == 1:
        cube((0, 0, 0), (0.025, 0.01, 0.12), M['white'], ic); torus((0, 0, 0.13), 0.04, 0.015, M['white'], ic, rot=(math.pi / 2, 0, 0))
    else:
        cyl((0, 0, 0), 0.04, 0.22, M['white'], ic, verts=8, rot=(0, math.pi / 2, 0))
    if sticker:                                                       # the replied-to comment, stuck on the reel
        st = empty((0, -0.05, 0.38), e)
        cube((0, 0, 0), (0.24, 0.015, 0.08), M['white'], st, bevel=0.04)
        cyl((-0.17, -0.02, 0), 0.045, 0.02, M['avatar'], st, verts=16, rot=(math.pi / 2, 0, 0))
        cube((0.04, -0.02, 0.02), (0.13, 0.005, 0.012), M['avatar'], st); cube((0.0, -0.02, -0.02), (0.09, 0.005, 0.012), M['avatar'], st)
    e.scale = (0, 0, 0)
    return e

B1 = bubble(dots=True)                                                # shot 1: bursts out of his phone
B2 = bubble(['WHY DOES MY', 'CHAIN SQUEAK?'])                         # shot 2: the comment
B3 = bubble(['WHY DOES MY', 'CHAIN SQUEAK?'])                         # shot 3: small, above his reply
R3 = reel(0)
ARROW3 = empty((0, 0, 0))
flatmesh([(-0.05, 0.25), (0.05, 0.25), (0.05, -0.05), (0.14, -0.05), (0, -0.22), (-0.14, -0.05), (-0.05, -0.05)], 0.04, M['orange'], ARROW3)
ARROW3.scale = (0, 0, 0)
# shot 4: question bubbles fly in and turn into videos on the pegboard
GRID = [Vector((x, 2.2, z)) for z in (5.38, 3.98) for x in (-1.2, 0.0, 1.2)]
Q4 = [bubble(q=True, size=0.55) for _ in GRID]
V4 = [reel(k % 3) for k in range(len(GRID))]
# shot 5: the takeaway
B5 = bubble(q=True, size=0.7)
A5 = empty((0, 0, 0))
flatmesh([(-0.06, 0.25), (0.06, 0.25), (0.06, -0.05), (0.17, -0.05), (0, -0.25), (-0.17, -0.05), (-0.06, -0.05)], 0.04, M['orange'], A5)
A5.scale = (0, 0, 0)
R5 = [reel(k) for k in range(3)]
# shot 6: little play icons floating up around him
PLAYS = []
for k in range(9):
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.16, 0.04, M['white'], e, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
    flatmesh([(-0.05, -0.07), (-0.05, 0.07), (0.07, 0)], 0.02, M['orange'], e).location = (0.01, -0.04, 0)
    e.scale = (0, 0, 0); PLAYS.append(dict(e=e, x=random.uniform(-1.0, 1.7), z=random.uniform(3.3, 4.2), ph=random.uniform(0, 6.28)))
sparks = [ico((0, 0, 0), random.uniform(0.025, 0.05), M['spark'], None, sub=1) for _ in range(18)]
SPK = [dict(o=o, d=Vector((random.uniform(-1, 1), random.uniform(-1.0, -0.2), random.uniform(-0.3, 1))).normalized() * random.uniform(0.5, 1.1)) for o in sparks]

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -6, 6), (math.radians(55), 0, math.radians(-35)), 1300, 4, (1.0, 0.72, 0.45))     # warm key
area((5, -3, 4.5), (math.radians(70), 0, math.radians(60)), 650, 3, (0.35, 0.75, 1.0))       # cool rim
area((0, -6, 2.5), (math.radians(90), 0, 0), 220, 6, (0.75, 0.85, 1.0))                      # soft front fill
for x in (-2.0, 0.2, 2.4):
    bpy.ops.object.light_add(type='POINT', location=(x, 0.2, 4.9)); bpy.context.object.data.energy = 220; bpy.context.object.data.color = (1, 0.65, 0.35)
bpy.ops.object.light_add(type='POINT', location=(-0.2, 2.3, 5.2)); bpy.context.object.data.energy = 120; bpy.context.object.data.color = (1, 0.3, 0.6)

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

W_STRANGER, W_WHY, W_SQUEAK, W_REEL = T(2.08), T(4.48), T(5.44), T(7.28)
W_QUESTION, W_ANSWER, W_REELS, W_POSTS = T(8.56), T(10.88), T(11.84), T(13.2)

def shot_cam(t):
    if t < S2:   # close on Dev: a comment bursts out of his phone
        x = eo(prog(t, -0.3, S2 + 0.3)); return vlerp((-0.15, -2.9, 2.85), (-0.25, -2.5, 2.85), x), vlerp((-0.45, 0.5, 2.85), (-0.45, 0.5, 2.9), x), 38
    if t < S3:   # the comment over the squeaky chain
        x = eio(prog(t, S2, S3 - S2)); return vlerp((1.0, -2.9, 1.85), (0.9, -2.5, 1.9), x), vlerp((0.85, 0.35, 1.95), (0.85, 0.35, 2.0), x), 34
    if t < S4:   # he oils the chain; his reply reel pops up under the comment
        x = eio(prog(t, S3, S4 - S3)); return vlerp((-0.45, -4.4, 2.5), (-0.2, -4.0, 2.5), x), vlerp((0.0, 0.4, 2.45), (0.05, 0.4, 2.5), x), 33
    if t < S5:   # question bubbles fly in, each turns into a video on the board
        x = eio(prog(t, S4, S5 - S4)); return vlerp((0.0, -3.0, 3.6), (0.0, -2.7, 3.65), x), vlerp((0.0, 2.2, 4.0), (0.0, 2.2, 4.05), x), 30
    if t < S6:   # takeaway: comment -> reel -> next posts
        x = eio(prog(t, S5, S6 - S5)); return vlerp((-0.4, -5.2, 3.3), (0.35, -5.0, 3.35), x), vlerp((0, -1.5, 3.3), (0, -1.5, 3.3), x), 34
    x = eo(prog(t, S6, LOGO - S6))  # wide: Dev spins the wheel and waves
    return vlerp((0.8, -5.0, 2.5), (0.45, -4.4, 2.5), x), vlerp((0.3, 0.5, 2.3), (0.3, 0.5, 2.35), x), 30

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    # ---- Dev (out of the takeaway shot)
    dev.location.x = -0.6 if not (S4 <= t < S6) else -30.0
    for o in LAMPS: o.hide_render = (S4 <= t < S5)
    armL = armR = (0, 0, 0); show(hp, 0); show(can, 0)
    head.rotation_euler = (0, 0, 0); dev.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    mouth.scale = (1.4, 0.5, 0.4)
    for b in brows: b.location.z = 0.12
    if t < S2:               # reading his phone; a comment bursts out
        s = spring(t, -0.3, 12, 0.5)
        armR = (math.radians(-112 * s), 0, math.radians(10 * s)); armL = (math.radians(-30), 0, math.radians(-8))
        show(hp, 1)
        mouth.scale = (0.9, 0.5, 1.25) if t < 1.6 else (1.8, 0.5, 0.55)
        for b in brows: b.location.z = 0.17 if t < 1.6 else 0.13
        head.rotation_euler = (math.radians(-12 + 4 * eio(prog(t, 1.4, 0.5))), 0, math.radians(-14 + 10 * eio(prog(t, 1.4, 0.5))))
    elif S3 <= t < S4:       # oiling the chain, then a look to camera
        r = spring(t, S3 - 0.2, 10, 0.6)
        armR = (math.radians(-25 * r), math.radians(-42 * r), 0); armL = (math.radians(-20), 0, 0)
        show(can, 1)
        lk = eio(prog(t, W_REEL - 0.15, 0.3))
        head.rotation_euler = (math.radians(18 * (1 - lk)), 0, math.radians(30 * (1 - lk)))
        mouth.scale = (1.9, 0.5, 0.6) if t > W_REEL else (1.2, 0.5, 0.35)
    elif t >= S6:            # waving, after spinning the wheel
        w = spring(t, S6 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(140 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S6))) * w), 0)
        armL = (math.radians(-45), 0, math.radians(-25)); mouth.scale = (1.9, 0.5, 0.6)
        head.rotation_euler = (0, 0, math.radians(8))
    else:
        armL = (0, math.radians(8), 0); armR = (0, math.radians(-8), 0)
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR
    bpy.context.view_layer.update()
    from mathutils import Euler
    if t < S2:
        want = Euler((0, 0, math.radians(-14))).to_quaternion()
        hp.rotation_euler = (arms[1].matrix_world.to_quaternion().inverted() @ want).to_euler()
    if S3 <= t < S4:
        want = Euler((0, math.radians(55 + 8 * math.sin(2 * math.pi * 1.5 * t)), 0)).to_quaternion()
        can.rotation_euler = (arms[1].matrix_world.to_quaternion().inverted() @ want).to_euler()
    bpy.context.view_layer.update()

    # ---- bike: wheel and chain turn once he has oiled it
    spin = 0.0
    if t < S2: spin = 0.0
    elif t < S3: spin = 0.9 * (t - S2)
    elif t < S4: spin = 0.9 * (S3 - S2) + 3.0 * max(0.0, t - (S3 + 0.4))
    elif t >= S6: spin = 6.0 * eo(prog(t, S6, 2.0)) * 2.0
    wheels[0].rotation_euler = (0, spin * 2.2, 0); wheels[1].rotation_euler = (0, spin * 0.6, 0)
    RING.rotation_euler = (0, spin, 0); CRANK.rotation_euler = (0, spin, 0)
    off = spin * 0.165
    for i, l in enumerate(LINKS):
        l.location = chain_at(-off + CL[-1] * i / len(LINKS)) + Vector((0, -0.07, 0))
    # squeak marks pop from the chain in shot 2 (and at the start of shot 3, before the oil)
    for k, z in enumerate(squeaks):
        u = None
        for tz in (W_WHY - 0.1, W_SQUEAK - 0.05, S3 + 0.05):
            if 0 <= t - tz - 0.07 * k < 0.55: u = t - tz - 0.07 * k
        if u is None or t >= S4: show(z, 0); continue
        a_ = 2.2 * k / 5 - 0.2
        z.location = BIKE.location + Vector((-0.3 + 0.12 * k + 0.4 * u * math.cos(a_), -0.25, 0.25 + 0.5 * u + 0.08 * k))
        z.rotation_euler = (0, math.radians(-30 + 15 * k), 0); show(z, 1.3 * back(clamp(u / 0.15)) * (1 - clamp((u - 0.35) / 0.2)))
    for k, d in enumerate(drops):
        u = (t - S3 - 0.2 - 0.18 * k) % 0.9
        if S3 + 0.2 <= t < S4 and t > S3 + 0.2 + 0.18 * k:
            tip = can.matrix_world @ Vector((0.32, 0, 0.32))
            d.location = tip + Vector((0, 0, -1.6 * u * u)); show(d, 1 if u < 0.45 else 0)
        else: show(d, 0)

    # ---- shot 1: the comment bursts out of his phone; sparks; typing dots, then the stranger's avatar
    if t < S2:
        ph = hp.matrix_world.translation
        up = eo(prog(t, -0.25, 0.55))
        B1['e'].location = ph.lerp(Vector((-0.42, -0.35, 3.62)), up)
        B1['e'].rotation_euler = (0, math.radians(-8 + 8 * up), math.radians(-12 * (1 - up)))
        show(B1['e'], 0.48 * back(prog(t, -0.25, 0.45)))
        for k, d in enumerate(B1['dots']): d.location.z = 0.06 * max(0, math.sin(2 * math.pi * 2.2 * t - k * 0.9))
        for s_ in SPK:
            u = t + 0.15
            if u < 0.9:
                s_['o'].location = ph + Vector((0, -0.2, 0.3)) + s_['d'] * eo(clamp(u / 0.6)); show(s_['o'], 1.0 - clamp((u - 0.5) / 0.4))
            else: show(s_['o'], 0)
    else:
        show(B1['e'], 0)
        for s_ in SPK: show(s_['o'], 0)

    # ---- shot 2: the comment, big, over the bike
    if S2 <= t < S3:
        B2['e'].location = Vector((0.85, -0.25, 2.62)) + Vector((0, 0, 0.03 * math.sin(2 * t)))
        B2['e'].rotation_euler = (0, math.radians(2 * math.sin(1.7 * t)), 0)
        show(B2['e'], 0.62 * back(prog(t, S2 - 0.02, 0.35)))
    else: show(B2['e'], 0)

    # ---- shot 3: the comment (small) -> arrow -> his reply reel
    if S3 <= t < S4:
        B3['e'].location = Vector((0.5, -0.6, 3.78)); show(B3['e'], 0.42 * back(prog(t, S3 - 0.02, 0.3)))
        ARROW3.location = Vector((0.6, -0.65, 3.3)); show(ARROW3, back(prog(t, W_REEL - 0.3, 0.25)))
        R3.location = Vector((0.6, -0.6, 2.62)); R3.rotation_euler = (0, math.radians(3 * math.sin(2 * t)), math.radians(-8))
        show(R3, 0.75 * back(prog(t, W_REEL - 0.12, 0.35)))
    else: show(B3['e'], 0); show(ARROW3, 0); show(R3, 0)

    # ---- shot 4: every question flies in and becomes a video on the board
    for k, (q, v, g) in enumerate(zip(Q4, V4, GRID)):
        if S4 <= t < S5:
            t0 = S4 + 0.05 + 0.27 * k; side = -1 if k % 2 == 0 else 1
            fly = eo(prog(t, t0, 0.45)); flip = eio(prog(t, t0 + 0.5, 0.3))
            p = g + Vector((side * 3.2 * (1 - fly), -0.4 - 1.0 * (1 - fly), 0.6 * (1 - fly)))
            q['e'].location = p; v.location = p
            ang = math.pi * flip
            q['e'].rotation_euler = (0, 0, ang); v.rotation_euler = (0, 0, ang - math.pi)
            show(q['e'], 0.62 * back(prog(t, t0, 0.25)) if flip < 0.5 else 0)
            show(v, 1.0 if flip >= 0.5 else 0)
        else: show(q['e'], 0); show(v, 0)

    # ---- shot 5: comment -> arrow -> reel, then the reel becomes three posts
    if S5 <= t < S6:
        B5['e'].location = Vector((0, -1.5, 4.5)); show(B5['e'], back(prog(t, S5 - 0.02, 0.35)))
        A5.location = Vector((0, -1.55, 3.95)); show(A5, back(prog(t, W_ANSWER + 0.3, 0.25)))
        spread = eo(prog(t, W_POSTS - 0.1, 0.45))
        for k, r in enumerate(R5):
            dx = (k - 1) * 0.7 * spread
            r.location = Vector((dx, -1.5 + 0.05 * abs(k - 1), 3.2)); r.rotation_euler = (0, 0, math.radians(-8 * (k - 1) * spread))
            if k == 1: show(r, 0.72 * back(prog(t, W_REELS - 0.35, 0.35)))
            else: show(r, 0.72 * back(prog(t, W_POSTS - 0.1, 0.3)))
    else:
        show(B5['e'], 0); show(A5, 0)
        for r in R5: show(r, 0)

    # ---- shot 6: play icons float up around him
    for k, p in enumerate(PLAYS):
        if t >= S6:
            u = t - S6 - 0.1 - 0.09 * k
            if u < 0: show(p['e'], 0); continue
            p['e'].location = Vector((p['x'], -0.6, p['z'] + 0.25 * math.sin(2 * math.pi * 0.5 * u + p['ph'])))
            show(p['e'], 0.9 * back(clamp(u / 0.3)))
        else: show(p['e'], 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
