"""What vehicles are built with: a smooth skin from a few stations, panels cut into it, and small solids. Needs numpy (Blender's own Python has it, no Blender is started):

    /Applications/Blender.app/Contents/Resources/*/python/bin/python3* -B tools/world/cars.py packs/city/cars [names]

x is forward, y to the left, z up, metres, the ground at 0. A file has x forward and y up.

A skin is a cage subdivided after Catmull and Clark (1978). Panels, panes, lamps and grilles are areas drawn in side, front or top view; the skin is cut along
their outlines, and what lies on each side of a line is moved back from it, rounded over and folded in. So a gap between two doors is a gap, with a normal that catches light.
What each corner is made of (paint, rubber, a lamp ...) and which wheel it turns with stand in whole numbers added to its place in the picture, which repeats:
any program that opens the file sees an ordinary model, and site/ride.js reads the numbers.
"""
import json, math, struct
import numpy as np
from lighter import lighter

# What a corner is made of: steps of 8 in u. The wheel it belongs to: steps of 8 in v.
PAINT, TRIM, CHROME, RUBBER, INSIDE, HEAD, TAIL, LEFT, RIGHT, SIGN, GLASS, SECOND, METAL, SKIN, CLOTH, FAN, BACKUP, PICTURE, SHADE = range(19)
STEP = 8

def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def lin(text): return np.array([((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(text[k:k + 2], 16) / 255 for k in (0, 2, 4))])
def soft(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)


# ---- areas: how far a point is from an outline, below 0 inside

def disc(cx, cy, r): return lambda u, v: np.hypot(u - cx, v - cy) - r
def slab(x0, y0, x1, y1, r=0.0):
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0) / 2 - r, abs(y1 - y0) / 2 - r
    def f(u, v):
        a, b = np.abs(u - cx) - hx, np.abs(v - cy) - hy
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r
    return f
def poly(pts, r=0.0):
    """A polygon with round corners: pulled in by r and let out again."""
    q = np.array(pts, float); n = len(q)
    if r:
        area = sum(q[i][0] * q[(i + 1) % n][1] - q[(i + 1) % n][0] * q[i][1] for i in range(n)); s = 1 if area > 0 else -1; out = []
        for i in range(n):
            a, b, c = q[i - 1], q[i], q[(i + 1) % n]; d, e = unit(b - a), unit(c - b); m, k = np.array([-d[1], d[0]]) * s, np.array([-e[1], e[0]]) * s
            out.append(b + (m + k) * r / max(1 + m @ k, .2))
        q = np.array(out)
    def f(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float); best = np.full(u.shape, 1e18); s = np.ones(u.shape)
        for i in range(n):
            a, b = q[i], q[i - 1]; ex, ey = b - a; wx, wy = u - a[0], v - a[1]; k = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
            best = np.minimum(best, (wx - ex * k) ** 2 + (wy - ey * k) ** 2)
            c1, c2, c3 = v >= a[1], v < b[1], ex * wy > ey * wx; s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
        return s * np.sqrt(best) - r
    return f
def grown(f, d): return lambda u, v: f(u, v) - d

# Seen from which side, and beyond which line it counts.
def side(f, beyond=.3): return lambda p: np.maximum(f(p[:, 0], p[:, 2]), beyond - p[:, 1])
def front(f, beyond): return lambda p: np.maximum(f(p[:, 1], p[:, 2]), beyond - p[:, 0])
def back(f, beyond): return lambda p: np.maximum(f(p[:, 1], p[:, 2]), p[:, 0] - beyond)
def top(f, beyond): return lambda p: np.maximum(f(p[:, 0], p[:, 1]), beyond - p[:, 2])
def either(*fs): return lambda p: np.minimum.reduce([f(p) for f in fs])
def both(*fs): return lambda p: np.maximum.reduce([f(p) for f in fs])
def without(f, g): return lambda p: np.maximum(f(p), -g(p))


class Mesh:
    """Corners with their place, normal, colour (linear), material, wheel and place in the picture."""
    def __init__(m): m.p, m.n, m.c, m.k, m.w, m.t, m.f, m.count = [], [], [], [], [], [], [], 0
    def add(m, p, n, f, kind=PAINT, color=(1, 1, 1), uv=None, wheel=0):
        p = np.asarray(p, float).reshape(-1, 3); q = len(p); f = np.asarray(f, int).reshape(-1, 3)
        if not len(f): return m
        m.p.append(p); m.n.append(np.asarray(n, float).reshape(-1, 3)); m.c.append(np.broadcast_to(np.asarray(color, float), (q, 3)).copy())
        m.k.append(np.full(q, kind)); m.w.append(np.full(q, wheel)); m.t.append(np.zeros((q, 2)) + WHITE if uv is None else np.asarray(uv, float).reshape(-1, 2)); m.f.append(f + m.count); m.count += q
        return m
    def join(m, o, at=(0, 0, 0), turn=None, size=1.0, wheel=None, flip=False):
        """Another mesh, sized, turned (3x3) and moved; flip mirrors it to the other side."""
        if not o.p: return m
        P, N, C, K, W, T, F = o.whole(); R = np.eye(3) if turn is None else turn; S = np.array([1, -1, 1.]) if flip else np.ones(3); z = np.broadcast_to(np.asarray(size, float), (3,))
        P = ((P * z) @ R.T + np.asarray(at)) * S; N = unit((N / z) @ R.T) * S
        m.p.append(P); m.n.append(N); m.c.append(C); m.k.append(K); m.w.append(W if wheel is None else np.full(len(P), wheel)); m.t.append(T); m.f.append((F[:, ::-1] if flip else F) + m.count); m.count += len(P)
        return m
    def mirror(m):
        """The other side of a half; left and right lamps change places."""
        P, N, C, K, W, T, F = m.whole(); o = Mesh(); o.p, o.n, o.c, o.k, o.w, o.t, o.f, o.count = [P], [N], [C], [np.where(K == LEFT, RIGHT, np.where(K == RIGHT, LEFT, K))], [W], [T], [F], len(P)
        return m.join(o, flip=True)
    def whole(m): return tuple(np.concatenate(x) for x in (m.p, m.n, m.c, m.k, m.w, m.t, m.f))
    def tris(m): return sum(len(f) for f in m.f)

