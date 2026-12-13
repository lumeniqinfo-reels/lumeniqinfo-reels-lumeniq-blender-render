# "Fix your hook first" (fix the first second before polishing the edit): procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
# Shots follow the voice-over clock: T(o) = o/1.15 + 0.15 (o = seconds in the raw ElevenLabs take).
import bpy, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
T = lambda o: o / 1.15 + 0.15
S1, S2, S3, S4, S5, S6, S7, S8, LOGO = 0.0, T(2.0), T(4.88), T(6.72), T(8.32), T(11.72), T(13.8), T(15.36), 16.15
random.seed(40)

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
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.7'))
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.75, 0.62, 0.66, 1)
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


# ------------------------------------------------------------------ palette (tailor's shop at night: plum walls, warm lamp, cloth)
M = dict(
    floor=mat('floor', (0.3, 0.2, 0.15), 0.7),
    wall=mat('wall', (0.36, 0.17, 0.25), 0.9),
    trim=mat('trim', (0.9, 0.84, 0.74), 0.6),
    wood=mat('wood', (0.45, 0.27, 0.14), 0.6),
    night=mat('night', (0.05, 0.08, 0.2), 0.5, emit=1.0),
    moon=mat('moon', (1.0, 0.95, 0.8), 0.5, emit=6.0),
    metal=mat('metal', (0.78, 0.8, 0.82), 0.22, 1.0),
    red=mat('red', (0.85, 0.1, 0.1), 0.35),
    rec=mat('rec', (1.0, 0.08, 0.05), 0.3, emit=5.0),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 1.0),
    star=mat('star', (1.0, 0.82, 0.3), 0.3, emit=3.5),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.1, 0.1, 0.12), 0.5, emit=0.3),
    dull=mat('dull', (0.72, 0.66, 0.58), 0.7, emit=0.15),
    hookbg=mat('hookbg', (0.12, 0.3, 0.34), 0.6, emit=0.35),
    bar=mat('bar', (0.4, 0.4, 0.44), 0.5, emit=0.3),
    fillg=mat('fillg', (0.2, 0.85, 0.45), 0.3, emit=2.0),
    white=mat('white', (0.97, 0.97, 0.97), 0.4, emit=0.45),
    ink=mat('ink', (0.03, 0.03, 0.05), 0.4),
    avatar=mat('avatar', (0.55, 0.58, 0.62), 0.5, emit=0.25),
    check=mat('check', (0.15, 0.75, 0.4), 0.3, emit=1.5),
    jacket=mat('jacket', (0.08, 0.22, 0.45), 0.65),
    lining=mat('lining', (0.8, 0.3, 0.2), 0.5),
    form=mat('form', (0.85, 0.78, 0.66), 0.6),
    skin=mat('skin', (0.5, 0.31, 0.2), 0.55),
    hair=mat('hair', (0.05, 0.035, 0.03), 0.45),
    shirt=mat('shirt', (0.93, 0.92, 0.88), 0.6),
    vest=mat('vest', (0.78, 0.5, 0.12), 0.6),
    tape=mat('tape', (0.98, 0.85, 0.2), 0.4),
    pants=mat('pants', (0.12, 0.11, 0.13), 0.6),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.35),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    mouthm=mat('mouthm', (0.12, 0.02, 0.03), 0.4),
    mug=mat('mug', (0.9, 0.9, 0.86), 0.3),
    blade=mat('blade', (0.85, 0.87, 0.9), 0.3, 0.4, emit=0.15),
)
CLIPC = [(0.9, 0.35, 0.5), (0.35, 0.6, 0.95), (0.95, 0.7, 0.2), (0.5, 0.85, 0.55), (0.75, 0.45, 0.95), (0.95, 0.5, 0.3)]
CM = [mat('c%d' % i, c, 0.5, emit=1.2) for i, c in enumerate(CLIPC)]
BOLTC = [(0.7, 0.12, 0.15), (0.1, 0.35, 0.3), (0.85, 0.7, 0.4), (0.15, 0.2, 0.45), (0.6, 0.5, 0.65), (0.9, 0.55, 0.25),
         (0.25, 0.25, 0.27), (0.75, 0.75, 0.7), (0.45, 0.6, 0.25)]
