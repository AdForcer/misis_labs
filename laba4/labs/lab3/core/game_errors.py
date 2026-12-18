class HeroNotFoundError(ValueError):
    def __init__(self, name: str):
        super().__init__(f"Герой с именем {name} не существует")


class HeroAlreadyExistsError(ValueError):
    def __init__(self, name: str):
        super().__init__(f"Герой с именем {name} уже существует")


class InsufficientGoldError(ValueError):
    def __init__(self, price: int, gold: int):
        super().__init__(f"Не хватает золота: нужно {price}, есть {gold}")