WHITE = np.array([.012, .012])

def turn(rx=0, ry=0, rz=0):
    out = np.eye(3)
    for deg, i, j in ((rx, 1, 2), (ry, 2, 0), (rz, 0, 1)):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); r = np.eye(3); r[i, i] = c; r[j, j] = c; r[i, j] = -s; r[j, i] = s; out = r @ out
    return out


# ---- the skin

def subdivide(P, Q, sharp):
    """One step of Catmull and Clark. sharp: {(a, b): how many more steps the edge stays sharp}."""
    P, Q = np.asarray(P, float), np.asarray(Q, int); n = len(P); E = {}; fe = np.zeros((len(Q), 4), int)
    for i, q in enumerate(Q):
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]; key = (min(a, b), max(a, b)); e = E.setdefault(key, [len(E), []]); e[1].append(i); fe[i, k] = e[0]
    F = P[Q].mean(1); ed = list(E.items()); ep = np.zeros((len(ed), 3)); near = np.zeros((n, 3)); fs = np.zeros((n, 3)); val = np.zeros(n); hard = [[] for _ in range(n)]; after = {}
    np.add.at(fs, Q.ravel(), np.repeat(F, 4, 0)); np.add.at(val, Q.ravel(), 1)
    for (a, b), (i, faces) in ed:
        mid = (P[a] + P[b]) / 2; near[a] += mid; near[b] += mid; s = 9 if len(faces) == 1 else sharp.get((a, b), 0)
        ep[i] = mid if s >= 1 else (1 - s) * (mid * 2 + F[faces].sum(0)) / 4 + s * mid if len(faces) == 2 else mid
        if s > 0: hard[a].append((b, s)); hard[b].append((a, s))
        if s > 1: after[(a, i)] = after[(b, i)] = s - 1
    k = val[:, None]; new = (fs / k + 2 * near / k + (k - 3) * P) / k
    for v in range(n):
        if len(hard[v]) == 2:
            s = min(1, (hard[v][0][1] + hard[v][1][1]) / 2); new[v] = (1 - s) * new[v] + s * (P[v] * 6 + P[hard[v][0][0]] + P[hard[v][1][0]]) / 8
        elif len(hard[v]) > 2: new[v] = P[v]
    N = len(ed); out = np.concatenate([new, ep, F]); quads = np.zeros((len(Q), 4, 4), int); fid = n + N + np.arange(len(Q))
    for c in range(4): quads[:, c] = np.stack([Q[:, c], n + fe[:, c], fid, n + fe[:, (c + 3) % 4]], 1)
    return out, quads.reshape(-1, 4), {(min(a, n + i), max(a, n + i)): s for (a, i), s in after.items()}

def normals(P, F):
    n = np.zeros_like(P); a = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3): np.add.at(n, F[:, k], a)
    return unit(n)
def tri(Q): return np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])

def cage(rings, caps=(True, True), bulge=(0, 0)):
    """A closed body from half rings, rear first. Each has 4 points under it (middle to edge), any number up its side, and 4 on top (edge to middle)."""
    P, Q = [], []; K = len(rings[0][1]); index = {}
    def at(p):
        key = tuple(np.round(p, 5));
        if key not in index: index[key] = len(P); P.append(p)
        return index[key]
    # Around once: the half from below the middle over the left to the top, and back down the right.
    loops = []
    for x, pts in rings:
        assert len(pts) == K, (x, len(pts), K)
        a = [at((x + (q[2] if len(q) > 2 else 0), q[0], q[1])) for q in pts]; b = [at((x + (q[2] if len(q) > 2 else 0), -q[0], q[1])) for q in pts[-2:0:-1]]; loops.append(a + b)
    n = len(loops[0])
    for i in range(len(loops) - 1):
        for j in range(n): Q.append((loops[i][j], loops[i][(j + 1) % n], loops[i + 1][(j + 1) % n], loops[i + 1][j]))
    for end, on in ((0, caps[0]), (-1, caps[1])):
        if not on: continue
        x, pts = rings[end]; low, up, high = pts[:4], pts[4:-4], pts[-4:][::-1]; rows = []; m = len(up) + 1; w = max(abs(q[0]) for q in pts)
        dx = lambda q: q[2] if len(q) > 2 else 0
        for r in range(m + 1):
            k = r / m; edge = low[3] if r == 0 else high[3] if r == m else up[r - 1]; row = []
            for c in (3, 2, 1, 0):
                if r == 0: q = low[c]; v = (x + dx(q), q[0], q[1])
                elif r == m: q = high[c]; v = (x + dx(q), q[0], q[1])
                elif c == 3: v = (x + dx(edge), edge[0], edge[1])
                else:
                    a, b = low[c], high[c]; z = edge[1] + ((a[1] - low[3][1]) * (1 - k) + (b[1] - high[3][1]) * k); y = edge[0] * (a[0] / max(low[3][0], 1e-6) * (1 - k) + b[0] / max(high[3][0], 1e-6) * k)
                    v = (x + dx(edge) + bulge[0 if end == 0 else 1] * (1 - (y / w) ** 2) * math.sin(math.pi * k) ** .5, y, z)
                row.append(v)
            rows.append([at(v) for v in row] + [at((v[0], -v[1], v[2])) for v in row[-2::-1]])
        for r in range(m):
            for c in range(6):
                q = (rows[r][c], rows[r][c + 1], rows[r + 1][c + 1], rows[r + 1][c]); Q.append(q if end == 0 else q[::-1])
    return np.array(P, float), np.array(Q, int)

