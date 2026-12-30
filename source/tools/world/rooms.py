"""What one sees in open shops: sixteen pictures of 2 by 2 m, each a small set of shelves, jars, cartons or fruit built here and photographed from the front.

    Blender -b --factory-startup --python-exit-code 1 -P tools/world/rooms.py -- SIGNS OUT.png [name ...]

SIGNS is the folder with signs-1.webp to signs-4.webp (signs.mjs): pieces of them serve as labels. OUT is one sheet of 2048 x 2048, in the order of WARES in city.py."""
import bpy, math, os, random, sys, tempfile
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]; SIGNS, OUT, ONLY = args[0], args[1], args[2:]
NAMES = ('drinks', 'snacks', 'bottles', 'boxes', 'clothes', 'tools', 'herbs', 'phones', 'kitchen', 'tiles', 'fruit', 'fish', 'ceiling', 'floor', 'books', 'counter')
SIDE = 512
lin = lambda h: tuple(((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)))
BRIGHT = [lin(h) for h in ('D8262C', 'F2B51D', '1F6FB8', '1E8A4C', 'F4F1E8', 'E4E0D4', 'E8571F', '7A2A86', '101418', 'C8D4DC', 'F0D9A0', '3AA6B8', 'B8142E', 'FFFFFF', 'D9A25A', '5A2E1C')]
STEEL, WHITE, CARD, WOOD, DARK = lin('8E9498'), lin('E6E8E8'), lin('B98B5C'), lin('7A5230'), lin('1C1E22')

