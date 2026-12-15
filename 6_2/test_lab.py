import math
import random
import unittest
import mat
import model
import views


class Lab(unittest.TestCase):
    def setUp(self):
        self.verts, self.edges = model.build()

    def close(self, a, b, eps=1e-9):
        self.assertTrue(all(abs(x - y) < eps for x, y in zip(a, b)), (a, b))

    def test_index_structure(self):
        self.assertEqual((len(self.verts), len(self.edges)), (22, 33))
        self.assertEqual(len({tuple(v) for v in self.verts}), 22)
        self.assertTrue(all(0 <= a < 22 and 0 <= b < 22 and a != b for a, b in self.edges))
        self.assertEqual(len({tuple(sorted(e)) for e in self.edges}), 33)

    def test_contour_is_simple_ccw(self):
        pts = model.LETTER
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2
        self.assertGreater(area, 0)

    def test_translate_and_scale(self):
        v = [-50, -70, -15, 1]
        self.close(mat.apply(mat.translate(20, 0, 0), v), [-30, -70, -15, 1])
        self.close(mat.apply(mat.scale(1.5, -2, 0), v), [-75, 140, 0, 1])

    def test_order_of_operations(self):
        v = [-50, -70, -15, 1]
        m = mat.mul(mat.rot_z(90), mat.translate(20, 0, 0))
        self.close(mat.apply(m, v), [70, -30, -15, 1])
        self.close([row[3] for row in m], [0, 20, 0, 1])
        self.assertNotEqual(m, mat.mul(mat.translate(20, 0, 0), mat.rot_z(90)))

    def test_coordinate_axes(self):
        self.close(mat.apply(mat.rot_x(90), [0, 1, 0, 1]), [0, 0, 1, 1])
        self.close(mat.apply(mat.rot_y(90), [0, 0, 1, 1]), [1, 0, 0, 1])
        self.close(mat.apply(mat.rot_z(90), [1, 0, 0, 1]), [0, 1, 0, 1])

    def test_arbitrary_axis(self):
        r = random.Random(1)
        for _ in range(200):
            p1 = [r.uniform(-100, 100) for _ in range(3)]
            p2 = [r.uniform(-100, 100) for _ in range(3)]
            a, v = r.uniform(-360, 360), [r.uniform(-100, 100) for _ in range(3)] + [1]
            m = mat.rot_axis(p1, p2, a)
            self.close(mat.apply(m, p1 + [1]), p1 + [1], 1e-8)
            self.close(mat.apply(m, p2 + [1]), p2 + [1], 1e-8)
            w = mat.apply(m, v)
            self.assertAlmostEqual(math.dist(w[:3], p1), math.dist(v[:3], p1), 6)
            self.close(mat.apply(mat.rot_axis(p1, p2, -a), w), v, 1e-8)

    def test_projections(self):
        p = (3, 4, 5)
        self.assertEqual(views.PICKS['Oxy'](p), (3, 4))
        self.assertEqual(views.PICKS['Oxz'](p), (3, 5))
        self.assertEqual(views.PICKS['Oyz'](p), (4, 5))
        self.close(views.PICKS['Изометрия']((1, 0, 0)), [1 / math.sqrt(2), -1 / math.sqrt(6)])

    def test_negative_and_zero_scale(self):
        self.assertLess(mat.det3(mat.scale(-1, 1, 1)), 0)
        flat = [mat.apply(mat.scale(1, 1, 0), v) for v in self.verts]
        self.assertTrue(all(v[2] == 0 for v in flat))


if __name__ == '__main__':
    unittest.main()
