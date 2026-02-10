import logging
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

from .database import Database
from .url_service import URLService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Сокращатель URL",
    description="Простой сервис сокращения URL",
    version="1.0.0",
)

db = Database()
url_service = URLService(db)


class ShortenRequest(BaseModel):
    url: HttpUrl
    custom_code: str | None = None


class ShortenResponse(BaseModel):
    short_url: str


class ErrorResponse(BaseModel):
    error: str


class StatsResponse(BaseModel):
    original_url: str
    short_code: str
    access_count: int
    created_at: str
    last_accessed: str | None
    custom_code: bool


@app.post("/shorten", response_model=ShortenResponse)
async def shorten_url(request: ShortenRequest):
    """Создать короткую ссылку для данного длинного URL."""
    try:
        original_url = str(request.url)
        custom_code = request.custom_code

        short_url = url_service.create_short_url(original_url, custom_code)
        if short_url is None:
            if custom_code and url_service.db.code_exists(custom_code):
                raise HTTPException(
                    status_code=409, detail="Пользовательский код уже существует"
                )
            raise HTTPException(
                status_code=400, detail="Не удалось создать короткую ссылку"
            )

        logger.info(f"Создана короткая ссылка: {short_url} для {original_url}")
        return ShortenResponse(short_url=short_url)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка в shorten_url: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/{code:path}")
async def redirect_to_url(code: str, request: Request):
    """Перенаправить на оригинальный URL для данного короткого кода."""
    try:
        if not code:
            raise HTTPException(status_code=400, detail="Short code is required")

        original_url = url_service.get_original_url(code)
        if original_url is None:
            raise HTTPException(status_code=404, detail="Short URL not found")

        logger.info(f"Перенаправление {code} на {original_url}")
        return RedirectResponse(url=original_url, status_code=302)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка в redirect_to_url: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.delete("/{code:path}")
async def delete_url(code: str):
    """Удалить короткую ссылку."""
    try:
        if not code:
            raise HTTPException(status_code=400, detail="Short code is required")

        success = url_service.delete_short_url(code)
        if not success:
            raise HTTPException(status_code=404, detail="Short URL not found")

        logger.info(f"Удалена короткая ссылка: {code}")
        return {"message": "Короткая ссылка успешно удалена"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка в delete_url: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/{code:path}/stats", response_model=StatsResponse)
async def get_url_stats(code: str):
    """Получить статистику для короткой ссылки."""
    try:
        if not code:
            raise HTTPException(status_code=400, detail="Short code is required")

        stats = url_service.get_url_stats(code)
        if stats is None:
            raise HTTPException(status_code=404, detail="Short URL not found")

        return StatsResponse(**stats)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Неожиданная ошибка в get_url_stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/")
async def root():
    """Корневой эндпоинт с информацией об API."""
    return {
        "message": "API Сокращателя URL",
        "version": "1.0.0",
        "endpoints": {
            "POST /shorten": "Создать короткую ссылку",
            "GET /{code}": "Перенаправить на оригинальный URL",
            "DELETE /{code}": "Удалить короткую ссылку",
            "GET /{code}/stats": "Получить статистику URL",
        },
    }


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Пользовательский обработчик HTTP исключений."""
    return Response(
        content=ErrorResponse(error=exc.detail).model_dump_json(),
        status_code=exc.status_code,
        media_type="application/json",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
