"""Local complexity hints; semantic and visual selection belongs to the skill."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps


def plan_pattern(source, *, size=None, width=None, height=None, max_colors=None):
    source = Path(source)
    if source.suffix.lower() == '.json':
        data = json.loads(source.read_text(encoding='utf-8-sig'))
        w = data.get('width', data.get('gridSize'))
        h = data.get('height', data.get('gridSize'))
        if type(w) is not int or type(h) is not int or not 1 <= w <= 200 or not 1 <= h <= 200:
            raise ValueError('JSON 需包含 1–200 的 width/height 或 gridSize')
        if (size is not None and size != max(w, h)) or (width is not None and (width, height) != (w, h)):
            raise ValueError('逐格 JSON 保留原始尺寸；请先按要求重新采样，不能静默忽略指定格数')
        return {'profile': 'pixel-grid', 'recommended_size': max(w, h),
                'candidate_sizes': [max(w, h)], 'source_dimensions': [w, h],
                'color_limit': max_colors, 'visual_review_required': True,
                'note': 'JSON 使用原有格子；不要仅为增加尺寸而插值。'}
    with Image.open(source) as original:
        im = ImageOps.exif_transpose(original).convert('RGBA')
    probe = ImageOps.contain(im, (160, 160), Image.Resampling.LANCZOS)
    arr = np.asarray(probe)
    opaque = arr[..., 3] >= 128
    colors = arr[..., :3][opaque]
    unique = len(np.unique(colors // 16, axis=0)) if len(colors) else 0
    gray = arr[..., :3].astype(float) @ np.array([0.2126, 0.7152, 0.0722])
    jumps = []
    for axis in (0, 1):
        valid = (opaque[1:, :] & opaque[:-1, :]) if axis == 0 else (opaque[:, 1:] & opaque[:, :-1])
        delta = np.abs(np.diff(gray, axis=axis))[valid]
        if len(delta):
            jumps.append(float(np.mean(delta > 18)))
    edges = float(np.mean(jumps)) if jumps else 0.0
    if unique <= 48 and edges < 0.20:
        profile, sizes, recommended = 'simple-art', [32, 48, 64], 48
        comparison_colors = [8, 16, None]
    elif unique <= 160 and edges < 0.25:
        profile, sizes, recommended = 'illustration', [64, 96, 128], 96
        comparison_colors = [24, 40, None]
    elif unique > 700 or edges > 0.22:
        profile, sizes, recommended = 'complex-image', [128, 160, 200], 160
        comparison_colors = [48, 72, None]
    else:
        profile, sizes, recommended = 'photo-or-detailed-art', [96, 128, 160], 128
        comparison_colors = [32, 48, None]
    # This is a renderer boundary, not a user preference or fidelity guarantee.
    native_limit = min(200, max(im.size))
    sizes = sorted({min(n, native_limit) for n in sizes})
    recommended = min(recommended, native_limit)
    if width is not None and height is not None:
        sizes, recommended = [max(width, height)], max(width, height)
    elif size is not None:
        sizes, recommended = [size], size
    if max_colors is not None:
        comparison_colors = [max_colors]
    return {
        'profile': profile, 'source_dimensions': list(im.size),
        'metrics': {'quantized_colors': unique, 'edge_fraction': round(edges, 4)},
        'recommended_size': recommended, 'candidate_sizes': sizes,
        'color_limit': max_colors, 'comparison_color_budgets': comparison_colors,
        'constraints': {'size': size, 'width': width, 'height': height, 'max_colors': max_colors},
        'visual_review_required': True,
        'note': '仅为复杂度线索，不检测人脸。null 色数表示使用完整品牌色卡；候选值不是自动上限。',
    }
