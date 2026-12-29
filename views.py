import arcade
import arcade.gui
from logic import ColorQuestGame, LEVELS
from database import Database

# Палитра цветов (RGB): Красный, Синий, Зелёный, Жёлтый
PALETTE = [
    (231, 76, 60),    # 0 - Красный
    (52, 152, 219),   # 1 - Синий
    (46, 204, 113),   # 2 - Зелёный
    (241, 196, 15),   # 3 - Жёлтый
]


class StartView(arcade.View):
    def __init__(self):
        super().__init__()
        self.manager = arcade.gui.UIManager()

        # Поле ввода ника
        self.nick_input = arcade.gui.UIInputText(
            width=260,
            height=42,
            text="Player",
            font_size=16,
            text_color=arcade.color.WHITE,
        )

        # Кнопка старта
        start_btn = arcade.gui.UIFlatButton(
            text="ВПЕРЁД!",
            width=260,
            height=46,
        )
        start_btn.on_click = self._on_start_click

        # Кнопка таблицы рекордов
        records_btn = arcade.gui.UIFlatButton(
            text="РЕКОРДЫ",
            width=260,
            height=42,
        )
        records_btn.on_click = self._on_records_click

        # Компоновка элементов по центру нижней половины окна
        v_box = arcade.gui.UIBoxLayout(space_between=12)
        v_box.add(self.nick_input)
        v_box.add(start_btn)
        v_box.add(records_btn)

        anchor = arcade.gui.UIAnchorLayout()
        anchor.add(child=v_box, anchor_x="center_x", anchor_y="center_y", align_y=-160)
        self.manager.add(anchor)

    def on_show_view(self):
        arcade.set_background_color((35, 39, 46))
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def _on_start_click(self, event=None):
        nick = self.nick_input.text.strip() or "Player"
        game_view = GameView(nick=nick)
        self.window.show_view(game_view)

    def _on_records_click(self, event=None):
        self.window.show_view(RecordsView())

    def on_key_press(self, symbol: int, modifiers: int):
        if symbol in (arcade.key.ENTER, arcade.key.RETURN):
            self._on_start_click()

    def _draw_mini_grid(self, start_x, start_y, colors_matrix, highlight_click=False):
        """Рисует мини-пример 2x2 для иллюстрации правил."""
        size = 36
        gap = 5
        for r in range(2):
            for c in range(2):
                cx = start_x + c * (size + gap)
                cy = start_y - r * (size + gap)
                rect = arcade.XYWH(cx, cy, size, size)
                arcade.draw_rect_filled(rect, PALETTE[colors_matrix[r][c]])
                arcade.draw_rect_outline(rect, arcade.color.WHITE, 1)

                # Отметка клика на верхней левой клетке (0, 0)
                if highlight_click and r == 0 and c == 0:
                    arcade.draw_circle_outline(cx, cy, 10, arcade.color.WHITE, 2)

    def on_draw(self):
        self.clear()
        w, h = self.window.width, self.window.height

        # 1. Заголовок и описание цели
        arcade.draw_text(
            "COLOR QUEST",
            w / 2, h - 65, (46, 204, 113), 32,
            anchor_x="center", bold=True
        )
        arcade.draw_text(
            "Цель игры: окрасить все клетки поля в один цвет",
            w / 2, h - 110, arcade.color.WHITE, 15,
            anchor_x="center"
        )

        # 2. Блок с наглядным правилом (ДО -> ПОСЛЕ)
        box_y = h - 235
        arcade.draw_rect_outline(
            arcade.XYWH(w / 2, box_y, 440, 175),
            (80, 90, 105), 2
        )
        arcade.draw_text(
            "Клик меняет цвет самой клетки и её соседей по кресту:",
            w / 2, box_y + 62, (200, 210, 220), 13,
            anchor_x="center"
        )

        # Сетка ДО (верхняя левая и соседи — красные, правая нижняя — синяя)
        grid_before = [[0, 0], [0, 1]]
        self._draw_mini_grid(w / 2 - 125, box_y + 15, grid_before, highlight_click=True)
        arcade.draw_text("Клик", w / 2 - 105, box_y - 68, (170, 180, 190), 12, anchor_x="center")

        # Стрелка перехода
        arcade.draw_text("→", w / 2, box_y - 8, arcade.color.WHITE, 26, anchor_x="center", bold=True)

        # Сетка ПОСЛЕ (верхняя левая и соседи стали синими -> победа)
        grid_after = [[1, 1], [1, 1]]
        self._draw_mini_grid(w / 2 + 85, box_y + 15, grid_after, highlight_click=False)
        arcade.draw_text("Монохром!", w / 2 + 105, box_y - 68, (46, 204, 113), 12, anchor_x="center")

        # 3. Подпись над полем ввода ника
        arcade.draw_text(
            "Введи имя игрока (для сохранения прогресса):",
            w / 2, h / 2 - 60, (200, 210, 220), 14,
            anchor_x="center"
        )

        # 4. Отрисовка поля ввода и кнопок UIManager
        self.manager.draw()


