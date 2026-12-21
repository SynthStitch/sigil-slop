# Chrome lattice: long blades, oval openings and thorn spikes (traced from a reference poster),
# dark glossy chrome rendered on transparent film for compositing (see lattice_post.py).
#   blender -b --factory-startup --python cyberlattice.py -- WIDTH HEIGHT SEED OUT.png [SAMPLES]
import bpy, math, random, sys, os
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:]
W, H, SEED, OUT = int(argv[0]), int(argv[1]), int(argv[2]), argv[3]
SAMPLES = int(argv[4]) if len(argv) > 4 else 200
ASPECT = W / H
LANDSCAPE = ASPECT > 1.0
rng = random.Random(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
HX, HY = ASPECT, 1.0
SC = 0.95 if not LANDSCAPE else 0.85     # cluster scale (frame height = 2)
TH = 0.05

def snake(p, theta, L, amp, freq, phase, curl=0.0, n=200):
    """Sinuous stroke: curvature = amp*sin(...) plus a tightening hook at the end."""
    pts, ths = [], []
    p = Vector((p[0], p[1], 0)); ds = L / n
    for i in range(n + 1):
        t = i / n
        pts.append(p.copy()); ths.append(theta)
        theta += (amp * math.sin(2 * math.pi * freq * t + phase) + curl * t ** 3) * ds / max(L, 1e-3)
        p += Vector((math.cos(theta), math.sin(theta), 0)) * ds
    return pts, ths

def width(a, b, t):
    peak = (a / (a + b)) ** a * (b / (a + b)) ** b if a + b > 0 else 1
    return (t ** a) * ((1 - t) ** b) / peak

def arc(p0, p1, bulge, n=50):
    d = p1 - p0; nrm = Vector((-d.y, d.x, 0)).normalized()
    c = (p0 + p1) / 2 + nrm * bulge
    return [p0 * (1 - t) ** 2 + c * 2 * (1 - t) * t + p1 * t * t for t in (i / n for i in range(n + 1))]

lines, holes = [], []

def barbs(pts, ths, sc, density, size):
    """Tribal hooks: short crescents peeling off a stroke, curling back toward its tip."""
    n = len(pts)
    step = max(4, int(n * density))
    side = rng.choice((-1, 1))
    for k in range(step, n - step // 2, step):
        if rng.random() > 0.55:
            continue
        side = -side if rng.random() < 0.7 else side
        L = size * rng.uniform(0.9, 1.6)
        hp, _ = snake(pts[k], ths[k] + side * rng.uniform(0.6, 1.1), L, 0, 0, 0, curl=-side * rng.uniform(10, 16), n=60)
        lines.append((hp, 0.05, 1.2, sc * rng.uniform(0.6, 0.85)))

# ---- chrome lattice traced from the reference poster (10x10 grid units: u right, v down)
PW = 0.707                       # poster half-width when its height is 2
KX = 0.88 if HX < PW else 1.0      # narrower screens: squeeze sideways a little instead of cropping
XOFF = -(PW * KX - HX)           # keep the left edge (the bleed) aligned
def G(u, v):
    return Vector(((u / 10 - 0.5) * 2 * PW * KX + XOFF, (0.5 - v / 10) * 2, 0))
def spline(ctrl, per=40, closed=False):
    P = [G(*c) for c in ctrl]
    if closed:
        P = P[-1:] + P + P[:2]
    else:
        P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2] if not closed else out[0])
    # respace evenly along the curve (uneven spacing leaves ring-shaped notches)
    acc = [0.0]
    for p, q in zip(out, out[1:]):
        acc.append(acc[-1] + (q - p).length)
    step, res, j = 0.004, [], 0
    for k in range(int(acc[-1] / step) + 1):
        d = k * step
        while j < len(acc) - 2 and acc[j + 1] < d:
            j += 1
        f = (d - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)
        res.append(out[j].lerp(out[j + 1], min(max(f, 0), 1)))
    return res
