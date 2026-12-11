import numpy as np
from PIL import Image, ImageTk


class GridPainter:
    def __init__(self, canvas):
        self.canvas = canvas

    def draw(self, grid, zoom):
        v = np.array(grid.data)
        v = np.repeat(np.repeat(v, zoom, 0), zoom, 1)
        img = (255 * (1 - v)).astype(np.uint8)
        img[::zoom, :] = 200
        img[:, ::zoom] = 200
        rgb = np.dstack([img] * 3)
        mid = grid.half * zoom + zoom // 2
        rgb[mid, :] = (220, 60, 60)
        rgb[:, mid] = (220, 60, 60)
        self.photo = ImageTk.PhotoImage(Image.fromarray(rgb))
        c = self.canvas
        c.delete('all')
        c.create_image(30, 20, image=self.photo, anchor='nw')
        for i in range(0, grid.size, 5):
            p = i * zoom + zoom // 2
            c.create_text(30 + p, 10, text=i - grid.half)
            c.create_text(15, 20 + p, text=grid.half - i)
        c.create_text(40 + grid.size * zoom, 20 + mid, text='X')
        c.create_text(30 + mid, 30 + grid.size * zoom, text='Y')
        c.config(scrollregion=c.bbox('all'))
