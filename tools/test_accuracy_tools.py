"""Tests for the picture-measuring tools (pf facade, pf outline). Run: python3 tools/test_accuracy_tools.py"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facade, outline

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:                                # the tools need numpy and Pillow; without them there is nothing to test
    np = None


def building(floors=12, bays=7, w=420, h=600):
    im = Image.new("RGB", (w, h), (176, 170, 160))
    d = ImageDraw.Draw(im)
    for i in range(floors):
        for j in range(bays):
            x, y = (j + 0.2) * w / bays, (i + 0.25) * h / floors
            d.rectangle((x, y, x + 0.6 * w / bays, y + 0.5 * h / floors), fill=(40, 52, 70))
    return im


@unittest.skipIf(np is None, "numpy and Pillow not installed")
class Facade(unittest.TestCase):
    def test_counts_straight_on(self):
        (nf, cf, _), (nb, cb, _) = facade.count(building(12, 7))
        self.assertEqual((nf, nb), (12, 7))
        self.assertGreater(min(cf, cb), 0.5)

    def test_counts_through_perspective(self):
        src = building(18, 5)
        W, H = src.size
        quad = [(260, 80), (520, 150), (500, 560), (240, 640)]             # the facade seen from the left and below
        A, B = [], []
        for (u, v), (x, y) in zip(quad, [(0, 0), (W, 0), (W, H), (0, H)]):
            A += [[u, v, 1, 0, 0, 0, -x * u, -x * v], [0, 0, 0, u, v, 1, -y * u, -y * v]]
            B += [x, y]
        co = np.linalg.solve(np.array(A, float), np.array(B, float))
        photo = Image.new("RGB", (800, 700), (120, 160, 210))
        warped = src.transform((800, 700), Image.PERSPECTIVE, tuple(co), Image.BICUBIC, fillcolor=(120, 160, 210))
        mask = Image.new("L", (800, 700), 0)
        ImageDraw.Draw(mask).polygon(quad, fill=255)
        photo.paste(warped, (0, 0), mask)
        (nf, _, _), (nb, _, _) = facade.count(facade.flatten(photo, quad))
        self.assertEqual((nf, nb), (18, 5))

    def test_range_picks_the_asked_rhythm(self):
        nf = facade.count(building(12, 7), floors=(5, 7))[0][0]            # double-height reading of the same facade
        self.assertEqual(nf, 6)

    def test_blank_wall_has_no_rhythm(self):
        (nf, cf, _), _ = facade.count(Image.new("RGB", (300, 400), (150, 150, 150)))
        self.assertEqual((nf, cf), (0, 0.0))


@unittest.skipIf(np is None, "numpy and Pillow not installed")
class Outline(unittest.TestCase):
    def scene(self, top=120, cloud=True, night=False):
        sky, wall = ((8, 10, 24), (150, 150, 140)) if night else ((110, 160, 215), (90, 80, 70))
        im = Image.new("RGB", (400, 300), sky)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 240, 400, 300), fill=wall)
        d.rectangle((180, top, 220, 300), fill=wall)
        if cloud:
            d.ellipse((40, 40, 130, 80), fill=(250, 250, 250))             # a hard-edged cloud: must not count as skyline
        return im

    def test_tower_and_ground(self):
        line, _ = outline.skyline(self.scene())
        self.assertAlmostEqual(float(line[200]), 120, delta=3)
        self.assertAlmostEqual(float(line[80]), 240, delta=3)              # under the cloud: still the ground

    def test_night(self):
        line, _ = outline.skyline(self.scene(top=60, cloud=False, night=True))
        self.assertAlmostEqual(float(line[200]), 60, delta=3)
        self.assertAlmostEqual(float(line[330]), 240, delta=3)

    def test_mount_is_trimmed(self):
        inner = self.scene(cloud=False)
        im = Image.new("RGB", (460, 370), (246, 246, 246))                 # white mount, grey keyline, caption strip below
        ImageDraw.Draw(im).rectangle((28, 28, 431, 331), outline=(140, 140, 140))
        im.paste(inner, (30, 30))
        l, t, r, b = outline.frame(im)
        self.assertTrue(30 <= l <= 34 and 30 <= t <= 34 and 30 <= r <= 34 and 40 <= b <= 44, (l, t, r, b))

    def test_clear_sky_is_not_a_mount(self):
        self.assertEqual(outline.frame(self.scene(cloud=False)), (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()
