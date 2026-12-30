"""Furniture and clutter of the city from photo scans: few triangles, one surface, small pictures. All scans are CC0 from Poly Haven.

    Blender -b --factory-startup --python-exit-code 1 -P tools/world/scans.py -- SCANS OUT [name ...]        needs cwebp

SCANS holds ph-NAME folders with the glTF of each scan. A piece stands on y 0 (what hangs on a wall has its back at z 0), its front looks to +z.
Prints a line for each: name, box, triangles, KB."""
import bpy, json, math, os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

args = sys.argv[sys.argv.index('--') + 1:]; SCANS, OUT, ONLY = args[0], args[1], args[2:]; TMP = tempfile.mkdtemp(prefix='scans-')
os.makedirs(os.path.join(OUT, 'paint'), exist_ok=True)

# name: scan, triangles, then: nodes (all whose name begins so; - in front: not these), px of the colour picture, ry, high (made so high), wall (its back at z 0), glow (glass becomes a lamp of this colour and strength)
PIECES = {
    'ac-1': ('exterior_aircon_unit', 700, dict(nodes=['exterior_aircon_unit', '-exterior_aircon_unit_rusted'], wall=1)), 'ac-2': ('exterior_aircon_unit', 700, dict(nodes=['exterior_aircon_unit_rusted'], wall=1)),
    'stool-1': ('metal_stool_01', 500, dict(px=256)), 'stool-2': ('metal_stool_02', 500, dict(px=256)), 'stool-3': ('wooden_stool_01', 450, dict(px=256)), 'chair-1': ('plastic_monobloc_chair_01', 800, dict(px=256)),
    'chair-2': ('outdoor_table_chair_set_01', 700, dict(nodes=['outdoor_table_chair_set_01_chair_01'])), 'table-1': ('outdoor_table_chair_set_01', 600, dict(nodes=['outdoor_table_chair_set_01_table'])), 'table-2': ('small_wooden_table_01', 500, {}),
    'crate-1': ('plastic_crate_01', 700, dict(px=256)), 'crate-2': ('plastic_crate_03', 700, dict(px=256)), 'crate-3': ('plastic_container', 500, dict(px=256)), 'carton': ('cardboard_box_01', 300, {}), 'crate-4': ('wooden_crate_02', 700, {}),
    'bag-1': ('trashbag', 500, dict(px=256)), 'sacks-1': ('compost_bags', 700, dict(nodes=['compost_bags_floorstacked'])), 'sack-2': ('compost_bags', 500, dict(nodes=['compost_bags_standing'])),
    'bin-1': ('metal_trash_can', 800, dict(nodes=['metal_trash_can', '-metal_trash_can_rust'])), 'bin-2': ('metal_trash_can', 800, dict(nodes=['metal_trash_can_rust'])), 'hydrant': ('fire_hydrant', 1100, dict(nodes=['fire_hydrant_aged', 'fire_hydrant_cap_01_aged', 'fire_hydrant_cap_02_aged', 'fire_hydrant_cap_03_aged'])),
    'box-1': ('utility_box_01', 500, {}), 'box-2': ('utility_box_02', 600, {}), 'box-3': ('power_box_01', 400, dict(px=256, wall=1)), 'gas-1': ('small_lpg_tank', 600, dict(px=256)), 'gas-2': ('propane_tank', 500, dict(px=256)), 'truck': ('hand_truck', 900, dict(px=256)),
    'planter-1': ('planter_box_01', 900, {}), 'planter-2': ('planter_box_02', 1100, {}), 'planter-3': ('planter_box_03', 1200, {}), 'pot-1': ('potted_plant_04', 1100, {}), 'wet': ('WetFloorSign_01', 228, dict(px=256)), 'phone': ('korean_public_payphone_01', 1500, dict(high=.74)),
    'tyre': ('old_tyre', 500, dict(px=256)), 'tub': ('industrial_pastic_container', 600, dict(px=256)), 'barrier': ('concrete_road_barrier', 300, {}), 'cam-1': ('security_camera_01', 500, dict(px=256, wall=1)), 'cam-2': ('security_camera_02', 500, dict(px=256, wall=1)),
    'light-1': ('industrial_wall_lamp', 500, dict(px=256, wall=1, glow=('FFD9A0', 9))), 'light-2': ('security_light', 500, dict(px=256, wall=1, glow=('EAF2FF', 9))), 'light-3': ('industrial_pipe_lamp', 600, dict(px=256, wall=1, glow=('FFC27A', 10))), 'light-4': ('mounted_fluorescent_lights', 500, dict(nodes=['mounted_fluorescent_lights_a'], px=256, wall=1, lit=('F0F6FF', 7))),
    'light-5': ('caged_hanging_light', 700, dict(px=256, lit=('FFE2B0', 5))), 'lantern': ('hanging_industrial_lamp', 700, dict(px=256)), 'post-1': ('street_lamp_01', 1400, dict(glow=('FFD49A', 9))), 'board-1': ('standing_chalkboard_01', 500, {}), 'shelf': ('steel_frame_shelves_01', 700, dict(px=256, high=1.95)),
    'ladder': ('ladder_sectioned_01', 900, dict(px=256, nodes=['ladder_section_01'])), 'basket': ('wicker_basket_01', 700, dict(px=256)), 'till': ('CashRegister_01', 700, dict(px=256)), 'tv': ('Television_01', 500, dict(px=256)), 'fire-1': ('korean_fire_extinguisher_01', 600, dict(px=256)),
    'duct-1': ('modular_airduct_rectangular_01', 300, dict(nodes=['modular_airduct_rectangular_01_tripple_01'], px=256)), 'duct-2': ('modular_airduct_rectangular_01', 400, dict(nodes=['modular_airduct_rectangular_01_bend_01'], px=256)), 'shutter': ('rollershutter_door', 552, dict(nodes=['rollershutter_door_graffiti'], wall=1)),
}

