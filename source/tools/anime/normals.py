"""Broad shadows for cel light: evens out the normals of cloth and hair in a VRM, the way a cel animator models them by hand.

python3 -I tools/anime/normals.py in.vrm out.vrm [metres for cloth] [metres for hair]
Only NORMAL numbers change; the file keeps its size. Corners facing away from each other are not mixed, so linings stay linings.
"""
import json, struct, sys, math
src, out = sys.argv[1], sys.argv[2]
cloth = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
hair = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
b = bytearray(open(src, 'rb').read())
assert b[:4] == b'glTF'
n = struct.unpack_from('<I', b, 12)[0]
g = json.loads(b[20:20 + n]); base = 20 + n + 8
def place(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    assert a['componentType'] == 5126 and a['type'] == 'VEC3' and 'sparse' not in a
    return base + v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', 12), a['count']
def index(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    at = base + v.get('byteOffset', 0) + a.get('byteOffset', 0)
    f = {5121: 'B', 5123: 'H', 5125: 'I'}[a['componentType']]
    return struct.unpack_from('<%d%s' % (a['count'], f), b, at)
work = {}
for m in g['meshes']:
    for p in m['primitives']:
        name = g['materials'][p['material']]['name'] if 'material' in p else ''
        r = cloth if 'CLOTH' in name else hair if 'HAIR' in name.upper() else 0
        if r and 'NORMAL' in p['attributes']:
            work.setdefault((p['attributes']['POSITION'], p['attributes']['NORMAL']), {}).update({v: r for v in index(p['indices'])})
for (pa, na), who in work.items():
    p0, ps, _ = place(pa); n0, ns, _ = place(na)
    P = {i: struct.unpack_from('<3f', b, p0 + i * ps) for i in who}
    N = {i: struct.unpack_from('<3f', b, n0 + i * ns) for i in who}
    for _ in range(2):
        cells = {}
        size = max(who.values())
        key = lambda q: tuple(math.floor(x / size) for x in q)
        for i, q in P.items(): cells.setdefault(key(q), []).append(i)
        fresh = {}
        for i, q in P.items():
            r = who[i]; c = key(q); u = N[i]; s = [0.0, 0.0, 0.0]
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                            w = P[j]; d = (q[0]-w[0])**2 + (q[1]-w[1])**2 + (q[2]-w[2])**2
                            if d >= r * r: continue
                            v = N[j]
                            if u[0]*v[0] + u[1]*v[1] + u[2]*v[2] < 0.1: continue
                            k = 1 - d / (r * r)
                            s[0] += v[0]*k; s[1] += v[1]*k; s[2] += v[2]*k
            l = math.sqrt(s[0]**2 + s[1]**2 + s[2]**2)
            fresh[i] = (s[0]/l, s[1]/l, s[2]/l) if l > 1e-6 else u
        N = fresh
    for i, v in N.items(): struct.pack_into('<3f', b, n0 + i * ns, *v)
    print(len(who), 'corners')
open(out, 'wb').write(b)
