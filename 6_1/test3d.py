import math
from time import perf_counter
from types import SimpleNamespace
import mat
import model
import render


def volume(m, world=None):
    w = world or m.verts
    return sum(mat.dot(w[a][:3], mat.cross(w[b][:3], w[c][:3])) for a, b, c in m.tris) / 6


def area2d(points):
    return sum(model.side((0, 0), a, b) for a, b in zip(points, points[1:] + points[:1])) / 2


def euler(m):
    return len(m.verts) - len(m.edges) + len(m.tris)


def manifold(m):
    directed = [(a, b) for t in m.tris for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]
    return len(set(directed)) == len(directed) and all((b, a) in set(directed) for a, b in directed)


def caps(m):
    size = m.no + m.nh
    top = m.layers * size
    flat = [t for t in m.tris if all(v < size for v in t)]
    pts = [(v[0], v[1]) for v in m.verts]
    return sum(abs(model.side(pts[a], pts[b], pts[c])) / 2 for a, b, c in flat), flat, top


def checks():
    rows = []
    bad = {'euler': [], 'manifold': [], 'volume': [], 'caps': [], 'hole': []}
    for seed in range(1, 501):
        for layers in (1, 4):
            m = model.generate(seed, layers)
            p = m.p
            if euler(m) != 0:
                bad['euler'].append(seed)
            if not manifold(m):
                bad['manifold'].append(seed)
            if volume(m) <= 0:
                bad['volume'].append(seed)
            area, flat, _ = caps(m)
            want = area2d(p.star) - area2d(p.hole)
            if abs(area - want) > 1e-6 * want:
                bad['caps'].append(seed)
            if model.inscribed(p.star) < max(math.hypot(x, y) for x, y in p.hole) - 1e-9:
                bad['hole'].append(seed)
    for k, v in bad.items():
        rows.append(('1000 сеток: ' + k, not v))
    a = model.generate(7, 1)
    rows.append(('Seed дает одинаковую модель', a.verts == model.generate(7, 1).verts))
    rows.append(('Разные Seed дают разные модели', a.verts != model.generate(8, 1).verts))
    p1, p2 = (10, -5, 20), (60, 40, -30)
    r = mat.rot_axis(p1, p2, 37)
    fixed = all(max(abs(x - y) for x, y in zip(mat.apply(r, list(p) + [1])[:3], p)) < 1e-9 for p in (p1, p2))
    rows.append(('Точки P1 и P2 неподвижны при вращении вокруг оси', fixed))
    inv = mat.mul(mat.rot_axis(p1, p2, -37), r)
    rows.append(('Поворот на угол и обратный дают единичную матрицу',
                 all(abs(inv[i][j] - (i == j)) < 1e-9 for i in range(4) for j in range(4))))
    w = [mat.apply(r, v) for v in a.verts]
    rows.append(('Поворот сохраняет объем', abs(volume(a, w) - volume(a)) < 1e-6 * volume(a)))
    t, rz = mat.translate(50, 0, 0), mat.rot_z(40)
    rows.append(('Некоммутативность: T·R не равно R·T', mat.mul(t, rz) != mat.mul(rz, t)))
    mir = mat.scale(-1, 1, 1)
    wm = [mat.apply(mir, v) for v in a.verts]
    rows.append(('Зеркало меняет знак объема, det3 < 0', volume(a, wm) < 0 and mat.det3(mir) < 0))
    cam = SimpleNamespace(yaw=0.6, pitch=0.4, dist=380, fov=45, target=(0, 0, a.p.height / 2))
    light = (150, 200, -250)
    ok = True
    for m_ in (mat.eye(), mir, mat.mul(mir, mat.rot_y(70))):
        s = render.build(a, m_, cam, 420, 340, light)
        far = [i for i in range(len(a.tris)) if s.front[i]]
        ok = ok and len(far) > 0 and len(far) < len(a.tris)
    rows.append(('Отсечение граней работает с зеркалом и без него', ok))
    s = render.build(a, mat.eye(), cam, 420, 340, light)
    shown = render.solid(s, True)
    rows.append(('Z-буфер строит непустое изображение', (shown != 245).any()))
    return rows


def timing():
    cam = SimpleNamespace(yaw=0.6, pitch=0.4, dist=380, fov=45, target=(0, 0, 50))
    out = []
    for layers in (1, 10, 40, 100):
        m = model.generate(3, layers)
        render.solid(render.build(m, mat.eye(), cam, 420, 340, (150, 200, -250)), True)
        t = perf_counter()
        for i in range(5):
            s = render.build(m, mat.rot_y(i), cam, 420, 340, (150, 200, -250))
            render.solid(s, True)
        out.append((layers, len(m.verts), len(m.tris), (perf_counter() - t) / 5 * 1000))
    return out


if __name__ == '__main__':
    for name, ok in checks():
        print('OK ' if ok else 'BAD', name)
    for row in timing():
        print(row)
