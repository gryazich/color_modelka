import tkinter as tk
from tkinter import ttk
import mat
import model
from views import View, W, H

LIMITS = {'move': 10000, 'scale': 20, 'angle': 360, 'point': 10000}
RESULT = 1000000


class App:
    def __init__(self, root):
        self.root = root
        self.verts, self.edges = model.build()
        self.m = mat.eye()
        side = ttk.Frame(root, padding=4)
        side.pack(side='left', fill='y')
        self.move = self.fields(side, 'Перенос  X Y Z', [0, 0, 0], 'Применить перенос', self.do_move)
        self.size = self.fields(side, 'Масштаб  X Y Z', [1, 1, 1], 'Применить масштаб', self.do_size)
        self.p1 = self.fields(side, 'Точка P1', [20, 10, 0], None, None)
        self.p2 = self.fields(side, 'Точка P2', [20, 10, 100], None, None)
        self.angle = self.fields(side, 'Угол, градусов', [45], 'Применить поворот', self.do_turn)
        ttk.Button(side, text='Вписать во все виды', command=self.fit).pack(fill='x', pady=2)
        ttk.Button(side, text='Сброс преобразований', command=self.reset).pack(fill='x')
        self.info = ttk.Label(side, justify='left')
        self.info.pack(anchor='w', pady=4)
        frame = ttk.LabelFrame(side, text='Матрица M')
        frame.pack()
        self.table = [[ttk.Label(frame, width=9, anchor='e') for _ in range(4)] for _ in range(4)]
        for i in range(4):
            for j in range(4):
                self.table[i][j].grid(row=i, column=j)
        area = ttk.Frame(root)
        area.pack(side='left')
        self.views = []
        for k, name in enumerate(('Изометрия', 'Oxy', 'Oxz', 'Oyz')):
            c = tk.Canvas(area, width=W, height=H, bg='white')
            c.grid(row=k // 2, column=k % 2)
            view = View(c, name)
            c.bind('<MouseWheel>', lambda e, v=view: self.wheel(v, e.delta > 0))
            c.bind('<Button-4>', lambda e, v=view: self.wheel(v, True))
            c.bind('<Button-5>', lambda e, v=view: self.wheel(v, False))
            self.views.append(view)
        self.fit()

    def fields(self, parent, title, values, button, command):
        box = ttk.LabelFrame(parent, text=title)
        box.pack(fill='x', pady=2)
        row = ttk.Frame(box)
        row.pack()
        items = []
        for v in values:
            e = ttk.Entry(row, width=7)
            e.insert(0, v)
            e.pack(side='left')
            items.append(e)
        if button:
            ttk.Button(box, text=button, command=command).pack(fill='x')
        return items

    def read(self, items, key):
        try:
            values = [float(e.get()) for e in items]
        except ValueError:
            self.info['text'] = 'Неверное число'
            return None
        if any(abs(v) > LIMITS[key] for v in values):
            self.info['text'] = 'Значение вне диапазона'
            return None
        return values

    def apply(self, a):
        m = mat.mul(a, self.m)
        if any(abs(v) > RESULT for row in mat.apply_all(m, self.verts) for v in row[:3]):
            self.info['text'] = 'Слишком большие координаты'
            return
        self.m = m
        self.draw()

    def do_move(self):
        v = self.read(self.move, 'move')
        if v:
            self.apply(mat.translate(*v))

    def do_size(self):
        v = self.read(self.size, 'scale')
        if v:
            self.apply(mat.scale(*v))

    def do_turn(self):
        p1, p2 = self.read(self.p1, 'point'), self.read(self.p2, 'point')
        a = self.read(self.angle, 'angle')
        if not (p1 and p2 and a):
            return
        if p1 == p2:
            self.info['text'] = 'P1 равно P2'
            return
        self.apply(mat.rot_axis(p1, p2, a[0]))

    def wheel(self, view, near):
        view.zoom(1.1 if near else 1 / 1.1)
        self.draw()

    def fit(self):
        world = mat.apply_all(self.m, self.verts)
        for v in self.views:
            v.fit(world)
        self.draw()

    def reset(self):
        self.m = mat.eye()
        self.fit()

    def axis(self):
        p1, p2 = self.read(self.p1, 'point'), self.read(self.p2, 'point')
        if not (p1 and p2) or p1 == p2:
            return None
        u = mat.unit(mat.sub(p2, p1))
        return [[p1[k] - 150 * u[k] for k in range(3)], [p2[k] + 150 * u[k] for k in range(3)]]

    def draw(self):
        world = mat.apply_all(self.m, self.verts)
        axis = self.axis()
        for v in self.views:
            v.draw(world, self.edges, axis)
        c = [sum(p[k] for p in world) / len(world) for k in range(3)]
        self.info['text'] = 'V={} E={}\nЦентр: {:.1f} {:.1f} {:.1f}'.format(len(world), len(self.edges), *c)
        for i in range(4):
            for j in range(4):
                self.table[i][j]['text'] = '{:.3f}'.format(self.m[i][j])


root = tk.Tk()
root.title('Буква К')
App(root)
root.mainloop()
