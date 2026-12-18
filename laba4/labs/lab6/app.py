from asyncio import Lock
from pathlib import Path

from fastapi import FastAPI

from labs.lab3.game.game_facade import GameFacade
from .api_error import ApiError
from .controllers import catalog, gameplay, heroes
from .handlers import register_handlers
from .service import GameApiService


def create_app(save_file: Path = Path("saves/api-heroes.json")) -> FastAPI:
    app = FastAPI(
        title="API игры",
        version="1.0",
        openapi_url="/openapi",
        docs_url="/docs",
        swagger_ui_parameters={"tryItOutEnabled": True},
        responses={
            "4XX": {"model": ApiError, "description": "Ошибка запроса"},
            500: {"model": ApiError, "description": "Внутренняя ошибка сервера"},
        },
    )
    app.state.game = GameApiService(GameFacade(save_file))
    app.state.game_lock = Lock()
    app.include_router(catalog.router)
    app.include_router(heroes.router)
    app.include_router(gameplay.router)
    register_handlers(app)
    return app


app = create_app()
