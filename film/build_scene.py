"""The Last Lamplighter - an original 11 s Blender short, built entirely in code.

  python build_scene.py --save scene.blend
  python build_scene.py --frames 1,80,240 --out stills/ --scale 50
  python build_scene.py --range 1-264 --out frames/        (skips finished frames)
Needs: pip install bpy   (or run with: blender -b -P build_scene.py -- <args>)
"""
import bpy, math, random, sys, os, argparse
from mathutils import Vector as V, Matrix, Quaternion, noise
import addon_utils
addon_utils.enable("cycles")

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--save"); ap.add_argument("--frames"); ap.add_argument("--range")
ap.add_argument("--out", default="frames"); ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--samples", type=int, default=32)
A = ap.parse_args(argv)

FPS, END = 24, 264
LAND, RAISE, IGNITE = 152, 172, 188          # story beats (frames)
CORE = V((0, 0, 8.3))
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.frame_start, S.frame_end, S.render.fps = 1, END, FPS

# ---------------------------------------------------------------- helpers
def smooth(a, b, x):
    t = max(0, min(1, (x-a)/(b-a))); return t*t*(3-2*t)
def mix(a, b, t): return a+(b-a)*t
def spline(keys, f):
    """Smooth path through (frame, vector) keys."""
    if f <= keys[0][0]: return V(keys[0][1])
    if f >= keys[-1][0]: return V(keys[-1][1])
    i = max(k for k in range(len(keys)-1) if keys[k][0] <= f)
    t0, p0 = keys[i]; t1, p1 = keys[i+1]; p0, p1 = V(p0), V(p1)
    def tan(k):
        if k in (0, len(keys)-1): return V((0, 0, 0)) if k else (V(keys[1][1])-V(keys[0][1]))/(keys[1][0]-keys[0][0])
        return (V(keys[k+1][1])-V(keys[k-1][1]))/(keys[k+1][0]-keys[k-1][0])
    h = t1-t0; t = (f-t0)/h
    return (2*t**3-3*t*t+1)*p0+(t**3-2*t*t+t)*h*tan(i)+(3*t*t-2*t**3)*p1+(t**3-t*t)*h*tan(i+1)

FOG = (0.030, 0.060, 0.125, 1)
def material(name, col, rough=.6, metal=0, emit=0, ecol=None, fog=True, bump=0, bscale=6, vary=0, sheen=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]; out = n["Material Output"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*(ecol or col), 1)
    b.inputs["Emission Strength"].default_value = emit
    b.inputs["Sheen Weight"].default_value = sheen
    if bump or vary:
        tc = n.new("ShaderNodeTexCoord"); t = n.new("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = bscale; t.inputs["Detail"].default_value = 6
        l.new(tc.outputs["Object"], t.inputs["Vector"])
        if bump:
            u = n.new("ShaderNodeBump"); u.inputs["Strength"].default_value = bump; u.inputs["Distance"].default_value = .08
            l.new(t.outputs["Fac"], u.inputs["Height"]); l.new(u.outputs["Normal"], b.inputs["Normal"])
        if vary:
            r = n.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65
            r.color_ramp.elements[0].color = (*[c*(1-vary) for c in col], 1); r.color_ramp.elements[1].color = (*[min(1, c*(1+vary)) for c in col], 1)
            l.new(t.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"])
    if fog:   # cheap distance haze instead of a slow volume
        c = n.new("ShaderNodeCameraData"); mr = n.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 28; mr.inputs["From Max"].default_value = 190; mr.inputs["To Max"].default_value = .93
        e = n.new("ShaderNodeEmission"); e.inputs["Color"].default_value = FOG; e.inputs["Strength"].default_value = 1
        x = n.new("ShaderNodeMixShader")
        l.new(c.outputs["View Distance"], mr.inputs["Value"]); l.new(mr.outputs["Result"], x.inputs["Fac"])
        l.new(b.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs["Surface"])
    return m

def finish(o, name, mat, parent=None, smooth_=True, bevel=0):
    o.name = name; o.data.materials.append(mat)
    if smooth_:
        for p in o.data.polygons: p.use_smooth = True
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL"); b.width = bevel; b.segments = 3; b.limit_method = "ANGLE"
    if parent: o.parent = parent
    return o
def sphere(name, mat, loc, r=1, scale=(1, 1, 1), parent=None, seg=40):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg//2)
    o = bpy.context.object; o.scale = scale; return finish(o, name, mat, parent)
def cyl(name, mat, loc, r, h, r2=None, parent=None, rot=(0, 0, 0), v=48, bevel=.02):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=h, location=loc, rotation=rot, vertices=v)
    o = bpy.context.object; finish(o, name, mat, parent, True, bevel)
    o.modifiers.new("EdgeSplit", "EDGE_SPLIT").split_angle = math.radians(40); return o
def torus(name, mat, loc, R, r, rot=(0, 0, 0), parent=None, flat=1):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=128, minor_segments=14, location=loc, rotation=rot)
    o = bpy.context.object; o.scale.z = flat; return finish(o, name, mat, parent)
