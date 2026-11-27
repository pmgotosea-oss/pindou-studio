import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from colors import rgb_to_lab, delta_e, map_colors
from engine import generate, load_palette, white_edge_mask
from verify import verify


class ColorTests(unittest.TestCase):
    def test_ciede2000_reference_pairs(self):
        # Sharma, Wu, Dalal (2005), CIEDE2000 supplementary numerical test data:
        # https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/
        pairs = [([50, 2.6772, -79.7751], [50, 0, -82.7485], 2.0425),
                 ([50, 3.1571, -77.2803], [50, 0, -82.7485], 2.8615),
                 ([50, 2.8361, -74.0200], [50, 0, -82.7485], 3.4412),
                 ([50, -1.3802, -84.2814], [50, 0, -82.7485], 1.0000),
                 ([50, 0, 0], [50, -1, 2], 2.3669)]
        for a, b, expected in pairs:
            self.assertAlmostEqual(float(delta_e(a, b)), expected, places=4)
            self.assertAlmostEqual(float(delta_e(b, a)), expected, places=4)

    def test_d65_white_and_black(self):
        np.testing.assert_allclose(rgb_to_lab([[255, 255, 255], [0, 0, 0]]), [[100, 0, 0], [0, 0, 0]], atol=0.001)

    def test_rare_accent_survives_two_color_budget(self):
        palette = np.array([[180, 10, 10], [185, 12, 12], [15, 20, 180]])
        pixels = np.array([[180, 10, 10]] * 100 + [[185, 12, 12]] * 90 + [[15, 20, 180]] * 3)
        mapped = map_colors(pixels, palette, 2)
        self.assertEqual(len(np.unique(mapped)), 2)
        self.assertTrue(np.all(mapped[-3:] == 2))

    def test_palette_data_valid(self):
        for brand in ['MARD', 'COCO', '漫漫', '盼盼', '咪小窝']:
            palette, _ = load_palette(brand)
            self.assertGreater(len(palette), 200)
            self.assertEqual(len(palette), len({c['code'] for c in palette}))


class GridTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.palette = [{'code': 'R', 'hex': '#FF0000', 'rgb': (255, 0, 0)},
                        {'code': 'W', 'hex': '#FFFFFF', 'rgb': (255, 255, 255)},
                        {'code': 'K', 'hex': '#000000', 'rgb': (0, 0, 0)}]

    def write_grid(self):
        source = self.root / 'grid.json'
        source.write_text(json.dumps({'width': 3, 'height': 2,
                                     'pixels': ['#FF0000', None, '#FFFFFF', '#FF0000', '#000000', '#FFFFFF']}))
        return source

    def test_rectangular_count_white_and_mirror(self):
        source = self.write_grid()
        doc = generate(source, self.palette, max_colors=3)
        mirror = generate(source, self.palette, max_colors=3, mirror=True)
        self.assertEqual(doc['total'], 5)
        self.assertEqual(doc['empty'], 1)
        self.assertEqual(doc['cells'][0], ['R', None, 'W'])
        self.assertEqual(mirror['cells'], [list(reversed(row)) for row in doc['cells']])
        self.assertEqual(mirror['materials'], doc['materials'])

    def test_white_edge_keeps_enclosed_white(self):
        rgb = np.full((5, 5, 3), 255, dtype=np.uint8)
        rgb[1:4, 1:4] = [255, 0, 0]
        rgb[2, 2] = [255, 255, 255]
        occupied = white_edge_mask(rgb, np.ones((5, 5), bool), 240)
        self.assertEqual(int(occupied.sum()), 9)
        self.assertTrue(occupied[2, 2])
        self.assertFalse(occupied[0, 0])

    def test_transparency_does_not_remove_white_subject(self):
        source = self.root / 'alpha.png'
        image = Image.new('RGBA', (4, 4), (0, 0, 0, 0))
        image.putpixel((1, 1), (255, 255, 255, 255))
        image.putpixel((2, 2), (255, 0, 0, 255))
        image.save(source)
        doc = generate(source, self.palette, width=4, height=4, max_colors=3)
        self.assertEqual(doc['total'], 2)
        self.assertEqual(doc['cells'][1][1], 'W')

    def test_empty_image(self):
        source = self.root / 'empty.png'
        Image.new('RGBA', (8, 8)).save(source)
        doc = generate(source, self.palette, size=8)
        self.assertEqual(doc['total'], 0)
        self.assertEqual(doc['colors'], 0)

    def test_invalid_grid(self):
        source = self.root / 'bad.json'
        source.write_text('{"width": 3, "height": 2, "pixels": [null]}')
        with self.assertRaises(ValueError):
            generate(source, self.palette)

    def test_real_exports_verify_and_detect_tampering(self):
        source = self.write_grid()
        palette = self.root / 'palette.json'
        palette.write_text(json.dumps({'colors': self.palette}))
        out = self.root / 'output'
        cmd = [sys.executable, '-X', 'utf8', str(ROOT / 'scripts/make_pattern.py'), str(source), '--out-dir', str(out), '--palette', str(palette), '--max-colors', '3']
        run = subprocess.run(cmd, capture_output=True, encoding='utf-8')
        self.assertEqual(run.returncode, 0, run.stderr)
        checked = verify(out, 'W')
        self.assertEqual(checked['count'], 2)
        self.assertEqual(checked['coordinates'], [{'row': 1, 'column': 3}, {'row': 2, 'column': 3}])
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        with Image.open(out / 'pattern.png') as image:
            doc = json.loads((out / 'pattern.json').read_text(encoding='utf-8'))
            image.putpixel((doc['render']['x'] + 3, doc['render']['y'] + 3), (0, 0, 255))
            image.save(out / 'pattern.png')
        with self.assertRaisesRegex(ValueError, 'PNG'):
            verify(out)


if __name__ == '__main__':
    unittest.main()
