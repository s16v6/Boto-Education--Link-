import pytest
import tempfile
import os
from src.database import Database
from src.url_service import URLService


@pytest.fixture
def temp_db():
    """Создать временную базу данных для тестирования."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    db = Database(path)
    yield db
    os.unlink(path)


@pytest.fixture
def url_service(temp_db):
    """Создать экземпляр URL сервиса с временной базой данных."""
    return URLService(temp_db)


class TestURLService:
    def test_validate_url_valid(self, url_service):
        """Тест валидации URL с действительными URL."""
        assert url_service.validate_url("https://example.com")
        assert url_service.validate_url("http://test.org")
        assert url_service.validate_url("https://sub.domain.com/path")

    def test_validate_url_invalid(self, url_service):
        """Тест валидации URL с недействительными URL."""
        assert not url_service.validate_url("not-a-url")
        assert not url_service.validate_url("ftp://example.com")
        assert not url_service.validate_url("")
        assert not url_service.validate_url("just-text")

    def test_generate_short_code(self, url_service):
        """Тест генерации короткого кода."""
        code1 = url_service.generate_short_code()
        code2 = url_service.generate_short_code()
        
        assert len(code1) == 6
        assert len(code2) == 6
        assert code1 != code2
        assert code1.isalnum()

    def test_create_short_url_success(self, url_service):
        """Тест успешного создания короткой ссылки."""
        short_url = url_service.create_short_url("https://example.com")
        assert short_url is not None
        assert short_url.startswith("http://localhost:8000/")
        assert len(short_url.split("/")[-1]) == 6

    def test_create_short_url_invalid(self, url_service):
        """Тест создания короткой ссылки с недействительным URL."""
        result = url_service.create_short_url("invalid-url")
        assert result is None

    def test_create_custom_short_url(self, url_service):
        """Тест создания короткой ссылки с пользовательским кодом."""
        short_url = url_service.create_short_url(
            "https://example.com", "custom123"
        )
        assert short_url == "http://localhost:8000/custom123"

    def test_create_custom_short_url_invalid(self, url_service):
        """Тест создания короткой ссылки с недействительным пользовательским кодом."""
        result = url_service.create_short_url(
            "https://example.com", "invalid@code"
        )
        assert result is None

    def test_create_duplicate_custom_code(self, url_service):
        """Тест создания дубликата пользовательского кода."""
        url_service.create_short_url("https://example.com", "custom123")
        result = url_service.create_short_url(
            "https://another.com", "custom123"
        )
        assert result is None

    def test_get_original_url(self, url_service):
        """Тест получения оригинального URL."""
        short_url = url_service.create_short_url("https://example.com")
        code = short_url.split("/")[-1]
        
        original = url_service.get_original_url(code)
        assert original == "https://example.com"

    def test_get_nonexistent_original_url(self, url_service):
        """Тест получения несуществующего оригинального URL."""
        result = url_service.get_original_url("nonexistent")
        assert result is None

    def test_delete_short_url(self, url_service):
        """Тест удаления короткой ссылки."""
        short_url = url_service.create_short_url("https://example.com")
        code = short_url.split("/")[-1]
        
        result = url_service.delete_short_url(code)
        assert result is True
        assert url_service.get_original_url(code) is None

    def test_delete_nonexistent_short_url(self, url_service):
        """Тест удаления несуществующей короткой ссылки."""
        result = url_service.delete_short_url("nonexistent")
        assert result is False

    def test_get_url_stats(self, url_service):
        """Тест получения статистики URL."""
        short_url = url_service.create_short_url("https://example.com")
        code = short_url.split("/")[-1]
        
        stats = url_service.get_url_stats(code)
        assert stats is not None
        assert stats['original_url'] == "https://example.com"
        assert stats['short_code'] == code
        assert stats['access_count'] == 0
        assert stats['custom_code'] is False
