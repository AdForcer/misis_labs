from fastapi import APIRouter

from ..dependencies import Game
from ..responses import HeroClassResponse, ItemResponse, LocationResponse, TacticResponse


router = APIRouter(prefix="/api/v1", tags=["Игровой каталог"])


@router.get("/hero-classes", summary="Классы героев и стартовое снаряжение")
def hero_classes(game: Game) -> list[HeroClassResponse]:
    return game.hero_classes()


@router.get("/locations", summary="Локации и рекомендуемые уровни")
def locations(game: Game) -> list[LocationResponse]:
    return game.locations()


@router.get("/tactics", summary="Тактики боя")
def tactics(game: Game) -> list[TacticResponse]:
    return game.tactics()


@router.get("/shop/items", summary="Ассортимент магазина")
def shop(game: Game) -> list[ItemResponse]:
    return game.shop()