def oval(cu, cv, ru, rv, ang, n=12, wob=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = 1 + wob * math.sin(3 * t + cu)
        x, y = ru * r * math.cos(t), rv * r * math.sin(t)
        pts.append((cu + x * math.cos(ang) - y * math.sin(ang), cv + x * math.sin(ang) + y * math.cos(ang)))
    return pts
J = lambda c: [(u + rng.uniform(-0.06, 0.06), v + rng.uniform(-0.06, 0.06)) for u, v in c]   # seed variation

NETWORK = os.environ.get("NETWORK")      # JSON from sigil_engine.py: strokes in scene units
def resample(P, step=0.004):
    acc = [0.0]
    for p, q in zip(P, P[1:]):
        acc.append(acc[-1] + (q - p).length)
    res, j = [], 0
    for k in range(int(acc[-1] / step) + 1):
        d = k * step
        while j < len(acc) - 2 and acc[j + 1] < d:
            j += 1
        f = (d - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)
        res.append(P[j].lerp(P[j + 1], min(max(f, 0), 1)))
    return res
if NETWORK:
    import json
    NSC = float(os.environ.get("NSC", "1.0"))
    for st in json.load(open(NETWORK)):
        P = [Vector((x, y, 0)) for x, y in st["pts"]]
        if len(P) > 1:
            lines.append((resample(P), 0, st["taper"], st["sc"] * NSC))
elif not LANDSCAPE:
    MAIN, WALL, SPIKE = 1.3, 1.15, 1.4
    def add(ctrl, sc, taper=0.0):
        lines.append((spline(J(ctrl)), 0, taper, sc))
    # Network traced from the poster: junction points, strokes between them; the openings are the gaps.
    X, J2, J3, J4 = (0.55, 3.75), (2.35, 5.05), (2.3, 7.0), (1.45, 8.6)
    T5, T7, N8 = (3.15, 4.85), (3.4, 7.05), (3.9, 9.3)
    add([(5.9, -0.4), (4.3, 0.95), (2.9, 2.0), (1.5, 3.0), X, (-0.6, 4.3)], MAIN)                         # blade A
    add([(8.9, -0.4), (7.5, 0.7), (6.6, 1.55), (5.6, 2.2), (4.5, 2.6), (4.05, 2.45), (3.9, 2.15), (4.0, 1.85)], MAIN, 1.0)  # blade B -> hook
    add([(4.5, 2.6), (3.6, 3.2), (3.25, 4.0), T5, (3.15, 6.0), T7, (3.75, 8.2), N8, (3.75, 10.5)], MAIN)    # trunk
    add([X, (-0.6, 3.1)], WALL)
    add([(2.55, 2.25), (3.15, 2.8), (3.5, 3.25)], WALL)                # bar joining blade A to the trunk                                        # X arm to the left edge
    add([X, (1.1, 4.6), J2, T5], WALL)                                 # closes the top opening
    add([J2, (2.7, 6.1), J3, (1.6, 7.8), J4], WALL)                   # long middle wall
    add([J3, (2.6, 6.85), T7], WALL)                                   # lower oval, top
    add([J4, (2.3, 8.5), (3.0, 8.2), (3.6, 7.8)], WALL)                # lower oval, bottom
    add([J4, (0.6, 8.75), (-0.6, 9.1)], WALL)                          # to the left edge
    # thorns
    add([(6.1, 2.05), (6.3, 2.7), (6.35, 3.5)], SPIKE, 1.25)
    add([N8, (4.6, 9.35), (5.6, 9.15)], SPIKE, 1.25)
    add([T7, (4.0, 7.15), (4.5, 6.95)], SPIKE * 0.8, 1.4)
    add([J4, (0.8, 9.25), (-0.4, 9.65)], SPIKE, 1.2)
else:
    # Landscape layout traced from the wide poster (20x10 grid units: u right, v down)
    def GL(u, v):
        return Vector(((u / 20 - 0.5) * 2 * HX, (0.5 - v / 10) * 2 * HY, 0))
    def addl(ctrl, sc, taper=0.0):
        ctrl = [(u * 0.5, v) for u, v in ctrl]          # spline() works in G-space; map via GL below
        pts = spline(J(ctrl))
        lines.append(([GL(*inv(p)) for p in pts], 0, taper, sc))
    def inv(p):        # G-space point back to (u10, v) then to the 20-wide grid
        u10 = (p.x - XOFF) / (2 * PW * KX) * 10 + 5
        v = (0.5 - p.y / 2) * 10
        return (u10 * 2, v)
    MAIN, WALL, SPIKE = 1.6, 1.25, 1.5
    def addo(cu, cv, ru, rv, ang, sc):
        pts = spline([(u * 0.5, v) for u, v in oval(cu, cv, ru * 1.13, rv * 1.18, ang, n=14, wob=0.05)], closed=True)
        lines.append(([GL(*inv(p)) for p in pts], 0, 0, sc))
    # oval openings packed edge to edge: touching walls melt into thick joints
    addo(4.3, 2.2, 1.35, 0.8, -0.15, WALL)
    addo(7.7, 0.25, 2.45, 0.85, 0.05, WALL)        # cut by the top edge
    addo(8.1, 3.4, 2.75, 0.6, -0.03, WALL)
    addo(12.45, 2.2, 2.3, 1.05, 0.12, WALL)
    addo(12.1, -0.15, 1.8, 0.8, 0.0, WALL)          # cut by the top edge
    addl([(-0.5, 3.9), (1.5, 3.8), (3.2, 2.95)], MAIN)                                  # long stroke from the left edge
    addl([(1.4, -0.4), (2.3, 0.9), (3.1, 1.6)], MAIN)                                   # stroke from the top-left
    addl([(14.4, 1.7), (16.0, 3.0), (18.0, 5.2), (20.6, 7.2)], MAIN)                    # blades to the right edge
    addl([(14.4, 3.3), (16.0, 4.9), (18.0, 6.7), (20.6, 9.0)], MAIN)
    addl([(0.9, 3.85), (0.45, 4.3), (0.15, 4.8)], SPIKE, 1.25)                          # thorns
    addl([(2.0, 3.75), (1.65, 4.6), (1.25, 5.5)], SPIKE, 1.25)
    addl([(17.0, 5.55), (15.0, 6.0), (13.0, 6.35)], SPIKE, 1.25)
    addl([(12.6, 3.3), (12.9, 4.1), (12.7, 4.9)], SPIKE * 0.8, 1.35)

def curve_object(name, lines, render=True):
    cd = bpy.data.curves.new(name, "CURVE"); cd.dimensions = "3D"
    for pl, a, b, sc in lines:
        s = cd.splines.new("POLY"); s.points.add(len(pl) - 1)
        n = len(pl) - 1
        for k, p in enumerate(pl):
            s.points[k].co = (p.x, p.y, 0, 1); s.points[k].radius = sc * width(a, b, k / n)
    ob = bpy.data.objects.new(name, cd); scene.collection.objects.link(ob)
    ob.hide_render = not render
    return ob

mat = bpy.data.materials.new("Silver"); mat.use_nodes = True
b = mat.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value = (0.4, 0.41, 0.43, 1)
b.inputs["Metallic"].default_value = 1.0
b.inputs["Roughness"].default_value = 0.03
SEED_ = SEED
def sock(node, name, kind=None):
    for s in node.inputs:
        if s.name == name and s.enabled and (kind is None or s.type == kind):
            return s
    raise KeyError(f"{node.bl_idname}.{name}")

def math_node(N, op, a=None, b=None):
    m = N.new("ShaderNodeMath"); m.operation = op
    if a is not None: m.inputs[0].default_value = a
    if b is not None: m.inputs[1].default_value = b
    return m

def sigil_tree(name, bbox, cell, thickness, blur_iters, peak_dist, height, holes_ob=None, height_blur=25, profile_exp=0.5):
    (x0, y0), (x1, y1) = bbox
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, Lk = ng.nodes, ng.links.new
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")

    # curve lines as mesh edges (proximity can't read curves)
    rad = N.new("GeometryNodeInputRadius")
    st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT"; st.domain = "POINT"
    Lk(gi.outputs[0], st.inputs["Geometry"]); sock(st, "Name").default_value = "w"
    Lk(rad.outputs[0], sock(st, "Value", "VALUE"))
    c2m = N.new("GeometryNodeCurveToMesh")
    Lk(st.outputs[0], sock(c2m, "Curve"))
    near = N.new("GeometryNodeSampleNearest"); near.domain = "POINT"
    Lk(c2m.outputs[0], near.inputs[0])
    na = N.new("GeometryNodeInputNamedAttribute"); na.data_type = "FLOAT"
    sock(na, "Name").default_value = "w"
    si = N.new("GeometryNodeSampleIndex"); si.data_type = "FLOAT"; si.domain = "POINT"
    Lk(c2m.outputs[0], si.inputs["Geometry"])
    Lk([o for o in na.outputs if o.enabled][0], sock(si, "Value", "VALUE"))
    Lk(near.outputs[0], sock(si, "Index"))
    thr = math_node(N, "MULTIPLY", b=thickness)
    Lk([o for o in si.outputs if o.enabled][0], thr.inputs[0])

    # bounding grid, centred on x=0 so the mirror stays exact
    sx, sy = x1 - x0, y1 - y0
    grid = N.new("GeometryNodeMeshGrid")
    sock(grid, "Size X").default_value = sx
    sock(grid, "Size Y").default_value = sy
    sock(grid, "Vertices X").default_value = int(sx / cell) | 1
    sock(grid, "Vertices Y").default_value = int(sy / cell) | 1
    tr = N.new("GeometryNodeTransform")
    Lk(grid.outputs[0], tr.inputs[0])
    sock(tr, "Translation").default_value = ((x0 + x1) / 2, (y0 + y1) / 2, 0)

    # cookie-cut: keep faces within `thickness` of a line
    prox = N.new("GeometryNodeProximity"); prox.target_element = "EDGES"
    Lk(c2m.outputs[0], prox.inputs[0])
    cmp = N.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "LESS_THAN"
    Lk(prox.outputs["Distance"], sock(cmp, "A", "VALUE")); Lk(thr.outputs[0], sock(cmp, "B", "VALUE"))
    keep = cmp.outputs[0]
    if holes_ob is not None:
        oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = holes_ob
        st_h = N.new("GeometryNodeStoreNamedAttribute"); st_h.data_type = "FLOAT"; st_h.domain = "POINT"
        Lk(oi.outputs["Geometry"], st_h.inputs["Geometry"]); sock(st_h, "Name").default_value = "w"
        Lk(N.new("GeometryNodeInputRadius").outputs[0], sock(st_h, "Value", "VALUE"))
        ch = N.new("GeometryNodeCurveToMesh"); Lk(st_h.outputs[0], sock(ch, "Curve"))
        nh = N.new("GeometryNodeSampleNearest"); nh.domain = "POINT"; Lk(ch.outputs[0], nh.inputs[0])
        nah = N.new("GeometryNodeInputNamedAttribute"); nah.data_type = "FLOAT"; sock(nah, "Name").default_value = "w"
        sih = N.new("GeometryNodeSampleIndex"); sih.data_type = "FLOAT"; sih.domain = "POINT"
        Lk(ch.outputs[0], sih.inputs["Geometry"])
        Lk([o for o in nah.outputs if o.enabled][0], sock(sih, "Value", "VALUE")); Lk(nh.outputs[0], sock(sih, "Index"))
        thh = math_node(N, "MULTIPLY", b=thickness); Lk([o for o in sih.outputs if o.enabled][0], thh.inputs[0])
        ph = N.new("GeometryNodeProximity"); ph.target_element = "EDGES"; Lk(ch.outputs[0], ph.inputs[0])
        ch_c = N.new("FunctionNodeCompare"); ch_c.data_type = "FLOAT"; ch_c.operation = "LESS_THAN"
        Lk(ph.outputs["Distance"], sock(ch_c, "A", "VALUE")); Lk(thh.outputs[0], sock(ch_c, "B", "VALUE"))
        bm_ = N.new("FunctionNodeBooleanMath"); bm_.operation = "NIMPLY"
        Lk(cmp.outputs[0], bm_.inputs[0]); Lk(ch_c.outputs[0], bm_.inputs[1])
        keep = bm_.outputs[0]
    sep = N.new("GeometryNodeSeparateGeometry"); sep.domain = "FACE"
    Lk(tr.outputs[0], sep.inputs["Geometry"]); Lk(keep, sep.inputs["Selection"])

    # sigilize: blur vertex positions (boundary pulls inward -> razor tips, melted joints)
    pos = N.new("GeometryNodeInputPosition")
    blur = N.new("GeometryNodeBlurAttribute"); blur.data_type = "FLOAT_VECTOR"
    Lk(pos.outputs[0], sock(blur, "Value", "VECTOR")); sock(blur, "Iterations").default_value = blur_iters
    sp1 = N.new("GeometryNodeSetPosition")
    Lk(sep.outputs[0], sp1.inputs["Geometry"])
    for o in blur.outputs:
        if o.enabled and o.type == "VECTOR":
            Lk(o, sp1.inputs["Position"]); break

    # outline = edges with exactly one face
    en = N.new("GeometryNodeInputMeshEdgeNeighbors")
    c2 = N.new("FunctionNodeCompare"); c2.data_type = "FLOAT"; c2.operation = "LESS_THAN"
    Lk(en.outputs["Face Count"], sock(c2, "A", "VALUE")); sock(c2, "B", "VALUE").default_value = 1.5
    sep2 = N.new("GeometryNodeSeparateGeometry"); sep2.domain = "EDGE"
    Lk(sp1.outputs[0], sep2.inputs["Geometry"]); Lk(c2.outputs[0], sep2.inputs["Selection"])

    # displace: height grows with distance from the outline, rounded (circular) profile
    p2 = N.new("GeometryNodeProximity"); p2.target_element = "EDGES"
    Lk(sep2.outputs[0], p2.inputs[0])
    t = math_node(N, "DIVIDE", b=peak_dist); Lk(p2.outputs["Distance"], t.inputs[0])
    tmin = math_node(N, "MINIMUM", b=1.0); Lk(t.outputs[0], tmin.inputs[0])
    sq = math_node(N, "POWER", b=profile_exp); Lk(tmin.outputs[0], sq.inputs[0])   # <1 puffy, ~1 knife ridge
    hz = math_node(N, "MULTIPLY", b=height); Lk(sq.outputs[0], hz.inputs[0])
    hb = N.new("GeometryNodeBlurAttribute"); hb.data_type = "FLOAT"           # melt the medial-axis crease
    Lk(hz.outputs[0], sock(hb, "Value", "VALUE")); sock(hb, "Iterations").default_value = height_blur
    cz = N.new("ShaderNodeCombineXYZ"); Lk([o for o in hb.outputs if o.enabled][0], cz.inputs["Z"])
    sp2 = N.new("GeometryNodeSetPosition")
    Lk(sp1.outputs[0], sp2.inputs["Geometry"]); Lk(cz.outputs[0], sp2.inputs["Offset"])

    smooth = N.new("GeometryNodeSetShadeSmooth")
    Lk(sp2.outputs[0], smooth.inputs["Geometry"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    Lk(smooth.outputs[0], sm.inputs["Geometry"])
    Lk(sm.outputs[0], go.inputs[0])
    # tidy layout: columns by longest path from the inputs
    depth = {n: 0 for n in N}
    for _ in range(len(N)):
        for l in ng.links:
            depth[l.to_node] = max(depth[l.to_node], depth[l.from_node] + 1)
    rows = {}
    for n in N:
        d = depth[n]; rows[d] = rows.get(d, 0) + 1
        n.location = (d * 260, -(rows[d] - 1) * 220)
    return ng

M = 0.2
ob = curve_object("Tribal", lines)
hob = curve_object("TribalHoles", holes, render=False)
ob.modifiers.new("Sigil", "NODES").node_group = sigil_tree(
    "LatticeTree", ((-HX - M, -HY - M), (HX + M, HY + M)), 0.0011, TH, 150, 0.06, 0.05, None, 90, 0.5)
ob.data.materials.append(mat)
smo = ob.modifiers.new("Smooth", "SMOOTH"); smo.factor = 0.6; smo.iterations = 8
sub = ob.modifiers.new("Subsurf", "SUBSURF"); sub.levels = 1; sub.render_levels = 1

# ---------------- lens glint: additive emissive 4-point flare
def m(nt, op, a=None, b_=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    if a is not None: n.inputs[0].default_value = a
    if b_ is not None: n.inputs[1].default_value = b_
    return n
bpy.ops.mesh.primitive_plane_add(size=1)
gl = bpy.context.active_object
gl.scale = (0.32 * SC, 0.32 * SC, 1)
cand = [pl[int(len(pl) * 0.75)] for pl, a, b_, sc in lines if len(pl) > 30]
gp = rng.choice(cand)
gl.location = (gp.x, gp.y, 0.3)
gl.rotation_euler = (0, 0, rng.uniform(0.1, 0.5))
gm = bpy.data.materials.new("Glint"); gm.use_nodes = True
gn = gm.node_tree; gn.nodes.clear(); L_ = gn.links.new
o = gn.nodes.new("ShaderNodeOutputMaterial")
tc = gn.nodes.new("ShaderNodeTexCoord"); sx = gn.nodes.new("ShaderNodeSeparateXYZ"); L_(tc.outputs["Object"], sx.inputs[0])
ax = m(gn, "ABSOLUTE"); L_(sx.outputs["X"], ax.inputs[0])
ay = m(gn, "ABSOLUTE"); L_(sx.outputs["Y"], ay.inputs[0])
def streak(along, across, k_along, k_across):
    a1 = m(gn, "MULTIPLY", b_=k_along); L_(along.outputs[0], a1.inputs[0])
    a2 = m(gn, "MULTIPLY", b_=k_across); L_(across.outputs[0], a2.inputs[0])
    a3 = m(gn, "ADD"); L_(a1.outputs[0], a3.inputs[0]); L_(a2.outputs[0], a3.inputs[1])
    a4 = m(gn, "MULTIPLY", b_=-1.0); L_(a3.outputs[0], a4.inputs[0])
    a5 = m(gn, "EXPONENT"); L_(a4.outputs[0], a5.inputs[0])
    return a5
s1 = streak(ax, ay, 7, 140); s2 = streak(ay, ax, 9, 140); core = streak(ax, ay, 30, 30)
c2 = m(gn, "MULTIPLY", b_=3.0); L_(core.outputs[0], c2.inputs[0])
t1 = m(gn, "ADD"); L_(s1.outputs[0], t1.inputs[0]); L_(s2.outputs[0], t1.inputs[1])
t2 = m(gn, "ADD"); L_(t1.outputs[0], t2.inputs[0]); L_(c2.outputs[0], t2.inputs[1])
st = m(gn, "MULTIPLY", b_=4.0); L_(t2.outputs[0], st.inputs[0])
em = gn.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1, 0.98, 0.95, 1)
L_(st.outputs[0], em.inputs["Strength"])
tr_ = gn.nodes.new("ShaderNodeBsdfTransparent"); ad = gn.nodes.new("ShaderNodeAddShader")
L_(tr_.outputs[0], ad.inputs[0]); L_(em.outputs[0], ad.inputs[1]); L_(ad.outputs[0], o.inputs["Surface"])
gl.data.materials.append(gm)
gl.hide_render = True   # the poster has no glint
gl.visible_shadow = False; gl.visible_glossy = False; gl.visible_diffuse = False

# ---------------- lighting: sharp white bands on black metal
def area(name, ang, elev, size, size_y, energy, color=(1, 1, 1), dist=9):
    loc = Vector((dist * math.cos(ang) * math.cos(elev), dist * math.sin(ang) * math.cos(elev), dist * math.sin(elev)))
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = "RECTANGLE"
    ld.size, ld.size_y, ld.energy, ld.color = size, size_y, energy, color
    lo = bpy.data.objects.new(name, ld); lo.location = loc
    lo.rotation_euler = (-loc).to_track_quat("-Z", "Y").to_euler()
    lo.visible_camera = False
    scene.collection.objects.link(lo)

for k in range(0):
    area(f"Strip{k}", 2 * math.pi * k / 7 + rng.uniform(-0.3, 0.3), math.radians(rng.uniform(8, 60)),
         16, rng.uniform(0.12, 0.35), rng.uniform(1500, 3500), [(0.75, 0.85, 1.0), (1.0, 0.92, 0.82), (1, 1, 1), (0.9, 0.95, 1.0)][k])

bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=40)
dome = bpy.context.active_object
dome.visible_camera = False; dome.visible_shadow = False
for poly in dome.data.polygons: poly.use_smooth = True
dm = bpy.data.materials.new("Dome"); dm.use_nodes = True
dn = dm.node_tree; dn.nodes.clear()
o = dn.nodes.new("ShaderNodeOutputMaterial"); em = dn.nodes.new("ShaderNodeEmission")
tc = dn.nodes.new("ShaderNodeTexCoord"); mp = dn.nodes.new("ShaderNodeMapping")
mp.inputs["Rotation"].default_value = (rng.uniform(-.6, .6), rng.uniform(-.6, .6), rng.uniform(0, 6.28))
wv = dn.nodes.new("ShaderNodeTexNoise")
wv.inputs["Scale"].default_value = 0.045; wv.inputs["Detail"].default_value = 0.5; wv.inputs["Roughness"].default_value = 0.4
for k, col in enumerate([(0.85, 0.9, 1.0), (1.0, 0.95, 0.88)]):
    area(f"Soft{k}", 2.4 + k * 3.1 + rng.uniform(-0.3, 0.3), math.radians(rng.uniform(35, 60)), 9, 9, 1800, col)
cr = dn.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[0].color = (0.02, 0.022, 0.026, 1)
cr.color_ramp.elements.new(0.5).color = (0.25, 0.27, 0.3, 1)
cr.color_ramp.elements[-1].position = 0.68; cr.color_ramp.elements[-1].color = (1, 0.98, 0.95, 1)
em.inputs["Strength"].default_value = 1.2
dn.links.new(tc.outputs["Object"], mp.inputs["Vector"]); dn.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
dn.links.new([o_ for o_ in wv.outputs if o_.type == "VALUE"][0], cr.inputs["Fac"]); dn.links.new(cr.outputs["Color"], em.inputs["Color"])
dn.links.new(em.outputs[0], o.inputs["Surface"])
dome.data.materials.append(dm)

world = bpy.data.worlds.new("World"); scene.world = world
try: world.use_nodes = True
except Exception: pass
for n in world.node_tree.nodes:
    if n.type == "BACKGROUND":
        n.inputs[0].default_value = (0, 0, 0, 1); n.inputs[1].default_value = 0

cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"
cd.ortho_scale = 2 * HX if LANDSCAPE else 2 * HY
cam = bpy.data.objects.new("Cam", cd); cam.location = (0, 0, 10)
scene.collection.objects.link(cam); scene.camera = cam

scene.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
pr.compute_device_type = "OPTIX"; pr.get_devices()
for d in pr.devices: d.use = d.type == "OPTIX"
scene.cycles.device = "GPU"; scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = W, H, 100
scene.render.image_settings.file_format = "PNG"; scene.render.filepath = OUT
try:
    scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - High Contrast"
except Exception: pass
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
ANIM = os.environ.get("ANIM")          # output folder for an animated loop
if ANIM:
    # seamless loop: everything is periodic in LOOP frames
    LOOP = int(os.environ.get("FRAMES", "144"))
    arng = random.Random(SEED + 777)
    # Liquid flowing ALONG the sigil: every point gets its distance along the structure,
    # measured from the middle of the spine outward (branches continue from where they attach).
    # Swells of metal travel outward along that distance, so they always run toward the tips.
    AMP = float(os.environ.get("AMP", "0.45"))          # how fat the travelling swells get
    WAVE = float(os.environ.get("WAVE", "0.2")) * SC     # distance between swells
    CYC = int(os.environ.get("CYC", "2"))                # swells passing a point per loop
    spl = [[(pt.co[0], pt.co[1], pt.radius) for pt in sp_.points] for sp_ in ob.data.splines]
    dist = []
    seen = []                                            # (x, y, s) of all points placed so far
    for j, pts in enumerate(spl):
        arc = [0.0]
        for a_, b_ in zip(pts, pts[1:]):
            arc.append(arc[-1] + math.hypot(b_[0] - a_[0], b_[1] - a_[1]))
        if j == 0:                                       # spine: flow from its middle to both ends
            mid = arc[-1] * 0.5
            d = [abs(a_ - mid) for a_ in arc]
        else:                                            # branch/hook: continue from parent stroke
            x0, y0 = pts[0][0], pts[0][1]
            s0 = min(seen, key=lambda q: (q[0] - x0) ** 2 + (q[1] - y0) ** 2)[2] if seen else 0.0
            d = [s0 + a_ for a_ in arc]
        dist.append(d)
        seen += [(p_[0], p_[1], dd) for p_, dd in zip(pts, d)]
    rot0 = tuple(mp.inputs["Rotation"].default_value)
    glint_rot0 = gl.rotation_euler.z
    def on_frame(scn, *_):
        ph = 2 * math.pi * ((scn.frame_current - 1) % LOOP) / LOOP
        for sp_, pts, d in zip(ob.data.splines, spl, dist):
            for pt, (x, y, r), dd in zip(sp_.points, pts, d):
                b = max(0.0, math.sin(2 * math.pi * dd / WAVE - CYC * ph)) ** 2   # crest moves to larger dd
                pt.radius = r * (1.0 - 0.12 * AMP + AMP * b)
        # reflections drift gently instead of spinning
        mp.inputs["Rotation"].default_value = (rot0[0] + 0.12 * math.sin(ph), rot0[1] + 0.12 * math.cos(ph),
                                               rot0[2] + 0.3 * math.sin(ph))
        st.inputs[1].default_value = 4.0 * (0.55 + 0.45 * (0.5 + 0.5 * math.sin(2 * ph))) ** 2
        gl.rotation_euler.z = glint_rot0 + 0.15 * math.sin(ph)
    bpy.app.handlers.frame_change_pre.append(on_frame)
    scene.frame_start, scene.frame_end = 1, LOOP
    scene.render.fps = int(os.environ.get("FPS", "24"))
    scene.render.use_persistent_data = True
    os.makedirs(ANIM, exist_ok=True)
    scene.render.filepath = os.path.join(ANIM, "f_####")
    bpy.ops.render.render(animation=True)
    print("ANIM DONE", ANIM)
elif os.environ.get("SAVE_BLEND"):
    bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVE_BLEND"]); print("SAVED", os.environ["SAVE_BLEND"])
else:
    bpy.ops.render.render(write_still=True); print("WROTE", OUT)
