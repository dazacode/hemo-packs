"""The surfaces of the city's houses: packs/city/houses/paint, made from scans.

    python3 tools/world/skins.py SCANS packs/city/houses/paint [name ...]        needs numpy and Pillow

SCANS holds a folder pt-NAME for each surface of Poly Haven with col, nor (GL), rough, disp, ao and metal at 2K. All of them are CC0 (CREDITS.md in the hemo-packs repository).

A surface is three pictures: NAME.webp its colour, NAME-form.webp its slope, NAME-rough.webp with roughness in green and metal in blue, as glTF wants it.
Those that houses are painted in are made nearly white, so that the colours of the corners give one house red and the next one green walls while cracks and dirt keep
theirs. "trim" is a sheet of bands that run on from side to side, 512 pixels a metre: everything a house has besides walls is cut from it (BANDS in city.py)."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

clamp = lambda x, a=0., b=1.: np.clip(x, a, b)
linear = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)
def soft(a, b, x): k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k)
grey = lambda c: c @ np.array([.2126, .7152, .0722])

def load(scans, name, what, wide, high=None):
    for end in ('jpg', 'png'):
        path = os.path.join(scans, 'pt-' + name, what + '.' + end)
        if os.path.exists(path): break
    else: return None
    im = Image.open(path)
    if im.mode in ('I', 'I;16'): im = Image.fromarray((np.asarray(im, float) / 257).astype(np.uint8))
    im = im.convert('RGB').resize((wide, high or wide), Image.LANCZOS)
    return np.asarray(im, float) / 255

def wander(side, cells, seed):
    """Smooth noise that repeats, 0 to 1."""
    g = np.random.default_rng(seed).random((cells, cells)); x = np.arange(side) * cells / side; i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); j = (i + 1) % cells
    a = g[i][:, i] * (1 - f) + g[i][:, j] * f; b = g[j][:, i] * (1 - f) + g[j][:, j] * f
    return a * (1 - f)[:, None] + b * f[:, None]
def clouds(side, cells, seed, steps=4): return sum(wander(side, cells << k, seed + k) * .5 ** k for k in range(steps)) / sum(.5 ** k for k in range(steps))

def save(out, name, c, n, rough, metal, q=(76, 80, 68)):
    os.makedirs(out, exist_ok=True); size = 0
    orm = np.stack([np.ones_like(rough), rough, metal], -1); low = Image.fromarray((clamp(orm) * 255 + .5).astype(np.uint8)).resize((c.shape[1] // 2, c.shape[0] // 2), Image.BOX)
    for end, im, quality in (('', Image.fromarray((clamp(c) * 255 + .5).astype(np.uint8)), q[0]), ('-form', Image.fromarray((clamp(n) * 255 + .5).astype(np.uint8)), q[1]), ('-rough', low, q[2])):
        path = os.path.join(out, name + end + '.webp'); im.save(path, quality=quality, method=6); size += os.path.getsize(path)
    print('%-9s %4d KB   mean %s' % (name, size // 1024, ' '.join('%.2f' % v for v in c.mean((0, 1)))))

def stronger(n, k):
    v = n * 2 - 1; v[..., :2] *= k; v /= np.linalg.norm(v, axis=-1, keepdims=True); return v * .5 + .5

def bare(c, level, keep=.12):
    """Paint of one colour made nearly white; what differs from it (cracks, bare patches) keeps its own colour."""
    l = linear(c); mid = np.median(l.reshape(-1, 3), 0); g = grey(l); ratio = g / grey(mid)
    way = l / np.maximum(g[..., None], 1e-4) - mid / grey(mid); other = soft(.12, .45, np.linalg.norm(way, axis=-1))[..., None]
    white = (ratio * level)[..., None] * (1 + keep * way); own = l * np.minimum(level / grey(mid), 1.6)
    return srgb(clamp(white * (1 - other) + own * other))

SIDE = 1024
# name: scan, metres it covers, and what is done to its colour
def tiles(c): return bare(c, .72, .5)
def paint(c):
    """The bare patches filled, the cracks thin, and in their place marks of rain that nobody finds again a storey higher."""
    b = linear(bare(c, .74)); mid = np.median(b.reshape(-1, 3), 0); far = np.abs(b - mid).max(-1); hole = np.asarray(Image.fromarray((soft(.1, .3, far) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(23)).filter(ImageFilter.GaussianBlur(6)), float)[..., None] / 255
    l = b * (1 - hole) + mid * hole; l = mid + (l - mid) * .55; m, runs = clouds(SIDE, 5, 5, 5), clouds(SIDE, 24, 31, 3)[11][None, :] * np.ones((SIDE, 1)); d = soft(.5, .85, m)[..., None] * .16 + (soft(.45, .8, runs) * (.35 + .65 * clouds(SIDE, 4, 77)))[..., None] * .2
    return srgb(l * (1 - d * np.array([.85, 1., 1.2])))
def mould(c): l = linear(c); mid = np.median(l.reshape(-1, 3), 0); l = mid + (l - mid) * .42; return srgb(clamp(l * np.array([.93, 1.02, 1.12]) * 1.0))
def as_is(k): return lambda c: srgb(clamp(linear(c) * np.array(k)))
WALLS = {
    'tiles': ('long_white_tiles', tiles, 1.2, 1.), 'paint': ('peeling_painted_wall', paint, .6, 1.), 'plaster': ('concrete_wall_003', mould, 1.2, 1.),
    'concrete': ('concrete_layers_02', as_is((1.25, 1.24, 1.22)), 1.4, 1.), 'brick': ('red_brick_03', as_is((1., 1.02, 1.)), 1.1, 1.),
    'mosaic': ('square_tiled_wall', as_is((1.1, 1.1, 1.1)), 1.2, .9), 'dark': ('rectangular_facade_tiles_02', as_is((1.1, 1.1, 1.1)), 1.2, .8),
    'granite': ('granite_tile', as_is((1.5, 1.45, 1.42)), 1., .55),
}

def wall(scans, out, name):
    scan, change, bend, sheen = WALLS[name]; c = change(load(scans, scan, 'col', SIDE)); ao = load(scans, scan, 'ao', SIDE)
    if ao is not None: c = srgb(linear(c) * (.45 + .55 * ao))
    save(out, name, c, stronger(load(scans, scan, 'nor', SIDE), bend), load(scans, scan, 'rough', SIDE)[..., 0] * sheen, np.zeros((SIDE, SIDE)))

def cloth(scans, out):
    """Woven stuff for awnings, umbrellas and washing: threads, a little faded, nothing else."""
    s = 512; y, x = np.mgrid[0:s, 0:s] * (2 * np.pi / s); a, b = np.sin(x * 128), np.sin(y * 128); over = np.sign(np.sin(x * 64) * np.sin(y * 64)); h = np.where(over > 0, a, b); m = clouds(s, 3, 3)
    c = np.ones((s, s, 3)) * (.86 + .035 * h + .1 * (m - .5))[..., None]; n = np.stack([.5 + .12 * np.where(over > 0, np.cos(x * 128), 0), .5 + .12 * np.where(over > 0, 0, np.cos(y * 128)), np.ones((s, s)) * .98], -1); save(out, 'cloth', c, n, np.full((s, s), .92), np.zeros((s, s)), (60, 60, 40))

def trim(scans, out):
    """Bands from above, each 4 m long and as high as its pixels / 512."""
    W = 2048; c, n, r, m = np.zeros((W, W, 3)), np.zeros((W, W, 3)), np.zeros((W, W)), np.zeros((W, W)); n[:] = .5, .5, 1
    def lay(y, h, scan, metres, change, bend=1., rough=1., metal=0., turn=False, floor=0., v0=0.):
        # Laid at true size: 'metres' is what the scan covers, rounded so that it repeats along the band.
        reps = max(1, round(4 / metres)); side = W // reps; cc, nn, rr = (load(scans, scan, k, side) for k in ('col', 'nor', 'rough'))
        mm = load(scans, scan, 'metal', side)
        if turn:
            cc, rr = np.rot90(cc), np.rot90(rr); mm = None if mm is None else np.rot90(mm); nn = np.rot90(nn).copy(); x, yy = nn[..., 0].copy(), nn[..., 1].copy(); nn[..., 0], nn[..., 1] = 1 - yy, x
        rows = (np.arange(h) + int(v0 * side)) % side; cols = np.arange(W) % side; at = np.ix_(rows, cols)
        c[y:y + h], n[y:y + h], r[y:y + h] = change(cc[at]), stronger(nn[at].copy(), bend), np.maximum(rr[at][..., 0] * rough, floor)
        m[y:y + h] = metal if mm is None or metal == 0 else mm[at][..., 0] * metal
    near = clouds(W, 8, 40); far = clouds(W, 2, 60)
    lay(0, 512, 'painted_metal_shutter', 2., lambda x: bare(x, .62), 1.3, 1., 0.)
    lay(512, 512, 'box_profile_metal_sheet', 2., lambda x: srgb(np.minimum(grey(linear(bare(x, .62)))[..., None] * np.array([1.02, 1., .97]) * .75 + .12, 1)), 1.2, 1.3, 0.)
    lay(1024, 256, 'green_metal_rust', 1., lambda x: bare(x, .7), 1., 1., 0., v0=.1)
    lay(1280, 256, 'rusty_metal_02', 1., as_is((.62, .55, .5)), 1.2, 1.1, 0., floor=.55)
    lay(1536, 256, 'concrete_wall_007', 2., lambda x: srgb(linear(bare(x, .5, .8)) * 1.), 1.4)
    lay(1792, 128, 'wood_shutter', 1., as_is((.75, .8, .85)), 1., turn=True)
    lay(1920, 64, 'green_metal_rust', 1., lambda x: srgb(linear(bare(x, .66)) * .6 + .4 * .66), .5, 1., 0., v0=.6)
    lay(1984, 64, 'corrugated_iron', 1., as_is((.72, .74, .78)), .25, 1., .85, floor=.32)
    # Rust and dirt run down painted metal and the edge of slabs, more in some places than in others.
    lines = clouds(W, 64, 80, 2)[7]; lines = np.interp(np.arange(W), np.arange(W), lines)
    for y, h, much, tone in ((0, 512, .35, (.55, .42, .3)), (512, 512, .4, (.5, .4, .3)), (1024, 256, .45, (.5, .36, .24)), (1536, 256, .75, (.32, .3, .27))):
        down = np.linspace(1, .15, h)[:, None]; k = clamp(soft(.5, .85, lines[None, :] * .75 + near[y:y + h] * .35 + (far[y:y + h] - .5) * .5) * down * much + .12 * soft(.5, .9, near[y:y + h]))[..., None]
        c[y:y + h] = srgb(linear(c[y:y + h]) * (1 - k) + linear(np.array(tone)) * k * .5); r[y:y + h] = clamp(r[y:y + h] + k[..., 0] * .3)
    save(out, 'trim', c, n, r, m, (74, 78, 66))

if __name__ == '__main__':
    scans, out, names = sys.argv[1], sys.argv[2], sys.argv[3:] or [*WALLS, 'trim', 'cloth']
    for x in names: trim(scans, out) if x == 'trim' else cloth(scans, out) if x == 'cloth' else wall(scans, out, x)