def box(name, mat, loc, dim, rot=(0, 0, 0), parent=None, bevel=.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, parent, False, bevel)
def rod(name, mat, a, b, r, parent=None, r2=None):
    a, b = V(a), V(b); d = b-a
    return cyl(name, mat, (a+b)/2, r, d.length, r2, parent, d.to_track_quat("Z", "Y").to_euler(), 20, 0)
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); S.collection.objects.link(o); o.location = loc; o.parent = parent; o.empty_display_size = .3; return o
def mesh(name, verts, faces, mat, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o); return finish(o, name, mat, parent)

# ---------------------------------------------------------------- materials
STONE = material("Stone", (.13, .15, .19), .85, bump=.7, bscale=2.2, vary=.35)
STONE2 = material("Stone inlay", (.07, .10, .14), .55, bump=.3, bscale=5, vary=.2)
BRASS = material("Aged brass", (.62, .36, .12), .30, 1, bump=.12, bscale=9, vary=.3)
COPPER = material("Verdigris", (.10, .33, .29), .6, .5, bump=.4, bscale=7, vary=.4)
IRON = material("Iron", (.045, .05, .06), .45, .9)
CLOUD = material("Cloud", (.55, .63, .80), 1, bump=.5, bscale=1.2)
ROCK = material("Rock", (.07, .085, .12), .95, bump=1, bscale=1.2, vary=.4)
COAT = material("Teal oilcloth", (.02, .17, .19), .5, sheen=.4, bump=.12, bscale=14)
HOOD = material("Hood", (.015, .11, .13), .6, sheen=.4)
SCARF = material("Marigold scarf", (.95, .36, .03), .8, sheen=.6, emit=.12)
CLOTH = material("Wing cloth", (.88, .70, .47), .75, emit=.05, sheen=.3)
LEATHER = material("Leather", (.12, .045, .02), .6)
FACE = material("Face glass", (.01, .012, .016), .12)
EYE = material("Eyes", (1, .78, .42), emit=9, ecol=(1, .68, .28), fog=False)
FLAME = material("Lantern flame", (1, .6, .2), emit=26, ecol=(1, .50, .14), fog=False)
WINDOW = material("Window", (1, .6, .25), emit=5, ecol=(1, .5, .16), fog=False)
SUN = material("Core", (.10, .08, .07), .5, emit=.02, ecol=(1, .30, .045), fog=False, bump=.6, bscale=3)
MOON = material("Moon", (.8, .87, 1), 1, emit=.62, ecol=(.62, .76, 1), fog=False)
P1, P2, P3 = (material("Planet rust", (.50, .13, .06), .45, bump=.2, vary=.4), material("Planet jade", (.05, .34, .27), .35, bump=.2, vary=.4), material("Planet ivory", (.75, .66, .50), .4, bump=.2, vary=.2))

# moon craters modulate its glow
n, l = MOON.node_tree.nodes, MOON.node_tree.links
tc, t, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
t.inputs["Scale"].default_value = .075; t.inputs["Detail"].default_value = 5
r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .40, .60
r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.22, .34, .60, 1), (.80, .90, 1, 1)
l.new(tc.outputs["Object"], t.inputs["Vector"]); l.new(t.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], n["Principled BSDF"].inputs["Emission Color"])