class Set:
    """Shapes gathered into one mesh. A face has a colour, how rough it is, whether it glows, and may carry a label."""
    def __init__(self, seed): self.r = random.Random(seed); self.v, self.f, self.c, self.u = [], [], [], []
    def face(self, p, col, rough=.5, glow=0., label=None):
        n = len(self.v); self.v += p; self.f.append(tuple(range(n, n + len(p)))); self.c.append((*col, rough, glow, 1. if label else 0.)); self.u.append(label or [(0, 0)] * len(p))
    def words(self, square=False):
        k = self.r.randrange(4); r = self.r
        if square: w, h = 224, 224; x, y = 1152 + r.randrange(4) * 224, r.choice((1152, 1824))
        else: w = r.uniform(180, 420); h = w * r.uniform(.4, .6); x, y = r.randrange(2) * 1024 + r.uniform(120, 480), r.randrange(6) * 192 + r.uniform(4, 40); h = min(h, 150)
        X, Y = (k % 2) * 2048, (k // 2) * 2048; u0, u1, v0, v1 = (X + x) / 4096, (X + x + w) / 4096, 1 - (Y + y + h) / 4096, 1 - (Y + y) / 4096; return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    def box(self, x0, x1, y0, y1, z0, z1, col, rough=.5, label=None, glow=0., turn=0.):
        """x right, y up, z towards the camera."""
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; c, s = math.cos(turn), math.sin(turn)
        q = lambda x, y, z: (cx + (x - cx) * c + (z - cz) * s, y, cz - (x - cx) * s + (z - cz) * c)
        A = [q(x0, y0, z1), q(x1, y0, z1), q(x1, y1, z1), q(x0, y1, z1), q(x0, y0, z0), q(x1, y0, z0), q(x1, y1, z0), q(x0, y1, z0)]
        self.face([A[0], A[1], A[2], A[3]], col, rough, glow, label)
        for i in ((1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7), (4, 5, 1, 0)): self.face([A[k] for k in i], col, rough, glow)
    def turned(self, x, z, rings, col, rough=.3, n=10, caps=None, label=None):
        """A body of rotation: rings (y, radius). caps: other colours by ring."""
        for k, ((y0, r0), (y1, r1)) in enumerate(zip(rings, rings[1:])):
            cc = (caps or {}).get(k, col)
            for i in range(n):
                a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                lab = None
                if label and k == label[0] and i in range(0, n // 2): t = i / (n // 2), (i + 1) / (n // 2); L = label[1]; u0, u1 = L[1][0], L[0][0]; lab = [(u0 + (u1 - u0) * t[0], L[0][1]), (u0 + (u1 - u0) * t[1], L[0][1]), (u0 + (u1 - u0) * t[1], L[2][1]), (u0 + (u1 - u0) * t[0], L[2][1])]
                self.face([(x + r0 * math.cos(a), y0, z + r0 * math.sin(a)), (x + r0 * math.cos(b), y0, z + r0 * math.sin(b)), (x + r1 * math.cos(b), y1, z + r1 * math.sin(b)), (x + r1 * math.cos(a), y1, z + r1 * math.sin(a))][::-1] if not lab else [(x + r0 * math.cos(a), y0, z + r0 * math.sin(a)), (x + r0 * math.cos(b), y0, z + r0 * math.sin(b)), (x + r1 * math.cos(b), y1, z + r1 * math.sin(b)), (x + r1 * math.cos(a), y1, z + r1 * math.sin(a))], cc, rough, 0., lab)
    def ball(self, x, y, z, r, col, rough=.35, sy=1., sx=1.): self.turned2(x, y, z, r, col, rough, sy, sx)
    def turned2(self, x, y, z, r, col, rough, sy, sx, n=10, m=6):
        for j in range(m):
            for i in range(n):
                p = []
                for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): t, q = 2 * math.pi * a / n, math.pi * b / m; p.append((x + r * sx * math.sin(q) * math.cos(t), y - r * sy * math.cos(q), z + r * math.sin(q) * math.sin(t)))
                self.face(p, col, rough)

    def bottle(self, x, y, z, h, r, col=None):
        col = col or self.r.choice(BRIGHT); lab = self.words() if self.r.random() < .8 else None; cap = self.r.choice(BRIGHT)
        self.turned(x, z, [(y, r), (y + h * .15, r), (y + h * .6, r), (y + h * .78, r * .42), (y + h * .9, r * .4), (y + h * .9, r * .48), (y + h, r * .48), (y + h, 0)], col, .18, 12, {5: cap, 6: cap, 4: cap}, (1, lab) if lab else None)
    def can(self, x, y, z, h, r): self.turned(x, z, [(y, r), (y + h * .95, r), (y + h, r * .85), (y + h, 0)], self.r.choice(BRIGHT), .25, 12, {1: STEEL, 2: STEEL}, (0, self.words()))

    def shelves(self, ys, deep=.4, back=WHITE, tone=STEEL, x0=-1., x1=1.):
        self.face([(x0, 0, -deep), (x1, 0, -deep), (x1, 2, -deep), (x0, 2, -deep)], back, .6)
        for y in ys:
            self.box(x0, x1, y - .025, y, -deep, 0, tone, .4); n = int((x1 - x0) / .22)
            for k in range(n):
                if self.r.random() < .7: x = x0 + (k + .5) * (x1 - x0) / n; self.box(x - .045, x + .045, y - .034, y + .006, 0, .004, self.r.choice((lin('FFF36A'), WHITE, WHITE, lin('FF5A4A'))), .6)
        for x in (x0, x1 - .03): self.box(x, x + .03, 0, 2, -deep, .005, tone, .4)

    def rows(self, y, high, put, deep=.4, x0=-.95, x1=.95):
        """Goods in blocks of the same kind, as shops stack them, with a gap here and there."""
        x = x0
        while x < x1 - .05:
            seed = self.r.random(); wide, count = self.r.uniform(.05, .11), self.r.randint(2, 5); keep = self.r.getstate(); state = self.r.random()
            for k in range(count):
                if x + wide > x1: break
                if self.r.random() < .94:
                    now = self.r.getstate(); self.r.seed(seed); put(self, x + wide / 2, y, wide, high); self.r.setstate(now)
                x += wide * 1.04
            x += self.r.uniform(0, .03)

def carton(s, x, y, w, high): h = high * s.r.uniform(.5, .9); s.box(x - w * .48, x + w * .48, y, y + h, -.3, -.03, s.r.choice(BRIGHT), .45, s.words())
def flask(s, x, y, w, high): s.bottle(x, y, -.1, high * s.r.uniform(.62, .92), w * .46)
def tin(s, x, y, w, high):
    h = min(high * .45, w * 1.7); s.can(x, y, -.08, h, w * .46)
    if s.r.random() < .6: s.can(x, y + h, -.08, h, w * .46)
def bag(s, x, y, w, high):
    h = high * s.r.uniform(.6, .9); c = s.r.choice(BRIGHT); W = w * .95; L = s.words()
    s.face([(x - W * .48, y, -.03), (x + W * .48, y, -.03), (x + W * .55, y + h * .5, .0), (x - W * .55, y + h * .5, .0)], c, .22, 0, [L[0], L[1], (L[1][0], (L[1][1] + L[2][1]) / 2), (L[0][0], (L[1][1] + L[2][1]) / 2)])
    s.face([(x - W * .55, y + h * .5, .0), (x + W * .55, y + h * .5, .0), (x + W * .48, y + h, -.05), (x - W * .48, y + h, -.05)], c, .22, 0, [(L[0][0], (L[1][1] + L[2][1]) / 2), (L[1][0], (L[1][1] + L[2][1]) / 2), L[2], L[3]])
def book(s, x, y, w, high):
    for k in range(2): h = high * s.r.uniform(.62, .92); t = w * .48; s.box(x - w / 2 + k * t, x - w / 2 + k * t + t * .95, y, y + h, -.25, -.04 - s.r.random() * .02, s.r.choice(BRIGHT + [WOOD, DARK, CARD]), .6)

def drinks(s):
    s.shelves([.12, .52, .9, 1.26, 1.62], .45, lin('F4FAFF'), WHITE)
    for y, h in ((.12, .36), (.52, .34), (.9, .32), (1.26, .32), (1.62, .3)): s.rows(y, h, s.r.choice((flask, flask, tin)))
    for x in (-.98, -.02, .94): s.box(x, x + .05, 0, 2, .01, .05, lin('C0C6CA'), .3)
    s.box(-.98, .98, 1.9, 1.96, .0, .04, WHITE, .3, None, 6.)
def snacks(s):
    s.shelves([.1, .42, .74, 1.06, 1.38, 1.7], .4, lin('D8D4C8'))
    for y in (.1, .42, .74, 1.06, 1.38, 1.7): s.rows(y, .28, s.r.choice((bag, carton, bag, tin)))
def bottles(s):
    s.shelves([.08, .4, .7, 1., 1.28, 1.54, 1.8], .35, lin('EDF1EE'), WHITE)
    for y in (.08, .4, .7, 1., 1.28, 1.54, 1.8): s.rows(y, .24, s.r.choice((carton, flask, carton, tin)))
def boxes(s):
    s.face([(-1, 0, -.6), (1, 0, -.6), (1, 2, -.6), (-1, 2, -.6)], DARK)
    y = 0.
    while y < 2:
        h = s.r.uniform(.24, .4); x = -1.02
        while x < 1:
            w = s.r.uniform(.3, .62); c = tuple(v * s.r.uniform(.75, 1.15) for v in CARD); d = s.r.uniform(-.08, .04); s.box(x + .005, x + w - .008, y, y + h * s.r.uniform(.9, 1.), -.5, d, c, .85, None, 0., s.r.uniform(-.05, .05))
            s.box(x + w * .46, x + w * .54, y + .002, y + h * .9, d, d + .002, lin('C8A878'), .3)
            if s.r.random() < .8: a = min(w, h) * .24; cx = x + w * s.r.uniform(.25, .35); s.box(cx - a, cx + a, y + h * .3, y + h * .3 + a * 1.1, d, d + .006, WHITE, .6, s.words())
            x += w
        y += h
def clothes(s):
    s.face([(-1, 0, -.5), (1, 0, -.5), (1, 2, -.5), (-1, 2, -.5)], lin('CFC8BA'))
    for top in (1.92, .96):
        s.box(-1, 1, top - .03, top - .005, -.06, -.035, STEEL, .25); x = -1.
        while x < 1:
            c = s.r.choice(BRIGHT); g = sum(c) / 3; q = s.r.uniform(.3, .8); c = tuple((v * .45 + g * .55) * q for v in c); w, h = s.r.uniform(.07, .16), s.r.uniform(.55, .82); z = s.r.uniform(-.02, .1); n = 6
            for k in range(n):
                a, b = x + w * k / n, x + w * (k + 1) / n; za, zb = z + .03 * math.sin(k * 2.1 + x * 9), z + .03 * math.sin((k + 1) * 2.1 + x * 9); L = s.words(True) if s.r.random() < .05 else None
                s.face([(a, top - h, za), (b, top - h, zb), (b, top - .1, zb * .6), (a, top - .1, za * .6)], c, .9); s.face([(a, top - .1, za * .6), (b, top - .1, zb * .6), (x + w * (.18 + .64 * (k + 1) / n), top - .055, zb * .3 - .02), (x + w * (.18 + .64 * k / n), top - .055, za * .3 - .02)], c, .9)
            s.box(x + w / 2 - .003, x + w / 2 + .003, top - .06, top - .01, -.05, -.04, STEEL, .3); x += w * s.r.uniform(.6, .95)
def tools_(s):
    s.face([(-1, 0, -.12), (1, 0, -.12), (1, 2, -.12), (-1, 2, -.12)], lin('B8BCB4'), .7)
    for k in range(41): x = -1 + k * .05; s.box(x, x + .006, 0, 2, -.11, -.1, STEEL, .3); s.box(-1, 1, x + 1, x + 1.006, -.11, -.1, STEEL, .3)
    y = 1.98
    while y > .1:
        h = s.r.uniform(.14, .26); x = -.98
        while x < .95:
            seed = s.r.random(); w = s.r.uniform(.07, .14)
            for k in range(s.r.randint(2, 4)):
                if x + w > 1: x = 2; break
                keep = s.r.getstate(); s.r.seed(seed); c = s.r.choice(BRIGHT); s.box(x, x + w * .92, y - h, y - .015, -.08, -.03, c, .3, s.words()); a = s.r.choice((STEEL, DARK, lin('E8571F'))); s.box(x + w * .3, x + w * .6, y - h * .92, y - h * .4, -.03, -.005, a, .3); s.r.setstate(keep); x += w
        y -= h + .015
def herbs(s):
    s.shelves([.05, .48, .86, 1.24, 1.6], .4, lin('E8DCC0'), WOOD)
    for y, h in ((.05, .4), (.48, .34), (.86, .34), (1.24, .32), (1.6, .34)):
        x = -.95
        while x < .9:
            r = s.r.uniform(.07, .105); c = s.r.choice([lin(t) for t in ('A86A32', 'D8B070', '6E3A20', 'C9502A', '8A8A4A', 'E8D8B0', '5A2A1A', 'B8882C')]); hh = h * s.r.uniform(.7, .85)
            s.turned(x + r, -.12, [(y, r), (y + hh * .8, r), (y + hh * .9, r * .8), (y + hh * .9, r * .9), (y + hh, r * .9), (y + hh, 0)], c, .12, 14, {3: lin('C4142C'), 4: lin('C4142C')}, None); s.box(x + r * .45, x + r * 1.55, y + hh * .25, y + hh * .5, -.12 + r, -.12 + r + .004, WHITE, .6, s.words()); x += r * 2.12
def phones(s):
    s.shelves([.1, .42, .74, 1.06, 1.38, 1.7], .3, lin('20242C'), lin('C8D0D4'))
    for y in (.1, .42, .74, 1.06, 1.38, 1.7):
        x = -.94
        while x < .9:
            w = s.r.uniform(.07, .16); h = s.r.uniform(.15, .24); s.box(x, x + w, y, y + h, -.1, -.08, DARK, .2)
            if s.r.random() < .75: c = s.r.choice(BRIGHT[:8] + [BRIGHT[11]]); s.face([(x + .008, y + .012, -.079), (x + w - .008, y + .012, -.079), (x + w - .008, y + h - .012, -.079), (x + .008, y + h - .012, -.079)], c, .2, 1.6, s.words() if s.r.random() < .5 else None)
            x += w + s.r.uniform(.02, .06)
    for y in (.4, .72, 1.04, 1.36, 1.68, 1.98): s.box(-.96, .96, y - .02, y - .008, -.05, -.03, lin('CFE6FF'), .3, None, 9.)
def tiled(s, y0=0., y1=2., c=lin('E4E8E2'), k=.1, z=-.5):
    s.face([(-1, y0, z), (1, y0, z), (1, y1, z), (-1, y1, z)], lin('8A8A80'), .8); n = round(2 / k)
    for i in range(n):
        for j in range(int((y1 - y0) / k + .5)): t = s.r.uniform(.9, 1.05); s.box(-1 + i * k + .002, -1 + (i + 1) * k - .002, y0 + j * k + .002, y0 + (j + 1) * k - .002, z, z + .006, tuple(v * t for v in c), .12)
def kitchen(s):
    tiled(s); s.box(-1, 1, 1.62, 2, -.5, -.05, STEEL, .3); s.box(-1, 1, 1.58, 1.62, -.5, -.03, lin('70767A'), .25); s.box(-1, 1, 0, .82, -.5, -.02, lin('9AA0A2'), .28); s.box(-1, 1, .82, .86, -.5, .02, lin('C0C4C6'), .2)
    for x in (-.8, -.3, .25, .7): s.box(x - .16, x + .16, 1.66, 1.96, -.05, -.03, WHITE, .5, s.words(True), .8)
    s.box(-.98, .1, 1.5, 1.52, -.2, -.18, STEEL, .2)
    for k in range(7): x = -.9 + k * .15; c = lin(s.r.choice(('8A3A14', 'A8481A', '6E2A10', 'B85A20'))); s.ball(x, 1.22, -.18, .06, c, .15, 2.1); s.ball(x, 1.38, -.18, .028, c, .15, 1.8)
    for k in range(4): x = .25 + k * .2; s.turned(x, -.25, [(.86, .08), (.86 + s.r.uniform(.12, .26), .085), (1.1, 0)], STEEL, .2, 14)
    for k in range(9): s.bottle(-.9 + k * .09, .86, -.12, .2, .03)
def tiles_(s):
    tiled(s, c=lin('DCE2D8')); 
    for x, y, w, h in ((-.7, 1.1, .45, .65), (.05, 1.25, .36, .5), (.55, 1.1, .34, .46)): s.box(x, x + w, y, y + h, -.49, -.47, s.r.choice((lin('C4142C'), WHITE, lin('F2D040'))), .4, s.words(True))
    s.box(-1, 1, .0, .12, -.49, -.47, DARK, .5); s.box(.72, .9, .75, .95, -.49, -.4, WHITE, .3)
def fruit(s):
    s.face([(-1, 0, -.9), (1, 0, -.9), (1, 2, -.9), (-1, 2, -.9)], DARK); kinds = [('C4201C', .042), ('E88A1C', .045), ('7AA82C', .046), ('E8C41C', .04), ('8A2A4A', .026), ('D8641C', .038), ('4E8A2C', .07), ('E8A05A', .043)]
    for row in range(5):
        y, z = row * .4, -.12 * row; n = 4
        for i in range(n):
            x0 = -1 + i * 2 / n; x1 = x0 + 2 / n - .015; h, r = s.r.choice(kinds); s.box(x0, x1, y - .02, y + .1, z - .02, z, s.r.choice((WOOD, lin('2A6A9A'), lin('E4E4DC'), lin('3A8A4A'))), .6); c0 = lin(h); a = y + .08
            for j in range(int(.3 / (r * 1.5)) + 1):
                for q in range(int((x1 - x0 - .02) / (r * 2)) + 1): c = tuple(min(1, v * s.r.uniform(.7, 1.25)) for v in c0); s.ball(min(x1 - r, x0 + r + q * r * 2.02 + (j % 2) * r), a + j * r * 1.5, z - .06 - j * .02 + s.r.uniform(0, .015), r, c, .28)
            if s.r.random() < .8: s.box(x0 + .14, x0 + .36, y + .1, y + .22, z + .06, z + .065, s.r.choice((lin('FFF36A'), WHITE, lin('FF8A5A'))), .7, s.words())
def fish(s):
    s.face([(-1, 0, -.9), (1, 0, -.9), (1, 2, -.9), (-1, 2, -.9)], lin('C8D8DC'))
    for row in range(5):
        y, z = row * .4, -.1 * row; s.box(-1, 1, y - .02, y + .06, z - .02, z + .01, STEEL, .25)
        for k in range(330): s.ball(s.r.uniform(-1, 1), y + s.r.uniform(.05, .38), z - .05 - s.r.random() * .03, s.r.uniform(.012, .024), lin('E8F2F6'), .1)
        x = -.95; c0 = lin(s.r.choice(('A8B4BC', 'C86A4A', '6E7E8A', 'D8A890', 'B84A3A')))
        while x < .9: c = tuple(v * s.r.uniform(.7, 1.2) for v in c0); r = s.r.uniform(.035, .055); s.ball(x + r, y + .2, z + .0, r, c, .12, 3.); s.ball(x + r, y + .2 + r * 3.1, z, r * .8, c, .2, .5); x += r * 2.3
        s.box(-.2, .1, y + .28, y + .38, z + .07, z + .075, lin('FFF36A'), .7, s.words())
def ceiling(s):
    s.face([(-1, 0, -.1), (1, 0, -.1), (1, 2, -.1), (-1, 2, -.1)], lin('A8AAA6'), .9)
    for k in range(5): s.box(-1, 1, k * .5 - .01, k * .5 + .01, -.1, -.08, lin('D0D2CE'), .5); s.box(-1 + k * .5 - .01, -1 + k * .5 + .01, 0, 2, -.1, -.08, lin('D0D2CE'), .5)
    for x in (-.5, .5): s.box(x - .1, x + .1, .1, 1.9, -.08, -.03, WHITE, .4); s.box(x - .06, x - .02, .14, 1.86, -.03, 0, WHITE, .3, None, 14.); s.box(x + .02, x + .06, .14, 1.86, -.03, 0, WHITE, .3, None, 14.)
    s.box(-.14, .14, .7, 1.1, -.1, .1, WHITE, .4); s.box(-.03, .03, 0, 2, -.08, -.02, DARK, .5)
def floor(s):
    s.face([(-1, 0, -.1), (1, 0, -.1), (1, 2, -.1), (-1, 2, -.1)], lin('4A4842'), .9)
    for i in range(7):
        for j in range(7): t = s.r.uniform(.7, 1.05); c = lin('B8AE9A') if (i + j) % 2 else lin('8A8478'); k = 2 / 7; s.box(-1 + i * k + .004, -1 + (i + 1) * k - .004, j * k + .004, (j + 1) * k - .004, -.1, -.09, tuple(v * t for v in c), .3)
def books(s):
    s.shelves([.05, .37, .69, 1.01, 1.33, 1.65], .3, WOOD, WOOD)
    for y in (.05, .37, .69, 1.01, 1.33, 1.65): s.rows(y, .3, book)
def counter(s):
    s.box(-1, 1, 0, 2, -.3, -.02, lin('A8763C'), .5)
    for k in range(4): x = -1 + k * .5; s.box(x + .03, x + .47, .12, 1.62, -.02, .0, s.r.choice((lin('8E5E2E'), lin('B8B4A8'))), .4); s.box(x + .08, x + .42, .3, 1.45, .0, .004, s.r.choice((lin('C8342C'), lin('E8E4D8'), lin('2A6A9A'))), .5, s.words(True))
    s.box(-1, 1, 1.72, 1.98, -.02, .02, STEEL, .2)
MAKE = dict(drinks=drinks, snacks=snacks, bottles=bottles, boxes=boxes, clothes=clothes, tools=tools_, herbs=herbs, phones=phones, kitchen=kitchen, tiles=tiles_, fruit=fruit, fish=fish, ceiling=ceiling, floor=floor, books=books, counter=counter)

# ---- the studio
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = SIDE; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; sc.cycles.device = 'GPU'
except Exception as e: print('no GPU:', e)
labels = bpy.data.images.new('labels', 4096, 4096); whole = np.zeros((4096, 4096, 4), np.float32); whole[..., 3] = 1
for k in range(4):
    im = bpy.data.images.load(os.path.join(SIGNS, 'signs-%d.webp' % (k + 1))); d = np.empty(2048 * 2048 * 4, np.float32); im.pixels.foreach_get(d); y = 4096 - (k // 2 + 1) * 2048; whole[y:y + 2048, k % 2 * 2048:k % 2 * 2048 + 2048] = d.reshape(2048, 2048, 4)
labels.pixels.foreach_set(whole.ravel()); labels.pack()
mat = bpy.data.materials.new('goods'); mat.use_nodes = True; N, L = mat.node_tree.nodes, mat.node_tree.links; b = N['Principled BSDF']
col, more, im = N.new('ShaderNodeVertexColor'), N.new('ShaderNodeVertexColor'), N.new('ShaderNodeTexImage'); col.layer_name, more.layer_name, im.image = 'col', 'more', labels
sep, mixer = N.new('ShaderNodeSeparateColor'), N.new('ShaderNodeMix'); mixer.data_type = 'RGBA'; L.new(more.outputs['Color'], sep.inputs[0]); L.new(sep.outputs[2], mixer.inputs['Factor']); L.new(col.outputs['Color'], mixer.inputs[6]); L.new(im.outputs['Color'], mixer.inputs[7])
L.new(mixer.outputs[2], b.inputs['Base Color']); L.new(sep.outputs[0], b.inputs['Roughness']); L.new(mixer.outputs[2], b.inputs['Emission Color'])
up = N.new('ShaderNodeMath'); up.operation = 'MULTIPLY'; up.inputs[1].default_value = 16; L.new(sep.outputs[1], up.inputs[0]); L.new(up.outputs[0], b.inputs['Emission Strength'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2; cam.location = (0, -6, 1); cam.rotation_euler = (math.pi / 2, 0, 0); sc.collection.objects.link(cam); sc.camera = cam
for x, z, y, power, size in ((-.7, 2.8, -1.3, 60, 1.6), (.8, 2.7, -1.5, 55, 1.4), (0, .8, -3.5, 26, 3.)):
    l = bpy.data.lights.new('l', 'AREA'); l.energy, l.size = power, size; o = bpy.data.objects.new('l', l); o.location = (x, y, z); o.rotation_euler = (math.atan2(-y, z - .9), 0, 0); sc.collection.objects.link(o)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35; sc.world = w

sheet = np.zeros((2048, 2048, 3), np.float32); tmp = tempfile.mkdtemp(prefix='rooms-')
if os.path.exists(OUT):
    im = bpy.data.images.load(OUT); d = np.empty(2048 * 2048 * 4, np.float32); im.pixels.foreach_get(d); sheet = d.reshape(2048, 2048, 4)[::-1, :, :3].copy()
for i, name in enumerate(NAMES):
    if ONLY and name not in ONLY: continue
    s = Set(i * 7 + 3); MAKE[name](s); me = bpy.data.meshes.new(name); V = np.array(s.v); me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], s.f)
    n = [len(f) for f in s.f]; c = np.repeat(np.array(s.c), n, 0); uv = me.uv_layers.new(name='uv'); uv.data.foreach_set('uv', np.array([q for u in s.u for q in u], np.float32).ravel())
    A, B = me.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER'), me.color_attributes.new('more', 'FLOAT_COLOR', 'CORNER'); one = np.ones((len(c), 1)); A.data.foreach_set('color', np.concatenate([c[:, :3], one], 1).astype(np.float32).ravel()); B.data.foreach_set('color', np.concatenate([c[:, 3:4], c[:, 4:5] / 16, c[:, 5:6], one], 1).astype(np.float32).ravel())
    me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); sc.render.filepath = os.path.join(tmp, name + '.png'); bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
    im = bpy.data.images.load(sc.render.filepath); d = np.empty(SIDE * SIDE * 4, np.float32); im.pixels.foreach_get(d); y, x = i // 4 * SIDE, i % 4 * SIDE; sheet[y:y + SIDE, x:x + SIDE] = d.reshape(SIDE, SIDE, 4)[::-1, :, :3]; print('room', name, len(s.f), 'faces')
out = bpy.data.images.new('out', 2048, 2048); full = np.ones((2048, 2048, 4), np.float32); full[..., :3] = sheet[::-1]; out.pixels.foreach_set(full.ravel()); out.filepath_raw = OUT; out.file_format = 'PNG'; out.save()
