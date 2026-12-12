# "Start on a face, not a logo": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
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
S1, S2, S3, S4, S5, S6, S7, LOGO = 0.0, T(2.72), T(4.48), T(6.32), T(9.52), T(11.6), T(14.08), 15.3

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
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.06, 0.03, 0.02, 1)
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

# ------------------------------------------------------------------ palette
M = dict(
    floor=mat('floor', (0.16, 0.09, 0.05), 0.7),
    wall=mat('wall', (0.42, 0.13, 0.06), 0.9),
    wood=mat('wood', (0.32, 0.16, 0.07), 0.55),
    marble=mat('marble', (0.86, 0.83, 0.78), 0.25),
    steel=mat('steel', (0.75, 0.75, 0.78), 0.2, 1.0),
    dark=mat('dark', (0.02, 0.02, 0.025), 0.3),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.08, 0.08, 0.09), 0.4, emit=0.05),
    badge=mat('badge', (0.36, 0.2, 0.1), 0.5, emit=0.08),
    cream=mat('cream', (0.95, 0.88, 0.74), 0.4, emit=0.15),
    skin=mat('skin', (0.62, 0.38, 0.24), 0.55),
    hair=mat('hair', (0.05, 0.025, 0.02), 0.45),
    top=mat('top', (0.05, 0.45, 0.42), 0.5),
    apron=mat('apron', (0.93, 0.86, 0.72), 0.6),
    pants=mat('pants', (0.06, 0.06, 0.08), 0.6),
    shoe=mat('shoe', (0.95, 0.95, 0.95), 0.4),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    blush=mat('blush', (0.9, 0.35, 0.3), 0.6),
    cupw=mat('cupw', (0.97, 0.96, 0.94), 0.3),
    coffee=mat('coffee', (0.22, 0.1, 0.04), 0.15),
    milk=mat('milk', (0.98, 0.95, 0.9), 0.3, emit=0.1),
    lamp=mat('lamp', (1.0, 0.75, 0.4), 0.3, emit=6.0),
    tok1=mat('tok1', (1.0, 0.36, 0.5), 0.4, emit=0.8),
    tok2=mat('tok2', (1.0, 0.82, 0.25), 0.4, emit=0.8),
    grey=mat('grey', (0.4, 0.4, 0.42), 0.6, emit=0.2),
    heart=mat('heart', (1.0, 0.25, 0.35), 0.4, emit=1.0),
)

# ------------------------------------------------------------------ cafe set
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 3.0, 6), (30, 0.1, 6), M['wall'])
for x in (-2.6, 0.0, 2.6):                                          # wall shelves with cups
    cube((x, 2.75, 3.35), (1.0, 0.22, 0.04), M['wood'])
    for k in range(4):
        cyl((x - 0.6 + k * 0.4, 2.75, 3.53), 0.11, 0.3, M['cupw'], verts=12, sm=True)
COUNTER_Z = 1.44
cube((0, 0, COUNTER_Z / 2), (3.4, 0.45, COUNTER_Z / 2), M['wood'], bevel=0.04)
cube((0, 0, COUNTER_Z + 0.03), (3.5, 0.5, 0.03), M['marble'])
# espresso machine on the counter, right
cube((1.9, 0.15, COUNTER_Z + 0.55), (0.7, 0.35, 0.55), M['steel'], bevel=0.06)
cube((1.9, -0.25, COUNTER_Z + 0.2), (0.6, 0.12, 0.05), M['dark'])
for dx in (-0.3, 0.3): cyl((1.9 + dx, -0.25, COUNTER_Z + 0.62), 0.09, 0.2, M['dark'], verts=12)
# pendant lamps
for x in (-2.2, 0.2, 2.6):
    cyl((x, -0.2, 6.6), 0.01, 2.4, M['dark'], verts=6)
    cyl((x, -0.2, 5.25), 0.35, 0.3, M['dark'], verts=16, r2=0.12)
    uvs((x, -0.2, 5.08), 0.13, M['lamp'])

# ------------------------------------------------------------------ people
def head_parts(parent, m_top=None):
    ico((0, 0, 0), 0.33, M['skin'], parent, sub=2)
    ico((0, 0.05, 0.1), 0.345, M['hair'], parent, sub=2, scale=(1, 1, 0.8))
    ico((0, 0.12, 0.42), 0.17, M['hair'], parent, sub=1)                 # bun
    eyes = [ico((dx, -0.31, 0.0), 0.042, M['eye'], parent, sub=1) for dx in (-0.11, 0.11)]
    for dx in (-0.19, 0.19): ico((dx, -0.27, -0.1), 0.05, M['blush'], parent, sub=1, scale=(1, 0.4, 0.6))
    mouth = ico((0, -0.31, -0.15), 0.05, M['eye'], parent, sub=1, scale=(1.5, 0.5, 0.35))
    return eyes, mouth

