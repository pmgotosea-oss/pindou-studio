#!/usr/bin/env python3
"""Pindou Studio: deterministic local photo-to-bead-pattern CLI."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from engine import generate, load_palette
from render import render
from verify import verify
from planning import plan_pattern


def bounded(low, high):
    def parse(value):
        n = int(value)
        if not low <= n <= high:
            raise argparse.ArgumentTypeError(f'范围需为 {low}–{high}')
        return n
    return parse


def main(argv=None):
    parser = argparse.ArgumentParser(description='独立生成拼豆图纸、预览、用量表与可核验的逐格数据')
    parser.add_argument('input', type=Path)
    parser.add_argument('--out-dir', type=Path, help='新输出目录，已有目录不会覆盖；制图时必填')
    parser.add_argument('--plan-only', action='store_true', help='仅输出复杂度线索与候选参数，不生成图纸')
    parser.add_argument('--size', type=bounded(4, 200), help='指定长边格数；省略则自动判断，保留比例')
    parser.add_argument('--width', type=bounded(1, 200))
    parser.add_argument('--height', type=bounded(1, 200))
    parser.add_argument('--fit', choices=['contain', 'cover'], default='contain')
    parser.add_argument('--system', choices=['MARD', 'COCO', '漫漫', '盼盼', '咪小窝'], default='MARD')
    parser.add_argument('--palette', type=Path, help='自定义 JSON 色卡 [{code,hex}, ...]')
    parser.add_argument('--max-colors', type=bounded(1, 300), help='指定颜色上限；省略则使用完整品牌色卡')
    parser.add_argument('--background', choices=['keep', 'white-edge'], default='keep')
    parser.add_argument('--white-threshold', type=bounded(1, 255), default=240)
    parser.add_argument('--alpha-threshold', type=bounded(1, 255), default=128)
    parser.add_argument('--sampling', choices=['auto', 'average', 'dominant', 'pixel'], default='auto')
    parser.add_argument('--mirror', action='store_true')
    parser.add_argument('--cell-size', type=bounded(28, 48), default=32)
    parser.add_argument('--title', default='拼豆图纸 · PINDOU STUDIO')
    parser.add_argument('--font', type=Path, help='可选字体文件，用于 PNG 中文标题')
    args = parser.parse_args(argv)
    if bool(args.width) != bool(args.height):
        parser.error('--width 和 --height 必须同时提供')
    if args.size is not None and args.width is not None:
        parser.error('--size 与 --width/--height 不能同时提供')
    if not args.plan_only and args.out_dir is None:
        parser.error('制图必须提供 --out-dir')
    if not args.plan_only and args.out_dir.exists():
        parser.error('输出目录已存在，请指定新目录')
    if not args.input.is_file():
        parser.error('输入文件不存在')
    if args.font and not args.font.is_file():
        parser.error('字体文件不存在')
    try:
        plan = plan_pattern(args.input, size=args.size, width=args.width, height=args.height,
                            max_colors=args.max_colors)
    except (ValueError, OSError, KeyError) as e:
        parser.exit(1, f'分析失败：{e}\n')
    if args.plan_only:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return
    effective_size = args.size if args.size is not None else plan['recommended_size']
    out = args.out_dir.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix='.pindou-', dir=out.parent))
    try:
        palette, identity = load_palette(args.system, args.palette)
        doc = generate(args.input, palette, size=effective_size, width=args.width, height=args.height,
                       fit=args.fit, sampling=args.sampling, background=args.background,
                       threshold=args.white_threshold, alpha_threshold=args.alpha_threshold,
                       max_colors=args.max_colors, mirror=args.mirror)
        doc.update({'schema': 'pindou-studio/v1', 'brand': 'CUSTOM' if args.palette else args.system, 'palette': identity,
                    'selection': {'plan': plan, 'visual_review': 'pending',
                                  'color_mode': 'full-palette' if args.max_colors is None else 'explicit-budget'},
                    'parameters': {'size': args.size, 'width': args.width, 'height': args.height, 'fit': args.fit,
                                   'effective_size': effective_size,
                                   'sampling': args.sampling, 'max_colors': args.max_colors, 'background': args.background,
                                   'white_threshold': args.white_threshold, 'alpha_threshold': args.alpha_threshold, 'mirror': args.mirror}})
        doc['render'] = render(doc, temp, title=args.title, cell=args.cell_size, custom_font=args.font)
        (temp / 'pattern.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding='utf-8')
        names = ['pattern.png', 'pattern.svg', 'preview.png', 'materials.csv', 'pattern.json']
        manifest = {'schema': 'pindou-studio-manifest/v1',
                    'input_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest(),
                    'sha256': {n: hashlib.sha256((temp / n).read_bytes()).hexdigest() for n in names}}
        (temp / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        checked = verify(temp)
        # A newly created directory only; no input or existing output is replaced.
        if out.exists():
            raise ValueError('输出目录在生成期间已被创建，未覆盖')
        temp.rename(out)
        print(json.dumps({'directory': str(out), 'width': doc['width'], 'height': doc['height'],
                          'brand': doc['brand'], 'colors': doc['colors'], 'total': doc['total'],
                          'quality': doc['quality'], 'verification': checked}, ensure_ascii=False, indent=2))
    except (ValueError, OSError, KeyError) as e:
        parser.exit(1, f'生成失败：{e}\n')
    finally:
        if temp.exists():
            shutil.rmtree(temp)


if __name__ == '__main__':
    main()
