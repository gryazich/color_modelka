import tkinter as tk
from tkinter import ttk
import bench
from grid import VirtualGrid
from painter import GridPainter

ALL = dict(bench.LINES)
ALL.update(bench.CURVES)
COLORS = ['black', 'red', 'blue', 'green', 'orange', 'purple', 'brown']


class App:
    def __init__(self, root):
        self.root = root
        self.grid = VirtualGrid(61)
        side = ttk.Frame(root, padding=8)
        side.pack(side='left', fill='y')
        self.name = ttk.Combobox(side, values=list(ALL), state='readonly')
        self.name.current(2)
        self.name.pack()
        self.fields = [self.field(side, t, v) for t, v in
                       [('x1', -20), ('y1', -8), ('x2 / r / a', 18), ('y2 / b', 11)]]
        self.zoom = tk.Scale(side, label='Масштаб', from_=6, to=30,
                             orient='horizontal', command=self.paint)
        self.zoom.set(10)
        self.zoom.pack(fill='x')
        for text, func in [('Построить', self.build), ('Очистить', self.clear),
                           ('Бенчмарк', self.test)]:
            ttk.Button(side, text=text, command=func).pack(fill='x')
        self.bar = ttk.Progressbar(side, maximum=1)
        self.bar.pack(fill='x', pady=4)
        self.info = ttk.Label(side)
        self.info.pack()
        tabs = ttk.Notebook(root)
        tabs.pack(side='left', fill='both', expand=True)
        view = tk.Canvas(tabs, width=680, height=660, bg='white')
        self.count = tk.Canvas(tabs, bg='white')
        self.length = tk.Canvas(tabs, bg='white')
        tabs.add(view, text='Растр')
        tabs.add(self.count, text='Время / количество')
        tabs.add(self.length, text='Время / длина')
        view.bind('<ButtonPress-1>', lambda e: view.scan_mark(e.x, e.y))
        view.bind('<B1-Motion>', lambda e: view.scan_dragto(e.x, e.y, 1))
        view.bind('<Motion>', self.point)
        self.view = view
        self.painter = GridPainter(view)
        self.paint()

    def field(self, parent, text, value):
        ttk.Label(parent, text=text).pack(anchor='w')
        item = ttk.Entry(parent)
        item.insert(0, value)
        item.pack()
        return item

    def paint(self, *args):
        if hasattr(self, 'painter'):
            self.painter.draw(self.grid, self.zoom.get())

    def point(self, event):
        z = self.zoom.get()
        col = int((self.view.canvasx(event.x) - 30) // z)
        row = int((self.view.canvasy(event.y) - 20) // z)
        if 0 <= col < self.grid.size and 0 <= row < self.grid.size:
            self.info['text'] = 'x={} y={}\n[{}][{}] = {:.2f}'.format(
                col - self.grid.half, self.grid.half - row,
                row, col, self.grid.data[row][col])

    def build(self):
        name = self.name.get()
        need = {'Окружность': 3}.get(name, 4)
        try:
            args = [int(f.get()) for f in self.fields[:need]]
        except ValueError:
            self.info['text'] = 'Нужны целые числа'
            return
        if name in bench.CURVES and min(args[2:]) < 1:
            self.info['text'] = 'Радиус больше 0'
            return
        ALL[name](*args, self.grid)
        self.paint()

    def clear(self):
        self.grid.clear()
        self.paint()

    def step(self, value):
        self.bar['value'] = value
        self.root.update()

    def test(self):
        bench.run(self.grid, self.step)
        self.plot(self.count, 'count')
        self.plot(self.length, 'length')

    def plot(self, c, group):
        c.delete('all')
        data = [(n, v) for (g, n), v in self.grid.results.items() if g == group]
        xmax = max(x for n, v in data for x, t in v)
        tmax = max(t for n, v in data for x, t in v)
        c.create_line(50, 20, 50, 520, 620, 520)
        c.create_text(50, 10, text='{:.2f} с'.format(tmax))
        c.create_text(620, 535, text=xmax)
        for i, (name, values) in enumerate(data):
            points = [(50 + 570 * x / xmax, 520 - 500 * t / tmax) for x, t in values]
            c.create_line(*points, fill=COLORS[i], width=2)
            c.create_text(70, 30 + 18 * i, text=name, fill=COLORS[i], anchor='w')


root = tk.Tk()
root.title('Растеризация')
App(root)
root.mainloop()
