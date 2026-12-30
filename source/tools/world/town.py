"""All houses of the city: one for each lot of the plan, in its own shape, and everything that hangs on them and stands before them.

    blood run tools/plan > plan.json; python3 tools/world/town.py ROOT plan.json BOXES.json [lot numbers ...]        needs numpy; pieces.py, scans.py and index.py have run

Neighbours share a file (packs/city/houses/house-NNN.glb) and its surfaces: the trim sheet, two kinds of wall, one sheet of signs, wares, and the glass that rooms are seen
through. What there are hundreds of (windows, balconies, air conditioners, washing, crates) is not in the files: demos/city_data.blood says where each stands, twelve letters
a place, and demos/houses.blood makes layers of them. The lamps of signs and shops are there too."""
import json, math, os, random, sys, glob
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city, kit
from city import Mass, Side, color, mul, mix, band, sides

calm = lambda c, k=.62: tuple(sum(c) / 3 * (1 - k) + v * k for v in c)
PLASTER = [calm(color(c)) for c in ('D8CDB4', 'C9A97C', 'B5674E', '8FA39A', 'A9B2B4', 'C8C2B2', '7F8F9C', 'B98D7A', 'D0B878', '9A8C7C', 'C4B4A4', '88987C')]
PAIRS = [('B5584A', 'D9CBB0'), ('9AA8A0', 'C9C2B0'), ('8E9AA8', 'B8B4A6'), ('C9A86A', 'D8D0BC'), ('6F8A86', 'C8C4B4'), ('B08A78', 'CFC6B8'), ('A8ACA8', 'C4C4BC'), ('7E8C78', 'C6BFA8'), ('A66A58', 'C9B8A2'), ('C2B59A', 'D6CDB8')]
TILES = [color(c) for c in ('D8D4CA', '9A8E80', '6E7880', 'A8584A', 'B8BCB8', '7A8A80', 'C8B89A')]
FEET = {'tiles': [(.5, .47, .42), (.26, .33, .3), (.6, .6, .58), (.42, .2, .16)], 'granite': [(.9, .88, .85)], 'dark': [(.9, .9, .9)], 'brick': [(.8, .8, .8)], 'concrete': [(.7, .7, .7)], 'plaster': [(.6, .56, .5)], 'paint': [(.42, .5, .46), (.5, .48, .44), (.55, .4, .34)]}
TRADE = {'Road': .95, 'Street': .85, 'Square': .9, 'Quay': .55, 'Alley': .42, 'Stairs': .3}

def simple(l, tol=.28):
    """The outline without corners nobody would build, and for each edge the way before it (0: a neighbour)."""
    P, K = [(q['x'], q['z']) for q in l['outline']], [s['way'] for s in l['sides']]
    while len(P) > 3:
        best = (tol, None)
        for i in range(len(P)):
            a, b, c = P[i - 1], P[i], P[(i + 1) % len(P)]
            if bool(K[i - 1]) != bool(K[i]): continue
            d = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / max(math.dist(a, c), 1e-6)
            if d < best[0]: best = (d, i)
        if best[1] is None: break
        i = best[1]
        if math.dist(P[i - 1], P[i]) > math.dist(P[i], P[(i + 1) % len(P)]): K[i] = K[i - 1]
        P.pop(i); k = K.pop(i); K[i - 1] = k or K[i - 1]
    if city.outline(P) is not P: n = len(P); P, K = P[::-1], [K[(n - 2 - i) % n] for i in range(n)]  # the way round that Side wants
    return P, K
def within(P, x, z):
    hit = False
    for i in range(len(P)):
        (a, b), (c, d) = P[i - 1], P[i]
        if (b > z) != (d > z) and x < (c - a) * (z - b) / (d - b) + a: hit = not hit
    return hit

class House(Mass):
    def deep(self, w, s0, s1):
        """How far in one can build behind this piece of wall without coming out on another side."""
        d = 0.
        while d < 3.6 and all(within(self.ground, *(lambda q: (q[0], q[2]))(w.at(s, 0, -d - .5))) for s in (s0, (s0 + s1) / 2, s1)): d += .3
        return d

def pipes(m, w, s, y0, y1, n=2):
    """Pipes along a wall, from pieces of three metres."""
    k = max(1, round((y1 - y0) / 3.)); h = (y1 - y0) / k
    for i in range(k): m.put('pipe-%d' % (3 if n > 1 else 1 + int(s * 7) % 2), w, s, y0 + i * h, 0, 0, h / 3.)
def wires(m, w, s0, s1, y, n):
    if s1 - s0 < 1.6: return
    k = max(1, round((s1 - s0) / 3.2)); h = (s1 - s0) / k
    for i in range(k): m.put('cable-%d' % n, w, s0 + (i + .5) * h, y, 0, 0, h / 3.2)