BM = [mat('b%d' % i, c, 0.85) for i, c in enumerate(BOLTC)]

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

# ------------------------------------------------------------------ the shop
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 1.9, 6), (30, 0.1, 6), M['wall'])
cube((0, 1.78, 0.12), (30, 0.03, 0.12), M['trim'])
# night window, top left, with a moon
cube((-1.45, 1.79, 3.55), (0.62, 0.02, 0.75), M['night'])
cyl((-1.2, 1.76, 3.95), 0.16, 0.02, M['moon'], verts=24, rot=(math.pi / 2, 0, 0), sm=True)
for x in (-2.07, -1.45, -0.83): cube((x, 1.74, 3.55), (0.035, 0.03, 0.78), M['trim'])
for z in (2.8, 3.55, 4.3): cube((-1.45, 1.74, z), (0.65, 0.03, 0.035), M['trim'])
cube((-1.45, 1.66, 2.74), (0.75, 0.14, 0.04), M['trim'])
# shelves of cloth bolts, right wall
for j, z in enumerate((3.5, 2.6, 1.7)):
    cube((1.75, 1.65, z), (0.62, 0.17, 0.025), M['wood'])
    for k in range(3):
        cyl((1.35 + 0.4 * k, 1.6, z + 0.15), 0.12, 0.62, BM[j * 3 + k], verts=12, rot=(0, math.pi / 2, 0.15 * (k - 1)), sm=True)
# hanging lamp over the table
cyl((-0.2, -0.1, 4.6), 0.01, 1.6, M['dark'], verts=6)
cyl((-0.2, -0.1, 3.75), 0.35, 0.3, M['vest'], verts=20, r2=0.08, sm=True)

