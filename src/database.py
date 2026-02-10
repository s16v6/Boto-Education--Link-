import sqlite3
import logging
from contextlib import contextmanager
from typing import Optional, Tuple

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path: str = "url_shortener.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        """Инициализировать базу данных и создать таблицы, если они не существуют."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS urls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    original_url TEXT NOT NULL,
                    short_code TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 0,
                    last_accessed TIMESTAMP,
                    custom_code BOOLEAN DEFAULT FALSE
                )
            """)
            conn.commit()
            logger.info("База данных успешно инициализирована")

    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для подключений к базе данных."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            logger.error(f"Ошибка базы данных: {e}")
            raise
        finally:
            conn.close()

    def create_short_url(
        self, original_url: str, short_code: str, custom_code: bool = False
    ) -> bool:
        """Создать новую запись короткой ссылки."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO urls (original_url, short_code, custom_code)
                    VALUES (?, ?, ?)
                    """,
                    (original_url, short_code, custom_code),
                )
                conn.commit()
                logger.info(f"Создана короткая ссылка: {short_code} -> {original_url}")
                return True
        except sqlite3.IntegrityError as e:
            logger.warning(f"Короткий код {short_code} уже существует: {e}")
            return False
        except Exception as e:
            logger.error(f"Ошибка создания короткой ссылки: {e}")
            return False

    def get_url_by_code(self, short_code: str) -> Optional[Tuple[str, int]]:
        """Получить оригинальный URL по короткому коду и увеличить счетчик доступа."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE urls 
                    SET access_count = access_count + 1, 
                        last_accessed = CURRENT_TIMESTAMP
                    WHERE short_code = ?
                    """,
                    (short_code,),
                )

                cursor.execute(
                    "SELECT original_url, access_count FROM urls WHERE short_code = ?",
                    (short_code,),
                )
                result = cursor.fetchone()

                if result:
                    conn.commit()
                    logger.info(f"Доступ к короткой ссылке: {short_code}")
                    return (result["original_url"], result["access_count"])
                else:
                    logger.warning(f"Короткий код не найден: {short_code}")
                    return None
        except Exception as e:
            logger.error(f"Ошибка получения URL: {e}")
            return None

    def delete_url(self, short_code: str) -> bool:
        """Удалить URL по короткому коду."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM urls WHERE short_code = ?", (short_code,)
                )
                deleted = cursor.rowcount > 0
                conn.commit()
                if deleted:
                    logger.info(f"Удалена короткая ссылка: {short_code}")
                else:
                    logger.warning(f"Короткий код не найден для удаления: {short_code}")
                return deleted
        except Exception as e:
            logger.error(f"Ошибка удаления URL: {e}")
            return False

    def get_url_stats(self, short_code: str) -> Optional[dict]:
        """Получить статистику для короткой ссылки."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT original_url, short_code, created_at, 
                           access_count, last_accessed, custom_code
                    FROM urls WHERE short_code = ?
                    """,
                    (short_code,),
                )
                result = cursor.fetchone()

                if result:
                    return dict(result)
                return None
        except Exception as e:
            logger.error(f"Ошибка получения статистики URL: {e}")
            return None

    def code_exists(self, short_code: str) -> bool:
        """Проверить, существует ли уже короткий код."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT 1 FROM urls WHERE short_code = ?", (short_code,)
                )
                return cursor.fetchone() is not None
        except Exception as e:
            logger.error(f"Ошибка проверки существования кода: {e}")
            return False
