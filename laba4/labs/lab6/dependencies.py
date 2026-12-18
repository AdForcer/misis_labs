from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request

from .service import GameApiService


async def get_game(request: Request) -> AsyncIterator[GameApiService]:
    async with request.app.state.game_lock:
        yield request.app.state.game


Game = Annotated[GameApiService, Depends(get_game)]
