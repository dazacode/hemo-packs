"""Numbers for the files of packs/city/houses: writes them into site/demos/city/demo.json (number to file) and demos/city_stuff.blood (name, box, triangles). Then run tools/packs.py.

    python3 tools/world/index.py ROOT

A file keeps its number for good: new ones come after the last. Houses count from 901001, pieces from 901301."""
import glob, json, os, re, struct, sys
root = sys.argv[1]; folder = os.path.join(root, 'packs/city/houses'); lst = os.path.join(root, 'site/demos/city/demo.json'); demo = json.load(open(lst))
known = {re.sub(r'houses/|\.glb', '', n): int(k) for k, n in demo['assets'].items() if n.startswith('houses/')}
rows = {}
for f in sorted(glob.glob(folder + '/*.glb')):
    name = os.path.basename(f)[:-4]; d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); lo, hi, t = [9e9] * 3, [-9e9] * 3, 0
    for m in j['meshes']:
        for p in m['primitives']: a = j['accessors'][p['attributes']['POSITION']]; lo = [min(x, y) for x, y in zip(lo, a['min'])]; hi = [max(x, y) for x, y in zip(hi, a['max'])]; t += j['accessors'][p['indices']]['count'] // 3
    rows[name] = (lo + hi, t, len(j['materials']))
known = {n: k for n, k in known.items() if n in rows}
for name in rows:
    if name not in known: base = 901000 if name.startswith('house') else 901300; known[name] = max([k for k in known.values() if base < k < base + (300 if base == 901000 else 200)] or [base]) + 1
order = sorted(known, key=known.get)
demo['assets'] = dict(sorted([(k, n) for k, n in demo['assets'].items() if not n.startswith('houses/')] + [(str(known[n]), 'houses/' + n + '.glb') for n in order], key=lambda x: int(x[0])))
open(lst, 'w').write(json.dumps(demo, indent=1, ensure_ascii=False) + '\n')
r = lambda v: repr(round(v, 3) + 0.)
open(os.path.join(root, 'demos/city_stuff.blood'), 'w').write('/// Written by tools/world/index.py: what lies in packs/city/houses. Number, name, lowest and highest corner in metres, triangles.\nnamespace demos\n\npriv fn city_files() -> Vec<(u64, str, [f64; 6], u64)> {\n    [\n' + ''.join('        (%d, "%s", [%s], %d),\n' % (known[n], n, ', '.join(r(v) for v in rows[n][0]), rows[n][1]) for n in order) + '    ]\n}\n')
json.dump({n: rows[n][0] for n in order}, open(sys.argv[2], 'w')) if len(sys.argv) > 2 else None
print(len(order), 'files', sum(rows[n][1] for n in order), 'triangles')