def skin(P, Q, level=2, sharp=None, fine=4):
    """Half of the smooth body (y >= 0) as triangles, with the normals of the finely divided one."""
    s = dict(sharp or {}); p, q = P, Q; keep = (len(P), Q) if level == 0 else None
    # Outside is where the volume is positive.
    f = tri(q); vol = np.einsum('ij,ij->i', p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])).sum()
    if vol < 0: q = q[:, ::-1]
    if level == 0: keep = (len(P), q)
    for i in range(fine):
        p, q, s = subdivide(p, q, s)
        if i == level - 1: keep = (len(p), q)
    n = normals(p, tri(q)); P2, N2 = p[:keep[0]].copy(), n[:keep[0]].copy(); q = keep[1]
    q = q[P2[q][:, :, 1].mean(1) > 1e-6]; used = np.unique(q); back_ = np.zeros(len(P2), int); back_[used] = np.arange(len(used)); P2, N2 = P2[used], N2[used]
    on = np.abs(P2[:, 1]) < 1e-5; P2[on, 1] = 0; N2[on, 1] = 0
    q = back_[q]
    # The shorter diagonal of each quad.
    a = np.linalg.norm(P2[q[:, 0]] - P2[q[:, 2]], axis=1) <= np.linalg.norm(P2[q[:, 1]] - P2[q[:, 3]], axis=1)
    return P2, unit(N2), np.concatenate([q[a][:, [0, 1, 2]], q[a][:, [0, 2, 3]], q[~a][:, [0, 1, 3]], q[~a][:, [1, 2, 3]]])


class Area:
    """A part of the skin. lift: how far it stands out. gap and deep: the line round it. uv: (cell, axis u, axis v, u0, u1, v0, v1) lays a piece of the picture on it."""
    def __init__(a, name, f, kind=PAINT, color=(1, 1, 1), lift=0.0, gap=.004, deep=.012, round=.003, uv=None, drop=False):
        a.name, a.f, a.kind, a.color, a.lift, a.gap, a.deep, a.round, a.uv, a.drop = name, f, kind, color, lift, gap, deep, round, uv, drop


def thin(P, N, F, label, off=.002, longest=.34):
    """Leaves out corners nobody misses: each is pulled onto a neighbour when the skin stays within 'off' of where it was. Outlines of areas only give way along themselves.
    After Garland and Heckbert, "Surface simplification using quadric error metrics" (1997)."""
    P_, F = P.tolist(), [list(f) for f in F]; label = list(label); n = len(P_); near = [set() for _ in range(n)]
    for i, f in enumerate(F):
        for v in f: near[v].add(i)
    def cross3(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    def plane(f): a, b, c = P_[f[0]], P_[f[1]], P_[f[2]]; m = cross3((b[0] - a[0], b[1] - a[1], b[2] - a[2]), (c[0] - a[0], c[1] - a[1], c[2] - a[2])); l = math.sqrt(m[0] ** 2 + m[1] ** 2 + m[2] ** 2); return (m[0] / l, m[1] / l, m[2] / l) if l > 1e-12 else None
    planes = [[] for _ in range(n)]
    def note(v, m, p): planes[v].append((m[0], m[1], m[2], -(m[0] * p[0] + m[1] * p[1] + m[2] * p[2])))
    side_ = {}
    for i, f in enumerate(F):
        m = plane(f)
        if m:
            for v in f: note(v, m, P_[v])
        for k in range(3): side_.setdefault((min(f[k], f[(k + 1) % 3]), max(f[k], f[(k + 1) % 3])), []).append(i)
    rim = {}
    for (a, b), t in side_.items():
        if len(t) == 1 or label[t[0]] != label[t[1]]:
            rim.setdefault(a, set()).add(b); rim.setdefault(b, set()).add(a); e = [P_[b][k] - P_[a][k] for k in range(3)]; m = cross3(e, N[a]); l = math.sqrt(sum(x * x for x in m)) or 1; m = [x / l * 1.5 for x in m]
            note(a, m, P_[a]); note(b, m, P_[a])
    N_ = N.tolist()
    for _ in range(60):
        want = []
        for u in range(n):
            if not near[u]: continue
            r = rim.get(u)
            if r is not None and len(r) != 2: continue
            best = None
            for v in (r if r is not None else {x for i in near[u] for x in F[i]} - {u}):
                q = P_[v]
                if sum((a - b) ** 2 for a, b in zip(q, P_[u])) > longest ** 2 or (r is not None and v not in rim): continue
                cost = max(abs(m[0] * q[0] + m[1] * q[1] + m[2] * q[2] + m[3]) for m in planes[u])
                if cost < off and (best is None or cost < best[0]): best = (cost, u, v)
            if best: want.append(best)
        want.sort(); fixed = set(); done = 0
        for cost, u, v in want:
            if u in fixed or v in fixed or not near[u]: continue
            both_ = near[u] & near[v]; ring_u = {x for i in near[u] for x in F[i]} - {u, v}; ring_v = {x for i in near[v] for x in F[i]} - {u, v}
            if len(ring_u & ring_v) != len(both_): continue
            ok = True
            for i in near[u] - both_:
                g = [v if x == u else x for x in F[i]]; m = plane(g); o = plane(F[i])
                if m is None or o is not None and m[0] * o[0] + m[1] * o[1] + m[2] * o[2] < .9: ok = False; break
                if any(m[0] * N_[x][0] + m[1] * N_[x][1] + m[2] * N_[x][2] < .75 for x in g): ok = False; break
                if max(sum((P_[g[k]][c] - P_[g[k - 1]][c]) ** 2 for c in range(3)) for k in range(3)) > (longest * 1.4) ** 2: ok = False; break
            if not ok: continue
            fixed |= ring_u | {u, v}
            for i in both_:
                for x in F[i]: near[x].discard(i)
                F[i] = None
            for i in list(near[u]): F[i] = [v if x == u else x for x in F[i]]; near[v].add(i)
            near[u] = set(); planes[v] += planes[u]; done += 1
            if u in rim:
                a, b = rim.pop(u); o = b if a == v else a; rim[v].discard(u); rim[o].discard(u); rim[v].add(o); rim[o].add(v)
        if done < 5: break
    left = [i for i in range(len(F)) if F[i] is not None]; F = np.array([F[i] for i in left]); used = np.unique(F); to = np.zeros(n, int); to[used] = np.arange(len(used))
    return P[used], N[used], to[F], np.array([label[i] for i in left])


def finer(P, N, F, areas, to=.026):
    """Halves edges that are long for how near an outline is, so that round corners are round. What was not needed is taken out again by thin."""
    for _ in range(4):
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); e, back_ = np.unique(e, axis=0, return_inverse=True); back_ = back_.reshape(3, -1).T
        a, b = P[e[:, 0]], P[e[:, 1]]; long = np.linalg.norm(b - a, axis=1); mid = (a + b) / 2; near = np.minimum.reduce([np.abs(x.f(mid)) for x in areas]); cut = (long > to * 1.6) & (near < long * .55 + .006)
        if not cut.any(): break
        n = len(P); at = np.full(len(e), -1); at[cut] = n + np.arange(cut.sum()); na, nb = N[e[cut, 0]], N[e[cut, 1]]; d = (b - a)[cut]
        q = mid[cut] + (np.sum(na * d, 1)[:, None] * na - np.sum(nb * d, 1)[:, None] * nb) / 8; q[np.abs(mid[cut][:, 1]) < 1e-9, 1] = 0
        P = np.concatenate([P, q]); N = np.concatenate([N, unit(na + nb)]); out = []
        for f, k in zip(F.tolist(), at[back_].tolist()):
            m = [x >= 0 for x in k]; c = sum(m)
            if c == 0: out.append(f)
            elif c == 3: out += [[f[0], k[0], k[2]], [k[0], f[1], k[1]], [k[2], k[1], f[2]], k]
            else:
                i = m.index(True) if c == 1 else (m.index(False) + 1) % 3; f = f[i:] + f[:i]; k = k[i:] + k[:i]
                out += [[f[0], k[0], f[2]], [k[0], f[1], f[2]]] if c == 1 else [[k[0], f[1], k[1]], [f[0], k[0], k[1]], [f[0], k[1], f[2]]]
        F = np.array(out)
    return P, N, F