leela = empty((-0.2, 0.95, 0))
body = empty((0, 0, 0), leela)
for dx in (-0.14, 0.14):
    cyl((dx, 0, 0.58), 0.11, 1.1, M['pants'], body, verts=8)
cyl((0, 0, 1.3), 0.32, 0.4, M['pants'], body, verts=10, r2=0.3)
cyl((0, 0, 1.82), 0.3, 0.78, M['top'], body, verts=10, r2=0.36)
cube((0, -0.29, 1.55), (0.27, 0.03, 0.42), M['apron'], body)
cyl((0, 0, 2.3), 0.09, 0.2, M['skin'], body, verts=8)
head = empty((0, 0, 2.72), body)
eyes, mouth = head_parts(head)
arms = []
for side in (-1, 1):
    pv = empty((side * 0.36, 0, 2.15), body)
    cyl((0, 0, -0.4), 0.085, 0.8, M['top'], pv, verts=8)
    ico((0, 0, -0.85), 0.1, M['skin'], pv, sub=1)
    arms.append(pv)
# milk pitcher in the right hand (child of the right arm, at the hand)
pitcher = empty((0, -0.05, -0.92), arms[1])
cyl((0, 0, 0), 0.12, 0.3, M['steel'], pitcher, verts=16, r2=0.1, sm=True)
cyl((0, -0.13, 0.12), 0.05, 0.12, M['steel'], pitcher, verts=8, r2=0.0, rot=(math.radians(-60), 0, 0))
# cup + latte on the counter
CUP = Vector((0.22, 0.1, COUNTER_Z + 0.06))
cup = empty(CUP)
cyl((0, 0, 0.15), 0.2, 0.3, M['cupw'], cup, verts=24, r2=0.16, sm=True).rotation_euler = (math.pi, 0, 0)
cyl((0, 0, 0.305), 0.17, 0.008, M['coffee'], cup, verts=24, sm=True)
torus((0.24, 0, 0.17), 0.07, 0.022, M['cupw'], cup, rot=(math.pi / 2, 0, 0))
cyl((0, 0, -0.02), 0.3, 0.03, M['cupw'], cup, verts=24, sm=True)                  # saucer
latte = empty((0, 0, 0.312), cup)                                                  # heart in the foam
uvs((-0.045, 0.02, 0), 0.06, M['milk'], latte, scale=(1, 1, 0.12)); uvs((0.045, 0.02, 0), 0.06, M['milk'], latte, scale=(1, 1, 0.12))
cyl((0, -0.04, 0), 0.085, 0.01, M['milk'], latte, verts=3, rot=(0, 0, math.radians(-90)))
latte.scale = (0, 0, 0)
stream = cyl((0, 0, 0), 0.018, 1.0, M['milk'], None, verts=8, sm=True); stream.scale = (0, 0, 0)

# ------------------------------------------------------------------ phones (her reels)
def make_phone(loc, scale=1.0):
    e = empty(loc)
    cube((0, 0, 0), (0.62, 0.07, 1.22), M['phone'], e, bevel=0.08)
    cube((0, -0.072, 0), (0.56, 0.004, 1.15), M['screen'], e)
    return e
def make_logo_card(parent):
    c = empty((0, -0.09, 0), parent)
    cyl((0, 0, 0), 0.42, 0.04, M['badge'], c, verts=32, rot=(math.pi / 2, 0, 0), sm=True)
    torus((0, -0.03, 0), 0.36, 0.015, M['cream'], c, rot=(math.pi / 2, 0, 0))
    cyl((0, -0.04, -0.03), 0.13, 0.22, M['cream'], c, verts=16, r2=0.1, rot=(math.pi, 0, 0), sm=True).rotation_euler = (math.pi, 0, 0)
    torus((0.15, -0.04, 0.0), 0.05, 0.016, M['cream'], c, rot=(math.pi / 2, 0, 0))
    for dx in (-0.05, 0.05): cyl((dx, -0.04, 0.17), 0.012, 0.1, M['cream'], c, verts=6)   # steam
    return c