def steel_door(m, w, c, wall):
    t = m.r.choice(city.METALS); m.bar(w, c - .5, c + .5, 0, 2.12, 0, .05, 'slab', mul(wall, .7), 'b'); m.bar(w, c - .43, c + .43, .02, 2.05, .05, .07, 'painted', t, 'b'); m.bar(w, c + .3, c + .36, .95, 1.1, .07, .11, 'steel', (.7, .7, .7), 'b')
    if m.r.random() < .6: m.put('light-3', w, c, 2.2, .02); m.lamp(w, c, 2.45, .3, .05, .05, m.r.choice(('FFC27A', 'FFD9A0', 'DDEBFF')), 2.2, 7, (0, 0, 0), halo=.4)

def ground(m, w, H, wall, trade, kind):
    """The street floor of one side: shops where there is trade, else doors, gates, meters and pipes."""
    L = w.L; paint, tone = wall; street = kind in ('Road', 'Street', 'Square'); sign = (3.05, 3.85); top = 3.03
    if L < 2.5:
        m.wall(w, paint, 0, L, 0, H, 0, tone)
        if L > 1.3 and m.r.random() < .45: steel_door(m, w, L / 2, tone)
        elif L > .9: pipes(m, w, .25, 0, H, m.r.randint(1, 2)); m.r.random() < .4 and m.put('box-3', w, L * .6, 1.2)
        return
    pier = .36; n = max(1, round((L - pier) / m.r.uniform(3.2, 4.4))); each = (L - pier) / n; k = int(m.sheet[-1]) - 1; used = m.used; gate = m.r.randrange(n)
    m.wall(w, paint, 0, L, sign[1], H, 0, tone); m.wall(w, paint, 0, L, top, sign[1], -.02, mul(tone, .6))
    if street or m.r.random() < .5: wires(m, w, .1, L - .1, H - .15, m.r.randint(1, 3))
    for q in range(n + 1):
        a = q * each; m.wall(w, paint, a, a + pier, 0, top, .06, mul(tone, .85))
        for s, t in ((a, 0), (a + pier, 1)): z = [w.at(s, 0, -.2), w.at(s, 0, .06), w.at(s, top, .06), w.at(s, top, -.2)]; m.quad(paint, z if not t else [z[1], z[0], z[3], z[2]], [(0, 0), (.26 / city.METRES[paint], 0), (.26 / city.METRES[paint], -top / city.METRES[paint]), (0, -top / city.METRES[paint])], mul(tone, .7))
        if m.r.random() < .3: pipes(m, w, a + .1, 0, top + .4, 1)
        if m.r.random() < .3: c = a + pier * .5; y = m.r.uniform(1.1, 1.7); m.picture(w, 'P%d' % m.r.randint(0, 3), c - .15, c + .15, y, y + .3, .067)
    for q in range(n):
        s0, s1 = q * each + pier, (q + 1) * each
        if m.doors < 1 and (q == gate) and s1 - s0 > 1.2:
            m.doors += 1; e = s0 + 1.15
            if m.deep(w, s0, e) < 2.4: steel_door(m, w, s0 + .58, tone); m.wall(w, paint, s0, e, 0, 2.6, 0, tone)
            else: city.doorway(m, w, s0, e, 2.6, wall, 'bare'); m.put('door-%d' % m.r.randint(1, 4), w, s0 + .575, 0)
            m.wall(w, paint, s0, e, 2.6, top, 0, mul(tone, .75))
            if s1 - e < 1.7: m.wall(w, paint, e, s1, 0, top, 0, tone); continue
            m.bar(w, e, e + .1, 0, top, -.1, .04, 'slab', (.5, .5, .5), 'b'); s0 = e + .1
        if m.r.random() < trade:
            i = m.r.choice([x for x in range(12) if x not in used] or list(range(12))); used.add(i); food = i in city.FOODS[k]; dice = m.r.random(); kind_ = ('glass' if dice < .7 else 'shut') if city.GOODS[k][i] == '-' else 'open' if dice < .5 else 'glass' if dice < .78 else 'shut'
            city.shop(m, w, s0, s1, top, i, kind_, wall, food)
            if kind_ != 'shut' or m.r.random() < .5: city.fascia(m, w, s0 - .12, s1 + .12, sign[0], sign[1], i, m.r.uniform(.16, .3))
            if kind_ != 'shut' and street and m.r.random() < .5: city.awning(m, w, s0 - .1, s1 + .1, sign[0] + .02, m.r.uniform(.9, 1.3), 'C%d' % m.r.randint(0, 1))
            elif m.r.random() < .4: m.plate(w, s0 - .2, s1 + .2, sign[1] + .35, 0, sign[1] + .1, m.r.uniform(.5, .9), 'ribs', m.r.choice(city.METALS))
            if kind_ != 'shut': m.dress.setdefault('front', []).append((*w.at((s0 + s1) / 2, 0, .05), round(w.turn, 1), round(s1 - s0, 2), 'food' if food else 'shop', street))
        else:
            dice = m.r.random()
            if dice < .4: city.shop(m, w, s0, s1, top, 0, 'shut', wall, False); continue
            m.wall(w, paint, s0, s1, 0, top, 0, tone); c = (s0 + s1) / 2
            if dice < .7: steel_door(m, w, s0 + .6, tone); m.r.random() < .6 and m.put('win-1a', w, min(s1 - .6, c + .7), 1.15)
            elif dice < .85: m.put(m.r.choice(('win-2b', 'win-2d')), w, c, 1.1)
            else: m.put('box-3', w, c - .4, 1.1); m.put('box-3', w, c + .2, 1.1); m.picture(w, 'P%d' % m.r.randint(0, 3), c - .2, c + .25, 1.8, 2.25, .01)
            if m.r.random() < .35: m.dress.setdefault('front', []).append((*w.at(c, 0, .05), round(w.turn, 1), round(s1 - s0, 2), 'back', street))