def panels(P, N, F, areas, base):
    """Cuts a skin into areas; later ones lie over earlier ones. Answers a Mesh of the half."""
    P, N, F = finer(P, N, F, areas)
    P, N = [tuple(p) for p in P], [tuple(n) for n in N]; F = [tuple(f) for f in F]; held = set()
    for a in areas:
        pp = np.array(P); v = a.f(pp); v = np.clip(v, -9, 9)
        if not (v < 0).any(): print('   nothing in', a.name); continue
        # Corners next to the line are drawn onto it, so that no slivers are left.
        moves = {}
        for f in F:
            for k in range(3):
                i, j = f[k], f[(k + 1) % 3]
                if i > j or v[i] * v[j] >= 0: continue
                t = v[i] / (v[i] - v[j])
                for who, to, s in ((i, j, t), (j, i, 1 - t)):
                    if s < .3 and who not in held and (abs(pp[who][1]) > 1e-9 or abs(pp[to][1]) < 1e-9) and (who not in moves or moves[who][1] > s): moves[who] = (to, s)
        for i, (j, s) in moves.items():
            P[i] = tuple(pp[i] * (1 - s) + pp[j] * s); N[i] = tuple(unit(np.array(N[i]) * (1 - s) + np.array(N[j]) * s)); v[i] = 0
        v[np.abs(v) < 1e-7] = 0; made = {}; v = list(v)
        def cut(i, j):
            key = (min(i, j), max(i, j))
            if key not in made:
                t = v[i] / (v[i] - v[j]); p = np.array(P[i]) * (1 - t) + np.array(P[j]) * t; made[key] = len(P); P.append(tuple(p)); N.append(tuple(unit(np.array(N[i]) * (1 - t) + np.array(N[j]) * t))); v.append(0.)
            return made[key]
        out = []
        for f in F:
            s = [0 if v[i] == 0 else 1 if v[i] > 0 else -1 for i in f]
            if max(s) - min(s) < 2: out.append(f); continue
            if 0 in s: k = s.index(0); a0, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; m = cut(b, c); out += [(a0, b, m), (a0, m, c)]; continue
            k = next(k for k in range(3) if s[k] != s[(k + 1) % 3] and s[k] != s[(k + 2) % 3]); a0, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]; m, n = cut(a0, b), cut(a0, c)
            out.append((a0, m, n))
            if np.linalg.norm(np.array(P[m]) - np.array(P[c])) < np.linalg.norm(np.array(P[b]) - np.array(P[n])): out += [(m, b, c), (m, c, n)]
            else: out += [(m, b, n), (b, c, n)]
        F = out; held |= {i for i in range(len(P)) if v[i] == 0}
    P, N, F = np.array(P), np.array(N), np.array(F); mid = P[F].mean(1); label = np.zeros(len(F), int)
    for i, a in enumerate(areas): label[a.f(mid) < 0] = i + 1
    all_ = [base] + areas; size = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F, label = F[size > 1e-9], label[size > 1e-9]
    P, N, F, label = thin(P, N, F, label)
    owner = {}
    for i, f in enumerate(F):
        for k in range(3): owner[(f[k], f[(k + 1) % 3])] = i
    out = Mesh(); shift = {}; walls = []
    for (i, j), t in owner.items():
        o = owner.get((j, i))
        if o is None or label[o] == label[t]: continue
        A, B = all_[label[t]], all_[label[o]]
        if A.drop: continue
        width = 0 if B.drop else max(A.gap, B.gap); deep = .03 if B.drop else max(A.deep, B.deep)
        if B.drop: width = 0
        # Without a gap only what stands out has an edge.
        if width == 0 and not B.drop and A.lift <= B.lift: continue
        e = unit(P[j] - P[i]); n = unit(N[i] + N[j]); inward = np.cross(n, e); third = P[[q for q in F[t] if q != i and q != j][0]]
        if inward @ (third - P[i]) < 0: inward = -inward
        floor = min(A.lift, B.lift) - (deep if width or B.drop else .003); walls.append((label[t], i, j, floor, width > 0))
        for v in (i, j): shift.setdefault((label[t], v), []).append((inward, width / 2, floor))
    for l, a in enumerate(all_):
        fs = F[label == l]
        if a.drop or not len(fs): continue
        ids = np.unique(fs); where = {v: k for k, v in enumerate(ids)}; p = P[ids] + N[ids] * a.lift; n = N[ids]; edge = {}
        for k, v in enumerate(ids):
            ways = shift.get((l, v))
            if not ways: continue
            t = [ways[0]]
            for w in ways[1:]:
                if all(w[0] @ x[0] < .97 for x in t): t.append(w)
            if len(t) == 1: s = t[0][0]; wide = t[0][1]; give = s * 1.0
            else:
                A2 = np.array([t[0][0], t[1][0], n[k]]); give = np.linalg.lstsq(A2, np.array([1, 1, 0.]), rcond=1e-3)[0]; give *= min(1, 2.5 / max(np.linalg.norm(give), 1e-9)); wide = max(t[0][1], t[1][1])
            give = np.where(abs(P[v][1]) < 1e-9, give * [1, 0, 1], give); edge[v] = (p[k] + give * wide, give); p[k] = p[k] + give * (wide + a.round)
        color = np.broadcast_to(np.asarray(a.color, float), (3,)); out.add(p, n, [[where[x] for x in f] for f in fs], a.kind, color, spread(a.uv, P[ids]))
        ring, tris, at = {}, [], []; rn, rc, ru = [], [], []
        def corner(v, step, floor):
            key = (v, step, round(floor, 4) if step == 2 else 0)
            if key not in ring:
                k = where[v]; q, give = edge[v]; g = unit(give) if np.linalg.norm(give) > 0 else give; ring[key] = len(at)
                at.append(p[k] if step == 0 else q - n[k] * a.round if step == 1 else q - n[k] * (a.lift - floor)); rn.append(n[k] if step == 0 else unit(n[k] * (.7 if step == 1 else .05) - g)); rc.append(color * (1 if step < 2 else .12)); ru.append(P[v])
            return ring[key]
        floors = Mesh()
        for (lab, i, j, floor, closed) in walls:
            if lab != l: continue
            for s in ((0, 1) if a.round else (1,)): a0, b0, c0, d0 = corner(i, s, floor), corner(j, s, floor), corner(j, s + 1, floor), corner(i, s + 1, floor); tris += [(b0, a0, d0), (b0, d0, c0)]
            if closed:
                q = [P[i], P[j]]; w = [edge[i][1] * .008, edge[j][1] * .008]; dn = [N[i] * (floor + .001), N[j] * (floor + .001)]
                floors.add([q[1] + dn[1] + w[1], q[0] + dn[0] + w[0], q[0] + dn[0] - w[0], q[1] + dn[1] - w[1]], [N[j], N[i], N[i], N[j]], [(0, 1, 2), (0, 2, 3)], RUBBER, (.004, .004, .004))
        if tris: q = np.zeros(len(at), int); out.add(at, rn, tris, a.kind, (1, 1, 1), spread(a.uv, np.array(ru))); out.c[-1][:] = np.array(rc)
        if floors.p: out.join(floors)
    return out

