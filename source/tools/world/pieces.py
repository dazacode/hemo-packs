"""Furniture and clutter of the city that no scan was found for, built from the trim sheet: one or two surfaces each, all shared with the houses.

    python3 tools/world/pieces.py OUT [name ...]        needs numpy

A piece stands on y 0 or, if it hangs, hangs from there; what is fixed to a wall has its back at z 0; the front looks to +z."""
import math, os, random, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city, kit
from city import Mass, Side, band, color, mul

def side(wide, z=0., turn=0.):
    """A front so wide, its middle at x 0."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); q = lambda x: (x * c + z * s, -x * s + z * c); return Side(q(-wide / 2), q(wide / 2))
def round_(m, x, z, rings, tint=(1, 1, 1), name='painted', n=12, paint='trim'):
    """A body of rotation: rings (y, radius)."""
    y0, h = city.BANDS[name]; run = 0.
    for (a, r), (b, q) in zip(rings, rings[1:]):
        long = math.hypot(b - a, q - r); nx, ny = (b - a) / max(long, 1e-6), (r - q) / max(long, 1e-6)
        for i in range(n):
            t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; P = lambda t, r, y: (x + r * math.sin(t), y, z + r * math.cos(t)); N = lambda t: (nx * math.sin(t), ny, nx * math.cos(t)); g = max(r, q) * 2 * math.pi / n; v0, v1 = run % .4, run % .4 + min(long, .09 if h < 70 else .1 + h / 900)
            uv = [((i * g) / 4, (y0 + 4 + min(h - 8, v1 * 512)) / 2048), (((i + 1) * g) / 4, (y0 + 4 + min(h - 8, v1 * 512)) / 2048), (((i + 1) * g) / 4, (y0 + 4 + min(h - 8, v0 * 512)) / 2048), ((i * g) / 4, (y0 + 4 + min(h - 8, v0 * 512)) / 2048)]
            m.quad(paint, [P(t0, r, a), P(t1, r, a), P(t1, q, b), P(t0, q, b)], uv, tint, [N(t0), N(t1), N(t1), N(t0)])
        run += long
def box(m, x0, x1, y0, y1, z0, z1, name='painted', tint=(1, 1, 1), bevel=.012, skip=''):
    w = Side((x0, z0), (x1, z0)); m.bar(w, 0, x1 - x0, y0, y1, 0, z1 - z0, name, tint, skip, bevel)
def cloth(m, x0, x1, y0, y1, tint, z=0., folds=3, shape=None, seed=0):
    """Something thin that hangs, seen from both sides. shape: how wide it is by height (0 top, 1 foot)."""
    r = random.Random(seed); nx, ny = 4, 3; ph = r.random() * 6; mid = (x0 + x1) / 2; half = (x1 - x0) / 2
    def P(i, j): u, v = i / nx, j / ny; k = shape(v) if shape else 1.; return (mid + half * (u * 2 - 1) * k, y1 + (y0 - y1) * v, z + math.sin(u * folds * 2.1 + ph) * .035 * (.4 + v) + math.sin(v * 3 + ph) * .02)
    for i in range(nx):
        for j in range(ny):
            q = [P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), P(i, j)]; uv = [(p[0] / .5, -p[1] / .5) for p in q]; m.quad('cloth', q, uv, tint); m.quad('cloth', [q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]], mul(tint, .8))
CLOTHES = [color(c) for c in ('E8E6E0', '3A5E8C', 'B8483C', '2E3440', 'D8B45A', '6A8A6A', 'C8D4DC', '8A5A78', 'F0EEE8', '4A4A4A', '7AA0B8')]

def ac_box(m):
    t = color('C9C5B6'); w = side(.62); m.bar(w, 0, .62, .06, .46, 0, .5, 'painted', t, 'bf', .012); m.bar(w, 0, .62, .06, .46, .49, .5, 'painted', mul(t, .8), 'blrtu')
    m.bar(w, .03, .59, .1, .43, .5, .515, 'ribs', mul(t, .5), 'b')
    for x in (.05, .55): m.tube([(x - .31, .05, 0), (x - .31, .05, .48)], .014, 'steel', (.5, .5, .5), 4); m.tube([(x - .31, -.3, 0), (x - .31, .05, .44)], .014, 'steel', (.5, .5, .5), 4)
def washing(m, k):
    r = random.Random(k * 11); x = -1.05
    while x < .95:
        t = r.choice(CLOTHES); kind = r.choice(('shirt', 'shirt', 'towel', 'legs', 'small'))
        if kind == 'towel': w = r.uniform(.35, .6); cloth(m, x, x + w, -r.uniform(.6, 1.), 0, t, 0, 3, None, x)
        elif kind == 'small': w = .2; cloth(m, x, x + w, -.28, 0, t, 0, 1, lambda v: 1 - .4 * v, x)
        elif kind == 'legs': w = .4; h = r.uniform(.8, 1.); [cloth(m, x + w * a, x + w * b, -h, 0, t, .01 * a, 1, None, x + a) for a, b in ((0, .52), (.48, 1))]
        else:
            w = .62; h = r.uniform(.6, .75); cloth(m, x + .11, x + w - .11, -h, 0, t, 0, 2, None, x)
            for s in (0, 1): a = x + .13 if s == 0 else x + w - .13; b = x if s == 0 else x + w; q = [(b, -.36, .02), (a, -.3, .02), (a, -.02, .0), (b + (.08 if s == 0 else -.08), -.12, .01)]; q = q if s == 0 else [q[1], q[0], q[3], q[2]]; uv = [(p[0] / .5, -p[1] / .5) for p in q]; m.quad('cloth', q, uv, mul(t, .9)); m.quad('cloth', [q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]], mul(t, .7))
        x += w + r.uniform(.02, .12)
def leaf(m, at, a, up, long, wide, tint):
    d = (math.sin(a) * math.cos(up), math.sin(up), math.cos(a) * math.cos(up)); s = (math.cos(a), 0, -math.sin(a)); mid = tuple(at[k] + d[k] * long * .55 + (0, .03 * long, 0)[k] for k in range(3)); end = tuple(at[k] + d[k] * long - (0, .28 * long, 0)[k] for k in range(3)); L, R = tuple(mid[k] - s[k] * wide / 2 for k in range(3)), tuple(mid[k] + s[k] * wide / 2 for k in range(3))
    uv = [(.02, .52), (.06, .53), (.04, .56), (.02, .55)]
    m.quad('trim', [at, R, end, L], uv, tint); m.quad('trim', [at, L, end, R], uv, mul(tint, .7))
def plant(m, k):
    r = random.Random(k); pot = color('9A5236') if k == 1 else color('5A6468'); h = .3 if k == 1 else .42; round_(m, 0, 0, [(0, h * .3), (h * .85, h * .42), (h * .85, h * .47), (h, h * .47), (h, h * .4), (h * .9, 0)], pot, 'painted', 10); green = color('4E7A34') if k == 1 else color('3A6A3E')
    for q in range(40 if k == 1 else 56):
        a = q * 2.4; y = h * .9 + (q / 56) * (.35 if k == 1 else .8); leaf(m, (math.sin(a) * .03, y, math.cos(a) * .03), a, r.uniform(.2, 1.1), r.uniform(.22, .4), r.uniform(.06, .11), mul(green, r.uniform(.6, 1.3)))
def lamp_arm(m):
    t = color('2E3A36'); m.tube([(0, .02, 0), (0, .42, .06), (0, .5, .22), (0, .46, .5), (0, .38, .55)], .014, 'painted', t, 5); round_(m, 0, .55, [(.22, .17), (.3, .13), (.38, .04), (.4, .0)], t, 'painted', 12); round_(m, 0, .55, [(.38, .03), (.3, .12), (.22, .165)], (.9, .9, .86), 'painted', 12); round_(m, 0, .55, [(.24, .0), (.25, .045), (.3, .045), (.34, .0)], (1, 1, 1), 'painted', 8, 'bulb')
def tank(m):
    t = color('AEB4B4'); [m.tube([(x, 0, z), (x, .9, z)], .04, 'steel', (.5, .5, .5), 4) for x in (-.6, .6) for z in (-.6, .6)]; box(m, -.72, .72, .86, .94, -.72, .72, 'steel', (.5, .5, .5), 0)
    rings = [(.94, .78)]; y = .94
    while y < 2.5: rings += [(y + .04, .8), (y + .2, .8), (y + .24, .78)]; y += .24
    round_(m, 0, 0, rings + [(y + .12, .5), (y + .16, .24), (y + .24, .24), (y + .24, 0)], t, 'steel', 18); m.tube([(.75, 2.2, 0), (.95, 2.2, 0), (.95, 0, 0)], .03, 'painted', (.5, .5, .5), 5)
def vending(m, k):
    t = [color('D8DCDC'), color('B02A2A'), color('2A5A9A')][k - 1]; w = side(1.); m.bar(w, 0, 1., .06, 1.86, -.72, 0, 'painted', t, 'uf', .02); m.bar(w, 0, 1., 0, .06, -.68, -.05, 'painted', (.1, .1, .1), 'bt')
    m.bar(w, 0, 1., .06, .1, 0, .001, 'painted', t, 'blrtu'); m.bar(w, .02, .98, .1, .72, 0, .012, 'painted', mul(t, .9), 'b', .008); m.bar(w, .16, .84, .2, .42, .012, .02, 'painted', (.06, .06, .07), 'b'); m.bar(w, .02, .98, 1.72, 1.84, 0, .012, 'painted', mul(t, .9), 'b', .006)
    m.picture(w, 'drinks', .05, .95, .76, 1.7, .006, 'wares', (0, 1)); m.bar(w, .02, .06, .72, 1.72, 0, .03, 'steel', (.7, .7, .7), 'b'); m.bar(w, .94, .98, .72, 1.72, 0, .03, 'steel', (.7, .7, .7), 'b'); m.bar(w, .02, .98, .72, .76, 0, .03, 'steel', (.7, .7, .7), 'b')
    m.bar(w, .84, .93, .5, .68, .012, .025, 'painted', (.08, .08, .09), 'b')
def stall(m, k):
    """A cart with a roof, where somebody cooks."""
    t = [color('8E9A9C'), color('7A3A2E'), color('3E6A62')][k - 1]; box(m, -.95, .95, .28, .84, -.42, .42, 'steel' if k == 1 else 'painted', t, .015); box(m, -1.02, 1.02, .84, .88, -.5, .56, 'steel', (.8, .8, .8), .01)
    for x in (-.7, .7): round_(m, x, 0, [(0, 0)], t); m.tube([(x - .28, .28, .44), (x, .28, .44)], .02, 'steel', (.4, .4, .4), 4)
    for x in (-.62, .62):
        for q in range(12): a, b = q * math.pi / 6, (q + 1) * math.pi / 6; m.tube([(x + .26 * math.cos(a), .28 + .26 * math.sin(a), .46), (x + .26 * math.cos(b), .28 + .26 * math.sin(b), .46)], .025, 'painted', (.08, .08, .08), 4)
    for x in (-.95, .95):
        for z in (-.42, .42): m.tube([(x, .88, z), (x, 2.1, z)], .016, 'steel', (.6, .6, .6), 4)
    c = color(('B8442E', '2E6A8A', 'C8983A')[k - 1])
    for z0, z1, y0, y1 in ((-.75, 0, 2.05, 2.38), (0, .95, 2.38, 1.98)):
        q = [(-1.2, y1 if z1 > .5 else y0, z1 if z1 > .5 else z0), (1.2, y1 if z1 > .5 else y0, z1 if z1 > .5 else z0), (1.2, 2.38, 0), (-1.2, 2.38, 0)]; q = q if z1 > .5 else [q[1], q[0], q[3], q[2]]; uv = [(p[0] / .5, p[2] / .5) for p in q]; m.quad('cloth', q, uv, c); m.quad('cloth', [q[1], q[0], q[3], q[2]], [uv[1], uv[0], uv[3], uv[2]], mul(c, .75))
    w = side(2.4, .95); m.picture(w, 'C%d' % (k % 2), 0, 1.2, 1.7, 1.98, 0.); m.picture(w, 'C%d' % (k % 2), 1.2, 2.4, 1.7, 1.98, 0.); g = side(1.9, .43); m.picture(g, 'F%d' % (k * 2), .1, 1.8, .36, .7, .004)
    for q, x in enumerate((-.7, -.25, .2, .65)): r = (.17, .2, .15, .18)[q]; round_(m, x, .02, [(.88, r), (.88 + r * 1.1, r), (.88 + r * 1.1, r * 1.06), (.88 + r * 1.25, r * .7), (.88 + r * 1.35, 0)], (.75, .76, .78), 'steel', 12)
    for x in (-.55, .55): m.tube([(x, 2.3, .1), (x, 1.92, .1)], .005, 'painted', (.05, .05, .05), 3); round_(m, x, .1, [(1.8, 0), (1.82, .035), (1.87, .042), (1.92, .015)], (1, 1, 1), 'painted', 8, 'bulb')
def umbrella(m, k):
    t = [color('B03A34'), color('2A5E86'), color('3E7050'), color('D0C8B4')][k - 1]; m.tube([(0, 0, 0), (0, 2.45, 0)], .022, 'steel', (.6, .6, .6), 6); round_(m, 0, 0, [(0, .26), (.08, .26), (.1, .05), (.2, .04)], (.3, .3, .3), 'slab', 10); n = 8; R = 1.3
    for q in range(n):
        a, b = q * 2 * math.pi / n, (q + 1) * 2 * math.pi / n; o, p = (R * math.sin(a), 2.05, R * math.cos(a)), (R * math.sin(b), 2.05, R * math.cos(b)); u, v = (R * .55 * math.sin(a), 2.36, R * .55 * math.cos(a)), (R * .55 * math.sin(b), 2.36, R * .55 * math.cos(b)); top = (0, 2.5, 0); c = t if q % 2 == 0 or k != 4 else mul(t, .7); f = lambda z: [(w[0] / .5, w[2] / .5) for w in z]
        z = [o, p, v, u]; m.quad('cloth', z, f(z), c); y = [z[1], z[0], z[3], z[2]]; m.quad('cloth', y, f(y), mul(c, .6)); z = [u, v, top, top]; m.quad('cloth', z, f(z), c); y = [v, u, top, top]; m.quad('cloth', y, f(y), mul(c, .6)); d = [(o[0], 1.9, o[2]), (p[0], 1.9, p[2]), p, o]; m.quad('cloth', d, [(w[0] / .5, w[1] / .5) for w in d], c); m.tube([(0, 2.1, 0), u], .008, 'steel', (.5, .5, .5), 3); m.quad('cloth', [d[1], d[0], d[3], d[2]], [(w[0] / .5, w[1] / .5) for w in d], mul(c, .6))
def bollard(m): round_(m, 0, 0, [(0, .1), (.05, .1), (.06, .07), (.72, .065), (.72, .08), (.78, .08), (.84, .05), (.86, 0)], color('4A4E50'), 'painted', 12); round_(m, 0, 0, [(.52, .068), (.62, .068)], (.8, .78, .7), 'painted', 12)
def railing(m):
    t = color('6A7476'); [m.tube([(x, 0, 0), (x, 1.02, 0)], .025, 'painted', t, 6) for x in (-1, 1)]; [m.tube([(-1, y, 0), (1, y, 0)], .022, 'painted', t, 6) for y in (.16, 1.02)]; [m.tube([(-1 + .2 * k, .16, 0), (-1 + .2 * k, 1.02, 0)], .009, 'painted', t, 4) for k in range(1, 10)]
def crate(m, k):
    t = [color('B8442E'), color('2A5E9A'), color('C8A23A'), color('3E7A50')][k - 1]; W, D, H = .5, .34, .28; box(m, -W / 2, W / 2, 0, .02, -D / 2, D / 2, 'painted', mul(t, .7), 0)
    for a in (0, 90, 180, 270):
        w = side(W if a % 180 == 0 else D, (D if a % 180 == 0 else W) / 2, a); L = w.L
        for y0, y1 in ((0, .05), (.09, .12), (.16, .19), (.23, H)): m.bar(w, 0, L, y0, y1, -.012, 0, 'painted', t, 'lr')
        for q in range(5): s = (L - .03) * q / 4; m.bar(w, s, s + .03, 0, H, -.014, -.002, 'painted', mul(t, .92), 'tu')
def dish(m):
    t = color('C8CAC6'); m.tube([(0, 0, 0), (0, .45, 0), (0, .55, .12)], .025, 'steel', (.6, .6, .6), 5); c, n = (0, .75, .16), 14; k = math.radians(35)
    rot = lambda p: (p[0] + c[0], p[1] * math.cos(k) + p[2] * math.sin(k) + c[1], p[2] * math.cos(k) - p[1] * math.sin(k) + c[2]); rings = [(0., 0.), (.2, .02), (.32, .06), (.4, .1)]
    for (r, z), (q, y) in zip(rings, rings[1:]):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; v = [rot((r * math.cos(a), r * math.sin(a), z)), rot((q * math.cos(a), q * math.sin(a), y)), rot((q * math.cos(b), q * math.sin(b), y)), rot((r * math.cos(b), r * math.sin(b), z))]; uv = [(.1, .52), (.13, .52), (.13, .55), (.1, .55)]; m.quad('trim', v, uv, t); m.quad('trim', v[::-1], uv, mul(t, .7))
    m.tube([rot((0, -.38, .09)), rot((0, 0, .42))], .01, 'steel', (.5, .5, .5), 4); round_(m, *[rot((0, 0, .42))[i] for i in (0, 2)], [(rot((0, 0, .42))[1] - .03, .03), (rot((0, 0, .42))[1] + .05, .03)], (.4, .4, .4), 'painted', 6)
def antenna(m):
    m.tube([(0, 0, 0), (0, 3.2, 0)], .018, 'steel', (.6, .6, .6), 5); m.tube([(-.7, 2.9, 0), (.7, 2.9, 0)], .01, 'steel', (.6, .6, .6), 4)
    for q in range(8): x = -.65 + q * .185; h = .34 - q * .022; m.tube([(x, 2.9, -h), (x, 2.9, h)], .006, 'steel', (.7, .7, .7), 3)
def shed(m):
    """A hut of iron sheets on a roof."""
    t = color('8A9298'); 
    for a, w_, z in ((0, 3., 1.1), (90, 2.2, 1.5), (180, 3., 1.1), (270, 2.2, 1.5)): w = side(w_, z, a); [m.flat(w, 'trim', 0, w.L, y, min(2.3, y + .95), 0, mul(t, .9 + .1 * (a % 180 == 0)), band('ribs', a / 40, a / 40 + w.L, .95)) for y in (0, .95, 1.9)]
    w = side(3.4, 0); m.plate(w, 0, 3.4, 2.62, -1.3, 2.2, 1.4, 'ribs', color('7A4A38')); w = side(3., 1.1); m.bar(w, .3, 1.15, 0, 1.95, 0, .03, 'painted', color('4E6A5C'), 'b', .01); m.bar(w, 1.6, 2.6, 1., 1.8, 0, .04, 'frame', (.5, .5, .5), 'b'); m.rooms(w, 1.65, 2.55, 1.05, 1.75, .045, (.2, .8), (.2, .8), .6)

# What a house front is made of: it stands before the wall, which needs no hole for it. The middle of its back foot is at 0.
FR = [color(c) for c in ('8A9094', '5C4A3A', '2E5A4C', 'B8BCBC', '3A4046')]
def rim(m, w, a, b, y0, y1, tone, t=.08, d=.07, sill=True):
    m.bar(w, a - t, b + t, y1, y1 + t, 0, d, 'slab', tone, 'b'); m.bar(w, a - t, a, y0, y1, 0, d, 'slab', tone, 'btu'); m.bar(w, b, b + t, y0, y1, 0, d, 'slab', tone, 'btu')
    if sill: m.bar(w, a - t - .05, b + t + .05, y0 - .08, y0, 0, d + .08, 'slab', mul(tone, 1.1), 'b')
def panes(m, w, a, b, y0, y1, n, fr, u=(.12, .88), v=(.3, .8), z=.015, cross=.32, kind=0., bar=.045, lit=.9):
    m.rooms(w, a, b, y0, y1, z, u, v, lit, kind); f = z + .045
    m.bar(w, a, b, y0, y0 + bar, z, f, 'frame', fr, 'blru'); m.bar(w, a, b, y1 - bar, y1, z, f, 'frame', fr, 'blrt')
    for k in range(n + 1): c = a + (b - a - bar) * k / n; m.bar(w, c, c + bar, y0 + bar, y1 - bar, z, f, 'frame', fr, 'btu')
    if cross: m.bar(w, a + bar, b - bar, y0 + (y1 - y0) * cross, y0 + (y1 - y0) * cross + bar * .8, z, f - .01, 'frame', fr, 'blr')
def win(m, wide, k):
    w = side(wide + 1.); a, b = .5, .5 + wide; tone = [(.62, .6, .56), (.45, .44, .42), (.72, .7, .66), (.5, .42, .36)][k % 4]; rim(m, w, a, b, 0, 1.42, tone); panes(m, w, a, b, 0, 1.42, max(1, round(wide / .75)), FR[k % 5])
    if k % 2 and wide > 1.2:  # iron before it
        t = FR[(k + 2) % 5]; [m.bar(w, a, b, y, y + .025, .2, .222, 'painted', t, 'blr') for y in (.02, .5, 1.36)]; n = round(wide / .16); [m.bar(w, a + (wide - .015) * q / n, a + (wide - .015) * q / n + .015, .02, 1.38, .2, .215, 'painted', t, 'btu') for q in range(n + 1)]
def tall(m, k):
    wood = [color(c) for c in ('2F5A4E', '5A3A28', '3E5468')][k - 1]; w = side(2.); a, b = .6, 1.4; tone = (.72, .69, .62); rim(m, w, a, b, 0, 2., tone); panes(m, w, a, b, 0, 2., 2, wood, (.3, .7), (.2, .85), cross=.7)
    for s, t in ((a - .46, a - .06), (b + .06, b + .46)): m.bar(w, s, t, .02, 1.98, .02, .06, 'ribs', wood, 'b')
    m.bar(w, a - .16, b + .16, 2.08, 2.2, 0, .16, 'slab', tone, 'b', .02)
def works(m, k): w = side(3.); rim(m, w, .3, 2.7, 0, 2.1, (.5, .48, .45)); panes(m, w, .3, 2.7, 0, 2.1, 5, FR[(4, 2)[k - 1]], (.05, .95), (.2, .85), cross=.35, kind=.5); m.bar(w, .3, 2.7, 1.4, 1.43, .015, .05, 'frame', FR[(4, 2)[k - 1]], 'blr')
def bay(m, k):
    t = [color(c) for c in ('8E9A9C', '6E7F74', 'A89A82', '7A4A3E', '5A6E86')][k - 1]; w = side(2.6); D = (.7, .9, .6, .8, .75)[k - 1]; fr = FR[k % 5]; city.added(m, w, 0, 2.6, 0, 2.45, D, t, fr, (.05, .95), (.4, .88), 'ribs' if k in (2, 4) else 'painted', .9)
def balcony(m, k):
    t = [color('A8B0B2'), color('4E6A5C'), color('7A6A58')][k - 1]; w = side(2.8); m.rooms(w, .4, 2.4, .02, 2.15, .02, (.15, .85), (.03, .75), .9); fr = FR[k]; [m.bar(w, c, c + .06, 0, 2.15, .02, .07, 'frame', fr, 'btu') for c in (.4, 1.37, 2.34)]; m.bar(w, .34, 2.46, 2.15, 2.25, 0, .08, 'slab', (.6, .58, .55), 'b'); city.cage(m, w, .05, 2.75, .02, 2.5 if k < 3 else 1.12, .85, t)
def eave_(m, k): w = side(2.3); m.plate(w, 0, 2.3, .2, 0, 0, .62, 'ribs', [color('5E6A6E'), color('7A4A3C'), color('4A5E54')][k - 1], .02); [m.tube([(x, -.2, 0), (x, .0, .5)], .01, 'steel', (.5, .5, .5), 3) for x in (-1., 1.)]
def rod(m, k):
    [m.tube([(x, 0, 0), (x, .05, .95)], .012, 'steel', (.8, .8, .8), 3) for x in (-1.1, 1.1)]; [m.tube([(-1.15, .04, d), (1.15, .04, d)], .008, 'steel', (.8, .8, .8), 3) for d in (.5, .85)]; n = Mass(k * 13); washing(n, k)
    for paint, faces in n.faces.items(): m.faces.setdefault(paint, []).extend(tuple(((c[0][0], c[0][1] + .04, c[0][2] + (.5 if k % 2 else .85)), *c[1:]) for c in t) for t in faces)
def door(m, k):
    """What stands in the way up to the flats: gate, stairs, letter boxes; the passage itself belongs to the house (city.doorway, bare)."""
    city.doorway(m, side(1.15), 0, 1.15, 2.6, None, 'things')
def pipe(m, k):
    w = side(1.); c = .5; r = (.055, .045, .07)[k - 1]; t = [color(c_) for c_ in ('A9A79C', '6E5A48', '8C8F8C')][k - 1]; m.tube([w.at(c, 0, r + .04), w.at(c, 3., r + .04)], r, 'painted', t, 6); m.bar(w, c - r - .03, c + r + .03, 1.4, 1.44, 0, r * 2 + .05, 'steel', (.7, .7, .7), 'b')
    if k == 3: m.tube([w.at(c + .2, 0, .06), w.at(c + .2, 3., .06)], .025, 'painted', (.5, .5, .48), 5)
def cable(m, k):
    for q in range(k):
        s = .07 + .06 * q + .02 * k; m.tube([(-1.6 + 3.2 * h / 5, -q * .035 - 4 * s * (h / 5) * (1 - h / 5), .1 + q * .02) for h in range(6)], (.013, .02, .009)[(q + k) % 3], 'painted', ((.03, .03, .03), (.25, .25, .24), (.12, .06, .05))[q % 3], 3)
FRONT = {**{'door-%d' % k: (lambda m, k=k: door(m, k)) for k in (1, 2, 3, 4)}, **{'pipe-%d' % k: (lambda m, k=k: pipe(m, k)) for k in (1, 2, 3)}, **{'cable-%d' % k: (lambda m, k=k: cable(m, k)) for k in (1, 2, 3)}, **{'win-%d%s' % (s, 'abcd'[k]): (lambda m, s=s, k=k: win(m, (1., 1.8, 2.4)[s - 1], k + s)) for s, many in ((1, 2), (2, 4), (3, 2)) for k in range(many)}, **{'tall-%d' % k: (lambda m, k=k: tall(m, k)) for k in (1, 2, 3)}, **{'works-%d' % k: (lambda m, k=k: works(m, k)) for k in (1, 2)}, **{'bay-%d' % k: (lambda m, k=k: bay(m, k)) for k in range(1, 6)},
         **{'balcony-%d' % k: (lambda m, k=k: balcony(m, k)) for k in (1, 2, 3)}, **{'eave-%d' % k: (lambda m, k=k: eave_(m, k)) for k in (1, 2, 3)}, **{'rod-%d' % k: (lambda m, k=k: rod(m, k)) for k in (1, 2, 3)}}

MAKE = {'ac-box': ac_box, 'lamp-arm': lamp_arm, 'tank': tank, 'bollard': bollard, 'railing': railing, 'dish': dish, 'antenna': antenna, 'shed': shed, **{'washing-%d' % k: (lambda m, k=k: washing(m, k)) for k in (1, 2, 3)}, **{'plant-%d' % k: (lambda m, k=k: plant(m, k)) for k in (1, 2)},
        **{'vending-%d' % k: (lambda m, k=k: vending(m, k)) for k in (1, 2, 3)}, **{'stall-%d' % k: (lambda m, k=k: stall(m, k)) for k in (1, 2, 3)}, **{'umbrella-%d' % k: (lambda m, k=k: umbrella(m, k)) for k in (1, 2, 3, 4)}, **{'crate-%d' % k: (lambda m, k=k: crate(m, k)) for k in (1, 2, 5, 6)}}
MAKE.update({'crate-%d' % (a): (lambda m, k=k: crate(m, k)) for a, k in ((1, 1), (2, 2), (5, 3), (6, 4))})
MAKE.update(FRONT)
if __name__ == '__main__':
    out, only = sys.argv[1], sys.argv[2:]
    for name, f in MAKE.items():
        if only and name not in only: continue
        k = int(name[-1]) if name[-1].isdigit() else 1; m = Mass(sum(map(ord, name)), (k - 1) % 4 + 1 if name.startswith('stall') else 1); f(m); hang = name.startswith('washing'); city.aged(m, 0. if hang or name in FRONT else .8, .07, .5); path = os.path.join(out, name + '.glb'); b, n = city.save(m, path); print('PIECE', json.dumps([name, b, n, round(os.path.getsize(path) / 1024, 1)]))
