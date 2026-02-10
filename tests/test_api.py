import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from src.main import app
from src.database import Database


@pytest.fixture
def temp_db():
    """Создать временную базу данных для тестирования."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    # Заменить глобальный экземпляр базы данных
    original_db = app.state.db if hasattr(app.state, 'db') else None
    app.state.db = Database(path)
    
    yield app.state.db
    
    os.unlink(path)
    if original_db:
        app.state.db = original_db


@pytest.fixture
def client(temp_db):
    """Создать тестовый клиент с временной базой данных."""
    return TestClient(app)


class TestAPI:
    def test_root_endpoint(self, client):
        """Тест корневого эндпоинта."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "endpoints" in data

    def test_shorten_url_success(self, client):
        """Тест успешного сокращения URL."""
        payload = {"url": "https://example.com"}
        response = client.post("/shorten", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "short_url" in data
        assert data["short_url"].startswith("http://localhost:8000/")

    def test_shorten_url_with_custom_code(self, client):
        """Тест сокращения URL с пользовательским кодом."""
        payload = {"url": "https://example.com", "custom_code": "custom123"}
        response = client.post("/shorten", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["short_url"] == "http://localhost:8000/custom123"

    def test_shorten_url_invalid_url(self, client):
        """Тест сокращения URL с недействительным URL."""
        payload = {"url": "invalid-url"}
        response = client.post("/shorten", json=payload)
        
        assert response.status_code == 422  # Ошибка валидации

    def test_shorten_url_duplicate_custom_code(self, client):
        """Тест дубликата пользовательского кода."""
        payload = {"url": "https://example.com", "custom_code": "test123"}
        client.post("/shorten", json=payload)
        
        # Попытка создать дубликат
        response = client.post("/shorten", json=payload)
        assert response.status_code == 409
        assert "уже существует" in response.json()["error"]

    def test_redirect_success(self, client):
        """Тест успешного перенаправления."""
        # Сначала создать короткую ссылку
        payload = {"url": "https://example.com"}
        response = client.post("/shorten", json=payload)
        short_url = response.json()["short_url"]
        code = short_url.split("/")[-1]
        
        # Тест перенаправления
        response = client.get(f"/{code}")
        assert response.status_code == 302
        assert response.headers["location"] == "https://example.com"

    def test_redirect_not_found(self, client):
        """Тест перенаправления с несуществующим кодом."""
        response = client.get("/nonexistent")
        assert response.status_code == 404
        assert "not found" in response.json()["error"]

    def test_delete_url_success(self, client):
        """Тест успешного удаления URL."""
        # Create a short URL first
        payload = {"url": "https://example.com"}
        response = client.post("/shorten", json=payload)
        short_url = response.json()["short_url"]
        code = short_url.split("/")[-1]
        
        # Удалить ее
        response = client.delete(f"/{code}")
        assert response.status_code == 200
        assert "успешно удалена" in response.json()["message"]

    def test_delete_url_not_found(self, client):
        """Тест удаления несуществующего URL."""
        response = client.delete("/nonexistent")
        assert response.status_code == 404
        assert "not found" in response.json()["error"]

    def test_get_stats_success(self, client):
        """Тест получения статистики URL."""
        # Create a short URL first
        payload = {"url": "https://example.com"}
        response = client.post("/shorten", json=payload)
        short_url = response.json()["short_url"]
        code = short_url.split("/")[-1]
        
        # Получить статистику
        response = client.get(f"/{code}/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["original_url"] == "https://example.com"
        assert data["short_code"] == code
        assert data["access_count"] == 0

    def test_get_stats_not_found(self, client):
        """Тест получения статистики для несуществующего URL."""
        response = client.get("/nonexistent/stats")
        assert response.status_code == 404
        assert "not found" in response.json()["error"]

    def test_access_count_increments(self, client):
        """Тест увеличения счетчика доступа."""
        # Create a short URL
        payload = {"url": "https://example.com"}
        response = client.post("/shorten", json=payload)
        short_url = response.json()["short_url"]
        code = short_url.split("/")[-1]
        
        # Проверить начальную статистику
        response = client.get(f"/{code}/stats")
        assert response.json()["access_count"] == 0
        
        # Обращение к URL
        client.get(f"/{code}")
        
        # Проверить статистику снова
        response = client.get(f"/{code}/stats")
        assert response.json()["access_count"] == 1
