from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import buf as core


def parallel(func, p, h, step, *args):
    cuts = np.linspace(0, h, min(h, p.threads * 4) + 1).astype(int)
    with ThreadPoolExecutor(p.threads) as pool:
        jobs = [pool.submit(func, *args, a, b) for a, b in zip(cuts[:-1], cuts[1:])]
        for i, job in enumerate(as_completed(jobs)):
            job.result()
            step((i + 1) / len(jobs))


def conv(src, b, points, weights, p, step):
    out = np.empty(len(src), np.float32)
    parallel(core.conv, p, b.h, step, src, out, b.h, b.w,
             np.array(points), np.array(weights, np.float64), p.mirror)
    return out


def separable(b, weights, p, step):
    r = len(weights) // 2
    rows = [(0, i) for i in range(-r, r + 1)]
    cols = [(i, 0) for i in range(-r, r + 1)]
    temp = conv(b.data, b, rows, weights, p, step)
    return conv(temp, b, cols, weights, p, step)


def kernel(p):
    x = np.arange(p.size) - p.size // 2
    v = np.exp(-x ** 2 / (2 * p.sigma ** 2))
    return v / v.sum()


def gauss(b, p, step):
    return b.new(separable(b, kernel(p), p, step))


def box(b, p, step):
    return b.new(separable(b, np.ones(p.size) / p.size, p, step))


def laplace(b, p, step, count):
    points = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    weights = [1 + count * p.k] + [-p.k] * count
    return b.new(conv(b.data, b, points[:count + 1], weights, p, step))


def laplace4(b, p, step):
    return laplace(b, p, step, 4)


def laplace8(b, p, step):
    return laplace(b, p, step, 8)


def unsharp(b, p, step):
    blur = separable(b, kernel(p), p, step)
    return b.new(b.data + p.k * (b.data - blur))


def element(p):
    r = p.size // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    masks = {'Квадрат': x == x, 'Крест': (x == 0) | (y == 0),
             'Эллипс': x * x + y * y <= r * r + r,
             'Горизонталь': y == 0, 'Вертикаль': x == 0}
    return np.argwhere(masks[p.shape]) - r


def rank(b, p, step, high):
    out = np.empty_like(b.data)
    parallel(core.rank, p, b.h, step, b.data, out, b.h, b.w, element(p), high, p.mirror)
    return b.new(out)


def erode(b, p, step):
    return rank(b, p, step, False)


def dilate(b, p, step):
    return rank(b, p, step, True)


def opening(b, p, step):
    return dilate(erode(b, p, step), p, step)


def closing(b, p, step):
    return erode(dilate(b, p, step), p, step)


def minus(a, b):
    return a.new(a.data.astype(int) - b.data)


def gradient(b, p, step):
    return minus(dilate(b, p, step), erode(b, p, step))


def tophat(b, p, step):
    return minus(b, opening(b, p, step))


def blackhat(b, p, step):
    return minus(closing(b, p, step), b)


def threshold(b, p, step):
    total = np.zeros((b.h + 1) * (b.w + 1), np.int64)
    core.integral(b.data, total, b.h, b.w)
    out = np.empty_like(b.data)
    parallel(core.local, p, b.h, step, b.data, out, total, b.h, b.w, p.size // 2, p.shift)
    return b.new(out)


OPS = {'Гаусс': gauss, 'Бокс': box, 'Лапласиан 4': laplace4, 'Лапласиан 8': laplace8,
       'Нерезкая маска': unsharp, 'Эрозия': erode, 'Дилатация': dilate,
       'Открытие': opening, 'Закрытие': closing, 'Градиент': gradient,
       'Top-Hat': tophat, 'Black-Hat': blackhat, 'Локальный порог': threshold}
SHAPES = ['Квадрат', 'Крест', 'Эллипс', 'Горизонталь', 'Вертикаль']
