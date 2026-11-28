"""Local image sampling, brand palette matching, background masks and grid data."""
from collections import Counter, deque
from pathlib import Path
import json
import math
import numpy as np
from PIL import Image, ImageOps
from colors import map_colors, rgb_to_lab, delta_e
from planning import plan_pattern

ROOT = Path(__file__).resolve().parents[1]


def load_palette(brand, custom=None):
    if custom:
        raw = json.loads(Path(custom).read_text(encoding='utf-8-sig'))
        rows = raw['colors'] if isinstance(raw, dict) else raw
        identity = {'id': 'custom', 'source': str(Path(custom).name)}
    else:
        raw = json.loads((ROOT / 'assets/palettes.json').read_text(encoding='utf-8'))
        if brand not in raw['palettes']:
            raise ValueError(f'未知色卡：{brand}')
        rows = raw['palettes'][brand]['colors']
        identity = {'id': raw['palettes'][brand]['id'], 'source': raw['source'], 'revision': raw['revision']}
    colors, seen = [], set()
    for row in rows:
        code, value = row.get('code'), row.get('hex', '')
        if not isinstance(code, str) or not code or code in seen or row.get('unidentified'):
            raise ValueError('色卡含空色号、重复色号或未确认色号')
        if len(value) != 7 or not value.startswith('#'):
            raise ValueError('色卡 HEX 必须是 #RRGGBB')
        rgb = tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
        colors.append({'code': code, 'hex': value.upper(), 'rgb': rgb})
        seen.add(code)
    if not colors:
        raise ValueError('色卡为空')
    return colors, identity


def white_edge_mask(rgb, occupied, threshold):
    """Remove only near-white cells connected to an outer/transparent boundary."""
    h, w = occupied.shape
    eligible = np.all(rgb >= threshold, axis=2) & occupied
    removed = np.zeros_like(occupied)
    queue = deque()
    for y in range(h):
        for x in range(w):
            if eligible[y, x] and (y == 0 or x == 0 or y == h - 1 or x == w - 1 or
                                   any(not occupied[ny, nx] for ny, nx in neighbors(y, x, h, w))):
                removed[y, x] = True
                queue.append((y, x))
    while queue:
        y, x = queue.popleft()
        for ny, nx in neighbors(y, x, h, w):
            if eligible[ny, nx] and not removed[ny, nx]:
                removed[ny, nx] = True
                queue.append((ny, nx))
    return occupied & ~removed


def neighbors(y, x, h, w):
    return [(ny, nx) for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
            if 0 <= ny < h and 0 <= nx < w]


