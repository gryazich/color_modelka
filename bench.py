import math
import random
from time import perf_counter
from engine import RasterEngine as E
from grid import VirtualGrid

LINES = {'Пошаговый': E.StepLine, 'ЦДА': E.DDALine,
         'Брезенхем': E.BresenhamLine, 'Ву': E.WuLine,
         'Кастл-Питвей': E.CastleLine}
CURVES = {'Окружность': E.BresenhamCircle, 'Эллипс': E.PittewayEllipse}
COUNTS = [25000, 50000, 75000, 100000]
LENGTHS = [10, 25, 50, 100]


def lines(count, length):
    random.seed(1)
    angles = [random.uniform(0, 2 * math.pi) for _ in range(count)]
    return [(0, 0, round(length * math.cos(a)), round(length * math.sin(a)))
            for a in angles]


def curves(name, count):
    random.seed(2)
    extra = 1 if name == 'Окружность' else 2
    return [(0, 0) + tuple(random.randint(1, 50) for _ in range(extra))
            for _ in range(count)]


def measure(func, items):
    grid = VirtualGrid(256)
    start = perf_counter()
    for item in items:
        func(*item, grid)
    return perf_counter() - start


def tasks():
    for name, func in LINES.items():
        for n in COUNTS:
            yield 'count', name, n, func, lines(n, 20)
        for size in LENGTHS:
            yield 'length', name, size, func, lines(10000, size)
    for name, func in CURVES.items():
        for n in COUNTS:
            yield 'count', name, n // 2, func, curves(name, n // 2)


def run(grid, step):
    grid.results.clear()
    total = len(LINES) * 8 + len(CURVES) * 4
    for i, (group, name, x, func, items) in enumerate(tasks()):
        grid.add(group, name, x, measure(func, items))
        step((i + 1) / total)
