# "Post what people want to keep" (saves beat likes): procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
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
S1, S2, S3, S4, S5, S6, S7, LOGO = 0.0, T(2.08), T(3.68), T(6.8), T(9.48), T(11.96), T(13.76), 15.4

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
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.03, 0.05, 0.04, 1)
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

# ------------------------------------------------------------------ palette
M = dict(
    floor=mat('floor', (0.2, 0.13, 0.08), 0.7),
    wall=mat('wall', (0.2, 0.32, 0.24), 0.9),
    wood=mat('wood', (0.36, 0.2, 0.09), 0.55),
    top_=mat('top_', (0.82, 0.78, 0.7), 0.35),
    door=mat('door', (0.05, 0.3, 0.32), 0.5),
    glass=mat('glass', (1.0, 0.86, 0.62), 0.3, emit=1.5),
    gold=mat('gold', (1.0, 0.72, 0.2), 0.25, 0.9),
    goldg=mat('goldg', (1.0, 0.58, 0.06), 0.3, emit=1.1),
    tin=mat('tin', (0.6, 0.62, 0.64), 0.3, 1.0),
    blade=mat('blade', (0.85, 0.87, 0.9), 0.15, 1.0, emit=0.25),
    kraft=mat('kraft', (0.62, 0.42, 0.24), 0.8),
    stem=mat('stem', (0.1, 0.42, 0.12), 0.5),
    leaf=mat('leaf', (0.14, 0.5, 0.16), 0.5),
    f1=mat('f1', (1.0, 0.32, 0.36), 0.45, emit=0.05),
    f2=mat('f2', (1.0, 0.62, 0.75), 0.45, emit=0.05),
    f3=mat('f3', (1.0, 0.85, 0.3), 0.45, emit=0.05),
    f4=mat('f4', (0.96, 0.95, 0.92), 0.45, emit=0.05),
    f5=mat('f5', (0.62, 0.42, 0.95), 0.45, emit=0.05),
    vase=mat('vase', (0.55, 0.75, 0.92), 0.3),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.3),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.95, 0.93, 0.88), 0.4, emit=0.35),
    icon=mat('icon', (0.15, 0.15, 0.17), 0.4),
    rec=mat('rec', (1.0, 0.08, 0.05), 0.3, emit=6.0),
    skin=mat('skin', (0.56, 0.33, 0.2), 0.55),
    hair=mat('hair', (0.04, 0.025, 0.02), 0.45),
    shirt=mat('shirt', (0.95, 0.62, 0.18), 0.5),
    apron=mat('apron', (0.2, 0.36, 0.2), 0.6),
    pants=mat('pants', (0.12, 0.1, 0.16), 0.6),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    blush=mat('blush', (0.9, 0.35, 0.3), 0.6),
    lamp=mat('lamp', (1.0, 0.8, 0.5), 0.3, emit=6.0),
    tok1=mat('tok1', (1.0, 0.36, 0.5), 0.4, emit=0.8),
    tok2=mat('tok2', (1.0, 0.82, 0.25), 0.4, emit=0.8),
    tok3=mat('tok3', (0.3, 0.85, 0.8), 0.4, emit=0.8),
    heart=mat('heart', (1.0, 0.25, 0.4), 0.4, emit=1.2),
    grey=mat('grey', (0.42, 0.42, 0.44), 0.6, emit=0.1),
)
FLW = [M['f1'], M['f2'], M['f3'], M['f4'], M['f5']]

# ------------------------------------------------------------------ flower shop set
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 3.0, 6), (30, 0.1, 6), M['wall'])
# shop door, back-left, with a little bell
DX = -3.3
for (x, z, sx, sz) in ((DX - 0.85, 1.6, 0.08, 1.6), (DX + 0.85, 1.6, 0.08, 1.6), (DX, 3.25, 0.93, 0.08)):
    cube((x, 2.88, z), (sx, 0.1, sz), M['wood'])