def spread(uv, p):
    if uv is None: return None
    (x0, y0, x1, y1), a, b, u0, u1, v0, v1 = uv; q = np.asarray(p, float)
    # Not quite to the edge of the cell, or its neighbour would shine through when small.
    u, v = np.clip((q[:, a] - u0) / (u1 - u0), .01, .99), np.clip((q[:, b] - v0) / (v1 - v0), .01, .99)
    return np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * (1 - v)], 1)
def patch(cell, k): (x0, y0, x1, y1) = cell; k = np.asarray(k, float); return np.stack([x0 + (x1 - x0) * k[:, 0], y0 + (y1 - y0) * k[:, 1]], 1)


# ---- small solids

def box(size, at=(0, 0, 0), round=.01, kind=TRIM, color=(.02, .02, .02), rot=None, taper=(1, 1), uv=None, wheel=0):
    """A box with rounded edges: 44 triangles. taper: how large its top is in x and y. uv: cells for +x -x +y -y +z -z."""
    h = np.array(size, float) / 2; r = min(round, h.min() * .98); p, n, f, t = [], [], [], []; got = {}
    for ax in range(3):
        for s in (1, -1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; ids = []
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                q = np.zeros(3); q[ax] = s * h[ax]; q[u] = a * (h[u] - r); q[v] = b * (h[v] - r); m = np.zeros(3); m[ax] = s; ids.append(len(p)); got[(ax, s, tuple(int(x) for x in np.where(np.arange(3) == ax, s, np.where(np.arange(3) == u, a, b))))] = len(p); p.append(q); n.append(m); t.append((q, ax, s))
            f += [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])] if s > 0 else [(ids[0], ids[2], ids[1]), (ids[0], ids[3], ids[2])]
    def face(ids):
        a, b, c = (p[i] for i in ids[:3]); m = np.cross(b - a, c - a); want = sum(n[i] for i in ids[:3]); ids = ids if m @ want > 0 else ids[::-1]; f.extend([(ids[0], ids[k], ids[k + 1]) for k in range(1, len(ids) - 1)])
    if r > 0:
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for sb in (1, -1):
                for sc in (1, -1):
                    def cr(ax, s, sa): q = [0, 0, 0]; q[a] = sa; q[b] = sb; q[c] = sc; return got[(ax, s, tuple(q))]
                    face([cr(b, sb, -1), cr(b, sb, 1), cr(c, sc, 1), cr(c, sc, -1)])
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1): q = (sx, sy, sz); face([got[(0, sx, q)], got[(1, sy, q)], got[(2, sz, q)]])
    p, n = np.array(p), np.array(n); w = None
    if uv is not None:
        w = np.zeros((len(p), 2)) + WHITE
        for i, (q, ax, s) in enumerate(t):
            cell = uv.get((ax, s)) if isinstance(uv, dict) else uv
            if cell is None: continue
            a, b = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]; k = np.array([[q[a] / h[a] * (s if ax == 0 else -s if ax == 1 else 1) * .5 + .5, .5 - q[b] / h[b] * .5]]); w[i] = patch(cell, k)[0]
    k = (p[:, 2] / h[2] * .5 + .5)[:, None]; p[:, :2] *= 1 + (np.array(taper) - 1) * k
    R = np.eye(3) if rot is None else rot; m = Mesh(); return m.add(p @ R.T + np.array(at), n @ R.T, f, kind, color, w, wheel)

