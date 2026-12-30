"""One street corner in full: three houses, their shops and all that stands before them. For looking hard at; the scene is demos/corner.blood.

    python3 tools/world/corner.py ROOT BOXES.json        (first houses, then index.py, then again with 'places')"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city
from city import color
root, boxes = sys.argv[1], sys.argv[2]; out = os.path.join(root, 'packs/city/houses')
S, N = 'street', 'side'
HOUSES = [
    ('house-c1', lambda: city.flats(5, [((-2.6, -6.2), S), ((-9.4, -21.5), N), ((-23., -17.5), 'back'), ((-20.5, -6.2), S)], 7, 1, cut=(0,), colours=(color('B5584A'), color('D9CBB0')))),
    ('house-c2', lambda: city.shophouse(9, [((-30., -6.6), S), ((-20.6, -6.2), N), ((-23.1, -17.5), N), ((-31.5, -17.), N)], 3, 2)),
    ('house-c3', lambda: city.pencil(12, [((6.4, -6.2), S), ((15.2, -6.0), N), ((14.6, -18.), N), ((-.2, -20.), S)], 10, 3)),
    ('house-c4', lambda: city.flats(23, [((15.4, -6.0), S), ((33., -5.0), N), ((32., -18.), 'back'), ((14.8, -18.), N)], 9, 4, colours=(color('9AA8A0'), color('C9C2B0')), foot_wall=('tiles', (.6, .62, .6)))),
    ('house-c5', lambda: city.pencil(31, [((-39., -7.4), S), ((-30.2, -6.6), N), ((-31.7, -17.), N), ((-39.5, -18.), N)], 7, 1, colour=color('A8584A'))),
    ('house-c6', lambda: city.flats(41, [((-10.6, -23.8), S), ((-15., -34.), 'back'), ((-28., -30.), N), ((-23.5, -18.), N)], 10, 2, colours=(color('8E9AA8'), color('B8B4A6')))),
    ('house-c7', lambda: city.flats(52, [((14., 6.2), S), ((-9., 6.4), N), ((-9.5, 18.), 'back'), ((15., 18.), N)], 6, 3, colours=(color('C9A86A'), color('D8D0BC')))),
]
seen = json.load(open(boxes)) if os.path.exists(boxes) else {}
dress, lamps, stands, walls = {}, [], [], []
for name, make in HOUSES:
    m = make(); walls.append((m.ground, max(c[0][1] for f in m.faces.values() for t in f for c in t) - 2.)); city.aged(m); b, n = city.save(m, os.path.join(out, name + '.glb')); print(name, b, n, {k: len(v) for k, v in m.faces.items()}, len(m.lamps), round(os.path.getsize(os.path.join(out, name + '.glb')) / 1024))
    for k, v in m.dress.items(): dress.setdefault(k, []).extend(v)
    lamps += m.lamps; stands.append((name, (b[0] + b[3]) / 2, b[1], (b[2] + b[5]) / 2))
# What stands before the shops.
r = random.Random(4); put = lambda k, x, y, z, turn, size=1.: dress.setdefault(k, []).append((x, y, z, turn % 360, size))
for x, y, z, turn, wide, kind in dress.pop('front', []):
    a = math.radians(turn); o, t = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a)); at = lambda s, d: (x + t[0] * s + o[0] * d, 0., z + t[1] * s + o[1] * d); h = wide / 2
    pick = r.random()
    if kind == 'food':
        for q in range(r.randint(1, 2)):
            s = r.uniform(-h * .6, h * .6); d = r.uniform(.9, 1.5); put(r.choice(('table-1', 'table-2')), *at(s, d), r.uniform(0, 360))
            for g in range(r.randint(2, 4)): b = g * 1.7 + r.random(); put(r.choice(('stool-1', 'stool-2', 'stool-2', 'chair-1')), *at(s + math.cos(b) * .62, d + math.sin(b) * .5), r.uniform(0, 360))
        if r.random() < .5: put('gas-1', *at(h - .1, .35), r.uniform(0, 360))
    if pick < .8:
        for q in range(r.randint(2, 5)):
            s = r.choice((-1, 1)) * r.uniform(h * .55, h * 1.02); k = r.choice(('crate-1', 'crate-2', 'crate-5', 'crate-6', 'carton', 'crate-4', 'tub')); p = at(s, r.uniform(.25, .6)); g = turn + r.uniform(-14, 14); put(k, *p, g)
            for c in range(r.randint(0, 3) if k.startswith('crate') and k != 'crate-4' else 0): put(k, p[0], .272 * (c + 1), p[2], g + r.uniform(-6, 6))
    if r.random() < .4: put('board-1', *at(r.uniform(-h, h), r.uniform(1.2, 1.7)), turn + r.uniform(-25, 25), .75)
    if r.random() < .5: put(r.choice(('bag-1', 'bin-1', 'bin-2', 'sacks-1', 'sack-2')), *at(r.choice((-1, 1)) * h, r.uniform(.4, .8)), r.uniform(0, 360))
    if r.random() < .45: put(r.choice(('plant-1', 'plant-2', 'planter-1')), *at(r.choice((-1, 1)) * h * .95, .35), turn)
    if r.random() < .3: put('vending-%d' % r.randint(1, 3), *at(-h - .1, .75), turn)
put('stall-1', -13., 0, -3.4, 0); put('umbrella-2', -9.6, 0, -3.6, 20); put('umbrella-4', 18.4, 0, -3.8, 5); put('hydrant', 4.6, 0, -4.2, 0); put('box-2', 9.9, 0, -4., 180); put('box-1', -17., 0, -3.7, 180); [put('bollard', x, 0, -3.35, 0) for x in (-1.5, -3., -4.5, 5., 6.5, 8.)]; [put('railing', x, 0, -3.4, 0) for x in (11.6, 13.7, 15.8)]; [put('post-1', x, 0, z, 90, 1.35) for x, z in ((-7., -3.5), (17., -3.5), (-24., -3.5), (2., 3.5))]
shine = lambda x, y, z, turn, wide, high, tone, power, reach, way=1, halo=.2: lamps.append(dict(at=[round(x, 2), round(y, 2), round(z, 2)], way=[round(math.sin(math.radians(turn)), 3), 0, round(math.cos(math.radians(turn)), 3)] if way == 1 else [0, -1, 0] if way == 2 else [0, 0, 0], size=[wide, high], color=tone, power=power, reach=reach, halo=halo))
for k, v in dress.items():
    for x, y, z, turn, size in v:
        if k.startswith('vending'): a = math.radians(turn); shine(x + math.sin(a) * .06, 1.25, z + math.cos(a) * .06, turn, .9, .9, 'F0F6FF', 1.1, 5, halo=0)
        if k.startswith('stall'): shine(x, 1.86, z, turn, 1.1, .05, 'FFC07A', 3., 7, 0, .3)
        if k == 'post-1': shine(x, y + 3.35 * size, z, 0, .3, .3, 'FFD49A', 7., 16, 0, .5)
if seen:
    def placed(k, v):
        b = seen[k]; x, y, z, turn, size = v; a = math.radians(turn); mx, mz = (b[0] + b[3]) / 2 * size, (b[2] + b[5]) / 2 * size
        return ' '.join('%g' % round(q, 2) for q in (x + mx * math.cos(a) + mz * math.sin(a), y + b[1] * size, z - mx * math.sin(a) + mz * math.cos(a), turn, size))
    esc = lambda s: '"' + s + '"'
    light = ';'.join('%g %g %g %g %g %g %g %g %s %g %g 0 %g' % (*l['at'], *l['way'], *l['size'], l['color'], l['power'], l['reach'], l['halo']) for l in lamps)
    with open(os.path.join(root, 'demos/corner_data.blood'), 'w') as f:
        f.write('/// Written by tools/world/corner.py: what stands at the corner of demos/corner.blood.\nnamespace demos\n\npriv fn corner_houses() -> Vec<(str, f64, f64, f64)> { [' + ', '.join('("%s", %r, %r, %r)' % (n, round(x, 3), round(y, 3), round(z, 3)) for n, x, y, z in stands) + '] }\npriv fn corner_places() -> Vec<(str, str)> { [\n' + ''.join('    ("%s", "%s"),\n' % (k, ';'.join(placed(k, v) for v in dress[k])) for k in sorted(dress)) + '] }\npriv const CORNER_LAMPS: str = "' + light + '"\npriv const CORNER_WALLS: str = "' + ';'.join('0 %g ' % h + ' '.join('%g %g' % (round(x, 2), round(z, 2)) for x, z in p) for p, h in walls) + '"\n')
print({k: len(v) for k, v in dress.items()}, len(lamps))
