from urllib.parse import quote

from fastapi import APIRouter, Response

from ..api_error import ApiError
from ..dependencies import Game
from ..requests import CreateHeroRequest
from ..responses import HeroResponse


router = APIRouter(prefix="/api/v1/heroes", tags=["Герои"])


@router.get("", summary="Список героев")
def heroes(game: Game) -> list[HeroResponse]:
    return game.heroes()


@router.get(
    "/{heroName}",
    summary="Герой, инвентарь, экипировка и достижения",
    responses={404: {"model": ApiError, "description": "Герой не найден"}},
)
def hero(heroName: str, game: Game) -> HeroResponse:
    return game.hero(heroName)


@router.post(
    "",
    status_code=201,
    summary="Создать героя",
    responses={
        201: {
            "description": "Герой создан",
            "headers": {
                "Location": {
                    "description": "Адрес созданного героя",
                    "schema": {"type": "string"},
                }
            },
        },
        400: {"model": ApiError, "description": "Некорректное имя или код класса"},
        409: {"model": ApiError, "description": "HERO_NAME_TAKEN — имя уже занято"},
    },
)
def create_hero(request: CreateHeroRequest, response: Response, game: Game) -> HeroResponse:
    hero = game.create_hero(request)
    response.headers["Location"] = f"/api/v1/heroes/{quote(hero.name, safe='')}"
    return hero
