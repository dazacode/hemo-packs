"""Makes everything that drives, floats and runs on rails, all of our own design. How: shell.py.

    PY=$(ls /Applications/Blender.app/Contents/Resources/*/python/bin/python3* | head -1); $PY -B tools/world/cars.py packs/city/cars [names]

Prints the table for vehicles() in visual/parts/traffic.blood: size, wheels, lamps. The picture comes from cars-paint.mjs, its map from cars-cells.json."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from shell import *

CELL = {k: (v[0] / 2048, v[1] / 2048, v[2] / 2048, v[3] / 2048) for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cars-cells.json'))).items()}
BLACK, DARK, GREY, STEEL = lin('0b0c0e'), lin('17181b'), lin('3a3c40'), lin('9a9da2')
WHITE3 = (1, 1, 1)

def ring(under, sides, tops):
    """A station: (half width, height) under it, points up its side, and (half width, height at the edge, height in the middle) on top. A third number leans a point forward."""
    w, z = under[:2]; e, a, b = tops[:3]; d = lambda q, i: q[i] if len(q) > i else 0
    return [(0, z, d(under, 2)), (w * .4, z, d(under, 2)), (w * .8, z, d(under, 2)), (w, z + .012, d(under, 2))] + list(sides) + [(e, a, d(tops, 3)), (e * .72, a + (b - a) * .62, d(tops, 3)), (e * .36, a + (b - a) * .92, d(tops, 3)), (0, b, d(tops, 3))]

def planar(m, cell, r):
    for i, p in enumerate(m.p): m.t[i] = patch(cell, np.stack([p[:, 0] / r * .5 + .5, .5 - p[:, 2] / r * .5], 1))
    return m

def tyre(r, wide, rim, n=24):
    """Its outer side at y = 0, the axle along y."""
    s = r - rim; return lathe([(rim, -wide * .94), (rim + s * .4, -wide), (r - s * .14, -wide * .95), (r, -wide * .74), (r, -wide * .26), (r - s * .14, -wide * .05), (rim + s * .4, 0), (rim, -wide * .06)], n, kind=RUBBER, color=WHITE3, cell=CELL['tyre'], smooth=80)

def wheel(r=.28, wide=.165, look='cover', n=24, color=None):
    m = Mesh(); rim = r * (.62 if look != 'low' else .74); m.join(tyre(r, wide, rim, n)); met = STEEL if color is None else color
    if look in ('cover', 'steel', 'truck'):
        d = {'cover': .018, 'steel': .045, 'truck': .075}[look]
        m.join(lathe([(rim + .004, -.012), (rim * .96, -.004), (rim * .9, -.012), (rim * .86, -d)], n, kind=CHROME, color=met))
        m.join(planar(lathe([(rim * .86, -d), (rim * .3, -d * .35), (rim * .27, .004), (0, .008)], n, kind=METAL, color=met, smooth=30), CELL['cover'], rim * .9))
        if look == 'truck':
            for k in range(6): a = k * math.pi / 3; m.join(lathe([(.014, .004), (.014, .018), (0, .02)], 6, at=(math.cos(a) * rim * .4, -d * .5, math.sin(a) * rim * .4), kind=CHROME, color=met))
    else:
        m.join(lathe([(rim + .004, -.012), (rim * .97, -.002), (rim * .92, -.014), (rim * .9, -wide * .5)], n, kind=CHROME, color=met))
        m.join(lathe([(rim * .9, -wide * .55), (0, -wide * .55)], n, kind=METAL, color=(.012, .012, .014)))
        m.join(lathe([(rim * .72, -wide * .5), (rim * .72, -wide * .42), (rim * .3, -wide * .42)], n, kind=METAL, color=(.2, .19, .18)))
        k = {'low': 10, 'star': 5}[look]
        for i in range(k):
            a = 360 * i / k; lean = 14 if look == 'low' else 0
            m.join(box((rim * .74, .03, rim * (.09 if look == 'low' else .2)), (rim * .54, -.026, 0), .008, CHROME, met, taper=(1, 1)), turn=turn(0, a, 0) @ turn(lean, 0, 0))
        m.join(lathe([(rim * .24, -.03), (rim * .24, -.012), (rim * .17, .0), (0, .002)], 14, kind=CHROME, color=met))
    return m

def wheels(m, spots, look, wide=.165, n=24, color=None, both_=True, first=1):
    """spots: (x, half track to the outer side, radius). Numbers 1 and 2 are the front wheels, left and right, then those behind."""
    k = first
    for x, y, r in spots:
        one = wheel(r, wide, look, n, color); m.join(one, (x, y, r), wheel=k)
        if both_: m.join(one, (x, -y, r), turn=turn(0, 0, 180), wheel=k + 1)
        k += 2
    return m

def well(x, r, y, deep=.34, n=14, low=.01):
    """The tunnel a wheel stands in, seen from inside."""
    a0 = math.degrees(math.asin(min(1, low / r))) if low else 0; t = lathe([(r, y), (r, y - deep), (0, y - deep)], n, kind=RUBBER, color=(.006, .006, .007), start=-a0, sweep=180 + 2 * a0); t.f = [f[:, ::-1] for f in t.f]; t.n = [-q for q in t.n]; return Mesh().join(t, (x, 0, 0))
def arch(x, z, r, y, low=-1.0): return both(side(lambda u, v: np.where(v > z, np.hypot(u - x, v - z), np.abs(u - x)) - r, y), lambda p: low - p[:, 2])

def seat(at, wide=.46, color=lin('26272c'), tall=.62):
    m = Mesh(); m.join(lump([(-.24, ring8(wide / 2 - .02, -.07, .06, .05)), (-.1, ring8(wide / 2, -.08, .05, .05)), (.2, ring8(wide / 2, -.08, .075, .05)), (.26, ring8(wide / 2 - .02, -.06, .05, .05))], 0, CLOTH, color))
    m.join(lump([(-.06, ring8(wide / 2 - .03, 0, tall, .08)), (-.04, ring8(wide / 2, .0, tall, .08)), (.04, ring8(wide / 2, 0, tall - .02, .08)), (.06, ring8(wide / 2 - .03, .03, tall - .05, .08))], 0, CLOTH, color), (-.22, 0, .02), turn(0, -14, 0))
    m.join(lump([(-.04, ring8(.11, 0, .15, .04)), (.04, ring8(.11, 0, .15, .04))], 0, CLOTH, color), (-.4, 0, tall + .03), turn(0, -10, 0)); return Mesh().join(m, at)

def person(at, color=lin('2b3038'), hair=lin('17120f'), reach=(.42, .30), lean=8, helmet=None, legs='sit', spread=.13, shin=0, drop=0):
    """Somebody who sits: hips at 'at', hands on the wheel or the bar at 'reach' (forward, up from the hips)."""
    m = Mesh(); tilt = turn(0, lean, 0); skin_ = lin('a8755a')
    m.join(lump([(-.1, ring8(.15, 0, .5, .09)), (-.08, ring8(.18, -.04, .54, .1, 1.05)), (.06, ring8(.18, -.04, .53, .1, 1.05)), (.11, ring8(.14, .02, .46, .09))], 0, CLOTH, color), (0, 0, .03), tilt)
    head = tilt @ np.array([.01, 0, .72]); m.join(tube([tilt @ np.array([0, 0, .5]), head], .05, 6, SKIN, skin_))
    m.join(ball((.19, .155, .23), head + [.01, 0, 0], 10, 7, SKIN, skin_))
    if helmet is None: m.join(ball((.215, .18, .2), head + [-.02, 0, .035], 10, 6, CLOTH, hair, low=-35))
    else: m.join(ball((.27, .24, .27), head + [-.01, 0, .02], 12, 8, SECOND, helmet)); m.join(ball((.2, .2, .11), head + [.052, 0, .02], 10, 6, TRIM, (.006, .007, .009)))
    for s in (1, -1):
        sh = tilt @ np.array([.0, .19 * s, .47]); ha = np.array([reach[0], .17 * s, reach[1]]); el = (sh + ha) / 2 + np.array([-.04, .07 * s, -.1]); m.join(tube([sh, (sh + el) / 2 + [0, .01 * s, 0], el, ha], [.058, .055, .045, .034], 6, CLOTH, color)); m.join(ball((.09, .07, .08), ha, 6, 5, SKIN, skin_))
        hip = np.array([.02, .09 * s, .02]); kn = np.array([.42, spread * s, .1 - (.02 if legs == 'sit' else 0)]); ft = np.array([.5 + shin, spread * s, -.32 - drop]); m.join(tube([hip, kn], [.085, .062], 7, CLOTH, lin('1c1e24'))); m.join(tube([kn, ft], [.062, .045], 6, CLOTH, lin('1c1e24'))); m.join(box((.25, .09, .08), ft + [.06, 0, -.03], .025, TRIM, (.012, .011, .01)))
    return Mesh().join(m, at, wheel=7)

def helm(at, r=.18, lean=62): return Mesh().join(tube([(math.cos(a) * r, math.sin(a) * r, 0) for a in np.linspace(0, 2 * math.pi, 16, False)], .013, 5, closed=True).join(box((.3, .05, .02), (0, 0, -.01), .008)).join(box((.05, .1, .03), (0, 0, -.01), .01)), at, turn(0, -lean, 0))
def dash(x, w, z, deep=.3, tall=.2):
    m = lump([(x - deep, ring8(w - .02, z - tall, z - .02, .04)), (x - deep + .03, ring8(w, z - tall, z + .0, .04)), (x - .1, ring8(w, z - tall, z + .015, .04)), (x, ring8(w - .02, z - tall, z, .03))], 0, INSIDE, lin('1a1b1f'))
    m.join(plate([(x - deep - .004, w * .62, z - .13), (x - deep - .004, w * .12, z - .13), (x - deep + .012, w * .12, z - .025), (x - deep + .012, w * .62, z - .025)], CELL['gauges'], SIGN)); return m
def mirror(at, size=(.05, .17, .11), color=WHITE3, kind=PAINT, arm=.1):
    x, y, z = at; m = lump([(-size[0] / 2, ring8(size[1] / 2 * .92, -size[2] / 2, size[2] / 2, .03)), (size[0] * .2, ring8(size[1] / 2, -size[2] / 2, size[2] / 2, .03)), (size[0] * .6, ring8(size[1] / 2 * .6, -size[2] * .3, size[2] * .3, .02))], 0, kind, color); o = Mesh().join(m, (x, y + arm, z)); o.join(tube([(x + .02, y - .02, z - size[2] * .5), (x + .02, y + arm, z - size[2] * .3)], .012, 5)); return o
def numbers(x, z, which, forward=True, tilt=0): s = 1 if forward else -1; return Mesh().join(box((.02, .36, .1), (0, 0, 0), .005, TRIM, DARK).join(plate([(.0115 * s, -.17 * s, -.043), (.0115 * s, .17 * s, -.043), (.0115 * s, .17 * s, .043), (.0115 * s, -.17 * s, .043)], CELL['plate%d' % which])), (x, 0, z), turn(0, tilt, 0))
def bumper(x, w, z, tall=.11, kind=CHROME, color=STEEL, forward=1, wrap=.16, bend=.05):
    path = [(x - wrap * forward, w, z), (x - .03 * forward, w - .02, z), (x + .0 * forward, w - .1, z), (x + bend * .7 * forward, w * .4, z), (x + bend * forward, 0, z)]; path += [(a, -b, c) for a, b, c in path[-2::-1]]
    t = tube(path, 1.0, 8, kind, color); q = np.array(path)
    for i in range(len(path)):
        for k in range(8):
            for base in (i * 8 + k,): d = t.p[0][base] - q[i]; h = .45 if i in (0, len(path) - 1) else 1; t.p[0][base] = q[i] + np.array([d[0] * .028 * h, d[1] * .028 * h - (.012 * np.sign(q[i][1]) if h < 1 else 0), d[2] * tall / 2 * h])
    if t.p[0].shape[0] > len(path) * 8:
        c = len(path) * 8; t.p[0][c:c + 8] = t.p[0][0:8]; t.p[0][c + 8:c + 16] = t.p[0][c - 8:c]
    return t

PANE = dict(kind=GLASS, gap=0, round=0, lift=-.006)
RUB = dict(kind=RUBBER, color=(.012, .012, .013), gap=0, round=0, lift=.002)

# ---- the vehicles. Each answers its mesh and what traffic has to know.

def koma():
    """A small old hatchback, round at its corners."""
    r, ax, y = .275, 1.04, .715
    def st(x, w, hood=None, zb=.24, lean=0, top=1.375, shrink=0.0):
        s = [(w - .035, .33), (w, .47), (w + .004, .66), (w - .012, .80)]
        if hood: return (x, ring((w - .11, zb), s + [(w - .035, hood - .035)], (w - .085, hood, hood + .035)))
        return (x, ring((w - .11, zb), s + [(w - .035, .875)], (w - .145, top - .055, top + .02)))
    lean = lambda k, x, w: (x, ring((w - .12, .27), [(w - .05, .35), (w - .015, .47), (w - .012, .66), (w - .025, .80), (w - .055, .875, .025)], (w - .16, 1.30, 1.355, k)))
    rings = [lean(.17, -1.64, .70), lean(.15, -1.58, .725), st(-1.30, .735), st(-.75, .74), st(-.1, .74), st(.22, .74), st(.70, .735, .865), st(.80, .733, .85), st(1.25, .725, .81), (1.52, ring((.60, .26), [(.67, .33), (.70, .47), (.70, .62), (.685, .70), (.65, .735)], (.6, .765, .79))), (1.61, ring((.56, .29), [(.62, .35), (.65, .47), (.65, .60), (.635, .67), (.605, .705)], (.56, .725, .745)))]
    P, Q = cage(rings, bulge=(-.03, .05)); p, n, f = skin(P, Q, 2)
    
    a, b_ = poly([(.57, .925), (.225, 1.268), (-.27, 1.268), (-.27, .925)], .045), poly([(-.36, .925), (-.36, 1.268), (-1.13, 1.262), (-1.26, .93)], .05); fs, rs = poly([(-1, .945), (.575, .945), (.50, 1.275), (-1, 1.275)], .06), poly([(-1, .96), (.535, .96), (.485, 1.255), (-1, 1.255)], .07)
    areas = [Area('hood', top(poly([(.83, -1), (.83, .585), (1.50, .535), (1.50, -1)], .05), .66)), Area('door', side(poly([(.64, .36), (.64, .90), (.262, 1.305), (-.315, 1.305), (-.315, .36)], .05), .4)), Area('hatch', back(poly([(-1, .46), (.52, .46), (.555, .9), (.515, 1.305), (-1, 1.305)], .06), -1.2)),
             Area('low', both(lambda q: q[:, 2] - .335), TRIM, lin('1b1c1f'), gap=0, round=0, lift=.004),
             Area('rub a', side(grown(a, .016), .4), **RUB), Area('a', side(a, .4), **PANE), Area('rub b', side(grown(b_, .016), .4), **RUB), Area('b', side(b_, .4), **PANE),
             Area('rub f', front(grown(fs, .02), .25), **RUB), Area('f', front(fs, .25), **PANE), Area('rub r', back(grown(rs, .02), -1.2), **RUB), Area('r', back(rs, -1.2), **PANE),
             Area('grille', front(slab(-1, .50, .345, .655, .05), 1.4), CHROME, lift=-.012, deep=.01, uv=(CELL['slats'], 1, 2, -.36, .36, .5, .66)),
             Area('bezel', front(disc(.485, .578, .118), 1.3), CHROME, STEEL, lift=.012, gap=.0, deep=.006, round=.005), Area('lamp', front(disc(.485, .578, .098), 1.3), HEAD, lift=.0, gap=0, deep=.004, uv=(CELL['lampround'], 1, 2, .385, .585, .478, .678)),
             Area('wink', front(slab(.37, .405, .56, .445, .015), 1.3), LEFT, lin('ff9a2e'), lift=.004, uv=(CELL['dot'], 1, 2, .3, .63, .38, .47)),
             Area('tail', back(slab(.575, .54, .665, .80, .03), -1.4), TAIL, lift=.004, uv=(CELL['tailtall'], 1, 2, .56, .68, .53, .81)),
             Area('lip f', arch(ax, r, r + .075, .5), lift=.014, gap=0, round=.006), Area('lip r', arch(-ax, r, r + .075, .5), lift=.014, gap=0, round=.006),
             Area('well f', arch(ax, r, r + .045, .36), drop=True), Area('well r', arch(-ax, r, r + .045, .36), drop=True)]
    half = panels(p, n, f, areas, Area('body', None))
    half.join(well(ax, r + .05, .725, .37), (0, 0, r)); half.join(well(-ax, r + .05, .725, .37), (0, 0, r))
    half.join(mirror((.52, .70, .93), arm=.075)); half.join(box((.15, .022, .028), (-.2, .752, .79), .008, CHROME, STEEL)); 
    m = Mesh(); m.join(half); m.mirror()
    m.join(bumper(1.625, .66, .40, .095)); m.join(bumper(-1.625, .69, .43, .095, forward=-1, bend=.03)); m.join(numbers(1.695, .40, 0)); m.join(numbers(-1.645, .60, 0, False))
    wheels(m, [(ax, y, r), (-ax, y, r)], 'cover', .155)
    m.join(dash(.66, .60, .895)); m.join(helm((.36, .33, .80))); m.join(seat((-.12, .33, .42))); m.join(seat((-.12, -.33, .42))); m.join(seat((-.92, 0, .44), 1.1, tall=.5)); m.join(person((-.16, .33, .50), reach=(.5, .30)))
    for s in (.02, -.42): m.join(tube([(.735, s + .02, .885), (.60, s + .36, .985)], .007, 4)); m.join(tube([(.735, s + .02, .885), (.70, s + .02, .90)], .014, 4))
    m.join(tube([(-1.5, -.45, .25), (-1.70, -.45, .25)], .026, 8, CHROME, GREY)); m.join(tube([(-1.32, .3, 1.36), (-1.5, .3, 1.75)], .004, 4))
    return m, dict(size=(3.36, 1.48, 1.40), axles=(ax, -ax), track=y, r=r, head=[(1.62, .485, .578)], tail=[(-1.64, .62, .67)])

SEATS = lin('26272c')
def cabin(m, front_, rear=None, z=.42, y=.36, wide=.48, driver=True, coat=lin('2b3038'), wheel_at=(.48, .38)):
    """Seats, somebody at the wheel, the wheel itself."""
    for s in (y, -y): m.join(seat((front_, s, z), wide))
    if rear is not None: m.join(seat((rear, 0, z + .02), y * 2 + wide, tall=.52))
    if driver: m.join(person((front_ - .04, y, z + .08), coat, reach=(.5, .30)))
    m.join(helm((front_ + wheel_at[0], y, z + wheel_at[1])))
def handle(m, x, y, z, color=STEEL, kind=CHROME): m.join(box((.17, .024, .03), (x, y, z), .008, kind, color))
def wipers(m, x, z, w, up=(-.13, .1), spots=(.02, -.5)):
    """Two wipers that rest at the foot of a windscreen; up is how far its glass leans over their length."""
    for s in spots:
        a = np.array([x, w * s + .03, z]); b = a + np.array([up[0], .42, up[1]]); m.join(tube([a, b], .008, 4)); m.join(tube([a - [0, .0, .01], a + [-.03, 0, .015]], .015, 5))
def lips(ax, bx, r, w, wide=.075): return [Area('lip f', arch(ax, r, r + wide, w), lift=.014, gap=0, round=.006), Area('lip r', arch(bx, r, r + wide, w), lift=.014, gap=0, round=.006), Area('well f', arch(ax, r, r + .045, w - .14), drop=True), Area('well r', arch(bx, r, r + .045, w - .14), drop=True)]
def wells(half, ax, bx, r, w, deep=.37):
    for x in (ax, bx): half.join(well(x, r + .05, w, deep), (0, 0, r))
def glass(name, view, f, *a, rim=.018): return [Area('rub ' + name, view(grown(f, rim), *a), **RUB), Area(name, view(f, *a), **PANE)]

def taxi():
    """A saloon with four doors, a light on its roof and a checkered line."""
    r, ax, bx, y = .305, 1.32, -1.28, .80
    def st(x, w, hood=None, zb=.26, top=1.40):
        s = [(w - .035, .35), (w, .50), (w + .004, .69), (w - .012, .84)]
        if hood: return (x, ring((w - .12, zb), s + [(w - .04, hood - .035)], (w - .10, hood, hood + .03)))
        return (x, ring((w - .12, zb), s + [(w - .035, .92)], (w - .17, top - .055, top + .02)))
    rings = [(-2.12, ring((.60, .36), [(.70, .43), (.745, .55), (.75, .70), (.73, .82), (.69, .875)], (.60, .905, .92))), (-2.03, ring((.66, .29), [(.76, .37), (.80, .52), (.805, .70), (.79, .84), (.755, .905)], (.69, .94, .955))),
             st(-1.72, .83, .95), st(-1.42, .84, .955), st(-.86, .845), st(-.2, .845), st(.26, .845), st(.86, .84, .945), st(1.0, .838, .93), st(1.58, .825, .885),
             (1.96, ring((.68, .28), [(.76, .36), (.80, .50), (.80, .66), (.785, .77), (.75, .81)], (.69, .838, .86))), (2.09, ring((.62, .33), [(.71, .41), (.75, .52), (.75, .65), (.735, .73), (.70, .76)], (.62, .785, .80)))]
    P, Q = cage(rings, bulge=(-.03, .05)); p, n, f = skin(P, Q, 2)
    a, b = poly([(.70, .975), (.325, 1.315), (-.14, 1.315), (-.14, .975)], .045), poly([(-.23, .975), (-.23, 1.315), (-.70, 1.31), (-1.03, .985)], .045)
    fs, rs = poly([(-1, .985), (.67, .985), (.555, 1.325), (-1, 1.325)], .06), poly([(-1, .995), (.655, .995), (.56, 1.325), (-1, 1.325)], .06)
    areas = [Area('hood', top(poly([(.99, -1), (.99, .70), (1.97, .63), (1.97, -1)], .05), .74)), Area('trunk', both(lambda q: .62 - q[:, 2], either(top(poly([(-1.44, -1), (-1.44, .68), (-3, .64), (-3, -1)], .05), .80), back(poly([(-1, .62), (.60, .62), (.64, 1.2), (-1, 1.2)], .04), -1.9)))),
             Area('door f', side(poly([(.76, .42), (.76, .95), (.35, 1.35), (-.17, 1.35), (-.17, .42)], .05), .4)), Area('door r', side(poly([(-.20, .42), (-.20, 1.35), (-.73, 1.35), (-1.08, .97), (-1.06, .84), (-.88, .66), (-.83, .42)], .05), .4)),
             Area('low', both(lambda q: q[:, 2] - .355), TRIM, lin('1b1c1f'), gap=0, round=0, lift=.004),
             Area('check f', side(slab(-.15, .745, .71, .835, .0), .4), PICTURE, gap=0, round=0, lift=.002, uv=(CELL['checker'], 0, 2, -.15, .71, .745, .835)), Area('check r', side(slab(-1.03, .745, -.225, .835, .0), .4), PICTURE, gap=0, round=0, lift=.002, uv=(CELL['checker'], 0, 2, -1.03, -.225, .745, .835)),
             *glass('a', side, a, .4), *glass('b', side, b, .4), *glass('f', front, fs, .3), *glass('r', back, rs, -.75),
             Area('grille', front(slab(-1, .545, .50, .715, .02), 1.8), CHROME, lift=-.012, deep=.012, uv=(CELL['mesh'], 1, 2, -.27, .27, .5, .76)), Area('bar', front(slab(-1, .62, .50, .642), 1.8), CHROME, STEEL, gap=0, round=.004, lift=.004),
             Area('lamp', front(slab(.52, .545, .70, .715, .02), 1.8), HEAD, lift=.002, uv=(CELL['lamprect'], 1, 2, .51, .71, .54, .72)), Area('wink', both(front(slab(.715, .55, .9, .71, .015), 1.7)), LEFT, lin('ff9a2e'), lift=.002, uv=(CELL['reflector'], 1, 2, .71, .80, .55, .71)),
             Area('tail', back(slab(.44, .64, .725, .80, .02), -1.9), TAIL, lift=.003, uv=(CELL['tailbar'], 1, 2, .43, .73, .64, .80)), Area('wink r', back(slab(.735, .65, .9, .79, .015), -1.8), LEFT, lin('ff9a2e'), lift=.002, uv=(CELL['reflector'], 1, 2, .73, .82, .65, .79)),
             *lips(ax, bx, r, .5)]
    half = panels(p, n, f, areas, Area('body', None)); wells(half, ax, bx, r, .81)
    half.join(mirror((.62, .80, .985), arm=.075)); handle(half, -.08, .858, .865); handle(half, -.66, .858, .865)
    m = Mesh(); m.join(half); m.mirror()
    m.join(bumper(2.12, .76, .43, .13, TRIM, DARK)); m.join(bumper(-2.12, .76, .46, .13, TRIM, DARK, forward=-1, bend=.03)); m.join(numbers(2.18, .43, 1)); m.join(numbers(-2.14, .72, 1, False))
    wheels(m, [(ax, y, r), (bx, y, r)], 'steel', .175)
    m.join(dash(.80, .68, .94)); cabin(m, -.06, -.86, .43, .37, .50); wipers(m, .80, .955, .72, (-.20, .16))
    sign = {(0, 1): CELL['roofsign'], (0, -1): CELL['roofsign']}; m.join(box((.19, .72, .19), (-.02, 0, 1.535), .02, SIGN, WHITE3, taper=(.7, .94), uv=sign)); m.join(box((.24, .8, .035), (-.02, 0, 1.432), .012, TRIM, DARK))
    m.join(tube([(-1.95, -.5, .28), (-2.16, -.5, .28)], .028, 8, CHROME, GREY)); m.join(tube([(-1.2, .45, 1.2), (-1.5, .45, 1.75)], .004, 4))
    return m, dict(size=(4.30, 1.69, 1.64), axles=(ax, bx), track=y, r=r, head=[(2.09, .61, .63)], tail=[(-2.11, .58, .72)])

def mono():
    """Wide and low, one blade of light in front and one behind."""
    r, ax, bx, y = .335, 1.30, -1.28, .915
    def st(x, w, hood=None, zb=.17, top=1.05, rw=.60):
        s = [(w - .05, .25), (w, .38), (w + .004, .54), (w - .02, .67)]
        if hood: return (x, ring((w - .14, zb), s + [(w - .08, hood - .045)], (w - .19, hood, hood + .012)))
        return (x, ring((w - .14, zb), s + [(w - .10, .775)], (rw, top - .05, top + .015)))
    rings = [(-2.10, ring((.62, .36), [(.76, .43), (.84, .54), (.845, .66), (.82, .76), (.77, .80)], (.66, .83, .84))), (-1.98, ring((.70, .26), [(.85, .36), (.92, .50), (.925, .66), (.90, .79), (.85, .845)], (.74, .885, .895))),
             st(-1.45, .95, .93), st(-.80, .945, top=1.05, rw=.56), st(-.18, .935, top=1.095, rw=.61), st(.62, .93, .775), (1.25, ring((.795, .17), [(.885, .25), (.935, .38), (.939, .54), (.93, .69), (.865, .785)], (.72, .80, .725))), (1.78, ring((.72, .16), [(.86, .23), (.92, .34), (.92, .46), (.89, .57), (.83, .635)], (.70, .655, .63))), (2.06, ring((.60, .20), [(.72, .26), (.78, .33), (.78, .40), (.74, .46), (.68, .49)], (.56, .505, .515)))]
    P, Q = cage(rings, bulge=(-.02, .07)); p, n, f = skin(P, Q, 2)
    a, fs, rs = poly([(.46, .815), (.02, 1.015), (-.52, 1.0), (-.86, .86), (-.82, .815)], .03), poly([(-1, .80), (.70, .80), (.57, 1.045), (-1, 1.045)], .05), poly([(-1, .93), (.50, .93), (.46, 1.03), (-1, 1.03)], .03)
    areas = [Area('hood', top(poly([(.74, -1), (.74, .66), (1.85, .56), (1.85, -1)], .06), .55)), Area('door', side(poly([(.68, .30), (.70, .74), (.03, 1.05), (-.50, 1.04), (-.62, .80), (-.60, .30)], .05), .4)),
             Area('deck', top(poly([(-.98, -1), (-.98, .52), (-1.85, .64), (-1.85, -1)], .04), .8)), Area('slits', top(poly([(-1.05, -1), (-1.05, .40), (-1.62, .44), (-1.62, -1)], .03), .8), TRIM, lift=-.008, uv=(CELL['louvre'], 1, 0, -.45, .45, -1.62, -1.05)),
             Area('low', lambda q: q[:, 2] - .245, TRIM, lin('121316'), gap=0, round=0, lift=.006), Area('intake', side(poly([(-.66, .42), (-.70, .70), (-.93, .78), (-.90, .50)], .03), .5), TRIM, (.006, .006, .007), lift=-.03, deep=.03),
             *glass('a', side, a, .3), *glass('f', front, fs, -.12), *glass('r', back, rs, -.6),
             Area('mouth', front(slab(-1, .215, .62, .315, .03), 1.8), TRIM, lift=-.02, deep=.03, uv=(CELL['mesh'], 1, 2, -.62, .62, .2, .33)), Area('blade', front(slab(-1, .405, .72, .440, .012), 1.55), HEAD, lift=.002, gap=.003, uv=(CELL['ledbar'], 1, 2, -.72, .72, .395, .45)),
             Area('wink', front(slab(.735, .405, 1, .44, .01), 1.4), LEFT, lin('ff9a2e'), lift=.002, uv=(CELL['reflector'], 1, 2, .7, .9, .4, .45)), Area('band', back(slab(-1, .60, .9, .77, .02), -1.9), TRIM, lin('0c0c0e'), lift=-.006),
             Area('tail', back(slab(-1, .672, .74, .712, .01), -1.85), TAIL, lift=.004, gap=0, uv=(CELL['ledbar'], 1, 2, -.76, .76, .665, .72)), Area('wink r', back(slab(.75, .672, 1, .712, .01), -1.8), LEFT, lin('ff9a2e'), lift=.004, gap=0, uv=(CELL['reflector'], 1, 2, .7, .9, .67, .715)),
             Area('fins', back(slab(-1, .3, .52, .43, .02), -1.9), TRIM, lift=-.02, deep=.03, uv=(CELL['louvre'], 1, 2, -.52, .52, .3, .43)), *lips(ax, bx, r, .74, .06)]
    half = panels(p, n, f, areas, Area('body', None)); wells(half, ax, bx, r, .90, .42)
    half.join(mirror((.40, .86, .875), (.05, .16, .085), arm=.09)); half.join(box((.18, .018, .06), (1.98, .645, .195), .006, TRIM, DARK))
    m = Mesh(); m.join(half); m.mirror()
    m.join(lump([(-2.17, ring8(.72, .955, .97, .006)), (-2.02, ring8(.74, .95, .972, .008)), (-1.92, ring8(.73, .935, .945, .004))], 1, PAINT, WHITE3)); [m.join(box((.08, .02, .1), (-1.98, s * .52, .91), .006, TRIM, DARK)) for s in (1, -1)]
    m.join(box((.20, 1.3, .018), (1.98, 0, .172), .006, TRIM, DARK)); m.join(numbers(2.125, .265, 2)); m.join(numbers(-2.135, .52, 2, False))
    wheels(m, [(ax, y, r), (bx, y, r)], 'low', .225)
    m.join(dash(.56, .62, .79, .34)); 
    for s in (.36, -.36): m.join(seat((-.22, s, .22), .48, tall=.58))
    m.join(person((-.26, .36, .27), lin('16181d'), reach=(.56, .30), lean=-10, shin=.12)); m.join(helm((.28, .36, .60), .165, 72))
    for s in (.3, .4, -.3, -.4): m.join(tube([(-2.02, s, .36), (-2.13, s, .36)], .035, 10, CHROME, GREY))
    return m, dict(size=(4.20, 1.88, 1.11), axles=(ax, bx), track=y, r=r, head=[(2.05, .6, .42)], tail=[(-2.11, .6, .69)])

def pico():
    """A very small van with a flat face."""
    r, ax, bx, y = .265, 1.08, -1.05, .71
    def st(x, w, zb=.27, top=1.80, lean=0, tw=.62): return (x, ring((w - .1, zb), [(w - .03, .36), (w, .52), (w + .003, .80), (w - .005, 1.0), (w - .02, 1.10, lean * .1)], (tw, top - .05, top, lean)))
    rings = [(-1.64, ring((.58, .33), [(.66, .40), (.69, .54), (.695, .80), (.69, 1.0), (.675, 1.10)], (.585, 1.70, 1.73, .06))), st(-1.56, .72, tw=.605, top=1.78, lean=.05), st(-.95, .735), st(-.2, .735), st(.62, .735), st(1.2, .73, lean=-.12), st(1.52, .715, top=1.775, lean=-.36, tw=.60), (1.61, ring((.56, .33), [(.64, .40), (.67, .53), (.67, .80), (.66, 1.0), (.64, 1.09, -.02)], (.56, 1.69, 1.72, -.36)))]
    P, Q = cage(rings, bulge=(-.02, .06)); p, n, f = skin(P, Q, 2)
    a, b, c = poly([(1.30, 1.12), (1.07, 1.65), (.42, 1.65), (.42, 1.12)], .05), poly([(.30, 1.12), (.30, 1.65), (-.55, 1.65), (-.55, 1.12)], .05), poly([(-.67, 1.12), (-.67, 1.65), (-1.42, 1.65), (-1.46, 1.12)], .06)
    fs, rs = poly([(-1, 1.09), (.61, 1.09), (.54, 1.66), (-1, 1.66)], .07), poly([(-1, 1.13), (.575, 1.13), (.53, 1.62), (-1, 1.62)], .07)
    areas = [Area('door', side(poly([(1.36, .75), (1.38, 1.08), (1.10, 1.70), (.37, 1.70), (.37, .39), (.76, .39), (.79, .60), (.95, .74)], .05), .4)), Area('slide', side(poly([(.34, .39), (.34, 1.70), (-.61, 1.70), (-.61, .39)], .05), .4)), Area('hatch', back(poly([(-1, .50), (.56, .50), (.585, 1.0), (.545, 1.68), (-1, 1.68)], .06), -1.35)),
             Area('rail', side(slab(-1.46, 1.015, -.62, 1.045, .012), .4), TRIM, lift=-.006, gap=0), Area('low', lambda q: q[:, 2] - .355, TRIM, lin('1b1c1f'), gap=0, round=0, lift=.004), Area('two', both(side(slab(-3, .5, 3, .73), -1), lambda q: -9 + 0 * q[:, 0]), SECOND, gap=0, round=0, lift=.001),
             *glass('a', side, a, .4), *glass('b', side, b, .4), *glass('c', side, c, .4), *glass('f', front, fs, .95), *glass('r', back, rs, -1.35),
             Area('face', front(slab(-1, .56, .60, .80, .10), 1.3), CHROME, STEEL, lift=.008, gap=0, round=.005), Area('grille', front(slab(-1, .58, .585, .78, .09), 1.3), TRIM, lift=-.006, deep=.01, uv=(CELL['slats'], 1, 2, -.36, .36, .58, .78)), Area('lamp', front(disc(.475, .68, .092), 1.3), HEAD, lift=.006, gap=0, deep=.004, uv=(CELL['lampround'], 1, 2, .38, .57, .585, .775)),
             Area('wink', front(slab(.52, .845, .63, .885, .012), 1.3), LEFT, lin('ff9a2e'), lift=.004, uv=(CELL['reflector'], 1, 2, .5, .64, .84, .89)), Area('tail', back(slab(.595, .62, .672, .92, .02), -1.4), TAIL, lift=.004, uv=(CELL['tailtall'], 1, 2, .585, .68, .61, .93)), *lips(ax, bx, r, .5)]
    half = panels(p, n, f, areas, Area('body', None)); wells(half, ax, bx, r, .715)
    half.join(mirror((1.27, .71, 1.17), (.05, .13, .17), arm=.10)); handle(half, .50, .752, .93); handle(half, -.50, .752, .93)
    m = Mesh(); m.join(half); m.mirror()
    m.join(bumper(1.635, .64, .43, .11, bend=.045)); m.join(bumper(-1.64, .66, .45, .11, forward=-1, bend=.02)); m.join(numbers(1.70, .43, 3)); m.join(numbers(-1.675, .63, 3, False)); wheels(m, [(ax, y, r), (bx, y, r)], 'cover', .15)
    m.join(dash(1.36, .60, 1.05, .28)); cabin(m, .46, -.3, .62, .32, .44); m.join(seat((-1.0, 0, .64), 1.05, tall=.5)); wipers(m, 1.50, 1.09, .60, (-.08, .13)); 
    m.join(tube([(-1.45, .4, .27), (-1.66, .4, .27)], .024, 8, CHROME, GREY)); [m.join(tube([(-1.1, s * .52, 1.845), (.8, s * .52, 1.845)], .013, 5, CHROME, STEEL)) for s in (1, -1)]; [m.join(tube([(x, -.52, 1.845), (x, .52, 1.845)], .011, 5, CHROME, STEEL)) for x in (-1.0, -.4, .2, .7)]; [m.join(tube([(x, s * .52, 1.77), (x, s * .52, 1.845)], .011, 4, CHROME, STEEL)) for x in (-1.0, .7) for s in (1, -1)]
    m.join(box((.5, .42, .24), (-.62, .22, 1.97), .015, PICTURE, WHITE3, uv={(1, 1): CELL['crate'], (0, 1): CELL['crate'], (0, -1): CELL['crate'], (1, -1): CELL['crate'], (2, 1): CELL['crate']})); m.join(box((.4, .4, .16), (-.08, -.22, 1.935), .015, CLOTH, lin('394a3c'), uv=CELL['fold']))
    return m, dict(size=(3.32, 1.47, 1.86), axles=(ax, bx), track=y, r=r, head=[(1.63, .475, .68)], tail=[(-1.65, .63, .77)])

def cargo():
    """A tall delivery van."""
    r, ax, bx, y = .34, 1.62, -1.42, .905
    def st(x, w, hood=None, zb=.30, top=2.34, lean=0, tw=.80):
        s = [(w - .04, .42), (w, .62), (w + .003, .90), (w - .01, 1.16)]
        if hood: return (x, ring((w - .12, zb), s + [(w - .05, hood - .05)], (w - .13, hood, hood + .04)))
        return (x, ring((w - .12, zb), s + [(w - .025, 1.30)], (tw, top - .07, top, lean)))
    rings = [(-2.50, ring((.74, .36), [(.84, .45), (.885, .62), (.89, .90), (.885, 1.16), (.87, 1.30)], (.77, 2.20, 2.24))), st(-2.40, .92, top=2.31, tw=.79), st(-1.6, .94), st(-.4, .94), st(.72, .94, top=2.33), st(1.16, .94, top=2.24, lean=-.14, tw=.78), st(1.98, .925, 1.26), (2.32, ring((.76, .30), [(.84, .42), (.88, .60), (.885, .84), (.87, 1.0), (.83, 1.08)], (.75, 1.13, 1.165))), (2.45, ring((.70, .34), [(.79, .44), (.83, .60), (.83, .80), (.81, .93), (.76, .99)], (.66, 1.02, 1.045)))]
    P, Q = cage(rings, bulge=(-.02, .06)); p, n, f = skin(P, Q, 2)
    a, fs = poly([(1.72, 1.29), (1.08, 2.02), (.60, 2.02), (.60, 1.29)], .06), poly([(-1, 1.30), (.79, 1.30), (.70, 2.09), (-1, 2.09)], .08)
    areas = [Area('hood', top(poly([(1.97, -1), (1.97, .74), (2.36, .66), (2.36, -1)], .05), .9)), Area('door', side(poly([(1.78, .82), (1.80, 1.25), (1.12, 2.10), (.54, 2.10), (.54, .48), (1.18, .48), (1.24, .72)], .06), .5)), Area('slide', side(poly([(.49, .48), (.49, 2.14), (-.72, 2.14), (-.72, .48)], .05), .5)),
             Area('rear', back(poly([(.012, .50), (.80, .50), (.80, 1.2), (.74, 2.14), (.012, 2.14)], .02), -2.2)), Area('rail', side(slab(-2.1, 1.225, -.74, 1.262, .012), .5), TRIM, lift=-.006, gap=0), Area('low', lambda q: q[:, 2] - .47, TRIM, lin('1b1c1f'), gap=0, round=0, lift=.008), Area('rub', side(slab(-2.42, .74, 1.2, .82, .02), .5), TRIM, lin('1d1e21'), lift=.012, gap=0),
             Area('mark', side(slab(-2.06, 1.30, -.76, 1.95, .0), .5), PICTURE, gap=0, round=0, lift=.0012, uv=(CELL['cargo'], 0, 2, -2.06, -.76, 1.30, 1.95)), *glass('a', side, a, .5), *glass('f', front, fs, .9), *glass('r', back, slab(.13, 1.42, .66, 1.98, .06), -2.2),
             Area('grille', front(slab(-1, .72, .52, .94, .05), 2.1), TRIM, lift=-.01, uv=(CELL['mesh'], 1, 2, -.27, .27, .7, .96)), Area('lamp', front(poly([(.56, .72), (.80, .74), (.79, .97), (.60, .93)], .03), 2.05), HEAD, lift=.002, uv=(CELL['lamprect'], 1, 2, .54, .82, .71, .98)), Area('wink', front(slab(.60, .60, .8, .665, .02), 2.05), LEFT, lin('ff9a2e'), lift=.002, uv=(CELL['reflector'], 1, 2, .58, .81, .6, .67)),
             Area('tail', back(slab(.815, .70, .885, 1.20, .02), -2.25), TAIL, lift=.004, uv=(CELL['tailtall'], 1, 2, .81, .89, .69, 1.21)), *lips(ax, bx, r, .6)]
    half = panels(p, n, f, areas, Area('body', None)); wells(half, ax, bx, r, .915, .4)
    half.join(mirror((1.56, .92, 1.42), (.06, .17, .29), TRIM and DARK, TRIM, arm=.12)); handle(half, .68, .955, 1.10, DARK, TRIM); handle(half, .36, .955, 1.10, DARK, TRIM)
    m = Mesh(); m.join(half); m.mirror()
    m.join(bumper(2.475, .82, .50, .20, TRIM, lin('1d1e21'))); m.join(bumper(-2.50, .86, .48, .17, TRIM, lin('1d1e21'), forward=-1, bend=.02)); m.join(numbers(2.545, .52, 2)); m.join(numbers(-2.525, .66, 2, False)); wheels(m, [(ax, y, r), (bx, y, r)], 'steel', .20)
    m.join(dash(1.74, .78, 1.24, .4, .3)); cabin(m, .78, None, .82, .45, .52, coat=lin('5a3a1c')); wipers(m, 1.80, 1.29, .80, (-.14, .16)); m.join(box((.03, 1.62, 1.6), (.44, 0, 1.35), .004, INSIDE, lin('2a2b2f')))
    [m.join(tube([(-2.52, s * .02, .9), (-2.53, s * .02, 1.75)], .009, 5, CHROME, STEEL)) for s in (1, -1)]
    return m, dict(size=(4.95, 1.89, 2.36), axles=(ax, bx), track=y, r=r, head=[(2.44, .69, .84)], tail=[(-2.51, .85, .95)])

def disc_plate(at, r, kind, cell=None, color=WHITE3, n=16, tilt=0, back_=False):
    """A round flat face that looks ahead, or behind."""
    s = -1 if back_ else 1; p = [(0, 0, 0)] + [(0, math.cos(a) * r, math.sin(a) * r) for a in np.linspace(0, 2 * math.pi, n, False)]; f = [(0, 1 + k, 1 + (k + 1) % n) if s > 0 else (0, 1 + (k + 1) % n, 1 + k) for k in range(n)]
    uv = None if cell is None else patch(cell, [(.5 + q[1] / r * .5, .5 - q[2] / r * .5) for q in p]); return Mesh().join(Mesh().add(p, [(s, 0, 0)] * len(p), f, kind, color, uv), at, turn(0, tilt, 0))
def round_lamp(m, at, r, n=16, wheel=0):
    o = lathe([(r * .7, -.05), (r * 1.12, -.02), (r * 1.14, .006), (r * 1.02, .01)], n, axis=0, kind=CHROME, color=STEEL, smooth=50); m.join(o, at, wheel=wheel); m.join(disc_plate((.004, 0, 0), r * 1.03, HEAD, CELL['lampround'], n=n), at, wheel=wheel)

def hauler():
    """A lorry with a tall box behind a flat cab."""
    r, ax, bx, y = .42, 2.28, -1.72, .985
    def st(x, w, top=2.42, lean=0, tw=.84, zb=.56): return (x, ring((w - .1, zb), [(w - .03, .68), (w, .90), (w + .003, 1.25), (w - .005, 1.52), (w - .02, 1.66, lean * .08)], (tw, top - .06, top, lean)))
    P, Q = cage([(1.36, ring((.80, .60), [(.89, .70), (.93, .90), (.935, 1.25), (.93, 1.52), (.915, 1.66)], (.80, 2.33, 2.36))), st(1.46, .97), st(2.3, .985), st(2.72, .985, lean=-.05), st(3.02, .96, lean=-.20, tw=.82), (3.12, ring((.80, .60), [(.88, .70), (.91, .88), (.91, 1.22), (.90, 1.48), (.885, 1.62)], (.78, 2.32, 2.34, -.22)))], bulge=(0, .05)); p, n, f = skin(P, Q, 2)
    a, fs = poly([(2.88, 1.62), (2.72, 2.24), (1.92, 2.24), (1.92, 1.62)], .06), poly([(-1, 1.60), (.84, 1.60), (.77, 2.27), (-1, 2.27)], .08)
    areas = [Area('door', side(poly([(2.98, 1.52), (2.80, 2.32), (1.84, 2.32), (1.84, 1.12), (2.78, 1.12)], .05), .5)), Area('two', side(slab(1.2, 1.18, 3.6, 1.30, 0), .5), SECOND, gap=0, round=0, lift=.001), Area('low', lambda q: q[:, 2] - .74, TRIM, lin('1d1e21'), gap=0, round=0, lift=.012),
             *glass('a', side, a, .5), *glass('f', front, fs, 2.5), Area('grille', front(slab(-1, 1.08, .56, 1.44, .05), 2.8), TRIM, lift=-.012, uv=(CELL['slats'], 1, 2, -.56, .56, 1.08, 1.44)), Area('lamp', front(slab(.60, .84, .86, 1.0, .03), 2.8), HEAD, lift=.004, uv=(CELL['lamprect'], 1, 2, .59, .87, .83, 1.01)), Area('wink', front(slab(.68, 1.06, .84, 1.13, .02), 2.8), LEFT, lin('ff9a2e'), lift=.004, uv=(CELL['reflector'], 1, 2, .66, .85, 1.05, 1.14)),
             Area('lip f', arch(ax, r, r + .07, .6), TRIM, lin('1d1e21'), lift=.022, gap=0, round=.006), Area('well f', arch(ax, r, r + .045, .46), drop=True)]
    half = panels(p, n, f, areas, Area('body', None)); half.join(well(ax, r + .05, .96, .42), (0, 0, r)); half.join(mirror((2.86, .96, 1.86), (.07, .19, .38), DARK, TRIM, arm=.16)); handle(half, 1.98, .995, 1.44, DARK, TRIM); [half.join(box((.42, .2, .03), (2.28 - .62 + .02, .86, z), .006, METAL, GREY)) for z in (.42,)]
    # The frame, tanks and guards under the box.
    half.join(box((4.7, .09, .17), (-.95, .40, .72), .01, TRIM, DARK)); half.join(tube([(.15, .74, .66), (1.1, .74, .66)], .2, 14, METAL, GREY)); half.join(box((1.35, .03, .09), (-.35, .98, .55), .008, METAL, GREY)); half.join(box((1.35, .03, .09), (-.35, .98, .74), .008, METAL, GREY)); half.join(box((.02, .46, .34), (-2.24, .78, .46), .004, RUBBER)); half.join(box((1.02, .5, .03), (bx, .80, .94), .01, TRIM, DARK))
    half.join(plate([(-3.232, 1.03, .60), (-3.232, .73, .60), (-3.232, .73, .73), (-3.232, 1.03, .73)], CELL['tailbar'], TAIL)); half.join(box((.05, .34, .17), (-3.20, .88, .665), .01, TRIM, DARK)); half.join(plate([(-3.233, .71, .61), (-3.233, .61, .61), (-3.233, .61, .72), (-3.233, .71, .72)], CELL['reflector'], LEFT, lin('ff9a2e')))
    [half.join(ball((.05, .03, .05), (x, 1.075, 1.02), 6, 4, LEFT, lin('ff9a2e'))) for x in (1.0, -.8, -2.9)]
    m = Mesh(); m.join(half); m.mirror()
    m.join(box((4.52, 2.12, 2.14), (-.96, 0, 2.05), .02, PICTURE, WHITE3, uv={(1, 1): CELL['noodle'], (1, -1): CELL['noodle'], (0, -1): CELL['panel'], (0, 1): CELL['panel']}))
    for x in (1.30, -3.22): m.join(box((.06, 2.16, .08), (x, 0, 3.10), .01, CHROME, STEEL)); m.join(box((.06, 2.16, .1), (x, 0, 1.0), .01, CHROME, STEEL)); [m.join(box((.06, .06, 2.16), (x, s * 1.05, 2.05), .01, CHROME, STEEL)) for s in (1, -1)]
    [m.join(box((4.5, .05, .06), (-.96, s * 1.06, z), .01, CHROME, STEEL)) for s in (1, -1) for z in (1.0, 3.10)]; [m.join(tube([(-3.25, s * y_, 1.1), (-3.25, s * y_, 3.0)], .016, 6, CHROME, STEEL)) for s in (1, -1) for y_ in (.12, .72)]; m.join(plate([(-3.236, .5, .86), (-3.236, -.5, .86), (-3.236, -.5, .96), (-3.236, .5, .96)], CELL['hazard']))
    m.join(bumper(3.15, .92, .66, .26, TRIM, lin('1d1e21'))); m.join(numbers(3.225, .66, 1)); m.join(numbers(-3.24, .66, 1, False)); wheels(m, [(ax, y, r), (bx, y, r)], 'truck', .24); [m.join(tyre(r, .22, r * .6, 18), (bx, s * .72, r), turn(0, 0, 0 if s > 0 else 180), wheel=3 if s > 0 else 4) for s in (1, -1)]
    m.join(dash(2.88, .82, 1.55, .32, .3)); cabin(m, 2.02, None, 1.10, .46, .52, coat=lin('274a4a')); wipers(m, 3.04, 1.60, .84, (-.10, .16)); m.join(box((.5, 1.5, .22), (1.75, 0, 2.52), .06, PAINT, WHITE3, taper=(.7, .94)))
    return m, dict(size=(6.42, 2.16, 3.14), axles=(ax, bx), track=y, r=r, head=[(3.1, .73, .92)], tail=[(-3.23, .88, .66)])

def coach(L, w, top_, zb, wins, door, front_x, areas_more, sill=1.18, head=2.22, belt=1.0, level=2, noses=(.28, .16), lean=.12, both_sides=False):
    """A long body for a bus or a carriage: half of it for each side, as doors are on one side only."""
    X = L / 2; q = top_ - zb
    def st(x, w, lean=0, top=top_, tw=None, low=zb): return (x, ring((w - .1, low), [(w - .03, low + .12), (w, low + .38), (w + .002, belt), (w, (sill + head) / 2, lean * .4), (w - .015, head + .06, lean * .8)], ((w - .13) if tw is None else tw, top - .08, top, lean)))
    a, b = noses; rings = [st(-X, w - .10, .03 if b else 0, top_ - .07), st(-X + .09, w - .02), st(-X + .6, w), st(-X * .45, w), st(0, w), st(X * .45, w), st(X - .75, w), st(X - a * .5, w - .015, -lean * .6), st(X, w - .09, -lean, top_ - .07)]
    P, Q = cage(rings, bulge=(-.01, .05)); p, n, f = skin(P, Q, level); out = Mesh()
    for s in (1, -1):
        ars = []
        for i, (x0, x1) in enumerate(wins):
            if (s < 0 or both_sides) and any(x0 < d1 + .02 and x1 > d0 - .02 for d0, d1 in door): continue
            ars += glass('w%d' % i, side, slab(x0, sill, x1, head, .06), .5)
        if s < 0 or both_sides:
            for k, (d0, d1) in enumerate(door):
                mid = (d0 + d1) / 2; ars += [Area('d%d' % k, side(slab(d0 - .02, zb + .06, d1 + .02, head + .08, .03), .5), TRIM, lin('202226')), *glass('l%d' % k, side, slab(d0 + .04, zb + .2, mid - .025, head, .04), .5), *glass('r%d' % k, side, slab(mid + .025, zb + .2, d1 - .04, head, .04), .5)]
        ars = areas_more(s)[0] + ars + areas_more(s)[1]
        out.join(panels(p, n, f, ars, Area('body', None)), flip=s < 0)
    return out
ROOM = 6  # in the place of a wheel: it stands in a lit room
def liner(m, x0, x1, w, z0, sill, head, top_, lamp=True, tone=(.20, .17, .13), ledge=None, aisle=None, doors=(), both_=False, posts=()):
    """The inside of a lit room on wheels: floor, walls below the panes and between them, ceiling with its lamps. Where doors are, no wall."""
    q = lambda *c: m.join(plate(c, None, SIGN if lamp else INSIDE, tone))
    for s in (1, -1):
        for a, b in ([((w, z0), (w, sill))] if ledge is None else [((aisle, z0), (aisle, ledge)), ((aisle, ledge), (w, ledge)), ((w, ledge), (w, sill))]) + [((w, head), (w * .84, top_))]:
            cut = [d for d in sorted(doors) if a[1] < sill] if s < 0 or both_ else []
            for u, v in zip([x0] + [d[1] for d in cut], [d[0] for d in cut] + [x1]):
                if v - u > .05: c = [(u, s * a[0], a[1]), (v, s * a[0], a[1]), (v, s * b[0], b[1]), (u, s * b[0], b[1])]; q(*(c if s < 0 else c[::-1]))
        for u, v in posts:
            if (s < 0 or both_) and any(u < d[1] and v > d[0] for d in doors): continue
            c = [(u, s * w, sill), (v, s * w, sill), (v, s * w, head), (u, s * w, head)]; q(*(c if s < 0 else c[::-1]))
        m.join(plate([(x0 + .2, s * w * .45 + .07, top_ - .012), (x1 - .2, s * w * .45 + .07, top_ - .012), (x1 - .2, s * w * .45 - .07, top_ - .012), (x0 + .2, s * w * .45 - .07, top_ - .012)][::-1 if False else 1], None, SIGN, (3.2, 3.0, 2.5)))
    e = aisle or w; m.join(plate([(x0, -e, z0), (x1, -e, z0), (x1, e, z0), (x0, e, z0)], None, INSIDE, lin('34363a')), wheel=ROOM if lamp else 0); c = [(x0, w * .84, top_), (x1, w * .84, top_), (x1, -w * .84, top_), (x0, -w * .84, top_)]; q(*c)
def between(wins, x0, x1): return [(a, b) for a, b in zip([x0] + [w[1] for w in wins], [w[0] for w in wins] + [x1]) if b - a > .01]
def bench(at, wide=.86, color=lin('1f4a52'), back_=False):
    m = Mesh(); s = -1 if back_ else 1; m.join(box((.40, wide, .10), (0, 0, .42), .03, CLOTH, color)); m.join(box((.09, wide, .56), (-.2 * s, 0, .74), .03, CLOTH, color, rot=turn(0, -8 * s, 0))); m.join(box((.06, .06, .4), (0, 0, .2), .01, METAL, GREY)); return Mesh().join(m, at)
def sitter(m, x, y, z, coat, back_=False): m.join(person((0, 0, 0), coat, reach=(.24, .10), lean=2), (x, y, z), turn(0, 0, 180 if back_ else 0)); m.w[-1][:] = ROOM

def bus():
    """A town bus: lit inside, its number over the windscreen."""
    r, ax, bx, y = .46, 2.95, -2.35, 1.12; L, w = 9.5, 1.21
    def more(s):
        W1, W2 = (LEFT, RIGHT) if s > 0 else (RIGHT, LEFT)
        low = [Area('two', side(slab(-6, .30, 6, .78, 0), .6), SECOND, gap=0, round=0, lift=.001), Area('band', side(slab(-6, .80, 6, .84, 0), .6), SECOND, gap=0, round=0, lift=.0012), Area('skirt', side(slab(-1.5, .44, 1.6, .74, .02), .6), SECOND), *(Area('ad', side(slab(-1.55, .87, .75, 1.15, 0), .6), PICTURE, gap=0, round=0, lift=.002, uv=(CELL['ad2' if s > 0 else 'ad'], 0, 2, -1.5, .7, .60, 1.70)),)[:0]]
        end = [*glass('f', front, poly([(-1, 1.16), (1.10, 1.16), (1.06, 2.32), (-1, 2.32)], .1), 4.3), Area('route', front(slab(-1, 2.42, .92, 2.68, .03), 4.3), TRIM, DARK, lift=-.004), Area('lamp', front(slab(.70, .72, 1.06, .90, .05), 4.4), HEAD, lift=.003, uv=(CELL['lamprect'], 1, 2, .69, 1.07, .71, .91)), Area('wink', front(slab(.80, .60, 1.06, .67, .02), 4.4), W1, lin('ff9a2e'), lift=.003, uv=(CELL['reflector'], 1, 2, .78, 1.08, .59, .68)),
               Area('grille', front(slab(-1, .74, .5, .88, .03), 4.4), TRIM, lift=-.01, uv=(CELL['mesh'], 1, 2, -.5, .5, .72, .9)), *glass('r', back, slab(-1, 1.45, .92, 2.25, .09), -4.4), Area('hot', back(slab(-1, .70, .75, 1.22, .03), -4.4), TRIM, lin('3c3e42'), lift=-.006, uv=(CELL['louvre'], 1, 2, -.75, .75, .7, 1.22)), Area('tail', back(slab(.90, .72, 1.06, 1.20, .03), -4.4), TAIL, lift=.004, uv=(CELL['tailtall'], 1, 2, .89, 1.07, .71, 1.21)),
               Area('lip f', arch(ax, r, r + .08, .8), TRIM, DARK, lift=.012, gap=0, round=.006), Area('lip r', arch(bx, r, r + .08, .8), TRIM, DARK, lift=.012, gap=0, round=.006), Area('well f', arch(ax, r, r + .055, .7), drop=True), Area('well r', arch(bx, r, r + .055, .7), drop=True)]
        return low, end
    wins = [(-4.35, -3.25), (-3.17, -2.02), (-1.94, -.79), (-.71, .44), (.52, 1.62), (1.70, 2.42), (2.50, 3.52), (3.60, 4.32)]
    m = coach(L, w, 2.92, .32, wins, [(3.50, 4.38), (-.75, .47)], 4.7, more); [m.join(well(x, r + .06, 1.195, .62), (0, 0, r), flip=s < 0) for x in (ax, bx) for s in (1, -1)]
    m.join(plate([(4.735, -.86, 2.445), (4.735, .86, 2.445), (4.69, .86, 2.66), (4.69, -.86, 2.66)], CELL['route'], SIGN)); m.join(bumper(4.76, 1.10, .46, .24, TRIM, lin('1d1e21'))); m.join(bumper(-4.76, 1.12, .46, .24, TRIM, lin('1d1e21'), forward=-1, bend=.01)); m.join(numbers(4.835, .47, 0)); m.join(numbers(-4.79, .60, 0, False)); wheels(m, [(ax, y, r), (bx, y, r)], 'truck', .26)
    liner(m, -4.55, 4.25, 1.15, .50, 1.14, 2.27, 2.76, ledge=.985, aisle=.57, doors=[(3.50, 4.38), (-.75, .47)], posts=between(wins, -4.55, 4.25)); coats = [lin(c) for c in ('6b2f2a', '23364a', '8a8375', '3c4a34', '17181c', 'a07a3a')]
    for i, x in enumerate((-3.9, -3.1, -2.2, -1.3, 1.1, 2.0)):
        for s in (1, -1):
            if s < 0 and -.9 < x < .6: continue
            m.join(bench((x, s * .68, .50), .80, lin('1f4a52')), wheel=ROOM)
            if (i * 5 + (s > 0) * 3) % 7 < 4: sitter(m, x + .02, s * (.50 if i % 2 else .84), .97, coats[(i * 2 + (s > 0)) % 6])
    [m.join(tube([(x, s * .32, .5), (x, s * .32, 2.8)], .016, 6, CHROME, lin('c9962a')), wheel=ROOM) for x in (-2.6, -.5, .9, 2.4) for s in (1, -1)]
    m.join(box((.06, .9, 1.1), (3.42, .62, 1.05), .02, INSIDE, lin('2a2b2f'))); m.join(seat((3.72, .56, .92), .5)); m.join(person((3.68, .56, 1.0), lin('22405a'), reach=(.5, .28))); m.join(helm((4.18, .56, 1.30), .23, 35)); m.join(dash(4.55, 1.05, 1.12, .3, .3)); wipers(m, 4.77, 1.17, 1.0, (-.05, .18), (.1, -.75)); half = mirror((4.72, 1.14, 2.1), (.08, .2, .36), DARK, TRIM, arm=.14); m.join(half); m.join(half, flip=True)
    m.join(box((1.9, 1.5, .2), (-2.6, 0, 3.0), .05, PAINT, WHITE3, taper=(.93, .93))); m.join(box((1.1, 1.3, .14), (1.4, 0, 2.97), .04, PAINT, WHITE3, taper=(.93, .93))); [m.join(plate([(-1.5, s * 1.2185, .86), (.72, s * 1.2185, .86), (.72, s * 1.2185, 1.13), (-1.5, s * 1.2185, 1.13)][:: 1 if s < 0 else -1], None)) for s in ()]
    return m, dict(size=(9.55, 2.44, 3.1), axles=(ax, bx), track=y, r=r, head=[(4.76, .88, .81)], tail=[(-4.78, .98, .96)])

def scooter():
    """A scooter and whoever rides it."""
    r = .215; m = Mesh(); hot = lin('26272c')
    m.join(wheel(r, .10, 'star', 18), (.62, .05, r), wheel=1); m.join(wheel(r, .11, 'star', 18), (-.60, .055, r), wheel=3)
    [m.join(tube([(.62, s * .072, r), (.60, s * .07, r + .16), (.51, s * .055, .60)], (.017, .02, .024), 6, CHROME, STEEL, wheel=5)) for s in (1, -1)]; m.join(tube([(.515, 0, .55), (.44, 0, 1.0)], .032, 8, wheel=5)); m.join(Mesh().join(lathe([(.232, -.07), (.246, -.055), (.250, 0), (.246, .055), (.232, .07)], 10, kind=PAINT, color=WHITE3, start=28, sweep=128, smooth=80), (.62, 0, r)), wheel=5)
    m.join(lump([(.36, ring8(.06, .93, 1.05, .03)), (.42, ring8(.10, .90, 1.09, .04)), (.50, ring8(.095, .90, 1.08, .04)), (.555, ring8(.07, .93, 1.05, .03))], 1, PAINT, WHITE3), wheel=5); round_lamp(m, (.556, 0, .99), .058, 14, wheel=5); m.join(tube([(.36, .34, 1.045), (.42, .22, 1.07), (.44, .08, 1.05), (.44, -.08, 1.05), (.42, -.22, 1.07), (.36, -.34, 1.045)], .013, 6, CHROME, STEEL, wheel=5)); [m.join(tube([(.35, s * .36, 1.043), (.40, s * .245, 1.062)], .019, 7, RUBBER, wheel=5)) for s in (1, -1)]
    for s in (1, -1): m.join(tube([(.42, s * .2, 1.07), (.44, s * .27, 1.26)], .006, 4, CHROME, STEEL, wheel=5)); m.join(ball((.03, .12, .08), (.44, s * .28, 1.29), 8, 5, TRIM), wheel=5); m.join(ball((.05, .05, .04), (.47, s * .17, .93), 6, 5, LEFT if s > 0 else RIGHT, lin('ff9a2e'))); m.join(ball((.05, .05, .04), (-.80, s * .13, .62), 6, 5, LEFT if s > 0 else RIGHT, lin('ff9a2e')))
    m.join(lump([(.29, ring8(.16, .31, .84, .06)), (.345, ring8(.19, .29, .90, .07)), (.42, ring8(.18, .33, .90, .07)), (.47, ring8(.10, .42, .84, .05))], 1, PAINT, WHITE3)); m.join(lump([(-.16, ring8(.15, .24, .31, .03)), (.05, ring8(.165, .245, .305, .03)), (.33, ring8(.16, .25, .33, .03))], 0, TRIM, hot)); m.join(lump([(-.86, ring8(.05, .57, .66, .03)), (-.72, ring8(.13, .46, .72, .05)), (-.45, ring8(.175, .32, .735, .07)), (-.22, ring8(.16, .27, .72, .07)), (-.13, ring8(.12, .28, .64, .05))], 1, PAINT, WHITE3))
    m.join(lump([(-.76, ring8(.10, .725, .79, .03)), (-.62, ring8(.145, .71, .83, .04)), (-.36, ring8(.15, .70, .805, .04)), (-.10, ring8(.11, .69, .77, .03))], 1, CLOTH, hot)); m.join(box((.04, .15, .06), (-.862, 0, .635), .012, TAIL, WHITE3, uv={(0, -1): CELL['tailbar']})); m.join(Mesh().join(numbers(0, 0, 0, False), (-.86, 0, .47), turn(0, 14, 0), size=.55)); m.join(box((.30, .10, .13), (-.44, .13, .27), .03, METAL, GREY)); m.join(tube([(-.30, -.13, .22), (-.55, -.15, .24), (-.82, -.15, .30)], (.018, .04, .042), 8, CHROME, GREY)); m.join(tube([(-.05, .12, .22), (-.02, .2, .03)], .01, 4))
    m.join(person((-.36, 0, .85), reach=(.74, .22), lean=6, helmet=WHITE3, spread=.12, drop=.18))
    return m, dict(size=(1.8, .72, 1.6), axles=(.62, -.60), track=0, r=r, head=[(.56, 0, .99)], tail=[(-.87, 0, .635)])

def tuk():
    """A cab on three wheels with a cloth roof."""
    r, y = .235, .585; m = Mesh(); m.join(wheel(r, .11, 'cover', 18), (.98, .055, r), wheel=1); wheels(m, [(-.72, y, r)], 'cover', .12, 18, first=3)
    m.join(tube([(.98, .08, r), (.96, .08, r + .2), (.86, .04, .60)], (.018, .022, .026), 6, wheel=5)); m.join(tube([(.98, -.08, r), (.96, -.08, r + .2), (.86, -.04, .60)], (.018, .022, .026), 6, wheel=5)); m.join(Mesh().join(lathe([(.252, -.08), (.268, -.06), (.272, 0), (.268, .06), (.252, .08)], 10, kind=PAINT, color=WHITE3, start=20, sweep=140, smooth=80), (.98, 0, r)), wheel=5)
    m.join(lump([(.52, ring8(.56, .34, 1.0, .10)), (.66, ring8(.55, .36, 1.02, .12)), (.92, ring8(.42, .50, 1.0, .14)), (1.10, ring8(.24, .60, .92, .12))], 2, PAINT, WHITE3, bulge=(0, .05))); round_lamp(m, (1.175, 0, .77), .085); m.join(box((1.6, 1.06, .07), (-.32, 0, .335), .02, TRIM, DARK))
    for s in (1, -1):
        m.join(lump([(-1.22, ring8(.03, .42, .92, .02)), (-1.05, ring8(.045, .36, .96, .03)), (-.35, ring8(.045, .36, .94, .03)), (-.22, ring8(.03, .38, .80, .02))], 1, PAINT, WHITE3), (0, s * .59, 0)); m.join(Mesh().join(lathe([(.262, -.07), (.275, -.05), (.275, .05), (.262, .07)], 10, kind=PAINT, color=WHITE3, start=15, sweep=150, smooth=80), (-.72, s * .62, r))); m.join(tube([(.68, s * .53, .98), (.50, s * .53, 1.60)], .018, 6, CHROME, STEEL)); m.join(tube([(-.30, s * .60, .90), (-.30, s * .56, 1.62)], .016, 6, CHROME, STEEL)); m.join(tube([(-1.16, s * .58, .92), (-1.14, s * .55, 1.58)], .016, 6, CHROME, STEEL)); m.join(ball((.04, .05, .06), (.72, s * .5, .90), 6, 5, LEFT if s > 0 else RIGHT, lin('ff9a2e'))); m.join(mirror((.66, .53, 1.12), (.04, .11, .09), DARK, TRIM, arm=.1), flip=s < 0)
        m.join(plate([(-1.262, s * .50 + .07, .52), (-1.262, s * .50 - .07, .52), (-1.262, s * .50 - .07, .70), (-1.262, s * .50 + .07, .70)], CELL['tailtall'], TAIL)); m.join(tube([(-.28, s * .60, .95), (-.7, s * .62, 1.12), (-1.12, s * .59, .98)], .014, 5, CHROME, STEEL))
    m.join(lump([(-1.24, ring8(.56, 1.50, 1.62, .05)), (-1.0, ring8(.60, 1.55, 1.70, .06)), (-.3, ring8(.61, 1.57, 1.73, .06)), (.35, ring8(.60, 1.56, 1.71, .06)), (.60, ring8(.56, 1.54, 1.62, .04))], 1, SECOND, WHITE3)); m.join(box((.03, 1.10, .62), (-1.215, 0, 1.24), .01, SECOND, WHITE3)); m.join(box((.05, 1.16, .5), (-1.235, 0, .62), .02, PAINT, WHITE3))
    m.join(plate([(.69, .50, 1.03), (.69, -.50, 1.03), (.515, -.50, 1.56), (.515, .50, 1.56)][::-1], None, GLASS)); m.join(tube([(.69, .52, 1.02), (.69, -.52, 1.02)], .016, 6, CHROME, STEEL)); m.join(tube([(.51, .52, 1.57), (.51, -.52, 1.57)], .016, 6, CHROME, STEEL))
    m.join(bench((-.86, 0, .34), 1.02, lin('6b1f22'))); m.join(box((.34, .56, .28), (.02, 0, .50), .03, TRIM, DARK)); m.join(box((.36, .50, .09), (.0, 0, .68), .03, CLOTH, lin('6b1f22'))); m.join(tube([(.44, .27, .98), (.50, .12, 1.0), (.52, 0, .99), (.50, -.12, 1.0), (.44, -.27, .98)], .014, 6, wheel=5)); m.join(person((-.04, 0, .74), lin('b0a489'), reach=(.50, .24), lean=4, spread=.18)); sitter(m, -.84, .24, .82, lin('4c2f58')); m.w[-1][:] = 7
    m.join(plate([(-1.264, .17, .42), (-1.264, -.17, .42), (-1.264, -.17, .50), (-1.264, .17, .50)], CELL['plate2'])); m.join(box((.5, .5, .2), (-.9, .18, 1.80), .02, PICTURE, WHITE3, uv=CELL['crate']))
    return m, dict(size=(2.42, 1.30, 1.90), axles=(.98, -.72), track=y, r=r, head=[(1.15, 0, .77)], tail=[(-1.26, .5, .61)])

def porter():
    """A small electric carrier on three wheels, one box behind its rider."""
    r, y = .24, .50; m = Mesh(); m.join(wheel(r, .11, 'star', 18), (.95, .055, r), wheel=1); wheels(m, [(-.78, y, r)], 'star', .12, 18, first=3)
    [m.join(tube([(.95, s * .08, r), (.93, s * .08, r + .2), (.80, s * .04, .72)], (.018, .02, .024), 6, CHROME, STEEL, wheel=5)) for s in (1, -1)]; m.join(tube([(.80, 0, .70), (.70, 0, 1.06)], .03, 8, wheel=5)); m.join(tube([(.60, .34, 1.08), (.70, .18, 1.10), (.71, 0, 1.08), (.70, -.18, 1.10), (.60, -.34, 1.08)], .014, 6, wheel=5)); m.join(Mesh().join(lathe([(.256, -.08), (.272, -.06), (.276, 0), (.272, .06), (.256, .08)], 10, kind=PAINT, color=WHITE3, start=28, sweep=128, smooth=80), (.95, 0, r)), wheel=5)
    m.join(lump([(.61, ring8(.27, .34, .78, .06)), (.69, ring8(.30, .34, 1.0, .08)), (.755, ring8(.27, .42, 1.055, .08)), (.80, ring8(.15, .52, .99, .06))], 1, PAINT, WHITE3)); round_lamp(m, (.828, 0, .84), .07); m.join(box((.9, .44, .07), (.22, 0, .31), .02, TRIM, DARK)); m.join(box((1.1, .80, .1), (-.82, 0, .47), .02, TRIM, DARK))
    m.join(box((.36, .30, .36), (-.02, 0, .52), .05, PAINT, WHITE3)); m.join(lump([(-.24, ring8(.12, .70, .78, .03)), (-.1, ring8(.16, .69, .80, .04)), (.16, ring8(.12, .69, .77, .03))], 1, CLOTH, DARK)); c = CELL['parcel']; m.join(box((1.12, .98, 1.02), (-.86, 0, 1.05), .035, PICTURE, WHITE3, uv={(1, 1): c, (1, -1): c, (0, -1): CELL['tag']}))
    [m.join(box((1.14, .03, .05), (-.86, s * .485, z), .01, TRIM, DARK)) for s in (1, -1) for z in (.56, 1.54)]; [m.join(Mesh().join(lathe([(.268, -.07), (.28, -.05), (.28, .05), (.268, .07)], 10, kind=TRIM, color=DARK, start=15, sweep=150, smooth=80), (-.78, s * .47, r))) for s in (1, -1)]
    for s in (1, -1): m.join(plate([(-1.43, s * .40 + .06, .56), (-1.43, s * .40 - .06, .56), (-1.43, s * .40 - .06, .74), (-1.43, s * .40 + .06, .74)], CELL['tailtall'], TAIL)); m.join(ball((.05, .05, .04), (.72, s * .26, .92), 6, 5, LEFT if s > 0 else RIGHT, lin('ff9a2e'))); m.join(ball((.05, .05, .04), (-1.43, s * .40, .80), 6, 5, LEFT if s > 0 else RIGHT, lin('ff9a2e'))); m.join(tube([(.66, s * .2, 1.08), (.68, s * .28, 1.3)], .006, 4, wheel=5)); m.join(ball((.03, .13, .08), (.68, s * .29, 1.33), 8, 5, TRIM), wheel=5)
    m.join(Mesh().join(numbers(0, 0, 3, False), (-1.44, 0, .44), size=.7)); m.join(person((-.04, 0, .84), lin('1f5a52'), reach=(.66, .24), lean=4, helmet=WHITE3, spread=.14, drop=.12))
    return m, dict(size=(2.6, 1.06, 1.66), axles=(.95, -.78), track=y, r=r, head=[(.86, 0, .84)], tail=[(-1.44, .4, .65)])

def robot():
    """A box on six small wheels that brings parcels and has a face."""
    r, y = .105, .27; m = Mesh(); wheels(m, [(.26, y, r)], 'cover', .07, 14, lin('c9ccd0')); wheels(m, [(-.26, y, r)], 'cover', .07, 14, lin('c9ccd0'), first=3); wheels(m, [(0, y, r)], 'cover', .07, 14, lin('c9ccd0')); m.w[-1][:] = 0; m.w[-2][:] = 0
    rings = [(-.36, ring8(.21, .16, .56, .08)), (-.31, ring8(.245, .13, .61, .09)), (0, ring8(.255, .125, .62, .09)), (.30, ring8(.245, .13, .60, .09)), (.37, ring8(.21, .17, .54, .08))]; P, Q = cage(rings, bulge=(-.01, .03)); p, n, f = skin(P, Q, 2)
    areas = [Area('lid', lambda q: .455 - q[:, 2], PAINT), Area('low', lambda q: q[:, 2] - .215, TRIM, DARK, gap=.002), Area('face', front(slab(-1, .29, .185, .425, .045), .2), SIGN, lift=-.004, uv=(CELL['face'], 1, 2, -.185, .185, .29, .425)), Area('eye', front(slab(.12, .225, .19, .25, .01), .2), HEAD, lift=.002, gap=0), Area('tail', back(slab(-1, .50, .17, .52, .008), -.2), TAIL, lift=.002, gap=0, uv=(CELL['ledbar'], 1, 2, -.17, .17, .49, .53)), Area('mark', side(slab(-.16, .26, .16, .42, .01), .15), PICTURE, gap=0, round=0, lift=.001, uv=(CELL['sticker'], 0, 2, -.16, .16, .22, .46))]
    half = panels(p, n, f, areas, Area('body', None, SECOND)); m.join(half); m.join(half, flip=True); m.join(tube([(-.29, -.19, .60), (-.31, -.19, 1.12)], .006, 5, CHROME, STEEL)); m.join(plate([(-.31, -.19, 1.12), (-.45, -.19, 1.09), (-.45, -.19, 1.0), (-.31, -.19, 1.02)], None, TRIM, lin('e0641e'))); m.join(ball((.05, .05, .04), (-.31, -.19, 1.13), 8, 5, TAIL, WHITE3)); m.join(box((.05, .12, .05), (.24, 0, .635), .012, TRIM, DARK)); m.join(tube([(.268, .03, .635), (.27, .03, .635)], .016, 8, SIGN, (.1, .5, .8)))
    return m, dict(size=(.76, .60, .64), axles=(.26, -.26), track=y, r=r, head=[(.38, 0, .24)], tail=[(-.37, 0, .51)])

def pod(m, at, r, tall=.26, wide=.09, fan=True):
    """A ring with a fan in it that carries a flyer."""
    x, y, z = at; m.join(lathe([(r, -tall / 2), (r + wide * .8, -tall * .42), (r + wide, 0), (r + wide * .7, tall * .42), (r + wide * .2, tall / 2), (r, tall * .4), (r, -tall / 2)], 22, axis=2, at=at, kind=PAINT, color=WHITE3, smooth=50)); m.join(lathe([(r * .99, -.02), (r * .2, 0), (r * .2, .001)], 22, axis=2, at=at, kind=FAN, color=WHITE3)); m.join(lathe([(r * .2, -.08), (r * .2, .06), (r * .1, .10), (0, .11)], 12, axis=2, at=at, kind=TRIM, color=DARK))
    [m.join(box((r * 1.98, .035, .05), (x, y, z - .07), .008, TRIM, DARK, rot=turn(0, 0, a))) for a in (45, 135)]; m.join(lathe([(r + .002, -tall * .5), (r + wide * .5, -tall * .47)], 22, axis=2, at=at, kind=SIGN, color=(.06, .5, .9)))

def skiff():
    """A flyer for four people, carried by four fans."""
    m = Mesh(); s_ = lambda x, w, z0, z1, belt, lean=0: (x, ring((w * .72, z0), [(w * .9, z0 + .07), (w, z0 + .2), (w, belt - .06), (w * .95, belt)], (w * .62, z1 - .05, z1, lean)))
    P, Q = cage([s_(-1.85, .30, .62, .98, .86), s_(-1.60, .46, .48, 1.12, .92), s_(-.95, .68, .36, 1.40, .90), s_(-.2, .76, .33, 1.52, .88), s_(.45, .75, .33, 1.46, .86), s_(1.15, .66, .36, 1.06, .80), s_(1.70, .48, .42, .80, .70), s_(1.98, .28, .50, .70, .64)], bulge=(-.03, .06)); p, n, f = skin(P, Q, 2)
    a, b = poly([(1.18, .92), (.42, 1.40), (-.08, 1.44), (-.08, .92)], .06), poly([(-.17, .92), (-.17, 1.44), (-.78, 1.38), (-1.16, .99), (-1.1, .92)], .06); fs = poly([(-1, .90), (.60, .90), (.50, 1.40), (-1, 1.45)], .06)
    areas = [Area('door', side(poly([(1.0, .44), (1.24, .90), (.44, 1.46), (-.12, 1.49), (-.12, .44)], .06), .3)), *glass('a', side, a, .28), *glass('b', side, b, .28), *glass('f', front, fs, .50), Area('low', lambda q: q[:, 2] - .47, TRIM, DARK, gap=0, round=0, lift=.004), Area('line', side(slab(-1.5, .63, 1.5, .66, .01), .2), SIGN, (.05, .45, .8), gap=.002, lift=.001),
             Area('blade', front(slab(-1, .62, .40, .655, .01), 1.4), HEAD, lift=.002, uv=(CELL['ledbar'], 1, 2, -.4, .4, .61, .66)), Area('tail', back(slab(-1, .82, .40, .87, .01), -1.3), TAIL, lift=.002, uv=(CELL['ledbar'], 1, 2, -.4, .4, .81, .88))]
    half = panels(p, n, f, areas, Area('body', None)); half.join(tube([(1.02, .55, .60), (1.12, .95, .62)], .07, 10, PAINT, WHITE3)); half.join(tube([(-1.10, .5, .72), (-1.2, .95, .80)], .07, 10, PAINT, WHITE3)); pod(half, (1.16, 1.36, .62), .42); pod(half, (-1.26, 1.40, .82), .50); half.join(tube([(1.0, .5, .36), (.9, .62, .06), (-.9, .62, .06), (-1.0, .5, .40)], .025, 7)); half.join(ball((.05, .05, .05), (1.16, 1.90, .62), 6, 5, LEFT, lin('ff9a2e')))
    m.join(half); m.mirror(); m.join(dash(.98, .55, .92, .3)); cabin(m, .10, -.72, .50, .33, .46, coat=lin('3a2a1c'), wheel_at=(.46, .36)); m.join(lump([(-1.9, ring8(.04, 1.05, 1.36, .02)), (-1.6, ring8(.045, 1.0, 1.34, .02)), (-1.25, ring8(.04, 1.0, 1.12, .02))], 0, PAINT, WHITE3)); m.join(Mesh().join(numbers(0, 0, 2, False), (-1.90, 0, .72), size=.8))
    return m, dict(size=(3.95, 3.9, 1.5), axles=(1.1, -1.1), track=1.3, r=.3, head=[(2.0, .2, .63)], tail=[(-1.9, .2, .85)])

def lifter():
    """Carries a crate through the air, with nobody on board."""
    m = Mesh(); half = Mesh(); pod(half, (1.12, .98, 1.12), .46, .22); pod(half, (-1.12, .98, 1.12), .46, .22); [half.join(box((.09, .62, .08), (x, .50, 1.08), .02, TRIM, DARK, rot=turn(0, 0, 0))) for x in (.9, -.9)]; half.join(tube([(.7, .52, .98), (.66, .60, .08), (-.66, .60, .08), (-.7, .52, .98)], .022, 6)); half.join(ball((.06, .06, .06), (1.12, 1.56, 1.12), 6, 5, LEFT, lin('ff9a2e'))); m.join(half); m.mirror()
    m.join(lump([(-1.30, ring8(.24, 1.02, 1.24, .06)), (-1.0, ring8(.34, .98, 1.34, .08)), (.5, ring8(.36, .97, 1.38, .09)), (1.05, ring8(.30, 1.0, 1.32, .09)), (1.34, ring8(.18, 1.04, 1.22, .06))], 1, PAINT, WHITE3)); m.join(ball((.24, .24, .22), (1.18, 0, .98), 12, 8, TRIM, (.006, .007, .009))); m.join(box((.03, .34, .05), (1.335, 0, 1.15), .01, HEAD, WHITE3, uv={(0, 1): CELL['ledbar']})); m.join(box((.03, .36, .05), (-1.30, 0, 1.14), .01, TAIL, WHITE3, uv={(0, -1): CELL['ledbar']}))
    m.join(box((1.5, .96, .72), (0, 0, .56), .03, PICTURE, WHITE3, uv={(1, 1): CELL['parcel'], (1, -1): CELL['parcel'], (0, 1): CELL['crate'], (0, -1): CELL['crate'], (2, 1): CELL['crate']})); [m.join(box((.06, 1.0, .76), (x, 0, .56), .01, METAL, GREY)) for x in (-.5, .5)]
    return m, dict(size=(3.4, 3.1, 1.4), axles=(.9, -.9), track=1, r=.3, head=[(1.36, 0, 1.15)], tail=[(-1.32, 0, 1.14)])

def carriage(L, head):
    X = L / 2; w = 1.34; doors = [(-X * .62 - .65, -X * .62 + .65), (-.65, .65), (X * .62 - .65, X * .62 + .65)]; xs = sorted([-X + .35, X - (1.45 if head else .35)] + [d for a, b in doors for d in (a - .08, b + .08)]); wins = []
    for x0, x1 in zip(xs[::2], xs[1::2]):
        k = max(1, round((x1 - x0) / 1.35)); wins += [(x0 + (x1 - x0) * i / k + .03, x0 + (x1 - x0) * (i + 1) / k - .03) for i in range(k) if (x1 - x0) / k > .4]
    def more(s):
        low = [Area('band', side(slab(-X - 1, 1.50, X + 1, 1.62, 0), .6), SECOND, gap=0, round=0, lift=.001), Area('low', lambda q: q[:, 2] - 1.02, TRIM, lin('1d1e21'), gap=0, round=0, lift=.006)]; g = lambda f_, on: glass('e' + on, front if on == 'f' else back, f_, X - .7 if on == 'f' else -X + .3)
        if not head: return low, [*g(slab(-1, 1.7, .36, 2.7, .05), 'f'), *g(slab(-1, 1.7, .36, 2.7, .05), 'r')]
        return low, [*g(poly([(-1, 1.72), (1.10, 1.72), (1.0, 2.80), (-1, 2.86)], .14), 'f'), *g(slab(-1, 1.7, .36, 2.7, .05), 'r'), Area('mask', front(slab(-1, 1.12, 1.12, 1.52, .08), X - .7), TRIM, lin('121316'), lift=-.006), Area('lamp', front(slab(.62, 1.30, 1.04, 1.40, .03), X - .7), HEAD, lift=.003, uv=(CELL['ledbar'], 1, 2, .60, 1.06, 1.29, 1.41)), Area('tail', front(slab(.62, 1.18, 1.04, 1.25, .02), X - .7), TAIL, lift=.003, uv=(CELL['ledbar'], 1, 2, .60, 1.06, 1.17, 1.26))]
    m = coach(L, w, 3.52, .80, wins, doors, X, more, sill=1.78, head=2.78, belt=1.45, noses=(1.2, .1) if head else (.3, .1), lean=.55 if head else 0, both_sides=True)
    liner(m, -X + .2, X - (1.35 if head else .2), 1.27, 1.06, 1.74, 2.83, 3.30, tone=(.20, .20, .18), doors=doors, both_=True, posts=between(sorted(wins + doors), -X + .2, X - (1.35 if head else .2))); coats = [lin(c) for c in ('6b2f2a', '23364a', '8a8375', '3c4a34', '17181c', 'a07a3a', '4c2f58')]; j = 0
    for x0, x1 in zip(xs[::2], xs[1::2]):
        if x1 - x0 < 1.0: continue
        for s in (1, -1):
            m.join(box((x1 - x0 - .1, .46, .10), ((x0 + x1) / 2, s * .98, 1.48), .02, CLOTH, lin('1f4a52')), wheel=ROOM); m.join(box((x1 - x0 - .1, .07, .5), ((x0 + x1) / 2, s * 1.20, 1.80), .02, CLOTH, lin('1f4a52')), wheel=ROOM)
            for k in range(int((x1 - x0) / .62)):
                j += 1
                if (j * 7) % 5 < 2: m.join(person((0, 0, 0), coats[j % 7], reach=(.24, .10), lean=2), (x0 + .4 + k * .62, s * 1.0, 1.55), turn(0, 0, -90 * s)); m.w[-1][:] = ROOM
    for a, b in doors: [m.join(tube([((a + b) / 2 + d, 0, 1.06), ((a + b) / 2 + d, 0, 3.28)], .018, 6, CHROME, STEEL), wheel=ROOM) for d in ((0,) if L < 1 else (-.5, .5))]
    for x in (-X * .66, X * .66):
        m.join(box((2.5, 1.5, .26), (x, 0, .56), .04, TRIM, DARK)); 
        for d in (-.85, .85): [m.join(lathe([(.42, -.06), (.42, .04), (.16, .05), (0, .06)], 18, at=(x + d, s * .74, .42), kind=METAL, color=GREY)) for s in (1, -1)]; [m.join(box((.36, .16, .26), (x + d, s * .92, .44), .04, TRIM, DARK)) for s in (1, -1)]
    [m.join(box((l, 2.0, .42), (x, 0, .72), .04, TRIM, lin('1a1b1e'))) for x, l in ((-.9, 1.7), (1.0, 1.5))]; [m.join(box((2.3, 1.7, .26), (x, 0, 3.58), .06, METAL, lin('6c7076'), taper=(.94, .9))) for x in (-X * .5, X * .38)]
    m.join(box((.16, .3, .22), (-X - .1, 0, .95), .03, TRIM, DARK)); m.join(box((.25, 1.0, 2.0), (-X - .06, 0, 2.05), .04, RUBBER, (.012, .012, .013)))
    if head: m.join(plate([(X - .585, -.78, 2.99), (X - .585, .78, 2.99), (X - .66, .78, 3.25), (X - .66, -.78, 3.25)], CELL['train'], SIGN)); m.join(box((.35, 2.1, .34), (X - .16, 0, .72), .08, TRIM, lin('1d1e21'))); m.join(dash(X - .30, 1.15, 1.72, .5, .4)); m.join(seat((X - 1.15, .3, 1.36), .5)); m.join(person((X - 1.2, .3, 1.44), lin('22405a'), reach=(.45, .24))); [m.join(plate([(X - 1.4, -a, z0), (X - 1.4, a, z0), (X - 1.4, b, z1), (X - 1.4, -b, z1)], None, INSIDE, lin('2a2b2f'))) for a, z0, b, z1 in ((1.25, 1.0, 1.25, 2.83), (1.25, 2.83, 1.03, 3.3))]; wipers(m, X - .06, 1.74, 1.0, (-.18, .3), (.1, -.6))
    else: m.join(box((.25, 1.0, 2.0), (X + .06, 0, 2.05), .04, RUBBER, (.012, .012, .013)))
    return m, dict(size=(L, 2.70, 3.72), axles=(X * .66, -X * .66), track=.74, r=.42, head=[(X, .83, 1.35)], tail=[(X, .83, 1.21)])
def train():
    """The end of a train of the elevated line, for either way."""
    return carriage(13.0, True)
def wagon():
    """What runs between the ends of a train."""
    return carriage(12.4, False)

def hull(m, L, w, top_, tone, rake=.9, low=-.28):
    """A boat's body: closed, with a sheer line that rises to both ends, planks along it and a deck a little below its rail."""
    X = L / 2; st = [(-X, .42, .20), (-X + .35, .66, .10), (-X * .5, .96, .02), (0, 1, 0), (X * .5, .94, .04), (X - .8, .62, .16), (X - .2, .24, .30), (X, .10, .36)]
    P = []; 
    for x, k, up in st: b = w / 2 * k; P.append((x, ring((b * .5, low + up * rake * .7), [(b * .82, low * .3 + up * .5), (b * .96, top_ * .5 + up * .7), (b, top_ + up)], (b * .4, top_ + up - .02, top_ + up - .02, 0))))
    m.join(lump(P, 1, TRIM, tone)); rail = [(x, w / 2 * k * .98, top_ + up + .02) for x, k, up in st]
    [m.join(tube([(x, s * y, z) for x, y, z in rail], .035, 7, SECOND, WHITE3)) for s in (1, -1)]; [m.join(tube([(x, s * (y + .012), z - .16) for x, y, z in rail], .022, 5, TRIM, DARK)) for s in (1, -1)]
    return rail

