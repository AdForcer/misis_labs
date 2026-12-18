from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class ResponseDto(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class EnchantmentResponse(ResponseDto):
    """Бонусы, которые зачарование добавляет предмету."""

    code: str
    name: str
    bonus_damage: int
    bonus_defense: float = Field(description="Прибавка к доле поглощаемого урона")
    bonus_price: int = Field(description="Надбавка к цене предмета в золоте")


class ItemResponse(ResponseDto):
    """Характеристики предмета с учетом его зачарований."""

    code: str
    name: str
    type: Literal["weapon", "armor"]
    description: str
    price: int = Field(description="Цена покупки в золоте")
    sell_price: int = Field(description="Сколько золота герой получит при продаже")
    damage: int | None = Field(description="Базовый урон оружия")
    min_damage: int | None = Field(description="Минимальный урон оружия при обычном ударе")
    max_damage: int | None = Field(description="Максимальный урон оружия при обычном ударе")
    critical_chance: float | None = Field(description="Вероятность критического удара для лука, от 0 до 1")
    defense: float | None = Field(description="Доля урона, которую поглощает броня, от 0 до 1")
    enchantments: list[EnchantmentResponse]


class InventoryEntryResponse(ResponseDto):
    """Предмет в текущем инвентаре героя."""

    inventory_index: int = Field(description="Позиция предмета в инвентаре, начиная с нуля")
    item: ItemResponse


class AchievementResponse(ResponseDto):
    """Достижение, которое открыл герой."""

    code: str
    name: str
    description: str


class HeroResponse(ResponseDto):
    """Текущее состояние героя."""

    name: str = Field(description="Уникальное имя героя, по которому к нему обращаются в API")
    hero_class_code: str = Field(description="Код класса героя из ответа GET /api/v1/hero-classes")
    hero_class_name: str
    level: int
    level_damage_bonus: int = Field(description="Прибавка за уровень героя к урону оружия")
    evasion: float = Field(description="Вероятность уклонения на текущем уровне, от 0 до 1")
    barrier: int = Field(description="Сколько урона барьер может поглотить за бой")
    health: int
    max_health: int
    experience: int = Field(description="Опыт, накопленный на текущем уровне")
    experience_to_next_level: int = Field(description="Порог опыта для перехода на следующий уровень")
    gold: int
    weapon: ItemResponse
    armor: ItemResponse
    inventory: list[InventoryEntryResponse]
    achievements: list[AchievementResponse]


class HeroClassResponse(ResponseDto):
    """Характеристики и снаряжение героя при создании."""

    code: str = Field(description="Код класса для запроса создания героя")
    name: str
    base_health: int
    evasion: float = Field(description="Вероятность уклонения от удара, от 0 до 1")
    barrier: int = Field(description="Начальная прочность магического барьера")
    starter_kit: list[ItemResponse]


class LocationResponse(ResponseDto):
    """Локация, доступная для экспедиции."""

    code: str = Field(description="Код локации для запроса экспедиции")
    name: str
    recommended_level: int


class TacticResponse(ResponseDto):
    """Тактика, которую можно выбрать для экспедиции."""

    code: str = Field(description="Код тактики для запроса экспедиции")
    name: str
    description: str


class TradeResponse(ResponseDto):
    """Результат покупки или продажи предмета."""

    item: ItemResponse
    gold_change: int = Field(
        description="Изменение золота героя. При покупке отрицательное, при продаже положительное."
    )
    hero: HeroResponse = Field(description="Состояние героя после сделки")


class EquipmentChangeResponse(ResponseDto):
    """Экипированный предмет и состояние героя после смены снаряжения."""

    item: ItemResponse
    hero: HeroResponse


class ParticipantResponse(ResponseDto):
    """Участник боя в отчете об экспедиции."""

    code: str = Field(description="Код класса героя или вида противника")
    name: str
    max_health: int


class BattleEventResponse(ResponseDto):
    """Одно событие боя."""

    round: int
    type: Literal["hit", "critical_hit", "evade", "absorb", "power_strike", "defend", "death"]
    source: Literal["hero", "enemy"]
    target: Literal["hero", "enemy"]
    amount: int = Field(
        description="Нанесенный урон для hit и critical_hit, поглощенный урон для absorb. Для остальных событий — 0."
    )
    target_health_after: int = Field(
        description="Здоровье цели после события. Для power_strike и defend поле не используется."
    )


class BattleResponse(ResponseDto):
    """Исход боя и последовательность событий."""

    hero: ParticipantResponse
    enemy: ParticipantResponse
    outcome: Literal["victory", "defeat"] = Field(description="Результат боя для героя")
    events: list[BattleEventResponse] = Field(description="События в порядке их возникновения")


class RewardsResponse(ResponseDto):
    """Изменения по итогам экспедиции."""

    experience: int
    gold: int = Field(description="Изменение золота за поход. При поражении герой может потерять золото.")
    loot: list[ItemResponse] = Field(description="Добыча за поход. Если предмет не выпал, список пуст.")
    levels_gained: int


class ExpeditionResponse(ResponseDto):
    """Отчет о завершенной экспедиции."""

    seed: str = Field(description="Начальное значение генератора случайных чисел для этой экспедиции")
    location_code: str
    tactic_code: str
    battle: BattleResponse
    rewards: RewardsResponse


class ExpeditionResultResponse(ResponseDto):
    """Отчет об экспедиции и состояние героя после похода."""

    expedition: ExpeditionResponse
    hero: HeroResponse