def storeys(m, w, base, floors, high, style, paint, A, B, kind):
    """What is above: a band of wall for each floor, and before it windows and all that has been added to them."""
    L, r = w.L, m.r; top = base + floors * high; street = kind in ('Road', 'Street', 'Square', 'Quay')
    if style == 'glass':
        for f in range(floors):
            y = base + f * high; m.flat(w, paint, 0, L, y, y + .95, 0, A if f % 2 else B); m.flat(w, paint, 0, L, y + 3., y + high, 0, A); m.flat(w, 'trim', 0, .3, y + .95, y + 3., 0, mul(A, .8)); m.flat(w, 'trim', L - .3, L, y + .95, y + 3., 0, mul(A, .8))
            if L > 1.6:
                m.rooms(w, .3, L - .3, y + .95, y + 3., -.0, (.04, max(1, round(L / 5)) - .04), (f + 1.08, f + 1.92), 0. if r.random() < .25 else 1., r.choice((.5, .5, 1., 0.))); t = m.frame
                m.bar(w, .3, L - .3, y + 2.4, y + 2.46, 0, .04, 'frame', t, 'blrtu')
            m.bar(w, 0, L, y - .05, y + .07, 0, .06, 'slab', mul(A, .75), 'blr')
            if street and L > 3.5 and r.random() < .35: S = min(L - .6, 4.); city.fascia(m, w, .3, .3 + S, y + .15, y + .15 + S * 192 / 1024, r.randrange(12), .16)
        n = max(2, round((L - .6) / 1.5))
        for k in range(n + 1 if L > 1.6 else 0): c = .3 + (L - .66) * k / n; m.bar(w, c, c + .06, base, top, 0, .09, 'frame', m.frame, 'btu')
        return
    bays = max(1, round(L / 3.05)); each = L / bays; plan = [r.choice({'flats': ('win-2', 'win-2', 'win-3', 'bay', 'balcony', 'win-1'), 'shop': ('tall',), 'works': ('works', 'works', 'win-2')}[style]) for _ in range(bays)]
    for f in range(floors):
        y = base + f * high; m.flat(w, paint, 0, L, y, y + high, 0, B if f % 2 and style == 'flats' else A)
        if L > 1.: m.bar(w, 0, L, y - .09, y + .09, 0, .08, 'slab', mix(mul(A, .8), (.6, .58, .55), .5), 'blr')
        if each < 1.45: continue
        for k in range(bays):
            c = (k + .5) * each; kind_ = plan[k]; dice = r.random()
            if style == 'shop':
                n = 1 if each < 2. else 2 if each < 3.6 else 2
                for q in range(n): m.put('tall-%d' % m.wood, w, c + (q - (n - 1) / 2) * each / n * .98, y + .72, size=min(1., each / n / 1.74))
                if dice < .12: m.put(r.choice(('ac-box', 'ac-1', 'ac-2')), w, c, y + .05)
                elif dice < .22: m.put('rod-%d' % r.randint(1, 3), w, c, y + .7)
                continue
            if each < 2.15: kind_ = 'win-1'
            elif each < 2.75 and kind_ in ('bay', 'balcony', 'win-3', 'works'): kind_ = 'win-2'
            if kind_ in ('bay', 'balcony') and (f == 0 and dice < .5 or dice < .2 or not street and kind_ == 'balcony' and m.narrow): kind_ = 'win-2'
            elif kind_ == 'win-2' and dice > .9 and each > 2.75 and not m.narrow: kind_ = 'bay'
            if kind_ == 'bay': m.put('bay-%d' % r.choice(m.bays), w, c, y + .2); dice < .5 and m.put('ac-box', w, c + r.uniform(-.7, .7), y + .22, .7); continue
            if kind_ == 'balcony':
                m.put('balcony-%d' % m.cage, w, c, y + .12); dice < .6 and m.put('washing-%d' % r.randint(1, 3), w, c, y + 2.2, .5); dice > .55 and m.put('plant-%d' % r.randint(1, 2), w, c - .8, y + .14, .45); continue
            if kind_ == 'works': m.put('works-%d' % (m.pane % 2 + 1), w, c, y + .75); continue
            many = {'win-1': 'ab', 'win-2': 'abcd', 'win-3': 'ab'}[kind_]; m.put(kind_ + many[m.pane % len(many)] if r.random() < .75 else kind_ + r.choice(many), w, c - (.25 if kind_ != 'win-1' and each > 2.7 else 0), y + .95)
            if kind_ != 'win-1' and each > 2.7 and dice < .6: m.put(r.choice(('ac-box', 'ac-box', 'ac-1', 'ac-2')), w, c + 1.15, y + r.uniform(.7, 1.3))
            elif kind_ == 'win-1' and dice < .25: m.put('ac-box', w, c, y + .25)
            if kind_ == 'win-2' and r.random() < .3: m.put('eave-%d' % r.randint(1, 3), w, c - .2, y + 2.6)
            if kind_ != 'win-1' and r.random() < .2: m.put('rod-%d' % r.randint(1, 3), w, c - .2, y + .75)
    for k in range(bays + 1):
        if r.random() < .3 and L > 1: pipes(m, w, min(max(k * each - .1, .1), L - .3), base, top, 1)

