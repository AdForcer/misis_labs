from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.default_catalog import ELVEN_BOW, create_default_catalog
from labs.lab3.item.enchantment import FIERY, SHARP, STURDY
from labs.lab3.progress.achievement import Achievement
from labs.lab3.storage.file_hero_repository import FileHeroRepository


def test_restores_hero_through_new_repository(tmp_path):
    catalog = create_default_catalog()
    file = tmp_path / "saves" / "heroes.json"
    writer = FileHeroRepository(file, catalog)
    bow = catalog.create_weapon(ELVEN_BOW)
    bow.enchant(FIERY)
    original = (
        Hero.Builder()
        .set_name("Артур")
        .set_hero_class(HeroClass.WARRIOR)
        .set_starter_kit(HeroClass.WARRIOR.starter_kit(catalog))
        .set_level(2)
        .set_experience(35)
        .set_gold(175)
        .set_inventory([bow])
        .set_achievements([Achievement.FIRST_BLOOD])
        .build()
    )
    original.weapon.enchant(SHARP)
    original.armor.enchant(STURDY)

    writer.save(original)
    reader = FileHeroRepository(file, create_default_catalog())
    restored = reader.find_by_name("Артур")

    assert restored is not None
    assert restored is not original
    assert restored.name == "Артур"
    assert restored.hero_class == HeroClass.WARRIOR
    assert restored.level == 2
    assert restored.experience == 35
    assert restored.gold == 175
    assert restored.weapon.code == original.weapon.code
    assert restored.weapon.enchantments == (SHARP,)
    assert restored.armor.code == original.armor.code
    assert restored.armor.enchantments == (STURDY,)
    assert len(restored.inventory) == 1
    assert restored.inventory[0].code == ELVEN_BOW
    assert restored.inventory[0].enchantments == (FIERY,)
    assert restored.achievements == (Achievement.FIRST_BLOOD,)


def test_missing_file_means_empty_storage(tmp_path):
    repository = FileHeroRepository(tmp_path / "missing.json", create_default_catalog())
    assert repository.find_all() == []
    assert repository.find_by_name("Артур") is None
