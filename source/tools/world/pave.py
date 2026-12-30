"""Makes the surfaces of streets in packs/city/pave: tiling pictures out of CC0 photo scans (site/pave.js reads them).

    uv run --with numpy --with scipy --with pillow python -I tools/world/pave.py SCANS OUT

SCANS holds a folder for each Poly Haven texture named below with col, disp, nor (GL), rough and ao at 1K. For each kind it writes KIND.webp, the colour, and
KIND-form.webp, four grey pictures in one: slope to the right, slope down, roughness, height, as tools/world/ground.py does. Unlike that one it keeps the photo:
only light and dark over long distances are taken out, so that repeats do not show."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

KINDS = dict(asphalt=('asphalt_pit_lane', 1.1), slabs=('pavement_04', 1.), setts=('patterned_cobblestone', 1.), concrete=('dirty_concrete', .9), blocks=('stone_block_wall', 1.1))
clamp = lambda x: np.clip(x, 0, 1)
blur = lambda x, s: nd.gaussian_filter(x, (s, s, 0) if x.ndim == 3 else s, mode='wrap')
linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def even(x): lo, hi = np.percentile(x, [.5, 99.5]); return clamp((x - lo) / (hi - lo))

def scan(root, name):
    def get(k, mode):
        im = Image.open(next(os.path.join(root, name, x) for x in sorted(os.listdir(os.path.join(root, name))) if x.startswith(k + '.')))
        a = np.asarray(im, dtype=np.float64) if im.mode.startswith('I') else np.asarray(im.convert(mode), dtype=np.float64)
        return a / (65535 if im.mode.startswith('I') else 255)
    n = get('nor', 'RGB') * 2 - 1
    return get('col', 'RGB'), even(get('disp', 'L')), get('rough', 'L'), get('ao', 'L'), np.stack([-n[..., 0], n[..., 1]], -1) / np.maximum(n[..., 2:], .2)

root, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
for kind, (name, steep) in KINDS.items():
    col, high, rough, ao, slope = scan(root, name)
    wide = blur(col, 120); col = clamp(col * (.35 + .65 * wide.mean((0, 1)) / np.maximum(wide, .02)) * (.55 + .45 * ao)[..., None])
    if kind == 'concrete': col = blur(col, 60) * .5 + col * .5; slope = slope * .6  # few enough stains to be seen again and again
    high = clamp(high - blur(high, 140) + .5)
    form = np.concatenate([np.concatenate([clamp(slope[..., 0] * steep * .25 + .5), clamp(slope[..., 1] * steep * .25 + .5)], 1), np.concatenate([clamp(rough), high], 1)], 0)
    Image.fromarray((col * 255 + .5).astype(np.uint8)).save(f'{out}/{kind}.webp', quality=80, method=6)
    Image.fromarray((form * 255 + .5).astype(np.uint8)).convert('RGB').save(f'{out}/{kind}-form.webp', quality=62, method=6)
    m = linear(col).mean((0, 1)); print(kind, 'mean linear', m.round(3), 'rough', rough.mean().round(2), os.path.getsize(f'{out}/{kind}.webp') // 1024, os.path.getsize(f'{out}/{kind}-form.webp') // 1024, 'KB')
