"""Tests for water with islands (tools/osm_fetch.py cut_holes). Run: python3 tools/test_osm_water.py"""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_fetch as O

try:
    import shapely
except ImportError:
    shapely = None

sq = lambda x, y, h: [(x - h, y - h), (x + h, y - h), (x + h, y + h), (x - h, y + h)]


@unittest.skipIf(shapely is None, "shapely not installed")
class Islands(unittest.TestCase):
    def setUp(self):
        self.out = O.cut_holes([sq(0, 0, 100)], [sq(-40, 0, 20), sq(45, 10, 15)])

    def wet(self, x, y):
        return sum(O.inside(p, x, y) for p in self.out)

    def test_islands_are_dry_and_river_is_wet_once(self):
        self.assertEqual([self.wet(-40.3, 1.1), self.wet(45.3, 10.7)], [0, 0])
        self.assertEqual([self.wet(1.3, 2.7), self.wet(-80.3, 70.1), self.wet(90.2, -33.3)], [1, 1, 1])

    def test_area(self):
        a = sum(abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) / 2 for p in self.out)
        self.assertAlmostEqual(a, 200 ** 2 - 40 ** 2 - 30 ** 2, places=3)


if __name__ == "__main__":
    unittest.main()