def sampan():
    """A small boat with a round roof of mats, a lantern, and somebody at the oar. The water stands at 0."""
    m = Mesh(); rail = hull(m, 6.4, 1.62, .34, lin('4a3524')); mat = lin('8a7348')
    for k in range(9): a = [(1.35 - .30 * k, .70 * math.cos(t), .36 + 1.02 * math.sin(t)) for t in np.linspace(0, math.pi, 13)]; m.join(tube(a, .022, 5, TRIM, lin('5a4426')))
    t = np.linspace(0, math.pi, 13)
    for i in range(12):
        c, d = t[i], t[i + 1]; q = [(1.4, .70 * math.cos(c), .36 + 1.02 * math.sin(c)), (1.4, .70 * math.cos(d), .36 + 1.02 * math.sin(d)), (-1.1, .70 * math.cos(d), .36 + 1.02 * math.sin(d)), (-1.1, .70 * math.cos(c), .36 + 1.02 * math.sin(c))]
        m.join(plate(q, None, TRIM, mat, both_=True)); m.join(plate(q[::-1], None, INSIDE, mat * .5))
    [m.join(box((.62, .5, .36), (x, y, .56), .03, PICTURE, WHITE3, uv={(1, 1): CELL['crate'], (1, -1): CELL['crate'], (0, 1): CELL['crate'], (0, -1): CELL['crate'], (2, 1): CELL['crate']})) for x, y in ((1.85, .1), (.6, -.3), (-.1, .32))]
    m.join(tube([(1.5, 0, 1.38), (1.75, 0, 1.52), (1.9, 0, 1.48)], .014, 5)); m.join(ball((.15, .15, .17), (1.9, 0, 1.26), 12, 8, SIGN, lin('ff7a2a'))); m.join(ball((.035, .035, .05), (1.9, 0, 1.44), 6, 5, TRIM, DARK))
    m.join(person((-1.95, .05, .62), lin('2c3a48'), reach=(.42, .3), lean=8)); m.join(box((.4, .9, .06), (-1.95, 0, .56), .015, TRIM, lin('5a4426'))); m.join(tube([(-1.55, .32, 1.16), (-2.6, .5, .62), (-3.9, .62, -.25)], .025, 6, TRIM, lin('6a5132')))
    [m.join(lathe([(.17, -.06), (.25, -.06), (.27, 0), (.25, .06), (.17, .06), (.17, -.06)], 14, axis=1, at=(x, s * .86, .24), kind=RUBBER, color=(.012, .012, .013))) for x in (.9, -.7) for s in (1, -1)]
    return m, dict(size=(6.4, 1.72, 1.55), axles=(1.6, -1.6), track=.6, r=.3, head=[(1.95, 0, 1.26)], tail=[(-3.0, 0, .6)])