PH = [make_phone(Vector((x, -2.3, 2.6))) for x in (-1.45, 0.0, 1.45)]
CARDS = [[make_logo_card(p) for _ in range(2)] for p in PH]
# a portrait phone (her face) for the takeaway, plus a logo phone
PF = make_phone(Vector((0.8, -2.3, 2.6)))
face = empty((0, -0.25, 0.05), PF)
cyl((0, 0.05, -0.75), 0.4, 0.5, M['top'], face, verts=10, r2=0.3)
fhead = empty((0, 0, 0.0), face); feyes, fmouth = head_parts(fhead)
face.scale = (1.15, 1.15, 1.15)
PL = make_phone(Vector((-0.8, -2.3, 2.6))); LC = make_logo_card(PL)
for p in (PF, PL): p.scale = (0, 0, 0)

# phone frame we look through in shot 4 (a giant bezel around the camera view)
FR = empty((0, 0, 0))
for (x, z, sx, sz) in ((-0.3, 0, 0.035, 0.56), (0.3, 0, 0.035, 0.56), (0, 0.535, 0.335, 0.035), (0, -0.535, 0.335, 0.035)):
    cube((x, 0, z), (sx, 0.01, sz), M['phone'], FR, bevel=0.012)
cube((0, 0, 0.49), (0.06, 0.012, 0.014), M['phone'], FR)              # notch
FR.scale = (0, 0, 0)

# ------------------------------------------------------------------ viewers (person tokens)
random.seed(11)
tokens = []
for k in range(18):
    e = empty((0, 0, 0)); m = M['tok1'] if k % 2 else M['tok2']
    uvs((0, 0, 0.13), 0.1, m, e); uvs((0, 0, -0.06), 0.16, m, e, scale=(1, 0.6, 0.75))
    g = empty((0, 0, 0)); uvs((0, 0, 0.13), 0.1, M['grey'], g); uvs((0, 0, -0.06), 0.16, M['grey'], g, scale=(1, 0.6, 0.75))
    e.scale = g.scale = (0, 0, 0)
    ang = 2 * math.pi * k / 18
    tokens.append(dict(e=e, g=g, ph=random.uniform(0, 6.28), z=random.uniform(1.6, 3.6), sp=random.uniform(3.5, 5.0),
                       t3=S3 + 0.05 + k * 0.08, ang=ang, r=random.uniform(0.9, 1.25), t5=S5 + 0.15 + k * 0.05,
                       x7=random.uniform(-2.4, 2.4), z7=random.uniform(4.3, 5.6), t7=S7 + 0.1 + k * 0.08))
hearts = []
for k in range(6):
    h = empty((0, 0, 0)); uvs((-0.06, 0, 0.04), 0.07, M['heart'], h); uvs((0.06, 0, 0.04), 0.07, M['heart'], h)
    cyl((0, 0, -0.05), 0.1, 0.12, M['heart'], h, verts=4, r2=0.0).rotation_euler = (math.pi, 0, math.pi / 4)
    h.scale = (0, 0, 0); hearts.append(h)

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -7, 7), (math.radians(55), 0, math.radians(-30)), 1500, 5, (1.0, 0.85, 0.7))
area((5, -4, 4), (math.radians(70), 0, math.radians(55)), 400, 3, (0.7, 0.85, 1.0))
area((0, 2.0, 7), (math.radians(-35), 0, 0), 500, 6, (1.0, 0.7, 0.45))
for x in (-2.2, 0.2, 2.6):
    bpy.ops.object.light_add(type='POINT', location=(x, -0.2, 4.9)); bpy.context.object.data.energy = 160; bpy.context.object.data.color = (1, 0.72, 0.4)

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam_data.sensor_width = 36
FR.parent = cam; FR.location = (0, 0, -1.5); FR.rotation_euler = (math.radians(-90), 0, 0)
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

