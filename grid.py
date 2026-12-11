class VirtualGrid:
    def __init__(self, size):
        self.size = size
        self.half = size // 2
        self.results = {}
        self.clear()

    def clear(self):
        self.data = [[0.0] * self.size for _ in range(self.size)]

    def SetPixel(self, x, y, intensity):
        col, row = x + self.half, self.half - y
        if 0 <= col < self.size and 0 <= row < self.size:
            if intensity > self.data[row][col]:
                self.data[row][col] = intensity

    def add(self, group, name, x, time):
        self.results.setdefault((group, name), []).append((x, time))
