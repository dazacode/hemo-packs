"""Makes the surfaces of a detailed land, packs/ground in hemo and ground/v1 here: painted-looking, tiling pictures out of CC0 photo scans, and grass drawn here.

    uv run --with numpy --with scipy --with pillow python -I tools/world/ground.py SCANS OUT

SCANS holds a folder for each Poly Haven texture named below with col, disp, nor (GL), rough and ao at 1K. For each kind it writes
KIND.webp, the colour, and KIND-form.webp, four grey pictures in one: slope to the right, slope down, roughness, height (site/land.js takes them apart).
Grey keeps the full sharpness that WebP takes from colour."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

SIZE = 1024
rng = np.random.default_rng(7)
clamp = lambda x: np.clip(x, 0, 1)
def soft(a, b, x): k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k)
def mix(a, b, k): return a + (b - a) * k
def blur(x, s): return nd.gaussian_filter(x, (s, s, 0) if x.ndim == 3 else s, mode='wrap')
def even(x): lo, hi = np.percentile(x, [1, 99]); return clamp((x - lo) / (hi - lo))
def flat(x, s): return x - blur(x, s) + x.mean((0, 1))
def linear(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def hexed(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def ramp(x, *stops): xs = [s[0] for s in stops]; cs = np.array([hexed(s[1]) for s in stops]); return np.stack([np.interp(x, xs, cs[:, i]) for i in range(3)], -1)

def noise(cells, seed):
    """Smooth noise that tiles, 0 to 1."""
    r = np.random.default_rng(seed).random((cells, cells))
    return even(nd.zoom(np.pad(r, 3, mode='wrap'), SIZE / cells, order=3, mode='nearest', grid_mode=True)[(o := round(3 * SIZE / cells)):o + SIZE, o:o + SIZE])

def painted(img, r):
    """Kuwahara's filter: every pixel takes the calmest of the four squares around it, which leaves strokes with clean edges."""
    three = img if img.ndim == 3 else img[..., None]
    grey, best, out = three.mean(-1), None, None
    w = r + 1
    m = nd.uniform_filter(three, (w, w, 1), mode='wrap'); v = nd.uniform_filter(grey ** 2, w, mode='wrap') - nd.uniform_filter(grey, w, mode='wrap') ** 2
    for dy in (-r // 2, r // 2):
        for dx in (-r // 2, r // 2):
            a, b = np.roll(m, (dy, dx), (0, 1)), np.roll(v, (dy, dx), (0, 1))
            if best is None: best, out = b.copy(), a.copy()
            else: k = b < best; best[k] = b[k]; out[k] = a[k]
    return out if img.ndim == 3 else out[..., 0]

def scan(root, name):
    def get(k, mode):
        f = next(os.path.join(root, name, x) for x in os.listdir(os.path.join(root, name)) if x.startswith(k + '.'))
        im = Image.open(f)
        a = np.asarray(im, dtype=np.float64) if im.mode.startswith('I') else np.asarray(im.convert(mode), dtype=np.float64)
        return a / (65535 if im.mode.startswith('I') else 255)
    n = get('nor', 'RGB') * 2 - 1
    # Slopes: how much the surface rises to the right and downwards.
    return dict(col=get('col', 'RGB'), high=even(get('disp', 'L')), rough=get('rough', 'L'), ao=get('ao', 'L'), slope=np.stack([-n[..., 0], n[..., 1]], -1) / np.maximum(n[..., 2:], .2))

def slope_of(high, k):
    return np.stack([np.roll(high, -1, 1) - np.roll(high, 1, 1), np.roll(high, -1, 0) - np.roll(high, 1, 0)], -1) * k * SIZE / 2

def save(out, name, col, slope, rough, high, quality=82):
    form = np.concatenate([np.concatenate([clamp(slope[..., 0] * .25 + .5), clamp(slope[..., 1] * .25 + .5)], 1), np.concatenate([clamp(rough), clamp(high)], 1)], 0)
    Image.fromarray((clamp(col) * 255 + .5).astype(np.uint8)).save(f'{out}/{name}.webp', quality=quality, method=6)
    Image.fromarray((form * 255 + .5).astype(np.uint8)).convert('RGB').save(f'{out}/{name}-form.webp', quality=quality, method=6)
    m = linear(clamp(col)).mean((0, 1)); print(f"{name}: mean linear {m[0]:.3f}, {m[1]:.3f}, {m[2]:.3f}", os.path.getsize(f'{out}/{name}.webp') // 1024, os.path.getsize(f'{out}/{name}-form.webp') // 1024, 'KB')

def cobbles(root):
    """Flagstones: big calm faces with light rims, dark joints with a little moss."""
    s = scan(root, 'grey_stone_path')
    high = painted(blur(s['high'], 1.2), 5); near = high - blur(high, 40)
    # Dents in the middle of a stone are still stone: small holes are closed.
    solid = near > -.05; solid = nd.binary_closing(np.pad(solid, 32, mode='wrap'), iterations=3)[32:-32, 32:-32]
    holes, n = nd.label(~solid); size = np.bincount(holes.ravel()); solid |= (size[holes] < 2600) & (holes > 0)
    stone = soft(.25, .75, blur(solid * 1., 2.2))
    face = painted(flat(s['col'], 60), 7).mean(-1); face = even(face * stone + (1 - stone) * np.median(face))
    # Every stone has a shade of its own.
    label, n = nd.label(nd.binary_erosion(stone > .8, iterations=4)); own = np.random.default_rng(3).random(n + 1); own = own[label[tuple(nd.distance_transform_edt(label == 0, return_distances=False, return_indices=True))]]; own = blur(own, 1.5)
    k = clamp(.52 + (face - .5) * .34 + (own - .5) * .42 + near * .35)
    col = ramp(k, (0, '4a4a5e'), (.35, '6d6c80'), (.62, '8f8d9b'), (1, 'bdb8b4'))
    col = mix(col, col * np.array([1.07, 1., .9]), soft(.55, .8, own)[..., None])
    rim = soft(.012, .05, high - blur(high, 5)) * stone
    col = mix(col, hexed('cfcac4'), (rim * .42)[..., None])
    earth = ramp(even(painted(s['col'], 4).mean(-1)), (0, '2b2a2c'), (.6, '4a443c'), (1, '6b6148'))
    moss = soft(.45, .75, noise(7, 21) * .7 + noise(40, 22) * .3)
    earth = mix(earth, ramp(noise(120, 23), (0, '35501f'), (1, '6d8a35')), (moss * .8)[..., None])
    col = mix(earth, col, stone[..., None]) * (.62 + .38 * soft(0, .5, s['ao']))[..., None]
    slope = blur(s['slope'], .8) * .55 + slope_of(blur(high, 1.5), .05)
    return col, slope, mix(.95, mix(.74, .58, face), stone), clamp(.12 + stone * .6 + near * .5 + (own - .5) * .16)

def rock(root):
    """A cliff in blocks: cool grey faces, warm where they broke, dark cracks."""
    s = scan(root, 'marble_cliff_06')
    high = painted(blur(s['high'], 1), 6); near = high - blur(high, 30)
    face = even(painted(flat(s['col'], 90), 8).mean(-1))
    k = clamp(.5 + (face - .55) * .62 + near * .7)
    col = ramp(k, (0, '3b3a45'), (.3, '666472'), (.6, '908c8f'), (.85, 'b3aca2'), (1, 'd2c8b6'))
    col = mix(col, col * np.array([1.12, 1., .82]), (soft(.5, .85, noise(5, 31) * .6 + noise(17, 32) * .4) * .8)[..., None])
    rim = soft(.01, .05, high - blur(high, 4)); col = mix(col, hexed('dcd4c6'), (rim * .35)[..., None])
    col *= (.55 + .45 * soft(.05, .6, s['ao']))[..., None]
    return col, painted(s['slope'], 4) * .75 + slope_of(blur(high, 1.5), .05), .72 + .2 * (1 - k), clamp(.5 + near * 1.3)

def path(root):
    """Trodden earth with small stones pressed into it."""
    s, t = scan(root, 'dirt_aerial_03'), scan(root, 'rocky_trail')
    ground = even(painted(flat(s['col'], 100), 9).mean(-1)); high = painted(blur(t['high'], 1), 5); near = high - blur(high, 24)
    ground = blur(ground, 3); k = clamp(.5 + (ground - .5) * .42 + (noise(9, 41) - .5) * .25)
    col = ramp(k, (0, '8a6844'), (.4, 'a37e53'), (.7, 'b48f5e'), (1, 'c9a672'))
    stone = soft(.09, .15, near) * soft(.5, .72, noise(11, 42))
    pebble = ramp(even(painted(t['col'], 5).mean(-1)), (0, '6f675f'), (.5, '9a9086'), (1, 'c9bda9'))
    col = mix(col, pebble, (stone * .85)[..., None])
    hollow = soft(-.02, -.1, near); col *= (1 - .16 * hollow)[..., None]
    rim = soft(.01, .035, high - blur(high, 4)) * stone; col = mix(col, hexed('e2d6c0'), (rim * .4)[..., None])
    slope = painted(s['slope'], 3) * .35 + blur(t['slope'], 1) * (.12 + .5 * stone)[..., None]
    return col, slope, mix(.93, .75, stone), clamp(.42 + near * .7 + stone * .3 + (ground - .5) * .12)

def sand(root):
    """Fine sand with soft dents and a few small shells. Ripples all run one way and look smeared on a bank, so there are none."""
    s, t = scan(root, 'dense_sand'), scan(root, 'dirt_aerial_03')
    high = blur(s['high'], 2); near = even(high - blur(high, 30)); spot = even(painted(flat(t['col'], 80), 6).mean(-1))
    k = clamp(.5 + (near - .5) * .3 + (spot - .5) * .25 + (noise(7, 61) - .5) * .35)
    col = ramp(k, (0, 'b08d5c'), (.4, 'd0ae78'), (.7, 'e3c792'), (1, 'f3dfb2'))
    shell = (nd.gaussian_filter((rng.random((SIZE, SIZE)) > .99985) * 1., 1.6, mode='wrap') * 16).clip(0, 1); col = mix(col, hexed('fff6e4'), (shell * .7)[..., None])
    return col, blur(s['slope'], 1.2) * .5 + blur(t['slope'], 2.5) * .45, .93 - .1 * near, clamp(.3 + near * .25 + shell * .2)

def grass():
    """Meadow from above: tufts of drawn blades, dark at the root, light at the tip."""
    Z = 2; W = SIZE * Z
    col, high = Image.new('RGB', (W, W), '#40762a'), Image.new('L', (W, W), 20)
    a, b = ImageDraw.Draw(col), ImageDraw.Draw(high)
    r = np.random.default_rng(11)
    dry, broad = noise(4, 51), noise(9, 52)
    shades = [('4a8424', '6fa82e', '9ccc44'), ('437c26', '62a02d', '88bf3e'), ('5a8a26', '86af34', 'b4d050'), ('43802e', '61a438', '8cc64c')]
    shades = [[hexed(h) for h in s] for s in shades]
    tufts = []
    for i in range(1100): tufts.append((r.random() * W, r.random() * W, r.random()))
    todo = []
    for x, y, h in tufts:
        for i in range(r.integers(9, 18)):
            t = r.random() * 6.283; far = abs(r.normal()) * 26
            todo.append((h + r.random() * .5 - far * .006, x + np.cos(t) * far, y + np.sin(t) * far, t + r.normal() * .5, (52 + r.random() * 62) * (.8 + .4 * h), 11 + r.random() * 9, r.random()))
    todo.sort()
    lift = np.linspace(0, 1, len(todo))
    for q, (h, x, y, t, long, wide, own) in zip(lift, todo):
        i, j = int(y / Z) % SIZE, int(x / Z) % SIZE
        s = shades[2 if own < dry[i, j] * .5 else 3 if own > .86 else 1 if own > .55 else 0]
        bend = (own - .5) * 1.5; pts = []
        px, py = x, y
        for n in range(6):
            u = n / 5; w = wide * (1 - u) ** .7 * (.75 + .5 * u); d = t + bend * u
            pts.append((px, py, -np.sin(d) * w / 2, np.cos(d) * w / 2)); px += np.cos(d) * long / 5; py += np.sin(d) * long / 5
        for ox in (-W, 0, W):
            if not -130 < x + ox < W + 130: continue
            for oy in (-W, 0, W):
                if not -130 < y + oy < W + 130: continue
                for n in range(5):
                    u = (n + .7) / 5; c = mix(s[0], s[1], min(u * 1.7, 1)); c = mix(c, s[2], max(u - .45, 0) * 1.15); c = c * (.76 + .27 * q) * (.95 + .1 * broad[i, j])
                    A, B = pts[n], pts[n + 1]
                    for side, light in ((1, 1.04), (-1, .94)):
                        poly = [(A[0] + ox, A[1] + oy), (A[0] + ox + A[2] * side, A[1] + oy + A[3] * side), (B[0] + ox + B[2] * side, B[1] + oy + B[3] * side), (B[0] + ox, B[1] + oy)]
                        a.polygon(poly, fill=tuple(int(v * 255) for v in clamp(c * light)))
                    b.polygon([(A[0] + ox + A[2], A[1] + oy + A[3]), (B[0] + ox + B[2], B[1] + oy + B[3]), (B[0] + ox - B[2], B[1] + oy - B[3]), (A[0] + ox - A[2], A[1] + oy - A[3])], fill=int(40 + 150 * q * (.45 + .55 * u) + 60 * u))
    col = np.asarray(col.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float64) / 255; high = np.asarray(high.resize((SIZE, SIZE), Image.LANCZOS), dtype=np.float64) / 255
    col = mix(col, blur(col, 2), .45) * (.88 + .16 * soft(.15, .8, high))[..., None]
    return col, slope_of(blur(high, 2), .016), .9 - .14 * soft(.4, .9, high), even(high) * .8 + .1

if __name__ == '__main__':
    root, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    for name, make in dict(grass=grass, path=lambda: path(root), rock=lambda: rock(root), sand=lambda: sand(root), cobbles=lambda: cobbles(root)).items():
        if not only or name in only: save(out, name, *make())