# ---------------------------------------------------------------- 1. SET
cyl("Terrace", STONE, (0, 0, -.5), 10, 1, v=96, bevel=.12)
cyl("Terrace lip", STONE2, (0, 0, -1.2), 9.3, .5, v=96)
cyl("Column", STONE, (0, 0, -21.4), 5.4, 40, 8.2, v=40)
for i, (R, w) in enumerate([(9.2, .10), (6.4, .07), (3.1, .07)]): torus(f"Floor inlay {i}", BRASS, (0, 0, .0), R, w, flat=.3)
for i in range(24):
    a = i*math.tau/24; box(f"Hour mark {i}", BRASS if i % 6 == 0 else STONE2, (7.8*math.cos(a), 7.8*math.sin(a), .01), (1.9 if i % 6 == 0 else 1.1, .14, .05), (0, 0, a))
for i in range(36):       # balustrade, open at the front where the hero lands
    a = i*math.tau/36
    if abs((a-math.radians(270)+math.pi) % math.tau-math.pi) < math.radians(48): continue
    x, y = 9.6*math.cos(a), 9.6*math.sin(a)
    cyl(f"Post {i}", STONE, (x, y, .45), .15, .9, .10, v=12)
    b = a+math.tau/36
    if abs((b-math.radians(270)+math.pi) % math.tau-math.pi) >= math.radians(48): rod(f"Rail {i}", BRASS, (x, y, .92), (9.6*math.cos(b), 9.6*math.sin(b), .92), .055)
for k, z, r1, r2, h in [(0, .25, 2.6, 2.4, .5), (1, .7, 1.9, 1.7, .4), (2, 1.2, 1.2, .7, .7)]: cyl(f"Pedestal {k}", STONE if k < 2 else COPPER, (0, 0, z), r1, h, r2)
cyl("Stem", BRASS, (0, 0, 4.0), .28, 5.4, .2)
for z in (2, 3.4, 4.8, 6.2): torus(f"Stem collar {z}", COPPER, (0, 0, z), .33, .11)
torus("Meridian ring", COPPER, CORE, 8, .26, (math.pi/2, 0, 0))
torus("Meridian trim", BRASS, CORE, 7.74, .06, (math.pi/2, 0, 0))
for i in range(48):
    a = i*math.tau/48; d = V((math.cos(a), 0, math.sin(a))); rod(f"Degree {i}", BRASS, CORE+d*7.72, CORE+d*(7.25 if i % 4 == 0 else 7.5), .035)
for s in (-1, 1): rod(f"Brace {s}", IRON, (s*3.1, 0, 0), CORE+V((s*4.7, 0, -6.45)), .17)
core = sphere("Sun core", SUN, CORE, 1.25, seg=64)
for i in range(6): torus(f"Core cage {i}", BRASS, CORE, 1.55, .045, (math.pi/2, 0, i*math.pi/6))
torus("Core equator", BRASS, CORE, 1.56, .08)
rings = []
for i, (R, tilt, pr, mat, spd) in enumerate([(2.5, (.35, .2, 0), .34, P1, 1.5), (3.5, (-.45, .3, 1), .50, P2, -1.0), (4.5, (.25, -.55, 2), .42, P3, .7)]):
    g = empty(f"Orbit {i}", CORE); g.rotation_euler = tilt; sp = empty(f"Spin {i}", parent=g)
    torus(f"Orbit ring {i}", BRASS, (0, 0, 0), R, .075, parent=g)
    for q in range(0, 360, 15): box(f"Tooth {i}-{q}", BRASS, (R*math.cos(math.radians(q)), R*math.sin(math.radians(q)), 0), (.26, .06, .2), (0, 0, math.radians(q)), sp, 0)
    sphere(f"Planet {i}", mat, (R, 0, 0), pr, parent=sp); torus(f"Planet band {i}", BRASS, (R, 0, 0), pr*1.35, .035, (.5, .3, 0), sp)
    sphere(f"Counterweight {i}", BRASS, (-R, 0, 0), pr*.45, parent=sp); rings.append((sp, spd, i*2.1))

