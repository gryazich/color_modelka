E = 1e-7


def code(x, y, w):
    return ((x < w[0] - E) | (x > w[2] + E) << 1
            | (y < w[1] - E) << 2 | (y > w[3] + E) << 3)


def cohen(s, w, n):
    x1, y1, x2, y2 = s
    while True:
        a, b = code(x1, y1, w), code(x2, y2, w)
        if not a | b:
            return x1, y1, x2, y2
        if a & b:
            return None
        c = a or b
        if c & 3:
            x = w[0] if c & 1 else w[2]
            y = y1 + (y2 - y1) * (x - x1) / (x2 - x1)
        else:
            y = w[1] if c & 4 else w[3]
            x = x1 + (x2 - x1) * (y - y1) / (y2 - y1)
        n[0] += 2
        if c == a:
            x1, y1 = x, y
        else:
            x2, y2 = x, y


def param(s, pairs, n):
    low, high = 0.0, 1.0
    for p, q in pairs:
        if abs(p) < E:
            if q < -E:
                return None
            continue
        t = q / p
        n[0] += 1
        if p < 0:
            low = max(low, t)
        else:
            high = min(high, t)
    if low > high + E:
        return None
    x, y = s[0], s[1]
    dx, dy = s[2] - x, s[3] - y
    n[0] += 4
    return x + low * dx, y + low * dy, x + high * dx, y + high * dy


def liang(s, w, n):
    x, y = s[0], s[1]
    dx, dy = s[2] - x, s[3] - y
    pairs = ((-dx, x - w[0]), (dx, w[2] - x), (-dy, y - w[1]), (dy, w[3] - y))
    return param(s, pairs, n)


def cyrus(s, poly, n):
    x, y = s[0], s[1]
    dx, dy = s[2] - x, s[3] - y
    pairs = []
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        nx, ny = by - ay, ax - bx
        pairs.append((nx * dx + ny * dy, nx * (ax - x) + ny * (ay - y)))
        n[0] += 4
    return param(s, pairs, n)


def middle(s, w, n):
    stack = [((s[0], s[1]), (s[2], s[3]))]
    found = []
    while stack:
        a, b = stack.pop()
        ca, cb = code(a[0], a[1], w), code(b[0], b[1], w)
        if ca & cb:
            continue
        found += [p for p, c in ((a, ca), (b, cb)) if not c]
        if not ca | cb or abs(a[0] - b[0]) + abs(a[1] - b[1]) < E:
            continue
        m = (a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5
        n[0] += 2
        stack += [(a, m), (m, b)]
    return min(found) + max(found) if found else None