cube((DX, 2.9, 1.6), (0.77, 0.04, 1.58), M['door'])
cube((DX, 2.85, 2.2), (0.5, 0.02, 0.7), M['glass'])
cyl((DX + 0.55, 2.8, 1.5), 0.05, 0.05, M['gold'], verts=12, rot=(math.pi / 2, 0, 0))
bell = empty((DX + 0.6, 2.7, 3.12))
cyl((0, 0, -0.1), 0.11, 0.18, M['gold'], bell, verts=14, r2=0.04, sm=True)
# shelves of flower buckets on the back wall
random.seed(5)
def bunch(parent, n, r, colors, z0=0.0):
    for k in range(n):
        a_ = random.uniform(0, 6.28); rr = random.uniform(0, r)
        ico((rr * math.cos(a_), rr * math.sin(a_), z0 + random.uniform(-0.05, 0.08)), random.uniform(0.09, 0.13), random.choice(colors), parent, sub=1)
for x in (-1.6, -0.4, 0.8, 2.0, 3.2):
    b = empty((x, 2.55, 0))
    cyl((0, 0, 0.35), 0.28, 0.7, M['tin'], b, verts=14, r2=0.24)
    bunch(b, 9, 0.24, random.sample(FLW, 2), 0.82)
for x in (-1.2, 1.4):
    cube((x, 2.7, 3.4), (1.0, 0.22, 0.04), M['wood'])
    for k in range(3):
        b = empty((x - 0.6 + k * 0.6, 2.7, 3.44))
        cyl((0, 0, 0.14), 0.13, 0.28, M['vase'] if k % 2 else M['tin'], b, verts=12)
        bunch(b, 4, 0.1, random.sample(FLW, 2), 0.34)
COUNTER_Z = 1.44
cube((0, 0, COUNTER_Z / 2), (3.0, 0.45, COUNTER_Z / 2), M['wood'], bevel=0.04)
cube((0, 0, COUNTER_Z + 0.03), (3.1, 0.5, 0.03), M['top_'])
# a wrapped bouquet lying at the right of the counter
def bouquet(parent, colors, s=1.0):
    b = empty((0, 0, 0), parent); b.scale = (s, s, s)
    cyl((0, 0, -0.2), 0.22, 0.5, M['kraft'], b, verts=10, r2=0.05, rot=(math.pi, 0, 0))
    random.seed(len(colors) * 7 + int(s * 10))
    for k in range(7):
        a_ = 2 * math.pi * k / 7; rr = 0.12 if k else 0.0
        ico((rr * math.cos(a_), rr * 0.6 * math.sin(a_), 0.12 + 0.04 * (k % 2)), 0.1, colors[k % len(colors)], b, sub=1)
    for dx in (-0.2, 0.2): ico((dx, 0, 0.05), 0.08, M['leaf'], b, sub=1, scale=(1.4, 0.4, 0.6))
    return b
bq = empty((1.7, -0.05, COUNTER_Z + 0.2)); bq.rotation_euler = (0, math.radians(70), math.radians(10)); bouquet(bq, [M['f1'], M['f2'], M['f4']])
# pendant lamps
for x in (-2.2, 0.2, 2.6):
    cyl((x, -0.2, 6.6), 0.01, 2.4, M['dark'], verts=6)
    cyl((x, -0.2, 5.25), 0.35, 0.3, M['wood'], verts=16, r2=0.12)
    uvs((x, -0.2, 5.08), 0.13, M['lamp'])