class GameView(arcade.View):
    def __init__(self, nick: str = "Player"):
        super().__init__()
        self.nick = nick.strip() or "Player"
        self.db = Database()
        self.level_ids = list(LEVELS.keys())

        start_level = self.db.get_next_level_for_user(self.nick, self.level_ids)
        self.game = ColorQuestGame(start_level)

        self.best_steps = self.db.get_best_steps(self.game.level_id)
        self.level_completed = False

        self.cell_rects = {}
        self.ui_buttons = {}

    def on_show_view(self):
        arcade.set_background_color((35, 39, 46))
        self._calculate_layout()

    def _calculate_layout(self):
        """Рассчитывает координаты всех клеток сетки и кнопок интерфейса."""
        self.cell_rects.clear()
        w, h = self.window.width, self.window.height

        cell_size = 95
        gap = 12
        grid_w = self.game.cols * cell_size + (self.game.cols - 1) * gap
        grid_h = self.game.rows * cell_size + (self.game.rows - 1) * gap

        start_x = (w - grid_w) / 2 + cell_size / 2
        start_y = (h + grid_h) / 2 - cell_size / 2 + 10

        for r in range(self.game.rows):
            for c in range(self.game.cols):
                cx = start_x + c * (cell_size + gap)
                cy = start_y - r * (cell_size + gap)
                self.cell_rects[(r, c)] = (cx, cy, cell_size, cell_size)

        btn_y = 75
        self.ui_buttons = {
            "menu": (65, h - 38, 90, 32),
            "undo": (w / 2 - 80, btn_y, 55, 45),
            "restart": (w / 2, btn_y, 55, 45),
            "redo": (w / 2 + 80, btn_y, 55, 45),
            "next": (w / 2, h / 2 - 40, 180, 50),
        }

    def _draw_box(self, cx, cy, w, h, color, border_color=None, border_width=2):
        rect = arcade.XYWH(cx, cy, w, h)
        arcade.draw_rect_filled(rect, color)
        if border_color:
            arcade.draw_rect_outline(rect, border_color, border_width)

    def on_draw(self):
        self.clear()
        w, h = self.window.width, self.window.height

        # Кнопка возврата в меню
        mx, my, mw, mh = self.ui_buttons["menu"]
        self._draw_box(mx, my, mw, mh, (50, 56, 68), (110, 120, 135), 1)
        arcade.draw_text("← Меню", mx, my - 5, arcade.color.LIGHT_GRAY, 12, anchor_x="center")

        # 1. Верхняя панель: Уровень и Игрок
        arcade.draw_text(
            f"Уровень {self.game.level_id}",
            w / 2, h - 45, arcade.color.WHITE, 22,
            anchor_x="center", bold=True
        )
        arcade.draw_text(
            f"Игрок: {self.nick}",
            w / 2, h - 75, (170, 180, 190), 14,
            anchor_x="center"
        )

        # 2. Подсказка порядка цветов сверху
        palette_y = h - 120
        step_x = 55
        total_p_w = (self.game.num_colors - 1) * step_x
        p_start_x = w / 2 - total_p_w / 2

        for i in range(self.game.num_colors):
            px = p_start_x + i * step_x
            self._draw_box(px, palette_y, 26, 26, PALETTE[i], arcade.color.WHITE, 1)
            if i < self.game.num_colors - 1:
                arcade.draw_text("→", px + step_x / 2, palette_y - 6, arcade.color.LIGHT_GRAY, 14, anchor_x="center")

        # 3. Игровое поле
        for (r, c), (cx, cy, cw, ch) in self.cell_rects.items():
            color_idx = self.game.grid[r][c]
            self._draw_box(cx, cy, cw, ch, PALETTE[color_idx], (255, 255, 255, 180), 2)

        # 4. Нижняя панель: Счетчики и кнопки
        arcade.draw_text(f"Ходы: {self.game.steps}", 40, 70, arcade.color.WHITE, 16)
        best_text = f"Best: {self.best_steps}" if self.best_steps is not None else "Best: —"
        arcade.draw_text(best_text, w - 40, 70, (241, 196, 15), 16, anchor_x="right")

        btn_labels = {"undo": "<", "restart": "R", "redo": ">"}
        for name, label in btn_labels.items():
            bx, by, bw, bh = self.ui_buttons[name]
            bg = (60, 68, 82)
            if name == "undo" and not self.game.undo_stack:
                bg = (45, 50, 60)
            elif name == "redo" and not self.game.redo_stack:
                bg = (45, 50, 60)
            self._draw_box(bx, by, bw, bh, bg, (120, 130, 145), 2)
            arcade.draw_text(label, bx, by - 7, arcade.color.WHITE, 18, anchor_x="center", bold=True)

        # 5. Окно победы поверх поля
        if self.level_completed:
            self._draw_box(w / 2, h / 2, 340, 180, (25, 28, 34, 240), (46, 204, 113), 3)
            arcade.draw_text(
                "Уровень пройден!",
                w / 2, h / 2 + 40, (46, 204, 113), 22,
                anchor_x="center", bold=True
            )
            arcade.draw_text(
                f"Результат: {self.game.steps} ход(ов)",
                w / 2, h / 2 + 5, arcade.color.WHITE, 15,
                anchor_x="center"
            )
            nx, ny, nw, nh = self.ui_buttons["next"]
            self._draw_box(nx, ny, nw, nh, (46, 204, 113), arcade.color.WHITE, 2)
            arcade.draw_text("ДАЛЬШЕ →", nx, ny - 7, (25, 28, 34), 16, anchor_x="center", bold=True)

    def _is_inside(self, x, y, rect):
        cx, cy, w, h = rect
        return (cx - w / 2 <= x <= cx + w / 2) and (cy - h / 2 <= y <= cy + h / 2)

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if self._is_inside(x, y, self.ui_buttons["menu"]):
            self.window.show_view(StartView())
            return
        if self.level_completed:
            if self._is_inside(x, y, self.ui_buttons["next"]):
                self._go_to_next_level()
                return
        if self._is_inside(x, y, self.ui_buttons["undo"]):
            self.game.undo()
            return
        if self._is_inside(x, y, self.ui_buttons["redo"]):
            self.game.redo()
            return
        if self._is_inside(x, y, self.ui_buttons["restart"]):
            self.game.restart()
            return
        for (r, c), rect in self.cell_rects.items():
            if self._is_inside(x, y, rect):
                if self.game.click(r, c):
                    self._check_victory()
                    break

    def _check_victory(self):
        if self.game.is_won():
            self.level_completed = True
            self.db.save_result(self.game.level_id, self.game.steps, self.nick)
            self.best_steps = self.db.get_best_steps(self.game.level_id)

    def _go_to_next_level(self):
        idx = self.level_ids.index(self.game.level_id)
        next_idx = (idx + 1) % len(self.level_ids)
        self.game.load_level(self.level_ids[next_idx])
        self.best_steps = self.db.get_best_steps(self.game.level_id)
        self.level_completed = False
        self._calculate_layout()


