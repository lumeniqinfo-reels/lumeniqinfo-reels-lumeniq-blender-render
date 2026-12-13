# "You post into the dark": procedural Blender 5 scene (bpy, Cycles). No external assets, no real people.
# usage: python scene.py OUTDIR START END [--res W H] [--samples S]   -> OUTDIR/f%04d.png, 60 fps, frame 1 = t 0
#
# This job renders the 3-D BASE ONLY: the lit stage, the figure, the reel cards, the ring and the
# report panel. The kinetic typography is composited on top afterwards in 2-D, where the brand
# face stays crisp — extruded 3-D text is both the slowest and the ugliest thing Blender does.
# Leave the upper third of frame reasonably clear: that is where the type lands.
#
# Clock: 112 BPM, beat = 0.535714 s, 56 beats = 30.000 s = 1800 frames.
import bpy, math, sys, os, random
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT, F0, F1 = a[0], int(a[1]), int(a[2])
RES = [int(a[a.index('--res') + 1]), int(a[a.index('--res') + 2])] if '--res' in a else [540, 960]
SAMPLES = int(a[a.index('--samples') + 1]) if '--samples' in a else 16
FPS = 60
os.makedirs(OUT, exist_ok=True)
random.seed(45)

B = 60.0 / 112.0                      # one beat
def bt(n): return n * B               # beat -> seconds

S_HOOK, S_TURN, S_LOOP, S_STAKE, S_REVEAL, S_PAYOFF, S_END = (
    bt(0), bt(8), bt(18), bt(28), bt(36), bt(46), bt(52))
THROWS = [bt(1.5), bt(3.5), bt(5.5)]  # the three posts flung into the dark

# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
sc.cycles.use_adaptive_sampling = True; sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 4; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RES[0], RES[1], 100
sc.render.fps = FPS; sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Punchy'
except Exception: pass
sc.view_settings.exposure = float(os.environ.get('EXPO', '-0.35'))
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.04, 0.03, 0.09, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.012

