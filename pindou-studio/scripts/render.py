"""PNG, SVG, preview and CSV export from one explicit rectangular cell matrix."""
import csv
import html
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def font(size, custom=None):
    candidates = [custom] if custom else []
    candidates += ['C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/arial.ttf',
                   '/System/Library/Fonts/PingFang.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']
    for name in candidates:
        if name and Path(name).is_file():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default(size=size)


def foreground(rgb):
    return '#FFFFFF' if sum(v * w for v, w in zip(rgb, (0.2126, 0.7152, 0.0722))) < 135 else '#17252E'


def layout(doc, cell):
    margin, header = 64, 124
    width = max(760, doc['width'] * cell + 2 * margin)
    x = (width - doc['width'] * cell) // 2
    bottom = header + doc['height'] * cell
    cols = max(1, (width - 64) // 220)
    legend_y = bottom + 76
    rows = math.ceil(len(doc['materials']) / cols)
    height = legend_y + 48 + max(rows, 1) * 38 + 64
    return {'width': width, 'height': height, 'x': x, 'y': header, 'cell': cell,
            'legend_y': legend_y, 'legend_cols': cols}


def render(doc, directory, *, title, cell=32, custom_font=None):
    g = layout(doc, cell)
    lookup = {r['code']: r for r in doc['materials']}
    canvas = Image.new('RGB', (g['width'], g['height']), 'white')
    draw = ImageDraw.Draw(canvas)
    title_font, regular, tiny = font(27, custom_font), font(17, custom_font), font(12, custom_font)
    display_title = title
    while draw.textlength(display_title, font=title_font) > g['width'] - 48 and len(display_title) > 1:
        display_title = display_title[:-2] + '…'
    draw.rectangle((0, 0, g['width'], 76), fill='#163D40')
    draw.text((24, 12), display_title, font=title_font, fill='white')
    description = f"{doc['width']} x {doc['height']}  |  {doc['brand']}  |  {doc['total']} beads  |  {doc['colors']} colors"
    draw.text((24, 49), description, font=regular, fill='#D7ECE8')
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{g["width"]}" height="{g["height"]}" viewBox="0 0 {g["width"]} {g["height"]}">',
           '<rect width="100%" height="100%" fill="white"/>', '<g font-family="Arial, Noto Sans CJK SC, sans-serif">',
           f'<rect width="100%" height="76" fill="#163D40"/>']

    def text(x, y, content, size=12, fill='#173337', anchor='start', weight='normal'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{html.escape(str(content))}</text>')
    text(24, 34, display_title, 27, 'white')
    text(24, 67, description, 17, '#D7ECE8')
    for y, row in enumerate(doc['cells']):
        for x, code in enumerate(row):
            px, py = g['x'] + x * cell, g['y'] + y * cell
            color = lookup[code]['hex'] if code else '#FFFFFF'
            draw.rectangle((px, py, px + cell, py + cell), fill=color)
            svg.append(f'<rect x="{px}" y="{py}" width="{cell}" height="{cell}" fill="{color}"/>')
            if code:
                fg = foreground(lookup[code]['rgb'])
                cell_font = font(min(13, max(8, int((cell - 4) / (len(code) * 0.67)))), custom_font)
                draw.text((px + cell / 2, py + cell / 2), code, font=cell_font, fill=fg, anchor='mm')
                text(px + cell / 2, py + cell / 2 + 4, code, cell_font.size, fg, 'middle')
    x0, y0 = g['x'], g['y']
    for x in range(doc['width'] + 1):
        px = x0 + x * cell
        heavy = x % 10 == 0 or x == doc['width']
        color = '#526A6C' if heavy else '#DCE4E3'
        draw.line((px, y0, px, y0 + doc['height'] * cell), fill=color, width=2 if heavy else 1)
        svg.append(f'<path d="M{px},{y0}v{doc["height"] * cell}" stroke="{color}" stroke-width="{2 if heavy else 1}"/>')
    for y in range(doc['height'] + 1):
        py = y0 + y * cell
        heavy = y % 10 == 0 or y == doc['height']
        color = '#526A6C' if heavy else '#DCE4E3'
        draw.line((x0, py, x0 + doc['width'] * cell, py), fill=color, width=2 if heavy else 1)
        svg.append(f'<path d="M{x0},{py}h{doc["width"] * cell}" stroke="{color}" stroke-width="{2 if heavy else 1}"/>')
    for n in range(1, doc['width'] + 1):
        if n == 1 or n == doc['width'] or n % 5 == 0:
            px = x0 + (n - 0.5) * cell
            draw.text((px, y0 - 20), str(n), font=tiny, fill='#365456', anchor='mm')
            draw.text((px, y0 + doc['height'] * cell + 20), str(n), font=tiny, fill='#365456', anchor='mm')
            text(px, y0 - 16, n, 12, anchor='middle')
            text(px, y0 + doc['height'] * cell + 24, n, 12, anchor='middle')
    for n in range(1, doc['height'] + 1):
        if n == 1 or n == doc['height'] or n % 5 == 0:
            py = y0 + (n - 0.5) * cell
            for px in [x0 - 24, x0 + doc['width'] * cell + 24]:
                draw.text((px, py), str(n), font=tiny, fill='#365456', anchor='mm')
                text(px, py + 4, n, 12, anchor='middle')
    ly = g['legend_y']
    draw.text((24, ly), 'COLOR / BEADS', font=title_font, fill='#163D40')
    text(24, ly + 26, 'COLOR / BEADS', 27)
    for i, row in enumerate(doc['materials']):
        x, y = 24 + (i % g['legend_cols']) * 220, ly + 48 + (i // g['legend_cols']) * 38
        draw.rectangle((x, y, x + 24, y + 24), fill=row['hex'], outline='#BCCAC8')
        label = f"{row['code']}   x {row['count']}"
        draw.text((x + 34, y + 2), label, font=regular, fill='#173337')
        svg.append(f'<rect x="{x}" y="{y}" width="24" height="24" fill="{row["hex"]}" stroke="#BCCAC8"/>')
        text(x + 34, y + 20, label, 17)
    footer = f"PINDOU STUDIO  |  Empty cells: {doc['empty']}  |  Screen colors are approximate"
    draw.text((24, g['height'] - 32), footer, font=tiny, fill='#506967')
    text(24, g['height'] - 20, footer, 12, '#506967')
    svg.append('</g></svg>')
    canvas.save(directory / 'pattern.png')
    (directory / 'pattern.svg').write_text('\n'.join(svg), encoding='utf-8')
    preview = Image.new('RGBA', (doc['width'], doc['height']), (0, 0, 0, 0))
    preview.putdata([tuple(lookup[code]['rgb']) + (255,) if code else (0, 0, 0, 0) for row in doc['cells'] for code in row])
    factor = max(1, min(16, 960 // max(doc['width'], doc['height'])))
    preview.resize((preview.width * factor, preview.height * factor), Image.Resampling.NEAREST).save(directory / 'preview.png')
    with (directory / 'materials.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['brand', 'code', 'hex', 'count'])
        for row in doc['materials']:
            writer.writerow([doc['brand'], row['code'], row['hex'], row['count']])
    return g