def lathe(profile, n=24, axis=1, at=(0, 0, 0), kind=TRIM, color=(.02, .02, .02), cell=None, wheel=0, smooth=35, start=0.0, sweep=360.0, color_of=None):
    """Turns (radius, along) points round an axis. Corners stay where the outline bends by more than smooth degrees. cell: u once round, v along the outline."""
    q = np.array(profile, float); d = unit(np.stack([q[1:, 0] - q[:-1, 0], q[1:, 1] - q[:-1, 1]], 1)); m = np.stack([d[:, 1], -d[:, 0]], 1); rows = []; run = np.concatenate([[0], np.cumsum(np.linalg.norm(q[1:] - q[:-1], axis=1))]); run /= run[-1]
    for i in range(len(q)):
        a, b = m[i - 1] if i else m[0], m[i] if i < len(m) else m[-1]
        if a @ b < math.cos(math.radians(smooth)): rows += [(q[i], a, run[i], False), (q[i], b, run[i], True)]
        else: rows.append((q[i], unit(a + b), run[i], True))
    full = abs(sweep) >= 360; ang = np.radians(start + np.arange(n + 1) * sweep / n); p, nn, t, f, cc = [], [], [], [], []; o = [(1, 2), (0, 2), (0, 1)][axis]
    for r, (pt, nm, k, _) in enumerate(rows):
        for a in range(n + 1):
            c, s = math.cos(ang[a]), math.sin(ang[a]); v, w = np.zeros(3), np.zeros(3); v[o[0]] = pt[0] * c; v[o[1]] = pt[0] * s; v[axis] = pt[1]; w[o[0]] = nm[0] * c; w[o[1]] = nm[0] * s; w[axis] = nm[1]; p.append(v); nn.append(w); t.append((.004 + a / n * .992, k)); cc.append(color if color_of is None else color_of(pt))
    for r in range(len(rows) - 1):
        if (rows[r][0] == rows[r + 1][0]).all(): continue
        for a in range(n):
            i, j = r * (n + 1) + a, (r + 1) * (n + 1) + a
            if rows[r][0][0] > 1e-6: f.append((i, i + 1, j + 1))
            if rows[r + 1][0][0] > 1e-6: f.append((i, j + 1, j))
    p, nn, f = np.array(p), np.array(nn), np.array(f); a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; bad = np.einsum('ij,ij->i', np.cross(b - a, c - a), nn[f].sum(1)) < 0; f[bad] = f[bad][:, ::-1]
    out = Mesh(); out.add(p + np.array(at), nn, f, kind, (1, 1, 1), None if cell is None else patch(cell, t), wheel); out.c[-1][:] = np.array(cc); return out

def tube(path, r, n=6, kind=TRIM, color=(.02, .02, .02), closed=False, caps=True, wheel=0):
    """A pipe along points, its radius the same or one for each."""
    q = np.array(path, float); rr = np.broadcast_to(np.asarray(r, float), (len(q),)); m = len(q); up = None; p, nn, f = [], [], []
    for i in range(m):
        d = unit((q[(i + 1) % m] if closed or i < m - 1 else q[i]) - (q[i - 1] if closed or i else q[i]))
        up = (np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([1., 0, 0])) if up is None else up; up = unit(up - d * (up @ d)); s = np.cross(d, up)
        for k in range(n): a = 2 * math.pi * k / n; w = up * math.cos(a) + s * math.sin(a); p.append(q[i] + w * rr[i]); nn.append(w)
    for i in range(m if closed else m - 1):
        for k in range(n): a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) % m * n + (k + 1) % n, (i + 1) % m * n + k; f += [(a, b, c), (a, c, d)]
    if caps and not closed:
        for i, s in ((0, -1), (m - 1, 1)):
            w = unit(q[i] - q[i + 1 if i == 0 else i - 1]); b0 = len(p)
            for k in range(n): p.append(p[i * n + k]); nn.append(w)
            f += [(b0, b0 + k, b0 + k + 1) for k in range(1, n - 1)]
    p, nn, f = np.array(p), np.array(nn), np.array(f); bad = np.einsum('ij,ij->i', np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), nn[f].sum(1)) < 0; f[bad] = f[bad][:, ::-1]
    return Mesh().add(p, nn, f, kind, color, None, wheel)

