import math
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
import numpy as np
from PIL import Image, ImageTk
import mat
import model
import render

W, H = 420, 340
MODES = ['Тело', 'Тело без Z-буфера', 'Каркас', 'Каркас с отсечением']
VIEWS = [('Oxy', 0, 1, 'x', 'y'), ('Oxz', 0, 2, 'x', 'z'), ('Oyz', 1, 2, 'y', 'z')]


class App:
    def __init__(self, root):
        self.root = root
        self.m = mat.eye()
        self.run = False
        self.cam = SimpleNamespace(yaw=0.6, pitch=0.4, dist=380, fov=45, target=(0, 0, 50))
        side = ttk.Frame(root, padding=4)
        side.pack(side='left', fill='y')
        self.seed = self.entries(side, 'Seed  Слои', [1, 1], 'Сгенерировать', self.generate)
        self.info = ttk.Label(side, justify='left')
        self.info.pack(anchor='w')
        frame = ttk.Frame(side)
        frame.pack()
        self.table = [[ttk.Label(frame, width=9) for _ in range(4)] for _ in range(4)]
        self.move_f = self.entries(side, 'Перенос', [0, 0, 0], 'Применить', self.move)
        self.size_f = self.entries(side, 'Масштаб', [1, 1, 1], 'Применить', self.size)
        self.turn_f = self.entries(side, 'Поворот, градусов', [30], 'Вокруг оси', self.turn)
        self.axis = ttk.Combobox(side, values=['Ox', 'Oy', 'Oz'], state='readonly', width=6)
        self.axis.current(2)
        self.axis.pack()
        self.p1 = self.entries(side, 'P1', [20, 0, 0], None, None)
        self.p2 = self.entries(side, 'P2', [20, 60, 80], None, None)
        self.spin_f = self.entries(side, 'Угол', [30], 'Вокруг P1P2', self.spin)
        ttk.Button(side, text='Вращать', command=self.play).pack(fill='x')
        ttk.Button(side, text='Сброс', command=self.reset).pack(fill='x')
        self.light = [tk.Scale(side, from_=-300, to=300, orient='horizontal', command=self.draw,
                               label=n) for n in 'XYZ']
        for s, v in zip(self.light, [150, 200, -250]):
            s.set(v)
            s.pack(fill='x')
        self.mode = ttk.Combobox(side, values=MODES, state='readonly')
        self.mode.current(0)
        self.mode.pack(fill='x')
        self.mode.bind('<<ComboboxSelected>>', self.draw)
        view = ttk.Frame(root)
        view.pack(side='left')
        self.main = self.canvas(view, 0, 0)
        self.ortho = [self.canvas(view, 0, 1), self.canvas(view, 1, 0), self.canvas(view, 1, 1)]
        self.main.bind('<B1-Motion>', self.orbit)
        self.main.bind('<ButtonPress-1>', lambda e: setattr(self, 'last', (e.x, e.y)))
        self.main.bind('<MouseWheel>', lambda e: self.zoom(e.delta > 0))
        self.main.bind('<Button-4>', lambda e: self.zoom(True))
        self.main.bind('<Button-5>', lambda e: self.zoom(False))
        self.last = (0, 0)
        self.generate()

    def canvas(self, parent, row, col):
        c = tk.Canvas(parent, width=W, height=H, bg='white')
        c.grid(row=row, column=col)
        return c

    def entries(self, parent, title, values, button, command):
        box = ttk.LabelFrame(parent, text=title)
        box.pack(fill='x')
        row = ttk.Frame(box)
        row.pack()
        items = []
        for v in values:
            e = ttk.Entry(row, width=6)
            e.insert(0, v)
            e.pack(side='left')
            items.append(e)
        if button:
            ttk.Button(box, text=button, command=command).pack(fill='x')
        return items

    def nums(self, items):
        return [float(e.get()) for e in items]

    def safe(self, func):
        try:
            func()
        except ValueError:
            self.info['text'] = 'Неверное число'

    def generate(self):
        self.safe(lambda: self.build(int(self.seed[0].get()), max(1, int(self.seed[1].get()))))

    def build(self, seed, layers):
        self.model = model.generate(seed, layers)
        self.cam.target = (0, 0, self.model.p.height / 2)
        self.m = mat.eye()
        self.draw()

    def apply(self, m):
        self.m = mat.mul(m, self.m)
        self.draw()

    def move(self):
        self.safe(lambda: self.apply(mat.translate(*self.nums(self.move_f))))

    def size(self):
        self.safe(lambda: self.apply(mat.scale(*self.nums(self.size_f))))

    def turn(self):
        turns = {'Ox': mat.rot_x, 'Oy': mat.rot_y, 'Oz': mat.rot_z}
        self.safe(lambda: self.apply(turns[self.axis.get()](self.nums(self.turn_f)[0])))

    def spin(self):
        p1, p2 = self.nums(self.p1), self.nums(self.p2)
        if p1 == p2:
            self.info['text'] = 'P1 равно P2'
            return
        self.safe(lambda: self.apply(mat.rot_axis(p1, p2, self.nums(self.spin_f)[0])))

    def play(self):
        self.run = not self.run
        self.tick()

    def tick(self):
        if self.run:
            self.spin()
            self.root.after(30, self.tick)

    def reset(self):
        self.m = mat.eye()
        self.draw()

    def orbit(self, event):
        self.cam.yaw -= (event.x - self.last[0]) * 0.01
        self.cam.pitch = max(-1.5, min(1.5, self.cam.pitch + (event.y - self.last[1]) * 0.01))
        self.last = (event.x, event.y)
        self.draw()

    def zoom(self, near):
        self.cam.fov = max(15, min(100, self.cam.fov * (0.9 if near else 1.1)))
        self.draw()

    def axis_line(self):
        p1, p2 = self.nums(self.p1), self.nums(self.p2)
        u = mat.unit(mat.sub(p2, p1))
        return [[p1[k] - 250 * u[k] for k in range(3)] + [1.0], [p2[k] + 250 * u[k] for k in range(3)] + [1.0]]

    def draw(self, *args):
        if not hasattr(self, 'model'):
            return
        light = tuple(s.get() for s in self.light)
        s = render.build(self.model, self.m, self.cam, W, H, light)
        self.draw_main(s)
        for c, view in zip(self.ortho, VIEWS):
            self.draw_ortho(c, s.world, view)
        self.show(s)

    def draw_main(self, s):
        c, mode = self.main, self.mode.get()
        c.delete('all')
        if mode.startswith('Тело'):
            self.photo = ImageTk.PhotoImage(Image.fromarray(render.solid(s, mode == 'Тело')))
            c.create_image(0, 0, image=self.photo, anchor='nw')
        else:
            for a, b in render.wire(s, mode == 'Каркас с отсечением'):
                c.create_line(*a, *b)
        try:
            ends = render.project([mat.apply(s.full, v) for v in self.axis_line()], W, H)
        except ValueError:
            return
        if all(ends[1]):
            c.create_line(*ends[0][0][:2], *ends[0][1][:2], fill='red', dash=(5, 3), width=2)
        c.create_text(10, 10, text='P1P2', fill='red', anchor='w')

    def draw_ortho(self, c, world, view):
        name, iu, iv, nu, nv = view
        c.delete('all')
        pts = [(v[iu], v[iv]) for v in world]
        us, vs = [p[0] for p in pts], [p[1] for p in pts]
        cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        k = 0.8 * min(W / max(max(us) - min(us), 1e-6), H / max(max(vs) - min(vs), 1e-6))
        to = lambda p: (W / 2 + (p[0] - cu) * k, H / 2 - (p[1] - cv) * k)
        self.grid_lines(c, to, k, cu, cv, nu, nv)
        m = self.model
        size = m.no + m.nh
        picks = sorted({round(i * m.layers / min(m.layers, 4)) for i in range(min(m.layers, 4) + 1)})
        for l in picks:
            for a, b in ((0, m.no), (m.no, size)):
                ring = [to(pts[l * size + i]) for i in range(a, b)]
                c.create_polygon(*[q for p in ring for q in p], outline='black', fill='')
        for i in range(size):
            c.create_line(*to(pts[i]), *to(pts[m.layers * size + i]), fill='gray')
        axis = [(v[iu], v[iv]) for v in self.axis_line()]
        c.create_line(*to(axis[0]), *to(axis[1]), fill='red', dash=(5, 3))
        c.create_text(8, 8, text=name, anchor='nw')

    def grid_lines(self, c, to, k, cu, cv, nu, nv):
        raw = 70 / k
        step = next(s * 10 ** math.floor(math.log10(raw)) for s in (1, 2, 5, 10) if s * 10 ** math.floor(math.log10(raw)) >= raw)
        u0, u1 = cu - W / 2 / k, cu + W / 2 / k
        v0, v1 = cv - H / 2 / k, cv + H / 2 / k
        for i in range(math.ceil(u0 / step), math.floor(u1 / step) + 1):
            x = to((i * step, 0))[0]
            c.create_line(x, 0, x, H, fill='#ddd', width=2 if i == 0 else 1)
            c.create_text(x + 2, H - 8, text='{:g}'.format(i * step), anchor='w', fill='gray')
        for i in range(math.ceil(v0 / step), math.floor(v1 / step) + 1):
            y = to((0, i * step))[1]
            c.create_line(0, y, W, y, fill='#ddd', width=2 if i == 0 else 1)
            c.create_text(W - 4, y - 6, text='{:g}'.format(i * step), anchor='e', fill='gray')
        c.create_text(W - 8, 20, text=nu + ' - горизонталь, ' + nv + ' - вертикаль', anchor='e')
        c.create_text(W - 8, 36, text='Шаг сетки: {:g}'.format(step), anchor='e')

    def show(self, s):
        m = self.model
        center = render.stats(m, s.world)
        e = len(m.verts) - len(m.edges) + len(m.tris)
        self.info['text'] = ('V={} E={} F={}\nV-E+F={} {}\nЦентр: {:.1f} {:.1f} {:.1f}\nПлощадь: {:.0f}\n'
                             'Зубьев {} Углов {}').format(len(m.verts), len(m.edges), len(m.tris), e,
                             'OK' if e == 0 else 'Ошибка', *center, s.area, m.p.n, m.p.m)
        for i in range(4):
            for j in range(4):
                self.table[i][j]['text'] = '{:8.3f}'.format(self.m[i][j])
                self.table[i][j].grid(row=i, column=j)


root = tk.Tk()
root.title('3D')
App(root)
root.mainloop()
