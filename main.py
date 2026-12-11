import tkinter as tk
from tkinter import ttk, filedialog
from time import perf_counter
from functools import partial
import numpy as np
from PIL import Image, ImageTk
import lines
import polys
import tree

LINES = {'Коэн-Сазерленд': lines.cohen, 'Лианг-Барски': lines.liang,
         'Средняя точка': lines.middle, 'Сайрус-Бек': lines.cyrus}
MODES = list(LINES) + ['Сазерленд-Ходжман', 'Уайлер-Атертон']


class App:
    def __init__(self, root):
        bar = ttk.Frame(root)
        bar.pack(fill='x')
        self.mode = ttk.Combobox(bar, values=MODES, state='readonly')
        self.mode.current(0)
        self.mode.pack(side='left')
        self.mode.bind('<<ComboboxSelected>>', self.draw)
        ttk.Button(bar, text='Открыть', command=self.open).pack(side='left')
        ttk.Button(bar, text='500000', command=self.big).pack(side='left')
        ttk.Button(bar, text='Движение', command=self.play).pack(side='left')
        self.run = False
        self.image = None
        self.paint = tk.BooleanVar()
        for text, func in [('Картинка', self.load), ('Очистить', self.clear), ('Статистика', self.stats)]:
            ttk.Button(bar, text=text, command=func).pack(side='left')
        ttk.Checkbutton(bar, text='Рисовать', variable=self.paint).pack(side='left')
        self.low = np.zeros(2)
        self.info = ttk.Label(bar)
        self.info.pack(side='left', padx=8)
        self.view = tk.Canvas(root, width=700, height=700, bg='white')
        self.view.pack()
        self.view.bind('<ButtonPress-1>', self.press)
        self.view.bind('<B1-Motion>', self.move)
        self.view.bind('<B3-Motion>', self.pull)
        self.view.bind('<MouseWheel>', lambda e: self.zoom(e.delta > 0))
        self.view.bind('<Button-4>', lambda e: self.zoom(True))
        self.view.bind('<Button-5>', lambda e: self.zoom(False))
        self.data = [[1, 1, 9, 8], [0, 5, 10, 5], [3, 3, 7, 3], [3, 3, 3, 3]]
        self.rings = [[(1, 1), (9, 1), (9, 9), (5, 4), (1, 9)],
                      [(2, 2), (4, 2), (3, 4)]]
        self.window = np.array([3.0, 3.0, 7.0, 7.0])
        self.convex = [(2, 2), (8, 3), (7, 8), (3, 7)]
        self.tree = None
        self.size = 10
        self.draw()

    def open(self):
        path = filedialog.askopenfilename(filetypes=[('Текст', '*.txt')])
        if not path:
            return
        try:
            self.read(path)
        except (ValueError, IndexError):
            self.info['text'] = 'Неверный формат файла'
            return
        self.tree = None
        self.fit()
        self.draw()

    def read(self, path):
        with open(path, encoding='utf-8-sig') as f:
            rows = [[float(v) for v in s.split()] for s in f if s.strip()]
        if len(rows[0]) != 1:
            if any(len(r) % 2 or len(r) < 6 for r in rows):
                raise ValueError
            self.rings = [list(zip(r[::2], r[1::2])) for r in rows]
            self.mode.set('Уайлер-Атертон')
            return
        count = int(rows[0][0])
        data, window = rows[1:count + 1], rows[count + 1]
        if any(len(r) != 4 for r in data + [window]):
            raise ValueError
        self.data, self.window = data, np.array(window)
        if self.mode.get() not in LINES:
            self.mode.set(MODES[0])

    def fit(self):
        points = [p for r in self.rings for p in r]
        ends = np.array(self.data + [self.window.tolist()]).reshape(-1, 2)
        ends = np.vstack([ends, points])
        self.low = np.minimum(ends.min(0), 0)
        self.size = (ends.max(0) - self.low).max() * 1.1

    def play(self):
        self.run = not self.run
        self.shift = np.array([4.0, 3.0])
        self.tick()

    def tick(self):
        if not self.run or not self.tree:
            self.run = False
            return
        out = (self.window[:2] + self.shift < 0) | (self.window[2:] + self.shift > 1000)
        self.shift[out] *= -1
        self.window = self.window + np.tile(self.shift, 2)
        self.draw()
        self.view.after(1, self.tick)

    def big(self):
        self.tree = tree.Tree(tree.random(500000))
        self.size = 1000
        self.low = np.zeros(2)
        self.window = np.array([300.0, 300.0, 450.0, 450.0])
        self.draw()

    def world(self, event):
        return np.array([event.x - 40, 660 - event.y]) * self.size / 620 + self.low

    def screen(self, points):
        p = (np.array(points, float).reshape(-1, 2) - self.low) * 620 / self.size
        return (p * [1, -1] + [40, 660]).ravel().tolist()

    def press(self, event):
        if not self.paint.get() or self.tree:
            return
        if self.mode.get() not in LINES:
            self.mode.set(MODES[0])
        p = self.world(event).tolist()
        self.data.append(p + p)
        self.draw()

    def move(self, event):
        if self.paint.get() and not self.tree:
            if self.data:
                self.data[-1][2:] = self.world(event).tolist()
                self.draw()
            return
        half = (self.window[2:] - self.window[:2]) / 2
        c = self.world(event)
        self.window = np.hstack([c - half, c + half])
        self.draw()

    def zoom(self, grow):
        c = (self.window[:2] + self.window[2:]) / 2
        half = (self.window[2:] - c) * (1.1 if grow else 0.9)
        self.window = np.hstack([c - half, c + half])
        self.draw()

    def pull(self, event):
        if self.tree or not self.data:
            return
        p = self.world(event)
        ends = np.array(self.data, float).reshape(-1, 2)
        i = int(((ends - p) ** 2).sum(1).argmin())
        ends[i] = p
        self.data = ends.reshape(-1, 4).tolist()
        self.draw()

    def load(self):
        path = filedialog.askopenfilename(filetypes=[('PNG', '*.png')])
        if not path:
            return
        try:
            image = Image.open(path).convert('RGB')
        except OSError:
            self.info['text'] = 'Не удалось открыть картинку'
            return
        k = 620 / max(image.size)
        size = max(1, int(image.width * k)), max(1, int(image.height * k))
        self.image = image.resize(size)
        self.tree = None
        self.draw()

    def clear(self):
        self.data, self.image, self.tree = [], None, None
        self.draw()

    def background(self):
        w, h = self.image.size
        x1, y1, x2, y2 = self.screen(self.window)
        left, right = [int(min(max(x - 40, 0), w)) for x in (x1, x2)]
        top, bottom = [int(min(max(y - 660 + h, 0), h)) for y in (y2, y1)]
        out = Image.blend(self.image, Image.new('RGB', (w, h), 'white'), 0.7)
        if right > left and bottom > top:
            box = left, top, right, bottom
            out.paste(self.image.crop(box), box)
        self.back = ImageTk.PhotoImage(out)
        self.view.create_image(40, 660, image=self.back, anchor='sw')

    def stats(self):
        data = self.tree.data[:10000].tolist() if self.tree else self.data
        x1, y1, x2, y2 = w = self.window.tolist()
        box = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        top = tk.Toplevel()
        top.title('Статистика')
        names = ['Алгоритм', 'Объектов', 'Умножения и деления', 'Время, мс', 'Видимых']
        table = ttk.Treeview(top, columns=names, show='headings')
        table.pack(fill='both', expand=True)
        for name in names:
            table.heading(name, text=name)
            table.column(name, width=140)
        for name, func in LINES.items():
            count = [0]
            clip = box if name == 'Сайрус-Бек' else w
            start = perf_counter()
            found = sum(func(s, clip, count) is not None for s in data)
            ms = (perf_counter() - start) * 1000
            table.insert('', 'end', values=(name, len(data), count[0], '{:.3f}'.format(ms), found))
        jobs = [('Сазерленд-Ходжман', 1, partial(polys.hodgman, self.convex, w)),
                ('Уайлер-Атертон', len(self.rings), partial(polys.weiler, self.rings, w))]
        for name, size, job in jobs:
            polys.count[0] = 0
            start = perf_counter()
            result = job()
            ms = (perf_counter() - start) * 1000
            found = len(result) if name == 'Уайлер-Атертон' else int(bool(result))
            table.insert('', 'end', values=(name, size, polys.count[0], '{:.3f}'.format(ms), found))

    def shape(self, points, color, width=1):
        if len(points) > 1:
            self.view.create_line(*self.screen(list(points) + [points[0]]),
                                  fill=color, width=width)

    def segment(self, s, color, width=1):
        self.view.create_line(*self.screen(s), fill=color, width=width, capstyle='round')

    def axes(self):
        self.view.create_line(40, 20, 40, 660, 680, 660, arrow='both')
        for i in range(11):
            v = self.size * i / 10
            self.view.create_text(40 + 62 * i, 675, text='{:g}'.format(round(self.low[0] + v, 1)))
            self.view.create_text(20, 660 - 62 * i, text='{:g}'.format(round(self.low[1] + v, 1)))

    def draw(self, *args):
        self.view.delete('all')
        if self.tree:
            return self.cloud()
        if self.image:
            self.background()
        self.axes()
        x1, y1, x2, y2 = w = self.window.tolist()
        box = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        name = self.mode.get()
        self.info['text'] = ''
        if name == 'Сайрус-Бек':
            dx = (x2 - x1) / 4
            box = [(x1 + dx, y1), (x2 - dx, y1), (x2, (y1 + y2) / 2),
                   (x2 - dx, y2), (x1 + dx, y2), (x1, (y1 + y2) / 2)]
        self.shape(box, 'red', 2)
        if name in LINES:
            count = [0]
            for s in self.data:
                self.segment(s, 'gray')
                part = LINES[name](s, box if name == 'Сайрус-Бек' else w, count)
                if part:
                    self.segment(part, 'green', 4)
            self.info['text'] = 'Умножений и делений: {}'.format(count[0])
        elif name == 'Уайлер-Атертон':
            for r in self.rings:
                self.shape(r, 'blue')
            for r in polys.weiler(self.rings, w):
                self.shape(r, 'green', 4)
        else:
            poly = self.convex
            self.shape(poly, 'blue')
            self.shape(polys.hodgman(poly, w), 'green', 4)

    def cloud(self):
        start = perf_counter()
        img, found = tree.picture(self.tree, self.window)
        self.photo = ImageTk.PhotoImage(Image.fromarray(img))
        self.view.create_image(40, 40, image=self.photo, anchor='nw')
        self.axes()
        x1, y1, x2, y2 = self.window
        self.shape([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], 'red', 2)
        self.view.update_idletasks()
        ms = (perf_counter() - start) * 1000
        self.info['text'] = '{} отрезков, {:.1f} мс'.format(found, ms)


root = tk.Tk()
root.title('Отсечение')
App(root)
root.mainloop()
