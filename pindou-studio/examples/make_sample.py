"""Create an original geometric owl illustration for demos; no external media."""
from pathlib import Path
from PIL import Image, ImageDraw


def make_sample(path):
    im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    teal, dark, light, white, yellow = '#258A8A', '#153C45', '#9AD1C7', '#FFFFFF', '#F4B54A'
    d.polygon([(6, 6), (12, 9), (19, 9), (25, 6), (25, 20), (22, 26), (9, 26), (6, 20)], fill=dark)
    d.rectangle((8, 11, 23, 22), fill=teal)
    d.rectangle((10, 21, 21, 24), fill=teal)
    d.rectangle((9, 12, 14, 17), fill=white)
    d.rectangle((17, 12, 22, 17), fill=white)
    d.rectangle((12, 14, 13, 16), fill=dark)
    d.rectangle((18, 14, 19, 16), fill=dark)
    d.polygon([(14, 18), (17, 18), (16, 20), (15, 20)], fill=yellow)
    d.rectangle((10, 27, 13, 27), fill=yellow)
    d.rectangle((19, 27, 22, 27), fill=yellow)
    d.rectangle((7, 19, 9, 22), fill=light)
    d.rectangle((22, 19, 24, 22), fill=light)
    im.resize((512, 512), Image.Resampling.NEAREST).save(path)
    return im


if __name__ == '__main__':
    target = Path(__file__).with_name('owl.png')
    make_sample(target)
    print(target)