# sea of clouds: one displaced sheet
N, W = 230, 420; vs = []
for j in range(N):
    for i in range(N):
        u, w = (i/(N-1)*2-1), j/(N-1); x = W/2*u*abs(u)**.5; y = -55+w*w*330
        z = -13+7.5*abs(noise.noise((x*.035, y*.035, 3)))*2+3.2*abs(noise.noise((x*.10, y*.10, 9)))*2+1.1*abs(noise.noise((x*.28, y*.28, 5)))*2
        vs.append((x, y, z-7*math.exp(-(x*x+y*y)/260)))
clouds = mesh("Cloud sea", vs, [(j*N+i, j*N+i+1, (j+1)*N+i+1, (j+1)*N+i) for j in range(N-1) for i in range(N-1)], CLOUD)
# distant spires with a few lit windows
for k, (x, y, h, r0) in enumerate([(-46, 62, 21, 7), (-66, 105, 34, 11), (38, 74, 17, 6), (62, 98, 31, 10), (92, 150, 44, 15), (-112, 160, 40, 16), (24, 150, 20, 8)]):
    vv, ff, seg, lay = [], [], 18, 16
    for q in range(lay+1):
        zz = -22+(h+22)*q/lay; rr = r0*(1-.86*(q/lay)**.8)
        for p in range(seg):
            a = p*math.tau/seg; d = 1+.45*noise.noise((math.cos(a)*1.6+k*7, math.sin(a)*1.6, zz*.13)); vv.append((x+rr*d*math.cos(a), y+rr*d*math.sin(a), zz))
    for q in range(lay):
        for p in range(seg): ff.append((q*seg+p, q*seg+(p+1) % seg, (q+1)*seg+(p+1) % seg, (q+1)*seg+p))
    ff.append(tuple(lay*seg+p for p in range(seg))); mesh(f"Spire {k}", vv, ff, ROCK)
    cyl(f"Spire tower {k}", ROCK, (x, y, h+1.6), r0*.16, 4, r0*.13, v=10); cyl(f"Spire roof {k}", COPPER, (x, y, h+4.8), r0*.24, 2.6, .02, v=10)
    for q in range(3): box(f"Spire window {k}-{q}", WINDOW, (x+(q-1)*r0*.07, y-r0*.16, h+1+q*.7), (.32, .1, .6), bevel=0)
sphere("Moon", MOON, (-34, 235, 74), 25, seg=64)

# ---------------------------------------------------------------- 2. CHARACTER: Pip, the lamplighter
root = empty("Pip"); body = empty("Pip body", (0, 0, .95), root)       # faces +Y, about 1.75 m tall
prof = [(0, -.50), (.47, -.50), (.50, -.45), (.45, -.2), (.37, .1), (.27, .36), (.14, .47), (0, .5)]
sg = 40; vv = [(r_*math.cos(p*math.tau/sg)*(1+.035*math.cos(p*math.tau/sg*8)*(z < -.1)), r_*math.sin(p*math.tau/sg)*(1+.035*math.cos(p*math.tau/sg*8)*(z < -.1)), z) for r_, z in prof for p in range(sg)]
coat = mesh("Coat", vv, [(q*sg+p, q*sg+(p+1) % sg, (q+1)*sg+(p+1) % sg, (q+1)*sg+p) for q in range(len(prof)-1) for p in range(sg)], COAT, body); coat.modifiers.new("Subsurf", "SUBSURF").render_levels = 2
torus("Hem", BRASS, (0, 0, -.48), .485, .02, parent=body)
for z in (.12, -.06, -.24): sphere(f"Button {z}", BRASS, (0, .375-(z*.22), z), .032, parent=body, seg=16)
rod("Strap", LEATHER, (-.27, .22, .28), (.34, .32, -.22), .028, body)
box("Satchel", LEATHER, (.42, .1, -.26), (.16, .30, .24), (0, .15, 0), body, .04)
head = empty("Head", (0, 0, .47), body)
sphere("Hood shell", HOOD, (0, -.03, .24), .36, (1, 1, 1.02), head)
cyl("Hood tip", HOOD, (0, -.20, .56), .19, .5, .015, head, (.75, 0, 0), 24)
torus("Hood rim", BRASS, (0, .25, .22), .255, .033, (math.pi/2, 0, 0), head)
sphere("Face", FACE, (0, .17, .22), .25, (1, .8, 1), head)
eyes = [sphere(f"Eye {s}", EYE, (s*.092, .362, .235), .042, (1, .4, 1.45), head, 20) for s in (-1, 1)]
torus("Scarf wrap", SCARF, (0, .0, .01), .235, .085, (.06, 0, 0), head)
legs, arms = [], []
for s in (-1, 1):
    g = empty(f"Hip {s}", (s*.17, 0, -.42), body); rod(f"Leg {s}", LEATHER, (0, 0, .05), (0, 0, -.40), .085, g); sphere(f"Boot {s}", LEATHER, (0, .07, -.44), .13, (.95, 1.5, .72), g, 24); legs.append(g)
    g = empty(f"Shoulder {s}", (s*.27, .02, .27), body); rod(f"Sleeve {s}", COAT, (0, 0, .03), (0, 0, -.48), .085, g, .115); torus(f"Cuff {s}", BRASS, (0, 0, -.47), .105, .02, parent=g); sphere(f"Mitt {s}", LEATHER, (0, 0, -.54), .095, parent=g, seg=20); arms.append(g)
