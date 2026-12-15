import math
import random
from types import SimpleNamespace


def side(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def inside(p, a, b, c):
    return side(a, b, p) >= 0 and side(b, c, p) >= 0 and side(c, a, p) >= 0


def cuts(p, q, r, s):
    return side(p, q, r) * side(p, q, s) < 0 and side(r, s, p) * side(r, s, q) < 0


def clear(pts, a, b, rings):
    edges = [(r[k - 1], r[k]) for r in rings for k in range(len(r))]
    return not any(cuts(pts[a], pts[b], pts[c], pts[d]) for c, d in edges)


def bridge(pts, outer, hole):
    pairs = sorted(((i, j) for i in range(len(outer)) for j in range(len(hole))),
                   key=lambda p: math.dist(pts[outer[p[0]]], pts[hole[p[1]]]))
    for i, j in pairs:
        if clear(pts, outer[i], hole[j], [outer, hole]):
            return outer[:i + 1] + hole[j:] + hole[:j + 1] + outer[i:]


def ears(pts, ring):
    ring, out = ring[:], []
    while len(ring) > 3:
        n = len(ring)
        ear = next((k for k in range(n) if is_ear(pts, ring, k)), 0)
        out.append((ring[ear - 1], ring[ear], ring[(ear + 1) % n]))
        ring.pop(ear)
    return out + [tuple(ring)]


def is_ear(pts, ring, k):
    a, b, c = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
    pa, pb, pc = pts[a], pts[b], pts[c]
    if side(pa, pb, pc) <= 1e-9:
        return False
    return not any(v not in (a, b, c) and inside(pts[v], pa, pb, pc) for v in ring)


def inscribed(points):
    best = 1e9
    for a, b in zip(points, points[1:] + points[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        best = min(best, abs(a[0] * dy - a[1] * dx) / math.hypot(dx, dy))
    return best


def params(seed):
    r = random.Random(seed)
    p = SimpleNamespace(n=r.choice([5, 6, 7, 8]), m=r.choice([3, 4, 5, 6]), rout=100.0)
    p.rin = r.uniform(55, 75)
    p.rhole = r.uniform(0.3, 0.55) * p.rin
    p.height, p.twist, p.taper = r.uniform(40, 80), r.uniform(15, 45), r.uniform(0.75, 0.95)
    p.angle, p.frac = r.uniform(0, 2 * math.pi), r.uniform(0.2, 1.0)
    star = [(p.rout if i % 2 == 0 else p.rin) for i in range(2 * p.n)]
    p.star = [(q * math.cos(math.pi * i / p.n), q * math.sin(math.pi * i / p.n)) for i, q in enumerate(star)]
    room = inscribed(p.star)
    p.rhole = min(p.rhole, 0.5 * room)
    shift = p.frac * (0.9 * room - p.rhole)
    p.dx, p.dy = shift * math.cos(p.angle), shift * math.sin(p.angle)
    p.hole = [(p.rhole * math.cos(2 * math.pi * j / p.m) + p.dx,
               p.rhole * math.sin(2 * math.pi * j / p.m) + p.dy) for j in range(p.m)]
    return p


def layer(p, points, t, z):
    s, a = 1 + (p.taper - 1) * t, math.radians(p.twist) * t
    c, d = math.cos(a), math.sin(a)
    return [[s * (x * c - y * d), s * (x * d + y * c), z, 1.0] for x, y in points]


def generate(seed, layers=1):
    p = params(seed)
    count = layers + 1
    verts = []
    for l in range(count):
        verts += layer(p, p.star + p.hole, l / layers, p.height * l / layers)
    no, nh = 2 * p.n, p.m
    size = no + nh
    tris = []
    for l in range(layers):
        for i in range(no):
            a, b = l * size + i, l * size + (i + 1) % no
            c, d = b + size, a + size
            tris += [(a, b, c), (a, c, d)]
        for j in range(nh):
            a, b = l * size + no + j, l * size + no + (j + 1) % nh
            c, d = b + size, a + size
            tris += [(a, c, b), (a, d, c)]
    pts = [(v[0], v[1]) for v in verts[:size]]
    outer = list(range(no))
    hole = list(range(no, size))[::-1]
    cap = ears(pts, bridge(pts, outer, hole))
    top = layers * size
    tris += [(a, c, b) for a, b, c in cap] + [(a + top, b + top, c + top) for a, b, c in cap]
    edges = sorted({tuple(sorted(e)) for t in tris for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))})
    return SimpleNamespace(p=p, verts=verts, tris=tris, edges=edges, layers=layers, no=no, nh=nh)
