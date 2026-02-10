import random
import string
import logging
from urllib.parse import urlparse
from typing import Optional

from .database import Database

logger = logging.getLogger(__name__)


class URLService:
    def __init__(self, db: Database):
        self.db = db
        self.base_url = "http://localhost:8000"

    def generate_short_code(self, length: int = 6) -> str:
        """Сгенерировать случайный короткий код."""
        chars = string.ascii_letters + string.digits
        return ''.join(random.choices(chars, k=length))

    def validate_url(self, url: str) -> bool:
        """Проверить, правильно ли отформатирован URL."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    def create_short_url(
        self, original_url: str, custom_code: Optional[str] = None
    ) -> Optional[str]:
        """Создать короткую ссылку для данного оригинального URL."""
        if not self.validate_url(original_url):
            logger.warning(f"Предоставлен недействительный URL: {original_url}")
            return None

        if custom_code:
            if not custom_code.isalnum():
                logger.warning(f"Недействительный пользовательский код: {custom_code}")
                return None

            if self.db.code_exists(custom_code):
                logger.warning(f"Пользовательский код уже существует: {custom_code}")
                return None

            short_code = custom_code
            is_custom = True
        else:
            max_attempts = 10
            for _ in range(max_attempts):
                short_code = self.generate_short_code()
                if not self.db.code_exists(short_code):
                    break
            else:
                logger.error("Не удалось сгенерировать уникальный короткий код")
                return None
            is_custom = False

        if self.db.create_short_url(original_url, short_code, is_custom):
            return f"{self.base_url}/{short_code}"
        return None

    def get_original_url(self, short_code: str) -> Optional[str]:
        """Получить оригинальный URL для данного короткого кода."""
        result = self.db.get_url_by_code(short_code)
        if result:
            return result[0]
        return None

    def delete_short_url(self, short_code: str) -> bool:
        """Удалить короткую ссылку."""
        return self.db.delete_url(short_code)

    def get_url_stats(self, short_code: str) -> Optional[dict]:
        """Получить статистику для короткой ссылки."""
        return self.db.get_url_stats(short_code)
