import numpy as np

E = 1e-7


class Tree:
    def __init__(self, data, depth=7):
        self.data = data
        self.low = np.minimum(data[:, :2], data[:, 2:])
        self.high = np.maximum(data[:, :2], data[:, 2:])
        self.root = self.build(np.arange(len(data)), depth)

    def build(self, ids, depth):
        low, high = self.low[ids], self.high[ids]
        a, b = low.min(0), high.max(0)
        if depth == 0 or len(ids) <= 256:
            return a, b, ids, []
        mid = (a + b) / 2
        left, right = high <= mid, low > mid
        fit = (left | right).all(1)
        key = right[:, 0] + 2 * right[:, 1]
        parts = [ids[fit & (key == k)] for k in range(4)]
        kids = [self.build(p, depth - 1) for p in parts if len(p)]
        return a, b, ids[~fit], kids

    def query(self, w):
        found, stack = [np.empty(0, int)], [self.root]
        while stack:
            a, b, ids, kids = stack.pop()
            if a[0] > w[2] or a[1] > w[3] or b[0] < w[0] or b[1] < w[1]:
                continue
            found.append(ids)
            stack += kids
        return np.concatenate(found)


def codes(x, y, w):
    return ((x < w[0] - E) * 1 | (x > w[2] + E) * 2
            | (y < w[1] - E) * 4 | (y > w[3] + E) * 8)


def fast(data, w):
    x1, y1, x2, y2 = data.T
    data = data[(codes(x1, y1, w) & codes(x2, y2, w)) == 0]
    start, step = data[:, :2], data[:, 2:] - data[:, :2]
    p = np.hstack([-step, step])
    q = np.hstack([start - w[:2], w[2:] - start])
    t = q / np.where(np.abs(p) < E, 1, p)
    low = np.where(p < -E, t, 0).max(1).clip(0)
    high = np.where(p > E, t, 1).min(1).clip(None, 1)
    ok = (low <= high + E) & ~((np.abs(p) < E) & (q < -E)).any(1)
    part = np.hstack([start + low[:, None] * step, start + high[:, None] * step])
    return part[ok]


def random(count):
    r = np.random.RandomState(1)
    start = r.uniform(0, 1000, (count, 2))
    return np.hstack([start, start + r.uniform(-5, 5, (count, 2))])


def picture(q, w):
    part = fast(q.data[q.query(w)], w)
    t = np.linspace(0, 1, 6)[:, None, None]
    points = part[:, :2] + t * (part[:, 2:] - part[:, :2])
    p = (points.reshape(-1, 2) * 0.62).astype(int)
    p = p[((p >= 0) & (p < 620)).all(1)]
    img = np.full((620, 620, 3), 255, np.uint8)
    img[619 - p[:, 1], p[:, 0]] = (0, 140, 0)
    return img, len(part)
