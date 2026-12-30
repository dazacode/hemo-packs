"""What buildings are put together with: reads the pieces of a glTF kit, joins them by surface, wears them down and writes a GLB.
Only Python's own library.

Wear is worked out here once and kept in the colours of the corners, so that it costs nothing in the picture: soft shadows (occlusion) from a grid of filled
cells, dirt at the foot of walls, moss and stains on roofs, lighter edges. The way edges are found follows bake_mesh_wear in Bloodshot
(src/shading/materials/weathering.blood, MIT, see THIRD-PARTY-NOTICES.md).
"""
import json, math, os, struct

KINDS = {5121: ('B', 1, 255), 5123: ('H', 2, 65535), 5125: ('I', 4, 1), 5126: ('f', 4, 1), 5120: ('b', 1, 127), 5122: ('h', 2, 32767)}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])
cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def unit(a): l = math.sqrt(dot(a, a)); return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 1.0, 0.0)
def soft(a, b, x): k = max(0.0, min(1.0, (x - a) / (b - a))); return k * k * (3 - 2 * k)
mix = lambda a, b, k: tuple(p + (q - p) * k for p, q in zip(a, b))
def color(text): return tuple(((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(text[k:k + 2], 16) / 255 for k in (0, 2, 4)))


class Turn:
    """Size, then turns about x, z and y (degrees), then a shift."""
    def __init__(self, at=(0, 0, 0), ry=0, size=1.0, rx=0, rz=0):
        self.at, self.size = at, size if isinstance(size, tuple) else (size,) * 3
        rows = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
        for deg, i, j in ((rx, 1, 2), (rz, 0, 1), (ry, 2, 0)):
            if not deg: continue
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); m = [list(r) for r in rows]
            for k in range(3): a, b = rows[i][k], rows[j][k]; m[i][k], m[j][k] = a * c - b * s, a * s + b * c
            rows = tuple(tuple(r) for r in m)
        self.rows, self.flips = rows, self.size[0] * self.size[1] * self.size[2] < 0
    def way(self, p): return tuple(dot(r, p) for r in self.rows)
    def point(self, p): q = self.way((p[0] * self.size[0], p[1] * self.size[1], p[2] * self.size[2])); return (q[0] + self.at[0], q[1] + self.at[1], q[2] + self.at[2])
    def normal(self, n): return unit(self.way((n[0] / self.size[0], n[1] / self.size[1], n[2] / self.size[2])))


class Kit:
    """Pieces by name out of folders of .gltf files. `paint` names the shared surface for each of the kit's materials."""
    def __init__(self, folders, paint): self.folders, self.paint, self.have = folders, paint, {}

    def piece(self, name):
        if name in self.have: return self.have[name]
        path = next(p for p in (os.path.join(f, name + '.gltf') for f in self.folders) if os.path.exists(p))
        with open(path) as f: j = json.load(f)
        data = [open(os.path.join(os.path.dirname(path), os.path.basename(b['uri'])), 'rb').read() for b in j['buffers']]

        def read(i):
            a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; code, size, top = KINDS[a['componentType']]; w = WIDTH[a['type']]
            at, step = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride') or size * w
            rows = [struct.unpack_from('<%d%s' % (w, code), data[v['buffer']], at + k * step) for k in range(a['count'])]
            return [tuple(x / top for x in r) for r in rows] if a.get('normalized') else rows
        out = []

        def walk(i, over):
            n = j['nodes'][i]; q = n.get('rotation', (0, 0, 0, 1)); t = n.get('translation', (0, 0, 0)); s = n.get('scale', (1, 1, 1))
            def spin(p): u = tuple(2 * x for x in cross(q[:3], p)); w = cross(q[:3], u); return tuple(p[k] + q[3] * u[k] + w[k] for k in range(3))
            place = lambda p: over[0](tuple(a + b for a, b in zip(spin(tuple(a * b for a, b in zip(p, s))), t)))
            way = lambda p: over[1](spin(tuple(a / b for a, b in zip(p, s))))
            if 'mesh' in n:
                for p in j['meshes'][n['mesh']]['primitives']:
                    a = p['attributes']; places = [place(v) for v in read(a['POSITION'])]
                    tint = [c[:3] for c in read(a['COLOR_0'])] if 'COLOR_0' in a else [(1.0, 1.0, 1.0)] * len(places)
                    out.append((self.paint.get(j['materials'][p['material']]['name'], 'wood'), j['materials'][p['material']]['name'], places, [unit(way(v)) for v in read(a['NORMAL'])], read(a['TEXCOORD_0']), tint, [k[0] for k in read(p['indices'])]))
            for c in n.get('children', []): walk(c, (place, way))
        for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, (lambda p: p, lambda p: p))
        self.have[name] = out
        return out


