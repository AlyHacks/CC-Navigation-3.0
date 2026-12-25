# Exploded-view animation starter for Blender 4.x or later.
# Run: Scripting tab > Open this file > Run Script, then press Space to play.
# Note: it clears the current scene first.
import bpy, bmesh, math
from mathutils import Vector

FPS, END = 30, 300

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, END

def material(name, rgb, rough=0.4, metal=0.0, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m

plastic = material("plastic", (0.035, 0.03, 0.028), 0.32)
rubber  = material("rubber",  (0.01, 0.01, 0.01), 0.7)
metal   = material("metal",   (0.75, 0.75, 0.77), 0.22, 1.0)
board   = material("board",   (0.07, 0.22, 0.03), 0.5)
chip    = material("chip",    (0.02, 0.02, 0.02), 0.35)
blue    = material("blue",    (0.15, 0.55, 0.9), glow=1.5)
white   = material("white",   (0.8, 0.8, 0.8), glow=0.8)
floor_m = material("floor",   (0.012, 0.012, 0.013), 0.6)

def link(name, mesh, mat):
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    mesh.materials.append(mat)
    return ob

def slab(name, outline, depth, mat, hole=None, bevel=0.04):
    """Extrude an outline in the XZ plane along Y; 'hole' makes a ring."""
    bm = bmesh.new()
    def loop(pts):
        vs = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
        return vs, [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    _, edges = loop(outline)
    if hole:
        edges += loop(hole)[1]
    faces = [g for g in bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True)["geom"]
             if isinstance(g, bmesh.types.BMFace)]
    new = bmesh.ops.extrude_face_region(bm, geom=faces)["geom"]
    bmesh.ops.translate(bm, vec=(0, depth, 0),
                        verts=[g for g in new if isinstance(g, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh); bm.free()
    ob = link(name, mesh, mat)
    mod = ob.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = bevel, 3, "ANGLE"
    return ob

def circle(r, n=64):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]

def pill(w, h, n=32):
    r, s = w / 2, (h - w) / 2
    top = [(r * math.cos(math.pi * i / n), s + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return top + [(-x, -z) for x, z in top]

def attach(child, parent, pos):
    child.parent, child.location = parent, pos

# ---- the parts, front to back ----
top = slab("Top case", pill(2.0, 3.6), 0.28, plastic, bevel=0.11)
pcb = slab("Circuit board", circle(0.82), 0.07, board, bevel=0.01)
for i, (x, z, w, h) in enumerate([(-.3,.2,.3,.3), (.25,.3,.18,.1), (.3,-.1,.12,.22),
                                  (-.15,-.35,.35,.14), (.05,.05,.1,.1)]):
    c = slab(f"chip{i}", [(-w/2,-h/2), (w/2,-h/2), (w/2,h/2), (-w/2,h/2)], .09, chip if i % 2 == 0 else metal, bevel=.01)
    attach(c, pcb, (x, -0.08, z))
body = slab("Bottom case", pill(2.0, 3.6), 0.38, plastic, hole=pill(1.72, 3.32))
batt = slab("Coin battery", circle(0.66), 0.2, metal)
ring = slab("O-ring", circle(0.78), 0.09, rubber, hole=circle(0.69), bevel=0.04)
cap  = slab("Battery cap", circle(0.74), 0.16, plastic)
clip = slab("Clip", pill(1.8, 3.4), 0.14, plastic)
for row in range(9):
    for col in range(6):
        d = slab(f"dot{row}_{col}", circle(0.085, 16), 0.08, rubber, bevel=0.02)
        attach(d, clip, ((col - 2.5) * 0.25, -0.1, (row - 4) * 0.27))

# (part, start Y, exploded Y, label, label side)
parts = [(top, -0.34, -4.2, "TOP CASE", 1), (pcb, -0.08, -2.8, "PCB", -1),
         (body, 0.0, -1.4, "BOTTOM CASE", 1), (batt, 0.02, 0.0, "COIN BATTERY", -1),
         (ring, 0.14, 1.0, "O-RING", 1), (cap, 0.2, 2.0, "BATTERY CAP", -1),
         (clip, 0.36, 3.5, "CLIP", 1)]

def key(ob, frame, y):
    ob.location.y = y
    ob.keyframe_insert("location", frame=frame)

# outermost parts leave first; they return in reverse order
order = sorted(range(len(parts)), key=lambda i: -abs(parts[i][2]))
for rank, i in enumerate(order):
    ob, a, b = parts[i][:3]
    d = rank * 4
    key(ob, 1, a); key(ob, 45 + d, a); key(ob, 105 + d, b)
    key(ob, 240 - d, b); key(ob, 290 - d, a)

# ---- camera: three-quarter view with a slow orbit ----
pivot = bpy.data.objects.new("orbit", None); scene.collection.objects.link(pivot)
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(cam)
cam.data.lens = 85
az, el, dist = math.radians(58), math.radians(11), 29
pos = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
cam.parent, cam.location = pivot, pos
cam.rotation_euler = (-pos).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
for f, a in [(1, 6), (130, 0), (240, 0), (300, 6)]:   # holds still while labels show
    pivot.rotation_euler.z = math.radians(a)
    pivot.keyframe_insert("rotation_euler", frame=f)

# ---- labels: dot, leader line, text; all facing the camera ----
right = cam.rotation_euler.to_matrix() @ Vector((1, 0, 0))
up    = cam.rotation_euler.to_matrix() @ Vector((0, 1, 0))
face  = cam.rotation_euler

def line(a, b):
    c = bpy.data.curves.new("line", "CURVE"); c.dimensions = "3D"; c.bevel_depth = 0.008
    s = c.splines.new("POLY"); s.points.add(1)
    s.points[0].co, s.points[1].co = (*a, 1), (*b, 1)
    ob = bpy.data.objects.new("line", c); scene.collection.objects.link(ob)
    c.materials.append(blue)
    return ob

for n, (ob, _, y, text, side) in enumerate(parts):
    half = {"Top case": 1.8, "Bottom case": 1.8, "Clip": 1.7, "Circuit board": .82,
            "Coin battery": .66, "O-ring": .78, "Battery cap": .74}[ob.name]
    anchor = Vector((0, y, side * (half - 0.06)))
    end = anchor + up * side * (2.75 - half)
    start, stop = 140 + n * 6, 236
    ln = line(anchor, end)
    ln.data.bevel_factor_end = 0; ln.data.keyframe_insert("bevel_factor_end", frame=start)
    ln.data.bevel_factor_end = 1; ln.data.keyframe_insert("bevel_factor_end", frame=start + 10)
    dot = slab("marker", circle(0.055, 24), 0.02, blue, bevel=0.002)
    dot.location, dot.rotation_euler = anchor, (face.to_matrix() @ __import__("mathutils").Matrix.Rotation(math.pi / 2, 3, "X")).to_euler()
    t = bpy.data.curves.new(text, "FONT")
    t.body, t.size, t.align_x = text, 0.24, "CENTER"
    t.align_y = "BOTTOM" if side > 0 else "TOP"
    t.materials.append(white)
    to = bpy.data.objects.new(text, t); scene.collection.objects.link(to)
    to.location, to.rotation_euler = end + up * side * 0.1, face
    for o, f in [(dot, start), (ln, start), (to, start + 10)]:
        for frame, hidden in [(1, True), (f, False), (stop, True)]:
            o.hide_viewport = o.hide_render = hidden
            o.keyframe_insert("hide_viewport", frame=frame)
            o.keyframe_insert("hide_render", frame=frame)

# ---- floor, background, lights ----
fl = slab("floor", [(-900,-.05), (900,-.05), (900,.05), (-900,.05)], 1800, floor_m, bevel=0)
fl.location.z = -3.4
w = scene.world or bpy.data.worlds.new("world"); scene.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.014, 0.014, 0.016, 1)

def area(loc, power, size):
    l = bpy.data.lights.new("area", "AREA"); l.energy, l.size = power, size
    o = bpy.data.objects.new("light", l); scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()

area((9, -5, 6), 900, 5)    # key
area((6, -10, 0), 500, 8)   # fill
area((-7, 3, 5), 900, 2)      # rim
area((3, 8, 4), 500, 2)     # back
area((-8, -9, 2), 350, 7)  # soft panel reflected in the metal

scene.view_settings.view_transform = "AgX"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.frame_set(200)
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type == "VIEW_3D":
            a.spaces[0].region_3d.view_perspective = "CAMERA"
            a.spaces[0].shading.type = "MATERIAL"