def blank(m, w, y0, y1, paint, tone, floors, base, high):
    """Where a neighbour stands or stood: bare wall, now and then a small window, pipes."""
    m.flat(w, paint, 0, w.L, y0, y1, 0, mul(tone, .72))
    if not floors or w.L < 3.5: return
    for f in range(floors):
        if m.r.random() < .3: m.put('win-1a', w, w.L * m.r.choice((.3, .3, .7)), base + f * high + 1.1); m.r.random() < .4 and m.put('ac-box', w, w.L * .5, base + f * high + .8)
    if m.r.random() < .5: pipes(m, w, w.L * .85, y0, y1, 2)

def crown(m, points, kinds, y, paint, tone, floors):
    """The roof: parapet, a hut for the stairs, tanks, aerials, plants, somebody's shed."""
    r = m.r; high = r.choice((.5, .9, 1.1)); city.lid(m, points, y, paint, (.3, .29, .28)); ws = sides(points, kinds); inner = city.moved(points, [-.18] * len(points))
    for i, w in enumerate(ws):
        a, b = inner[i], inner[(i + 1) % len(inner)]; m.flat(w, paint, 0, w.L, y, y + high, 0, tone)
        if math.dist(a, b) < .05: continue
        q = Side(b, a); m.flat(q, paint, 0, q.L, y, y + high, 0, mul(tone, .6)); p = [w.at(0, y + high, .04), w.at(w.L, y + high, .04), (b[0], y + high, b[1]), (a[0], y + high, a[1])]; m.quad('trim', p, band('slab', w.run, w.run + w.L, .22), (.6, .58, .55))
    long = max(ws, key=lambda w: w.L); area = abs(sum(points[i - 1][0] * points[i][1] - points[i][0] * points[i - 1][1] for i in range(len(points)))) / 2; cx, cz = sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
    def spot(edge):
        for _ in range(12):
            a = r.random() * 6.283; d = r.random() ** .5 * math.sqrt(area) * .6; x, z = cx + math.cos(a) * d, cz + math.sin(a) * d
            if all(within(points, x + math.cos(t) * edge, z + math.sin(t) * edge) for t in (0, 1.05, 2.1, 3.14, 4.2, 5.24)) and all(math.dist((x, z), q[:2]) > edge + q[2] for q in taken): taken.append((x, z, edge)); return x, z
        return None
    taken = []; t, o = long.t, long.o; put = lambda k, s, up=0., turn=None, size=1.: m.dress.setdefault(k, []).append((s[0], y + up, s[1], round((long.turn + (r.choice((0, 90, 180, 270)) if turn is None else turn)) % 360, 1), size))
    s = spot(1.9) if area > 34 else None
    if s:
        a, b, h = r.uniform(2.1, 3.), r.uniform(1.8, 2.4), 2.45; c = [(s[0] + t[0] * p * a / 2 + o[0] * q * b / 2, s[1] + t[1] * p * a / 2 + o[1] * q * b / 2) for p, q in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; c = city.outline(c); vs = sides(c, ['roof'] * 4)
        for w in vs: m.flat(w, paint, 0, w.L, y, y + h, 0, mul(tone, .9)); m.bar(w, -.1, w.L + .1, y + h - .14, y + h, 0, .1, 'slab', (.55, .53, .5), 'b')
        city.lid(m, c, y + h, paint, (.28, .27, .26)); m.bar(vs[0], .4, 1.2, y, y + 2., 0, .04, 'painted', m.r.choice(city.METALS), 'b')
        if r.random() < .55: m.dress.setdefault('tank', []).append((s[0], y + h, s[1], round(long.turn, 1), .85))
        if r.random() < .5: put('antenna', s, h, r.uniform(0, 360))
    for k, chance, edge in (('shed', .3 if area > 60 else 0, 1.9), ('tank', .3, 1.1), ('dish', .35, .6), ('dish', .3, .6), ('antenna', .4, .3), ('plant-2', .35, .5), ('planter-1', .3, .6), ('planter-2', .2, .8), ('ac-2', .4, .7), ('duct-1', .3 if area > 50 else 0, 1.), ('ladder', .06, .5), ('crate-4', .1, .7), ('chair-1', .15, .5), ('rail', 0, 1)):
        if r.random() < chance and (s := spot(edge)): put(k, s, 0., None if k not in ('dish', 'antenna') else r.uniform(0, 360))
    if r.random() < .25 and (s := spot(1.4)): put('washing-%d' % r.randint(1, 3), s, 1.75)

def tower(m, P, K, l, ways):
    """Glass and steel up to 60 floors: a foot of stone, bands or fins all the way, a crown that is lit."""
    r = m.r; tall = l['tall']; foot_ = 9.; paint = m.skins[1]; tone = r.choice(FEET[paint]); steel = r.choice(((.16, .18, .2), (.3, .31, .32), (.1, .12, .14), (.36, .3, .24))); high = 3.9; n = int((tall - foot_ - 3) / high); fins = r.random() < .5; back = 0
    ws = sides(P, K)
    for w in ws:
        m.wall(w, paint, 0, w.L, -m.low, 0, 0, mul(tone, .6))
        if K[w.i] and w.L > 4: ground(m, w, 4.6, (paint, tone), .7, ways[w.lane]['kind']); m.rooms(w, .3, w.L - .3, 4.8, foot_ - .5, .0, (.02, max(1, round(w.L / 6)) - .02), (.05, .95), 1., .5); m.flat(w, paint, 0, w.L, 4.6, 4.8, 0, tone); m.flat(w, paint, 0, .3, 4.8, foot_ - .5, 0, tone); m.flat(w, paint, w.L - .3, w.L, 4.8, foot_ - .5, 0, tone); m.bar(w, 0, w.L, foot_ - .5, foot_, 0, .35, 'steel', steel, 'b', .02)
        else: m.flat(w, paint, 0, w.L, 0, foot_, 0, tone)
    Q = city.moved(P, [-r.uniform(.3, .8)] * len(P)); y0 = foot_; stage = [n] if r.random() < .5 or n < 14 else [int(n * r.uniform(.55, .75))]; stage += [n - stage[0]] if len(stage) == 1 and stage[0] < n else []
    city.lid(m, P, foot_, paint, (.3, .3, .3))
    f0 = 0
    for part, many in enumerate(stage):
        if part: Q = city.moved(Q, [-r.uniform(1., 2.2)] * len(Q))
        for w in sides(Q, K):
            y1 = y0 + many * high; u = max(1, round(w.L / 5.5)); m.rooms(w, 0, w.L, y0, y1, 0, (.0, u), (f0 + 1, f0 + many + 1), .75, .5)
            for f in range(many): m.bar(w, 0, w.L, y0 + f * high - .3, y0 + f * high + .3, 0, .1, 'painted', steel, 'blr')
            k = max(2, round(w.L / (1.6 if fins else 5)))
            for q in range(k + 1): c = (w.L - .12) * q / k; m.bar(w, c, c + .12, y0, y1, 0, .32 if fins else .16, 'painted', steel, 'btu')
        y0 += many * high; f0 += many; city.lid(m, Q, y0, paint, (.25, .25, .26))
    for w in sides(Q, K): m.flat(w, 'trim', 0, w.L, y0, y0 + 2.6, 0, steel, band('ribs', 0, w.L, .95)); w.L > 4 and m.lamp(w, w.L / 2, y0 - 1, .4, w.L, .1, 'C8DCFF', 1.5, 12, (0, 1, .2), halo=0)
    city.lid(m, Q, y0 + 2.6, paint, (.2, .2, .2)); c = (sum(p[0] for p in Q) / len(Q), sum(p[1] for p in Q) / len(Q)); [m.dress.setdefault(k, []).append((c[0] + dx, y0 + 2.6, c[1] + dz, r.uniform(0, 360), s)) for k, dx, dz, s in (('antenna', 0, 0, 3.), ('antenna', 2, 1.5, 2.), ('dish', -2, 1, 1.8), ('duct-1', 1, -2, 1.7))]

def build(job):
    l, ways, skins, sheet = job; P, K = simple(l); r = random.Random(l['seed'] * 7 + l['id'])
    if len(P) < 3: return None
    m = House(l['seed'] * 7 + l['id'], sheet); m.ground, m.skins, m.used, m.doors, m.low = P, skins, set(), 0, l['ground'] - l['low'] + 1.2; m.frame, m.wood, m.bays, m.cage, m.pane = r.choice(city.FRAMES), r.randint(1, 3), r.sample(range(1, 6), 2), r.randint(1, 3), r.randint(0, 3)
    kinds = [ways[k]['kind'] if k else '' for k in K]; edges = sides(P, ['street' if k else 'side' for k in K])
    for i, w in enumerate(edges): w.i, w.lane = i, K[i]
    walled = city.sides
    if l['use_'] == 'Yard':
        for w in edges:
            m.wall(w, skins[1], 0, w.L, -m.low, 2.1, 0, mul(FEET[skins[1]][0], .8)); q = Side(w.b, w.a); m.wall(q, skins[1], 0, w.L, 0, 2.1, .16, mul(FEET[skins[1]][0], .7))
        city.lid(m, P, 0, skins[1], (.3, .3, .28))
    elif l['use_'] == 'Tower':
        import types; old = city.sides
        def named(points, ks, looks=None):
            out = old(points, ks, looks)
            for i, w in enumerate(out): w.i, w.lane = i, K[i] if i < len(K) else 0
            return out
        globals()['sides'] = named; tower(m, P, K, l, ways); globals()['sides'] = old
    else:
        n = max(1, l['floors'] - 1); base = 4.2 if l['tall'] > 6.5 else 3.95; high = (l['tall'] - base) / n
        while high < 2.75 and n > 1: n -= 1; high = (l['tall'] - base) / n
        if l['tall'] < 6.4: n = 0; base = max(l['tall'], 3.95)
        front = any(k in ('Road', 'Street', 'Square') for k in kinds); use = l['use_']; style = 'works' if use == 'Workshop' else 'shop' if n <= 3 and r.random() < .55 else 'glass' if front and n >= 4 and r.random() < .3 else 'flats'
        if style == 'glass' and high < 3.15: n = max(1, int((l['tall'] - base) / 3.4)); high = (l['tall'] - base) / n
        paint = skins[0]; A, B = (calm(color(c)) for c in r.choice(PAIRS)); 
        if style != 'flats' or r.random() < .45: A = B = r.choice(TILES if paint == 'tiles' else PLASTER)
        if paint in ('brick', 'concrete', 'dark', 'granite'): A = B = mul((1, 1, 1), r.uniform(.7, 1.))
        foot_ = (skins[1], r.choice(FEET[skins[1]])) if r.random() < .75 else (paint, mul(A, .8)); m.narrow = not front; over = r.choice((0, 0, .5, .8)) if front and style == 'flats' and n > 3 else 0.
        up_ = city.moved(P, [over if k in ('Road', 'Street', 'Square') and w.L > 3 else 0. for k, w in zip(kinds, edges)]) if over else P
        for w, k in zip(edges, kinds):
            m.wall(w, foot_[0], 0, w.L, -m.low, 0, 0, mul(foot_[1], .55))
            if k: ground(m, w, base, foot_, TRADE.get(k, .3) * (1.1 if use in ('Food', 'Shop') else .8), k)
            else: blank(m, w, 0, base, foot_[0], foot_[1], 0, 0, 0)
        if over: city.lid(m, up_, base, paint, (.42, .4, .38), False)
        hw = sides(up_, ['street' if k else 'side' for k in K])
        for w, k in zip(hw, kinds):
            if n == 0: break
            if k: storeys(m, w, base, n, high, style, paint, A, B, k)
            else: blank(m, w, base, base + n * high, paint, A, n, base, high)
            if k and w.L > 3 and r.random() < (.8 if k in ('Road', 'Street', 'Square') else .3 if k in ('Alley', 'Quay') else .1):
                for q in range(max(1, int(w.L / 7))):
                    i = r.randrange(6); room = 4 if k == 'Road' or k == 'Street' else 1; long = r.uniform(1.8, 2.8) if room == 1 else r.uniform(2.4, 4.2); y = base + r.uniform(.1, 1.2); long = min(long, max(1.2, n * high - 1.4)); lit = r.random() < .75
                    city.hanging(m, w, min(w.L - .3, r.uniform(.4, 1.4) + q * 7), y, y + long, 'V%d' % i, city.TALLS[int(m.sheet[-1]) - 1][i] if lit else '', long * 192 / 896, .2)
            if style == 'glass' and k in ('Road', 'Street') and w.L > 4.5:
                y = base + .3
                order, many = r.sample(range(4), 4), 0
                while y < base + n * high - 1.2 and many < 4: cell = 'B%d' % order[many]; many += 1; city.hanging(m, w, w.L - .2, y, y + 1., cell, 'F4F0E0' if r.random() < .6 else '', .96, .15); y += 1.12
        crown(m, up_, ['street'] * len(up_), base + n * high, paint, mul(A, .85), n)
    city.aged(m, 1., .4 if l['use_'] != 'Tower' else 1.2, 2.4)
    up = l['ground']; faces = {k: [tuple(((c[0][0], c[0][1] + up, c[0][2]), *c[1:]) for c in t) for t in f] for k, f in m.faces.items()}
    return l['id'], faces, {k: [(v[0], v[1] + up, *v[2:]) for v in q] for k, q in m.dress.items()}, [{**a, 'at': [a['at'][0], a['at'][1] + up, a['at'][2]]} for a in m.lamps]

def litter(fronts, put, shine):
    """What stands before shops and back doors."""
    for x, y, z, turn, wide, kind, street in fronts:
        r = random.Random(int(x * 131 + z * 977)); a = math.radians(turn); o, t = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a)); at = lambda s, d: (x + t[0] * s + o[0] * d, y, z + t[1] * s + o[1] * d); h = wide / 2; far = 1. if street else .55
        if kind == 'food' and r.random() < .8:
            s = r.uniform(-h * .5, h * .5); d = r.uniform(.75, 1.1) * (1 if street else .7); put(r.choice(('table-1', 'table-2')), *at(s, d), turn + r.choice((0, 90)))
            for g in range(r.randint(1, 3)): put(r.choice(('stool-1', 'stool-2', 'stool-2', 'chair-1')), *at(s + (-1) ** g * r.uniform(.55, .8), d + r.uniform(-.25, .25)), r.uniform(0, 360))
            if r.random() < .3: put('gas-1', *at(h - .1, .35), r.uniform(0, 360))
        for q in range(r.choice((0, 1, 2, 3)) if kind != 'back' else r.choice((1, 2))):
            s = r.choice((-1, 1)) * r.uniform(h * .6, h); k = r.choice(('crate-1', 'crate-2', 'crate-5', 'crate-6', 'carton', 'crate-4', 'carton')); p = at(s, r.uniform(.22, .5)); g = turn + r.uniform(-14, 14); put(k, *p, g)
            for c in range(r.randint(0, 3) if k in ('crate-1', 'crate-2', 'crate-5', 'crate-6') else 0): put(k, p[0], p[1] + .272 * (c + 1), p[2], g + r.uniform(-6, 6))
        if street and r.random() < .3: put('board-1', *at(r.uniform(-h, h), r.uniform(1., 1.4)), turn + r.uniform(-25, 25), .75)
        if r.random() < (.35 if kind != 'back' else .8): put(r.choice(('bag-1', 'bin-1', 'bin-2', 'sacks-1', 'sack-2', 'bag-1', 'tyre' if kind == 'back' else 'bag-1')), *at(r.choice((-1, 1)) * h * .9, r.uniform(.35, .6)), r.uniform(0, 360))
        if kind != 'back' and r.random() < .35: put(r.choice(('plant-1', 'plant-2', 'planter-1')), *at(r.choice((-1, 1)) * h * .95, .35), turn)
        if kind != 'food' and r.random() < .16: k = r.randint(1, 3); p = at(-h - .1, .78); put('vending-%d' % k, *p, turn); shine(p[0] + o[0] * .06, y + 1.25, p[2] + o[1] * .06, turn, .9, .9, 'F0F6FF', 1.1, 5)