class Part:
    """Triangles by surface. A corner is (place, normal, uv, colour)."""
    def __init__(self): self.faces = {}
    def list(self, paint): return self.faces.setdefault(paint, [])


class Thing:
    """What is being put together. `into` chooses the still part or one that turns."""
    def __init__(self, kit): self.kit, self.parts, self.turning, self.over = kit, {'': Part()}, {}, None

    def add(self, name, x=0, y=0, z=0, ry=0, size=1.0, rx=0, rz=0, into='', tint=None, swap=None, only=None, plain=()):
        """`tint`: colours by surface. `swap`: other surfaces for some. `only`: a test on a triangle's middle, in the piece's own space. `plain`: surfaces that forget the colours the kit gave them."""
        t = Turn((x, y, z), ry, size, rx, rz); part = self.parts.setdefault(into, Part())
        for paint, _raw, places, normals, uvs, own, tris in self.kit.piece(name):
            paint = (swap or {}).get(paint, paint); c = (tint or {}).get(paint, (1, 1, 1)); mine = part.list(paint)
            if paint in plain: own = [(1, 1, 1)] * len(own)
            if paint == 'glass': uvs = self.panes(places, normals, t.at)
            rows = [(t.point(p), t.normal(n), uv, tuple(a * b for a, b in zip(o, c))) for p, n, uv, o in zip(places, normals, uvs, own)]
            if self.over: rows = [(self.over.point(p), self.over.normal(n), uv, o) for p, n, uv, o in rows]
            for k in range(0, len(tris), 3):
                a, b, d = tris[k:k + 3]
                if only and not only(tuple((places[a][m] + places[b][m] + places[d][m]) / 3 for m in range(3))): continue
                mine.append((rows[a], rows[d], rows[b]) if t.flips else (rows[a], rows[b], rows[d]))
        return self

    lit = .62  # how many windows have somebody at home

    def panes(self, places, normals, at):
        """The kit's glass has no picture: each window gets the lit or the dark half of ours, whole."""
        k = 0 if sum(abs(n[2]) for n in normals) > sum(abs(n[0]) for n in normals) else 2
        a, b = [p[k] for p in places], [p[1] for p in places]; home = noise(at[0] * 3.1 + 11, at[1] * 2.3, at[2] * 3.7, 4) < .5 + (self.lit - .5) * .5
        u0, w = min(a), max(max(a) - min(a), 1e-6); v0, h = max(b), max(max(b) - min(b), 1e-6)
        return [((.01 + .48 * (x - u0) / w) + (0 if home else .5), .02 + .96 * (v0 - y) / h) for x, y in zip(a, b)]

    def block(self, paint, lo, hi, tint=(1, 1, 1), into='', per=2.2, strip=None, skip=''):
        """A box whose picture lies on it at one size everywhere, `per` units to a repeat; with `strip` its sides use a band of a trim sheet. `skip`: sides left out (x X y Y z Z)."""
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        def side(name, corners, wide, high, shift):
            if name in skip: return
            nu, nv = max(1, round(wide / 2.4)), 1 if strip else max(1, round(high / 2.4)); a, b, _c, d = corners
            at = lambda i, j: tuple(a[k] + (b[k] - a[k]) * i / nu + (d[k] - a[k]) * j / nv for k in range(3))
            def uv(i, j): return (shift + wide * i / nu / per, (strip[1] + (strip[0] - strip[1]) * j / nv) if strip else -(a[1] if name in 'xXzZ' else 0) / per - high * j / nv / per)
            for i in range(nu):
                for j in range(nv): self.face(paint, [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], [uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)], tint, into)
        side('Z', [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], x1 - x0, y1 - y0, x0 / per)
        side('z', [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], x1 - x0, y1 - y0, -x1 / per)
        side('X', [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], z1 - z0, y1 - y0, -z1 / per)
        side('x', [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], z1 - z0, y1 - y0, z0 / per)
        side('Y', [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], x1 - x0, z1 - z0, x0 / per)
        side('y', [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], x1 - x0, z1 - z0, x0 / per)
        return self

    def tube(self, paint, x, z, rings, sides=8, tint=(1, 1, 1), into='', per=2.2, turn=.5, smooth=False, cap=False, whole=False):
        """Rings of (radius, height) from below. `whole`: the picture goes round a whole number of times, else every side starts anew, as roof tiles do."""
        at = lambda r, y, k: (x + r * math.sin((k + turn) * math.tau / sides), y, z + r * math.cos((k + turn) * math.tau / sides))
        for (r0, y0), (r1, y1) in zip(rings, rings[1:]):
            high = math.hypot(r1 - r0, y1 - y0) or 1e-6; step = 2 * math.sin(math.pi / sides); times = max(1, round(max(r0, r1) * step * sides / per))
            for k in range(sides):
                four = [at(r0, y0, k), at(r0, y0, k + 1), at(r1, y1, k + 1), at(r1, y1, k)]; v = -y0 / per
                if whole or smooth: uv = [(k / sides * times, v), ((k + 1) / sides * times, v), ((k + 1) / sides * times, v - high / per), (k / sides * times, v - high / per)]
                else: a, b = r0 * step / 2 / per, r1 * step / 2 / per; uv = [(-a, v), (a, v), (b, v - high / per), (-b, v - high / per)]
                n = None
                if smooth: s = (r0 - r1) / high; c = (y1 - y0) / high; n = [unit((math.sin((j + turn) * math.tau / sides) * c, s, math.cos((j + turn) * math.tau / sides) * c)) for j in (k, k + 1, k + 1, k)]
                if r1 < 1e-4: four, uv, n = four[:3], uv[:3], n and n[:3]
                if r0 < 1e-4: four, uv, n = [four[0], four[2], four[3]], [uv[0], uv[2], uv[3]], n and [n[0], n[2], n[3]]
                self.face(paint, four, uv, tint, into, n)
        if cap: r, y = rings[-1]; self.face(paint, [at(r, y, k) for k in range(sides)], [(at(r, y, k)[0] / per, at(r, y, k)[2] / per) for k in range(sides)], tint, into)
        return self

    def face(self, paint, corners, uvs, tint=(1, 1, 1), into='', normals=None):
        """A flat shape with its corners against the clock."""
        n = unit(cross(sub(corners[1], corners[0]), sub(corners[2], corners[0]))); rows = [(tuple(p), normals[i] if normals else n, uv, tint) for i, (p, uv) in enumerate(zip(corners, uvs))]
        if self.over: rows = [(self.over.point(p), self.over.normal(m), uv, o) for p, m, uv, o in rows]
        mine = self.parts.setdefault(into, Part()).list(paint)
        for k in range(1, len(rows) - 1): mine.append((rows[0], rows[k], rows[k + 1]))
        return self

    def rail(self, paint, points, wide, high, strip, tint=(1, 1, 1), into='', long=.5, closed=False):
        """A bar that follows a line of points without gaps at the bends; its sides stand upright."""
        n = len(points); rings = []; along = 0.0; dots = [0.0]
        for a, b in zip(points, points[1:] + points[:1]): along += math.dist(a, b); dots.append(along)
        for i, p in enumerate(points):
            back, on = points[i - 1] if i or closed else p, points[(i + 1) % n] if i < n - 1 or closed else p
            flat = lambda a, b: unit((b[0] - a[0], 0, b[2] - a[2])) if math.dist(a, b) > 1e-6 else None
            d0, d1 = flat(back, p), flat(p, on); d0, d1 = d0 or d1, d1 or d0; m = unit((d0[0] + d1[0], 0, d0[2] + d1[2])); w = wide / 2 / max(.3, m[0] * d0[0] + m[2] * d0[2]); side = (m[2], 0, -m[0])
            rings.append([(p[0] + side[0] * s * w, p[1] + t * high / 2, p[2] + side[2] * s * w) for s, t in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        v0, v1 = strip
        for i in range(n if closed else n - 1):
            a, b = rings[i], rings[(i + 1) % n]; u0, u1 = dots[i] * long, dots[i + 1] * long
            for k in range(4): self.face(paint, [b[k], a[k], a[(k + 1) % 4], b[(k + 1) % 4]], [(u1, v0), (u0, v0), (u0, v1), (u1, v1)], tint, into)
        if not closed:
            for r in (rings[0][::-1], rings[-1]): self.face(paint, r, [(.02, v0), (.02, v1), (.12, v1), (.12, v0)], tint, into)
        return self

    def sheet(self, paint, at, nu, nv, uv, tint=(1, 1, 1), into='', both=False):
        """Bent cloth: at(u, v) gives places for u and v from 0 to 1, the light runs smoothly over it. `uv` is the part of the picture, (u from, v from, u to, v to)."""
        def corner(i, j):
            u, v = i / nu, j / nv; e = .02; a, b, c, d = at(u + e, v), at(u - e, v), at(u, v + e), at(u, v - e); return at(u, v), unit(cross(sub(a, b), sub(c, d))), (uv[0] + (uv[2] - uv[0]) * u, uv[3] + (uv[1] - uv[3]) * v)
        for i in range(nu):
            for j in range(nv): four = [corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)]; self.face(paint, [c[0] for c in four], [c[2] for c in four], tint, into, [c[1] for c in four])
        return self

    def beam(self, paint, a, b, wide, high, strip, tint=(1, 1, 1), into='', long=.5, ends=None, up=(0, 1, 0)):
        """A timber or a stone bar from a to b. `strip` is the band (v from, v to) of a trim sheet its sides use, `long` how much of the sheet one unit takes along it."""
        d = unit(sub(b, a)); side = unit(cross(up, d)) if abs(dot(up, d)) < .99 else (1, 0, 0); top = cross(d, side); l = math.dist(a, b) * long
        at = lambda o, s, t: tuple(o[k] + side[k] * s * wide / 2 + top[k] * t * high / 2 for k in range(3))
        v0, v1 = strip; shift = (a[0] * .37 + a[1] * .61 + a[2] * .23) % 1
        for (s0, t0), (s1, t1) in (((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, -1))):
            self.face(paint, [at(b, s0, t0), at(a, s0, t0), at(a, s1, t1), at(b, s1, t1)], [(shift + l, v0), (shift, v0), (shift, v1), (shift + l, v1)], tint, into)
        u0, w0, u1, w1 = ends or (.02, v0, .02 + (v1 - v0), v1)
        for o, order in ((a, ((-1, -1), (-1, 1), (1, 1), (1, -1))), (b, ((1, -1), (1, 1), (-1, 1), (-1, -1)))):
            self.face(paint, [at(o, s, t) for s, t in order], [(u0 if s < 0 else u1, w0 if t < 0 else w1) for s, t in order], tint, into)
        return self

    def axle(self, into, at, axis, seconds): self.turning[into] = (at, axis, seconds); return self

    def turned(self, ry, size=1.0):
        """All of it turned and sized: the pieces are put together looking to +z at the kit's own size."""
        t = Turn((0, 0, 0), ry, size)
        for name, part in self.parts.items():
            for paint, faces in part.faces.items(): part.faces[paint] = [tuple((t.point(p), t.normal(n), uv, c) for p, n, uv, c in f) for f in faces]
        self.turning = {k: (t.point(at), t.way(axis), s) for k, (at, axis, s) in self.turning.items()}
        return self


# ---- wear

def noise(x, y, z, seed=0):
    """Smooth noise from 0 to 1."""
    i, j, k = math.floor(x), math.floor(y), math.floor(z); u, v, w = (soft(0, 1, a - b) for a, b in ((x, i), (y, j), (z, k)))
    def at(a, b, c):
        h = (a * 374761393 + b * 668265263 + c * 2147483647 + seed * 974711) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        return ((h ^ (h >> 16)) & 0xffff) / 65535
    line = lambda b, c: at(i, b, c) + (at(i + 1, b, c) - at(i, b, c)) * u
    plane = lambda c: line(j, c) + (line(j + 1, c) - line(j, c)) * v
    return plane(k) + (plane(k + 1) - plane(k)) * w


class Cells:
    """The space around a thing as filled and empty cells; the empty ones that open air reaches are marked."""
    def __init__(self, faces, h):
        lo = [min(c[0][k] for f in faces for c in f) for k in range(3)]; hi = [max(c[0][k] for f in faces for c in f) for k in range(3)]
        self.h, self.lo = h, [v - 3 * h for v in lo]; self.n = [int((b - a) / h) + 7 for a, b in zip(lo, hi)]
        nx, ny, nz = self.n; self.full = full = bytearray(nx * ny * nz); lx, ly, lz = self.lo
        for f in faces:
            a, b, c = f[0][0], f[1][0], f[2][0]; ab, ac = sub(b, a), sub(c, a)
            steps = max(1, int(max(math.dist(a, b), math.dist(a, c), math.dist(b, c)) / (h * .6)) + 1)
            for i in range(steps + 1):
                s = i / steps
                for j in range(steps - i + 1):
                    t = j / steps
                    full[(int((a[2] + ab[2] * s + ac[2] * t - lz) / h) * ny + int((a[1] + ab[1] * s + ac[1] * t - ly) / h)) * nx + int((a[0] + ab[0] * s + ac[0] * t - lx) / h)] = 1
        air = self.air = bytearray(len(full)); stack = [0]; air[0] = 1; steps = (1, -1, nx, -nx, nx * ny, -nx * ny); size = len(full)
        while stack:
            p = stack.pop()
            for d in steps:
                q = p + d
                if 0 <= q < size and not air[q] and not full[q]: air[q] = 1; stack.append(q)

    def at(self, p):
        i = [int((p[k] - self.lo[k]) / self.h) for k in range(3)]
        return (i[2] * self.n[1] + i[1]) * self.n[0] + i[0] if all(0 <= i[k] < self.n[k] for k in range(3)) else -1

    def seen(self, face):
        """Whether open air touches the front of a triangle."""
        a, b, c = (v[0] for v in face); n = unit(cross(sub(b, a), sub(c, a))); steps = min(8, max(1, int(max(math.dist(a, b), math.dist(a, c), math.dist(b, c)) / .4)))
        for i in range(steps + 1):
            for j in range(steps - i + 1):
                s, t = (i + .34) / (steps + 1), (j + .33) / (steps + 1); p = tuple(a[k] + (b[k] - a[k]) * s + (c[k] - a[k]) * t for k in range(3))
                for far in (.6, 1.0, 1.5, 2.1):
                    q = self.at(tuple(p[k] + n[k] * self.h * far for k in range(3)))
                    if q < 0 or self.air[q]: return True
                    if not self.full[q]: break  # a room without a way out
                else:
                    # Stuck in something thin or narrow: it counts as seen when air is right beside it.
                    q = self.at(tuple(p[k] + n[k] * self.h for k in range(3))); nx, ny = self.n[0], self.n[1]
                    if any(0 <= (o := q + x + (y + z * ny) * nx) < len(self.air) and self.air[o] for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)): return True
        return False

    DIRS = [(math.cos(k * 2.399963) * math.sqrt(1 - y * y), y, math.sin(k * 2.399963) * math.sqrt(1 - y * y)) for k in range(40) for y in [1 - (k + .5) / 20]]

    def shade(self, p, n, reach, ground):
        """How much of the sky over a corner is covered, 0 to 1; what is near covers more."""
        h, full, (nx, ny, nz), (lx, ly, lz) = self.h, self.full, self.n, self.lo; most = int(reach / h); sum_ = weight = 0.0
        x0, y0, z0 = (p[k] + n[k] * h * 1.1 for k in range(3))
        for d in self.DIRS:
            w = d[0] * n[0] + d[1] * n[1] + d[2] * n[2]
            if w < .12: continue
            weight += w
            for s in range(1, most):
                y = y0 + d[1] * h * s
                if y < ground: sum_ += w * .75 * (1 - s / most); break
                i, j, k = int((x0 + d[0] * h * s - lx) / h), int((y - ly) / h), int((z0 + d[2] * h * s - lz) / h)
                if not (0 <= i < nx and 0 <= j < ny and 0 <= k < nz): break
                if full[(k * ny + j) * nx + i]: sum_ += w * (1 - s / most) ** .7; break
        return sum_ / weight if weight else 0.0