# ------------------------------------------------------------------ the giant phone: an edit timeline, then the hook card
P = Vector((0.55, 1.0, 2.6))
cube(P, (0.5, 0.03, 0.95), M['phone'], bevel=0.07)
cube(P + Vector((0, -0.032, 0)), (0.465, 0.002, 0.91), M['screen'])
DULL = empty(P + Vector((0, -0.045, 0.32)))                           # his old first frame: a slow "WELCOME" card
cube((0, 0, 0), (0.42, 0.006, 0.5), M['dull'], DULL)
LOGOD = empty((0, -0.02, 0.1), DULL)
cyl((0, 0, 0), 0.13, 0.02, M['vest'], LOGOD, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
label(LOGOD, 'K', 0.16, (0, -0.02, 0), M['white'])
label(DULL, 'WELCOME', 0.085, (0, -0.02, -0.2), M['ink'])
for dz, w in ((-0.31, 0.22), (-0.37, 0.15)): cube((0, -0.012, dz), (w, 0.004, 0.012), M['bar'], DULL)
TL = empty(P + Vector((0, -0.045, -0.55)))                            # the edit timeline he polished all night
CLIPS = []
for r_ in range(3):
    x = -0.42
    while x < 0.38:
        w = random.uniform(0.06, 0.16); w = min(w, 0.42 - x)
        o = cube((x + w / 2, 0, 0.13 - 0.13 * r_), (w / 2 - 0.006, 0.01, 0.05), CM[random.randrange(6)], TL)
        CLIPS.append((o, Vector(o.location), Vector((random.uniform(0.6, 1.6), random.uniform(-0.8, -0.3), random.uniform(0.3, 1.4)))))
        x += w
PH = cube((0.05, -0.02, 0), (0.008, 0.01, 0.22), M['rec'], TL)
HOOKC = empty(P + Vector((0, -0.045, 0.32)))                           # his new first frame: one snip
cube((0, 0, 0), (0.42, 0.006, 0.5), M['hookbg'], HOOKC)
cyl((0.0, -0.03, 0.05), 0.14, 0.4, M['jacket'], HOOKC, verts=8, r2=0.2)
tube((0.18, -0.03, 0.18), (0.25, -0.03, -0.12), 0.05, M['jacket'], HOOKC)
uvs((0.0, -0.03, 0.3), 0.06, M['form'], HOOKC)
for s_ in (-1, 1):
    tube((0.28, -0.07, 0.2), (0.28 + 0.2 * math.cos(math.radians(160 + 18 * s_)), -0.07, 0.2 + 0.2 * math.sin(math.radians(160 + 18 * s_))), 0.012, M['metal'], HOOKC)
    torus((0.36, -0.07, 0.2 + 0.05 * s_), 0.035, 0.01, M['red'], HOOKC, rot=(math.pi / 2, 0, 0))
cube((0, -0.02, -0.33), (0.22, 0.006, 0.06), M['white'], HOOKC)
label(HOOKC, 'ONE SNIP', 0.075, (0, -0.032, -0.335), M['ink'])
cube((0, -0.02, -0.46), (0.36, 0.004, 0.012), M['bar'], HOOKC)
FILL = empty((-0.36, -0.03, -0.46), HOOKC)
cube((0.36, 0, 0), (0.36, 0.004, 0.014), M['fillg'], FILL)
STARS = [starshape(random.uniform(0.07, 0.12), M['star']) for _ in range(14)]
SD = [Vector((math.cos(a_) * 0.9, -random.uniform(0.3, 0.8), math.sin(a_) * 0.95)) for a_ in [2 * math.pi * k / 14 + 0.3 for k in range(14)]]

# ------------------------------------------------------------------ cutting table + night-shift mugs
TAB = empty((0, 0, 0))
cube((-0.35, -0.2, 1.05), (0.62, 0.36, 0.035), M['wood'], TAB)
for x in (-0.9, 0.2):
    for y in (-0.5, 0.1): cube((x, y, 0.52), (0.035, 0.035, 0.5), M['wood'], TAB)
cube((-0.45, -0.25, 1.09), (0.3, 0.2, 0.006), M['jacket'], TAB, rot=(0, 0, 0.2))       # cut cloth
for (x, y) in ((-0.82, -0.35), (-0.7, -0.45), (0.1, -0.4)):
    cyl((x, y, 1.17), 0.06, 0.14, M['mug'], TAB, verts=12, sm=True)
    torus((x + 0.07, y, 1.17), 0.035, 0.012, M['mug'], TAB, rot=(math.pi / 2, 0, 0))

# ------------------------------------------------------------------ the mannequin in a jacket (shots 4, 5, 8)
M0 = Vector((-1.55, 0.55, 0))
MAN = empty(M0)
cyl((0, 0, 0.03), 0.3, 0.06, M['wood'], MAN, verts=16)
cyl((0, 0, 0.7), 0.03, 1.3, M['metal'], MAN, verts=8)
cyl((0, 0, 1.95), 0.27, 1.0, M['jacket'], MAN, verts=10, r2=0.4)         # jacket body, wider at the shoulders
cube((0, 0, 2.43), (0.4, 0.2, 0.05), M['jacket'], MAN, bevel=0.04)      # shoulders
cyl((0, 0, 2.55), 0.09, 0.18, M['form'], MAN, verts=10)
ico((0, 0, 2.7), 0.12, M['form'], MAN, sub=2)
for s_ in (-1, 1):
    cube((0.1 * s_, -0.34, 2.15), (0.06, 0.01, 0.26), M['lining'], MAN, rot=(0, -0.35 * s_, 0))   # lapels
for z in (1.75, 1.95): uvs((0.0, -0.33, z), 0.025, M['gold'], MAN)
SLV0 = Vector((M0.x - 0.42, M0.y, 2.38))
lsl = empty(SLV0); tube((0, 0, 0), (-0.08, 0, -0.85), 0.09, M['jacket'], lsl)       # left sleeve (stays)
SHOULDER = M0 + Vector((0.42, 0, 2.38))
SLV = empty(SHOULDER)                                                  # the right sleeve: snipped off in shot 5
tube((0, 0, 0), (0.08, 0, -0.85), 0.09, M['jacket'], SLV)
torus((0.08, 0, -0.85), 0.085, 0.025, M['shirt'], SLV)
STITCH = empty(SHOULDER + Vector((0, -0.01, -0.02)))
for k in range(7):
    a_ = 2 * math.pi * k / 7
    cube((0.095 * math.cos(a_) * 0.3, -0.09 * math.cos(a_), 0.095 * math.sin(a_)), (0.008, 0.008, 0.022), M['white'], STITCH, rot=(0, a_, 0))
SCRAPS = [cube((0, 0, 0), (0.03, 0.004, 0.02), M['jacket'], None, rot=(random.uniform(0, 3), 0, random.uniform(0, 3))) for _ in range(8)]
SV = [Vector((random.uniform(-0.6, 0.6), random.uniform(-0.6, -0.2), random.uniform(0.2, 0.9))) for _ in range(8)]
# the scissors
SCI = empty((0, 0, 0))
BL = []
for s_ in (-1, 1):
    e = empty((0, 0, 0), SCI)
    flatmesh([(0.02, 0.045), (-0.55, 0.008), (-0.55, -0.008), (0.02, -0.05)], 0.03, M['blade'], e)
    tube((0, 0, 0), (0.22, 0, 0.06 * s_), 0.02, M['metal'], e)
    torus((0.3, 0, 0.08 * s_), 0.08, 0.025, M['red'], e, rot=(math.pi / 2, 0, 0))
    BL.append((e, s_))
uvs((0, -0.02, 0), 0.03, M['metal'], SCI)
# viewfinder (shot 4) + the camera phone on a tripod
VF = []
for sx in (-1, 1):
    for sz in (-1, 1):
        e = empty(M0 + Vector((sx * 0.62, -0.45, 1.75 + sz * 1.05)))
        cube((-sx * 0.1, 0, 0), (0.12, 0.012, 0.02), M['white'], e); cube((0, 0, -sz * 0.1), (0.02, 0.012, 0.12), M['white'], e)
        VF.append(e)
RECD = uvs(M0 + Vector((-0.45, -0.45, 2.7)), 0.06, M['rec'])
TRI = empty((-1.05, -0.25, 0))
for k in range(3):
    a_ = 2 * math.pi * k / 3 + 0.3
    tube((0, 0, 1.35), (0.3 * math.cos(a_), 0.3 * math.sin(a_), 0), 0.015, M['dark'], TRI)
TPH = empty((0, 0, 1.47), TRI)
cube((0, 0, 0), (0.1, 0.012, 0.19), M['phone'], TPH, bevel=0.02)
cube((0, -0.014, 0), (0.09, 0.002, 0.17), M['hookbg'], TPH)
TPH.rotation_euler = (0, 0, math.radians(-35))
TREC = uvs((0.06, -0.025, 0.14), 0.014, M['rec'], TPH)

# ------------------------------------------------------------------ Kabir (the tailor)
kab = empty((-0.35, 0.5, 0))
body = empty((0, 0, 0), kab)
for dx in (-0.15, 0.15):
    cyl((dx, 0, 0.58), 0.12, 1.1, M['pants'], body, verts=8)
    cube((dx, -0.06, 0.05), (0.1, 0.17, 0.05), M['dark'], body, bevel=0.03)
cyl((0, 0, 1.3), 0.33, 0.4, M['pants'], body, verts=10, r2=0.32)
cyl((0, 0, 1.84), 0.31, 0.8, M['shirt'], body, verts=10, r2=0.38)
cyl((0, -0.01, 1.78), 0.325, 0.66, M['vest'], body, verts=10, r2=0.37)       # waistcoat
cube((0, -0.36, 1.85), (0.04, 0.02, 0.33), M['shirt'], body)                  # shirt placket in the open vest
for z in (1.6, 1.75, 1.9): uvs((0.06, -0.37, z), 0.022, M['gold'], body)
for s_ in (-1, 1): tube((0.2 * s_, -0.28, 2.2), (0.22 * s_, -0.34, 1.62), 0.03, M['tape'], body)   # measuring tape
cyl((0, 0, 2.3), 0.1, 0.14, M['skin'], body, verts=8)
head = empty((0, 0, 2.62), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.06, 0.12), 0.34, M['hair'], head, sub=2, scale=(1.03, 1, 0.62))
ico((0, -0.05, -0.2), 0.27, M['hair'], head, sub=1, scale=(1.0, 0.9, 0.5))     # short beard
cube((0, -0.33, -0.08), (0.12, 0.02, 0.025), M['hair'], head)                  # moustache
eyes = [ico((dx, -0.31, 0.04), 0.04, M['eye'], head, sub=1) for dx in (-0.12, 0.12)]
lids = [cube((dx, -0.33, 0.085), (0.06, 0.012, 0.04), M['skin'], head) for dx in (-0.12, 0.12)]
brows = [cube((dx, -0.31, 0.16), (0.07, 0.015, 0.018), M['hair'], head) for dx in (-0.12, 0.12)]
mouth = ico((0, -0.31, -0.17), 0.05, M['mouthm'], head, sub=1, scale=(1.4, 0.5, 0.4))
for dx in (-0.33, 0.33): ico((dx, 0, 0), 0.07, M['skin'], head, sub=1)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.39, 0, 2.17), body)
    cyl((0, 0, -0.2), 0.1, 0.4, M['shirt'], pv, verts=8)
    cyl((0, 0, -0.6), 0.085, 0.45, M['skin'], pv, verts=8)
    ico((0, 0, -0.86), 0.105, M['skin'], pv, sub=1)
    arms.append(pv)
