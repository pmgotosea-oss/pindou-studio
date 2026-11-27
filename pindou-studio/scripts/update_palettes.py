"""Rebuild the small bundled palette data from a fixed, MIT-licensed revision."""
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
REVISION = '178dafbc9e77d3de556550dbd058270200129186'
PALETTES = {'MARD': 'mard-221-alfonse-doudou', 'COCO': 'coco-291',
            '漫漫': 'manman-278', '盼盼': 'panpan-289', '咪小窝': 'mixiaowo-290'}


def fetch(name):
    url = f'https://raw.githubusercontent.com/HansBug/pindou-color-data/{REVISION}/{name}'
    with urlopen(Request(url, headers={'User-Agent': 'pindou-studio-palette-import'}), timeout=30) as response:
        return response.read().decode('utf-8')


if __name__ == '__main__':
    output = {'schema': 1, 'source': 'https://github.com/HansBug/pindou-color-data',
              'revision': REVISION, 'palettes': {}}
    for brand, identity in PALETTES.items():
        source = json.loads(fetch(identity + '/colors.json'))
        colors = []
        for row in source['colors']:
            value = row.get('hex', '')
            if row.get('unidentified') or row['code'].startswith('UNKNOWN') or len(value) != 7 or not value.startswith('#'):
                continue
            int(value[1:], 16)
            colors.append({'code': row['code'], 'hex': value.upper()})
        output['palettes'][brand] = {'id': identity, 'colors': colors}
    license_text = fetch('LICENSE')
    (ROOT / 'assets/palettes.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (ROOT / 'third_party/palette-LICENSE.txt').write_text(license_text, encoding='utf-8')
    print({brand: len(item['colors']) for brand, item in output['palettes'].items()})