def picture(path, side):
    im = bpy.data.images.load(path)
    if im.size[0] != side or im.size[1] != side: im.scale(side, side)
    d = np.empty(side * side * 4, np.float32); im.pixels.foreach_get(d); bpy.data.images.remove(im); return d.reshape(side, side, 4)[::-1].copy()
def webp(p, name, quality, clear=False):
    a = os.path.join(TMP, 'a.pam')
    with open(a, 'wb') as f: f.write(b'P7\nWIDTH %d\nHEIGHT %d\nDEPTH 4\nMAXVAL 255\nTUPLTYPE RGB_ALPHA\nENDHDR\n' % (p.shape[1], p.shape[0])); f.write((np.clip(p, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    out = os.path.join(OUT, 'paint', name + '.webp'); subprocess.run(['cwebp', '-quiet', '-q', str(quality), '-m', '6', '-sharp_yuv', *(['-alpha_q', '90'] if clear else ['-noalpha']), a, '-o', out], check=True); return os.path.getsize(out)

def turned(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def gltf(name, nodes):
    root = os.path.join(SCANS, 'ph-' + name)
    with open(os.path.join(root, name + '.gltf')) as f: j = json.load(f)
    data = [np.fromfile(os.path.join(root, os.path.basename(b['uri'])), np.uint8) for b in j['buffers']]; kinds = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    def read(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(kinds[a['componentType']]); w = kit.WIDTH[a['type']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0); step = v.get('byteStride') or t.itemsize * w
        return np.ascontiguousarray(np.lib.stride_tricks.as_strided(data[v['buffer']][at:], (a['count'], t.itemsize * w), (step, 1))).view(t).reshape(a['count'], w)
    wants = [n for n in nodes if n[0] != '-']; nots = [n[1:] for n in nodes if n[0] == '-']; out = []
    ok = lambda n: (not wants or any(n.startswith(k) for k in wants)) and not any(n.startswith(k) for k in nots)
    def walk(i, R, T):
        n = j['nodes'][i]; r = turned(n.get('rotation', (0, 0, 0, 1))) * np.array(n.get('scale', (1, 1, 1))); t = R @ np.array(n.get('translation', (0, 0, 0)), float) + T; r = R @ r
        if 'mesh' in n and ok(n.get('name', '')):
            for q in j['meshes'][n['mesh']]['primitives']:
                a = q['attributes']; back = np.linalg.inv(r).T; N = read(a['NORMAL']).astype(float) @ back.T; out.append(dict(m=q['material'], p=read(a['POSITION']).astype(float) @ r.T + t, n=N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), u=read(a['TEXCOORD_0']).astype(float), i=read(q['indices']).reshape(-1, 3).astype(np.int64)))
        for k in n.get('children', []): walk(k, r, t)
    for i in j['scenes'][j.get('scene', 0)]['nodes']: walk(i, np.eye(3), np.zeros(3))
    def shot(ref): return None if ref is None else os.path.join(root, j['images'][j['textures'][ref['index']]['source']]['uri'])
    return out, [dict(alpha=m.get('alphaMode', ''), col=shot(m['pbrMetallicRoughness'].get('baseColorTexture')), rough=shot(m['pbrMetallicRoughness'].get('metallicRoughnessTexture')), nor=shot(m.get('normalTexture')), f=m['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1])) for m in j['materials']]

def lighter(m, most):
    """Collapses edges until so many triangles are left."""
    key = np.round(np.concatenate([m['p'] * 2e4, m['u'] * 1e5], 1)).astype(np.int64); _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); back = back.ravel()
    p, u, i = m['p'][first], m['u'][first], back[m['i']]; i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
    # Joined where only the picture is cut, so that the surface does not tear.
    pk, pf, pb = np.unique(np.round(p * 2e4).astype(np.int64), axis=0, return_index=True, return_inverse=True); pb = pb.ravel(); fi = pb[i]; good = (fi[:, 0] != fi[:, 1]) & (fi[:, 1] != fi[:, 2]) & (fi[:, 0] != fi[:, 2]); fi, i = fi[good], i[good]
    me = bpy.data.meshes.new('m'); me.from_pydata(p[pf].tolist(), [], fi.tolist()); layer = me.uv_layers.new(name='uv')
    if len(me.polygons) == len(i): layer.data.foreach_set('uv', u[i.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.validate(); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new('less', 'DECIMATE'); d.ratio = min(1., most / max(1, len(i))); d.use_collapse_triangulate = True
    s = o.modifiers.new('hard', 'EDGE_SPLIT'); s.split_angle = math.radians(48)
    w = o.modifiers.new('even', 'WEIGHTED_NORMAL'); w.keep_sharp = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); n = len(e.loops)
    v, uv, nor, at, t = (np.empty(k, np.float32 if f else np.int32) for k, f in ((len(e.vertices) * 3, 1), (n * 2, 1), (n * 3, 1), (n, 0), (len(e.loop_triangles) * 3, 0)))
    e.vertices.foreach_get('co', v); e.uv_layers[0].data.foreach_get('uv', uv); e.corner_normals.foreach_get('vector', nor); e.loops.foreach_get('vertex_index', at); e.loop_triangles.foreach_get('loops', t); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return dict(p=v.reshape(-1, 3)[at].astype(float), n=nor.reshape(-1, 3).astype(float), u=uv.reshape(-1, 2).astype(float), i=t.reshape(-1, 3).astype(np.int64))

lin = kit.color
def bring(name, scan, most, nodes=(), px=512, ry=0., high=0., wall=0, glow=None, lit=None):
    ms, mats = gltf(scan, list(nodes)); clear = [m for m in ms if mats[m['m']]['alpha'] == 'BLEND']; solid = [m for m in ms if mats[m['m']]['alpha'] != 'BLEND']
    if not glow and clear and name.startswith('ac'): solid += clear; clear = []
    used = sorted({m['m'] for m in solid}); k = math.ceil(math.sqrt(len(used))); cell = px // k; col = np.ones((px, px, 4), np.float32); half = px // 2; hc = half // k; nor = np.tile(np.array([.5, .5, 1, 1], np.float32), (half, half, 1)); rough = np.tile(np.array([1, .6, 0, 1], np.float32), (half, half, 1)); masked = False
    for q, mi in enumerate(used):
        a, b = q % k, q // k; m = mats[mi]
        if m['col']: c = picture(m['col'], cell); masked |= m['alpha'] in ('MASK', 'BLEND') and c[..., 3].min() < .4; col[b * cell:b * cell + cell, a * cell:a * cell + cell] = c
        if m['nor']: nor[b * hc:b * hc + hc, a * hc:a * hc + hc] = picture(m['nor'], hc)
        if m['rough']: rough[b * hc:b * hc + hc, a * hc:a * hc + hc] = picture(m['rough'], hc)
    size = webp(col, name, 78, masked) + webp(nor, name + '-form', 80) + webp(rough, name + '-rough', 66)
    total = sum(len(m['i']) for m in solid); thing = kit.Thing(None); pieces = []
    for q, mi in enumerate(used):
        same = [m for m in solid if m['m'] == mi]; at = np.cumsum([0] + [len(m['p']) for m in same]); u = np.concatenate([m['u'] for m in same]); one = dict(p=np.concatenate([m['p'] for m in same]), u=u, i=np.concatenate([m['i'] + a for m, a in zip(same, at)]))
        one = lighter(one, max(60, most * len(one['i']) / total)); uv = np.clip(one['u'] - np.floor(one['u'].min(0) + 1e-3) if k == 1 else one['u'], 0, 1) if k > 1 else one['u']; one['u'] = (uv + (q % k, q // k)) / k; pieces.append((name, one))
    for m in clear if glow else []: pieces.append(('bulb', lighter(m, 60)))
    c, s = math.cos(math.radians(ry)), math.sin(math.radians(ry)); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); P = np.concatenate([o['p'] @ R.T for _, o in pieces]); lo, hi = P.min(0), P.max(0); f = high / (hi[1] - lo[1]) if high else 1.
    shift = np.array([(lo[0] + hi[0]) / 2, lo[1], lo[2] if wall else (lo[2] + hi[2]) / 2])
    for paint, o in pieces:
        p, n = (o['p'] @ R.T - shift) * f, o['n'] @ R.T; h = np.clip(p[:, 1] / .35, 0, 1); tint = (.62 + .38 * h) if not wall else np.ones(len(p)); v = [(tuple(a), tuple(b), tuple(u), (t, t, t)) for a, b, u, t in zip(p.tolist(), n.tolist(), o['u'].tolist(), tint.tolist())]
        thing.parts[''].faces.setdefault(paint, []).extend((v[a], v[b], v[c]) for a, b, c in o['i'].tolist())
    look = {name: {'pbrMetallicRoughness': {'baseColorTexture': {'index': name + '.webp'}, 'metallicRoughnessTexture': {'index': name + '-rough.webp'}}, 'normalTexture': {'index': name + '-form.webp'}, **({'alphaMode': 'MASK', 'doubleSided': True} if masked else {})}}
    if lit: look[name].update({'emissiveTexture': {'index': name + '-glow.webp'}, 'emissiveFactor': list(lin(lit[0])), 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': lit[1]}}}); g = (col[..., :3].min(-1) > .72)[..., None] * np.ones(4, np.float32); g[..., 3] = 1; size += webp(g[::2, ::2], name + '-glow', 60)
    if glow: look['bulb'] = {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': .3}, 'emissiveFactor': list(lin(glow[0])), 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': glow[1]}}}
    path = os.path.join(OUT, name + '.glb'); box, n = kit.write(path, thing, look); print('PIECE', json.dumps([name, box, n, round(os.path.getsize(path) / 1024, 1), round(size / 1024, 1)]))

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for name, (scan, most, more) in PIECES.items():
    if ONLY and name not in ONLY: continue
    bring(name, scan, most, **more)