NEEDLE = empty((0, 0, -0.95), arms[1])
cyl((0, 0, -0.12), 0.008, 0.3, M['metal'], NEEDLE, verts=6)
tube((0, 0, 0.02), (0.1, -0.05, 0.15), 0.006, M['red'], NEEDLE)

# ------------------------------------------------------------------ viewers, the hook, check badge
def viewer():
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.075, 0.03, M['avatar'], e, verts=20, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.03, 0.018), 0.026, M['white'], e); uvs((0, -0.03, -0.035), 0.04, M['white'], e, scale=(1, 0.4, 0.5))
    e.scale = (0, 0, 0); return e
VW = [viewer() for _ in range(6)]
def viewer2(m):
    e = empty((0, 0, 0))
    cyl((0, 0, 0), 0.075, 0.03, m, e, verts=20, rot=(math.pi / 2, 0, 0), sm=True)
    uvs((0, -0.03, 0.018), 0.026, M['white'], e); uvs((0, -0.03, -0.035), 0.04, M['white'], e, scale=(1, 0.4, 0.5))
    tr = cube((0, 0.01, -0.25), (0.05, 0.004, 0.2), m, e)                  # swipe streak below it
    tr['bs'] = tuple(tr.scale)
    e.scale = (0, 0, 0); return e, tr