LETTERS = '-0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_abcdefghijklmnopqrstuvwxyz'
def letters(v, n): return ''.join(LETTERS[(v >> (6 * k)) & 63] for k in range(n))

def far(outlines):
    """The city beyond: blocks of windows, one shape for all of them."""
    m = House(5, 1); m.ground = []
    for low, tall, P in outlines:
        P = city.outline(P); tone = mul(m.r.choice(TILES), .5); big = tall > 60; chance = m.r.choice((.3, .45, .6)); flat = .5 if big else 0.
        for w in sides(P, ['street'] * len(P)): u = m.r.randint(0, 60); m.flat(w, 'paint', 0, w.L, -30, 0, 0, mul(tone, .35)); m.rooms(w, 0, w.L, 0, tall - 2, 0, (u, u + max(1, round(w.L / 4))), (0, max(1, round((tall - 2) / 3.6))), chance, flat); m.flat(w, 'paint', 0, w.L, tall - 2, tall, 0, tone)
        city.lid(m, P, tall, 'paint', mul(tone, .6))
    for x in range(-6, 6):  # the ground between them, left out under the quarter
        for z in range(-6, 6):
            if not (-2 <= x <= 1 and -2 <= z <= 1): city.lid(m, city.outline([(x * 220 + a, z * 220 + b) for a, b in ((0, 0), (220, 0), (220, 220), (0, 220))]), -1.5, 'paint', (.05, .05, .055))
    return m.faces

