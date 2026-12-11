from math import floor


class RasterEngine:
    @staticmethod
    def StepLine(x1, y1, x2, y2, target):
        dx, dy = x2 - x1, y2 - y1
        steep = abs(dy) > abs(dx)
        if steep:
            x1, y1, x2, y2, dx, dy = y1, x1, y2, x2, dy, dx
        k = dy / dx if dx else 0
        s = 1 if dx >= 0 else -1
        for x in range(x1, x2 + s, s):
            y = floor(k * (x - x1) + y1 + 0.5)
            target.SetPixel(y if steep else x, x if steep else y, 1)

    @staticmethod
    def DDALine(x1, y1, x2, y2, target):
        n = max(abs(x2 - x1), abs(y2 - y1))
        dx, dy = (x2 - x1) / (n or 1), (y2 - y1) / (n or 1)
        x, y = x1, y1
        for _ in range(n + 1):
            target.SetPixel(floor(x + 0.5), floor(y + 0.5), 1)
            x += dx
            y += dy

    @staticmethod
    def BresenhamLine(x1, y1, x2, y2, target):
        dx, dy = abs(x2 - x1), -abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        e = dx + dy
        target.SetPixel(x1, y1, 1)
        while x1 != x2 or y1 != y2:
            e2 = 2 * e
            if e2 >= dy:
                e += dy
                x1 += sx
            if e2 <= dx:
                e += dx
                y1 += sy
            target.SetPixel(x1, y1, 1)

    @staticmethod
    def WuLine(x1, y1, x2, y2, target):
        steep = abs(y2 - y1) > abs(x2 - x1)
        if steep:
            x1, y1, x2, y2 = y1, x1, y2, x2
        if x1 > x2:
            x1, y1, x2, y2 = x2, y2, x1, y1
        k = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
        for x in range(x1, x2 + 1):
            y = y1 + k * (x - x1)
            low = floor(y)
            part = y - low
            for v, a in ((low, 1 - part), (low + 1, part)):
                target.SetPixel(v if steep else x, x if steep else v, a)

    @staticmethod
    def CastleLine(x1, y1, x2, y2, target):
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        steep = dy > dx
        a, b = (dy, dx) if steep else (dx, dy)
        x, y = a - b, b
        first, second = 's', 'd'
        while x != y and x and y:
            if x > y:
                x -= y
                second = first + second[::-1]
            else:
                y -= x
                first = second + first[::-1]
        if not y:
            path = 's' * a
        elif not x:
            path = 'd' * a
        else:
            path = (second + first[::-1]) * x
        target.SetPixel(x1, y1, 1)
        for move in path:
            if move == 'd' or not steep:
                x1 += sx
            if move == 'd' or steep:
                y1 += sy
            target.SetPixel(x1, y1, 1)

    @staticmethod
    def BresenhamCircle(cx, cy, r, target):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            for a, b in ((x, y), (y, x)):
                target.SetPixel(cx + a, cy + b, 1)
                target.SetPixel(cx - a, cy + b, 1)
                target.SetPixel(cx + a, cy - b, 1)
                target.SetPixel(cx - a, cy - b, 1)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    @staticmethod
    def Plot4(cx, cy, x, y, target):
        target.SetPixel(cx + x, cy + y, 1)
        target.SetPixel(cx - x, cy + y, 1)
        target.SetPixel(cx + x, cy - y, 1)
        target.SetPixel(cx - x, cy - y, 1)

    @staticmethod
    def PittewayEllipse(cx, cy, a, b, target):
        aa, bb = a * a, b * b
        x, y = 0, b
        d = 4 * bb - 4 * aa * b + aa
        while bb * x < aa * y:
            RasterEngine.Plot4(cx, cy, x, y, target)
            x += 1
            if d >= 0:
                y -= 1
                d -= 8 * aa * y
            d += 4 * bb * (2 * x + 1)
        d = bb * (2 * x + 1) ** 2 + 4 * aa * (y - 1) ** 2 - 4 * aa * bb
        while y >= 0:
            RasterEngine.Plot4(cx, cy, x, y, target)
            y -= 1
            if d <= 0:
                x += 1
                d += 8 * bb * x
            d += 4 * aa * (1 - 2 * y)
        for i in range(x + 1, a + 1):
            RasterEngine.Plot4(cx, cy, i, 0, target)
