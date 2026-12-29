import sqlite3
from datetime import datetime


class Database:
    def __init__(self, db_name: str = "color_quest.db"):
        self.db_name = db_name
        self._create_table()

    def _connect(self):
        return sqlite3.connect(self.db_name)

    def _create_table(self):
        """Создает таблицу рекордов, если её еще нет."""
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT NOT NULL,
                    steps INTEGER NOT NULL,
                    nick TEXT NOT NULL,
                    date TEXT NOT NULL
                )
            """)

    def save_result(self, level: str, steps: int, nick: str):
        """Сохраняет результат игры с текущей датой (ДД.ММ.ГГ)."""
        current_date = datetime.now().strftime("%d.%m.%y")
        clean_nick = nick.strip() or "Player"
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO records (level, steps, nick, date) VALUES (?, ?, ?, ?)",
                (level, steps, clean_nick, current_date)
            )

    def get_best_steps(self, level: str) -> int | None:
        """Возвращает лучший (минимальный) результат шагов для уровня."""
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT MIN(steps) FROM records WHERE level = ?",
                (level,)
            )
            result = cursor.fetchone()
            return result[0] if result and result[0] is not None else None

    def get_next_level_for_user(self, nick: str, level_ids: list[str]) -> str:
        """Определяет уровень для старта по имени игрока."""
        clean_nick = nick.strip()
        if not clean_nick or not level_ids:
            return level_ids[0]

        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT level FROM records WHERE nick = ? ORDER BY id DESC LIMIT 1",
                (clean_nick,)
            )
            row = cursor.fetchone()

        if not row:
            return level_ids[0]

        last_level = row[0]
        if last_level in level_ids:
            idx = level_ids.index(last_level)
            # Возвращаем следующий уровень, или последний, если все пройдены
            return level_ids[min(idx + 1, len(level_ids) - 1)]

        return level_ids[0]

    def get_all_records(self, limit: int = 12) -> list[tuple]:
        """Возвращает список лучших результатов (level, steps, nick, date)."""
        with self._connect() as conn:
            cursor = conn.execute(
                """
                SELECT level, steps, nick, date
                FROM records
                ORDER BY level ASC, steps ASC, id DESC
                LIMIT ?
                """,
                (limit,)
            )
            return cursor.fetchall()
