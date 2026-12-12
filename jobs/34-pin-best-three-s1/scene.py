# "Pin your best three": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
# Shots follow the voice-over clock: T(o) = o/1.08 + 0.15 (o = seconds in the raw ElevenLabs take).
import bpy, bmesh, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
T = lambda o: o / 1.08 + 0.15

# shot boundaries (seconds, final clock)
S1, S2, S3, S4, S5, S6, LOGO = 0.0, T(3.68), T(6.2), T(8.8), T(10.88), T(12.32), 14.8

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 6; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RES[0], RES[1], 100
sc.render.fps = FPS
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.75'))

world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.05, 0.06, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6

def mat(name, color, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Emission Color'].default_value = (*color, 1)
    b.inputs['Emission Strength'].default_value = emit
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

def cube(loc, scale, m=None, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = scale
    if bevel:
        bm = o.modifiers.new('b', 'BEVEL'); bm.width = bevel; bm.segments = 3; bm.affect = 'EDGES'
        bpy.ops.object.transform_apply(scale=True)
    return put(o, m, parent)

def cyl(loc, r, depth, m=None, parent=None, verts=10, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return put(flat(bpy.context.object), m, parent)

def ico(loc, r, m=None, parent=None, sub=1, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc); o = bpy.context.object; o.scale = scale
    return put(flat(o), m, parent)

def uvs(loc, r, m=None, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=loc); o = bpy.context.object; o.scale = scale
    return put(smooth(o), m, parent)

def empty(loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new('e', None); sc.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

# ------------------------------------------------------------------ palette
M = dict(
    floor=mat('floor', (0.035, 0.04, 0.045), 0.85),
    wall=mat('wall', (0.02, 0.11, 0.12), 0.9),
    stripe=mat('stripe', (0.95, 0.75, 0.2), 0.6, emit=0.15),
    phone=mat('phone', (0.012, 0.012, 0.015), 0.25, 0.3),
    screen=mat('screen', (0.8, 0.82, 0.86), 0.45, emit=0.08),
    ink=mat('ink', (0.12, 0.12, 0.14), 0.5),
    avatar=mat('avatar', (1.0, 0.36, 0.42), 0.4, emit=0.3),
    skin=mat('skin', (0.48, 0.27, 0.16), 0.55),
    hair=mat('hair', (0.03, 0.02, 0.02), 0.45),
    top=mat('top', (1.0, 0.33, 0.38), 0.5),
    shorts=mat('shorts', (0.05, 0.06, 0.09), 0.6),
    shoe=mat('shoe', (0.95, 0.95, 0.95), 0.4),
    band=mat('band', (1.0, 0.8, 0.15), 0.4),
    eye=mat('eye', (0.01, 0.01, 0.01), 0.2),
    iron=mat('iron', (0.05, 0.05, 0.055), 0.35, 0.8),
    kb=mat('kb', (0.95, 0.75, 0.2), 0.45),
    pin=mat('pin', (0.95, 0.08, 0.12), 0.25),
    needle=mat('needle', (0.8, 0.8, 0.85), 0.2, 1.0),
    tok1=mat('tok1', (1.0, 0.36, 0.5), 0.4, emit=0.8),
    tok2=mat('tok2', (1.0, 0.82, 0.25), 0.4, emit=0.8),
    dull=mat('dull', (0.32, 0.32, 0.33), 0.8),
    dullicon=mat('dullicon', (0.2, 0.2, 0.21), 0.8),
    white=mat('white', (1, 1, 1), 0.4, emit=0.6),
)
TILE_COL = [(0.12, 0.2, 0.42), (0.3, 0.36, 0.1), (0.4, 0.14, 0.36), (0.08, 0.32, 0.34), (0.42, 0.24, 0.1), (0.2, 0.18, 0.34)]
BEST_COL = [(1.0, 0.5, 0.0), (1.0, 0.08, 0.28), (0.0, 0.62, 0.9)]

# ------------------------------------------------------------------ set
cube((0, 0, -0.05), (30, 30, 0.05), M['floor'])
cube((0, 3.2, 6), (30, 0.1, 6), M['wall'])
cube((0, 3.08, 0.9), (30, 0.02, 0.06), M['stripe'])          # yellow gym stripe on the wall
for x in (-4.2, 4.2):                                         # rubber mats
    cube((x, -0.6, 0.01), (1.5, 2.2, 0.02), M['ink'])

# kettlebell + dumbbell on the floor
kb = ico((2.1, -1.2, 0.36), 0.36, M['kb'], sub=2)
bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.05, location=(2.1, -1.2, 0.78), rotation=(math.pi / 2, 0, 0))
put(flat(bpy.context.object), M['iron'])
cyl((-3.1, -1.0, 0.16), 0.04, 0.9, M['needle'], rot=(0, math.pi / 2, 0.3))
for dx in (-0.38, 0.38):
    cyl((-3.1 + dx * math.cos(0.3), -1.0 + dx * math.sin(0.3), 0.16), 0.16, 0.14, M['iron'], rot=(0, math.pi / 2, 0.3), verts=8)

# ------------------------------------------------------------------ giant phone
PZ = 2.6  # phone centre height
phone = empty((0, 0, 0))
cube((0, 0, PZ), (1.15, 0.13, 2.25), M['phone'], phone, bevel=0.12)
cube((0, -0.135, PZ), (1.05, 0.005, 2.15), M['screen'], phone)
cube((0, 0.0, 0.15), (0.7, 0.5, 0.15), M['phone'], phone, bevel=0.05)  # stand
# profile header: avatar + stat bars (no text)
cyl((-0.62, -0.15, 4.2), 0.24, 0.03, M['avatar'], phone, verts=24, rot=(math.pi / 2, 0, 0))
for i, w in enumerate((0.22, 0.22, 0.22)):
    cube((-0.05 + i * 0.4, -0.15, 4.28), (0.12, 0.01, 0.045), M['ink'], phone)
    cube((-0.05 + i * 0.4, -0.15, 4.12), (0.15, 0.01, 0.025), M['ink'], phone)
cube((0, -0.15, 3.78), (0.95, 0.01, 0.03), M['ink'], phone)  # bio line

COLS = [-0.68, 0.0, 0.68]
ROWS = [3.3, 2.62, 1.94, 1.26]
def slot(i): return Vector((COLS[i % 3], -0.2, ROWS[i // 3]))

def icon_star(parent, m):
    bm_ = bmesh.new(); pts = []
    for k in range(10):
        r = 0.17 if k % 2 == 0 else 0.07; ang = math.pi / 2 + k * math.pi / 5
        pts.append(bm_.verts.new((r * math.cos(ang), 0, r * math.sin(ang))))
    f = bm_.faces.new(pts)
    ex = bmesh.ops.extrude_face_region(bm_, geom=[f]); bmesh.ops.translate(bm_, vec=(0, -0.06, 0), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
    me = bpy.data.meshes.new('star'); bm_.to_mesh(me); o = bpy.data.objects.new('star', me); sc.collection.objects.link(o)
    o.location = (0, -0.06, 0); return put(o, m, parent)

def icon_heart(parent, m):
    e = empty((0, -0.07, 0), parent)
    uvs((-0.07, 0, 0.05), 0.09, m, e); uvs((0.07, 0, 0.05), 0.09, m, e)
    cyl((0, 0, -0.06), 0.13, 0.16, m, e, verts=4, rot=(0, 0, 0), r2=0.0).rotation_euler = (math.pi, 0, math.pi / 4)
    return e

def icon_dumbbell(parent, m, glossy=None):
    e = empty((0, -0.08, 0), parent)
    cyl((0, 0, 0), 0.025, 0.36, glossy or M['needle'], e, rot=(0, math.pi / 2, 0))
    for dx in (-0.16, 0.16): cyl((dx, 0, 0), 0.085, 0.07, m, e, verts=8, rot=(0, math.pi / 2, 0))
    return e

tiles = []  # dict(e, mat, home, kind)
def make_tile(i, col, kind):
    e = empty(slot(i), phone)
    tm = mat(f'tile{i}', col, 0.45, emit=0.12)
    cube((0, 0, 0), (0.31, 0.05, 0.31), tm, e, bevel=0.03)
    if kind == 'blurry':
        tm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*(0.32, 0.32, 0.33), 1)
        tm.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*(0.32, 0.32, 0.33), 1)
        icon_dumbbell(e, M['dullicon'], M['dullicon'])
    elif kind == 'star': icon_star(e, M['white'])
    elif kind == 'heart': icon_heart(e, M['white'])
    elif kind == 'dumb': icon_dumbbell(e, M['white'], M['white'])
    tiles.append(dict(e=e, mat=tm, home=slot(i), kind=kind))
    return e

# grid: slot 0 = the blurry leg day; best three start at slots 5, 6, 8
layout = {0: 'blurry', 5: 'star', 6: 'heart', 8: 'dumb'}
ci = 0; bi = 0
for i in range(12):
    k = layout.get(i, 'plain')
    if k in ('star', 'heart', 'dumb'): make_tile(i, BEST_COL[bi], k); bi += 1
    elif k == 'blurry': make_tile(i, (0.32, 0.32, 0.33), k)
    else: make_tile(i, TILE_COL[ci % len(TILE_COL)], k); ci += 1
T_BLUR = tiles[0]
BEST = [t for t in tiles if t['kind'] in ('star', 'heart', 'dumb')]          # slots 5, 6, 8
SWAPPED = [tiles[1], tiles[2]]                                                  # top-row plain tiles 1, 2
# after the pin: best -> slots 0, 1, 2 ; blurry -> 5, plain 1 -> 6, plain 2 -> 8
DEST = {id(BEST[0]): slot(0), id(BEST[1]): slot(1), id(BEST[2]): slot(2),
        id(T_BLUR): slot(5), id(tiles[1]): slot(6), id(tiles[2]): slot(8)}

pins = []
for k in range(3):
    e = empty((0, 0, 0), phone)
    uvs((0, 0, 0.16), 0.085, M['pin'], e)
    cyl((0, 0, 0.05), 0.05, 0.12, M['pin'], e, verts=12)
    cyl((0, 0, -0.08), 0.012, 0.18, M['needle'], e, verts=6, r2=0.0)
    e.scale = (0, 0, 0); pins.append(e)

# ------------------------------------------------------------------ Maya (stylised low-poly gym coach)
maya = empty((-1.75, -1.5, 0))
body = empty((0, 0, 0), maya)
for dx in (-0.14, 0.14):
    cyl((dx, 0, 0.58), 0.11, 1.1, M['skin'], body, verts=8)
    cube((dx, -0.06, 0.06), (0.1, 0.17, 0.06), M['shoe'], body, bevel=0.03)
cyl((0, 0, 1.28), 0.33, 0.36, M['shorts'], body, verts=10, r2=0.3)
cyl((0, 0, 1.82), 0.31, 0.78, M['top'], body, verts=10, r2=0.37)
cyl((0, 0, 2.3), 0.09, 0.2, M['skin'], body, verts=8)
head = empty((0, 0, 2.72), body)
ico((0, 0, 0), 0.33, M['skin'], head, sub=2)
ico((0, 0.04, 0.08), 0.345, M['hair'], head, sub=2, scale=(1, 1, 0.82))
cyl((0, 0, 0.12), 0.35, 0.08, M['band'], head, verts=16)
pony = ico((0, 0.36, 0.05), 0.15, M['hair'], head, sub=1, scale=(0.8, 1.4, 1.2))
eyes = [ico((dx, -0.31, 0.0), 0.04, M['eye'], head, sub=1) for dx in (-0.11, 0.11)]
mouth = ico((0, -0.31, -0.15), 0.05, M['eye'], head, sub=1, scale=(1.4, 0.5, 0.4))
arms = []
for side in (-1, 1):
    pv = empty((side * 0.36, 0, 2.15), body)
    cyl((0, 0, -0.4), 0.085, 0.8, M['skin'], pv, verts=8)
    ico((0, 0, -0.85), 0.1, M['skin'], pv, sub=1)
    arms.append(pv)

# ------------------------------------------------------------------ follower tokens (little person icons)
random.seed(7)
tokens = []
for k in range(16):
    e = empty((0, 0, 0))
    m = M['tok1'] if k % 2 else M['tok2']
    uvs((0, 0, 0.13), 0.1, m, e)
    uvs((0, 0, -0.06), 0.16, m, e, scale=(1, 0.6, 0.75))
    e.scale = (0, 0, 0)
    tokens.append(dict(e=e, t0=-0.9 + k * 0.15 + random.uniform(0, 0.08), vx=random.uniform(-1.3, 0.9),
                       vz=random.uniform(2.3, 3.4), y=random.uniform(-0.9, -0.3), spin=random.uniform(-3, 3),
                       t6=S6 + 0.1 + k * 0.1, x6=random.uniform(-2.5, 1.3), z6=random.uniform(4.5, 5.9)))

# ------------------------------------------------------------------ lights
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l
area((-4, -6, 7), (math.radians(55), 0, math.radians(-35)), 1400, 5, (1.0, 0.86, 0.72))   # warm key
area((5, -3, 4), (math.radians(70), 0, math.radians(60)), 450, 3, (0.6, 0.85, 1.0))       # cool fill
area((0, 2.5, 8), (math.radians(-30), 0, 0), 700, 6, (0.5, 1.0, 0.95))                     # teal rim from behind
bpy.ops.object.light_add(type='POINT', location=(0, -1.6, 2.6)); bpy.context.object.data.energy = 120  # screen bounce

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data); sc.collection.objects.link(cam); sc.camera = cam
cam_data.sensor_width = 36
tgt = empty((0, 0, 2.6))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

# ------------------------------------------------------------------ animation helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, d): return clamp((t - t0) / d)
def eo(x): return 1 - (1 - x) ** 3                      # ease out cubic
def eio(x): return x * x * (3 - 2 * x)
def back(x, s=1.6): x -= 1; return 1 + x * x * ((s + 1) * x + s)
def spring(t, t0, k=14.0, z=0.45):                     # damped spring 0 -> 1
    if t <= t0: return 0.0
    u = t - t0; w = k * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * k * u) * (math.cos(w * u) + z / math.sqrt(1 - z * z) * math.sin(w * u))
def lerp(a, b, x): return a + (b - a) * x
def vlerp(a, b, x): return Vector(a).lerp(Vector(b), x)

def shot_cam(t):
    if t < S2:      # wide: Maya + phone, follower burst
        x = eo(prog(t, S1 - 0.4, S2 - S1 + 0.4)); return vlerp((0.6, -8.4, 2.4), (-0.35, -6.7, 2.65), x), vlerp((-0.8, 0, 3.0), (-0.8, 0, 3.15), x), 32, None
    if t < S3:      # over Maya's shoulder onto the grid
        x = eio(prog(t, S2, S3 - S2)); return vlerp((-3.2, -5.6, 3.6), (-2.5, -4.3, 3.35), x), vlerp((0.15, 0, 2.75), (0.05, 0, 2.85), x), 35, None
    if t < S4:      # close on the blurry top post, rack focus in
        x = eio(prog(t, S3, S4 - S3)); return vlerp((-0.5, -2.9, 3.0), (-0.62, -2.35, 3.05), x), vlerp((-0.68, 0, 2.95), (-0.68, 0, 2.95), x), 50, 'rack'
    if t < S5:      # front medium: tiles swap, pins drop
        x = eio(prog(t, S4, S5 - S4)); return vlerp((0.0, -6.4, 2.9), (0.0, -5.7, 2.95), x), vlerp((0, 0, 2.75), (0, 0, 2.8), x), 40, None
    if t < S6:      # 3/4 orbit on the three pinned posts
        x = eio(prog(t, S5, S6 - S5)); ang = math.radians(lerp(30, 8, x)); r = 5.4
        return Vector((r * math.sin(ang), -r * math.cos(ang), 3.6)), Vector((0, 0, 3.15)), 42, None
    x = eio(prog(t, S6, LOGO - S6))  # wide again, Maya waves
    return vlerp((1.0, -7.8, 2.5), (0.8, -7.0, 2.45), x), vlerp((-0.7, 0, 2.9), (-0.65, 0, 2.8), x), 32, None

# ------------------------------------------------------------------ per-frame state
def pose(t):
    # camera
    loc, look, lens, dof = shot_cam(t)
    cam.location = loc; tgt.location = look; cam_data.lens = lens
    cam_data.dof.use_dof = dof is not None
    if dof == 'rack':
        d_tile = (loc - Vector((-0.68, -0.2, 3.3))).length
        x = eio(prog(t, S3 + 1.05, 0.45))
        cam_data.dof.focus_distance = lerp(d_tile * 0.42, d_tile, x)
        cam_data.dof.aperture_fstop = lerp(0.35, 2.8, x)

    # Maya: position/facing per shot
    face_phone = math.radians(-58)
    maya.location = Vector((-1.75, -1.5, 0)); maya.rotation_euler = (0, 0, math.radians(-18))
    jump = 0.0; armL = 0.0; armR = 0.0; head.rotation_euler = (0, 0, 0)
    mouth.scale = (1.4, 0.5, 0.4)
    if t < S2:
        s = spring(t, -0.35, 12, 0.35)
        armL = 150 * s; armR = -150 * s
        hop = (t % 0.9677) / 0.4839                 # two hops per bar on the 124 bpm grid
        jump = 0.28 * math.sin(math.pi * hop) if hop < 1 and t < S2 - 0.3 else 0.0
        armL += 14 * math.sin(2 * math.pi * t / 0.4839); armR -= 14 * math.sin(2 * math.pi * t / 0.4839)
        mouth.scale = (1.0, 0.5, 1.3)       # "O" of surprise
        head.rotation_euler = (math.radians(-12 * s), 0, 0)
    elif t < S4:
        maya.rotation_euler = (0, 0, face_phone)
        tilt = eio(prog(t, S2 + 0.3, 0.6))
        head.rotation_euler = (math.radians(-6), math.radians(14 * tilt), 0)
        armL = 10; armR = 35 * tilt          # hand to chin-ish
    elif t >= S6:
        w = spring(t, S6 + 0.05, 10, 0.5)
        armR = -(140 * w + 18 * math.sin(2 * math.pi * 2.6 * (t - S6)) * w)
        armL = 10
        maya.rotation_euler = (0, 0, math.radians(-14))
    else:
        armL = 8; armR = -8
    maya.location.z = jump
    arms[0].rotation_euler = (0, math.radians(armL), 0)
    arms[1].rotation_euler = (0, math.radians(armR), 0)
    # breathing / idle bob so nothing holds still
    body.location.z = 0.015 * math.sin(2 * math.pi * 0.9 * t)

    # tiles
    blur_dim = eio(prog(t, T(8.0), 0.4))           # the leg-day post sags and dims on "day"
    for k, tl in enumerate(tiles):
        p = Vector(tl['home'])
        if id(tl) in DEST:
            order = [id(BEST[0]), id(BEST[1]), id(BEST[2]), id(T_BLUR), id(tiles[1]), id(tiles[2])].index(id(tl))
            t0 = S4 + 0.12 + (order % 3) * 0.14 + (0.05 if order >= 3 else 0)
            x = eio(prog(t, t0, 0.55))
            p = Vector(tl['home']).lerp(DEST[id(tl)], x)
            p.y -= (0.9 if order < 3 else 0.25) * math.sin(math.pi * x)  # best tiles arc toward camera
        if tl is T_BLUR and S3 <= t < S4:
            p.z -= 0.05 * blur_dim; p.y += 0.04 * blur_dim
        tl['e'].location = p
        tl['e'].rotation_euler = (math.radians(-10 * blur_dim) if (tl is T_BLUR and S3 <= t < S4) else 0, 0, 0)
        if tl in BEST:
            glow = 0.12 + 0.7 * eio(prog(t, S4 + 0.6, 0.6))
            if t >= S6: glow = 0.5
            emit_of(tl['mat']).default_value = glow
        if tl is T_BLUR:
            emit_of(tl['mat']).default_value = 0.12 * (1 - 0.8 * blur_dim) if t < S4 else 0.04

    # pins drop on the three top-row posts
    for k, pe in enumerate(pins):
        t0 = T(9.16) + 0.08 + k * 0.3
        x = prog(t, t0, 0.32)
        if t < t0: pe.scale = (0, 0, 0); continue
        s = 1.25
        pe.scale = (s, s, s)
        top = slot(k) + Vector((0, -0.12, 0.22))
        pe.location = top + Vector((0, -0.4 * (1 - eo(x)), 2.2 * (1 - eo(x)) ** 2))
        wob = math.exp(-6 * max(0, t - t0 - 0.32)) * math.sin(18 * max(0, t - t0 - 0.32))
        pe.rotation_euler = (math.radians(-25 + 8 * wob), 0, math.radians(10 * (k - 1)))

    # follower tokens: burst in shot 1, gentle float in shot 6
    for tk in tokens:
        e = tk['e']
        if t < S2 and t >= tk['t0']:
            u = t - tk['t0']
            e.location = Vector((0.15 + tk['vx'] * 0.8 * u, -0.5 + tk['y'], 3.4 + 2.2 * (tk['vz'] / 2.85) * u - 0.75 * u * u))
            s = 1.25 * back(clamp(u / 0.3)) * (1 - clamp((t - (S2 - 0.2)) / 0.2))
            e.scale = (s, s, s); e.rotation_euler = (0, 0, tk['spin'] * u)
        elif t >= S6 and t >= tk['t6']:
            u = t - tk['t6']
            e.location = Vector((tk['x6'], -0.8, tk['z6'] + 0.25 * math.sin(2 * math.pi * 0.6 * u + tk['spin'])))
            s = 0.75 * back(clamp(u / 0.35))
            e.scale = (s, s, s); e.rotation_euler = (0, 0, 0.3 * math.sin(u * 2 + tk['spin']))
        else:
            e.scale = (0, 0, 0)

# ------------------------------------------------------------------ render
for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f)
    pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
