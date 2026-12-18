from typing import Literal

from pydantic import BaseModel, Field


ErrorCode = Literal[
    "VALIDATION_ERROR",
    "UNKNOWN_CODE",
    "INVALID_INVENTORY_INDEX",
    "HERO_NOT_FOUND",
    "HERO_NAME_TAKEN",
    "INSUFFICIENT_GOLD",
    "INTERNAL_ERROR",
]


class FieldError(BaseModel):
    field: str
    message: str


class ApiError(BaseModel):
    code: ErrorCode = Field(description="Код причины ошибки для клиента")
    message: str = Field(description="Сообщение об ошибке для игрока")
    fields: list[FieldError] = Field(
        description="Нарушения ограничений полей при VALIDATION_ERROR. При любом другом коде список пуст."
    )