lamp = empty("Lantern", (0, 0, -.60), arms[1])
torus("Lantern handle", BRASS, (0, 0, -.06), .10, .014, (math.pi/2, 0, 0), lamp); cyl("Lantern cap", BRASS, (0, 0, -.18), .12, .09, .04, lamp, v=8); cyl("Lantern base", BRASS, (0, 0, -.45), .12, .05, parent=lamp, v=8)
for i in range(4): a = i*math.pi/2+.4; rod(f"Lantern bar {i}", BRASS, (.10*math.cos(a), .10*math.sin(a), -.44), (.10*math.cos(a), .10*math.sin(a), -.2), .010, lamp)
flame = sphere("Flame", FLAME, (0, 0, -.33), .065, (1, 1, 1.4), lamp, 20)
ld = bpy.data.lights.new("Lantern light", "POINT"); ld.color = (1, .55, .22); ld.shadow_soft_size = .13; ll = bpy.data.objects.new("Lantern light", ld); S.collection.objects.link(ll); ll.parent = lamp; ll.location = (0, .0, -.33)
flame.visible_shadow = False
# wings: three hinged cloth panels a side, so they can fan shut
wings = []
for s in (-1, 1):
    w = empty(f"Wing {s}", (s*.12, -.26, .24), body); panels = []
    tips = [(1.62, .42), (1.58, .02), (1.28, -.36), (.82, -.62)]
    for p in range(3):
        g = empty(f"Wing panel {s}-{p}", parent=w); a, b = tips[p], tips[p+1]; M = 8; vv, ff = [], []
        for q in range(M+1):
            for c in range(M+1):
                u, k = q/M, c/M; e = V((mix(a[0], b[0], k), 0, mix(a[1], b[1], k)))*(1-.16*math.sin(k*math.pi)); vv.append((s*e.x*u, -.16*math.sin(u*math.pi*.8)-.05*math.sin(k*math.pi)*u, e.z*u))
        for q in range(M):
            for c in range(M): ff.append((q*(M+1)+c, q*(M+1)+c+1, (q+1)*(M+1)+c+1, (q+1)*(M+1)+c))
        mesh(f"Wing cloth {s}-{p}", vv, ff, CLOTH, g)
        pts = [V((s*a[0]*u, -.16*math.sin(u*math.pi*.8)-.012, a[1]*u)) for u in [z/5 for z in range(6)]]
        for q in range(5): rod(f"Wing rib {s}-{p}-{q}", BRASS, pts[q], pts[q+1], .019, g)
        panels.append(g)
    wings.append((s, w, panels))
# scarf tail: a ribbon whose shape is keyed every frame
SC = 16
tail = mesh("Scarf tail", [(sd*.09, 0, -i*.1) for i in range(SC) for sd in (-1, 1)], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(SC-1)], SCARF)
so = tail.modifiers.new("Thick", "SOLIDIFY"); so.thickness = .025; tail.modifiers.new("Subsurf", "SUBSURF").render_levels = 2

