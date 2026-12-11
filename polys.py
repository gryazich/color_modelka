E = 1e-7
count = [0]


def edges(rings):
    return [(a, b) for r in rings for a, b in zip(r, r[1:] + r[:1])]


def inside(p, sides):
    hit = False
    for (ax, ay), (bx, by) in sides:
        if (ay > p[1]) != (by > p[1]):
            count[0] += 2
            hit ^= p[0] < ax + (p[1] - ay) * (bx - ax) / (by - ay)
    return hit


def cross(ax, ay, bx, by):
    count[0] += 2
    return ax * by - ay * bx


def cuts(a, b, other):
    dx, dy = b[0] - a[0], b[1] - a[1]
    size = dx * dx + dy * dy
    count[0] += 2
    if size < E:
        return []
    found = [0.0, 1.0]
    for c, d in other:
        ex, ey = d[0] - c[0], d[1] - c[1]
        den = cross(dx, dy, ex, ey)
        cx, cy = c[0] - a[0], c[1] - a[1]
        if abs(den) > E:
            count[0] += 2
            u = cross(cx, cy, dx, dy) / den
            if -E <= u <= 1 + E:
                found.append(cross(cx, cy, ex, ey) / den)
        elif abs(cross(cx, cy, dx, dy)) < E:
            found += [((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / size for p in (c, d)]
    found = sorted(t for t in found if -E <= t <= 1 + E)
    count[0] += 2 * len(found)
    points = [(round(a[0] + t * dx, 6), round(a[1] + t * dy, 6)) for t in found]
    return [(p, q) for p, q in zip(points, points[1:]) if p != q]


def on(p, sides):
    for (ax, ay), (bx, by) in sides:
        near = abs(cross(bx - ax, by - ay, p[0] - ax, p[1] - ay)) < 1e-5
        count[0] += 2
        if near and (p[0] - ax) * (p[0] - bx) + (p[1] - ay) * (p[1] - by) <= E:
            return True
    return False


def weiler(rings, w):
    x1, y1, x2, y2 = w
    frame = edges([[(x1, y1), (x2, y1), (x2, y2), (x1, y2)]])
    sides = edges(rings)
    keep = set()
    for a, b in sides:
        for p, q in cuts(a, b, frame + sides):
            x, y = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if not (x1 - E <= x <= x2 + E and y1 - E <= y <= y2 + E):
                continue
            if on((x, y), frame):
                inner = (x + ((x1 + x2) / 2 - x) * 1e-6, y + ((y1 + y2) / 2 - y) * 1e-6)
                if not inside(inner, sides):
                    continue
            keep ^= {tuple(sorted((p, q)))}
    for a, b in frame:
        for p, q in cuts(a, b, sides):
            m = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            if not on(m, sides) and inside(m, sides):
                keep ^= {tuple(sorted((p, q)))}
    return chain(keep)


def chain(keep):
    near = {}
    for p, q in keep:
        near.setdefault(p, []).append(q)
        near.setdefault(q, []).append(p)
    result = []
    for start in near:
        ring, p = [], start
        while near[p]:
            q = near[p].pop()
            near[q].remove(p)
            ring.append(p)
            p = q
        if ring:
            result.append(ring)
    return result


def hodgman(poly, w):
    for axis, limit, sign in ((0, w[0], 1), (0, w[2], -1), (1, w[1], 1), (1, w[3], -1)):
        out = []
        for a, b in zip(poly[-1:] + poly[:-1], poly):
            da, db = sign * (a[axis] - limit), sign * (b[axis] - limit)
            if (da >= -E) != (db >= -E):
                t = da / (da - db)
                count[0] += 3
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            if db >= -E:
                out.append(b)
        poly = out
    return poly
