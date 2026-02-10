import pytest
import tempfile
import os
from src.database import Database


@pytest.fixture
def temp_db():
    """Создать временную базу данных для тестирования."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    db = Database(path)
    yield db
    os.unlink(path)


class TestDatabase:
    def test_init_database(self, temp_db):
        """Тест инициализации базы данных."""
        assert temp_db.db_path.endswith('.db')
        with temp_db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
            tables = [row[0] for row in cursor.fetchall()]
            assert 'urls' in tables

    def test_create_short_url(self, temp_db):
        """Тест создания короткой ссылки."""
        result = temp_db.create_short_url(
            "https://example.com", "test123"
        )
        assert result is True
        assert temp_db.code_exists("test123")

    def test_create_duplicate_short_url(self, temp_db):
        """Тест создания дубликата короткой ссылки."""
        temp_db.create_short_url("https://example.com", "test123")
        result = temp_db.create_short_url(
            "https://another.com", "test123"
        )
        assert result is False

    def test_get_url_by_code(self, temp_db):
        """Тест получения URL по короткому коду."""
        temp_db.create_short_url("https://example.com", "test123")
        result = temp_db.get_url_by_code("test123")
        assert result is not None
        assert result[0] == "https://example.com"
        assert result[1] == 1  # счетчик доступа

    def test_get_nonexistent_url(self, temp_db):
        """Тест получения несуществующего URL."""
        result = temp_db.get_url_by_code("nonexistent")
        assert result is None

    def test_delete_url(self, temp_db):
        """Тест удаления URL."""
        temp_db.create_short_url("https://example.com", "test123")
        result = temp_db.delete_url("test123")
        assert result is True
        assert not temp_db.code_exists("test123")

    def test_delete_nonexistent_url(self, temp_db):
        """Тест удаления несуществующего URL."""
        result = temp_db.delete_url("nonexistent")
        assert result is False

    def test_get_url_stats(self, temp_db):
        """Тест получения статистики URL."""
        temp_db.create_short_url("https://example.com", "test123")
        stats = temp_db.get_url_stats("test123")
        assert stats is not None
        assert stats['original_url'] == "https://example.com"
        assert stats['short_code'] == "test123"
        assert stats['access_count'] == 0
        assert stats['custom_code'] is False

    def test_access_count_increment(self, temp_db):
        """Тест правильного увеличения счетчика доступа."""
        temp_db.create_short_url("https://example.com", "test123")
        
        # Первый доступ
        temp_db.get_url_by_code("test123")
        stats = temp_db.get_url_stats("test123")
        assert stats['access_count'] == 1
        
        # Второй доступ
        temp_db.get_url_by_code("test123")
        stats = temp_db.get_url_stats("test123")
        assert stats['access_count'] == 2