# ---------------------------------------------------------------- 3. LIGHTING
w = bpy.data.worlds.new("Night"); S.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
bg = n["Background"]; tc = n.new("ShaderNodeTexCoord"); sx = n.new("ShaderNodeSeparateXYZ"); g = n.new("ShaderNodeValToRGB"); st = n.new("ShaderNodeTexVoronoi"); sr = n.new("ShaderNodeValToRGB"); ad = n.new("ShaderNodeMixRGB"); ad.blend_type = "ADD"; ad.inputs[0].default_value = 1
e = g.color_ramp.elements; e[0].position, e[0].color = .0, (.045, .085, .16, 1); e[1].position, e[1].color = .55, (.004, .009, .030, 1); x = e.new(.16); x.color = (.020, .045, .105, 1)
st.inputs["Scale"].default_value = 130; e = sr.color_ramp.elements; e[0].position, e[0].color = .022, (1.3, 1.4, 1.7, 1); e[1].position, e[1].color = .06, (0, 0, 0, 1)
l.new(tc.outputs["Generated"], sx.inputs[0]); l.new(sx.outputs["Z"], g.inputs[0]); l.new(tc.outputs["Generated"], st.inputs["Vector"]); l.new(st.outputs["Distance"], sr.inputs[0]); l.new(g.outputs[0], ad.inputs[1]); l.new(sr.outputs[0], ad.inputs[2]); l.new(ad.outputs[0], bg.inputs["Color"])
def light(name, kind, loc, target, energy, col, size):
    d = bpy.data.lights.new(name, kind); d.energy = energy; d.color = col
    if kind == "SUN": d.angle = size
    elif kind == "AREA": d.size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (V(target)-V(loc)).to_track_quat("-Z", "Y").to_euler(); return o
light("Moonlight", "SUN", (-34, 235, 74), CORE, 2.6, (.50, .68, 1), .03)
light("Cool fill", "AREA", (22, -26, 20), (0, 0, 4), 1500, (.35, .52, 1), 16)
sunlight = light("Core light", "POINT", CORE, (0, 0, 0), 0, (1, .56, .22), 1.3); core.visible_shadow = False
glow = [light(f"Terrace lamp {i}", "POINT", (8.9*math.cos(a), 8.9*math.sin(a), 1.35), (0, 0, 0), 28, (1, .5, .2), .12) for i, a in enumerate(map(math.radians, (215, 325, 20, 160)))]
for i, o in enumerate(glow): cyl(f"Lamp post {i}", IRON, (o.location.x, o.location.y, .6), .06, 1.2, v=12); sphere(f"Lamp bulb {i}", WINDOW, o.location, .10, seg=20).visible_shadow = False

# ---------------------------------------------------------------- 4. ANIMATION + CAMERA
FLY = [(1, (-31, 40, 21)), (45, (-15, 17, 13.6)), (82, (-6.15, 0, 9.0)), (108, (-4.6, -8.2, 6.0)), (130, (-.4, -11.0, 3.1)), (LAND, (1.5, -7.2, 0))]
CAM = [(1, (3, -31, 5.5)), (45, (-1.5, -25, 7.0)), (82, (-8.8, -11.5, 8.0)), (106, (-9.6, -14.6, 5.6)), (132, (-3.0, -18.2, 3.2)), (160, (3.0, -13.6, 1.5)), (188, (4.2, -14.2, 1.0)), (212, (4.2, -14.0, 1.0)), (264, (3.9, -12.5, 1.0))]
AIM = [(1, (-3, 0, 9.0)), (45, (-6, 5, 9.6)), (82, (-6.0, 0, 8.9)), (106, (-4.4, -7.4, 6.1)), (132, (0, -9.8, 3.2)), (160, (1.2, -6.2, 2.4)), (188, (.7, -4, 3.75)), (212, (.7, -4, 3.7)), (264, (.75, -3, 3.3))]
LENS = [(1, (24, 0, 0)), (82, (32, 0, 0)), (132, (34, 0, 0)), (188, (23, 0, 0)), (264, (23, 0, 0))]
cd = bpy.data.cameras.new("Camera"); cam = bpy.data.objects.new("Camera", cd); S.collection.objects.link(cam); S.camera = cam; cd.clip_end = 900
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2
def key(o, *paths, f): [o.keyframe_insert(p, frame=f) for p in paths]
for o in (root, body, head, cam, *legs, *arms): o.rotation_mode = "QUATERNION"
E_ = lambda x=0, y=0, z=0: Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(x, 4, "X")
roll = 0; hist = []; ang = [p for _, _, p in rings]; pq = {}
def setq(o, m):
    q = m.to_quaternion()
    if o.name in pq and pq[o.name].dot(q) < 0: q = -q
    pq[o.name] = q.copy(); o.rotation_quaternion = q
