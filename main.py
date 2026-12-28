

import random
from pathlib import Path
import tkinter as tk

COLS, ROWS = 10, 20
CELL = 30  # размер клетки в пикселях; уменьшите, если окно не помещается на экран
BG, BOARD, GRID = "#0f1222", "#171b33", "#232849"
CARD, HOVER, ACCENT = "#232849", "#323967", "#6c5ce7"
TEXT, MUTED = "#eef0ff", "#8a90b8"
FONT = "Segoe UI"  # если такого шрифта нет, tkinter возьмёт стандартный
GOLD = "#f5d000"
RECORD_FILE = Path(__file__).with_name("tetris_record.txt")

# Фигуры: название -> (цвет, форма)
SHAPES = {
    "I": ("#22c5e8", ["....", "XXXX", "....", "...."]),
    "O": ("#f5d000", ["XX", "XX"]),
    "T": ("#a855f7", [".X.", "XXX", "..."]),
    "S": ("#22c55e", [".XX", "XX.", "..."]),
    "Z": ("#ef4444", ["XX.", ".XX", "..."]),
    "J": ("#3b82f6", ["X..", "XXX", "..."]),
    "L": ("#f97316", ["..X", "XXX", "..."]),
}


def cells(shape, left, top):
    """Координаты всех занятых клеток фигуры."""
    for r, row in enumerate(shape):
        for c, char in enumerate(row):
            if char == "X":
                yield left + c, top + r


def load_record():
    try:
        return int(RECORD_FILE.read_text())
    except (OSError, ValueError):
        return 0


def save_record(value):
    try:
        RECORD_FILE.write_text(str(value))
    except OSError:
        pass  # нет прав на запись: играем без сохранения


def rounded(canvas, x1, y1, x2, y2, r, **options):
    """Прямоугольник со скруглёнными углами."""
    points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
              x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(points, smooth=True, **options)


def shade(color, k):
    """Делает цвет светлее (k > 0) или темнее (k < 0)."""
    target = 255 if k > 0 else 0
    rgb = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(v + (target - v) * abs(k)) for v in rgb)


class RoundButton(tk.Canvas):
    """Своя кнопка: выглядит одинаково в Windows, Linux и macOS."""

    def __init__(self, parent, text, command, width=64, height=48,
                 color=CARD, repeat=False):
        super().__init__(parent, width=width, height=height, bg=BG,
                         highlightthickness=0, cursor="hand2")
        self.command, self.color, self.repeat, self.job = command, color, repeat, None
        self.back = rounded(self, 1, 1, width - 1, height - 1, 14, fill=color)
        self.label = self.create_text(width // 2, height // 2, text=text,
                                      fill=TEXT, font=(FONT, -17, "bold"))
        self.bind("<Enter>", lambda e: self.paint(HOVER))
        self.bind("<Leave>", self.leave)
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<ButtonRelease-1>", self.release)

    def paint(self, color):
        self.itemconfig(self.back, fill=color)

    def set_text(self, text):
        self.itemconfig(self.label, text=text)

    def press(self, event):
        self.paint(ACCENT)
        self.command()
        if self.repeat:
            self.job = self.after(220, self.again)

    def again(self):
        self.command()
        self.job = self.after(80, self.again)

    def stop(self):
        if self.job:
            self.after_cancel(self.job)
            self.job = None

    def release(self, event):
        self.stop()
        self.paint(HOVER)

    def leave(self, event):
        self.stop()
        self.paint(self.color)