class RecordsView(arcade.View):
    def __init__(self):
        super().__init__()
        self.db = Database()
        self.records = self.db.get_all_records(limit=12)
        self.back_btn_rect = (300, 60, 180, 44)  # cx, cy, w, h

    def on_show_view(self):
        arcade.set_background_color((35, 39, 46))
        self.back_btn_rect = (self.window.width / 2, 60, 180, 44)

    def on_draw(self):
        self.clear()
        w, h = self.window.width, self.window.height

        arcade.draw_text(
            "ТАБЛИЦА РЕКОРДОВ",
            w / 2, h - 60, (241, 196, 15), 26,
            anchor_x="center", bold=True
        )

        col_x = [85, 195, 345, 500]
        headers = ["Уровень", "Ходы", "Игрок", "Дата"]
        header_y = h - 115

        for x, title in zip(col_x, headers):
            arcade.draw_text(title, x, header_y, (170, 180, 190), 14, anchor_x="center", bold=True)

        arcade.draw_line(45, header_y - 15, w - 45, header_y - 15, (80, 90, 105), 2)

        if not self.records:
            arcade.draw_text(
                "Пока нет ни одной записи. Сыграй первую партию!",
                w / 2, h / 2, (160, 170, 180), 15,
                anchor_x="center"
            )
        else:
            start_y = header_y - 45
            row_step = 34
            for idx, (level, steps, nick, date_str) in enumerate(self.records):
                ry = start_y - idx * row_step
                if idx % 2 == 0:
                    arcade.draw_rect_filled(
                        arcade.XYWH(w / 2, ry + 5, w - 90, row_step - 4),
                        (43, 48, 56)
                    )
                row_values = [str(level), str(steps), str(nick), str(date_str)]
                for x, val in zip(col_x, row_values):
                    arcade.draw_text(val, x, ry, arcade.color.WHITE, 14, anchor_x="center")

        bx, by, bw, bh = self.back_btn_rect
        rect = arcade.XYWH(bx, by, bw, bh)
        arcade.draw_rect_filled(rect, (60, 68, 82))
        arcade.draw_rect_outline(rect, (120, 130, 145), 2)
        arcade.draw_text("← НАЗАД", bx, by - 6, arcade.color.WHITE, 15, anchor_x="center", bold=True)


    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        bx, by, bw, bh = self.back_btn_rect
        if (bx - bw / 2 <= x <= bx + bw / 2) and (by - bh / 2 <= y <= by + bh / 2):
            self.window.show_view(StartView())

    def on_key_press(self, symbol: int, modifiers: int):
        if symbol == arcade.key.ESCAPE:
            self.window.show_view(StartView())