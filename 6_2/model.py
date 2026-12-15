LETTER = [(-50, -70), (-30, -70), (-30, -10), (25, -70), (50, -70), (-5, 0),
          (50, 70), (25, 70), (-30, 10), (-30, 70), (-50, 70)]
DEPTH = 15


def build():
    n = len(LETTER)
    verts = [[x, y, -DEPTH, 1.0] for x, y in LETTER] + [[x, y, DEPTH, 1.0] for x, y in LETTER]
    edges = [(i, (i + 1) % n) for i in range(n)]
    edges += [(i + n, (i + 1) % n + n) for i in range(n)]
    edges += [(i, i + n) for i in range(n)]
    return verts, edges


def transform(m, verts, mat):
    return [mat.apply(m, v) for v in verts]