class Tetris:
    def __init__(self, root):
        self.root = root
        self.timer = None
        root.title("Тетрис")
        root.resizable(False, False)
        root.configure(bg=BG)

        self.canvas = tk.Canvas(root, width=COLS * CELL, height=ROWS * CELL,
                                bg=BOARD, highlightthickness=0)
        self.canvas.pack(side="left", padx=16, pady=16)

        panel = tk.Frame(root, bg=BG)
        panel.pack(side="left", fill="y", padx=(0, 16), pady=16)
        self.side = tk.Canvas(panel, width=204, height=272, bg=BG,
                              highlightthickness=0)
        self.side.pack(pady=(0, 10))

        pad = tk.Frame(panel, bg=BG)
        pad.pack()
        for text, action, row, column, repeat in (
                ("↻", self.rotate, 0, 1, False), ("◀", self.left, 1, 0, True),
                ("▼", self.down, 1, 1, True), ("▶", self.right, 1, 2, True)):
            RoundButton(pad, text, action, repeat=repeat).grid(
                row=row, column=column, padx=2, pady=2)
        RoundButton(pad, "Сбросить вниз", self.drop, width=200, color=ACCENT).grid(
            row=2, column=0, columnspan=3, pady=2)
        self.pause_button = RoundButton(pad, "Пауза", self.toggle_pause,
                                        width=200, height=42)
        self.pause_button.grid(row=3, column=0, columnspan=3, pady=2)
        RoundButton(pad, "Новая игра", self.new_game, width=200, height=42).grid(
            row=4, column=0, columnspan=3, pady=2)

        tk.Label(panel, text="Стрелки: движение и поворот\nПробел: сбросить вниз\n"
                             "Esc: пауза, Enter: заново",
                 bg=BG, fg=MUTED, font=(FONT, -12)).pack(pady=(8, 0))

        keys = {"<Left>": self.left, "<Right>": self.right, "<Up>": self.rotate,
                "<Down>": self.down, "<space>": self.drop,
                "<Escape>": self.toggle_pause, "<Return>": self.new_game}
        for key, action in keys.items():
            root.bind(key, lambda event, action=action: action())

        # Кнопки стартового экрана
        self.play_button = RoundButton(self.canvas, "▶  Играть", self.new_game,
                                       width=200, height=54, color=ACCENT)
        self.exit_button = RoundButton(self.canvas, "Выход", root.destroy,
                                       width=200, height=44)
        for button in (self.play_button, self.exit_button):
            button.configure(bg=BOARD)

        self.record = load_record()
        self.new_game()
        self.started = False  # сначала показываем стартовый экран
        self.draw()
        root.focus_force()

    # --- логика игры ---

    def new_game(self):
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.lines = 0
        self.level = 1
        self.paused = False
        self.over = False
        self.started = True
        self.old_record = self.record
        self.bag = []
        self.next_name = self.take_from_bag()
        self.spawn()
        self.schedule()
        self.draw()

    def take_from_bag(self):
        # "Мешок из 7": все фигуры выпадают по разу в случайном порядке
        if not self.bag:
            self.bag = random.sample(list(SHAPES), len(SHAPES))
        return self.bag.pop()

    def spawn(self):
        self.color, self.shape = SHAPES[self.next_name]
        self.next_name = self.take_from_bag()
        self.x = (COLS - len(self.shape[0])) // 2
        self.y = 0
        if not self.fits(self.shape, self.x, self.y):
            self.over = True

    def fits(self, shape, left, top):
        return all(0 <= x < COLS and y < ROWS and self.board[y][x] is None
                   for x, y in cells(shape, left, top))

    def move(self, dx, dy):
        if self.fits(self.shape, self.x + dx, self.y + dy):
            self.x += dx
            self.y += dy
            return True
        return False

    def lock(self):
        for x, y in cells(self.shape, self.x, self.y):
            self.board[y][x] = self.color

        rest = [row for row in self.board if None in row]
        cleared = ROWS - len(rest)
        self.board = [[None] * COLS for _ in range(cleared)] + rest

        self.score += [0, 100, 300, 500, 800][cleared] * self.level
        self.lines += cleared
        self.level = self.lines // 10 + 1
        self.spawn()

    def schedule(self):
        if self.timer:
            self.root.after_cancel(self.timer)
        delay = max(80, 600 - (self.level - 1) * 50)  # с уровнем быстрее
        self.timer = self.root.after(delay, self.tick)

    def tick(self):
        if self.active():
            if not self.move(0, 1):
                self.lock()
            self.draw()
        self.schedule()

    # --- действия игрока ---

    def active(self):
        return self.started and not (self.paused or self.over)

    def left(self):
        if self.active():
            self.move(-1, 0)
            self.draw()

    def right(self):
        if self.active():
            self.move(1, 0)
            self.draw()

    def down(self):
        if self.active():
            if self.move(0, 1):
                self.score += 1
            else:
                self.lock()
            self.draw()

    def drop(self):
        if self.active():
            while self.move(0, 1):
                self.score += 2
            self.lock()
            self.schedule()
            self.draw()

    def rotate(self):
        if not self.active():
            return
        rotated = ["".join(row) for row in zip(*self.shape[::-1])]
        for shift in (0, -1, 1, -2, 2):  # отталкиваемся от стены, если мешает
            if self.fits(rotated, self.x + shift, self.y):
                self.shape = rotated
                self.x += shift
                break
        self.draw()

    def toggle_pause(self):
        if self.started and not self.over:
            self.paused = not self.paused
            self.draw()

    # --- отрисовка ---

    def block(self, canvas, px, py, color, size=CELL, ghost=False):
        if ghost:
            rounded(canvas, px + 3, py + 3, px + size - 3, py + size - 3, 7,
                    fill="", outline=color, width=2)
            return
        rounded(canvas, px + 1, py + 1, px + size - 1, py + size - 1, 7,
                fill=shade(color, -0.35))
        rounded(canvas, px + 1, py + 1, px + size - 1, py + size - 4, 7, fill=color)
        canvas.create_line(px + 7, py + 6, px + size - 7, py + 6,
                           fill=shade(color, 0.5), width=3, capstyle="round")

    def card(self, x1, y1, x2, y2, title, value="", size=-24):
        rounded(self.side, x1, y1, x2, y2, 14, fill=CARD)
        self.side.create_text(x1 + 12, y1 + 17, text=title, anchor="w",
                              fill=MUTED, font=(FONT, -13))
        self.side.create_text(x1 + 12, y1 + 44, text=value, anchor="w",
                              fill=TEXT, font=(FONT, size, "bold"))

    def draw_menu(self):
        c = self.canvas
        cx = COLS * CELL // 2
        for i, (color, _) in enumerate(SHAPES.values()):
            self.block(c, cx - 105 + i * 30, 90, color)
        c.create_text(cx, 175, text="Тетрис", fill=TEXT, font=(FONT, -56, "bold"))
        c.create_text(cx, 240, text=f"Рекорд: {self.record}", fill=GOLD,
                      font=(FONT, -22))
        c.create_window(cx, 340, window=self.play_button)
        c.create_window(cx, 410, window=self.exit_button)

    def draw(self):
        if self.score > self.record:
            self.record = self.score
            save_record(self.record)
        c = self.canvas
        c.delete("all")
        for x in range(1, COLS):
            c.create_line(x * CELL, 0, x * CELL, ROWS * CELL, fill=GRID)
        for y in range(1, ROWS):
            c.create_line(0, y * CELL, COLS * CELL, y * CELL, fill=GRID)
        for y, row in enumerate(self.board):
            for x, color in enumerate(row):
                if color:
                    self.block(c, x * CELL, y * CELL, color)

        if not self.started:
            self.draw_menu()
        elif not self.over:
            ghost_y = self.y  # "тень": куда упадёт фигура
            while self.fits(self.shape, self.x, ghost_y + 1):
                ghost_y += 1
            for x, y in cells(self.shape, self.x, ghost_y):
                self.block(c, x * CELL, y * CELL, self.color, ghost=True)
            for x, y in cells(self.shape, self.x, self.y):
                self.block(c, x * CELL, y * CELL, self.color)

        if self.over or self.paused:
            title = "Игра окончена" if self.over else "Пауза"
            hint = "Enter: сыграть ещё" if self.over else "Esc: продолжить"
            if self.over and self.score > self.old_record:
                title = "Новый рекорд!"
            cx, cy = COLS * CELL // 2, ROWS * CELL // 2
            rounded(c, cx - 125, cy - 55, cx + 125, cy + 55, 22,
                    fill=BG, outline=ACCENT, width=2)
            c.create_text(cx, cy - 14, text=title, fill=TEXT, font=(FONT, -26, "bold"))
            c.create_text(cx, cy + 24, text=hint, fill=MUTED, font=(FONT, -15))

        self.pause_button.set_text("Продолжить" if self.paused else "Пауза")

        self.side.delete("all")
        self.card(2, 0, 202, 68, "Счёт", self.score, -30)
        self.side.create_text(190, 17, text=f"Рекорд: {self.record}", anchor="e",
                              fill=GOLD, font=(FONT, -13))
        self.card(2, 76, 98, 140, "Линии", self.lines)
        self.card(106, 76, 202, 140, "Уровень", self.level)
        self.card(2, 148, 202, 270, "Следующая фигура")
        color, shape = SHAPES[self.next_name]
        squares = list(cells(shape, 0, 0))
        xs, ys = zip(*squares)
        left = 102 - (min(xs) + max(xs) + 1) * 11
        top = 218 - (min(ys) + max(ys) + 1) * 11
        for x, y in squares:
            self.block(self.side, left + x * 22, top + y * 22, color, 22)


if __name__ == "__main__":
    window = tk.Tk()
    Tetris(window)
    window.mainloop()
