import pytest
from fastapi.testclient import TestClient

from labs.lab6.app import create_app

API = "/api/v1"
HEROES = f"{API}/heroes"
MAGE = {"name": "Merlin", "heroClassCode": "mage"}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "heroes.json")) as client:
        yield client


def test_read_created_hero(client):
    # Arrange
    request = {"name": "Маг Артур", "heroClassCode": "mage"}

    # Act
    created = client.post("/api/v1/heroes", json=request)
    location = created.headers["Location"]
    loaded = client.get(location)

    # Assert
    assert created.status_code == 201
    assert location.startswith("/api/v1/heroes/%D0%9C")
    assert "%20" in location
    assert loaded.status_code == 200
    assert loaded.json() == created.json()
    assert loaded.json()["name"] == "Маг Артур"


@pytest.mark.parametrize("name", [" ", "", "X" * 21, "foo/bar", "a?b"])
def test_invalid_name(client, name):
    # Arrange
    request = {"name": name, "heroClassCode": "mage"}

    # Act
    response = client.post("/api/v1/heroes", json=request)

    # Assert
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert response.json()["fields"][0]["field"] == "name"
    assert client.get(HEROES).json() == []


def test_invalid_index_keeps_item(client):
    # Arrange
    created = client.post("/api/v1/heroes", json={"name": "Merlin", "heroClassCode": "mage"})
    location = created.headers["Location"]
    bought = client.post(f"{location}/purchases", json={"itemCode": "chainmail"})
    assert bought.status_code == 200

    # Act
    sale = client.post(f"{location}/sales", json={"inventoryIndex": 1})
    hero = client.get(location)

    # Assert
    assert sale.status_code == 400
    assert sale.json()["code"] == "INVALID_INVENTORY_INDEX"
    assert hero.status_code == 200
    assert hero.json() == bought.json()["hero"]
    assert hero.json()["inventory"][0]["item"]["code"] == "chainmail"


def test_swagger_and_openapi(client):
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "SwaggerUIBundle" in docs.text and "/openapi" in docs.text
    paths = client.get("/openapi").json()["paths"]
    assert sum(len(operations) for operations in paths.values()) == 12
    assert "Location" in paths[HEROES]["post"]["responses"]["201"]["headers"]
    assert set(paths[HEROES + "/{heroName}/expeditions"]) == {"get", "post"}


def test_catalog(client):
    def entries(path):
        response = client.get(API + path)
        assert response.status_code == 200
        return {entry["code"]: entry for entry in response.json()}

    classes = entries("/hero-classes")
    assert classes["mage"]["barrier"] == 30
    assert classes["ranger"]["evasion"] == 0.15
    assert len(classes["warrior"]["starterKit"]) == 2
    assert entries("/locations")["forest"]["recommendedLevel"] == 1
    assert entries("/tactics")["cautious"]["description"]
    items = entries("/shop/items")
    assert items["chainmail"]["damage"] is None
    assert items["elven-bow"]["criticalChance"] == 0.4
    assert items["ember-staff"]["minDamage"] < items["ember-staff"]["maxDamage"]


def test_create_buy_equip_and_sell(client):
    created = client.post(HEROES, json={**MAGE, "gold": 9999, "level": 99})
    path = created.headers["Location"]
    assert created.json()["gold"] == 50
    assert created.json()["level"] == 1
    assert client.get(HEROES).json() == [created.json()]

    purchase = client.post(path + "/purchases", json={"itemCode": "chainmail"})
    assert purchase.status_code == 200
    assert purchase.json()["goldChange"] == -40
    assert purchase.json()["hero"]["gold"] == 10

    equip = client.post(path + "/equipment-changes", json={"inventoryIndex": 0})
    assert equip.status_code == 200
    hero = equip.json()["hero"]
    assert hero["armor"]["code"] == "chainmail"
    assert hero["inventory"][0]["item"]["code"] == "linen-robe"

    sale = client.post(path + "/sales", json={"inventoryIndex": 0})
    assert sale.status_code == 200
    assert sale.json()["goldChange"] == 7
    assert sale.json()["hero"]["gold"] == 17
    assert sale.json()["hero"]["inventory"] == []
    assert client.get(path).json() == sale.json()["hero"]


@pytest.mark.parametrize("suffix", ["", "/expeditions"])
def test_unknown_hero(client, suffix):
    response = client.get(f"{HEROES}/Merlin{suffix}")
    assert response.status_code == 404
    assert response.json()["code"] == "HERO_NOT_FOUND"
    assert response.json()["fields"] == []


@pytest.mark.parametrize(
    "path, payload, status, code",
    [
        ("", MAGE, 409, "HERO_NAME_TAKEN"),
        ("/Merlin/purchases", {"itemCode": "iron-sword"}, 409, "INSUFFICIENT_GOLD"),
        ("/Merlin/purchases", {"itemCode": "unknown"}, 400, "UNKNOWN_CODE"),
        ("/Merlin/sales", {"inventoryIndex": -1}, 400, "VALIDATION_ERROR"),
        ("/Merlin/sales", {"inventoryIndex": False}, 400, "VALIDATION_ERROR"),
        ("/Merlin/equipment-changes", {"inventoryIndex": 0}, 400, "INVALID_INVENTORY_INDEX"),
        ("/Merlin/expeditions", {"locationCode": "forest", "tacticCode": "bad"}, 400, "UNKNOWN_CODE"),
    ],
)
def test_rejected_action_preserves_hero(client, path, payload, status, code):
    created = client.post(HEROES, json=MAGE)
    response = client.post(HEROES + path, json=payload)
    assert response.status_code == status
    assert response.json()["code"] == code
    assert response.json()["message"]
    assert bool(response.json()["fields"]) == (code == "VALIDATION_ERROR")
    assert client.get(HEROES).json() == [created.json()]


def test_expedition_and_restart(tmp_path):
    save_file = tmp_path / "heroes.json"
    with TestClient(create_app(save_file)) as client:
        path = client.post(HEROES, json=MAGE).headers["Location"]
        journal = path + "/expeditions"
        assert client.get(journal).json() == []
        request = {"locationCode": "forest", "tacticCode": "cautious"}
        response = client.post(journal, json=request)
        assert response.status_code == 200
        report = response.json()["expedition"]
        hero = response.json()["hero"]
        assert report["battle"]["events"][-1]["type"] == "death"
        assert report["battle"]["outcome"] in ("victory", "defeat")
        assert hero["gold"] == 50 + report["rewards"]["gold"]
        assert client.get(journal).json() == [report]
        assert client.get(path).json() == hero

    with TestClient(create_app(save_file)) as restarted:
        restored = restarted.get(path).json()
        for field in ("name", "gold", "experience", "inventory", "achievements"):
            assert restored[field] == hero[field]
        assert restarted.get(journal).json() == []


def test_unexpected_error_does_not_expose_details(tmp_path):
    save_file = tmp_path / "heroes.json"
    save_file.write_text("invalid json", encoding="utf-8")
    with TestClient(create_app(save_file), raise_server_exceptions=False) as client:
        response = client.get(HEROES)
    assert response.status_code == 500
    assert response.json() == {
        "code": "INTERNAL_ERROR",
        "message": "Не удалось выполнить запрос",
        "fields": [],
    }
