from labs.lab3.game.game_facade import GameFacade
from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.armor import Armor
from labs.lab3.item.bow import Bow
from labs.lab3.item.item import Item
from labs.lab3.item.staff import Staff
from labs.lab3.item.weapon import Weapon
from labs.lab3.tactic.tactic import Tactic
from labs.lab3.world.expedition_report import ExpeditionReport
from labs.lab3.world.location import Location

from . import responses as dto


class ApiMapper:
    def __init__(self, game: GameFacade):
        self.game = game

    def to_item_response(self, item: Item) -> dto.ItemResponse:
        damage = item.damage if isinstance(item, Weapon) else None
        return dto.ItemResponse(
            code=item.code,
            name=item.name,
            description=item.description,
            type="weapon" if isinstance(item, Weapon) else "armor",
            price=item.price,
            sell_price=self.game.sell_price(item),
            damage=damage,
            min_damage=item.min_damage if isinstance(item, Staff) else damage,
            max_damage=item.max_damage if isinstance(item, Staff) else damage,
            critical_chance=item.critical_chance if isinstance(item, Bow) else None,
            defense=item.defense if isinstance(item, Armor) else None,
            enchantments=[dto.EnchantmentResponse.model_validate(e) for e in item.enchantments],
        )

    def to_hero_class_response(self, hero_class: HeroClass) -> dto.HeroClassResponse:
        kit = self.game.get_starter_kit(hero_class.code)
        return dto.HeroClassResponse(
            code=hero_class.code,
            name=hero_class.display_name,
            base_health=hero_class.base_health,
            evasion=hero_class.evasion(),
            barrier=hero_class.barrier(),
            starter_kit=[self.to_item_response(item) for item in kit],
        )

    def to_location_response(self, location: Location) -> dto.LocationResponse:
        return dto.LocationResponse(
            code=location.code,
            name=location.display_name,
            recommended_level=location.recommended_level,
        )

    def to_tactic_response(self, tactic: Tactic) -> dto.TacticResponse:
        return dto.TacticResponse(code=tactic.code, name=tactic.display_name, description=tactic.description)

    def to_hero_response(self, hero: Hero) -> dto.HeroResponse:
        hero_class = hero.hero_class
        return dto.HeroResponse(
            name=hero.name,
            hero_class_code=hero_class.code,
            hero_class_name=hero_class.display_name,
            level=hero.level,
            level_damage_bonus=hero.level_damage_bonus,
            evasion=hero_class.evasion(hero.level),
            barrier=hero_class.barrier(hero.level),
            health=hero.health,
            max_health=hero.max_health,
            experience=hero.experience,
            experience_to_next_level=hero.experience_to_next_level,
            gold=hero.gold,
            weapon=self.to_item_response(hero.weapon),
            armor=self.to_item_response(hero.armor),
            inventory=[
                dto.InventoryEntryResponse(inventory_index=index, item=self.to_item_response(item))
                for index, item in enumerate(hero.inventory)
            ],
            achievements=[
                dto.AchievementResponse(code=a.code, name=a.display_name, description=a.description)
                for a in hero.achievements
            ],
        )

    def to_trade_response(self, item: Item, gold: int, hero: dto.HeroResponse) -> dto.TradeResponse:
        return dto.TradeResponse(item=self.to_item_response(item), gold_change=gold, hero=hero)

    def to_equipment_response(self, item: Item, hero: dto.HeroResponse) -> dto.EquipmentChangeResponse:
        return dto.EquipmentChangeResponse(item=self.to_item_response(item), hero=hero)

    def to_expedition_response(self, report: ExpeditionReport) -> dto.ExpeditionResponse:
        battle = report.battle
        events = [
            dto.BattleEventResponse(
                round=e.round,
                type=e.type.name.lower(),
                source=e.source.value,
                target=e.target.value,
                amount=e.amount,
                target_health_after=e.target_health_after,
            )
            for e in battle.events
        ]
        rewards = report.rewards
        return dto.ExpeditionResponse(
            seed=str(report.seed),
            location_code=report.location_code,
            tactic_code=report.tactic_code,
            battle=dto.BattleResponse(
                hero=dto.ParticipantResponse.model_validate(battle.hero),
                enemy=dto.ParticipantResponse.model_validate(battle.enemy),
                outcome=battle.outcome.value,
                events=events,
            ),
            rewards=dto.RewardsResponse(
                experience=rewards.experience,
                gold=rewards.gold,
                levels_gained=rewards.levels_gained,
                loot=[self.to_item_response(rewards.loot)] if rewards.loot else [],
            ),
        )

    def to_expedition_result_response(
        self, report: ExpeditionReport, hero: dto.HeroResponse
    ) -> dto.ExpeditionResultResponse:
        return dto.ExpeditionResultResponse(expedition=self.to_expedition_response(report), hero=hero)