def ball(size, at=(0, 0, 0), n=10, m=7, kind=TRIM, color=(.02, .02, .02), rot=None, low=-90, wheel=0):
    p, nn, f = [], [], []; h = np.array(np.broadcast_to(np.asarray(size, float), (3,))) / 2
    for i in range(m):
        b = math.radians(low + (90 - low) * i / (m - 1))
        for k in range(n + 1): a = 2 * math.pi * k / n; v = np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]); p.append(v * h); nn.append(unit(v / h))
    for i in range(m - 1):
        for k in range(n):
            a, b = i * (n + 1) + k, (i + 1) * (n + 1) + k
            if i > 0 or low > -90: f.append((a, a + 1, b + 1))
            if i < m - 2: f.append((a, b + 1, b))
    R = np.eye(3) if rot is None else rot; return Mesh().add(np.array(p) @ R.T + np.array(at), np.array(nn) @ R.T, f, kind, color, None, wheel)

def plate(p, cell=None, kind=PICTURE, color=(1, 1, 1), n=1, both_=False):
    """A flat piece with four corners (first the lower left, then on round against the clock, seen from in front) and a piece of the picture on it."""
    p = np.array(p, float); m = unit(np.cross(p[1] - p[0], p[3] - p[0])); out = Mesh().add(p, [m] * 4, [(0, 1, 2), (0, 2, 3)], kind, color, None if cell is None else patch(cell, [(0, 1), (1, 1), (1, 0), (0, 0)]))
    return out

def lump(rings, level=0, kind=TRIM, color=(.02, .02, .02), at=(0, 0, 0), rot=None, bulge=(0, 0), uv=None):
    """A soft closed form from half rings, both sides of it."""
    P, Q = cage(rings, bulge=bulge); p, n, f = skin(P, Q, level, fine=level + 2); m = Mesh().add(p, n, f, kind, color, spread(uv, p)); m.mirror(); return Mesh().join(m, at, rot)
def ring8(w, z0, z1, r, mid=1.0):
    """A half ring for lump and cage: a rounded box w wide on each side, from z0 to z1."""
    r = min(r, w * .9, (z1 - z0) * .45); return [(0, z0), (w * .4, z0), (w - r * 1.6, z0), (w - r * .5, z0 + r * .25), (w, z0 + r), (w * mid, (z0 + z1) / 2), (w, z1 - r), (w - r * .5, z1 - r * .25), (w - r * 1.6, z1), (w * .4, z1), (0, z1)]


# ---- shade in corners

def shade(m, floor=True, looks=96, cell=.03, strength=1.0):
    """How much of all around each corner sees, from pictures of the depth along many ways; into the colours. A row of depth is kept for each way."""
    P, N, C, K, W, T, F = m.whole(); a, b, c = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    solid = K[F[:, 0]] != GLASS; rng = np.random.default_rng(1); many = np.maximum((area * solid / (cell * cell) * 5), solid * 1).astype(int); who = np.repeat(np.arange(len(F)), many); u, v = rng.random(len(who)), rng.random(len(who)); o = u + v > 1; u[o], v[o] = 1 - u[o], 1 - v[o]
    S = a[who] * (1 - u - v)[:, None] + b[who] * u[:, None] + c[who] * v[:, None]
    if floor:
        lo, hi = P.min(0) - 1.2, P.max(0) + 1.2; g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], cell), np.arange(lo[1], hi[1], cell)), -1).reshape(-1, 2); S = np.concatenate([S, np.concatenate([g, np.zeros((len(g), 1))], 1)])
    seen, all_ = np.zeros(len(P)), np.zeros(len(P)); Q = P + N * cell * 1.1
    for i in range(looks):
        z = 1 - (2 * i + 1) / looks; r = math.sqrt(1 - z * z); t = i * 2.399963; d = np.array([r * math.cos(t), r * math.sin(t), z])
        if floor and d[2] < -.05: w = np.maximum(N @ d, 0); all_ += w; seen += w * .25 * soft(0, 1.2, Q[:, 2]); continue
        x = unit(np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0])); y = np.cross(d, x); A = np.stack([S @ x, S @ y], 1); lo = A.min(0) - cell; n = ((A.max(0) - lo) / cell).astype(int) + 3
        ij = ((A - lo) / cell).astype(int); far = np.full(n[0] * n[1], -1e9); np.maximum.at(far, ij[:, 0] * n[1] + ij[:, 1], S @ d)
        w = np.maximum(N @ d, 0); B = np.clip(((np.stack([Q @ x, Q @ y], 1) - lo) / cell).astype(int), 0, n - 1); open_ = far[B[:, 0] * n[1] + B[:, 1]] <= Q @ d + cell * 1.2; all_ += w; seen += w * open_
    k = np.clip(seen / np.maximum(all_, 1e-6) * 1.25, 0, 1); k = 1 - strength * (1 - k); at = 0
    for q in range(len(m.c)): n = len(m.c[q]); m.c[q] = m.c[q] * np.maximum(k[at:at + n], .04)[:, None]; at += n
    return m


# ---- the file

