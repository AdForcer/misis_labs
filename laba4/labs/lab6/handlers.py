import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from labs.lab3.core.game_errors import HeroAlreadyExistsError, HeroNotFoundError, InsufficientGoldError
from labs.lab3.core.unknown_code_error import UnknownCodeError
from .api_error import ApiError, ErrorCode, FieldError
from .inventory_errors import InventoryIndexError


def error_response(status: int, code: ErrorCode, message: str, fields: list[FieldError] | None = None):
    body = ApiError(code=code, message=message, fields=fields or [])
    return JSONResponse(status_code=status, content=body.model_dump())


def game_error_handler(status: int, code: ErrorCode):
    async def handle(request: Request, exc: Exception):
        return error_response(status, code, str(exc))

    return handle


def register_handlers(app: FastAPI):
    app.add_exception_handler(HeroNotFoundError, game_error_handler(404, "HERO_NOT_FOUND"))
    app.add_exception_handler(HeroAlreadyExistsError, game_error_handler(409, "HERO_NAME_TAKEN"))
    app.add_exception_handler(InsufficientGoldError, game_error_handler(409, "INSUFFICIENT_GOLD"))
    app.add_exception_handler(UnknownCodeError, game_error_handler(400, "UNKNOWN_CODE"))
    app.add_exception_handler(InventoryIndexError, game_error_handler(400, "INVALID_INVENTORY_INDEX"))

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, exc: RequestValidationError):
        fields = []
        for problem in exc.errors():
            location = problem["loc"]
            fields.append(FieldError(field=str(location[-1]), message=problem["msg"]))
        return error_response(400, "VALIDATION_ERROR", "Проверьте поля запроса", fields)

    @app.exception_handler(Exception)
    async def unexpected(request: Request, exc: Exception):
        logging.getLogger(__name__).exception("Ошибка обработки %s %s", request.method, request.url.path)
        return error_response(500, "INTERNAL_ERROR", "Не удалось выполнить запрос")
