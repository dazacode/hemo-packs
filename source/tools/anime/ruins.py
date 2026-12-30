"""The stones of the anime example, made from nothing: broken pillars, a gate, a fallen one, rubble. Flat faces, three tones by material, few triangles.
    blender -b --factory-startup -P tools/anime/ruins.py -- packs/anime"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise
out = os.path.abspath(sys.argv[sys.argv.index('--') + 1])

def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    for x in list(bpy.data.materials): bpy.data.materials.remove(x)

def stone(bm, w, d, h, at, rnd, top=0, lean=0.0):
    """A block with chipped corners; top breaks its upper side off at slopes."""
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1)
    for v in b.verts: v.co = Vector((v.co.x * w, v.co.y * d, (v.co.z + .5) * h))
    mid = Vector((0, 0, h / 2))
    for k in range(9 if top else 5):
        n = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(.2, 1) if top else rnd.uniform(-.7, .9))).normalized()
        reach = max(n.dot(v.co - mid) for v in b.verts)
        p = mid + n * reach * (rnd.uniform(.66, .88) if top else rnd.uniform(.82, .94))
        bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=n, clear_outer=True)
        edges = [e for e in b.edges if e.is_boundary]
        if len(edges) > 2: bmesh.ops.holes_fill(b, edges=edges, sides=0)
    b.transform(Matrix.Translation(at) @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Rotation(rnd.uniform(-.07, .07), 4, 'Z'))
    m = bpy.data.meshes.new('t'); b.to_mesh(m); b.free(); bm.from_mesh(m); bpy.data.meshes.remove(m)

def save(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.triangulate(bm, faces=bm.faces[:])
    m = bpy.data.meshes.new(name)
    for n, c in (('Light', (.80, .62, .62)), ('Stone', (.42, .30, .43)), ('Dark', (.17, .12, .26))):
        mat = bpy.data.materials.new(n); mat.use_nodes = True
        p = next(x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = 1; m.materials.append(mat)
    day = Vector((-.55, -.35, .75)).normalized()
    for f in bm.faces:
        s = f.normal.dot(day)
        f.material_index = 0 if s > .5 else 1 if s > -.12 else 2; f.smooth = False
    bm.to_mesh(m); o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + '.glb'), export_format='GLB', use_selection=True)
    print(name, len(m.polygons), 'triangles'); clear()

def pillar(seed, parts, w, bm=None, x=0.0):
    r = random.Random(seed); bm = bm or bmesh.new(); z = 0
    stone(bm, w * 1.5, w * 1.5, w * .35, Vector((x, 0, z)), r); z += w * .35
    for i in range(parts):
        h = w * r.uniform(.7, 1.25); last = i == parts - 1
        stone(bm, w * r.uniform(.94, 1.04), w * r.uniform(.94, 1.04), h * (1.5 if last else 1), Vector((x + r.uniform(-.05, .05) * w, r.uniform(-.05, .05) * w, z)), r, top=last); z += h * .985
    return bm

clear()
save('pillar-tall', pillar(3, 6, 1)); save('pillar-mid', pillar(8, 4, 1)); save('pillar-low', pillar(21, 2, 1.1))
bm = pillar(5, 5, 1); pillar(12, 5, 1, bm, 3.4); r = random.Random(4)
stone(bm, 2.7, 1.15, .8, Vector((.75, 0, 5.15)), r, top=True); save('gate', bm)
r = random.Random(9); bm = bmesh.new()
for i in range(5): stone(bm, 1.0, 1.0, r.uniform(.95, 1.2), Vector((i * 1.12, r.uniform(-.15, .15), .3 + r.uniform(-.2, 0))), r, top=i in (0, 4), lean=1.45 + r.uniform(-.12, .12))
save('fallen', bm)
r = random.Random(14); bm = bmesh.new()
for i in range(11):
    a = r.uniform(0, 6.28); q = r.uniform(.2, 2.6); s = r.uniform(.25, .9)
    stone(bm, s * 1.3, s, s * .8, Vector((math.cos(a) * q, math.sin(a) * q, -.1)), r, top=True, lean=r.uniform(-.5, .5))
save('rubble', bm)
