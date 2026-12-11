import os
import threading
from time import perf_counter
import tkinter as tk
from tkinter import ttk, filedialog
from types import SimpleNamespace
from PIL import ImageTk
from buf import Buf
from ops import OPS, SHAPES

TYPES = [('Изображения', '*.png *.jpg *.jpeg *.bmp')]


class App:
    def __init__(self, root):
        self.root = root
        self.src = self.start = self.out = None
        side = ttk.Frame(root, padding=8)
        side.grid(row=0, column=0, sticky='n')
        self.op = self.combo(side, list(OPS))
        self.shape = self.combo(side, SHAPES)
        self.edge = self.combo(side, ['Clamp', 'Reflect'])
        self.size = self.slider(side, 'Размер', 3, 31, 5, 2)
        self.sigma = self.slider(side, 'Сигма', 0.3, 10, 1.4, 0.1)
        self.k = self.slider(side, 'Сила', 0.1, 5, 1, 0.1)
        self.shift = self.slider(side, 'Поправка порога', -50, 50, 10, 1)
        self.threads = self.slider(side, 'Потоки', 1, os.cpu_count(), os.cpu_count(), 1)
        self.stretch = self.check(side, 'Растянуть яркость')
        self.button(side, 'Открыть', self.open)
        self.button(side, 'Применить', self.apply)
        self.button(side, 'Результат → исходное', self.take)
        self.button(side, 'Сброс', self.reset)
        self.button(side, 'Сохранить', self.save)
        self.bar = ttk.Progressbar(side, maximum=1)
        self.bar.pack(fill='x', pady=4)
        self.info = ttk.Label(side)
        self.info.pack()
        self.busy = False
        self.done = 0
        self.left = self.panel(1, 'До')
        self.right = self.panel(2, 'После')

    def combo(self, parent, values):
        box = ttk.Combobox(parent, values=values, state='readonly')
        box.current(0)
        box.pack(fill='x', pady=2)
        return box

    def slider(self, parent, text, low, high, value, res):
        item = tk.Scale(parent, label=text, from_=low, to=high,
                        resolution=res, orient='horizontal', length=180)
        item.set(value)
        item.pack()
        return item

    def check(self, parent, text):
        var = tk.BooleanVar()
        ttk.Checkbutton(parent, text=text, variable=var).pack(anchor='w')
        return var

    def button(self, parent, text, command):
        ttk.Button(parent, text=text, command=command).pack(fill='x', pady=1)

    def panel(self, column, text):
        frame = ttk.LabelFrame(self.root, text=text, padding=4)
        frame.grid(row=0, column=column, sticky='n', padx=4, pady=4)
        view = ttk.Label(frame)
        view.pack()
        plot = tk.Canvas(frame, width=256, height=100, bg='white')
        plot.pack(pady=4)
        return view, plot

    def show(self, panel, buf):
        view, plot = panel
        img = buf.image()
        img.thumbnail((380, 380))
        view.photo = ImageTk.PhotoImage(img)
        view.config(image=view.photo)
        hist = buf.hist()
        plot.delete('all')
        for x, v in enumerate(hist * 100 / hist.max()):
            plot.create_line(x + 2, 102, x + 2, 102 - v)

    def open(self):
        path = filedialog.askopenfilename(filetypes=TYPES)
        if not path or self.busy:
            return
        self.start = Buf.load(path)
        self.reset()

    def reset(self):
        if self.start is None or self.busy:
            return
        self.src = self.start
        self.out = None
        self.show(self.left, self.src)
        self.show(self.right, self.src)

    def step(self, value):
        self.done = value

    def apply(self):
        if self.src is None or self.busy:
            return
        p = SimpleNamespace(size=int(self.size.get()) | 1, sigma=self.sigma.get(),
                            k=self.k.get(), shape=self.shape.get(),
                            shift=self.shift.get(), threads=int(self.threads.get()),
                            mirror=self.edge.get() == 'Reflect')
        self.busy = True
        self.result = self.error = None
        args = OPS[self.op.get()], self.src, p, self.stretch.get()
        threading.Thread(target=self.work, args=args, daemon=True).start()
        self.info['text'] = 'Обработка'
        self.wait()

    def work(self, func, src, p, stretch):
        start = perf_counter()
        try:
            out = func(src, p, self.step)
            if stretch:
                low, high = int(out.data.min()), int(out.data.max())
                out = out.new((out.data - float(low)) * 255 / max(high - low, 1))
            self.time = perf_counter() - start
            self.result = out
        except Exception as error:
            self.error = str(error)

    def wait(self):
        self.bar['value'] = self.done
        if self.result is None and self.error is None:
            self.root.after(50, self.wait)
            return
        self.busy = False
        if self.error:
            self.info['text'] = self.error[:40]
            return
        self.out = self.result
        self.show(self.right, self.out)
        self.info['text'] = '{:.3f} с'.format(self.time)

    def take(self):
        if self.out is None or self.busy:
            return
        self.src = self.out
        self.show(self.left, self.src)

    def save(self):
        if self.out is None:
            return
        path = filedialog.asksaveasfilename(defaultextension='.png',
                                            filetypes=TYPES)
        if path:
            self.out.image().save(path)


root = tk.Tk()
root.title('Обработка изображений')
App(root)
root.mainloop()