def cut(faces, y):
    """Cuts triangles at a height, so that dirt can end there."""
    out = []
    for f in faces:
        up = [c for c in f if c[0][1] > y + 1e-4]; down = [c for c in f if c[0][1] < y - 1e-4]
        if not up or not down: out.append(f); continue
        ring = []
        for a, b in zip(f, f[1:] + f[:1]):
            ring.append(a)
            if (a[0][1] - y) * (b[0][1] - y) < -1e-9:
                k = (y - a[0][1]) / (b[0][1] - a[0][1]); ring.append((mix(a[0], b[0], k), unit(mix(a[1], b[1], k)), mix(a[2], b[2], k), mix(a[3], b[3], k)))
        for keep in (lambda c: c[0][1] >= y - 1e-4, lambda c: c[0][1] <= y + 1e-4):
            r = [c for c in ring if keep(c)]
            out.extend((r[0], r[k], r[k + 1]) for k in range(1, len(r) - 1))
    return out


WALLS, ROOFS, NONE_ = {'plaster', 'rubble', 'brick', 'stone', 'wood'}, {'tiles', 'slate'}, {'glass', 'leaf'}
GRIME, MOSS, STAIN = (.50, .43, .33), (.34, .62, .30), (.62, .56, .52)


def worn(thing, h=.13, moss=.5, dirt=1.0, hide=True, ground=0.0, reach=1.8, seed=1):
    """Takes out what nobody can see and paints the wear into the corners' colours."""
    for name, part in thing.parts.items():
        core = part.faces.pop('_core', [])
        if 'leaf' in part.faces and not name: part.faces['leaf'] = [f for f in part.faces['leaf'] if min(c[0][1] for c in f) > ground]  # no leaf grows into the earth
        everything = [f for paint, faces in part.faces.items() if paint != 'leaf' for f in faces]
        if not everything: continue
        cells = Cells(everything, h); lost = 0
        for paint, faces in list(part.faces.items()):
            faces = [f for f in faces if (lambda n: dot(n, n) > 1e-14)(cross(sub(f[1][0], f[0][0]), sub(f[2][0], f[0][0])))]
            if hide and not name and paint not in NONE_: was = len(faces); faces = [f for f in faces if cells.seen(f)]; lost += was - len(faces)
            if dirt and not name and paint in ('plaster', 'rubble', 'brick'): faces = cut(cut(faces, ground + .55), ground + 1.6)
            part.faces[paint] = faces
        # Edges: how far the triangles around a place fall away from its plane (positive) or rise from it.
        sums, bend = {}, {}; key = lambda p: (round(p[0], 3), round(p[1], 3), round(p[2], 3))
        for paint, faces in part.faces.items():
            if paint in NONE_: continue
            for f in faces:
                n = cross(sub(f[1][0], f[0][0]), sub(f[2][0], f[0][0]))
                for c in f: k = key(c[0]); s = sums.get(k, (0, 0, 0)); sums[k] = (s[0] + n[0], s[1] + n[1], s[2] + n[2])
        for paint, faces in part.faces.items():
            if paint in NONE_: continue
            for f in faces:
                for a in f:
                    k = key(a[0]); n = unit(sums[k]); s, m = bend.get(k, (0.0, 0))
                    for b in f:
                        if b is not a: d = sub(b[0], a[0]); l = math.sqrt(dot(d, d)); s, m = s - dot(d, n) / max(l, 1e-9), m + 1
                    bend[k] = s, m
        have = {}
        for paint, faces in part.faces.items():
            out = []
            for f in faces:
                row = []
                for p, n, uv, c in f:
                    k = (key(p), tuple(round(v, 1) for v in n), paint)
                    if k not in have:
                        if paint == 'glass': have[k] = (1, 1, 1)
                        else:
                            occ = cells.shade(p, n, reach, ground - .02); w = (1 - .72 * occ,) * 3; w = (w[0], w[1] * (1 - occ * .04), w[2] * (1 - occ * .03))
                            s, m = bend.get(k[0], (0, 1)); edge = s / max(m, 1)
                            speck = noise(p[0] * .9 + 7, p[1] * .9, p[2] * .9, seed); w = tuple(v * (.91 + .09 * speck) for v in w)
                            if edge > .06: w = tuple(v * (1 + .16 * min(1, (edge - .06) * 4)) for v in w)
                            if not name and dirt and paint in WALLS:
                                k_ = dirt * (1 - soft(.05, 1.5, p[1] - ground + (noise(p[0] * 1.3, 3, p[2] * 1.3, seed) - .5) * .5)); w = tuple(v * a for v, a in zip(w, mix((1, 1, 1), GRIME, .72 * k_)))
                            if paint in ROOFS:
                                patch = noise(p[0] * .55, p[1] * .55, p[2] * .55, seed + 5) * .65 + noise(p[0] * 1.7, p[1] * 1.7, p[2] * 1.7, seed + 6) * .35
                                w = tuple(v * a for v, a in zip(w, mix((1, 1, 1), STAIN, soft(.35, .75, noise(p[0] * .4, p[1] * .15, p[2] * .4, seed + 9)))))
                                if n[1] > .2: w = tuple(v * a for v, a in zip(w, mix((1, 1, 1), MOSS, soft(.98 - moss * .8, 1.34 - moss * .8, patch + .12 * occ) * .7)))
                            have[k] = w
                    w = have[k]; row.append((p, n, uv, tuple(max(0.0, min(1.0, a * b)) for a, b in zip(c, w))))
                out.append(tuple(row))
            part.faces[paint] = out
        if core: part.faces.setdefault('plaster', []).extend(core)
        thing.lost = getattr(thing, 'lost', 0) + lost
    return thing