# ------------------------------------------------------------------ Nadia
def head_parts(parent):
    ico((0, 0, 0), 0.33, M['skin'], parent, sub=2)
    ico((0, 0.06, 0.06), 0.36, M['hair'], parent, sub=2, scale=(1.05, 1, 0.9))             # bob
    for dx in (-0.27, 0.27): ico((dx, 0.0, -0.12), 0.14, M['hair'], parent, sub=1, scale=(0.7, 1, 1.3))
    cube((0, -0.2, 0.25), (0.26, 0.1, 0.06), M['hair'], parent, rot=(math.radians(25), 0, 0))  # fringe
    cyl((0.24, -0.15, 0.22), 0.06, 0.03, M['f3'], parent, verts=8, rot=(0, math.radians(70), 0))   # flower clip
    eyes = [ico((dx, -0.31, 0.0), 0.042, M['eye'], parent, sub=1) for dx in (-0.11, 0.11)]
    for dx in (-0.19, 0.19): ico((dx, -0.27, -0.1), 0.05, M['blush'], parent, sub=1, scale=(1, 0.4, 0.6))
    mouth = ico((0, -0.31, -0.15), 0.05, M['eye'], parent, sub=1, scale=(1.5, 0.5, 0.35))
    return eyes, mouth
nadia = empty((-0.2, 0.95, 0))
body = empty((0, 0, 0), nadia)
for dx in (-0.14, 0.14): cyl((dx, 0, 0.58), 0.11, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.32, 0.4, M['pants'], body, verts=10, r2=0.3)
cyl((0, 0, 1.82), 0.3, 0.78, M['shirt'], body, verts=10, r2=0.36)
cube((0, -0.29, 1.55), (0.27, 0.03, 0.42), M['apron'], body)
cube((0, -0.335, 1.62), (0.12, 0.012, 0.08), M['kraft'], body)                                 # apron pocket
cyl((0, 0, 2.3), 0.09, 0.2, M['skin'], body, verts=8)
head = empty((0, 0, 2.72), body)
eyes, mouth = head_parts(head)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.36, 0, 2.15), body)
    cyl((0, 0, -0.4), 0.085, 0.8, M['shirt'], pv, verts=8)
    ico((0, 0, -0.85), 0.1, M['skin'], pv, sub=1)
    arms.append(pv)
# phone in her right hand (shots 1-2)
hp = empty((0, -0.05, -0.95), arms[1])
cube((0, 0, 0), (0.17, 0.02, 0.33), M['phone'], hp, bevel=0.03)
cube((0, -0.021, 0), (0.15, 0.002, 0.31), M['screen'], hp)
hp_b = bouquet(hp, [M['f1'], M['f2'], M['f3']], 0.28); hp_b.location = (0, -0.05, -0.02)
# the tulip, the stem tip, scissors, vase (shot 4 on)
tulip = empty((0, 0, 0))
cyl((0, 0, -0.18), 0.018, 0.48, M['stem'], tulip, verts=8)
ico((0, 0, 0.1), 0.085, M['f1'], tulip, sub=2, scale=(1, 1, 1.35))
for dx in (-0.04, 0.04): ico((dx * 0.6, -0.03, 0.17), 0.04, M['f1'], tulip, sub=1, scale=(1, 0.6, 1.6))
ico((0.06, 0, -0.18), 0.06, M['leaf'], tulip, sub=1, scale=(0.5, 0.35, 2.0)).rotation_euler = (0, math.radians(-20), 0)
tip = cyl((0, 0, 0), 0.018, 0.09, M['stem'], None, verts=8)
sciss = empty((0, 0, 0)); SCS = 2.3
for sgn in (-1, 1):
    bl = empty((0, 0, 0), sciss)
    cube((-0.12, 0, 0), (0.12, 0.012, 0.016), M['blade'], bl)
    torus((0.07, 0, 0.0), 0.05, 0.014, M['f1'], bl, rot=(math.pi / 2, 0, 0))
    bl['sgn'] = sgn
blades = [c for c in sciss.children]
VASE = Vector((-0.05, -0.05, COUNTER_Z + 0.06))
vase = empty(VASE)
cyl((0, 0, 0.21), 0.14, 0.42, M['vase'], vase, verts=16, r2=0.1, sm=True)
torus((0, 0, 0.42), 0.1, 0.02, M['vase'], vase)
# phone on a tripod, recording (shot 4)
tri = empty((0.78, -1.5, 0))
for k in range(3):
    a_ = 2 * math.pi * k / 3
    l = cyl((0.25 * math.cos(a_), 0.25 * math.sin(a_), 0.85), 0.02, 1.75, M['dark'], tri, verts=6)
    l.rotation_euler = (math.radians(-8) * math.sin(a_), math.radians(8) * math.cos(a_), 0)