VW2 = [viewer2(CM[i % 6]) for i in range(6)]
HOOK = empty((0, 0, 0))                                                  # a giant golden fishing hook
cyl((0, 0, 1.6), 0.012, 3.0, M['ink'], HOOK, verts=6)                    # line
tube((0, 0, 0.1), (0, 0, -0.35), 0.035, M['gold'], HOOK)
torus((0, 0, 0.12), 0.05, 0.015, M['gold'], HOOK, rot=(math.pi / 2, 0, 0))
for k in range(10):
    a0, a1 = math.pi + math.pi * k / 10, math.pi + math.pi * (k + 1) / 10
    tube((0.14 + 0.14 * math.cos(a0), 0, -0.35 + 0.14 * math.sin(a0)), (0.14 + 0.14 * math.cos(a1), 0, -0.35 + 0.14 * math.sin(a1)), 0.035, M['gold'], HOOK)
tube((0.28, 0, -0.35), (0.3, 0, -0.18), 0.03, M['gold'], HOOK)
flatmesh([(0.26, -0.18), (0.33, -0.18), (0.3, -0.08)], 0.04, M['gold'], HOOK)
BADGE = empty((0, 0, 0))
cyl((0, 0, 0), 0.16, 0.04, M['check'], BADGE, verts=24, rot=(math.pi / 2, 0, 0), sm=True)
flatmesh([(-0.08, 0.0), (-0.03, -0.06), (0.08, 0.07), (0.06, 0.09), (-0.03, -0.02), (-0.06, 0.02)], 0.02, M['white'], BADGE).location = (0, -0.03, 0)

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-0.2, -0.3, 3.5), (0, 0, 0), 420, 0.8, (1.0, 0.78, 0.5))                              # the hanging lamp
area((-4, -5, 6), (math.radians(55), 0, math.radians(-38)), 700, 4, (1.0, 0.84, 0.66))      # warm key
area((4.5, -3, 4), (math.radians(70), 0, math.radians(58)), 380, 3, (0.6, 0.7, 1.0))        # cool night fill
area((0, -6, 2.5), (math.radians(90), 0, 0), 200, 6, (1.0, 0.95, 0.9))                       # front fill
area((-1.45, 1.2, 3.6), (math.radians(-90), 0, 0), 120, 1.4, (0.6, 0.7, 1.0))               # moonlight spill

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
for o in SCRAPS + lids + [PH] + [c[0] for c in CLIPS]: o['bs'] = tuple(o.scale)
SCI.scale = (1.1, 1.1, 1.1); SCI['bs'] = (1.1, 1.1, 1.1)