def sample_image(source, size, width, height, fit, sampling, alpha_threshold):
    with Image.open(source) as original:
        im = ImageOps.exif_transpose(original).convert('RGBA')
    if width is None:
        scale = size / max(im.size)
        width, height = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    if not 1 <= width <= 200 or not 1 <= height <= 200:
        raise ValueError('网格每边需为 1–200 格')
    if sampling == 'auto':
        probe = np.asarray(im.resize((min(im.width, 160), min(im.height, 160)), Image.Resampling.NEAREST))
        opaque = probe[..., 3] >= alpha_threshold
        # Low-colour artwork benefits from dominant sampling without mixed edges.
        unique = np.unique((probe[..., :3][opaque] // 16), axis=0)
        sampling = 'dominant' if len(unique) <= 96 else 'average'
    target = (width * 8, height * 8)
    if fit == 'cover':
        canvas = ImageOps.fit(im, target, method=Image.Resampling.NEAREST)
    else:
        scaled = ImageOps.contain(im, target, method=Image.Resampling.NEAREST)
        canvas = Image.new('RGBA', target, (0, 0, 0, 0))
        canvas.paste(scaled, ((target[0] - scaled.width) // 2, (target[1] - scaled.height) // 2))
    arr = np.asarray(canvas).reshape(height, 8, width, 8, 4).transpose(0, 2, 1, 3, 4).reshape(height, width, 64, 4)
    alpha = arr[..., 3].astype(float)
    occupied = alpha.mean(axis=2) >= alpha_threshold
    rgb = np.zeros((height, width, 3), dtype=np.uint8)
    for y, x in zip(*np.where(occupied)):
        samples = arr[y, x, :, :3]
        valid = alpha[y, x] >= alpha_threshold
        if sampling == 'pixel':
            rgb[y, x] = samples[36] if valid[36] else samples[valid][0]
        elif sampling == 'dominant':
            vals = samples[valid]
            bins = (vals.astype(int) // 8) @ [1024, 32, 1]
            keys, counts = np.unique(bins, return_counts=True)
            rgb[y, x] = np.rint(vals[bins == keys[counts.argmax()]].mean(axis=0)).astype(np.uint8)
        else:
            rgb[y, x] = np.rint(np.average(samples, axis=0, weights=alpha[y, x])).astype(np.uint8)
    return rgb, occupied, sampling


def load_grid(source):
    data = json.loads(Path(source).read_text(encoding='utf-8-sig'))
    width, height = data.get('width', data.get('gridSize')), data.get('height', data.get('gridSize'))
    if type(width) is not int or type(height) is not int or not 1 <= width <= 200 or not 1 <= height <= 200:
        raise ValueError('JSON 需包含 1–200 的 width/height 或 gridSize')
    cells = data.get('pixels', data.get('pixelData'))
    if not isinstance(cells, list) or len(cells) != width * height:
        raise ValueError('JSON 像素数量必须等于 width × height')
    rgb, occupied = np.zeros((height * width, 3), dtype=np.uint8), np.zeros(height * width, dtype=bool)
    for i, value in enumerate(cells):
        if value is None:
            continue
        if not isinstance(value, str) or len(value) != 7 or not value.startswith('#'):
            raise ValueError('像素需为 #RRGGBB 或 null（留空）')
        rgb[i] = [int(value[j:j + 2], 16) for j in (1, 3, 5)]
        occupied[i] = True
    return rgb.reshape(height, width, 3), occupied.reshape(height, width), 'json'


def generate(source, palette, *, size=None, width=None, height=None, fit='contain', sampling='auto',
             background='keep', threshold=240, alpha_threshold=128, max_colors=None, mirror=False):
    if Path(source).suffix.lower() == '.json':
        rgb, occupied, method = load_grid(source)
    else:
        if size is None and width is None:
            size = plan_pattern(source)['recommended_size']
        rgb, occupied, method = sample_image(source, size, width, height, fit, sampling, alpha_threshold)
    if background == 'white-edge':
        occupied = white_edge_mask(rgb, occupied, threshold)
    h, w = occupied.shape
    indices = np.full((h, w), -1, dtype=int)
    if np.any(occupied):
        budget = len(palette) if max_colors is None else min(max_colors, len(palette))
        indices[occupied] = map_colors(rgb[occupied], np.array([c['rgb'] for c in palette]), budget)
    if mirror:
        indices, rgb, occupied = indices[:, ::-1].copy(), rgb[:, ::-1].copy(), occupied[:, ::-1].copy()
    tally = Counter(indices[indices >= 0].tolist())
    materials = [{**palette[i], 'count': n} for i, n in sorted(tally.items(), key=lambda p: (-p[1], palette[p[0]]['code']))]
    cells = [[palette[i]['code'] if i >= 0 else None for i in row] for row in indices]
    if materials:
        mapped = np.array([palette[i]['rgb'] for i in indices[occupied]])
        difference = delta_e(rgb_to_lab(rgb[occupied]), rgb_to_lab(mapped))
        quality = {'mean_delta_e_2000': round(float(difference.mean()), 3), 'p95_delta_e_2000': round(float(np.percentile(difference, 95)), 3)}
    else:
        quality = {'mean_delta_e_2000': 0, 'p95_delta_e_2000': 0}
    singletons = 0
    for y, x in zip(*np.where(occupied)):
        if not any(indices[ny, nx] == indices[y, x] for ny, nx in neighbors(y, x, h, w)):
            singletons += 1
    return {'width': w, 'height': h, 'cells': cells, 'materials': materials,
            'total': sum(tally.values()), 'colors': len(tally), 'sampling': method,
            'empty': int(w * h - np.count_nonzero(occupied)), 'quality': {**quality, 'isolated_cells': singletons}}