# How far, in metres, each lighter shape may be from the true one; the first is what one sees from close.
OFF = [.0012, .005, .012, .03, .07, .16]

def write(path, m, title, extra=None, keep_inside=False):
    """Two materials: what is solid, and panes one looks through. Corners that are the same become one. Each has its lighter shapes with it, as lists of corners
    named in the extras of the part (hemo_lighter: list and metres it is off), which visual/model/gltf_shape.blood reads."""
    P, N, C, K, W, T, F = m.whole(); T = T + np.stack([K, W], 1) * STEP; P = np.stack([P[:, 0], P[:, 2], -P[:, 1]], 1); N = np.stack([N[:, 0], N[:, 2], -N[:, 1]], 1)
    C16 = np.round(np.clip(C, 0, 1) * 65535).astype(np.uint16); A = np.concatenate([np.round(P * 20000), np.round(N * 500), np.round(T * 8192), np.round(C16 / 256)], 1).astype(np.int64); _, first, back_ = np.unique(A, axis=0, return_index=True, return_inverse=True); back_ = back_.reshape(-1)
    F = back_[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; P, N, C16, K, T, W = P[first], N[first], C16[first], K[first], T[first], W[first]
    P, N, who, shapes = lighter(P, N, T, C16 / 65535, K.astype(int) + 64 * W.astype(int), F, OFF, () if keep_inside else (INSIDE, SKIN, CLOTH), .07); C16, K, T = C16[who], K[who], T[who]
    shapes = [np.array(s, int).reshape(-1, 3) for s in shapes]; F = shapes[0]; print(title, [len(s) for s in shapes])
    data, views, acc, prims = b'', [], [], []
    def put(a, kind, comp, target, norm=False, box_=False):
        nonlocal data
        raw = a.tobytes(); views.append({'buffer': 0, 'byteOffset': len(data), 'byteLength': len(raw), 'target': target}); data += raw + b'\0' * (-len(raw) % 4)
        # Short numbers have a fourth that says nothing: every corner begins at a whole four bytes.
        if kind == 'VEC3': views[-1]['byteStride'] = len(raw) // len(a); a = a[:, :3]
        q = {'bufferView': len(views) - 1, 'componentType': comp, 'count': a.shape[0] if a.ndim > 1 else a.size, 'type': kind}
        if norm: q['normalized'] = True
        if box_: q['min'], q['max'] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        acc.append(q); return len(acc) - 1
    count = 0; low_ = P.min(0); span = float((P.max(0) - low_).max())
    small = lambda a, n: (a.astype('<u2'), 'SCALAR', 5123, 34963) if n < 65536 else (a.astype('<u4'), 'SCALAR', 5125, 34963)
    for mat, pick in ((0, lambda f: (K[f[:, 0]] != GLASS) & (K[f[:, 0]] != SHADE)), (1, lambda f: (K[f[:, 0]] == GLASS) | (K[f[:, 0]] == SHADE))):
        mine = [s[pick(s)] for s in shapes]; f = mine[0]
        if not len(f): continue
        ids = np.unique(np.concatenate(mine)); to = np.zeros(len(P), int); to[ids] = np.arange(len(ids)); count += len(f)
        rgba = np.concatenate([C16[ids], np.full((len(ids), 1), 65535, np.uint16)], 1)
        prims.append({'attributes': {'POSITION': put(np.concatenate([np.round((P[ids] - low_) / span * 65535), np.zeros((len(ids), 1))], 1).astype('<u2'), 'VEC3', 5123, 34962, True, box_=True), 'NORMAL': put(np.concatenate([np.round(unit(N[ids]) * 127), np.zeros((len(ids), 1))], 1).astype('i1'), 'VEC3', 5120, 34962, True), 'TEXCOORD_0': put(T[ids].astype('<f4'), 'VEC2', 5126, 34962), 'COLOR_0': put(rgba, 'VEC4', 5123, 34962, True)}, 'indices': put(*small(to[f].ravel(), len(ids))), 'material': mat, 'extras': {'hemo_lighter': [x for s, e in zip(mine[1:], OFF[1:]) if len(s) for x in (put(*small(to[s].ravel(), len(ids))), e)]}})
    tex = {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 1}}
    doc = {'asset': {'version': '2.0', 'generator': 'hemo tools/world/cars.py', 'copyright': 'CC0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'], 'nodes': [{'mesh': 0, 'name': title, 'scale': [span] * 3, 'translation': [float(x) for x in low_]}], 'meshes': [{'name': title, 'primitives': prims}],
           'materials': [{'name': 'hemo_ride', 'doubleSided': True, 'pbrMetallicRoughness': {**tex, 'metallicFactor': 0.0, 'roughnessFactor': .45}, 'normalTexture': {'index': 2}}, {'name': 'hemo_ride_pane', 'alphaMode': 'BLEND', 'pbrMetallicRoughness': {'baseColorFactor': [.02, .025, .03, .42], 'metallicFactor': 0.0, 'roughnessFactor': .05}}],
           'textures': [{'source': i, 'sampler': 0} for i in range(3)], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'images': [{'uri': u} for u in ('skin.webp', 'skin-rough.webp', 'skin-form.webp')],
           'buffers': [{'byteLength': len(data)}], 'bufferViews': views, 'accessors': acc}
    lo, hi = (P[np.unique(F)].min(0), P[np.unique(F)].max(0))
    if extra: extra['high'], extra['low'] = round(float(hi[1] - lo[1]), 4), round(float(lo[1]), 4)
    if extra: doc['nodes'][0]['extras'] = extra
    j = json.dumps(doc, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 20 + len(j) + 8 + len(data)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(data), 0x004E4942) + data)
    return count, len(P), len(j) + len(data)
