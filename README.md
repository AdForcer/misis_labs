# Лабораторные работы МИСИС

| Работа | Содержание |
| --- | --- |
| [1](laba1-git/) | Практика Git |
| [2](laba2/) | Основы ООП на TypeScript |
| [3](laba3/laba3/) | Консольная RPG и порождающие паттерны на Python |
| [4](laba4/) | Развитие RPG, структурные и поведенческие паттерны |
| [5](laba5/) | Автотесты игры из четвёртой работы |
| [6](laba6/) | REST API игры на FastAPI, Swagger UI и интеграционные тесты |
| [7](laba7/) | Условие работы |

## Быстрый запуск

Для тестов нужен Python 3.12 или новее. Из корня репозитория выполните команды в активном виртуальном окружении.

```sh
python -m pip install -r laba6/requirements-test.txt
python -m pytest
```

Для запуска [API](laba6/README.md) выполните из корня репозитория следующую команду и откройте [Swagger UI](http://localhost:8080/docs).

```sh
python -m uvicorn labs.lab6.app:app --app-dir laba4 --host localhost --port 8080
```

Для запуска консольной игры достаточно стандартной библиотеки Python.

```sh
cd laba4
python -m labs.lab3.main
```

Вместо входа в игру можно запустить демонстрацию всех семи паттернов командой `python -m labs.lab3.demo`.