# ------------------------------------------------------------------ helpers
def mat(name, color, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def emit_of(m): return m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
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
        bm = o.modifiers.new('b', 'BEVEL'); bm.width = bevel; bm.segments = 2
    return put(o, m, parent)
def cyl(loc, r, depth, m=None, parent=None, verts=16, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    return smooth(put(bpy.context.object, m, parent))
def uvs(loc, r, m=None, parent=None, scale=(1, 1, 1), seg=20, ring=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc)
    o = bpy.context.object; o.scale = scale
    return smooth(put(o, m, parent))
def torus(loc, R, r, m=None, parent=None, rot=(0, 0, 0), maj=48, mino=10):
    bpy.ops.mesh.primitive_torus_add(location=loc, rotation=rot, major_radius=R, minor_radius=r,
                                     major_segments=maj, minor_segments=mino)
    return smooth(put(bpy.context.object, m, parent))
def plane(loc, scale, m=None, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = scale
    return put(o, m, parent)
def empty(loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new('e', None); sc.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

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

# ------------------------------------------------------------------ palette (LumenIQ, off the live CSS)
M = dict(
    floor   = mat('floor',  (0.006, 0.005, 0.013), 0.14),        # dark, polished: it carries the reflections
    paper   = mat('paper',  (0.78, 0.77, 0.84), 0.52),           # the figure
    ink     = mat('ink',    (0.020, 0.017, 0.038), 0.35),        # card faces, panel body
    violet  = mat('violet', (0.52, 0.33, 0.95), 0.30, emit=7.0),
    violet2 = mat('violet2',(0.66, 0.50, 0.99), 0.30, emit=4.0),
    dimcard = mat('dimcard',(0.10, 0.10, 0.14), 0.45, emit=0.25),   # grid tiles that die
    frameoff= mat('frameoff',(0.42, 0.40, 0.56), 0.40, emit=1.6),    # an unlit post, still legible
    ringmat = mat('ringmat', (0.40, 0.32, 0.72), 0.35, emit=1.0),    # the ring only
    amber   = mat('amber',  (0.98, 0.72, 0.14), 0.30, emit=6.0),
    green   = mat('green',  (0.20, 0.83, 0.60), 0.30, emit=4.0),
    glow    = mat('glow',   (0.80, 0.70, 1.00), 0.50, emit=22.0),
)

def shaft_mat(name='shaft'):
    """A light shaft is not a white cone. Transparent BSDF mixed with Emission, weighted by
    Layer Weight facing so the grazing edges glow and the middle stays see-through."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tr  = nt.nodes.new('ShaderNodeBsdfTransparent')
    em  = nt.nodes.new('ShaderNodeEmission')
    lw  = nt.nodes.new('ShaderNodeLayerWeight')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    em.inputs['Color'].default_value = (0.70, 0.66, 1.0, 1)
    em.inputs['Strength'].default_value = 1.0
    lw.inputs['Blend'].default_value = 0.30
    ramp.color_ramp.elements[0].position = 0.0;  ramp.color_ramp.elements[0].color = (0.006,) * 3 + (1,)
    ramp.color_ramp.elements[1].position = 1.0;  ramp.color_ramp.elements[1].color = (0.085,) * 3 + (1,)
    nt.links.new(lw.outputs['Facing'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(tr.outputs['BSDF'], mix.inputs[1])
    nt.links.new(em.outputs['Emission'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    m['emnode'] = True
    return m, em

M['cone'], SHAFT_EM = shaft_mat()

# ------------------------------------------------------------------ the stage
FLOOR = plane((0, 0, 0), (26, 26, 1), M['floor'])

# visible light shaft: a cone of faint emission, plus a real spot doing the lighting
SHAFT = cyl((0, 0, 3.05), 2.45, 6.1, M['cone'], verts=48, r2=0.30)   # radius1 = base (floor)
SHAFT['bs'] = (1, 1, 1)
# the shaft must not block light or catch shadows
SHAFT.visible_shadow = False
try:
    SHAFT.visible_diffuse = False; SHAFT.visible_glossy = False
except Exception: pass

def spot(loc, rot, energy, size, blend, color=(1, 1, 1), spot_size=1.1):
    bpy.ops.object.light_add(type='SPOT', location=loc, rotation=rot)
    l = bpy.context.object
    l.data.energy = energy; l.data.spot_size = spot_size; l.data.spot_blend = blend
    l.data.shadow_soft_size = size; l.data.color = color
    return l
def area(loc, rot, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot)
    l = bpy.context.object; l.data.energy = energy; l.data.size = size; l.data.color = color; return l

KEY  = spot((0, 0.2, 6.2), (0, 0, 0), 3000, 0.42, 0.30, (1.0, 0.97, 0.95), 0.80)   # the overhead pool
RIM  = area((-2.6, -2.2, 2.9), (math.radians(68), 0, math.radians(-46)), 55, 2.2, (0.62, 0.50, 1.0))
RIM2 = area((2.9, -1.8, 2.4), (math.radians(74), 0, math.radians(52)), 34, 2.0, (0.55, 0.45, 0.98))
FILL = area((0, -5.2, 1.9), (math.radians(90), 0, 0), 9, 5.0, (0.70, 0.66, 0.92))

# ------------------------------------------------------------------ the figure
# One soft silhouette: head, tapered torso, two-segment arms, two legs. Reads at phone size
# because it is lit, not because it is detailed.
FIG = empty((0, 0, 0))
FH = 1.74                                                   # total height, metres
# proportions as fractions of height, so the whole rig scales together
HEADR  = 0.072 * FH
HEAD_Z = 0.930 * FH
SH_Z   = 0.810 * FH                                         # shoulder height
HIP_Z  = 0.490 * FH
R_SH, R_HIP = 0.062 * FH, 0.082 * FH
UP_L, FO_L = 0.175 * FH, 0.165 * FH
LEG_L = HIP_Z

FIG_BODY = cyl((0, 0, (SH_Z + HIP_Z) / 2), R_HIP, SH_Z - HIP_Z, M['paper'], FIG, verts=24, r2=R_SH)
FIG_SHLD = uvs((0, 0, SH_Z), R_SH, M['paper'], FIG, scale=(1.25, 1.0, 0.62))
FIG_HIP  = uvs((0, 0, HIP_Z), R_HIP, M['paper'], FIG, scale=(1.05, 1.0, 0.70))
FIG_NECK = cyl((0, 0, SH_Z + 0.035 * FH), 0.030 * FH, 0.085 * FH, M['paper'], FIG, verts=14)
FIG_HEAD = uvs((0, 0, HEAD_Z), HEADR, M['paper'], FIG, scale=(0.90, 0.94, 1.12))
LEGS, FEET = [], []
for s_ in (-1, 1):
    x = s_ * 0.040 * FH
    LEGS.append(cyl((x, 0, LEG_L / 2), 0.040 * FH, LEG_L, M['paper'], FIG, verts=14, r2=0.030 * FH))
    FEET.append(uvs((x, -0.012 * FH, 0.020 * FH), 0.040 * FH, M['paper'], FIG, scale=(0.95, 1.6, 0.48)))

ARMS = {}
for side, key in ((-1, 'L'), (1, 'R')):
    sh = empty((side * 0.088 * FH, 0, SH_Z), FIG)           # shoulder pivot, clear of the torso
    put(uvs((0, 0, 0), 0.034 * FH, M['paper'], sh))
    up = cyl((0, 0, -UP_L / 2), 0.030 * FH, UP_L, M['paper'], sh, verts=12, r2=0.026 * FH)
    el = empty((0, 0, -UP_L), sh)                           # elbow pivot
    put(uvs((0, 0, 0), 0.028 * FH, M['paper'], el))
    fo = cyl((0, 0, -FO_L / 2), 0.025 * FH, FO_L, M['paper'], el, verts=12, r2=0.021 * FH)
    hd = uvs((0, 0, -FO_L), 0.030 * FH, M['paper'], el, scale=(1.0, 0.75, 1.25))
    ARMS[key] = (sh, el, hd)

def arm(key, a1, a2):
    """a1 = upper-arm angle from straight down (rad), a2 = forearm relative to it. + swings forward."""
    sh, el, _ = ARMS[key]
    sh.rotation_euler = (a1, 0, 0)
    el.rotation_euler = (a2, 0, 0)

def hand_world(key):
    _, el, hd = ARMS[key]
    bpy.context.view_layer.update()
    return hd.matrix_world.translation.copy()

# ------------------------------------------------------------------ reel cards
def reel_card(w=0.30, lit=False):
    """A post: dark glossy face, emissive frame, a small play mark. Parented to one empty."""
    g = empty((0, 0, 0))
    h = w * 1.5
    face = cube((0, 0, 0), (w / 2, 0.012, h / 2), M['ink'], g, bevel=0.012)
    fr = []
    for (lx, lz, sx, sz) in ((0, h / 2, w / 2, 0.012), (0, -h / 2, w / 2, 0.012),
                             (-w / 2, 0, 0.012, h / 2), (w / 2, 0, 0.012, h / 2)):
        fr.append(cube((lx, 0, lz), (sx, 0.016, sz), M['violet2'] if lit else M['frameoff'], g))
    tri = cyl((0, -0.02, 0), w * 0.15, 0.016, M['violet2'] if lit else M['frameoff'], g,
              verts=3, rot=(math.radians(90), 0, math.radians(-90)))
    g['bs'] = (1, 1, 1)
    return g

CARDS = [reel_card() for _ in THROWS]                 # act 1: flung into the dark
LOOPCARD = reel_card()                                # act 3: one more, dies the same way
HERO = reel_card(0.34, lit=True)                      # act 6: the one that comes back
PHONE = empty((0, 0, 0))                              # act 3: what he scrolls instead of researching
put(cube((0, 0, 0), (0.038, 0.007, 0.075), M['ink'], PHONE, bevel=0.010))
put(cube((0, -0.009, 0), (0.032, 0.002, 0.066), M['frameoff'], PHONE))
PHONE['bs'] = (1, 1, 1)

# ------------------------------------------------------------------ the ring (the motif)
RING = torus((0, 0, 1.30), 0.86, 0.012, M['ringmat'], rot=(math.radians(90), 0, 0))
RING['bs'] = (1, 1, 1)
HEADB = uvs((0, 0, 0), 0.040, M['glow'])              # the bright head travelling the ring
TRAIL = [uvs((0, 0, 0), 0.026, M['violet'], scale=(1, 1, 1)) for _ in range(16)]

# ------------------------------------------------------------------ act 4: the grid of posts
GCOLS, GROWS = 6, 4
GRID = []
for r in range(GROWS):
    for c in range(GCOLS):
        g = reel_card(0.20)
        g.location = ((c - (GCOLS - 1) / 2) * 0.30, 1.1, 1.95 - r * 0.33)
        g['bs'] = (1, 1, 1)
        GRID.append(g)
SURV = [7, 14, 21]                                     # the three that stay lit

# ------------------------------------------------------------------ act 5: the report panel
PAN = empty((0, 0.55, 1.28))
PAN['bs'] = (1, 1, 1)
PAN_BODY = cube((0, 0, 0), (0.56, 0.016, 0.38), M['ink'], PAN, bevel=0.024)
PAN_EDGE = cube((0, 0.016, 0), (0.575, 0.004, 0.395), M['frameoff'], PAN)
# the score dial
DIAL = torus((-0.365, -0.03, 0.165), 0.105, 0.013, M['violet'], PAN, rot=(math.radians(90), 0, 0))
DIAL_BG = torus((-0.365, -0.02, 0.165), 0.105, 0.008, M['dimcard'], PAN, rot=(math.radians(90), 0, 0))
# four score bars: these animate up on the reveal
BARS = []
for i in range(4):
    z = -0.035 - i * 0.082
    bg = cube((0.085, -0.022, z), (0.355, 0.004, 0.013), M['dimcard'], PAN)
    bar = cube((0, -0.026, z), (1, 0.005, 0.013), M['violet2'], PAN)
    bar['bs'] = (1, 1, 1); bar['x0'] = -0.27; bar['w'] = 0.71
    BARS.append(bar)
BAR_FRAC = [0.92, 0.84, 0.90, 0.82]                     # the live site's own numbers
PILL = cube((0.255, -0.03, 0.185), (0.135, 0.006, 0.030), M['green'], PAN, bevel=0.010)
for o in [PAN_BODY, PAN_EDGE, DIAL, DIAL_BG, PILL] + BARS:
    o['bs'] = tuple(o.scale)

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data)
sc.collection.objects.link(cam); sc.camera = cam
cam_data.sensor_width = 36; cam_data.lens = 42
cam_data.dof.use_dof = True; cam_data.dof.aperture_fstop = 2.4
TGT = empty((0, 0, 1.15))
cam_data.dof.focus_object = TGT
tc = cam.constraints.new('TRACK_TO'); tc.target = TGT; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'

# [time, camera position, target height, lens]
SHOTS = [
    (S_HOOK,            (0.55, -4.05, 1.52), 1.08, 44),
    (bt(6.4),           (0.20, -4.55, 1.72), 1.14, 42),
    (S_TURN,            (-0.70, -4.30, 1.40), 1.05, 40),   # stage empties, type takes over
    (S_LOOP,            (0.35, -3.70, 1.46), 1.12, 46),
    (S_STAKE,           (0.00, -4.70, 1.70), 1.60, 40),    # pull back for the grid
    (S_REVEAL,          (0.00, -3.05, 1.40), 1.28, 48),    # push into the panel
    (bt(43),            (0.14, -2.62, 1.34), 1.26, 52),
    (S_PAYOFF,          (-0.30, -3.95, 1.48), 1.14, 44),
    (S_END,             (0.00, -4.60, 1.60), 1.22, 40),
]

def cam_at(t):
    i = 0
    for k, s in enumerate(SHOTS):
        if t >= s[0]: i = k
    p0, h0, l0 = SHOTS[i][1], SHOTS[i][2], SHOTS[i][3]
    if i + 1 < len(SHOTS):
        t0, t1 = SHOTS[i][0], SHOTS[i + 1][0]
        x = eio(prog(t, t0, max(0.001, t1 - t0)))
        p1, h1, l1 = SHOTS[i + 1][1], SHOTS[i + 1][2], SHOTS[i + 1][3]
        p = vlerp(p0, p1, x); h = h0 + (h1 - h0) * x; l = l0 * (l1 / l0) ** x   # lens in log space
    else:
        p, h, l = Vector(p0), h0, l0
    drift = 0.016 * math.sin(t * 0.55) + 0.010 * math.sin(t * 0.31 + 1.1)
    cam.location = p + Vector((drift, 0, 0.5 * drift))
    TGT.location = (0, 0, h)
    cam_data.lens = l

# ================================================================== animation
def pose(t):
    cam_at(t)

    # ---------- the figure ----------------------------------------------------
    in_hook  = t < S_TURN
    in_loop  = S_LOOP <= t < S_STAKE
    in_payof = S_PAYOFF <= t
    visible  = in_hook or in_loop or in_payof
    FIG.location = (0.0, 0.0, 0.0)
    show(FIG, 1.0 if visible else 0.0)

    # default rest pose
    a1L = a2L = 0.10; a1R, a2R = 0.10, 0.07
    lean = 0.0

    if in_hook:
        thr = 0.0
        for b in THROWS:
            thr = max(thr, clamp(1 - abs(t - (b + 0.06)) / 0.34))
        a1R = 0.10 + 2.05 * thr; a2R = 0.07 - 0.62 * thr
        lean = 0.16 * thr
        sag = prog(t, bt(6.0), 1.4)                       # the dark closes in
        a1L = 0.10 - 0.04 * sag
        FIG.location = (0, 0, -0.012 * sag)
    elif in_loop:
        decay = prog(t, bt(25.0), 2.6)
        a1R = 0.75 + 0.05 * math.sin(t * 2.2); a2R = 1.45 - 0.2 * decay   # phone held up
        a1L = 0.16; a2L = 0.24
        lean = 0.07 + 0.20 * decay
        FIG.location = (0, 0, -0.02 * decay)
        hw = hand_world('R')
        PHONE.location = (hw.x, hw.y - 0.035, hw.z - 0.02)
        PHONE.rotation_euler = (math.radians(-18), 0, 0)
        show(PHONE, 1.0)
        tp = prog(t, bt(24.0), 2.2)                        # one more post thrown away
        if 0 < tp < 1:
            e = eo(tp)
            LOOPCARD.location = (0.42 + e * 2.9, 0.5 + e * 1.1, 1.22 + math.sin(tp * 2.6) * 0.42 - tp * tp * 0.5)
            LOOPCARD.rotation_euler = (0.5 * tp, 1.3 * tp, 0.8 * tp)
            show(LOOPCARD, max(0.0, 1 - 1.05 * tp))
        else:
            show(LOOPCARD, 0)
    elif in_payof:
        thr = clamp(1 - abs(t - (S_PAYOFF + 0.30)) / 0.36)
        land = prog(t, bt(50.6), 0.5) + 0.55 * prog(t, S_END + 0.15, 0.9)
        a1R = 0.10 + 1.90 * thr + 0.90 * land; a2R = 0.07 - 0.50 * thr - 0.80 * land
        lean = 0.12 * thr
    FIG.rotation_euler = (lean * 0.30, 0, 0)
    arm('L', a1L, a2L); arm('R', a1R, a2R)

    if not in_loop: show(LOOPCARD, 0); show(PHONE, 0)

    # ---------- the light shaft: tightens as the dark closes in ---------------
    shaft_k = 1.0
    if in_hook: shaft_k = 1.0 - 0.34 * prog(t, bt(5.6), 1.6)
    elif t < S_LOOP: shaft_k = 0.62 + 0.10 * math.sin(t * 0.7)
    elif t < S_STAKE: shaft_k = 0.90
    elif t < S_REVEAL: shaft_k = 0.72
    elif t < S_PAYOFF: shaft_k = 0.55
    else: shaft_k = 1.15 + 0.18 * eo(prog(t, S_PAYOFF, 1.4))
    show(SHAFT, (shaft_k, shaft_k, 1.0))
    SHAFT_EM.inputs['Strength'].default_value = 0.30 + 0.55 * shaft_k
    KEY.data.energy = 2100 + 1500 * shaft_k

    # ---------- act 1: three posts flung into the dark ------------------------
    for i, (c, b) in enumerate(zip(CARDS, THROWS)):
        p = prog(t, b, 2.6)
        if in_hook and 0 < p < 1:
            e = eo(p)
            c.location = (0.40 + e * (3.2 + 0.4 * i), 0.45 + e * 1.5,
                          1.24 + math.sin(p * 2.5) * 0.50 - p * p * 0.55)
            c.rotation_euler = (0.6 * p, 1.5 * p + i, 0.7 * p)
            show(c, max(0.0, 1 - p ** 1.3))
        else:
            show(c, 0)

    # ---------- the ring ------------------------------------------------------
    # act 3 it circles behind him and never closes; act 6 it closes and hands the post back.
    ring_on, sweep, ring_r = 0.0, 0.0, 0.86
    if in_loop:
        ring_on = eo(prog(t, bt(19.0), 1.2)) * (1 - prog(t, bt(27.4), 0.6))
        sweep = prog(t, bt(19.4), 7.2) * 0.86
    elif in_payof:
        ring_on = eo(prog(t, S_PAYOFF + 0.1, 0.7))
        sweep = prog(t, S_PAYOFF + 0.45, 2.2)
        ring_r = 0.80
    show(RING, (ring_r / 0.86, ring_r / 0.86, 1.0) if ring_on > 0.01 else 0)
    emit_of(M['ringmat']).default_value = 0.35 + 2.4 * ring_on

    if ring_on > 0.01 and sweep > 0.004:
        ang = -math.pi / 2 + sweep * 2 * math.pi
        hc = Vector((math.cos(ang) * ring_r, 0.0, 1.30 + math.sin(ang) * ring_r))
        HEADB.location = hc; show(HEADB, 1.0 if sweep < 0.995 else 0.0)
        for k, s_ in enumerate(TRAIL):
            back_s = sweep - (k + 1) * 0.012
            if back_s <= 0: show(s_, 0); continue
            aa = -math.pi / 2 + back_s * 2 * math.pi
            s_.location = (math.cos(aa) * ring_r, 0.0, 1.30 + math.sin(aa) * ring_r)
            show(s_, (1 - k / len(TRAIL)) * 0.9 * ring_on)
    else:
        show(HEADB, 0)
        for s_ in TRAIL: show(s_, 0)

    # the post that comes back, lit, and lands in the hand
    if in_payof:
        p = prog(t, S_PAYOFF + 0.45, 2.2)
        if p < 1:
            ang = -math.pi / 2 + p * 2 * math.pi
            HERO.location = (math.cos(ang) * 0.80, 0.0, 1.30 + math.sin(ang) * 0.80)
            HERO.rotation_euler = (0, 0.9 * p, 0)
            show(HERO, 1.0)
        else:
            hw = hand_world('R')
            bob = 0.016 * math.sin((t - bt(50.6)) * 3.0)
            HERO.location = (hw.x, hw.y - 0.10, hw.z + bob)
            HERO.rotation_euler = (0, 0, 0)
            show(HERO, 1.0 + 0.05 * (1 - prog(t, bt(50.6), 0.4)))
    else:
        show(HERO, 0)

    # ---------- act 4: the grid ----------------------------------------------
    in_grid = S_STAKE - 0.4 <= t < S_REVEAL + 0.3
    for i, g in enumerate(GRID):
        if not in_grid: show(g, 0); continue
        t0 = S_STAKE + 0.35 + i * 0.038
        k = back(prog(t, t0, 0.42))
        alive = i in SURV
        die = 0.0 if alive else prog(t, bt(33.2) + 0.5 * random.Random(i).random(), 0.75)
        collapse = prog(t, bt(35.4), 0.8)                # they pull toward the panel on the drop
        s = max(0.0, k * (1 - 0.72 * die) * (1 - collapse))
        if alive: s *= 1 + 0.22 * eo(prog(t, bt(33.2), 0.7))
        base = ((i % GCOLS - (GCOLS - 1) / 2) * 0.30, 1.1, 1.95 - (i // GCOLS) * 0.33)
        g.location = vlerp(base, (0, 0.6, 1.3), collapse)
        show(g, s)
        for ch in g.children:
            if ch.data and ch.data.materials:
                ch.data.materials[0] = M['violet2'] if (alive and t > bt(33.0)) else (
                    M['ink'] if ch is g.children[0] else (M['dimcard'] if die > 0.35 else M['frameoff']))

    # ---------- act 5: the report panel --------------------------------------
    in_pan = S_REVEAL - 0.25 <= t < S_PAYOFF - 0.15
    if in_pan:
        rise = eo(prog(t, S_REVEAL - 0.1, 0.75))
        PAN.location = (0, 0.55, 0.52 + 0.76 * rise)
        PAN.rotation_euler = (0, 0, math.radians(-10 + 10 * rise))
        show(PAN, rise)
        for i, bar in enumerate(BARS):
            f = BAR_FRAC[i] * eo(prog(t, S_REVEAL + 0.75 + i * 0.16, 0.55))
            w = bar['w'] * f
            bar.scale = (max(0.0001, w / 2), bar['bs'][1], bar['bs'][2])
            bar.location = (bar['x0'] + w / 2, -0.026, -0.035 - i * 0.082)
        d = eo(prog(t, S_REVEAL + 0.55, 0.9))
        show(DIAL, (d, d, 1.0)); show(DIAL_BG, 1.0)
        show(PILL, back(prog(t, S_REVEAL + 1.5, 0.4)))
    else:
        show(PAN, 0)

    # ---------- act 7: everything settles, the stage opens for the lockup -----
    if t >= S_END:
        k = eo(prog(t, S_END, 1.0))
        show(RING, (1.04 + 0.025 * math.sin(t * 1.1), 1.04, 1.0))
        emit_of(M['ringmat']).default_value = 0.35 + 3.0 * k
        for s_ in TRAIL: show(s_, 0)          # the trail is spent once the circle closes
        show(HEADB, 0)
        hw = hand_world('R')
        lift = eo(prog(t, S_END + 0.15, 0.9))
        HERO.location = (hw.x + 0.02, hw.y - 0.12, hw.z + 0.10 + 0.22 * lift
                         + 0.012 * math.sin((t - S_END) * 2.4))
        HERO.rotation_euler = (0, 0.10 * math.sin((t - S_END) * 1.3), 0)
        show(HERO, 1.0 + 0.10 * lift)

for f in range(F0, F1 + 1):
    t = (f - 1) / FPS
    sc.frame_set(f); pose(t)
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
