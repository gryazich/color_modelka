import numpy as np
from numba import njit
from PIL import Image


@njit(nogil=True)
def edge(i, n, mirror):
    if not mirror or n == 1:
        return min(max(i, 0), n - 1)
    i = abs(i) % (2 * n - 2)
    return i if i < n else 2 * n - 2 - i


@njit(nogil=True)
def conv(src, dst, h, w, points, weights, mirror, top, bottom):
    for y in range(top, bottom):
        for x in range(w):
            for c in range(3):
                total = 0.0
                for i in range(len(weights)):
                    row = edge(y + points[i, 0], h, mirror)
                    col = edge(x + points[i, 1], w, mirror)
                    total += src[(row * w + col) * 3 + c] * weights[i]
                dst[(y * w + x) * 3 + c] = total


@njit(nogil=True)
def rank(src, dst, h, w, points, high, mirror, top, bottom):
    for y in range(top, bottom):
        for x in range(w):
            for c in range(3):
                best = src[(y * w + x) * 3 + c]
                for i in range(len(points)):
                    row = edge(y + points[i, 0], h, mirror)
                    col = edge(x + points[i, 1], w, mirror)
                    v = src[(row * w + col) * 3 + c]
                    best = max(best, v) if high else min(best, v)
                dst[(y * w + x) * 3 + c] = best


@njit(nogil=True)
def integral(src, total, h, w):
    for y in range(h):
        line = 0
        for x in range(w):
            p = (y * w + x) * 3
            line += (int(src[p]) + int(src[p + 1]) + int(src[p + 2])) // 3
            total[(y + 1) * (w + 1) + x + 1] = total[y * (w + 1) + x + 1] + line


@njit(nogil=True)
def local(src, dst, total, h, w, r, shift, top, bottom):
    s = w + 1
    for y in range(top, bottom):
        a, b = max(y - r, 0), min(y + r + 1, h)
        for x in range(w):
            c, d = max(x - r, 0), min(x + r + 1, w)
            area = total[b * s + d] - total[a * s + d] - total[b * s + c] + total[a * s + c]
            p = (y * w + x) * 3
            gray = (int(src[p]) + int(src[p + 1]) + int(src[p + 2])) // 3
            v = 255 if gray > area / ((b - a) * (d - c)) - shift else 0
            dst[p] = dst[p + 1] = dst[p + 2] = v


class Buf:
    def __init__(self, data, h, w):
        self.data, self.h, self.w = data, h, w

    @staticmethod
    def load(path):
        img = Image.open(path).convert('RGB')
        return Buf(np.frombuffer(img.tobytes(), np.uint8).copy(), img.height, img.width)

    def new(self, data):
        return Buf(np.clip(np.rint(data), 0, 255).astype(np.uint8), self.h, self.w)

    def image(self):
        return Image.frombytes('RGB', (self.w, self.h), self.data.tobytes())

    def hist(self):
        return np.bincount(np.array(self.image().convert('L')).ravel(), minlength=256)
