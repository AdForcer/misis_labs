from unittest.mock import create_autospec

from labs.lab3.combat.hit import Hit
from labs.lab3.enemy.haunted_weapon import HauntedWeapon
from labs.lab3.item.enchantment import SHARP
from labs.lab3.item.sword import Sword
from labs.lab3.item.weapon import Weapon


def test_uses_enchanted_weapon_stats():
    sword = Sword("sword", "Меч", base_price=80, damage=17)
    sword.enchant(SHARP)  # +3 к урону, +20 к цене

    enemy = HauntedWeapon(sword)

    assert enemy.name == "Одержимый Меч"
    assert enemy.health == enemy.max_health == 100
    assert enemy.experience_reward == 50
    assert enemy.roll_damage() == Hit(20, False)


def test_delegates_each_attack_to_weapon():
    weapon = create_autospec(Weapon, instance=True)
    weapon.damage = 10
    weapon.roll_damage.side_effect = [Hit(20, True), Hit(10, False)]
    enemy = HauntedWeapon(weapon)

    assert enemy.roll_damage() == Hit(20, True)
    assert enemy.roll_damage() == Hit(10, False)
    assert weapon.roll_damage.call_count == 2


def test_enemies_have_independent_health_for_same_weapon():
    sword = Sword("sword", "Меч", base_price=20, damage=10)
    first, second = HauntedWeapon(sword), HauntedWeapon(sword)

    first.receive_hit(51)

    assert first.health == 0
    assert not first.is_alive()
    assert second.health == 50
    assert second.is_alive()
