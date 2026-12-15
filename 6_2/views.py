import math

W, H = 420, 340
ROOT2, ROOT6 = math.sqrt(2), math.sqrt(6)
PICKS = {
    'Изометрия': lambda p: ((p[0] - p[2]) / ROOT2, (-p[0] + 2 * p[1] - p[2]) / ROOT6),
    'Oxy': lambda p: (p[0], p[1]),
    'Oxz': lambda p: (p[0], p[2]),
    'Oyz': lambda p: (p[1], p[2]),
}
NAMES = {'Oxy': ('x', 'y'), 'Oxz': ('x', 'z'), 'Oyz': ('y', 'z')}


class View:
    def __init__(self, canvas, name):
        self.canvas, self.name, self.pick = canvas, name, PICKS[name]
        self.scale, self.center = 1.0, (0.0, 0.0)

    def fit(self, points):
        uv = [self.pick(p) for p in points]
        us, vs = [p[0] for p in uv], [p[1] for p in uv]
        self.center = ((min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2)
        self.scale = 0.8 * min(W / max(max(us) - min(us), 1e-6), H / max(max(vs) - min(vs), 1e-6))

    def zoom(self, factor):
        self.scale = min(max(self.scale * factor, 0.01), 1e5)

    def to(self, uv):
        return (W / 2 + (uv[0] - self.center[0]) * self.scale, H / 2 - (uv[1] - self.center[1]) * self.scale)

    def draw(self, world, edges, axis):
        c = self.canvas
        c.delete('all')
        if self.name in NAMES:
            self.grid()
        else:
            self.axes3d()
        for a, b in edges:
            c.create_line(*self.to(self.pick(world[a])), *self.to(self.pick(world[b])), fill='#1f3a93')
        if axis:
            c.create_line(*self.to(self.pick(axis[0])), *self.to(self.pick(axis[1])), fill='orange', dash=(5, 3), width=2)
        c.create_text(8, 8, text=self.name, anchor='nw', font=('Arial', 11, 'bold'))
        c.create_text(W - 8, 8, text='Масштаб {:.3g}'.format(self.scale), anchor='ne')

    def step(self):
        raw = 70 / self.scale
        base = 10 ** math.floor(math.log10(raw))
        return next(s * base for s in (1, 2, 5, 10) if s * base >= raw)

    def grid(self):
        c, s = self.canvas, self.step()
        nu, nv = NAMES[self.name]
        u0, u1 = self.center[0] - W / 2 / self.scale, self.center[0] + W / 2 / self.scale
        v0, v1 = self.center[1] - H / 2 / self.scale, self.center[1] + H / 2 / self.scale
        for i in range(math.ceil(u0 / s), math.floor(u1 / s) + 1):
            x = self.to((i * s, 0))[0]
            c.create_line(x, 0, x, H, fill='#dddddd')
            c.create_text(x + 2, H - 8, text='{:g}'.format(i * s), anchor='w', fill='gray')
        for i in range(math.ceil(v0 / s), math.floor(v1 / s) + 1):
            y = self.to((0, i * s))[1]
            c.create_line(0, y, W, y, fill='#dddddd')
            c.create_text(W - 4, y - 6, text='{:g}'.format(i * s), anchor='e', fill='gray')
        ox, oy = self.to((0, 0))
        c.create_line(0, oy, W, oy, fill='#c0392b', width=2)
        c.create_line(ox, 0, ox, H, fill='#27ae60', width=2)
        c.create_text(W - 8, oy + 12, text=nu, anchor='e', fill='#c0392b', font=('Arial', 11, 'bold'))
        c.create_text(ox + 8, 24, text=nv, anchor='w', fill='#27ae60', font=('Arial', 11, 'bold'))
        c.create_text(W - 8, 24, text='Шаг сетки {:g}'.format(s), anchor='ne')

    def axes3d(self):
        c = self.canvas
        o = self.to((0, 0))
        for p, color, name in (((120, 0, 0), '#c0392b', 'x'), ((0, 120, 0), '#27ae60', 'y'), ((0, 0, 120), '#2980b9', 'z')):
            e = self.to(self.pick(p))
            c.create_line(*o, *e, fill=color, width=2, arrow='last')
            c.create_text(e[0] + 8, e[1] - 8, text=name, fill=color, font=('Arial', 11, 'bold'))
