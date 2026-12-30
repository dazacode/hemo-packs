"""Makes what stands in the streets of the open city as GLB files, without Blender: lamp posts, wall lamps, traffic lights, bollards, bins, lanterns.

    uv run --with numpy --with pillow python -I tools/world/furniture.py packs/city/streets

Front along +z, foot at 0, metres. Everything is turned shapes, bent tubes and boxes with broken edges. One picture of worn paint, made here, serves all of them,
so that the card holds it once. What glows has a material of its own whose name begins as docs/guides/city.md and the shader of rooms expect (nothing special here: "glow")."""
import json, math, struct, sys, io
import numpy as np
from PIL import Image

rng = np.random.default_rng(11)

def noise(w, h, cx, cy, seed):
    r = np.random.default_rng(seed).random((cy, cx)); y, x = np.mgrid[0:h, 0:w]; u, v = x * cx / w, y * cy / h
    i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    f = lambda q, p: r[q % cy, p % cx]
    return (f(j, i) * (1 - a) + f(j, i + 1) * a) * (1 - b) + (f(j + 1, i) * (1 - a) + f(j + 1, i + 1) * a) * b

def worn():
    """A metre by two metres of old paint on metal: runs of dirt, chips with rust, scratches. Colour near white, to be tinted."""
    w, h = 256, 512
    runs = noise(w, h, 40, 3, 1) * .6 + noise(w, h, 90, 5, 2) * .4; blot = noise(w, h, 6, 12, 3) * .5 + noise(w, h, 17, 34, 4) * .3 + noise(w, h, 60, 120, 5) * .2
    chip = np.clip((blot - .66) * 14, 0, 1); dirt = np.clip((runs * .6 + blot * .5 - .42) * 2.2, 0, 1)
    base = np.ones((h, w, 3)) * .82 * (1 - .12 * noise(w, h, 128, 256, 6))[..., None]
    base = base * (1 - .5 * dirt[..., None] * np.array([.8, .9, 1.])); rust = np.array([.34, .17, .08]) * (.6 + .8 * noise(w, h, 90, 180, 7))[..., None]
    col = base * (1 - chip[..., None]) + rust * chip[..., None]
    rough = np.clip(.42 + .3 * dirt + .4 * chip, 0, 1); high = np.clip(.62 - .3 * chip + .1 * blot, 0, 1); metal = np.zeros((h, w))
    def jpg(a): b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(b, 'JPEG', quality=86); return b.getvalue()
    return jpg(col), jpg(np.stack([high, rough, metal], -1))