# ---- packing (EXT_meshopt_compression: the forms visual/model/meshopt.blood opens)

def pack_corners(raw, stride):
    count = len(raw) // stride; out = bytearray([0xA0]); most = min(8192 // stride & ~15, 256); last = bytearray(raw[:stride])
    for first in range(0, count, most):
        n = min(most, count - first); groups = (n + 15) // 16
        for k in range(stride):
            lane = bytearray(); v = last[k]
            for i in range(n): b = raw[(first + i) * stride + k]; d = (b - v) & 255; lane.append(((d << 1) & 255) ^ (255 if d & 128 else 0)); v = b
            last[k] = v; lane.extend(bytes(groups * 16 - n)); heads, body = bytearray((groups + 3) // 4), bytearray()
            for g in range(groups):
                x = lane[g * 16:g * 16 + 16]; best = (0, b'') if not any(x) else (3, bytes(x))
                if best[0]:
                    for mode, bits in ((1, 2), (2, 4)):
                        top = (1 << bits) - 1; more = bytes(v for v in x if v >= top); small = bytearray(bits * 2)
                        for i, v in enumerate(x): small[i * bits // 8] |= min(v, top) << (8 - bits - i * bits % 8)
                        if len(small) + len(more) < len(best[1]): best = (mode, bytes(small) + more)
                heads[g // 4] |= best[0] << (g % 4 * 2); body.extend(best[1])
            out.extend(heads); out.extend(body)
    return bytes(out) + bytes(max(0, 32 - stride)) + bytes(raw[:stride])


def pack_faces(index):
    codes, data, edges, verts, next_, last = bytearray(), bytearray(), [], [], 0, 0

    def far(v):
        nonlocal last
        d = v - last; last = v; z = (d << 1) ^ (-1 if d < 0 else 0)
        while z > 127: data.append(z & 127 | 128); z >>= 7
        data.append(z)
    for t in range(0, len(index), 3):
        tri = index[t:t + 3]; hit = None
        for r in range(3):
            a, b, c = tri[r], tri[(r + 1) % 3], tri[(r + 2) % 3]
            for x in range(min(15, len(edges))):
                if edges[-1 - x] == (a, b): hit = (x, a, b, c); break
            if hit: break
        if hit:
            x, a, b, c = hit
            if c == next_: codes.append(x << 4); next_ += 1; verts.append(c)
            elif c in verts[-12:][::-1][1:]: codes.append(x << 4 | next(y for y in range(1, 13) if verts[-1 - y] == c))
            else: codes.append(x << 4 | 15); far(c); verts.append(c)
            edges += [(c, b), (a, c)]
        else:
            r = next((r for r in range(3) if tri[r] == next_), 0); a, b, c = tri[r], tri[(r + 1) % 3], tri[(r + 2) % 3]; new = a == next_; after = next_ + new
            def look(v): return next((z for z in range(1, 15) if z <= len(verts) and verts[-z] == v), 15)
            z = 0 if b == after else look(b); after += z == 0; w = 0 if c == after else look(c)
            if new and z == 0 and w == 0: codes.append(0xF0)
            else:
                if z == 0 and w == 0: z = 15; w = look(c)  # both new after an old one would read as "begin again"
                codes.append(0xFE if new else 0xFF); data.append(z << 4 | w)
            if new: next_ += 1
            else: far(a)
            if z == 0: next_ += 1
            elif z == 15: far(b)
            if w == 0: next_ += 1
            elif w == 15: far(c)
            edges += [(b, a), (c, b), (a, c)]; verts.append(a)
            if z in (0, 15): verts.append(b)
            if w in (0, 15): verts.append(c)
        edges, verts = edges[-16:], verts[-16:]
    return bytes([0xE1]) + bytes(codes) + bytes(data) + bytes(16)


# ---- writing

def write(path, thing, looks, folder='paint/', fine=1024., grain=4096, shades=1):
    """One mesh with a piece for each surface. `looks`: a glTF material for each, with names of pictures in place of numbers."""
    out, views, access, nodes, meshes, materials, images, plain = bytearray(), [], [], [], [], [], [], 0

    def put(raw, stride=0, count=0, mode=None, target=None):
        nonlocal plain
        packed = pack_corners(raw, stride) if mode == 'ATTRIBUTES' else pack_faces(struct.unpack('<%d%s' % (count, 'H' if stride == 2 else 'I'), raw)) if mode else raw
        while len(out) % 4: out.append(0)
        if mode:
            views.append({'buffer': 1, 'byteOffset': plain, 'byteLength': len(raw), **({'byteStride': stride} if mode == 'ATTRIBUTES' else {}), 'target': target, 'extensions': {'EXT_meshopt_compression': {'buffer': 0, 'byteOffset': len(out), 'byteLength': len(packed), 'byteStride': stride, 'count': count, 'mode': mode}}})
            plain += len(raw) + (-len(raw) % 4)
        else: views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(raw)})
        out.extend(packed); return len(views) - 1

    def table(rows, kind, code, comp, box=False, normal=False, corners=False):
        raw = b''.join(struct.pack('<%d%s' % (len(r), code), *r) for r in rows); stride = len(raw) // len(rows)
        if corners: raw = b''.join(raw[i:i + stride] + bytes(-stride % 4) for i in range(0, len(raw), stride)); stride += -stride % 4
        a = {'bufferView': put(raw, stride, len(rows), 'ATTRIBUTES', 34962) if corners else put(raw), 'componentType': comp, 'count': len(rows), 'type': kind}
        if normal: a['normalized'] = True
        if box: a['min'], a['max'] = [min(r[k] for r in rows) for k in range(len(rows[0]))], [max(r[k] for r in rows) for k in range(len(rows[0]))]
        access.append(a); return len(access) - 1

    def material(paint):
        for k, m in enumerate(materials):
            if m['name'] == paint: return k
        def picture(v):
            if isinstance(v, dict): return {k: picture(x) for k, x in v.items()}
            if not isinstance(v, str) or not v.endswith('.webp'): return v
            if v not in images: images.append(v)
            return images.index(v)
        materials.append({'name': paint, **picture(looks[paint])}); return len(materials) - 1

    channels, samplers, count = [], [], 0; low, high = [1e9] * 3, [-1e9] * 3
    for name, part in thing.parts.items():
        at = thing.turning[name][0] if name in thing.turning else (0, 0, 0); prims = []
        for paint in sorted(part.faces):
            seen, rows, index = {}, [], []
            for f in part.faces[paint]:
                three = []
                for p, n, uv, c in f:
                    r = (tuple(round(v * fine) / fine + 0.0 for v in p), tuple(round(v * 127) for v in n), tuple(round(v * grain) / grain + 0.0 for v in uv), tuple(min(255, round(v * 255 / shades) * shades) for v in c) + (255,))
                    if r not in seen: seen[r] = len(rows); rows.append(r)
                    three.append(seen[r])
                if len({rows[i][0] for i in three}) == 3: index.extend(three)
            if not index: continue
            # Corners in the order triangles ask for them.
            order, new = {}, []
            for i in index:
                if i not in order: order[i] = len(new); new.append(rows[i])
            index = [order[i] for i in index]; rows = new; count += len(index) // 3
            for r in rows:
                for k in range(3): low[k], high[k] = min(low[k], r[0][k] + at[k]), max(high[k], r[0][k] + at[k])
            wide = len(rows) > 65535; raw = struct.pack('<%d%s' % (len(index), 'I' if wide else 'H'), *index)
            prim = {'attributes': {'POSITION': table([r[0] for r in rows], 'VEC3', 'f', 5126, True, corners=True), 'NORMAL': table([r[1] for r in rows], 'VEC3', 'b', 5120, normal=True, corners=True), 'TEXCOORD_0': table([r[2] for r in rows], 'VEC2', 'f', 5126, corners=True), 'COLOR_0': table([r[3] for r in rows], 'VEC4', 'B', 5121, normal=True, corners=True)}, 'material': material(paint)}
            access.append({'bufferView': put(raw, 4 if wide else 2, len(index), 'TRIANGLES', 34963), 'componentType': 5125 if wide else 5123, 'count': len(index), 'type': 'SCALAR'}); prim['indices'] = len(access) - 1
            prims.append(prim)
        meshes.append({'name': name or 'Body', 'primitives': prims}); node = {'name': name or 'Body', 'mesh': len(meshes) - 1}
        if name in thing.turning:
            at, axis, seconds = thing.turning[name]; node['translation'] = list(at)
            times = table([(seconds * k / 4,) for k in range(5)], 'SCALAR', 'f', 5126, True)
            turns = table([tuple(math.sin(math.pi * k / 4) * a for a in axis) + (math.cos(math.pi * k / 4),) for k in range(5)], 'VEC4', 'f', 5126)
            samplers.append({'input': times, 'output': turns, 'interpolation': 'LINEAR'}); channels.append({'sampler': len(samplers) - 1, 'target': {'node': len(nodes), 'path': 'rotation'}})
        nodes.append(node)
    while len(out) % 4: out.append(0)
    used = ['EXT_meshopt_compression', 'KHR_mesh_quantization', 'EXT_texture_webp']
    j = {'asset': {'version': '2.0', 'generator': 'hemo tools/world/kit.py'}, 'extensionsUsed': used, 'extensionsRequired': used, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': meshes, 'materials': materials,
         'samplers': [{'wrapS': 10497, 'wrapT': 10497, 'magFilter': 9729, 'minFilter': 9987}], 'textures': [{'sampler': 0, 'extensions': {'EXT_texture_webp': {'source': k}}} for k in range(len(images))], 'images': [{'uri': folder + v} for v in images],
         'accessors': access, 'bufferViews': views, 'buffers': [{'byteLength': len(out)}, {'byteLength': plain, 'extensions': {'EXT_meshopt_compression': {'fallback': True}}}]}
    if channels: j['animations'] = [{'name': 'Turn', 'channels': channels, 'samplers': samplers}]
    text = json.dumps(j, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(out)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
    return [round(v, 3) for v in low + high], count