tph = empty((0, 0, 1.95), tri); tph.scale = (0.8, 0.8, 0.8)
cube((0, 0, 0), (0.17, 0.02, 0.33), M['phone'], tph, bevel=0.03)
recdot = uvs((0.08, 0.03, 0.25), 0.035, M['rec'], tph)
tph.rotation_euler = (0, 0, math.radians(195))

# ------------------------------------------------------------------ phones (her posts)
def make_phone(loc):
    e = empty(loc)
    cube((0, 0, 0), (0.62, 0.07, 1.22), M['phone'], e, bevel=0.08)
    cube((0, -0.072, 0), (0.56, 0.004, 1.15), M['screen'], e)
    return e
def heart_shape(parent, m, loc=(0, 0, 0), s=1.0):
    h = empty(loc, parent)
    uvs((-0.06, 0, 0.04), 0.07, m, h); uvs((0.06, 0, 0.04), 0.07, m, h)
    cyl((0, 0, -0.05), 0.1, 0.12, m, h, verts=4, r2=0.0).rotation_euler = (math.pi, 0, math.pi / 4)
    h.scale = (s, s, s); return h
BMV = [(-0.1, 0.16), (0.1, 0.16), (0.1, -0.16), (0.0, -0.07), (-0.1, -0.16)]
def bookmark(parent, m, loc=(0, 0, 0), s=1.0):
    b = empty(loc, parent); flatmesh(BMV, 0.03, m, b); b.scale = (s, s, s); return b
def mini_vase(parent):
    v = empty((0, -0.12, -0.1), parent)
    cyl((0, 0, -0.25), 0.2, 0.55, M['vase'], v, verts=14, r2=0.14, sm=True)
    cyl((0, 0, 0.25), 0.02, 0.5, M['stem'], v, verts=6)
    ico((0, 0, 0.55), 0.12, M['f1'], v, sub=2, scale=(1, 1, 1.35))
    return v
PH = []
for i, x in enumerate((-1.45, 0.0, 1.45)):
    p = make_phone(Vector((x, -2.3, 2.6)))
    b = bouquet(p, [[M['f1'], M['f2']], [M['f3'], M['f4']], [M['f5'], M['f2']]][i], 1.25); b.location = (0, -0.25, -0.05)
    hi = heart_shape(p, M['icon'], (0.4, -0.09, -0.62), 0.9)
    PH.append(dict(e=p, hi=hi, hp=heart_shape(None, M['heart'], (0, 0, 0), 0)))
# big phone for "saved" (shot 5) and the takeaway pair (shot 6)
PB = make_phone(Vector((-1.25, -2.3, 2.7))); mini_vase(PB)
bm_out = bookmark(PB, M['icon'], (0.4, -0.1, -0.85), 0.9); bm_gold = bookmark(PB, M['goldg'], (0.4, -0.12, -0.85), 0.0)
PL = make_phone(Vector((-0.8, -2.3, 2.6))); b = bouquet(PL, [M['f1'], M['f2']], 1.25); b.location = (0, -0.25, -0.05)
PL_h = heart_shape(PL, M['heart'], (0.4, -0.1, -0.62), 0.9)
PF = make_phone(Vector((0.8, -2.3, 2.6))); mini_vase(PF)
PF_bm = bookmark(PF, M['goldg'], (0.4, -0.12, -0.85), 0.9)
BIGBM = bookmark(None, M['goldg'], (0, 0, 0), 0.0)
for p in (PB, PL, PF): p.scale = (0, 0, 0)