W_SWIPE, W_STOP, W_START = T(2.96), T(5.48), T(7.44)
W_SCI, W_SNIP, W_RUIN = T(8.32), T(9.44), T(10.32)
W_STAY, W_FIX, W_HOOK = T(12.2), T(13.04), T(14.28)

def shot_cam(t):
    if t < S2:   # Kabir, half asleep, at the phone full of edit sparkles
        x = eo(prog(t, -0.3, S2 + 0.3)); return vlerp((0.5, -2.5, 2.2), (0.4, -2.25, 2.2), x), vlerp((0.3, 0.6, 2.2), (0.3, 0.6, 2.25), x), 30
    if t < S3:   # his old first frame: viewers swipe straight past
        x = eio(prog(t, S2, S3 - S2)); return vlerp((P.x, -1.25, P.z), (P.x, -1.05, P.z + 0.02), x), vlerp(P, P + Vector((0, 0, 0.02)), x), 35
    if t < S4:   # he shoves the polished edit away
        x = eio(prog(t, S3, S4 - S3)); return vlerp((0.15, -3.0, 2.35), (0.2, -2.75, 2.4), x), vlerp((0.15, 0.3, 2.3), (0.2, 0.3, 2.35), x), 30
    if t < S5:   # he reshoots the start: camera on the jacket
        x = eio(prog(t, S4, S5 - S4)); return vlerp((-1.0, -3.0, 2.1), (-1.05, -2.8, 2.1), x), vlerp((-1.05, 0.4, 1.85), (-1.05, 0.4, 1.85), x), 26
    if t < S6:   # close: scissors, one snip, the sleeve drops
        x = eio(prog(t, S5, S6 - S5)); return vlerp((-0.95, -1.35, 2.35), (-1.0, -1.2, 2.3), x), vlerp((-1.2, 0.55, 2.05), (-1.2, 0.55, 2.0), x), 32
    if t < S7:   # the new first frame: viewers stay
        x = eio(prog(t, S6, S7 - S6)); return vlerp((P.x, -1.05, P.z), (P.x, -1.2, P.z), x), vlerp(P, P, x), 35
    if t < S8:   # takeaway: a golden hook catches the phone
        x = eio(prog(t, S7, S8 - S7)); return vlerp((P.x + 0.4, -1.1, 1.85), (P.x + 0.3, -1.0, 1.9), x), vlerp(P + Vector((0, 0, 0.15)), P + Vector((0, 0, 0.15)), x), 30
    x = eo(prog(t, S8, LOGO - S8))  # wide: he waves beside the mended jacket
    return vlerp((-0.85, -3.3, 2.45), (-0.85, -3.05, 2.45), x), vlerp((-0.85, 0.6, 2.0), (-0.85, 0.6, 2.05), x), 30

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    on_set = not (S2 <= t < S3 or S5 <= t < S8)
    kab.location.x = -0.35 if on_set else -30.0
    TAB.location.x = 0.0 if on_set else -30.0
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    mouth.scale = (1.4, 0.5, 0.4)
    for b in brows: b.location.z = 0.16
    for l in lids: show(l, 0)
    show(NEEDLE, 1 if t >= S8 else 0)
    if t < S2:               # all-nighter: droopy lids, a yawn, hand on the phone
        for l in lids: show(l, (1, 1, 1))
        yawn = math.sin(math.pi * prog(t, 0.55, 1.0))
        mouth.scale = (1.2, 0.5, 0.4 + 1.3 * yawn)
        head.rotation_euler = (math.radians(-10 * yawn), 0, math.radians(15))
        armR = (math.radians(-60), math.radians(-25), 0); armL = (math.radians(-35), math.radians(10), 0)
    elif S3 <= t < S4:       # he shoves it all away
        sh = spring(t, W_STOP - 0.2, 12, 0.5)
        armR = (math.radians(-75 * sh), math.radians(-70 * sh), 0); armL = (math.radians(-20), 0, 0)
        head.rotation_euler = (0, 0, math.radians(20 * sh)); mouth.scale = (1.8, 0.5, 0.35)
        for b in brows: b.location.z = 0.14
    elif S4 <= t < S5:       # points at the tripod phone and the jacket
        r = spring(t, S4, 10, 0.6)
        armL = (math.radians(-40 * r), math.radians(75 * r), 0); armR = (math.radians(-15), 0, 0)
        head.rotation_euler = (0, 0, math.radians(-35 * r)); mouth.scale = (1.9, 0.5, 0.55)
    elif S5 <= t < S6:
        head.rotation_euler = (0, 0, math.radians(-35))
    elif t >= S8:            # waving, needle in the other hand
        w = spring(t, S8 + 0.05, 10, 0.5)
        armL = (0, math.radians((130 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S8))) * w), 0)
        armR = (math.radians(-55), math.radians(-25), 0); mouth.scale = (1.9, 0.5, 0.6)
        head.rotation_euler = (0, 0, math.radians(-8))
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR

    # ---- phone: edit timeline + dull card until the reshoot, the hook card after
    old = t < S6
    show(DULL, 1 if old else 0); show(HOOKC, 0 if old else 1)
    LOGOD.rotation_euler = (0, 0.6 * t, 0)
    if old:
        PH.location.x = -0.4 + ((t * 0.35) % 0.8)
        f = eio(prog(t, W_STOP - 0.1, 0.5)) if t >= S3 else 0.0
        for k, (o, p0, v) in enumerate(CLIPS):
            d = clamp(f * 1.6 - 0.6 * k / len(CLIPS))
            o.location = p0 + Vector((v.x * d, v.y * d, v.z * d - 3.0 * d * d)); o.rotation_euler = (0, 2.5 * d * (1 if k % 2 else -1), 0)
            show(o, 1 if d < 0.95 else 0)
        show(PH, 1 if f < 0.2 else 0); show(TL, 1)
    else: show(TL, 0)
    FILL.scale = (eo(prog(t, S6 + 0.2, W_FIX - S6 - 0.1)) + 0.001, 1, 1)
    # ---- sparkles: burst out of the edit at t=0, hover, then drop when he quits polishing
    for k, s_ in enumerate(STARS):
        if t < S4 and not (S2 <= t < S3):
            u = eo(prog(t, 0.0, 0.55))
            base = P + Vector((0, -0.1, 0.1)) + SD[k] * (0.15 + 0.85 * u)
            fall = prog(t, W_STOP, 0.9) if t >= S3 else 0.0
            s_.location = base + Vector((0.05 * math.sin(3 * t + k), 0, 0.05 * math.cos(2.5 * t + k) - 2.5 * fall * fall))
            s_.rotation_euler = (0, t * 3 + k, 0); show(s_, back(prog(t, 0.0, 0.25)) * (1 - prog(t, W_STOP + 0.5, 0.3)))
        else: show(s_, 0)

    # ---- viewers: shot 2 they swipe straight up and away; shot 6 they come and stay
    for i, v in enumerate(VW):
        if S2 <= t < S3: show(v, 0)
        elif S6 <= t < S7:
            ta = W_STAY - 0.55 + 0.12 * i
            u = eo(prog(t, ta, 0.35))
            end = Vector((P.x - 0.4 + 0.16 * i, P.y - 0.2, P.z - 0.55 + 0.02 * math.sin(4 * t + i)))
            v.location = vlerp(end + Vector((1.2 if i % 2 else -1.2, -0.2, -0.3)), end, u)
            show(v, 0.85 * back(prog(t, ta, 0.2)) if t >= ta else 0)
        else: show(v, 0)
    for i, (v, tr) in enumerate(VW2):
        u = t - (W_SWIPE - 0.6) - 0.26 * i
        if S2 <= t < S3 and 0 <= u < 0.7:
            x0 = P.x + (-0.22, 0.18, -0.05, 0.25, -0.2, 0.08)[i]
            rise = eio(prog(u, 0.3, 0.3))
            v.location = Vector((x0, P.y - 0.25, P.z - 0.25 + 0.15 * eo(clamp(u / 0.25)) + 1.8 * rise))
            show(v, 1.6 * back(clamp(u / 0.2)) if u > 0.01 else 0); show(tr, 0); v.scale.z *= 1 + 0.8 * rise
        else: show(v, 0)
    # ---- the golden hook drops in and catches the phone; check badge
    if S7 <= t < S8:
        d = spring(t, W_HOOK - 0.45, 11, 0.45)
        HOOK.location = P + Vector((-0.12, -0.15, 1.45 + 1.6 * (1 - d))); HOOK.rotation_euler = (0, math.radians(6 * math.sin(3 * t)), 0); show(HOOK, 1)
        BADGE.location = P + Vector((0.38, -0.12, -0.45)); show(BADGE, 1.2 * back(prog(t, W_HOOK + 0.1, 0.3)))
    else: show(HOOK, 0); show(BADGE, 0)

    # ---- the reshoot: viewfinder + REC, scissors, the snip
    vis = S4 <= t < S6 or t >= S8
    MAN.location.x = M0.x if (vis or t < S2) else -30
    lsl.location.x = SLV0.x if MAN.location.x > -20 else -30
    TRI.location.x = -1.05 if S4 <= t < S6 else -30
    show(TREC, 1 if (t * 2.5) % 1 < 0.6 else 0)
    for k, c in enumerate(VF): show(c, back(prog(t, W_START - 0.15 + 0.04 * k, 0.2)) if S4 <= t < S5 else 0)
    show(RECD, 1 if S4 <= t < S5 and t > W_START and (t * 2.5) % 1 < 0.6 else 0)
    if S5 <= t < S6:
        op = eo(prog(t, W_SCI, 0.35)) * (1 - eio(prog(t, W_SNIP - 0.12, 0.12)))
        cl = eio(prog(t, W_SNIP + 0.15, 0.3))
        ang = math.radians(24) * op + math.radians(20) * cl
        for e, s_ in BL: e.rotation_euler = (0, -s_ * ang, 0)
        come = eo(prog(t, W_SCI - 0.25, 0.4))
        SCI.location = SHOULDER + Vector((0.5 + 0.8 * (1 - come) + 0.12 * cl, -0.25, 0.0 + 0.35 * cl))
        show(SCI, 1)
    else: show(SCI, 0)
    g = t - W_SNIP
    if S5 <= t < S6 and g > 0:
        drop = 2.2 * g * g + 0.3 * g
        SLV.location = SHOULDER + Vector((0.12 * g, -0.05 * g, -min(drop, 1.45)))
        SLV.rotation_euler = (0, -min(1.4, 1.8 * g), 0); show(SLV, 1)
    else:
        SLV.location = SHOULDER if MAN.location.x > -20 else Vector((-30, 0, 0)); SLV.rotation_euler = (0, 0, 0); show(SLV, 1)
    STITCH.location.x = SHOULDER.x if t >= S8 else -30
    for k, s_ in enumerate(SCRAPS):
        if S5 <= t < S6 and 0 <= g < 0.9:
            s_.location = SHOULDER + Vector((0.02, -0.12, 0)) + SV[k] * eo(clamp(g / 0.5)) * 0.8 + Vector((0, 0, -1.5 * g * g))
            s_.rotation_euler = (g * 7 + k, g * 5, k); show(s_, 1 - prog(g, 0.7, 0.2))
        else: show(s_, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
