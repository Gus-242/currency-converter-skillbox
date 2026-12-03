import sqlite3
from datetime import datetime

DB_NAME = "currency.db"


def init_db() -> None:
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS rates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    currency_name TEXT NOT NULL,
                    rate REAL NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()
    except sqlite3.Error as e:
        print(f"Ошибка инициализации БД: {e}")


def save_rate(id: int, target_currency: str, rate: float) -> None:
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO rates (id, currency_name, rate, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    currency_name = excluded.currency_name,
                    rate = excluded.rate,
                    updated_at = excluded.updated_at
                """,
                (id, target_currency, rate, datetime.now().isoformat()),
            )
            conn.commit()
    except sqlite3.Error as e:
        print(f"Ошибка сохранения курса: {e}")


def get_saved_rate(target_currency: str) -> float:
    try:
        with sqlite3.connect(DB_NAME) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT rate FROM rates WHERE currency_name = ?",
                (target_currency,),
            )
            row = cursor.fetchone()
            return row[0] if row else 0.0
    except sqlite3.Error as e:
        print(f"Ошибка чтения курса: {e}")
        return 0.0