# ------------------------------------------------------------------ hearts (shots 1-2) and viewers
random.seed(36)
PHONE1 = Vector((0.73, 0.18, 2.45))
HEARTS = []
for k in range(16):
    HEARTS.append(dict(p=heart_shape(None, M['heart'], (0, 0, 0), 0), g=heart_shape(None, M['grey'], (0, 0, 0), 0),
                       t0=0.1 + k * 0.05, d=Vector((random.uniform(-1.9, 1.3), random.uniform(-0.9, 0.3), random.uniform(0.2, 1.4))),
                       ph=random.uniform(0, 6.28), s=random.uniform(1.0, 1.5)))
    if HEARTS[-1]['d'].x < 0.1: HEARTS[-1]['d'].z += 0.75; HEARTS[-1]['d'].x -= 0.4
tokens = []
for k in range(14):
    e = empty((0, 0, 0)); m = (M['tok1'], M['tok2'], M['tok3'])[k % 3]
    uvs((0, 0, 0.13), 0.1, m, e); uvs((0, 0, -0.06), 0.16, m, e, scale=(1, 0.6, 0.75))
    e.scale = (0, 0, 0)
    bmk = bookmark(None, M['goldg'], (0, 0, 0), 0)
    ang = 2 * math.pi * k / 14
    tokens.append(dict(e=e, b=bmk, ang=ang, ph=random.uniform(0, 6.28), t5=S5 + 0.05 + k * 0.045,
                       x7=random.uniform(-2.4, 2.4), z7=random.uniform(4.3, 5.6), t7=S7 + 0.1 + k * 0.08))

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -7, 7), (math.radians(55), 0, math.radians(-30)), 1500, 5, (1.0, 0.9, 0.78))
area((5, -4, 4), (math.radians(70), 0, math.radians(55)), 450, 3, (0.75, 0.88, 1.0))
area((0, 2.0, 7), (math.radians(-35), 0, 0), 450, 6, (1.0, 0.8, 0.6))
for x in (-2.2, 0.2, 2.6):
    bpy.ops.object.light_add(type='POINT', location=(x, -0.2, 4.9)); bpy.context.object.data.energy = 150; bpy.context.object.data.color = (1, 0.78, 0.5)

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

W_SNIP, W_TULIP, W_SAVED, W_AND, W_BACK, W_KEEP = T(7.32), T(8.133), T(9.84), T(10.68), T(11.24), T(13.04)
STEM_HOLD = 0.3     # tulip origin sits this far above her left hand

def shot_cam(t):
    if t < S2:   # Nadia holds up her post, hearts burst out
        x = eo(prog(t, -0.2, S2 + 0.2)); return vlerp((0.45, -5.3, 2.8), (0.3, -4.5, 2.72), x), vlerp((-0.02, 0.6, 2.55), (-0.02, 0.6, 2.55), x), 40
    if t < S3:   # wide: hearts fall, the door stays shut
        x = eio(prog(t, S2, S3 - S2)); return vlerp((2.4, -7.6, 2.6), (2.0, -7.1, 2.55), x), vlerp((-1.2, 1.0, 2.2), (-1.3, 1.0, 2.2), x), 30
    if t < S4:   # track along her posts: bouquet, bouquet, bouquet
        x = eio(prog(t, S3, S4 - S3)); return vlerp((-1.5, -7.0, 2.75), (1.2, -7.0, 2.75), x), vlerp((-0.8, -2.3, 2.6), (0.7, -2.3, 2.6), x), 30
    if t < S5:   # mid shot: snip the stem on camera, into the vase
        x = eo(prog(t, S4, S5 - S4)); return vlerp((0.9, -4.3, 2.45), (0.6, -3.7, 2.4), x), vlerp((-0.4, 0.3, 2.05), (-0.35, 0.3, 2.05), x), 40
    if t < S6:   # the saved post: viewers drop bookmarks in, leave, come back
        x = eio(prog(t, S5, S6 - S5)); return vlerp((0.4, -8.6, 2.85), (0.2, -7.9, 2.8), x), vlerp((-0.6, -1.0, 2.6), (-0.6, -1.0, 2.6), x), 30
    if t < S7:   # takeaway: heart post vs saved post
        x = eio(prog(t, S6, S7 - S6)); return vlerp((0, -7.4, 2.7), (0, -6.8, 2.7), x), vlerp((0, -2.3, 2.5), (0, -2.3, 2.5), x), 28
    x = eo(prog(t, S7, LOGO - S7))  # wide shop, Nadia waves
    return vlerp((1.2, -7.6, 2.6), (0.6, -6.6, 2.6), x), vlerp((-0.1, 0.5, 2.7), (-0.15, 0.5, 2.7), x), 30

