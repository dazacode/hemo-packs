"""Lighter shapes of a mesh whose surface is cut into many parts of a picture, for copies that stand far away.

Edges are pulled together one after the other, the one first that does least harm (M. Garland, P. Heckbert, "Surface Simplification Using Quadric Error Metrics",
1997). Corners never move, they only go: so one list of corners serves every shape. Where a corner has several looks (seams of the picture, creases, borders of
materials) each look goes to the one that lies on the same side of the seam; a surface without a picture may cross, one with a picture may not until it is so far
away that nobody reads it. The model tool of hemo (visual/model/lighter.blood) does the same for files that bring no shapes, but stops at every seam.
"""
import heapq
import numpy as np

SOFT = .45  # cosine below which two faces that would turn over are left alone

def lighter(P, N, T, C, kinds, F, errors, drop=(), drop_from=1.0, far_picture=.05):
    """P, N, T, C: arrays by corner (T without the codes of parts), kinds: by corner the material, and 64 times the part it moves with. F: triangles.
    Answers (P, N, source, shapes): corners with new ones added (source says whose look they have), and for each error a list of triangles."""
    _, first, place = np.unique(np.round(P * 5000).astype(np.int64), axis=0, return_index=True, return_inverse=True); place = place.reshape(-1).tolist()
    at = [tuple(map(float, P[i])) for i in first]; n = len(at)
    normal = [tuple(map(float, x)) for x in N]; uv = [tuple(map(float, x)) for x in T]
    paint = [tuple(map(float, x)) for x in C]; tone = [int(k) for k in kinds]; source = list(range(len(P)))
    # Corners joined by triangles are one chart. Those of a chart whose place in the picture is not the same everywhere have something drawn on them.
    chart = np.arange(len(P))
    while True:
        low = chart[F].min(1); new = chart.copy()
        for j in range(3): np.minimum.at(new, F[:, j], low)
        new = new[new]
        if (new == chart).all(): break
        chart = new
    lo_, hi_ = np.full((len(P), 2), 9.0), np.full((len(P), 2), -9.0); np.minimum.at(lo_, chart, T); np.maximum.at(hi_, chart, T)
    drawn = ((hi_ - lo_).max(1) > .004)[chart].tolist()
    faces = [list(map(int, f)) for f in F]; alive = [True] * len(faces); around = [set() for _ in range(n)]
    for i, f in enumerate(faces):
        a, b, c = place[f[0]], place[f[1]], place[f[2]]
        if a == b or b == c or a == c: alive[i] = False; continue
        around[a].add(i); around[b].add(i); around[c].add(i)
    Q = [[0.0] * 10 for _ in range(n)]; weight = [0.0] * n
    def plane(p, x, y, z, d, w):
        q = Q[p]; q[0] += w * x * x; q[1] += w * x * y; q[2] += w * x * z; q[3] += w * x * d; q[4] += w * y * y; q[5] += w * y * z; q[6] += w * y * d; q[7] += w * z * z; q[8] += w * z * d; q[9] += w * d * d
    def facing(a, b, c):
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    edges = {}
    for i, f in enumerate(faces):
        if not alive[i]: continue
        p = [place[v] for v in f]; x, y, z = facing(*(at[k] for k in p)); l = (x * x + y * y + z * z) ** .5
        if l < 1e-14: continue
        x, y, z = x / l, y / l, z / l; d = -(x * at[p[0]][0] + y * at[p[0]][1] + z * at[p[0]][2])
        for k in p: plane(k, x, y, z, d, l); weight[k] += l
        for j in range(3): a, b = p[j], p[(j + 1) % 3]; edges.setdefault((a, b) if a < b else (b, a), []).append((tone[f[j]], x, y, z))
    # Along borders a plane across keeps the line where it is.
    for (a, b), who in edges.items():
        if len(who) == 2 and who[0][0] == who[1][0]: continue
        A, B = at[a], at[b]; e = (B[0] - A[0], B[1] - A[1], B[2] - A[2]); l2 = e[0] ** 2 + e[1] ** 2 + e[2] ** 2
        for _, x, y, z in who[:2]:
            cx, cy, cz = e[1] * z - e[2] * y, e[2] * x - e[0] * z, e[0] * y - e[1] * x; l = (cx * cx + cy * cy + cz * cz) ** .5
            if l < 1e-12: continue
            cx, cy, cz = cx / l, cy / l, cz / l; d = -(cx * A[0] + cy * A[1] + cz * A[2])
            for k in (a, b): plane(k, cx, cy, cz, d, l2)
    def cost(a, b):
        x, y, z = at[b]; q = Q[a]; h = q[0] * x * x + q[4] * y * y + q[7] * z * z + 2 * (q[1] * x * y + q[2] * x * z + q[5] * y * z + q[3] * x + q[6] * y + q[8] * z) + q[9]
        return max(h, 0.0) / max(weight[a], 1e-12)
    heap = [(c, a, b, 0) for u, v in edges for a, b in ((u, v), (v, u)) for c in (cost(a, b),)]; heapq.heapify(heap); age = [0] * n; gone = [False] * n
    corners = len(P); extra = {}
    def pull(a, b, bold):
        """Takes place a to place b if nothing turns over and every look finds its like."""
        nonlocal corners
        shared = [i for i in around[a] if i in around[b]]; rest = [i for i in around[a] if i not in around[b]]; to = {}
        if not shared: return False
        for i in shared:
            f = faces[i]; va = next(v for v in f if place[v] == a); vb = next(v for v in f if place[v] == b)
            if tone[va] == tone[vb]: to.setdefault(va, vb)
        B = at[b]
        for i in rest:
            f = faces[i]; p = [at[place[v]] for v in f]; o = facing(*p); m = facing(*(B if place[v] == a else x for v, x in zip(f, p)))
            l = ((o[0] ** 2 + o[1] ** 2 + o[2] ** 2) * (m[0] ** 2 + m[1] ** 2 + m[2] ** 2)) ** .5
            if l < 1e-16 or o[0] * m[0] + o[1] * m[1] + o[2] * m[2] < SOFT * l: return False
        there = None; new = {}
        for i in rest:
            v = next(v for v in faces[i] if place[v] == a)
            if v in to: continue
            if drawn[v] and not bold: return False
            if there is None: there = {w for j in around[b] for w in faces[j] if place[w] == b}
            best, far = None, 9.0
            for w in there:
                if tone[w] != tone[v]: continue
                d = 1 - sum(p * q for p, q in zip(normal[v], normal[w])) + (abs(uv[v][0] - uv[w][0]) + abs(uv[v][1] - uv[w][1])) * (4 if drawn[v] else 0) + abs(paint[v][0] - paint[w][0]) + abs(paint[v][1] - paint[w][1]) + abs(paint[v][2] - paint[w][2])
                if d < far: best, far = w, d
            if best is not None and far < .35: to[v] = best
            else: to[v] = None
        for v, w in to.items():
            if w is None:
                k = (source[v], b)
                if k not in extra: extra[k] = corners; corners += 1; place.append(b); normal.append(normal[v]); uv.append(uv[v]); tone.append(tone[v]); drawn.append(drawn[v]); paint.append(paint[v]); source.append(source[v])
                to[v] = extra[k]
        for i in shared:
            alive[i] = False
            for v in faces[i]: around[place[v]].discard(i)
        for i in rest: faces[i] = [to[v] if place[v] == a else v for v in faces[i]]; around[b].add(i)
        around[a] = set(); gone[a] = True; q, r = Q[b], Q[a]
        for k in range(10): q[k] += r[k]
        weight[b] += weight[a]; age[b] += 1
        return True
    shapes = []; later = []
    for e in errors:
        most, bold = e * e, e >= far_picture
        for x in later: heapq.heappush(heap, x)
        later = []
        while heap and heap[0][0] <= most:
            c, a, b, when = heapq.heappop(heap)
            if gone[a] or gone[b] or when != age[a] + age[b]: continue
            if not pull(a, b, bold): later.append((c, a, b, when)); continue
            for k in {place[v] for i in around[b] for v in faces[i]} - {b}: heapq.heappush(heap, (cost(k, b), k, b, age[k] + age[b])); heapq.heappush(heap, (cost(b, k), b, k, age[k] + age[b]))
        # Single parts that are smaller than what may be off are left out, and what is inside when it cannot be made out.
        up = list(range(n))
        def root(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        live = [i for i in range(len(faces)) if alive[i]]
        for i in live: f = faces[i]; r = root(place[f[0]]); up[root(place[f[1]])] = r; up[root(place[f[2]])] = root(r)
        lo, hi = {}, {}
        for i in live:
            r = root(place[faces[i][0]])
            for v in faces[i]: x = at[place[v]]; lo[r] = tuple(map(min, lo.get(r, x), x)); hi[r] = tuple(map(max, hi.get(r, x), x))
        small = {r for r in lo if sum((h - l) ** 2 for l, h in zip(lo[r], hi[r])) ** .5 < e * 2}
        shapes.append([faces[i][:] for i in live if root(place[faces[i][0]]) not in small and not (e >= drop_from and tone[faces[i][0]] % 64 in drop)])
    P2 = np.array([at[place[i]] for i in range(corners)]) if corners > len(P) else P.copy(); P2[:len(P)] = P
    return P2, np.array(normal), np.array(source), shapes
