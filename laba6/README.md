# Лабораторная № 6. REST API консольной RPG

[Условие](laba6.md) · [Код API](../laba4/labs/lab6/) · [Тесты](tests/test_game_api.py) · [Ответы к защите](Подготовка_к_защите.md)

Сервер и консоль используют общий [GameFacade](../laba4/labs/lab3/game/game_facade.py). Пакет `labs.lab6` расположен рядом с `labs.lab3` в папке `laba4`. У каждого интерфейса свой файл сохранений.

## Запуск в PowerShell

Откройте терминал в корне репозитория. Подойдёт Python 3.12 или новее. Для первого запуска с Python 3.14 выполните

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r laba6/requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -v
```

Для старта сервера достаточно одной команды из корня репозитория.

```powershell
.\.venv\Scripts\python.exe -m uvicorn labs.lab6.app:app --app-dir laba4 --host localhost --port 8080
```

Откройте [Swagger UI](http://localhost:8080/docs). По адресу [/openapi](http://localhost:8080/openapi) доступна схема JSON. Стандартная страница FastAPI загружает скрипты Swagger UI с CDN, поэтому браузеру нужен доступ к интернету. Остановить сервер можно сочетанием `Ctrl+C`.

## Сценарий показа на защите

В Swagger UI раскройте операцию, заполните поля и нажмите **Execute**. Во всех адресах ниже опущен общий префикс `/api/v1`. В поле `heroName` вводите `Merlin`. Если это имя уже занято, выберите новое и используйте его до конца показа.

| Запрос | Тело запроса | Что проверить |
| --- | --- | --- |
| `GET /hero-classes` | — | Классы, характеристики и стартовое снаряжение |
| `POST /heroes` | `{"name":"Merlin","heroClassCode":"mage"}` | Статус 201, заголовок Location, 50 золота. Повторная отправка даёт 409 HERO_NAME_TAKEN |
| `GET /heroes` | — | Созданный маг есть в списке |
| `GET /heroes/{heroName}` | — | У мага 85 здоровья, пустой инвентарь и список достижений |
| `GET /shop/items` | — | Меч стоит 80, кольчуга 40 |
| `POST /heroes/{heroName}/purchases` | `{"itemCode":"iron-sword"}` | 409 INSUFFICIENT_GOLD, баланс не изменился |
| `POST /heroes/{heroName}/purchases` | `{"itemCode":"chainmail"}` | Списано 40, осталось 10 |
| `POST /heroes/{heroName}/equipment-changes` | `{"inventoryIndex":0}` | Маг надел кольчугу, в инвентаре лежит роба |
| `POST /heroes/{heroName}/sales` | `{"inventoryIndex":0}` | Получено 7, баланс 17. Повторная продажа даёт 400 INVALID_INVENTORY_INDEX |
| `GET /locations` | — | В списке есть лес с кодом `forest` |
| `GET /tactics` | — | Есть тактика `cautious` |
| `POST /heroes/{heroName}/expeditions` | `{"locationCode":"forest","tacticCode":"cautious"}` | В ответе есть ход боя, награды и обновлённый герой |
| `GET /heroes/{heroName}/expeditions` | — | Журнал содержит тот же отчёт |

Перезапустите сервер из той же папки. Герои загрузятся из `saves/api-heroes.json`, журнал снова будет пустым. Для этой версии с общим кешем, журналом в памяти и JSON-файлом используйте один процесс Uvicorn.

## Проверки

Из корня репозитория запустите только HTTP-тесты командой `.\.venv\Scripts\python.exe -m pytest -v laba6/tests`. Тесты используют отдельные временные каталоги и не требуют запущенного сервера.

Чтобы показать консольную версию, перейдите в `laba4` и выполните `py -3.14 -m labs.lab3.main`. Она хранит данные в `laba4/saves/heroes.json`.