def barge():
    """Brings goods by night: a flat steel boat with a wheelhouse. The water stands at 0."""
    m = Mesh(); hull(m, 11.4, 2.5, .52, lin('1f3034'), 1.0, -.35)
    m.join(box((1.7, 1.7, 1.45), (-3.9, 0, 1.18), .06, PAINT, WHITE3, taper=(.93, .92))); m.join(box((2.0, 1.95, .07), (-3.88, 0, 1.94), .03, TRIM, DARK))
    for p in ([(-3.075, -.66, 1.28), (-3.075, .66, 1.28), (-3.11, .64, 1.80), (-3.11, -.64, 1.80)], [(-4.55, -.868, 1.28), (-3.25, -.868, 1.28), (-3.27, -.835, 1.80), (-4.53, -.835, 1.80)], [(-3.25, .868, 1.28), (-4.55, .868, 1.28), (-4.53, .835, 1.80), (-3.27, .835, 1.80)]): m.join(plate(p, None, SIGN, lin('ffb45e') * .35))
    m.join(tube([(-4.4, .5, 1.95), (-4.4, .5, 2.34)], .02, 6)); m.join(ball((.05, .05, .06), (-4.4, .5, 2.36), 8, 6, SIGN, lin('fff0d0'))); m.join(ball((.06, .06, .06), (5.35, 0, 1.0), 8, 6, SIGN, lin('ffe0b0')))
    K = ('parcel', 'crate'); at = [(3.3, .35), (3.2, -.55), (2.2, .1), (1.2, -.45), (1.1, .5), (.1, 0), (-.9, .4), (-1.0, -.5), (-2.0, 0)]
    for j, (x, y) in enumerate(at):
        h = .5 + .13 * (j * 5 % 4); c = CELL[K[j % 2]]; m.join(box((.86, .78, h), (x, y, .52 + h / 2), .02, PICTURE, WHITE3, uv={(1, 1): c, (1, -1): c, (0, 1): c, (0, -1): c, (2, 1): CELL['crate']}))
        if j % 3 == 0: m.join(box((.7, .62, .4), (x + .05, y * .8, .72 + h), .02, PICTURE, WHITE3, uv={(1, 1): CELL['crate'], (1, -1): CELL['crate'], (0, 1): CELL['crate'], (0, -1): CELL['crate'], (2, 1): CELL['crate']}))
    m.join(lump([(1.7, ring8(.75, .55, 1.32, .1)), (1.2, ring8(.95, .54, 1.5, .14)), (.4, ring8(.95, .54, 1.45, .14)), (-.1, ring8(.75, .55, 1.25, .1))], 1, CLOTH, lin('2f5a4a')))
    [m.join(lathe([(.2, -.07), (.3, -.07), (.33, 0), (.3, .07), (.2, .07), (.2, -.07)], 14, axis=1, at=(x, s * 1.3, .34), kind=RUBBER, color=(.012, .012, .013))) for x in (3.2, 1.0, -1.2, -3.4) for s in (1, -1)]
    [m.join(tube([(x, s * 1.12, .55), (x, s * 1.12, .78)], .05, 8, METAL, GREY)) for x in (4.0, -5.0) for s in (1, -1)]
    return m, dict(size=(11.4, 2.7, 2.42), axles=(3, -3), track=.9, r=.3, head=[(5.4, 0, 1.0)], tail=[(-5.6, 0, 1.0)])

MAKE = {v.__name__: v for v in (koma, taxi, mono, pico, cargo, hauler, bus, scooter, tuk, porter, robot, skiff, lifter, train, wagon, sampan, barge,)}
def main():
    to = sys.argv[1]; names = sys.argv[2:] or list(MAKE)
    for name in names:
        m, facts = MAKE[name](); shade(m); x, y, _ = np.array(facts['size']) * .5
        # What stands on the road darkens it. Trains stand on rails, and some do not stand at all.
        if name not in ('skiff', 'lifter', 'train', 'wagon', 'sampan', 'barge'): P = m.whole()[0]; c, x, y = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 0].max() - P[:, 0].min()) * .62 + .1, (P[:, 1].max() - P[:, 1].min()) * .5 * (.95 if y > .6 else .8) + .16; m.join(plate([(c - x, -y, .02), (c + x, -y, .02), (c + x, y, .02), (c - x, y, .02)], (0, 0, 1, 1), SHADE))
        t, v, size = write(os.path.join(to, name + '.glb'), m, name, facts, name in ('bus', 'train', 'wagon')); print('%-10s %6d triangles %6d corners %4d KB' % (name, t, v, size // 1024), json.dumps(facts))
if __name__ == '__main__': main()
