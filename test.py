import random
from time import perf_counter
import numpy as np
import lines, polys, tree
W = (0, 0, 10, 10)
box = [(0, 0), (10, 0), (10, 10), (0, 10)]
cases = {'на границе': (-5, 0, 15, 0), 'точка в вершине': (10, 10, 10, 10),
         'через вершины': (-1, -1, 11, 11), 'касание вершины': (-1, 1, 1, -1),
         'параллельно вне': (-1, 11, 11, 11), 'внутри': (1, 1, 2, 3)}
for name, s in cases.items():
    out = [f(s, box if f is lines.cyrus else W, [0]) for f in (lines.cohen, lines.liang, lines.middle, lines.cyrus)]
    print(name, [o and tuple(round(v, 3) for v in o) for o in out])
for name, rings in {'вершины': [[(-5, -5), (15, 15), (-5, 15)]], 'дыра': [[(-2, -2), (12, -2), (12, 12), (-2, 12)], [(3, 3), (6, 3), (6, 6)]],
                    'распад': [[(1, -5), (3, 5), (5, -5), (7, 5), (9, -5), (9, -8), (1, -8)]], 'бант': [[(1, 1), (9, 9), (9, 1), (1, 9)]]}.items():
    print(name, polys.weiler(rings, W))
random.seed(1)
data = [tuple(random.uniform(-10, 20) for i in range(4)) for j in range(100000)]
for f in (lines.cohen, lines.liang, lines.middle, lines.cyrus):
    n = [0]; t = perf_counter()
    for s in data: f(s, box if f is lines.cyrus else W, n)
    print(f.__name__, round(perf_counter() - t, 3), n[0] / len(data))
big = tree.random(500000); w = np.array([300., 300, 450, 450])
for depth in (0, 3, 5, 7, 9):
    t = perf_counter(); q = tree.Tree(big, depth); b = perf_counter() - t
    t = perf_counter()
    for i in range(20): r = tree.fast(big[q.query(w)], w)
    print('depth', depth, 'build', round(b, 2), 'ms', round((perf_counter() - t) * 50, 1), len(r), len(tree.fast(big, w)))
