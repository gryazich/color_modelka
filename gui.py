import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel, QProgressBar,
                             QPushButton, QTableView, QVBoxLayout, QWidget)

from imginfo import EXT, HEAD, work

BAD = 'Файл повреждён'
WID = (260, 70, 100, 100, 50, 110, 190)


class Model(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.rows = []

    def rowCount(self, p=QModelIndex()):
        return len(self.rows)

    def columnCount(self, p=QModelIndex()):
        return len(HEAD)

    def data(self, i, role=Qt.ItemDataRole.DisplayRole):
        r = self.rows[i.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return r[i.column()]
        if role == Qt.ItemDataRole.ForegroundRole and r[7] == BAD:
            return QBrush(QColor('red'))

    def headerData(self, s, o, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and o == Qt.Orientation.Horizontal:
            return HEAD[s]

    def add(self, r):
        n = len(self.rows)
        self.beginInsertRows(QModelIndex(), n, n + len(r) - 1)
        self.rows += r
        self.endInsertRows()

    def clear(self):
        self.beginResetModel()
        self.rows = []
        self.endResetModel()


class Job(QThread):
    part = pyqtSignal(list)
    prog = pyqtSignal(int, int)

    def __init__(self, d):
        super().__init__()
        self.d = d

    def run(self):
        fs = [e for e in os.scandir(self.d) if e.is_file() and os.path.splitext(e.name)[1].lower() in EXT]
        n = len(fs)
        self.prog.emit(0, n)
        buf = []
        with ThreadPoolExecutor(32) as ex:
            for i, r in enumerate(ex.map(work, fs), 1):
                buf.append(r)
                if len(buf) >= 200 or i == n:
                    self.part.emit(buf)
                    self.prog.emit(i, n)
                    buf = []


class Win(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Информация об изображениях')
        self.resize(1100, 600)
        self.m = Model()
        self.t = QTableView()
        self.t.setModel(self.m)
        self.t.horizontalHeader().setStretchLastSection(True)
        for i, w in enumerate(WID):
            self.t.setColumnWidth(i, w)
        self.b = QPushButton('Выбрать папку')
        self.b.clicked.connect(self.pick)
        self.p = QProgressBar()
        self.l = QLabel()
        top = QHBoxLayout()
        top.addWidget(self.b)
        top.addWidget(self.p)
        lay = QVBoxLayout(self)
        lay.addLayout(top)
        lay.addWidget(self.t)
        lay.addWidget(self.l)

    def pick(self):
        d = QFileDialog.getExistingDirectory(self, 'Папка с изображениями')
        if not d:
            return
        self.m.clear()
        self.b.setEnabled(False)
        self.t0 = time.time()
        self.j = Job(d)
        self.j.part.connect(self.m.add)
        self.j.prog.connect(self.upd)
        self.j.finished.connect(self.end)
        self.j.start()

    def upd(self, i, n):
        self.p.setRange(0, max(n, 1))
        self.p.setValue(i)
        self.l.setText('{}/{}'.format(i, n))

    def end(self):
        self.b.setEnabled(True)
        bad = sum(r[7] == BAD for r in self.m.rows)
        self.l.setText('Файлов: {}, повреждённых: {}, время: {:.2f} с'.format(len(self.m.rows), bad, time.time() - self.t0))


if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = Win()
    w.show()
    sys.exit(app.exec())
