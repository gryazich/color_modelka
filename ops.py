import numpy as np

CROSS = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
FULL = CROSS + [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def conv(buf, points, weights, step):
    out = np.zeros_like(buf.data)
    for i, (part, weight) in enumerate(zip(buf.shifts(points), weights)):
        out += part * weight
        step((i + 1) / len(points))
    return buf.new(out)


def separable(buf, core, step):
    r = len(core) // 2
    rows = [(0, i) for i in range(-r, r + 1)]
    cols = [(i, 0) for i in range(-r, r + 1)]
    temp = conv(buf, rows, core, lambda v: step(v / 2))
    return conv(temp, cols, core, lambda v: step(0.5 + v / 2))


def box(buf, p, step):
    return separable(buf, np.ones(p.size) / p.size, step)


def gauss(buf, p, step):
    x = np.arange(p.size) - p.size // 2
    core = np.exp(-x ** 2 / (2 * p.sigma ** 2))
    return separable(buf, core / core.sum(), step)


def laplace(buf, points, k, step):
    n = len(points) - 1
    return conv(buf, points, [1 + n * k] + [-k] * n, step)


def laplace4(buf, p, step):
    return laplace(buf, CROSS, p.k, step)


def laplace8(buf, p, step):
    return laplace(buf, FULL, p.k, step)


def unsharp(buf, p, step):
    blur = gauss(buf, p, step)
    return buf.new(buf.data + p.k * (buf.data - blur.data))


def element(shape, size):
    r = size // 2
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    masks = {
        'Квадрат': np.ones_like(x, bool),
        'Крест': (x == 0) | (y == 0),
        'Эллипс': x * x + y * y <= r * r + r,
        'Горизонталь': y == 0,
        'Вертикаль': x == 0,
    }
    return [(int(a) - r, int(b) - r) for a, b in np.argwhere(masks[shape])]


def morph(buf, p, func, step):
    points = element(p.shape, p.size)
    out = buf.data.copy()
    for i, part in enumerate(buf.shifts(points)):
        out = func(out, part)
        step((i + 1) / len(points))
    return buf.new(out)


def erode(buf, p, step):
    return morph(buf, p, np.minimum, step)


def dilate(buf, p, step):
    return morph(buf, p, np.maximum, step)


def opening(buf, p, step):
    return dilate(erode(buf, p, step), p, step)


def closing(buf, p, step):
    return erode(dilate(buf, p, step), p, step)


def gradient(buf, p, step):
    return buf.new(dilate(buf, p, step).data - erode(buf, p, step).data)


def tophat(buf, p, step):
    return buf.new(buf.data - opening(buf, p, step).data)


def blackhat(buf, p, step):
    return buf.new(closing(buf, p, step).data - buf.data)


OPS = {
    'Гаусс': gauss,
    'Бокс': box,
    'Лапласиан 4': laplace4,
    'Лапласиан 8': laplace8,
    'Нерезкая маска': unsharp,
    'Эрозия': erode,
    'Дилатация': dilate,
    'Открытие': opening,
    'Закрытие': closing,
    'Градиент': gradient,
    'Top-Hat': tophat,
    'Black-Hat': blackhat,
}
SHAPES = ['Квадрат', 'Крест', 'Эллипс', 'Горизонталь', 'Вертикаль']