if __name__ == '__main__':
    root, plan, boxes, only = sys.argv[1], json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), set(map(int, sys.argv[4:])); out = os.path.join(root, 'packs/city/houses'); ways = {w['id']: w for w in plan['ways']}
    lots = [l for l in plan['lots'] if l['use_'] != 'Gap' and l['tall'] > 0 and (not only or l['id'] in only)]
    # Neighbours into one file: along a curve that fills the map, cut where a jump would be long.
    mid = {l['id']: (sum(p['x'] for p in l['outline']) / len(l['outline']), sum(p['z'] for p in l['outline']) / len(l['outline'])) for l in lots}; left = dict(mid); groups = []
    while left:
        i = min(left, key=lambda k: (left[k][0] + left[k][1], k)); g = [i]; c = left.pop(i)
        while len(g) < 5 and left:
            j = min(left, key=lambda k: math.dist(left[k], c)); d = math.dist(left[j], c)
            if d > 17: break
            g.append(j); left.pop(j); c = tuple(sum(mid[k][q] for k in g) / len(g) for q in (0, 1))
        groups.append(g)
    while len(groups) > 285:  # the smallest go to who is nearest
        g = min(groups, key=len); groups.remove(g); c = mid[g[0]]; min((h for h in groups if len(h) < 8), key=lambda h: math.dist(mid[h[0]], c)).extend(g)
    by = {l['id']: l for l in lots}; r = random.Random(3); jobs = []
    for q, g in enumerate(groups):
        works = sum(by[i]['use_'] == 'Workshop' for i in g) * 2 > len(g); skins = (r.choice(('brick', 'concrete', 'paint')) if works else r.choice(('paint', 'paint', 'paint', 'tiles', 'tiles', 'plaster') if q % 2 else ('paint', 'tiles')), r.choice(('tiles', 'granite', 'dark', 'paint', 'concrete' if works else 'tiles'))); sheet = q % 4 + 1
        for i in g: jobs.append((by[i], ways, skins, sheet))
    with ProcessPoolExecutor(6) as pool: done = {d[0]: d[1:] for d in pool.map(build, jobs, chunksize=4) if d}
    for f in glob.glob(out + '/house-[0-9]*.glb'): os.remove(f)
    dress, lamps, stands, tris = {}, [], [], []; looks = city.looks
    writes = []
    for q, g in enumerate(groups):
        faces = {}
        for i in g:
            if i not in done: continue
            f, d, a = done[i]; tris.append((sum(map(len, f.values())), i)); lamps += a
            for k, v in f.items(): faces.setdefault(k, []).extend(v)
            for k, v in d.items(): dress.setdefault(k, []).extend(v)
        if faces: writes.append(('house-%03d' % (q + 1), faces, q))
    beyond = os.path.join(os.path.dirname(sys.argv[2]), 'far.json')
    if os.path.exists(beyond): writes.append(('house-far', far(json.load(open(beyond))), 0))
    with ProcessPoolExecutor(6) as pool: rows = list(pool.map(city.pack, [(os.path.join(out, n + '.glb'), f, q) for n, f, q in writes], chunksize=4))
    for (n, f, q), (b, t, kinds) in zip(writes, rows): stands.append((n, b))
    put = lambda k, x, y, z, turn, size=1.: dress.setdefault(k, []).append((x, y, z, turn, size))
    shine = lambda x, y, z, turn, wide, high, tone, power, reach: lamps.append(dict(at=[x, y, z], way=[math.sin(math.radians(turn)), 0, math.cos(math.radians(turn))], size=[wide, high], color=tone, power=power, reach=reach, halo=0))
    litter(dress.pop('front', []), put, shine)
    def place(k, v):
        b = boxes[k]; x, y, z, turn, size = v; a = math.radians(turn); mx, mz = (b[0] + b[3]) / 2 * size, (b[2] + b[5]) / 2 * size; x, y, z = x + mx * math.cos(a) + mz * math.sin(a), y + b[1] * size, z - mx * math.sin(a) + mz * math.cos(a)
        return letters(round(x * 100) + 131072, 3) + letters(round(y * 100) + 2000, 3) + letters(round(z * 100) + 131072, 3) + letters(round(turn * 10) % 3600, 2) + letters(max(0, min(63, round(size * 20))), 1)
    hexs = sorted({l['color'] for l in lamps}); lamp = lambda l: '%.1f %.1f %.1f %.2g %.2g %.2g %.2g %.2g %s %.2g %.2g 0 %.2g' % (*l['at'], *(l['way']), *l['size'], l['color'], l['power'], l['reach'], l['halo'])
    walls = ['%.1f %.1f ' % (l['low'] - 1, l['ground'] + l['tall']) + ' '.join('%.1f %.1f' % p for p in simple(l)[0]) for l in lots if l['use_'] != 'Yard']
    with open(os.path.join(root, 'demos/city_data.blood'), 'w') as f:
        f.write('/// Written by tools/world/town.py: where the houses of the city stand and what hangs on them, for demos/houses.blood.\nnamespace demos\n\n/// File, and the middle and foot of its box.\npriv fn town_houses() -> Vec<(str, f64, f64, f64)> { [' + ', '.join('("%s", %.3f, %.3f, %.3f)' % (n, (b[0] + b[3]) / 2, b[1], (b[2] + b[5]) / 2) for n, b in stands) + '] }\n/// Piece, and twelve letters for each place: x, y, z in centimetres, turn in tenths of a degree, size in twentieths.\npriv fn town_places() -> Vec<(str, str)> { [\n' + ''.join('    ("%s", "%s"),\n' % (k, ''.join(place(k, v) for v in dress[k])) for k in sorted(dress)) + '] }\n/// The lamps of signs and shops, as a layer "lamps" has them.\npriv const TOWN_LAMPS: str = "' + ';'.join(map(lamp, lamps)) + '"\n')
    tris.sort(); T = sum(t for t, _ in tris); size = sum(os.path.getsize(os.path.join(out, n + '.glb')) for n, *_ in writes)
    print(len(done), 'houses in', len(writes), 'files,', T, 'triangles', size // 1024, 'KB; each', [tris[int(len(tris) * q)][0] for q in (.1, .5, .9, .999)], '; places', sum(map(len, dress.values())), 'of', len(dress), 'kinds; lamps', len(lamps)); print({k: len(v) for k, v in dress.items()})
