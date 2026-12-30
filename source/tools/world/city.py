"""Builds the houses of the city: a file for each lot, made to its outline.

What a house is made of: walls as flat pieces with holes for the windows, everything else as bars, sheets and pipes cut from one sheet of bands ("trim", skins.py),
window glass that says where rooms are ("hemo_rooms", drawn by the shader), signs from one of four sheets (signs.mjs) and the insides of open shops ("wares").
So a house is four to six materials, however much hangs on it. What repeats in hundreds (air conditioners, tanks, lamps) is not in the file: the house says where
it wants them (Mass.dress), and one layer for each piece draws them all. What shines says so in Mass.lamps.

Metres; x east, y up, z south; the outline of a lot may have any corners. Needs numpy."""
import math, random
import numpy as np
import kit

color = kit.color
mul = lambda c, k: tuple(min(1., v * k) for v in c) if not isinstance(k, tuple) else tuple(min(1., v * w) for v, w in zip(c, k))
mix = kit.mix

# ---- surfaces

METRES = {'tiles': 1.27, 'paint': 3.4, 'cloth': .5, 'plaster': 3., 'concrete': 2., 'brick': 1., 'mosaic': 2., 'dark': 2.1, 'granite': 2.3}
BANDS = {'shutter': (0, 512), 'ribs': (512, 512), 'painted': (1024, 256), 'rust': (1280, 256), 'slab': (1536, 256), 'wood': (1792, 128), 'frame': (1920, 64), 'steel': (1984, 64)}
def looks(warm=(1, 1, 1)):
    out = {k: {'pbrMetallicRoughness': {'baseColorTexture': {'index': k + '.webp'}, 'metallicRoughnessTexture': {'index': k + '-rough.webp'}}, 'normalTexture': {'index': k + '-form.webp'}} for k in (*METRES, 'trim')}
    for k in range(1, 5): out['signs-%d' % k] = {'pbrMetallicRoughness': {'baseColorTexture': {'index': 'signs-%d.webp' % k}, 'metallicFactor': 0, 'roughnessFactor': .32}, 'emissiveTexture': {'index': 'signs-%d-glow.webp' % k}, 'emissiveFactor': [1, 1, 1], 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': 5}}}
    out['wares'] = {'pbrMetallicRoughness': {'baseColorTexture': {'index': 'wares.webp'}, 'metallicFactor': 0, 'roughnessFactor': .6}, 'emissiveTexture': {'index': 'wares.webp'}, 'emissiveFactor': list(warm), 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': .2}}}
    out['bulb'] = {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': .3}, 'emissiveFactor': [1., .72, .4], 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': 9}}}
    out['hemo_rooms'] = {'pbrMetallicRoughness': {'baseColorFactor': [.05, .06, .07, 1], 'metallicFactor': 0, 'roughnessFactor': .08}, 'emissiveFactor': [0, 0, 0]}
    out['hemo_dry_cloth'], out['hemo_dry_trim'] = out['cloth'], out['trim']; return out

