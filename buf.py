import numpy as np
from PIL import Image


class Buf:
    def __init__(self, data, edge='edge'):
        self.data = data
        self.edge = edge

    @staticmethod
    def load(path):
        img = Image.open(path).convert('RGB')
        return Buf(np.array(img, np.float32))

    def new(self, data):
        return Buf(data, self.edge)

    def clip(self):
        return self.new(np.clip(self.data, 0, 255))

    def image(self):
        return Image.fromarray(np.clip(self.data, 0, 255).astype(np.uint8))

    def shifts(self, points):
        h, w = self.data.shape[:2]
        r = max(max(abs(y), abs(x)) for y, x in points)
        pad = np.pad(self.data, ((r, r), (r, r), (0, 0)), self.edge)
        for y, x in points:
            yield pad[r + y:r + y + h, r + x:r + x + w]

    def binary(self, level):
        gray = self.data.mean(axis=2, keepdims=True)
        return self.new(np.repeat((gray >= level) * np.float32(255), 3, axis=2))

    def hist(self):
        gray = np.array(self.image().convert('L'))
        return np.bincount(gray.ravel(), minlength=256)
