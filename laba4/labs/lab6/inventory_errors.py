class InventoryIndexError(ValueError):
    def __init__(self):
        super().__init__("Нет предмета с таким индексом")