def shot_cam(t):
    if t < S2:   # Leela behind the counter, her logo reel in the foreground
        x = eo(prog(t, -0.3, S2 + 0.3)); return vlerp((0.35, -4.9, 2.7), (0.28, -4.55, 2.68), x), vlerp((-0.02, 0.9, 2.42), (-0.05, 0.9, 2.45), x), 42
    if t < S3:   # track along three reels: same logo every time
        x = eio(prog(t, S2, S3 - S2)); return vlerp((-1.8, -6.6, 2.75), (1.4, -6.6, 2.75), x), vlerp((-1.0, -2.3, 2.6), (0.9, -2.3, 2.6), x), 38
    if t < S4:   # wide on the reels: everyone scrolls past
        x = eio(prog(t, S3, S4 - S3)); return vlerp((0, -9.6, 2.8), (0, -9.0, 2.8), x), vlerp((0, -2.3, 2.6), (0, -2.3, 2.6), x), 30
    if t < S5:   # through the phone frame: Leela's face, mid-pour
        x = eo(prog(t, S4, S5 - S4)); return vlerp((0.15, -3.9, 2.55), (0.0, -3.0, 2.6), x), vlerp((-0.05, 0.9, 2.3), (-0.05, 0.9, 2.35), x), 50
    if t < S6:   # the cup: latte art + viewers gathering
        x = eio(prog(t, S5, S6 - S5)); ang = math.radians(lerp(-30, 10, x))
        c = CUP + Vector((0, 0, 0.3)); r = 2.0
        return c + Vector((r * math.sin(ang), -r * math.cos(ang), 2.1)), c + Vector((0, 0, 0.1)), 40
    if t < S7:   # takeaway: face phone vs logo phone
        x = eio(prog(t, S6, S7 - S6)); return vlerp((0, -7.4, 2.7), (0, -6.8, 2.7), x), vlerp((0, -2.3, 2.5), (0, -2.3, 2.5), x), 28
    x = eo(prog(t, S7, LOGO - S7))  # wide cafe, Leela waves with the cup
    return vlerp((1.2, -7.6, 2.6), (0.6, -6.6, 2.6), x), vlerp((-0.1, 0.5, 2.7), (-0.15, 0.5, 2.7), x), 30

