import copy
import random

LEVELS = {
    "1.1": {"rows": 1, "cols": 3, "colors": 2, "shuffle": 2},
    "2.1": {"rows": 2, "cols": 2, "colors": 2, "shuffle": 3},
    "2.2": {"rows": 2, "cols": 2, "colors": 3, "shuffle": 4},
    "3.1": {"rows": 3, "cols": 3, "colors": 2, "shuffle": 5},
    "3.2": {"rows": 3, "cols": 3, "colors": 3, "shuffle": 6},
}


class ColorQuestGame:
    def __init__(self, level_id: str = "1.1"):
        self.level_id = level_id
        self.rows = 0
        self.cols = 0
        self.num_colors = 2
        self.grid = []
        self.initial_grid = []
        self.steps = 0
        self.undo_stack = []
        self.redo_stack = []
        self.load_level(level_id)

    def load_level(self, level_id: str):
        """Загружает конфигурацию уровня и генерирует решаемое поле."""
        config = LEVELS[level_id]
        self.level_id = level_id
        self.rows = config["rows"]
        self.cols = config["cols"]
        self.num_colors = config["colors"]
        self._generate_solvable_grid(config["shuffle"])
        self.initial_grid = copy.deepcopy(self.grid)
        self.reset_stats()

    def reset_stats(self):
        """Сбрасывает счетчик шагов и историю отмен."""
        self.steps = 0
        self.undo_stack.clear()
        self.redo_stack.clear()

    def restart(self):
        """Возвращает текущее поле в исходное состояние уровня."""
        self.grid = copy.deepcopy(self.initial_grid)
        self.reset_stats()

    def _generate_solvable_grid(self, shuffle_steps: int):
        """Создает монохромное поле и запутывает его обратными ходами."""
        base_color = random.randint(0, self.num_colors - 1)
        self.grid = [[base_color for _ in range(self.cols)] for _ in range(self.rows)]

        for _ in range(shuffle_steps):
            r = random.randint(0, self.rows - 1)
            c = random.randint(0, self.cols - 1)
            self._apply_change(r, c, step=-1)

        # Если поле случайно вернулось к победному состоянию, делаем еще 1 сдвиг
        if self.is_won():
            self._apply_change(0, 0, step=-1)

    def _apply_change(self, row: int, col: int, step: int = 1):
        """Меняет цвет самой клетки и её соседей по вертикали и горизонтали."""
        targets = [
            (row, col),      # сама нажатая клетка
            (row - 1, col),  # верх
            (row + 1, col),  # низ
            (row, col - 1),  # лево
            (row, col + 1),  # право
        ]
        for nr, nc in targets:
            if 0 <= nr < self.rows and 0 <= nc < self.cols:
                self.grid[nr][nc] = (self.grid[nr][nc] + step) % self.num_colors


    def click(self, row: int, col: int) -> bool:
        """Обрабатывает клик игрока по клетке (row, col)."""
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return False

        self.undo_stack.append(copy.deepcopy(self.grid))
        self.redo_stack.clear()
        self._apply_change(row, col, step=1)
        self.steps += 1
        return True

    def undo(self) -> bool:
        """Отменяет последний ход."""
        if not self.undo_stack:
            return False
        self.redo_stack.append(copy.deepcopy(self.grid))
        self.grid = self.undo_stack.pop()
        self.steps -= 1
        return True

    def redo(self) -> bool:
        """Возвращает отмененный ход."""
        if not self.redo_stack:
            return False
        self.undo_stack.append(copy.deepcopy(self.grid))
        self.grid = self.redo_stack.pop()
        self.steps += 1
        return True

    def is_won(self) -> bool:
        """Проверяет, стали ли все клетки на поле одного цвета."""
        first_color = self.grid[0][0]
        return all(cell == first_color for row in self.grid for cell in row)