class Shape:
    """Corners, normals, uvs and triangles for each material."""
    def __init__(s): s.parts = {}
    def add(s, mat, p, n, uv, tri):
        P, N, U, T = s.parts.setdefault(mat, ([], [], [], [])); at = sum(len(x) for x in P)
        P.append(np.asarray(p, float)); N.append(np.asarray(n, float)); U.append(np.asarray(uv, float)); T.append(np.asarray(tri, int) + at)
    def turned(s, mat, profile, at=(0, 0, 0), sides=20, axis='y', sharp=34):
        """A profile of (radius, height) turned round an upright axis, or one along z."""
        pr = np.array(profile, float); a = np.linspace(0, 2 * math.pi, sides + 1)
        d = pr[1:] - pr[:-1]; n = np.stack([d[:, 1], -d[:, 0]], -1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        rows = []
        for i in range(len(d)):
            for e, k in ((0, i), (1, i + 1)):
                m = n[i].copy(); o = i - 1 if e == 0 else i + 1
                if 0 <= o < len(n) and np.dot(n[i], n[o]) > math.cos(math.radians(sharp)): m = m + n[o]; m /= np.linalg.norm(m)
                rows.append((pr[k], m))
        p, nn, uv = [], [], []
        for (r, y), m in rows:
            for t in a: p.append((r * math.sin(t), y, r * math.cos(t))); nn.append((m[0] * math.sin(t), m[1], m[0] * math.cos(t))); uv.append((t / (2 * math.pi) * max(round(max(pr[:, 0]) * 6.28), 1) * .5, -y * .5))
        tri = []; w = sides + 1
        for i in range(len(d)):
            for k in range(sides): q = i * 2 * w + k; tri += [(q, q + 1, q + w + 1), (q, q + w + 1, q + w)]
        p, nn = np.array(p), np.array(nn)
        if axis == 'z': p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], -1); nn = np.stack([nn[:, 0], -nn[:, 2], nn[:, 1]], -1)
        s.add(mat, p + np.array(at), nn, uv, tri)
    def tube(s, mat, line, r, sides=10):
        L = np.array(line, float); t = np.gradient(L, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.array([1., 0, 0]) if abs(t[0][0]) < .9 else np.array([0, 1., 0])
        r = np.broadcast_to(np.asarray(r, float), (len(L),)); p, n, uv, far = [], [], [], 0
        for i in range(len(L)):
            u = np.cross(t[i], up); u /= np.linalg.norm(u); v = np.cross(t[i], u); far += np.linalg.norm(L[i] - L[i - 1]) if i else 0
            for k in range(sides + 1): a = 2 * math.pi * k / sides; m = u * math.cos(a) + v * math.sin(a); p.append(L[i] + m * r[i]); n.append(m); uv.append((k / sides * .3, far * .5))
        w = sides + 1; tri = []
        for i in range(len(L) - 1):
            for k in range(sides): q = i * w + k; tri += [(q, q + w + 1, q + 1), (q, q + w, q + w + 1)]
        # The outside is where the normals point.
        a, b, c = (np.array(p)[tri[0][j]] for j in range(3))
        if np.dot(np.cross(b - a, c - a), n[tri[0][0]]) < 0: tri = [(x, z, y) for x, y, z in tri]
        s.add(mat, p, n, uv, tri)
    def box(s, mat, lo, hi, b=.012, uv=None):
        """A box whose edges are broken over b metres. With uv its front shows 0 to 1."""
        lo, hi = np.array(lo, float), np.array(hi, float); b = min(b, (hi - lo).min() * .45); mid = (lo + hi) / 2; h = (hi - lo) / 2; P, N, U, T = [], [], [], []
        def face(pts, n):
            at = len(P); a = np.array(pts); m = np.cross(a[1] - a[0], a[2] - a[0])
            if np.dot(m, n) < 0: a = a[::-1]
            k = int(np.argmax(np.abs(n))); i, j = [(2, 1), (0, 2), (0, 1)][k]
            for q in a: P.append(q + mid); N.append(np.array(n) / np.linalg.norm(n)); U.append((q[i] * .5 + .5 * mid[i], -q[j] * .5) if uv is None or n[2] < .9 else ((q[0] / h[0] + 1) / 2, (1 - q[1] / h[1]) / 2))
            for x in range(1, len(a) - 1): T.append((at, at + x, at + x + 1))
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            for sg in (-1, 1):
                pts = []
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): q = np.zeros(3); q[k] = sg * h[k]; q[i] = x * (h[i] - b); q[j] = y * (h[j] - b); pts.append(q)
                n = np.zeros(3); n[k] = sg; face(pts, n)
            for sa in (-1, 1):
                for sb in (-1, 1):
                    pts = []
                    for e, f in ((0, -1), (0, 1), (1, 1), (1, -1)): q = np.zeros(3); q[k] = f * (h[k] - b); q[i] = sa * (h[i] - (b if e else 0)); q[j] = sb * (h[j] - (0 if e else b)); pts.append(q)
                    n = np.zeros(3); n[i] = sa; n[j] = sb; face(pts, n)
        for x in (-1, 1):
            for y in (-1, 1):
                for z in (-1, 1): sg = np.array([x, y, z]); face([sg * (h - np.array([0, b, b])), sg * (h - np.array([b, 0, b])), sg * (h - np.array([b, b, 0]))], sg.astype(float))
        s.add(mat, P, N, U, T)

def linear(h): return [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in bytes.fromhex(h)]
SKIN = worn()

