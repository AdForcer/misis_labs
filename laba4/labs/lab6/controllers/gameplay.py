from fastapi import APIRouter

from ..api_error import ApiError
from ..dependencies import Game
from ..requests import ExpeditionRequest, InventoryRequest, PurchaseRequest
from ..responses import EquipmentChangeResponse, ExpeditionResponse, ExpeditionResultResponse, TradeResponse


router = APIRouter(
    prefix="/api/v1/heroes/{heroName}",
    tags=["Игра"],
    responses={404: {"model": ApiError, "description": "Герой не найден"}},
)


@router.post(
    "/purchases",
    summary="Купить предмет",
    responses={
        400: {"model": ApiError, "description": "Неверный код товара"},
        409: {"model": ApiError, "description": "INSUFFICIENT_GOLD — недостаточно золота"},
    },
)
def buy(heroName: str, request: PurchaseRequest, game: Game) -> TradeResponse:
    return game.buy(heroName, request)


@router.post(
    "/sales",
    summary="Продать предмет из инвентаря",
    responses={400: {"model": ApiError, "description": "Неверный индекс предмета"}},
)
def sell(heroName: str, request: InventoryRequest, game: Game) -> TradeResponse:
    return game.sell(heroName, request)


@router.post(
    "/equipment-changes",
    summary="Экипировать предмет",
    responses={400: {"model": ApiError, "description": "Неверный индекс предмета"}},
)
def equip(heroName: str, request: InventoryRequest, game: Game) -> EquipmentChangeResponse:
    return game.equip(heroName, request)


@router.post(
    "/expeditions",
    summary="Провести экспедицию",
    responses={400: {"model": ApiError, "description": "Неверный код тактики или локации"}},
)
def explore(heroName: str, request: ExpeditionRequest, game: Game) -> ExpeditionResultResponse:
    return game.explore(heroName, request)


@router.get("/expeditions", summary="Журнал экспедиций")
def journal(heroName: str, game: Game) -> list[ExpeditionResponse]:
    return game.journal(heroName)