def pose(t):
    loc, look, lens = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens

    # ---- Leela
    armL = armR = (0, 0, 0)
    head.rotation_euler = (0, 0, 0); mouth.scale = (1.5, 0.5, 0.35); jump = 0.0
    body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)
    pitcher.rotation_euler = (0, 0, 0)
    if t < S2:               # shocked: hands to her head
        s = spring(t, -0.3, 12, 0.4)
        armL = (math.radians(-40 * s), math.radians(150 * s), 0); armR = (math.radians(-40 * s), math.radians(-150 * s), 0)
        mouth.scale = (1.0, 0.5, 1.3); head.rotation_euler = (math.radians(-6), 0, math.radians(16 * math.sin(2 * math.pi * 2.1 * t) * s))
        body.location.z += 0.04 * abs(math.sin(2 * math.pi * 1.05 * t))
    elif S4 <= t < S5:       # pouring, smiling, looking up at us
        r = spring(t, S4 - 0.2, 10, 0.6)
        armR = (math.radians(-72 * r), math.radians(10 * r), 0)
        armL = (math.radians(-50 * r), math.radians(-12 * r), 0)
        tilt = eio(prog(t, S4 + 0.35, 0.5))
        pitcher.rotation_euler = (math.radians(-35 * tilt), 0, 0)
        head.rotation_euler = (math.radians(-8 + 6 * math.sin(2 * math.pi * 0.7 * (t - S4))), math.radians(8), 0)
        mouth.scale = (1.7, 0.5, 0.5)
    elif t >= S7:            # waving
        w = spring(t, S7 + 0.05, 10, 0.5)
        armR = (0, math.radians(-(140 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S7)) * w)), 0)
        armL = (math.radians(-55), 0, 0); mouth.scale = (1.7, 0.5, 0.5)
    else:
        armL = (0, math.radians(8), 0); armR = (0, math.radians(-8), 0)
    arms[0].rotation_euler = armL; arms[1].rotation_euler = armR
    bpy.context.view_layer.update()

    # milk stream from the spout to the cup while pouring
    if S4 + 0.55 <= t < S5 - 0.1:
        sp = pitcher.matrix_world @ Vector((0, -0.2, 0.14)); dst = cup.matrix_world @ Vector((0, 0, 0.3))
        mid = (sp + dst) / 2; d = dst - sp
        stream.location = mid; stream.scale = (1, 1, d.length)
        stream.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    else:
        stream.scale = (0, 0, 0)
    lat = eo(prog(t, S4 + 1.2, 1.3)) if t < S5 else 1.0
    latte.scale = (lat, lat, 1) if lat > 0 else (0, 0, 0)

    # ---- phones with the logo reel (shots 1-3)
    show = t < S4
    for i, p in enumerate(PH):
        if not show: p.scale = (0, 0, 0); continue
        if t < S2: s = 0.42 if i == 2 else 0.0                         # only her latest reel in shot 1 (foreground right)
        else: s = back(prog(t, S2 + 0.05 + 0.25 * [1, 0, 2][i], 0.3)) if i != 2 else 1.0
        p.scale = (s, s, s)
        p.location = Vector(((-1.45, 0.0, 1.45)[i], -2.3, 2.6)) if t >= S2 else Vector((0.42, -2.35, 1.95))
        p.rotation_euler = (0, 0, math.radians(-14)) if t < S2 else (0, 0, 0)
        for j, c in enumerate(CARDS[i]):
            if t < S3:
                c.location = Vector((0, -0.09, 0 if j == 0 else -2.6)); c.rotation_euler = (0, math.radians(25 * math.sin(t * 3.0)) if t < S2 else math.radians(8 * math.sin(t * 1.3)), 0)
            else:                                                       # swipe up, again and again
                u = (t - S3 - 0.12 * i) / 0.42
                k = math.floor(u); f = eio(u - k) if u > 0 else 0.0
                base = (j - (k % 2)) % 2
                z = (0 if base == 0 else -2.6) + 2.6 * f if u > 0 else (0 if j == 0 else -2.6)
                c.location = Vector((0, -0.09, z))
            sc_ = clamp(1 - (abs(c.location.z) - 0.45) / 0.5)
            c.scale = (sc_, sc_, sc_) if sc_ > 0.02 else (0, 0, 0)
    # grey viewers stream past the reels without stopping (shot 3)
    for tk in tokens:
        g = tk['g']
        if S3 <= t < S4 and t >= tk['t3']:
            u = t - tk['t3']; x = -4.5 + tk['sp'] * u
            g.location = Vector((x, -3.6, tk['z'] + 0.12 * math.sin(6 * u + tk['ph']))); s = 1.5
            g.scale = (s, s, s) if x < 4.5 else (0, 0, 0)
        else: g.scale = (0, 0, 0)

    # phone frame in shot 4
    FR.scale = (1, 1, 1) if S4 <= t < S5 else (0, 0, 0)

    # viewers gather around the cup and stay (shot 5)
    for tk in tokens:
        e = tk['e']
        if S5 <= t < S6 and t >= tk['t5']:
            u = t - tk['t5']; k = back(clamp(u / 0.35))
            a_ = tk['ang'] + 0.15 * u
            e.location = CUP + Vector((tk['r'] * math.cos(a_), tk['r'] * math.sin(a_) * 0.75, 0.45 + 0.05 * math.sin(4 * u + tk['ph'])))
            s = 0.4 * k; e.scale = (s, s, s); e.rotation_euler = (0, 0, a_ + math.pi / 2)
        elif t >= S7 and t >= tk['t7']:
            u = t - tk['t7']; s = 0.7 * back(clamp(u / 0.35))
            e.location = Vector((tk['x7'], -0.9, tk['z7'] + 0.2 * math.sin(2 * math.pi * 0.6 * u + tk['ph']))); e.scale = (s, s, s)
        else: e.scale = (0, 0, 0)
    for k, h in enumerate(hearts):
        t0 = S5 + 0.5 + k * 0.22
        if S5 <= t < S6 and t >= t0:
            u = t - t0; s = 0.45 * back(clamp(u / 0.25)) * (1 - clamp((u - 1.0) / 0.3))
            h.location = CUP + Vector((-0.4 + k * 0.16, 0.25, 0.6 + 0.5 * u)); h.scale = (s, s, s)
        else: h.scale = (0, 0, 0)

    # takeaway phones (shot 6): face lights up, logo phone falls back
    if S6 <= t < S7:
        a_ = back(prog(t, S6 - 0.05, 0.35)); b_ = back(prog(t, S6 + 0.15, 0.35))
        PL.scale = (a_, a_, a_); PF.scale = (b_, b_, b_)
        fall = eio(prog(t, T(12.88), 0.45))
        PL.rotation_euler = (math.radians(75 * fall), 0, 0); PL.location = Vector((-0.8, -2.3 + 0.9 * fall, 2.6 - 1.1 * fall))
        emit_of(M['screen']).default_value = 0.05
        fhead.rotation_euler = (0, 0, math.radians(10 * math.sin(2 * math.pi * 0.8 * (t - S6))))
        PF.rotation_euler = (0, 0, math.radians(-6 * eio(prog(t, T(12.88), 0.4))))
    else:
        PL.scale = PF.scale = (0, 0, 0)

    # cup visible from shot 4 on, hidden in shots 1-3 to keep the counter readable
    cup.scale = (1, 1, 1) if t >= S4 else (0, 0, 0)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