tail.shape_key_add(name="Basis"); yaw = None
for f in range(1, END+1):
    pos = spline(FLY, f); vel = spline(FLY, f+1)-spline(FLY, f-1)
    up = smooth(LAND-20, LAND-1, f)                       # 0 gliding, 1 standing
    if vel.length > .03 and f < LAND-3:
        ny = math.atan2(-vel.x, vel.y); yaw = ny if yaw is None else yaw+((ny-yaw+math.pi) % math.tau-math.pi)*.5
    face = math.atan2(-(CORE.x-pos.x), CORE.y-pos.y)
    if f > LAND-14: yaw += ((face+.30-yaw+math.pi) % math.tau-math.pi)*.14
    v2 = spline(FLY, min(f+6, LAND))-spline(FLY, min(f+4, LAND-2)); turn = 0
    if v2.length > .02 and vel.length > .02: turn = (math.atan2(-v2.x, v2.y)-math.atan2(-vel.x, vel.y)+math.pi) % math.tau-math.pi
    roll = mix(roll, max(-.75, min(.75, -turn*1.9))*(1-up), .14)
    bob = .10*math.sin(f*.16)*(1-up)
    squash = math.exp(-((f-LAND-3)/4)**2)*.17
    spin = smooth(IGNITE+26, IGNITE+50, f)           # payoff: turns to share the moment
    root.location = pos+V((0, 0, bob)); setq(root, E_(z=yaw-2.15*spin))
    pitch = -1.12*(1-up)+.22*math.exp(-((f-LAND+7)/6)**2)
    body.location = (0, 0, .95-squash); setq(body, E_(y=roll) @ E_(x=pitch-squash*1.2)); body.scale = (1+squash*.35, 1+squash*.35, 1-squash*.5)
    look = smooth(LAND+4, RAISE, f); setq(head, E_(z=-.95*smooth(IGNITE+22, IGNITE+42, f), x=.80*(1-up)+.42*look*(1-spin)))
    setq(legs[0], E_(x=mix(-.25+.10*math.sin(f*.2), squash*1.6, up))); setq(legs[1], E_(x=mix(-.12-.10*math.sin(f*.2), squash*1.6, up)))
    lift = smooth(RAISE-8, RAISE+8, f)*(1-.62*spin); flinch = smooth(IGNITE, IGNITE+7, f)
    setq(arms[0], E_(y=(.30+.5*(1-up)+.5*flinch), x=mix(-.4, .1, up)))
    setq(arms[1], E_(y=-mix(.30, 2.55, lift), x=mix(mix(.75, .25, up), .1, lift)))
    lamp.rotation_euler = (-mix(mix(-.2, .25, up), .1, lift)+.10*math.sin(f*.23), mix(.3*up, 2.55, lift)+.08*math.sin(f*.17), 0)
    shut = smooth(LAND-1, LAND+14, f); flap = .16*math.sin(f*.21)*(1-up)+.5*math.exp(-((f-LAND+9)/6)**2)
    for s, wg, ps in wings:
        wg.rotation_euler = (0, s*(.55*shut), -s*(.12+flap+shut*.75)); wg.scale = (mix(1, .62, shut),)*3; key(wg, "rotation_euler", "scale", f=f)
        for i, p in enumerate(ps): p.rotation_euler = (0, s*shut*(.95-.36*i), 0); key(p, "rotation_euler", f=f)
    blink = 1-.9*math.exp(-((f-247)/1.6)**2)-.9*math.exp(-((f-62)/1.6)**2)-.9*math.exp(-((f-116)/1.6)**2)
    for e_ in eyes: e_.scale = (1, .4, 1.45*blink); key(e_, "scale", f=f)
    key(root, "location", "rotation_quaternion", f=f); key(body, "location", "rotation_quaternion", "scale", f=f); key(lamp, "rotation_euler", f=f)
    for o in (head, *legs, *arms): key(o, "rotation_quaternion", f=f)
    # scarf trails the neck's own path, then hangs and flutters in the wind
    neck = root.matrix_basis.copy(); neck = Matrix.Translation(root.location) @ E_(z=yaw-2.15*spin) @ Matrix.Translation(body.location) @ E_(y=roll) @ E_(x=pitch)
    base = neck @ V((-.06, -.24, .46)); side = (neck.to_3x3() @ V((1, 0, 0))).normalized()
    back = (-vel.normalized() if vel.length > .02 else V((0, 0, 0)))*(1-up)
    wind = V((-.72, -.38, -.50))*up; d0 = (back+wind+V((0, 0, .02))).normalized()
    sk = tail.shape_key_add(name=f"f{f}", from_mix=False)
    for i in range(SC):
        k = i/(SC-1); L = 1.7*k; wob = V((math.sin(f*.33-k*7)*.10, 0, math.sin(f*.27-k*6+1)*.17))*k
        c = base+d0*L+wob+V((0, 0, -.30*k*k*up)); c.z = max(c.z, .06)
        for j, sd in enumerate((-1, 1)): sk.data[2*i+j].co = c+side*sd*(.10+.03*k)
    for ff_, v_ in ((f-1, 0), (f, 1), (f+1, float(f == END))): sk.value = v_; sk.keyframe_insert("value", frame=ff_)
    # story lighting
    ig = smooth(IGNITE, IGNITE+16, f); pop = math.exp(-((f-IGNITE-9)/6)**2)
    SUN.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .02+2.6*ig+3*pop
    SUN.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    sunlight.data.energy = 5200*ig+3600*pop; sunlight.data.keyframe_insert("energy", frame=f)
    ld.energy = (48+5*math.sin(f*.9)+4*math.sin(f*1.7))*(1+.8*lift*(1-ig)); ld.keyframe_insert("energy", frame=f)
    for i, (sp, spd, _) in enumerate(rings):
        ang[i] += spd*(.004+.030*smooth(IGNITE+2, IGNITE+40, f)); sp.rotation_euler = (0, 0, ang[i]); key(sp, "rotation_euler", f=f)
    # camera
    c, a = spline(CAM, f), spline(AIM, f); shake = .05*pop
    c += V((.03*math.sin(f*.07)+shake*math.sin(f*2.3), 0, .03*math.sin(f*.09+1)+shake*math.sin(f*2.9)))
    cam.location = c; setq(cam, (a-c).to_track_quat("-Z", "Y").to_matrix().to_4x4()); cd.lens = spline(LENS, f).x
    cd.dof.focus_distance = max(4, mix((CORE-c).length, (pos+V((0, 0, 1))-c).length, smooth(40, 80, f)))
    key(cam, "location", "rotation_quaternion", f=f); cd.keyframe_insert("lens", frame=f); cd.dof.keyframe_insert("focus_distance", frame=f)

# ---------------------------------------------------------------- render
S.render.engine = "CYCLES"; C = S.cycles
C.samples = A.samples; C.use_adaptive_sampling = True; C.adaptive_threshold = .04; C.use_denoising = True
C.max_bounces = 4; C.diffuse_bounces = 2; C.glossy_bounces = 2; C.sample_clamp_indirect = 3; C.caustics_reflective = C.caustics_refractive = False
S.render.use_persistent_data = True; S.render.use_motion_blur = True; S.render.motion_blur_shutter = .35
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1280, 720, A.scale   # --scale 150 for 1080p
S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .55
if A.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save), compress=True)
todo = [int(x) for x in A.frames.split(",")] if A.frames else []
if A.range: a, b = map(int, A.range.split("-")); todo = range(a, b+1)
for f in todo:
    p = os.path.abspath(f"{A.out}/{f:04d}.png")
    if os.path.exists(p) and A.range: continue
    S.frame_set(f); S.render.filepath = p; bpy.ops.render.render(write_still=True)