def hand_world(i): return arms[i].matrix_world @ Vector((0, 0, -0.9))

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    # ---- Nadia
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); mouth.scale = (1.5, 0.5, 0.35); body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    hp.rotation_euler = (0, 0, 0); show(hp, 0)
    if t < S2:               # phone up high, proud
        s = spring(t, -0.25, 12, 0.5)
        armR = (math.radians(-100 * s), 0, math.radians(38 * s)); armL = (math.radians(-20 * s), math.radians(10), 0)
        show(hp, 1)
        mouth.scale = (1.8, 0.5, 0.6); head.rotation_euler = (math.radians(-6), 0, math.radians(-10))
        body.location.z += 0.05 * abs(math.sin(2 * math.pi * 1.2 * t))
    elif t < S3:             # the phone drops, she waits, looks at the door, sighs
        d = eio(prog(t, S2, 0.35))
        armR = (math.radians(-100 * (1 - d) - 35 * d), 0, math.radians(38 * (1 - d) + 10 * d)); armL = (math.radians(-20), math.radians(10), 0)
        show(hp, 1)
        look_door = eio(prog(t, S2 + 0.1, 0.4)); sigh = eio(prog(t, T(2.92), 0.5))
        head.rotation_euler = (math.radians(14 * sigh), 0, math.radians(35 * look_door * (1 - 0.6 * sigh)))
        body.location.z -= 0.06 * sigh; mouth.scale = (0.9, 0.5, 0.3)
    elif S4 <= t < S5:       # tulip in the left hand, scissors in the right, snip, into the vase
        r = spring(t, S4 - 0.2, 10, 0.6); place = eio(prog(t, W_SNIP + 0.35, 0.45))
        armL = (math.radians(-68 * r + 10 * place), math.radians(-8 * r + 30 * place), 0)
        armR = (math.radians(-60 * r), math.radians(28 * r), 0)
        head.rotation_euler = (math.radians(10 - 14 * eio(prog(t, W_TULIP + 0.2, 0.4))), 0, math.radians(-8))
        mouth.scale = (1.6, 0.5, 0.5) if t > W_TULIP else (1.2, 0.5, 0.35)
    elif S5 <= t < S6:       # watching it get saved, happy
        armL = (math.radians(-30), math.radians(25), 0); armR = (math.radians(-30), math.radians(-25), 0)
        mouth.scale = (1.8, 0.5, 0.6); body.location.z += 0.05 * abs(math.sin(2 * math.pi * 1.3 * t))
    elif t >= S7:            # waving
        w = spring(t, S7 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(140 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S7)) * w)), 0)
        armL = (math.radians(-55), 0, 0); mouth.scale = (1.8, 0.5, 0.6)
    else:
        armL = (0, math.radians(8), 0); armR = (0, math.radians(-8), 0); mouth.scale = (1.6, 0.5, 0.45)
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR
    bpy.context.view_layer.update()
    if t < S3:               # keep the hand phone upright, screen to camera
        from mathutils import Euler
        want = Euler((0, 0, math.radians(-12 if t < S2 else 0))).to_quaternion() if t < S2 else Euler((math.radians(40), 0, 0)).to_quaternion()
        hp.rotation_euler = (arms[1].matrix_world.to_quaternion().inverted() @ want).to_euler()
        bpy.context.view_layer.update()

    # ---- hearts: burst out of her phone (shot 1), turn grey and fall (shot 2)
    for k, h in enumerate(HEARTS):
        u = t - h['t0']; dest = PHONE1 + h['d']
        if t < S2 and u > 0:
            x = eo(clamp(u / 0.7)); p = PHONE1.lerp(dest, x) + Vector((0, 0, 0.08 * math.sin(3 * u + h['ph'])))
            h['p'].location = p; show(h['p'], h['s'] * back(clamp(u / 0.3))); h['p'].rotation_euler = (0, 0, 0.3 * math.sin(2 * u + h['ph']))
        else: show(h['p'], 0)
        if S2 <= t < S3:
            v = max(0.0, t - S2 - 0.05 * k)
            h['g'].location = dest + Vector((0.1 * math.sin(4 * v + h['ph']), 0, -1.3 * v * v - 0.1 * v))
            show(h['g'], h['s'] * (1 - eio(clamp((v - 0.6) / 0.6)))); h['g'].rotation_euler = (0, 1.2 * v, 0)
        else: show(h['g'], 0)

    # ---- her daily posts (shot 3): each pops in, gets a heart, nothing more
    for i, P in enumerate(PH):
        if S3 <= t < S4:
            t0 = S3 + 0.05 + 0.55 * i; s = back(prog(t, t0, 0.3)); show(P['e'], s)
            u = t - (t0 + 0.45)
            if u > 0:
                P['hp'].location = P['e'].location + Vector((0.4, -0.3, -0.4 + 0.9 * eo(clamp(u / 0.8))))
                show(P['hp'], 0.9 * back(clamp(u / 0.2)) * (1 - clamp((u - 0.6) / 0.4)))
            else: show(P['hp'], 0)
            for c in P['hi'].children: c.data.materials[0] = M['heart'] if 0 < u < 1.0 else M['icon']
        else: show(P['e'], 0); show(P['hp'], 0)

    # ---- shot 4: tulip, scissors, stem tip, tripod phone
    show(vase, 1 if t >= S4 else 0); show(tri, 1 if S4 <= t < S5 else 0)
    recdot.hide_render = (int(t * 2.5) % 2 == 1)
    if t >= S4:
        hand = hand_world(0)
        held = hand + Vector((0, -0.04, STEM_HOLD))
        inv = VASE + Vector((0, 0, 0.42 + 0.2))
        x = eio(prog(t, W_SNIP + 0.35, 0.45))
        if t < S5:
            tulip.location = held.lerp(inv, x) if x < 1 else inv
            tulip.rotation_euler = (0, math.radians(8 * (1 - x)), 0)
        else:
            tulip.location = inv; tulip.rotation_euler = (0, 0, 0)
        show(tulip, 1)
        # scissors close on the stem at W_SNIP
        stem_bot = held + Vector((0, 0, -0.42))
        if t < S5 and t < W_SNIP + 0.6:
            app = eo(prog(t, S4 + 0.05, 0.35))
            sciss.location = (stem_bot + Vector((0.9, -0.25, -0.05))).lerp(stem_bot + Vector((0.38, -0.1, 0.02)), app)
            close = 1 - eio(prog(t, W_SNIP - 0.15, 0.15)) + eio(prog(t, W_SNIP + 0.05, 0.15))
            sciss.rotation_euler = (0, math.radians(10), 0)
            for bl in blades: bl.rotation_euler = (0, math.radians(bl['sgn'] * 24 * clamp(close)), 0)
            show(sciss, SCS * (1 - eio(prog(t, W_SNIP + 0.35, 0.25))))
        else: show(sciss, 0)
        if S4 <= t < S5 and t >= W_SNIP:
            u = t - W_SNIP; z = max(COUNTER_Z + 0.08, stem_bot.z - 0.05 - 4.9 * u * u)
            tip.location = Vector((stem_bot.x + 0.05 * u, stem_bot.y - 0.1, z)); show(tip, 1)
            tip.rotation_euler = (0, math.radians(min(90, 300 * u)), 0)
        else: show(tip, 0)
    else:
        show(tulip, 0); show(sciss, 0); show(tip, 0)

    # ---- shot 5: the saved post
    if S5 <= t < S6:
        show(PB, back(prog(t, S5 - 0.05, 0.35)))
        icon_on = t >= W_SAVED - 0.05
        show(bm_out, 0 if icon_on else 0.9); show(bm_gold, 0.9 * (1 + 0.25 * math.exp(-6 * max(0, t - W_SAVED))) if icon_on else 0)
        ctr = PB.location + Vector((0, -0.35, 0)); tgt_icon = PB.matrix_world @ Vector((0.4, -0.15, -0.85))
        for tk in tokens:
            u = t - tk['t5']
            if u < 0: show(tk['e'], 0); show(tk['b'], 0); continue
            out = eio(prog(t, W_AND - 0.1, 0.3)); ret = eo(prog(t, W_AND + 0.2, 0.35))
            rr = 1.55 + 4.5 * out * (1 - ret)
            a_ = tk['ang'] + 0.2 * u
            p = ctr + Vector((rr * math.cos(a_), -0.2, 1.05 * rr * math.sin(a_) * 0.85))
            if ret > 0.0: p.z += 0.25 * math.sin(math.pi * ret)
            tk['e'].location = p; tk['e'].rotation_euler = (math.radians(90), 0, 0)
            show(tk['e'], 0.95 * back(clamp(u / 0.3)))
            v = u - 0.25                                                       # its bookmark flies into the post
            if 0 < v < 0.55:
                f = eio(clamp(v / 0.55)); bp = p.lerp(tgt_icon, f) + Vector((0, 0, 0.6 * math.sin(math.pi * f)))
                tk['b'].location = bp; tk['b'].rotation_euler = (0, 0, 0); show(tk['b'], 1.4 * (1 - 0.7 * f))
            else: show(tk['b'], 0)
    else:
        show(PB, 0)
        for tk in tokens:
            if not (t >= S7 and t >= tk['t7']): show(tk['e'], 0); show(tk['b'], 0)

    # ---- shot 6: heart post vs kept post
    if S6 <= t < S7:
        a_ = back(prog(t, S6 - 0.05, 0.35)); b_ = back(prog(t, S6 + 0.15, 0.35))
        show(PL, a_); show(PF, b_)
        fall = eio(prog(t, W_KEEP - 0.1, 0.45))
        PL.rotation_euler = (math.radians(75 * fall), 0, 0); PL.location = Vector((-0.8, -2.3 + 0.9 * fall, 2.6 - 1.1 * fall))
        hb = clamp(1 - (t - S6 - 0.6) / 0.5); show(PL_h, 0.9 * hb)
        drop = eo(prog(t, S6 + 0.35, 0.5))
        BIGBM.location = PF.location + Vector((0, -0.4, 2.2 - 1.6 * drop + 0.04 * math.sin(3 * t))); show(BIGBM, 2.4 * back(prog(t, S6 + 0.3, 0.3)))
        PF.rotation_euler = (0, 0, math.radians(-6 * eio(prog(t, W_KEEP - 0.1, 0.4))))
        PF_bm.scale = (0.9 * (1 + 0.15 * math.sin(6 * t)),) * 3
    else:
        show(PL, 0); show(PF, 0); show(BIGBM, 0)

    # ---- shot 7: viewers float above the shop, each with a bookmark
    if t >= S7:
        for tk in tokens:
            if t >= tk['t7']:
                u = t - tk['t7']; s = 0.7 * back(clamp(u / 0.35))
                p = Vector((tk['x7'], -0.9, tk['z7'] + 0.2 * math.sin(2 * math.pi * 0.6 * u + tk['ph'])))
                tk['e'].location = p; tk['e'].rotation_euler = (0, 0, 0); show(tk['e'], s)
                tk['b'].location = p + Vector((0.22 * s / 0.7, -0.1, 0.12)); tk['b'].rotation_euler = (0, 0, 0); show(tk['b'], 0.55 * s)
            else: show(tk['e'], 0); show(tk['b'], 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
