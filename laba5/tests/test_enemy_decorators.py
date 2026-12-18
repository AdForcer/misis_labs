from unittest.mock import create_autospec

import pytest

from labs.lab3.combat.hit import Hit
from labs.lab3.enemy.armored_enemy import ArmoredEnemy
from labs.lab3.enemy.enemy import Enemy
from labs.lab3.enemy.goblin import Goblin
from labs.lab3.enemy.legendary_enemy import LegendaryEnemy
from labs.lab3.enemy.windfury_enemy import WindfuryEnemy


@pytest.mark.parametrize("incoming, expected", [(0, 0), (1, 1), (10, 5), (11, 6)])
def test_armor_reduces_damage_on_wrapped_enemy(incoming, expected):
    goblin = Goblin()
    armored = ArmoredEnemy(goblin)
    before = goblin.health

    damage = armored.receive_hit(incoming)

    assert damage.amount == expected
    assert armored.health == goblin.health == before - expected


def test_armor_rejects_negative_damage():
    goblin = Goblin()
    with pytest.raises(ValueError):
        ArmoredEnemy(goblin).receive_hit(-1)
    assert goblin.health == goblin.max_health


@pytest.mark.parametrize("first, second", [(False, False), (True, False), (False, True)])
def test_windfury_combines_two_independent_hits(first, second):
    enemy = create_autospec(Enemy, instance=True)
    enemy.roll_damage.side_effect = [Hit(5, first), Hit(8, second)]

    hit = WindfuryEnemy(enemy).roll_damage()

    assert hit == Hit(13, first or second)
    assert enemy.roll_damage.call_count == 2


def test_legendary_and_windfury_bonuses_stack():
    enemy = create_autospec(Enemy, instance=True)
    enemy.roll_damage.return_value = Hit(7, True)
    enemy.experience_reward = 20
    enemy.roll_gold_reward.return_value = 10
    elite = WindfuryEnemy(LegendaryEnemy(enemy))

    assert elite.roll_damage() == Hit(28, True)
    assert elite.experience_reward == 60
    assert elite.roll_gold_reward() == 30
    enemy.roll_gold_reward.assert_called_once_with()