# Where things lie on a sheet of signs, in pixels of 2048: x, y, width, height.
CELLS = {**{'F%d' % i: (i % 2 * 1024, i // 2 * 192, 1024, 192) for i in range(12)}, **{'V%d' % i: (i * 192, 1152, 192, 896) for i in range(6)}, **{'B%d' % i: (1152 + i * 224, 1152, 224, 224) for i in range(4)},
         **{'M%d' % i: (1152 + i * 224, 1376, 224, 336) for i in range(4)}, **{'C%d' % i: (1152 + i * 448, 1712, 448, 112) for i in range(2)}, **{'P%d' % i: (1152 + i * 224, 1824, 224, 224) for i in range(4)}}
# What the signs of each sheet are, and the colour they throw into the street: '' for boards that give no light.
FASCIAS = [['F2E8D0', 'FF5A48', '', 'FFD23A', 'F4F8F4', 'FF7A3A', 'FF5040', '', 'FF5AB4', '6AA0FF', 'F4EBCF', ''], ['FFB040', 'FFD8EC', 'FFCB40', '', '60E0A0', '60C8FF', 'DDF0FF', '58FFA0', '', 'FF5048', '', 'FFF0C8'],
           ['FF7038', 'B080FF', '', 'FFE6B0', 'FFFFFF', 'FFC83A', '70D8F0', 'FF4658', '', '5080F0', '', 'F6F6F0'], ['50C8C8', 'FF6A3A', 'FFD8E0', 'FFD84A', '', '60FF80', 'FF5040', '', '60B8FF', 'FFFFFF', '', '60C070']]
TALLS = [['FF5A3A', 'FFD23A', 'F4F8F4', '60C8FF', 'FF4038', ''], ['FFB040', 'FFD8EC', '58FFA0', 'DDF0FF', '50D090', 'FF5048'], ['B080FF', 'FFFFFF', 'FF4658', 'D05050', 'FFC83A', '5080F0'], ['FF6A3A', 'FF5040', 'F0ECE0', '60B8FF', '50C8C8', '60FF80']]
FOODS = [(0, 1, 6, 10), (0, 2, 10, 11), (0, 2, 3, 7, 11), (3, 4, 6)]  # which of them sell something to eat


# ---- shapes

class Side:
    """An edge of the outline, seen from the street: s runs to the right, y up, d towards the one who looks. n0, n1: the way the wall looks at its ends, where a corner is round."""
    def __init__(self, a, b, kind='street', run=0., n0=None, n1=None):
        self.a, self.b, self.kind, self.run = a, b, kind, run; self.L = math.hypot(b[0] - a[0], b[1] - a[1]); self.t = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.o = (-self.t[1], self.t[0]); self.n0, self.n1, self.round = n0 or self.o, n1 or self.o, n0 is not None
        self.turn = math.degrees(math.atan2(self.o[0], self.o[1]))
    def at(self, s, y, d=0.):
        if self.round:  # what stands off a round corner spreads with it
            k = s / self.L; n = kit.mix(self.n0, self.n1, k); f = d / max(.5, n[0] * self.o[0] + n[1] * self.o[1]); return (self.a[0] + self.t[0] * s + n[0] * f, y, self.a[1] + self.t[1] * s + n[1] * f)
        return (self.a[0] + self.t[0] * s + self.o[0] * d, y, self.a[1] + self.t[1] * s + self.o[1] * d)
    def way(self, s, y, d): return (self.t[0] * s + self.o[0] * d, y, self.t[1] * s + self.o[1] * d)

def outline(points):
    """The corners in the order Side wants them."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])); return points if area < 0 else points[::-1]

def moved(points, by):
    """Every edge pushed outwards by its own amount."""
    n, out = len(points), []
    def line(i):
        a, b = points[i], points[(i + 1) % n]; s = Side(a, b); return (a[0] + s.o[0] * by[i], a[1] + s.o[1] * by[i]), s.t
    for i in range(n):
        (p, t), (q, u) = line(i - 1), line(i); c = t[0] * u[1] - t[1] * u[0]
        if abs(c) < 1e-6: out.append(q); continue
        k = ((q[0] - p[0]) * u[1] - (q[1] - p[1]) * u[0]) / c; out.append((p[0] + t[0] * k, p[1] + t[1] * k))
    return out

def rounded(points, kinds, which, r, steps=6):
    """Cuts corners: {corner: how far along each edge}. Returns points, kinds and for round edges the ways they look."""
    P, K, N = [], [], []; n = len(points)
    for i in range(n):
        p = points[i]
        if i not in which: P.append(p); K.append(kinds[i]); N.append(None); continue
        a, b = Side(points[i - 1], p), Side(p, points[(i + 1) % n]); cut = min(r, a.L * .45, b.L * .45)
        p0, p1 = (p[0] - a.t[0] * cut, p[1] - a.t[1] * cut), (p[0] + b.t[0] * cut, p[1] + b.t[1] * cut)
        if steps == 1: P += [p0, p1]; K += ['corner', kinds[i]]; N += [None, None]; continue
        pts = [tuple((1 - t) ** 2 * u + 2 * t * (1 - t) * v + t * t * w for u, v, w in zip(p0, p, p1)) for t in (k / steps for k in range(steps + 1))]
        def look(t): d = tuple(2 * (1 - t) * (v - u) + 2 * t * (w - v) for u, v, w in zip(p0, p, p1)); l = math.hypot(*d); return (-d[1] / l, d[0] / l)
        for k in range(steps): P.append(pts[k]); K.append('round'); N.append((look(k / steps), look((k + 1) / steps)))
        P.append(p1); K.append(kinds[i]); N.append(None)
    return P, K, N

def cut_up(points):
    """A flat outline as triangles (ears)."""
    idx = list(range(len(points))); out = []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(idx) > 3:
        for k in range(len(idx)):
            i, j, l = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = points[i], points[j], points[l]
            if cross(a, b, c) >= -1e-9: continue
            if any(cross(a, b, points[m]) < 0 and cross(b, c, points[m]) < 0 and cross(c, a, points[m]) < 0 for m in idx if m not in (i, j, l)): continue
            out.append((i, j, l)); idx.pop(k); break
        else: idx.pop()
    return out + [tuple(idx)]


class Mass:
    """What a house is while it is built. A corner is (place, normal, uv, colour), as in kit.py."""
    def __init__(self, seed, sheet=1):
        self.r, self.seed, self.sheet = random.Random(seed), seed, 'signs-%d' % sheet; self.faces, self.lamps, self.dress, self.ground = {}, [], {}, []

    def deep(self, w, s0, s1): return 9.
    def tri(self, paint, a, b, c): self.faces.setdefault(paint, []).append((a, b, c))
    def quad(self, paint, places, uvs, tint=(1, 1, 1), normals=None):
        """Seen from the front: lower left, lower right, upper right, upper left."""
        if normals is None:
            n = kit.cross(kit.sub(places[1], places[0]), kit.sub(places[2], places[0])); m = kit.cross(kit.sub(places[2], places[0]), kit.sub(places[3], places[0])); n = kit.unit(tuple(p + q for p, q in zip(n, m))); normals = (n,) * 4
        tints = tint if isinstance(tint, list) else (tint,) * 4
        v = [(p, n, uv, c) for p, n, uv, c in zip(places, normals, uvs, tints)]; f = self.faces.setdefault(paint, []); f.append((v[0], v[1], v[2])); f.append((v[0], v[2], v[3]))

    # on a side of the house
    def flat(self, w, paint, s0, s1, y0, y1, d=0., tint=(1, 1, 1), uv=None):
        """A piece of wall, its picture lying on it at true size."""
        if s1 - s0 < 1e-4 or y1 - y0 < 1e-4: return
        if uv is None:
            if paint == 'trim': uv = band('slab', w.run + s0, w.run + s1, y1 - y0)
            else: m = METRES[paint]; k = self.seed % 7 * .37; uv = [((w.run + s) / m + k, -y / m) for s, y in ((s0, y0), (s1, y0), (s1, y1), (s0, y1))]
        n = None
        if w.round: n = [(lambda m: (m[0], 0., m[1]))(kit.mix(w.n0, w.n1, s / w.L)) for s in (s0, s1, s1, s0)]
        self.quad(paint, [w.at(s0, y0, d), w.at(s1, y0, d), w.at(s1, y1, d), w.at(s0, y1, d)], uv, tint, n)

    def wall(self, w, paint, s0, s1, y0, y1, d=0., tint=(1, 1, 1), holes=()):
        """A wall with rectangular holes (s0, s1, y0, y1)."""
        ys = sorted({y0, y1, *(min(max(h[k], y0), y1) for h in holes for k in (2, 3))})
        for a, b in zip(ys, ys[1:]):
            if b - a < 1e-4: continue
            gaps = sorted((max(h[0], s0), min(h[1], s1)) for h in holes if h[2] < b - 1e-4 and h[3] > a + 1e-4); at = s0
            for p, q in gaps + [(s1, s1)]:
                if p - at > 1e-4: self.flat(w, paint, at, p, a, b, d, tint)
                at = max(at, q)

    def bar(self, w, s0, s1, y0, y1, d0, d1, name='slab', tint=(1, 1, 1), skip='b', bevel=0.):
        """A box on a side, from the trim sheet. skip: b back, f front, l left, r right, t top, u under. A bevel softens the edges of the front."""
        c = bevel if min(s1 - s0, y1 - y0) > bevel * 2.5 else 0.; along = s1 - s0 >= y1 - y0; run = w.run + s0
        def face(p, wide, high, n):
            if wide >= high: uv = band(name, run, run + wide, high)
            else: uv = [band(name, run + y0, run + y0 + high, wide)[k] for k in (3, 0, 1, 2)]
            self.quad('trim', [w.at(*q) for q in p], uv, tint, None if w.round else n)
        f, l, r, t, u = w.way(0, 0, 1), w.way(-1, 0, 0), w.way(1, 0, 0), (0, 1, 0), (0, -1, 0); D = d1 - c
        if 'f' not in skip: face([(s0 + c, y0 + c, d1), (s1 - c, y0 + c, d1), (s1 - c, y1 - c, d1), (s0 + c, y1 - c, d1)], s1 - s0, y1 - y0, (f,) * 4)
        if 'b' not in skip: face([(s1, y0, d0), (s0, y0, d0), (s0, y1, d0), (s1, y1, d0)], s1 - s0, y1 - y0, (w.way(0, 0, -1),) * 4)
        if 'l' not in skip: face([(s0, y0, d0), (s0, y0, D), (s0, y1, D), (s0, y1, d0)], d1 - d0, y1 - y0, (l,) * 4)
        if 'r' not in skip: face([(s1, y0, D), (s1, y0, d0), (s1, y1, d0), (s1, y1, D)], d1 - d0, y1 - y0, (r,) * 4)
        if 't' not in skip: face([(s0, y1, D), (s1, y1, D), (s1, y1, d0), (s0, y1, d0)], s1 - s0, d1 - d0, (t,) * 4)
        if 'u' not in skip: face([(s0, y0, d0), (s1, y0, d0), (s1, y0, D), (s0, y0, D)], s1 - s0, d1 - d0, (u,) * 4)
        if c and not w.round:
            if 't' not in skip: face([(s0 + c, y1 - c, d1), (s1 - c, y1 - c, d1), (s1, y1, D), (s0, y1, D)], s1 - s0, c * 1.4, (f, f, t, t))
            if 'u' not in skip: face([(s0, y0, D), (s1, y0, D), (s1 - c, y0 + c, d1), (s0 + c, y0 + c, d1)], s1 - s0, c * 1.4, (u, u, f, f))
            if 'l' not in skip: face([(s0, y0, D), (s0 + c, y0 + c, d1), (s0 + c, y1 - c, d1), (s0, y1, D)], c * 1.4, y1 - y0, (l, f, f, l))
            if 'r' not in skip: face([(s1 - c, y0 + c, d1), (s1, y0, D), (s1, y1, D), (s1 - c, y1 - c, d1)], c * 1.4, y1 - y0, (f, r, r, f))

    def plate(self, w, s0, s1, y0, d0, y1, d1, name='ribs', tint=(1, 1, 1), thick=.03, cell=None, sag=0.):
        """A sloping roof over a shop or window: from the wall (y0, d0) down to its edge (y1, d1), seen from above and below."""
        long = math.hypot(y1 - y0, d1 - d0); uv = band(name, w.run + s0, w.run + s1, long) if cell is None else cell
        p = [(s0, y1, d1), (s1, y1, d1), (s1, y0, d0), (s0, y0, d0)]; paint = 'trim' if cell is None else self.sheet
        self.quad(paint, [w.at(*q) for q in p], uv, tint); self.quad(paint, [w.at(s, y - thick, d) for s, y, d in (p[1], p[0], p[3], p[2])], [uv[1], uv[0], uv[3], uv[2]], mul(tint, .7))
        self.bar(w, s0, s1, y1 - thick, y1, d1, d1 + .001, 'frame', mul(tint, .8), 'blrtu')

    def tube(self, path, r=.03, name='painted', tint=(1, 1, 1), sides=6, ends=False):
        """A pipe or rod along places in the world."""
        rings, run = [], 0.; y0, h = BANDS[name]
        for i, p in enumerate(path):
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]; t = kit.unit(kit.sub(b, a)); u = kit.unit(kit.cross(t, (0, 1, 0) if abs(t[1]) < .9 else (1, 0, 0))); v = kit.cross(u, t)
            if i: run += math.dist(path[i - 1], p)
            ring = []
            for k in range(sides + 1):
                q = 2 * math.pi * k / sides; n = tuple(math.cos(q) * x + math.sin(q) * z for x, z in zip(u, v)); wide = min(h - 6, 2 * math.pi * r * 512)
                ring.append((tuple(c + r * m for c, m in zip(p, n)), n, (run / 4, (y0 + 3 + wide * k / sides) / 2048), tint))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for k in range(sides): self.tri('trim', a[k], a[k + 1], b[k + 1]); self.tri('trim', a[k], b[k + 1], b[k])
        if ends:
            for ring, turn in ((rings[0], True), (rings[-1], False)):
                n = kit.unit(kit.sub(path[0], path[1]) if turn else kit.sub(path[-1], path[-2])); mid = (tuple(sum(c[0][m] for c in ring[:-1]) / sides for m in range(3)), n, ring[0][2], tint)
                for k in range(sides): a, b = ((ring[k + 1], ring[k]) if turn else (ring[k], ring[k + 1])); self.tri('trim', mid, (a[0], n, a[2], tint), (b[0], n, b[2], tint))

    def picture(self, w, cell, s0, s1, y0, y1, d, paint=None, part=(0, 1), tint=(1, 1, 1)):
        x, y, a, b = (CELLS if paint is None else WARES)[cell]; m = 3 if paint is None else 2; k = 2048.
        u0, u1, v0, v1 = (x + m + (a - 2 * m) * part[0]) / k, (x + m + (a - 2 * m) * part[1]) / k, (y + m) / k, (y + b - m) / k
        self.quad(paint or self.sheet, [w.at(s0, y0, d), w.at(s1, y0, d), w.at(s1, y1, d), w.at(s0, y1, d)], [(u0, v1), (u1, v1), (u1, v0), (u0, v0)], tint)

    def rooms(self, w, s0, s1, y0, y1, d, u, v, lit=.45, kind=0.): self.quad('hemo_rooms', [w.at(s0, y0, d), w.at(s1, y0, d), w.at(s1, y1, d), w.at(s0, y1, d)], [(u[0], v[0]), (u[1], v[0]), (u[1], v[1]), (u[0], v[1])], (lit, kind, self.seed % 97 / 97))

    def put(self, piece, w, s, y, d=0., turn=0., size=1.): x, h, z = w.at(s, y, d); self.dress.setdefault(piece, []).append((round(x, 3), round(h, 3), round(z, 3), round((w.turn + turn) % 360, 1), round(size, 3)))
    def lamp(self, w, s, y, d, wide, high, tone, power, reach, way=(0, 0, 1), halo=.2): self.lamps.append(dict(halo=halo, at=[round(v, 2) for v in w.at(s, y, d)], way=[round(v, 3) for v in w.way(*way)], size=[round(wide, 2), round(high, 2)], color=tone, power=power, reach=reach))


def band(name, u0, u1, high):
    """Where a piece of a band lies on the trim sheet; more than the band is high is squeezed onto it."""
    y, h = BANDS[name]; v1 = (y + 2 + min(h - 4, high * 512)) / 2048; v0 = (y + 2) / 2048
    return [(u0 / 4, v1), (u1 / 4, v1), (u1 / 4, v0), (u0 / 4, v0)]

# Pictures of what is inside shops (rooms.py), 512 pixels for 2 m.
WARES = {k: (i % 4 * 512, i // 4 * 512, 512, 512) for i, k in enumerate(('drinks', 'snacks', 'bottles', 'boxes', 'clothes', 'tools', 'herbs', 'phones', 'kitchen', 'tiles', 'fruit', 'fish', 'ceiling', 'floor', 'books', 'counter'))}


# ---- parts of a house

FRAMES = [color('8A9094'), color('5C4A3A'), color('2E5A4C'), color('C8CCCC'), color('3A4046'), color('6E7F86')]
CLOTH = [color(c) for c in ('2C5E8C', '8C2C2C', '2F6B4A', '7A7A78', '9A7A3A', '3E4A6A')]

def window(m, w, s0, s1, y0, y1, u, v, frame, lit=.9, kind=0., deep=.13, d=0., wall=(.6, .6, .58), panes=None, sash=.12, sill=True, bar=.045):
    """A hole in the wall with its reveal, frame, glass and sill. u, v: the room behind it."""
    w1, h1 = s1 - s0, y1 - y0; g = d - deep
    for p, high in (([(s0, y0, g), (s0, y1, g), (s0, y1, d), (s0, y0, d)], h1), ([(s1, y0, d), (s1, y1, d), (s1, y1, g), (s1, y0, g)], h1)):
        uv = band('slab', 0, high, deep); m.quad('trim', [w.at(*q) for q in (p[0], p[3], p[2], p[1])], [uv[0], uv[3], uv[2], uv[1]], wall)
    for y, turn in ((y0, 1), (y1, 0)):
        p = [(s0, y, d), (s1, y, d), (s1, y, g), (s0, y, g)]; p = p if turn else [p[3], p[2], p[1], p[0]]; m.quad('trim', [w.at(*q) for q in p], band('slab', s0, s1, deep), mul(wall, 1. if turn else .7))
    m.rooms(w, s0, s1, y0, y1, g, u, v, lit, kind)
    n = panes or max(1, round(w1 / .72)); f = g + .05
    m.bar(w, s0, s1, y0, y0 + bar, g, f, 'frame', frame, 'blru'); m.bar(w, s0, s1, y1 - bar, y1, g, f, 'frame', frame, 'blrt')
    m.bar(w, s0, s0 + bar, y0 + bar, y1 - bar, g, f, 'frame', frame, 'bltu'); m.bar(w, s1 - bar, s1, y0 + bar, y1 - bar, g, f, 'frame', frame, 'brtu')
    for k in range(1, n): c = s0 + w1 * k / n; m.bar(w, c - bar * .5, c + bar * .5, y0 + bar, y1 - bar, g, f, 'frame', frame, 'btu')
    if h1 > 1.25: m.bar(w, s0 + bar, s1 - bar, y0 + h1 * .3, y0 + h1 * .3 + bar * .8, g, f - .01, 'frame', frame, 'blr')
    if sill: m.bar(w, s0 - .06, s1 + .06, y0 - .07, y0, d, d + .07, 'slab', mul(wall, 1.15), 'b')
    # A pane that stands open.
    for k in range(n):
        if m.r.random() < sash and not w.round:
            a, b = s0 + w1 * k / n, s0 + w1 * (k + 1) / n; left = m.r.random() < .5; ang = math.radians(m.r.uniform(35, 85)); hinge = a if left else b; wide = b - a; sg = 1 if left else -1
            p = lambda t, y: w.at(hinge + sg * wide * t * math.cos(ang), y, d + wide * t * math.sin(ang)); lo, hi = y0 + (h1 * .32 if h1 > 1.25 else bar), y1 - bar
            q = [p(0, lo), p(1, lo), p(1, hi), p(0, hi)]; r = [q[1], q[0], q[3], q[2]]
            for z in (q, r): m.quad('hemo_rooms', z, [(.4, .4), (.45, .4), (.45, .5), (.4, .5)], (0, 0, 0))
            for i in range(4): m.tube([q[i], q[(i + 1) % 4]], .018, 'frame', frame, 3)

def eave(m, w, s0, s1, y, out=.6, tint=(.3, .28, .26), name='ribs'):
    """A sheet of iron over a window, on two struts."""
    m.plate(w, s0, s1, y, 0., y - out * m.r.uniform(.18, .32), out, name, tint)

def cage(m, w, s0, s1, y0, y1, deep, tint, floor=True):
    """A balcony closed with bars: one steps out, hangs washing there and keeps what has no place."""
    if floor: m.bar(w, s0 - .05, s1 + .05, y0 - .14, y0, 0, deep + .05, 'slab', (.62, .6, .57), 'b', .02)
    W = s1 - s0
    for y in (y0 + .02, y0 + 1., y1 - .04): m.bar(w, s0, s1, y, y + .035, deep - .035, deep, 'painted', tint, 'blr'); [m.bar(w, s, s + .03, y, y + .035, 0, deep - .035, 'painted', tint, 'bf') for s in (s0, s1 - .03)]
    n = max(4, round(W / .16))
    for k in range(n + 1): s = s0 + (W - .018) * k / n; m.bar(w, s, s + .018, y0, y1, deep - .025, deep - .007, 'painted', tint, 'btu')
    k = max(2, round(deep / .2))
    for i in range(1, k): d = deep * i / k; [m.bar(w, s, s + .018, y0, y1, d, d + .018, 'painted', tint, 'tufb' if False else 'tu') for s in (s0, s1 - .018)]

def added(m, w, s0, s1, y0, y1, deep, tint, frame, u, v, name='painted', lit=.5):
    """A box somebody built onto the house: sheet metal below, windows round it, an iron lid."""
    mid = y0 + (y1 - y0) * .42; W = s1 - s0
    m.bar(w, s0, s1, y0, mid, 0, deep, name, tint, 'b', .015); m.bar(w, s0, s1, y1 - .12, y1, 0, deep + .03, name, tint, 'b')
    m.rooms(w, s0 + .03, s1 - .03, mid, y1 - .12, deep - .05, u, v, lit)
    for s, turn in ((s0 + .03, 0), (s1 - .03, 1)):
        p = [w.at(s, mid, 0), w.at(s, mid, deep - .05), w.at(s, y1 - .12, deep - .05), w.at(s, y1 - .12, 0)]; p = p if not turn else [p[1], p[0], p[3], p[2]]
        m.quad('hemo_rooms', p, [(.1, .3), (.4, .3), (.4, .8), (.1, .8)], (lit, 0, .3))
    n = max(2, round(W / .7))
    for k in range(n + 1): s = s0 + (W - .045) * k / n; m.bar(w, s, s + .045, mid, y1 - .12, deep - .06, deep, 'frame', frame, 'btu')
    for s in (s0, s1 - .045): m.bar(w, s, s + .045, mid, y1 - .12, 0, .05, 'frame', frame, 'btu')

def washing(m, w, s0, s1, y, d0=.15):
    """Poles over the street with clothes on them."""
    for s in (s0, s1): m.tube([w.at(s, y, 0), w.at(s, y + .05, .95)], .012, 'steel', (.8, .8, .8), 4)
    for d in (.45, .7, .92): m.tube([w.at(s0, y + .03, d), w.at(s1, y + .03, d)], .008, 'steel', (.8, .8, .8), 3)
    m.put('washing-%d' % m.r.randint(1, 3), w, (s0 + s1) / 2, y + .03, .7, 0, 1.)

def pipes(m, w, s, y0, y1, n=2):
    for k in range(n):
        r = m.r.choice((.035, .055, .055, .07)); c = s + k * .17; tint = m.r.choice((color('B9B4A6'), color('8C8F8C'), color('6E5A48'), color('A9A79C')))
        m.tube([w.at(c, y0, r + .04), w.at(c, y1, r + .04)], r, 'painted', tint, 7)
        y = y0 + m.r.uniform(.5, 2.)
        while y < y1: m.bar(w, c - r - .03, c + r + .03, y, y + .04, 0, r * 2 + .05, 'steel', (.7, .7, .7), 'b'); y += m.r.uniform(2.2, 3.4)

def hanging(m, w, s, y0, y1, cell, tone, wide, d0=.35, glow=True):
    """A sign that stands out from the wall, read from both ways along the street."""
    a, b = w.at(s, 0, d0), w.at(s, 0, d0 + wide); t = .14
    for x0, x1, off in ((b, a, .5), (a, b, .5)):
        q = Side((x0[0], x0[2]), (x1[0], x1[2])); m.picture(q, cell, 0, wide, y0, y1, t / 2)
        if x0 is a: m.bar(q, 0, wide, y0, y1, -t / 2, t / 2, 'painted', (.35, .36, .38), 'fb')
        if tone: m.lamp(q, wide / 2, (y0 + y1) / 2, t / 2 + .02, wide, y1 - y0, tone, 1. if y1 - y0 < 1.5 else 2., 9)
    for y in (y0 + (y1 - y0) * .12, y1 - (y1 - y0) * .12): m.tube([w.at(s, y, 0), w.at(s, y, d0)], .03, 'steel', (.5, .5, .5), 5)
    if y1 - y0 > 2: m.tube([w.at(s, y1 + .9, 0), w.at(s, y1, d0 + wide * .85)], .012, 'steel', (.5, .5, .5), 3)

def fascia(m, w, s0, s1, y0, y1, i, d=.28):
    """The board over a shop. The picture is 4 m long; a shorter board shows its middle."""
    k = int(m.sheet[-1]) - 1; W, H = s1 - s0, y1 - y0; part = min(1., W / H * 192 / 1024 * 1.12); m.picture(w, 'F%d' % i, s0, s1, y0, y1, d, None, (.5 - part / 2, .5 + part / 2))
    m.bar(w, s0, s1, y0, y1, 0, d, 'painted', (.3, .31, .33), 'bf'); tone = FASCIAS[k][i]
    if tone: m.lamp(w, (s0 + s1) / 2, (y0 + y1) / 2, d + .03, W, H, tone, 2.6, 11)
    else:  # painted boards are lit from above by lamps on arms
        for q in range(max(2, round(W / 1.4))): c = s0 + W * (q + .5) / max(2, round(W / 1.4)); m.put('lamp-arm', w, c, y1, d)
        m.lamp(w, (s0 + s1) / 2, y1 + .25, d + .5, W, .1, 'FFD9A0', 2.5, 6, (0, -.8, -.6))
    return tone

def awning(m, w, s0, s1, y, out, cell):
    x, h, a, b = CELLS[cell]; u = lambda s: (x + 3 + (a - 6) * min(1., s / 1.75 % 1.0001)) / 2048; v0, v1 = (h + 3) / 2048, (h + b - 3) / 2048; n = max(1, math.ceil((s1 - s0) / 1.75)); fall = out * .38
    for k in range(n):
        a0, a1 = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n; uv = [((x + 3) / 2048, v1), ((x + a - 3) / 2048, v1), ((x + a - 3) / 2048, v0), ((x + 3) / 2048, v0)]
        p = [(a0, y - fall, out), (a1, y - fall, out), (a1, y, .02), (a0, y, .02)]; m.quad(m.sheet, [w.at(*q) for q in p], uv); m.quad(m.sheet, [w.at(*q) for q in (p[1], p[0], p[3], p[2])], [uv[1], uv[0], uv[3], uv[2]], (.6, .6, .6))
        low = [(uv[0][0], v1), (uv[1][0], v1), (uv[1][0], v1 - .012), (uv[0][0], v1 - .012)]; m.quad(m.sheet, [w.at(a0, y - fall - .22, out), w.at(a1, y - fall - .22, out), w.at(a1, y - fall, out), w.at(a0, y - fall, out)], low); m.quad(m.sheet, [w.at(a1, y - fall - .22, out), w.at(a0, y - fall - .22, out), w.at(a0, y - fall, out), w.at(a1, y - fall, out)], low, (.6, .6, .6))
    for s in (s0 + .1, s1 - .1): m.tube([w.at(s, y - fall - .02, out - .03), w.at(s, y - .75, .03)], .016, 'steel', (.6, .6, .6), 4)


# ---- the foot of a house

def shop(m, w, s0, s1, top, i, kind, wall, food):
    """One shop between two piers. top: under the board."""
    W = s1 - s0; frame = m.r.choice(FRAMES); steel = (.55, .56, .57)
    if kind == 'open' and m.deep(w, s0, s1) < 1.: kind = 'shut'
    if kind == 'open':
        D = min(m.r.uniform(2.6, 3.6), m.deep(w, s0, s1)); g_ = GOODS[int(m.sheet[-1]) - 1][i]; lay = KINDS.get(g_) or m.r.choice(FOODS_IN if food else SELLS); ft = lambda a, b: (a, b)
        def tile(cell, p, wide, high, tint=(1, 1, 1)):  # a picture again and again over a face: 2 m to a picture
            nu, nv = max(1, round(wide / 2)), max(1, round(high / 2)); x, y, a, b = WARES[cell]; e = 3
            at = lambda u, v: tuple((1 - u) * (1 - v) * p[0][k] + u * (1 - v) * p[1][k] + u * v * p[2][k] + (1 - u) * v * p[3][k] for k in range(3)); rest = min(1., high / (2 * nv))
            for q in range(nu):
                for r in range(nv): m.quad('wares', [w.at(*at((q + g) / nu, (r + h) / nv)) for g, h in ((0, 0), (1, 0), (1, 1), (0, 1))], [((x + e + (a - 2 * e) * g) / 2048, (y + b - e - (b - 2 * e) * h) / 2048) for g, h in ((0, 0), (1, 0), (1, 1), (0, 1))], tint)
        far = (.8, .8, .82)
        tile(lay[1], [(s0, 0, -D), (s1, 0, -D), (s1, top, -D), (s0, top, -D)], W, top, far)
        for s, cell, p in ((s0, lay[0], [(s0, 0, 0), (s0, 0, -D), (s0, top, -D), (s0, top, 0)]), (s1, lay[2], [(s1, 0, -D), (s1, 0, 0), (s1, top, 0), (s1, top, -D)])): tile(cell, p, D, top)
        tile('ceiling', [(s0, top, -D), (s1, top, -D), (s1, top, 0), (s0, top, 0)], W, D, (1, 1, 1)); tile('floor', [(s0, .02, 0), (s1, .02, 0), (s1, .02, -D), (s0, .02, -D)], W, D, (.7, .7, .7))
        # What stands in the way in: a counter, or tables full of wares.
        n = max(1, int(W / 1.5))
        for k in range(n):
            if m.r.random() < .25: continue
            a = s0 + W * k / n + .15; b = s0 + W * (k + 1) / n - .15; d1 = m.r.uniform(-.7, -.1); h = m.r.uniform(.7, .95)
            m.picture(w, lay[3], a, b, .02, h, d1, 'wares'); m.picture(w, lay[4], a, b, h, h + .001, d1, 'wares') if False else None
            x, y, p, q = WARES[lay[4]]; uv = [(x + 3, y + q - 3), (x + p - 3, y + q - 3), (x + p - 3, y + q * .5), (x + 3, y + q * .5)]; m.quad('wares', [w.at(a, h, d1), w.at(b, h, d1), w.at(b, h + .12, d1 - .8), w.at(a, h + .12, d1 - .8)], [(u / 2048, v / 2048) for u, v in uv])
            for s, t in ((a, 0), (b, 1)): z = [w.at(s, .02, d1 - .8), w.at(s, .02, d1), w.at(s, h, d1), w.at(s, h + .12, d1 - .8)]; m.quad('trim', z if not t else [z[1], z[0], z[3], z[2]], band('wood', 0, .8, .25), (.8, .8, .8))
        m.bar(w, s0, s1, top - .34, top, -.02, .16, 'painted', steel, 'b', .02); m.bar(w, s0, s1, top - .34 - m.r.uniform(.05, .5), top - .34, .02, .06, 'shutter', m.r.choice(METALS), 'b')
        m.lamp(w, (s0 + s1) / 2, top * .55, .05, W, top * .8, m.r.choice(('EAF4FF', 'FFE9C4', 'FFD79A')), 3., 9, halo=0)
    elif kind == 'glass':
        g = -.18; low = .35; door = m.r.random() < .5; u = m.r.randint(0, 40)
        m.wall(w, wall[0], s0, s1, 0, low, g + .06, wall[1]) if wall[0] != 'trim' else None; m.bar(w, s0, s1, low, low + .06, g - .02, g + .12, 'frame', frame, 'b')
        m.rooms(w, s0, s1, low, top, g, (u + .03, u + .97), (.1, .95), 1., 1.)
        n = max(2, round(W / 1.15))
        for k in range(n + 1): c = s0 + (W - .06) * k / n; m.bar(w, c, c + .06, low if k not in (n // 2, n // 2 + 1) else 0, top, g, g + .08, 'frame', frame, 'btu')
        m.bar(w, s0, s1, top - .5, top - .44, g, g + .07, 'frame', frame, 'blr'); m.bar(w, s0, s1, top - .08, top, g, .02, 'frame', frame, 'blr')
        for s, q in ((s0, 0), (s1, 1)): z = [w.at(s, 0, g), w.at(s, 0, 0), w.at(s, top, 0), w.at(s, top, g)]; m.quad('trim', [z[1], z[0], z[3], z[2]] if not q else z, band('slab', 0, .2, .4), (.5, .5, .5))
        for k in range(m.r.randint(1, 3)): c = s0 + .2 + (W - 1.) * m.r.random(); h = m.r.uniform(.6, 1.2); m.picture(w, m.r.choice(('P0', 'P1', 'P2', 'P3')), c, c + .5, h, h + .5, g + .012)
        m.lamp(w, (s0 + s1) / 2, top * .55, .1, W, top * .7, m.r.choice(('EAF4FF', 'FFE2B0', 'FFC88A')), 2., 8, halo=0)
    elif kind == 'shut':
        d = -.12; tint = m.r.choice(METALS); y = 0.
        while y < top - .3: h = min(.99, top - .3 - y); m.flat(w, 'trim', s0 + .06, s1 - .06, y, y + h, d, tint, band('shutter', w.run + s0, w.run + s1, h)); y += h
        m.bar(w, s0 + .06, s1 - .06, 0, .07, d, d + .05, 'steel', (.6, .6, .6), 'b'); m.bar(w, s0, s1, top - .3, top, d, .1, 'painted', mul(tint, .8), 'b', .02)
        for s in (s0, s1 - .06): m.bar(w, s, s + .06, 0, top - .3, d - .03, .0, 'steel', (.55, .55, .55), 'b')
        if m.r.random() < .8:
            for k in range(m.r.randint(1, 3)): c = s0 + .2 + (W - .9) * m.r.random(); h = m.r.uniform(.8, 1.6); m.picture(w, 'P%d' % m.r.randint(0, 3), c, c + .45, h, h + .45, d + .02)

def doorway(m, w, s0, s1, top, wall, part='all'):
    """The way up to the flats: a gate of bars, a passage under one lamp, letter boxes, stairs."""
    D = min(2.4, m.deep(w, s0, s1)); W = s1 - s0; low = m.r.choice([color(c) for c in ('4E7A68', '7A8A6A', '6A7A90', '8A7A5A')]); high = (.62, .6, .54)
    for (a, da), (b, db) in (((s0, 0), (s0, -D)), ((s0, -D), (s1, -D)), ((s1, -D), (s1, 0))) if part != 'things' else ():
        for y0, y1, t in ((0, 1.25, low), (1.25, top, high)): p = [w.at(a, y0, da), w.at(b, y0, db), w.at(b, y1, db), w.at(a, y1, da)]; long = math.dist(p[0], p[1]); m.quad('trim', p, band('painted', s0 + da, s0 + da + long, y1 - y0), t)
    if part != 'things': m.quad('trim', [w.at(s0, top, -D), w.at(s1, top, -D), w.at(s1, top, 0), w.at(s0, top, 0)], band('slab', 0, W, .45), high); m.quad('trim', [w.at(s0, .01, 0), w.at(s1, .01, 0), w.at(s1, .01, -D), w.at(s0, .01, -D)], band('slab', 0, W, .45), (.4, .38, .35))
    m.lamp(w, (s0 + s1) / 2, top - .3, -.7, .1, .1, 'FFD9A0', 1.2, 5, (0, 0, 0), halo=.35)
    if part == 'bare': return D
    for k in range(5 if D > 2.2 else 0): m.bar(w, s0, s1, .17 * k, .17 * (k + 1), -D, -1.2 - .24 * k, 'slab', (.5, .48, .44), 'blru')
    for r_ in range(2):
        for q in range(3): p = w.at(s1 - .01, 0, 0); a = Side((w.at(s1, 0, -.35 - q * .26)[0], w.at(s1, 0, -.35 - q * .26)[2]), (w.at(s1, 0, -.12 - q * .26)[0], w.at(s1, 0, -.12 - q * .26)[2])); m.bar(a, 0, a.L, 1.2 + r_ * .3, 1.46 + r_ * .3, 0, .06, 'painted', (.55, .57, .58), 'b')
    tint = m.r.choice(METALS)
    for k in range(9): c = s0 + .04 + (W - .1) * k / 8; m.bar(w, c, c + .022, 0, top - .45, -.06, -.04, 'painted', tint, 'tu')
    for y in (.05, 1., top - .47): m.bar(w, s0, s1, y, y + .05, -.07, -.03, 'painted', tint, '')
    m.bar(w, s0, s1, top - .42, top, -.08, .02, 'painted', tint, 'b', .015); m.picture(w, 'B%d' % m.r.randint(0, 3), s0 + W / 2 - .18, s0 + W / 2 + .18, top - .4, top - .04, .03)


def wires(m, w, s0, s1, y, n=3, d=.1, every=2.6):
    """Bundles that sag from hook to hook along a wall."""
    k = max(1, round((s1 - s0) / every)); step = (s1 - s0) / k
    for q in range(n):
        path = []
        for i in range(k):
            sag = m.r.uniform(.04, .16) * (1 + q * .5)
            for h in range(4): t = h / 4; path.append(w.at(s0 + (i + t) * step, y - q * .035 - 4 * sag * t * (1 - t), d + q * .02))
        path.append(w.at(s1, y - q * .035, d + q * .02)); m.tube(path, m.r.choice((.009, .013, .02)), 'painted', m.r.choice(((.03, .03, .03), (.03, .03, .03), (.25, .25, .24), (.12, .06, .05))), 3)

METALS = [color(c) for c in ('9AA0A2', '7E8A8E', '5E7480', '8A7F6A', '4E6A5C', '7A3E34', 'A8A498', '4A5A78')]
# left, back, right wall; front and top of the tables
SELLS = [('drinks', 'snacks', 'bottles', 'boxes', 'snacks'), ('tools', 'tools', 'boxes', 'boxes', 'tools'), ('herbs', 'herbs', 'bottles', 'counter', 'herbs'), ('phones', 'phones', 'boxes', 'counter', 'phones'), ('clothes', 'clothes', 'clothes', 'counter', 'clothes'), ('books', 'books', 'books', 'boxes', 'books')]
FOODS_IN = [('tiles', 'kitchen', 'drinks', 'counter', 'fruit'), ('fruit', 'boxes', 'fruit', 'boxes', 'fruit'), ('tiles', 'kitchen', 'tiles', 'counter', 'fish')]

# What lies on the shelves of each sheet's twelve shops; '-' has none to look at: glass or a shutter.
KINDS = dict(eat=('tiles', 'kitchen', 'drinks', 'counter', 'kitchen'), hard=('tools', 'tools', 'boxes', 'boxes', 'tools'), drug=('bottles', 'bottles', 'bottles', 'counter', 'bottles'), phone=('phones', 'phones', 'boxes', 'counter', 'phones'), store=('snacks', 'drinks', 'snacks', 'counter', 'snacks'),
             dry=('herbs', 'herbs', 'bottles', 'counter', 'herbs'), fruit=('fruit', 'boxes', 'fruit', 'boxes', 'fruit'), cloth=('clothes', 'clothes', 'clothes', 'counter', 'clothes'), book=('books', 'books', 'books', 'boxes', 'books'), rice=('boxes', 'boxes', 'herbs', 'boxes', 'herbs'))
GOODS = [k.split() for k in ('eat eat dry hard drug phone eat - - store dry -', '- - eat - fruit - - phone hard drug eat eat', 'eat - eat dry dry - phone eat book drug cloth eat', '- - - eat eat phone eat phone - hard - rice')]

def foot(m, w, H, wall, trade, sign=(3.05, 3.85)):
    """The street floor of one side: piers, shops, doorways, boards. trade: how much of it is shops."""
    if w.L > 2: wires(m, w, .1, w.L - .1, H - .12, m.r.randint(2, 4))
    pier = .42; n = max(1, round((w.L - pier) / m.r.uniform(3.4, 4.6))); each = (w.L - pier) / n; k = int(m.sheet[-1]) - 1; way_in = m.r.randrange(n) if n > 1 else -1; used = set(); top = sign[0] - .02
    m.wall(w, wall[0], 0, w.L, sign[1], H, 0, wall[1]); m.wall(w, wall[0], 0, w.L, top, sign[1], -.02, mul(wall[1], .5))
    for q in range(n + 1):
        a = q * each; dark = mul(wall[1], .8); m.wall(w, wall[0], a, a + pier, 0, top, .06, dark)
        for s, t in ((a, 0), (a + pier, 1)): z = [w.at(s, 0, -.2), w.at(s, 0, .06), w.at(s, top, .06), w.at(s, top, -.2)]; m.quad(wall[0], z if not t else [z[1], z[0], z[3], z[2]], [(0, 0), (.26 / METRES[wall[0]], 0), (.26 / METRES[wall[0]], -top / METRES[wall[0]]), (0, -top / METRES[wall[0]])], mul(dark, .8))
        if m.r.random() < .5: pipes(m, w, a + .1, 0, top + .4, m.r.randint(1, 2))
        if m.r.random() < .45: c = a + pier * .5; y = m.r.uniform(1.1, 1.7); m.picture(w, 'P%d' % m.r.randint(0, 3), c - .16, c + .16, y, y + .32, .067)
    for q in range(n):
        s0, s1 = q * each + pier, (q + 1) * each
        if q == way_in and s1 - s0 > 1.6:
            left = m.r.random() < .5; a, b = (s0, s0 + 1.15) if left else (s1 - 1.15, s1); doorway(m, w, a, b, 2.6, wall); m.wall(w, wall[0], a, b, 2.6, top, 0, mul(wall[1], .7)); s0, s1 = (b + .1, s1) if left else (s0, a - .1); c = b if left else a - .1; m.bar(w, c, c + .1, 0, top, -.1, .04, 'slab', (.5, .5, .5), 'b')
            if s1 - s0 < 1.6: m.wall(w, wall[0], s0, s1, 0, top, 0, wall[1]); continue
        i = m.r.choice([x for x in range(12) if x not in used] or [0]); used.add(i); food = i in FOODS[k]; dice = m.r.random()
        kind = 'shut' if dice > trade else 'open' if dice < trade * .68 else 'glass'
        shop(m, w, s0, s1, top, i, kind, wall, food)
        if kind != 'shut' or m.r.random() < .6: fascia(m, w, s0 - .15, s1 + .15, sign[0], sign[1], i, m.r.uniform(.18, .34))
        if kind != 'shut' and m.r.random() < .5: awning(m, w, s0 - .1, s1 + .1, sign[0] + .02, m.r.uniform(1., 1.6), 'C%d' % m.r.randint(0, 1))
        elif m.r.random() < .4: m.plate(w, s0 - .2, s1 + .2, sign[1] + .35, 0, sign[1] + .1, m.r.uniform(.7, 1.1), 'ribs', m.r.choice(METALS))
        if kind != 'shut': m.dress.setdefault('front', []).append((*w.at((s0 + s1) / 2, 0, .1), round(w.turn, 1), round(s1 - s0, 2), 'food' if food else 'shop'))


# ---- houses

def lid(m, points, y, paint, tint, up=True):
    k = METRES[paint]
    for a, b, c in cut_up(points):
        v = [((points[i][0], y, points[i][1]), (0, 1 if up else -1, 0), (points[i][0] / k, points[i][1] / k), tint) for i in (a, b, c)]
        n = kit.cross(kit.sub(v[1][0], v[0][0]), kit.sub(v[2][0], v[0][0])); m.tri(paint, *(v if (n[1] > 0) == up else (v[0], v[2], v[1])))

def sides(points, kinds, looks=None):
    run, out = 0., []
    for i, p in enumerate(points): n = looks[i] if looks and looks[i] else (None, None); out.append(Side(p, points[(i + 1) % len(points)], kinds[i], run, *n)); run += out[-1].L
    return out

def roof(m, points, kinds, y, wall, high=1.1):
    """Parapet, coping, and what people have put up there."""
    lid(m, points, y, wall[0] if wall[0] in ('paint', 'plaster') else 'paint', (.3, .29, .28)); inner = moved(points, [-.2] * len(points))
    for i, w in enumerate(sides(points, kinds)):
        a, b = inner[i], inner[(i + 1) % len(inner)]; m.flat(w, wall[0], 0, w.L, y - .02, y + high, 0, wall[1])
        q = Side(b, a); m.flat(q, wall[0], 0, q.L, y, y + high, 0, mul(wall[1], .75))
        p = [w.at(0, y + high, .05), w.at(w.L, y + high, .05), (b[0], y + high, b[1]), (a[0], y + high, a[1])]; m.quad('trim', p, band('slab', w.run, w.run + w.L, .3), (.7, .68, .65)); m.quad('trim', [w.at(0, y + high - .12, .05), w.at(w.L, y + high - .12, .05), p[1], p[0]], band('slab', w.run, w.run + w.L, .12), (.62, .6, .57))
    cx, cz = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points); long = max(sides(points, kinds), key=lambda w: w.L)
    def block(x, z, a, b, h, paint=None, tint=None, name='slab'):
        t, o = long.t, long.o; c = [(x + t[0] * p * a / 2 + o[0] * q * b / 2, z + t[1] * p * a / 2 + o[1] * q * b / 2) for p, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; ws = sides(outline(c), ['roof'] * 4)
        for w in ws: m.flat(w, paint or wall[0], 0, w.L, y, y + h, 0, tint or wall[1]) if name == 'slab' else [m.flat(w, 'trim', 0, w.L, y + g, min(y + h, y + g + 1), 0, tint, band(name, w.run, w.run + w.L, 1)) for g in range(math.ceil(h))]
        lid(m, outline(c), y + h, wall[0] if wall[0] in ('paint', 'plaster') else 'paint', (.28, .27, .26)); return ws
    size = min(w.L for w in sides(points, kinds) if w.kind != 'round')
    ws = block(cx, cz, min(4.5, size * .4), min(3.2, size * .35), 2.6); m.bar(ws[0], .4, 1.3, y, y + 2.05, 0, .04, 'painted', color('4E6A5C'), 'b')
    for w in ws: m.bar(w, -.12, w.L + .12, y + 2.5, y + 2.66, 0, .12, 'slab', (.6, .58, .55), 'b')
    m.dress.setdefault('tank', []).append((round(cx, 2), round(y + 2.66, 2), round(cz, 2), round(long.turn, 1), 1.))
    return cx, cz

def flats(seed, lot, floors, sheet=1, over=1.1, colours=None, wall='paint', foot_wall=None, trade=.8, floor=3.05, base=4.2, cut=(), r=3.4, steps=6, busy=1.):
    """Blocks of flats of the sixties, tiled or painted: bands of windows, boxes and cages added since, iron over every window, round corners. lot: [((x, z), kind of the edge that starts there)]."""
    m = Mass(seed, sheet); pts, kinds = [p for p, _ in lot], [k for _, k in lot]
    if outline(pts) is not pts: pts = pts[::-1]; kinds = kinds[::-1]; kinds = kinds[1:] + kinds[:1]
    m.ground = pts
    A, B = colours or (color('B5584A'), color('D9CBB0')); foot_wall = foot_wall or m.r.choice([('tiles', (.5, .47, .42)), ('granite', (.9, .88, .85)), ('dark', (.9, .9, .9)), ('tiles', (.26, .33, .3))])
    # The street floor stands back; what is above it leans out over the pavement.
    low, lk, ln = rounded(pts, kinds, cut, r * .8, 1); up_ = moved(pts, [over if k == 'street' else 0. for k in kinds]); high, hk, hn = rounded(up_, kinds, cut, r + over, steps); top = base + floors * floor
    for w in sides(low, lk):
        if w.kind == 'street' or w.kind == 'corner': foot(m, w, base, foot_wall, trade)
        else: m.wall(w, wall, 0, w.L, 0, base, 0, mul(B, .7))
    lid(m, high, base, wall, (.42, .4, .38), False)
    frame0 = m.r.choice(FRAMES); hw = sides(high, hk, hn)
    for w in hw:
        if w.kind in ('side', 'back'):
            holes = []
            if w.kind == 'back' and w.L > 4:
                n = int(w.L / 2.8)
                for f in range(floors):
                    for k in range(n): c = w.L * (k + .5) / n; y = base + f * floor + 1.; holes.append((c - .55, c + .55, y, y + 1.2)); window(m, w, c - .55, c + .55, y, y + 1.2, (k + .3, k + .7), (f + .33, f + .73), frame0, .8)
            m.wall(w, wall, 0, w.L, base, top, 0, mul(B, .75), holes); continue
        bays = 1 if w.round else max(1, round(w.L / m.r.uniform(2.9, 3.5))); each = w.L / bays; down = set() if w.round else {k for k in range(1, bays) if m.r.random() < .3}
        plan = ['ribbon' if w.round else m.r.choice(('wide', 'wide', 'pair', 'box', 'cage')) for _ in range(bays)]
        for f in range(floors):
            y = base + f * floor; tint = A if f % 2 else B; holes = []; lit = .9; v = lambda a, b: (f + 1 + a / floor, f + 1 + b / floor); hung = False
            for k in range(bays):
                a = k * each; u0 = round(w.run / 3.2) + k; u = lambda s: u0 + (s - a) / each; frame = frame0 if m.r.random() < .6 else m.r.choice(FRAMES); kind = plan[k]; dice = m.r.random()
                if kind in ('box', 'cage') and dice < .35 / busy: kind = 'wide'
                if kind in ('wide', 'pair') and dice > 1 - .12 * busy: kind = m.r.choice(('box', 'cage'))
                if f == 0 and kind == 'cage': kind = 'wide'
                if kind == 'ribbon': s0, s1, y0, y1 = 0, w.L, y + .95, y + 2.45; holes.append((s0, s1, y0, y1)); m.rooms(w, s0, s1, y0, y1, -.08, (u(s0), u(s1)), v(.95, 2.45), lit); [m.bar(w, c, c + .05, y0, y1, -.09, .0, 'frame', frame0, 'btu') for c in (0, w.L / 2)]; [m.bar(w, 0, w.L, h, h + .05, -.09, .0, 'frame', frame0, 'blr') for h in (y0, y0 + .5, y1 - .05)]; continue
                if kind == 'pair': spans = [(a + .28, a + each * .5 - .12), (a + each * .5 + .12, a + each - .28)]
                elif kind == 'wide': spans = [(a + .3, a + each - .75)]
                else: spans = []
                for s0, s1 in spans:
                    y0, y1 = y + 1., y + 2.4; holes.append((s0, s1, y0, y1)); window(m, w, s0, s1, y0, y1, (u(s0), u(s1)), v(1., 2.4), frame, lit, wall=mul(tint, .85))
                if kind == 'wide':
                    if dice < .75: m.put(m.r.choice(('ac-box', 'ac-box', 'ac-1', 'ac-2')), w, a + each - .38, y + m.r.uniform(.85, 1.5), 0.)
                    if m.r.random() < .3 * busy: washing(m, w, a + .4, a + each - .9, y + .8)
                if spans and m.r.random() < .5 * busy: eave(m, w, a + .1, a + each - (.6 if kind == 'wide' else .1), y + 2.72, m.r.uniform(.45, .75), mul(m.r.choice(METALS), .55))
                if kind == 'box':
                    d = m.r.uniform(.6, .95); added(m, w, a + .15, a + each - .2, y + .25, y + 2.72, d, m.r.choice((*METALS, tint, tint)), frame, (u(a + .15), u(a + each - .2)), v(1.2, 2.6), m.r.choice(('painted', 'ribs', 'painted')), lit)
                    if m.r.random() < .5: m.put('ac-box', w, a + each * .5, y + .3, d)
                if kind == 'cage':
                    s0, s1 = a + .15, a + each - .2; holes.append((s0 + .3, s1 - .3, y + .1, y + 2.3)); window(m, w, s0 + .3, s1 - .3, y + .1, y + 2.3, (u(s0 + .3), u(s1 - .3)), v(.1, 2.3), frame, lit, wall=mul(tint, .7), sill=False, sash=0)
                    cage(m, w, s0, s1, y + .1, y + 2.6, m.r.uniform(.7, 1.), m.r.choice((color('A8B0B2'), color('4E6A5C'), color('7A6A58'))));
                    if m.r.random() < .5: m.put('plant-%d' % m.r.randint(1, 2), w, s0 + .5, y + .1, .4)
                    if m.r.random() < .6: m.put('washing-%d' % m.r.randint(1, 3), w, (s0 + s1) / 2, y + 2.3, .5)
            m.wall(w, wall, 0, w.L, y, y + floor, 0, tint, holes)
            m.bar(w, 0, w.L, y - .1, y + .12, 0, .07, 'slab', mul(mix(tint, (.7, .68, .64), .5), .95), 'blr', 0. if w.round else .015)
        for k in down: pipes(m, w, k * each - .15, base, top, m.r.randint(1, 3))
        m.bar(w, 0, w.L, top - .1, top + .1, 0, .3, 'slab', (.66, .64, .6), 'b')
        # Signs out over the street.
        if not w.round:
            n = max(1, int(w.L / 5)); s = m.r.uniform(.8, 2.)
            for q in range(n):
                i = m.r.randrange(6)
                if m.r.random() < .75: y = base + m.r.uniform(.3, 2.); long = m.r.uniform(2.6, 4.4); hanging(m, w, s, y, y + long, 'V%d' % i, TALLS[int(m.sheet[-1]) - 1][i], long * 192 / 896, m.r.uniform(.25, .6))
                s += w.L / n
    roof(m, high, hk, top, (wall, mul(B, .85)))
    return m


def shophouse(seed, lot, floors=3, sheet=2, colour=None, trade=.9, floor=3.5, base=4.2):
    """An old shophouse: plaster with pilasters and bands, tall windows with louvred shutters, a gable with the year on it."""
    m = Mass(seed, sheet); pts, kinds = [p for p, _ in lot], [k for _, k in lot]
    if outline(pts) is not pts: pts = pts[::-1]; kinds = kinds[::-1]; kinds = kinds[1:] + kinds[:1]
    m.ground = pts
    A = colour or m.r.choice([color(c) for c in ('C9B27E', '8FA89A', 'B9776A', 'A9B4B8', 'C8C0AC', '7F93A8')]); trim_ = mul(mix(A, (.8, .78, .72), .7), 1.); wood = m.r.choice([color(c) for c in ('2F5A4E', '5A3A28', '3E5468', '7A2F28')]); top = base + floors * floor
    for w in sides(pts, kinds):
        if w.kind != 'street': m.wall(w, 'plaster', 0, w.L, 0, top, 0, mul(A, .6)); continue
        foot(m, w, base, ('plaster', mul(A, .9)), trade); bays = max(1, round(w.L / 4.4)); each = w.L / bays
        m.bar(w, 0, w.L, base - .12, base + .14, 0, .22, 'slab', trim_, 'b', .03)
        for f in range(floors):
            y = base + f * floor; holes = []
            for k in range(bays):
                n = 2 if each < 4 else 3; x0 = k * each + .55; wide = (each - 1.1) / n
                for q in range(n):
                    c = x0 + wide * (q + .5); a, b = c - .42, c + .42; y0, y1 = y + .75, y + 2.75; holes.append((a, b, y0, y1)); window(m, w, a, b, y0, y1, (round(w.run / 4.4) + k + (q + .2) / n, round(w.run / 4.4) + k + (q + .8) / n), (f + 1.2, f + 1.8), wood, .9, wall=trim_, panes=2, sash=0, deep=.2)
                    m.bar(w, a - .12, b + .12, y1 + .02, y1 + .16, 0, .1, 'slab', trim_, 'b', .02); open_ = m.r.random()
                    for s, sg in ((a, -1), (b, 1)):  # shutters: folded back, ajar or shut
                        if open_ < .55: p, r_ = (s + sg * .42, s + sg * .02); m.bar(w, min(p, r_), max(p, r_), y0, y1, .02, .06, 'ribs', wood, 'b', .008)
                        elif open_ < .75: e = s - sg * .42; m.bar(w, min(e, s), max(e, s), y0, y1, -.04, .0, 'ribs', wood, 'b', .008)
            m.wall(w, 'plaster', 0, w.L, y, y + floor, 0, mul(A, 1 - .04 * (f % 2)), holes); m.bar(w, 0, w.L, y + floor - .16, y + floor, 0, .14 if f < floors - 1 else .34, 'slab', trim_, 'b', .03)
            if f and m.r.random() < .6: c = m.r.uniform(.6, max(.7, w.L - .9)); m.put(m.r.choice(('ac-box', 'ac-1', 'ac-2')), w, c, y + .1, 0.)
            if m.r.random() < .45: washing(m, w, .6, min(w.L - .4, 3.2), y + .9)
        for k in range(bays + 1): c = min(max(k * each, .22), w.L - .22); m.bar(w, c - .22, c + .22, base + .14, top - .16, 0, .12, 'slab', trim_, 'btu', .02)
        pipes(m, w, w.L - .7, base, top, 1)
        for q in range(max(1, int(w.L / 4.5))):
            i = m.r.randrange(6); y = base + .5; long = m.r.uniform(2.4, 3.4); hanging(m, w, .4 + q * w.L / max(1, int(w.L / 4.5)), y, y + long, 'V%d' % i, TALLS[int(m.sheet[-1]) - 1][i], long * 192 / 896, .3)
    roof(m, pts, kinds, top, ('plaster', mul(A, .8)), .9); return m

def pencil(seed, lot, floors=9, sheet=3, wall='tiles', colour=None, trade=1., floor=3.4, base=4.2):
    """A narrow house full of bars, offices and clubs: glass over the whole front, a board for each floor, a stack of signs at its edge."""
    m = Mass(seed, sheet); pts, kinds = [p for p, _ in lot], [k for _, k in lot]; j = int(m.sheet[-1]) - 1
    if outline(pts) is not pts: pts = pts[::-1]; kinds = kinds[::-1]; kinds = kinds[1:] + kinds[:1]
    m.ground = pts
    A = colour or m.r.choice([color(c) for c in ('D8D4CA', '9A8E80', '6E7880', 'A8584A', 'B8BCB8')]); frame = m.r.choice(FRAMES); top = base + floors * floor
    for w in sides(pts, kinds):
        if w.kind != 'street':
            m.wall(w, wall, 0, w.L, 0, top, 0, mul(A, .75))
            for k in range(int(w.L / 4)): pipes(m, w, 1. + k * 4., base, top, 2)
            for f in range(floors):
                if w.L > 3 and m.r.random() < .8: m.put(m.r.choice(('ac-1', 'ac-2')), w, w.L * m.r.uniform(.2, .8), base + f * floor + 1., 0.)
            continue
        foot(m, w, base, (wall, mul(A, .85)), trade); stack = w.L > 4.5
        for f in range(floors):
            y = base + f * floor; s0, s1 = .45, w.L - (.45 if not stack else .7); y0, y1 = y + 1.0, y + 3.05; kind = m.r.choice((.5, .5, 1., 0.)); dark = m.r.random() < .3
            window(m, w, s0, s1, y0, y1, (.03, max(1, round(w.L / 5)) - .03), (f + 1.08, f + 1.92), frame, 0. if dark else 1., kind, wall=mul(A, .8), panes=max(2, round((s1 - s0) / 1.3)), sash=0, sill=False, bar=.06, deep=.16)
            m.wall(w, wall, 0, w.L, y, y + floor, 0, A, [(s0, s1, y0, y1)]); m.bar(w, 0, w.L, y - .06, y + .06, 0, .05, 'slab', mul(A, .8), 'b', .01)
            if m.r.random() < .55: i = m.r.randrange(12); L = min(s1 - s0, 4.); fascia(m, w, s0, s0 + L, y + .22, y + .22 + L * 192 / 1024, i, .14)
        if stack:
            s = w.L - .32; m.bar(w, s - .05, s + .05, base + .2, top + 1.5, .1, .2, 'steel', (.4, .4, .42), 'b')
            y = base + .35; q = 0
            while y < min(top - 1, base + 30):
                i = m.r.randrange(6); long = m.r.choice((1.1, 1.1, 2.9)); cell = ('B%d' % m.r.randrange(4), 1.05) if long < 2 else ('V%d' % i, long * 192 / 896); lit = m.r.random() < .7
                hanging(m, w, s, y, y + long, cell[0], (TALLS[j][i] if long > 2 else 'F4F0E0') if lit else '', cell[1], .22); y += long + .12
    roof(m, pts, kinds, top, (wall, mul(A, .8)), 1.3); return m


# ---- what time does

def open_sky(m, cell=.3, reach=2.6, rays=22):
    """How much of the sky and street every corner sees past the rest of the house, kept in its colour. A grid of filled cells, looked through along rays."""
    P = np.array([[c[0] for c in t] for f in m.faces.values() for t in f]); lo = P.reshape(-1, 3).min(0) - 1; size = np.ceil((P.reshape(-1, 3).max(0) + 1 - lo) / cell).astype(int) + 1
    full = np.zeros(size, bool); area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; rng = np.random.default_rng(1)
    big = area > .004; Q, n = P[big], np.clip(np.ceil(area[big] / (cell * cell) * 3).astype(int), 1, 4000); at = np.repeat(np.arange(len(Q)), n); a, b = rng.random(len(at)), rng.random(len(at)); flip = a + b > 1; a[flip], b[flip] = 1 - a[flip], 1 - b[flip]
    pts = Q[at, 0] + (Q[at, 1] - Q[at, 0]) * a[:, None] + (Q[at, 2] - Q[at, 0]) * b[:, None]; full[tuple(((pts - lo) / cell).astype(int).T)] = True
    k = np.arange(rays) + .5; z = 1 - k / rays; phi = k * 2.399963; ring = np.sqrt(1 - z * z); D = np.stack([ring * np.cos(phi), ring * np.sin(phi), z], 1); w = z / z.sum(); steps = np.arange(cell * 1.6, reach, cell * .8)
    def seen(p, n):
        out = np.ones(len(p)); up = np.where(np.abs(n[:, 1:2]) < .9, np.array([[0., 1, 0]]), np.array([[1., 0, 0]])); t = np.cross(up, n); t /= np.linalg.norm(t, axis=1, keepdims=True); b = np.cross(n, t); s = np.zeros(len(p))
        for d, q in zip(D, w):
            way = t * d[0] + b * d[1] + n * d[2]; free = np.ones(len(p))
            for g in steps:
                c = ((p + n * cell * .7 + way * g - lo) / cell).astype(int); ok = ((c >= 0) & (c < size)).all(1); hit = np.zeros(len(p), bool); hit[ok] = full[tuple(c[ok].T)]; free = np.where(hit, np.minimum(free, .15 + .85 * (g / reach) ** 1.0), free)
            s += free * q
        return s
    return seen

def aged(m, dirt=1., cell=.3, reach=2.6):
    """Shade in corners, dirt at the foot, rain marks: into the colours of the corners."""
    seen = open_sky(m, cell, reach)
    for paint, faces in m.faces.items():
        if paint in ('hemo_rooms', 'wares', 'bulb'): continue
        P = np.array([[c[0] for c in t] for t in faces]).reshape(-1, 3); N = np.array([[c[1] for c in t] for t in faces]).reshape(-1, 3); C = np.array([[c[3] for c in t] for t in faces], float).reshape(-1, 3)
        ao = np.empty(len(P))
        for i in range(0, len(P), 60000): ao[i:i + 60000] = seen(P[i:i + 60000], N[i:i + 60000])
        k = .22 + .78 * np.clip(ao * 1.12, 0, 1) ** 1.15
        if not paint.startswith('signs'):
            low = np.clip(1 - P[:, 1] / 1.1, 0, 1) ** 1.5; n1 = np.sin(P[:, 0] * 1.7 + P[:, 2] * 2.3) * .5 + np.sin(P[:, 0] * .53 - P[:, 2] * .71 + P[:, 1] * .31) * .5
            C *= (1 - .45 * dirt * low * (.7 + .3 * n1))[:, None] * np.array([1., .985, .96]) ** (low[:, None] * 2); C *= (1 + .07 * n1)[:, None]
        C = np.clip(C * k[:, None], 0, 1); it = iter(map(tuple, C.tolist()))
        m.faces[paint] = [tuple((c[0], c[1], c[2], next(it)) for c in t) for t in faces]
    return m

WARM = [tuple(v * .7 for v in c) for c in ((1, 1, 1), (1., .84, .62), (.86, .95, 1.), (1., .76, .5), (1., .92, .8))]
def save(m, path):
    t = kit.Thing(None); t.parts[''].faces = m.faces; return kit.write(path, t, looks(WARM[m.seed % len(WARM)]))

def pack(job):
    """Writes shapes that several houses share."""
    path, faces, seed = job; t = kit.Thing(None); t.parts[''].faces = faces; b, n = kit.write(path, t, looks(WARM[seed % len(WARM)]), fine=256., grain=2048, shades=4); return b, n, list(faces)
