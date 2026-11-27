"""Independently recount exported cells and compare CSV plus PNG grid swatches."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
from PIL import Image


def verify(directory, code=None):
    directory = Path(directory)
    data = json.loads((directory / 'pattern.json').read_text(encoding='utf-8'))
    cells = data['cells']
    if len(cells) != data['height'] or any(len(row) != data['width'] for row in cells):
        raise ValueError('逐格数据的行列尺寸不一致')
    counts = Counter(c for row in cells for c in row if c is not None)
    if sum(counts.values()) != data['total'] or len(counts) != data['colors']:
        raise ValueError('逐格数据与总计不一致')
    materials = {r['code']: r for r in data['materials']}
    if len(materials) != len(data['materials']) or set(materials) != set(counts):
        raise ValueError('色号材料表与格子不一致')
    if data['empty'] != data['width'] * data['height'] - sum(counts.values()):
        raise ValueError('空格数量与逐格重数结果不一致')
    for key, count in counts.items():
        row = materials[key]
        if row['count'] != count or row['hex'].upper() != '#' + ''.join(f'{v:02X}' for v in row['rgb']):
            raise ValueError('JSON 用量或 HEX/RGB 不一致')
    with (directory / 'materials.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    csv_counts = {r['code']: int(r['count']) for r in rows}
    if len(rows) != len(csv_counts) or csv_counts != dict(counts):
        raise ValueError('CSV 与逐格重数结果不一致')
    for row in rows:
        if row['brand'] != data['brand'] or row['hex'] != materials[row['code']]['hex']:
            raise ValueError('CSV 品牌或颜色不一致')
    g = data['render']
    with Image.open(directory / 'pattern.png') as img:
        if img.size != (g['width'], g['height']):
            raise ValueError('PNG 尺寸与版式不一致')
        for y, row in enumerate(cells):
            for x, value in enumerate(row):
                expected = tuple(materials[value]['rgb']) if value else (255, 255, 255)
                # An inset corner avoids both code text and grid strokes.
                actual = img.getpixel((g['x'] + x * g['cell'] + 3, g['y'] + y * g['cell'] + 3))[:3]
                if actual != expected:
                    raise ValueError(f'PNG 第 {y + 1} 行第 {x + 1} 列颜色与数据不一致')
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    expected_files = {'pattern.png', 'pattern.svg', 'preview.png', 'materials.csv', 'pattern.json'}
    if set(manifest['sha256']) != expected_files:
        raise ValueError('校验文件列表不完整')
    for name, digest in manifest['sha256'].items():
        if hashlib.sha256((directory / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'文件校验失败：{name}')
    result = {'passed': True, 'total': sum(counts.values()), 'colors': len(counts), 'checks': ['逐格重数', 'CSV', 'PNG格子颜色', '文件哈希']}
    if code is not None:
        result['code'] = code
        result['count'] = counts.get(code, 0)
        result['coordinates'] = [{'row': y + 1, 'column': x + 1} for y, row in enumerate(cells) for x, value in enumerate(row) if value == code]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    parser.add_argument('--code')
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.directory, args.code), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError) as e:
        parser.exit(1, f'检查失败：{e}\n')