def save(path, shape, mats):
    """mats: name -> dict(color, rough, metal, glow (colour, strength), plain)."""
    buf, views, acc, prims, used = b'', [], [], [], []
    def view(b, target=None):
        nonlocal buf
        buf += b'\0' * (-len(buf) % 4); v = dict(buffer=0, byteOffset=len(buf), byteLength=len(b))
        if target: v['target'] = target
        buf += b; views.append(v); return len(views) - 1
    tris = 0
    for name, (P, N, U, T) in shape.parts.items():
        p, n, u, t = (np.concatenate(x) for x in (P, N, U, T)); base = len(acc); tris += len(t)
        acc.append(dict(bufferView=view(p.astype('<f4').tobytes(), 34962), componentType=5126, count=len(p), type='VEC3', min=p.min(0).round(5).tolist(), max=p.max(0).round(5).tolist()))
        acc[-1]['min'] = p.astype('f4').min(0).tolist(); acc[-1]['max'] = p.astype('f4').max(0).tolist()
        acc.append(dict(bufferView=view(n.astype('<f4').tobytes(), 34962), componentType=5126, count=len(p), type='VEC3'))
        acc.append(dict(bufferView=view(u.astype('<f4').tobytes(), 34962), componentType=5126, count=len(p), type='VEC2'))
        acc.append(dict(bufferView=view(t.astype('<u4').tobytes(), 34963), componentType=5125, count=t.size, type='SCALAR'))
        used.append(name); prims.append(dict(attributes=dict(POSITION=base, NORMAL=base + 1, TEXCOORD_0=base + 2), indices=base + 3, material=len(used) - 1))
    out, glows = [], False
    for name in used:
        m = mats[name]; q = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=linear(m['color']) + [1], roughnessFactor=m.get('rough', 1), metallicFactor=m.get('metal', 0)))
        if not m.get('plain') and 'glow' not in m: q['pbrMetallicRoughness'].update(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=1))
        if 'glow' in m: c, k = m['glow']; q['emissiveFactor'] = linear(c); q['extensions'] = dict(KHR_materials_emissive_strength=dict(emissiveStrength=k)); glows = True
        out.append(q)
    doc = dict(asset=dict(version='2.0', generator='hemo tools/world/furniture.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name='piece')], meshes=[dict(primitives=prims)], materials=out, accessors=acc)
    doc.update(images=[dict(bufferView=view(b), mimeType='image/jpeg') for b in SKIN], samplers=[dict(wrapS=10497, wrapT=10497, minFilter=9987, magFilter=9729)], textures=[dict(source=0, sampler=0), dict(source=1, sampler=0)])
    if glows: doc['extensionsUsed'] = ['KHR_materials_emissive_strength']
    doc['bufferViews'] = views; buf += b'\0' * (-len(buf) % 4); doc['buffers'] = [dict(byteLength=len(buf))]
    j = json.dumps(doc, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(buf)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(buf), b'BIN\0') + buf)
    all_ = np.concatenate([np.concatenate(P) for P, *_ in shape.parts.values()])
    print(f"{path.split('/')[-1]}: {tris} triangles, {len(used)} materials, {all_.min(0).round(2)} to {all_.max(0).round(2)}, {(28 + len(j) + len(buf)) // 1024} KB")

out = sys.argv[1].rstrip('/') + '/'
bend = lambda a, b, c, n=9: [tuple((1 - t) ** 2 * np.array(a) + 2 * t * (1 - t) * np.array(b) + t * t * np.array(c)) for t in np.linspace(0, 1, n)]
PAINT = dict(color='5c6266', rough=1); DARK = dict(color='2c3032', rough=1); GREEN = dict(color='3c5248', rough=1)

# A post at the wide road: the lamp hangs 1.7 m in front of it.
s = Shape()
s.turned('paint', [(0, 0), (.21, 0), (.21, .02), (.2, .03), (.105, .05), (.1, .06), (.098, 1.1), (.088, 1.16), (.062, 7.6), (.055, 7.72), (0, 7.76)], sides=18)
s.box('dark', (-.05, .45, .085), (.05, .82, .108), .008)
for a in range(4): s.turned('dark', [(0, .03), (.022, .03), (.022, .06), (.012, .075), (0, .075)], (.155 * math.sin(a * math.pi / 2 + .78), 0, .155 * math.cos(a * math.pi / 2 + .78)), 6)
s.tube('paint', bend((0, 7.45, 0), (0, 8.1, .25), (0, 8.13, 1.35)), np.linspace(.045, .034, 9))
s.box('dark', (-.15, 8.02, 1.28), (.15, 8.12, 2.06), .03); s.box('dark', (-.1, 8.1, 1.4), (.1, 8.17, 1.9), .02)
s.box('glow', (-.115, 8.0, 1.42), (.115, 8.022, 2.0), .004)
save(out + 'post-road.glb', s, dict(paint=PAINT, dark=DARK, glow=dict(color='fff2dc', rough=.4, glow=('ffe0b4', 14))))

# An older one for streets, with a bell on a bow.
s = Shape()
s.turned('paint', [(0, 0), (.17, 0), (.17, .1), (.15, .13), (.12, .17), (.11, .55), (.125, .58), (.125, .62), (.1, .66), (.07, .9), (.05, 5.4), (.07, 5.43), (.07, 5.48), (.045, 5.52), (.04, 6.05), (.06, 6.1), (.035, 6.16), (0, 6.24)], sides=16)
s.tube('paint', bend((0, 5.5, 0), (0, 6.45, .2), (0, 6.42, .9)) + bend((0, 6.42, .9), (0, 6.41, 1.2), (0, 6.24, 1.2), 5)[1:], .024, 8); s.tube('paint', bend((0, 5.2, 0), (0, 5.6, .5), (0, 6.36, .62), 7), .012, 6)
s.turned('paint', [(0, 6.26), (.05, 6.26), (.06, 6.2), (.08, 6.14), (.19, 6.08), (.245, 5.98), (.25, 5.965), (.235, 5.965), (.18, 6.05), (0, 6.09)], (0, 0, 1.2), 18)
s.turned('glow', [(0, 5.93), (.06, 5.94), (.1, 5.98), (.11, 6.02), (.09, 6.06)], (0, 0, 1.2), 14)
save(out + 'post-street.glb', s, dict(paint=GREEN, glow=dict(color='fff0d0', rough=.4, glow=('ffd59a', 13))))

# On a wall behind it.
s = Shape()
s.box('paint', (-.06, -.12, -.24), (.06, .16, -.2), .01); s.tube('paint', bend((0, .06, -.2), (0, .3, -.1), (0, .2, 0), 7), .014, 7)
s.turned('paint', [(0, .22), (.03, .22), (.045, .15), (.13, .08), (.165, .02), (.17, .005), (.16, .005), (.12, .06), (0, .1)], sides=16); s.turned('glow', [(0, -.06), (.04, -.05), (.06, -.01), (.055, .05), (.03, .08)], sides=12)
for a in range(5): t = a * 2 * math.pi / 5; s.tube('paint', [(.075 * math.sin(t), .05, .075 * math.cos(t)), (.08 * math.sin(t), -.03, .08 * math.cos(t)), (.02 * math.sin(t), -.085, .02 * math.cos(t))], .004, 5)
s.parts = {k: ([p + np.array([0, .12, 0]) for p in P], N, U, T) for k, (P, N, U, T) in s.parts.items()}
save(out + 'lamp-wall.glb', s, dict(paint=DARK, glow=dict(color='fff0d0', rough=.4, glow=('ffcf8c', 12))))

# Traffic lights: a pole with three lights for cars facing +z and two for people to its side. What burns is drawn by the part "signals".
s = Shape()
s.turned('paint', [(0, 0), (.13, 0), (.13, .03), (.075, .06), (.07, 2.9), (.07, 3.62), (.05, 3.66), (0, 3.67)], sides=14)
for y in (3.42, 2.66): s.box('paint', (-.04, y, .04), (.04, y + .05, .16), .006)
s.box('dark', (-.17, 2.52, .14), (.17, 3.56, .3), .03); s.box('dark', (-.26, 2.42, .19), (.26, 3.66, .21), .008)
for i in range(3):
    y = 3.4 - i * .33; s.turned('lens', [(0, .004), (.1, .002), (.112, 0)], (0, y, .302), 18, 'z')
    a = np.linspace(-.35, math.pi + .35, 13); P = [(.125 * math.cos(t), y + .125 * math.sin(t), .3) for t in a] + [(.128 * math.cos(t), y + .128 * math.sin(t), .3 + .2 * max(math.sin(t), .15)) for t in a]; N = [(math.cos(t), math.sin(t), 0) for t in a] * 2
    T = [q for k in range(12) for q in ((k, k + 13, k + 1), (k + 1, k + 13, k + 14))]; T += [(x, z, y2) for x, y2, z in T]; s.add('dark', P, N, [(0, 0)] * 26, T)
s.box('dark', (-.22, 2.1, -.1), (-.08, 2.62, .1), .02)
for i in range(2): s.box('lens', (-.224, 2.4 - i * .25, -.075), (-.219, 2.56 - i * .25, .075), .002)
s.box('paint', (-.06, 1.0, .06), (.06, 1.2, .13), .015)
save(out + 'traffic-light.glb', s, dict(paint=PAINT, dark=dict(color='191b1c', rough=1), lens=dict(color='14110f', rough=.25, plain=1)))

s = Shape(); s.turned('paint', [(0, 0), (.085, 0), (.085, .02), (.07, .04), (.066, .78), (.075, .8), (.075, .84), (.06, .87), (.05, .9), (0, .92)], sides=14); s.turned('band', [(.0685, .6), (.0695, .605), (.0695, .69), (.0685, .695)], sides=14)
save(out + 'bollard.glb', s, dict(paint=DARK, band=dict(color='c8c2b0', rough=.6, plain=1)))

# A bin on a post, with a lid and a slot.
s = Shape(); s.turned('paint', [(0, .1), (.2, .1), (.215, .115), (.235, .74), (.245, .745), (.245, .77), (.235, .775), (.235, .8)], sides=18); s.turned('dark', [(.235, .79), (.25, .8), (.25, .83), (.17, .95), (.05, 1.0), (0, 1.005)], sides=18); s.turned('dark', [(0, 0), (.12, 0), (.12, .02), (.04, .04), (.04, .12)], sides=12)
s.box('dark', (-.13, .8, .15), (.13, .9, .24), .01); s.box('hole', (-.11, .815, .238), (.11, .88, .243), .002)
for k in range(9): t = 2 * math.pi * k / 9; s.tube('paint', [(.222 * math.sin(t), .16, .222 * math.cos(t)), (.236 * math.sin(t), .7, .236 * math.cos(t))], .007, 5)
save(out + 'bin.glb', s, dict(paint=GREEN, dark=DARK, hole=dict(color='050505', rough=1, plain=1)))

# A paper lantern: ribs, a cap at each end, a tassel. It hangs, so its top is at 0.62.
s = Shape(); pr = [(.075, .1)] + [(.075 + .125 * math.sin(math.pi * (i + .5) / 24) ** .55 + (.004 if i % 2 else 0), .1 + .42 * i / 23) for i in range(24)] + [(.075, .53)]
s.turned('glow', pr, sides=18, sharp=60); s.turned('cap', [(0, .52), (.08, .52), (.084, .53), (.084, .55), (.07, .56), (0, .565)], sides=14); s.turned('cap', [(0, .07), (.07, .075), (.084, .08), (.084, .1), (.08, .11), (0, .11)], sides=14)
s.tube('cap', [(0, .56, 0), (0, .59, 0), (0, .62, 0)], .004, 5); s.tube('cap', [(0, .08, 0), (0, .04, 0), (0, 0, 0)], [.004, .012, .015], 6)
save(out + 'lantern.glb', s, dict(glow=dict(color='c23a22', rough=.8, glow=('ff4a22', .5)), cap=dict(color='2a2018', rough=.7, plain=1)))
