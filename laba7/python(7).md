# Лаба 7 — практика на Python

Это практическая часть [седьмой лабораторной работы](../laba7.md). Требования к сдаче и вопросы к защите
находятся в основном тексте лабы.

В [четвертой лабе](../../laba4/practice/python.md) мы с вами договорились, что когда-нибудь будем хранить героев в БД,
а пока обойдемся JSON-файлом. В [пятой](../../laba5/practice/python.md#тесты-файлового-репозитория) успели написать тесты на сохранения,
в [шестой](../../laba6/practice/python.md) научились играть через браузер. И вот это самое "когда-нибудь" наконец наступило.

Давайте научим нашу игру хранить героев и их предметы в реляционной базе данных. Записывать данные в БД
и читать их оттуда будем с помощью SQL. А в самой игре хотим по-прежнему работать с объектами.
Получать у героя оружие, надевать на него броню, складывать предметы в инвентарь и сохранять все это
одним вызовом `save` у репозитория.

Для этого реализуем `HeroRepository` с помощью SQLAlchemy. Разберемся, как связать объекты
в программе со строками в таблицах, какие запросы при этом попадут в БД и когда они выполнятся.
А в конце проверим наш репозиторий с помощью интеграционного теста.

# Практика

## Как выглядит один и тот же герой в Python и в БД

В `GameFacade` мы ищем героя по имени. Вызываем у репозитория `find_by_name` и, если герой нашелся,
получаем готового персонажа. Можем тут же достать его оружие.

А вот из БД по запросу `select` мы получим табличку. Чтобы разобраться, как из нее собрать нашего героя
и как потом записать его обратно в БД, давайте проделаем одни и те же действия сначала на Python, а потом на SQL.

Создадим мага по имени Merlin. Дадим ему посох ученика, льняную робу и 50 монет. Инвентарь пока оставим пустым.
Для наглядности обойдемся без фабрики стартового снаряжения.

```python
staff = Staff("apprentice-staff", "Посох ученика", 20, 14, 0.3)
robe = Armor("linen-robe", "Льняная роба", 15, 0.1)
hero = (Hero.Builder().set_name("Merlin").set_hero_class(HeroClass.MAGE)
        .set_weapon(staff).set_armor(robe).build())
```

Этот пример никуда вставлять не надо. Посмотрите на порядок действий. Когда мы создавали посох и робу,
самого мага еще не было. Готовые предметы передали строителю, а тот уже собрал из них героя.
Уровень, опыт и золото оставили по умолчанию. У нового героя первый уровень, 0 опыта и 50 монет.

Теперь все это можно получить у самого героя.

```python
weapon = hero.weapon
armor = hero.armor
inventory = hero.inventory
gold = hero.gold
```

Супер, это мы с вами уже тысячу раз видели. А теперь давайте поглядим, как те же данные будут выглядеть в БД.

В `heroes` будем хранить самих героев, а в `hero_items` — все их предметы, в том числе и экипированные.
Свяжем таблички через внешний ключ `hero_id` в `hero_items`. Вот как будет выглядеть DDL
для SQLite. Заодно включим проверку внешних ключей.

```sql
pragma foreign_keys = on;

create table heroes (
    id integer primary key,
    name text not null unique,
    class_code text not null,
    hero_level integer not null,
    experience integer not null,
    gold integer not null
);

create table hero_items (
    id integer primary key,
    hero_id integer not null references heroes(id),
    item_code text not null,
    slot text not null
);
```

Пока что напрашивается простая аналогия. Класс задает структуру объекта, а таблица задает структуру строки.
Количество монет получим через `hero.gold`, в таблице `heroes` для него есть колонка `gold`. А вот для оружия,
брони и инвентаря прямой аналогии не получается. В игре мы получили у героя два предмета и коллекцию,
а в БД для них завели отдельную таблицу `hero_items`.

Запишем в обе таблицы данные мага из примера на Python.

Там мы сначала создали предметы, а потом уже самого мага. Если попробуем в том же порядке добавить записи
в таблицы, то на первой же вставке получим ошибку. В `hero_id` мы обязаны указать идентификатор владельца
(`not null`), а сам владелец уже должен быть в `heroes` (`references heroes(id)`). Начнем с создания персонажа.

```sql
insert into heroes (name, class_code, hero_level, experience, gold)
values ('Merlin', 'mage', 1, 0, 50);
```

Идентификатор героя сгенерирует сама БД. Допустим, что нашему магу достался `id = 1`.
Теперь мы можем указать в каждой из двух строк в `hero_items`, кому принадлежит создаваемый предмет.

```sql
insert into hero_items (hero_id, item_code, slot)
values (1, 'apprentice-staff', 'WEAPON'),
       (1, 'linen-robe', 'ARMOR');
```

Обратите внимание, в Python мы передавали строителю героя ссылки на предметы, а здесь каждому предмету
указали идентификатор героя. Связь одна и та же, а описали мы ее по-разному.

Получим мага вместе с его предметами одним запросом.

```sql
select h.id as hero_id, h.name, h.class_code, h.hero_level, h.experience, h.gold,
       i.id as item_id, i.item_code, i.slot
from heroes h
join hero_items i on i.hero_id = h.id
where h.name = 'Merlin'
order by i.id;
```

| hero_id | name   | class_code | hero_level | experience | gold | item_id | item_code        | slot   |
|--------:|--------|------------|-----------:|-----------:|-----:|--------:|------------------|--------|
|       1 | Merlin | mage       |          1 |          0 |   50 |       1 | apprentice-staff | WEAPON |
|       1 | Merlin | mage       |          1 |          0 |   50 |       2 | linen-robe       | ARMOR  |

Мага мы с вами создали одного, а тут получили сразу две строки. Отличаются они только данными о предметах.
Если бы у него в инвентаре лежали еще пять предметов, то имя, уровень и количество золота одного и того же
персонажа мы бы увидели в результате `join` уже семь раз.

Можно поступить и по-другому. Сначала найдем героя, а затем по его ключу отдельно получим оружие и броню.

```sql
select id, name, class_code, hero_level, experience, gold
from heroes
where name = 'Merlin';
```

| id | name   | class_code | hero_level | experience | gold |
|---:|--------|------------|-----------:|-----------:|-----:|
|  1 | Merlin | mage       |          1 |          0 |   50 |

```sql
select id, item_code, slot
from hero_items
where hero_id = 1 and slot = 'WEAPON';
```

| id | item_code        | slot   |
|---:|------------------|--------|
|  1 | apprentice-staff | WEAPON |

```sql
select id, item_code, slot
from hero_items
where hero_id = 1 and slot = 'ARMOR';
```

| id | item_code  | slot  |
|---:|------------|-------|
|  2 | linen-robe | ARMOR |

Во второй и третий запросы мы подставили `id` героя, который получили первым запросом.

Теперь мы получили героя, его оружие и броню по отдельности, как в примере с объектами.
Только в БД за этими же данными сходили три раза вместо одного.

### Чем отличаются объектная и реляционная модели

Данные одного и того же мага мы с вами вытащили из БД уже двумя способами. Осталось собрать из них героя,
чтобы вернуть его из `find_by_name`.

Начнем с **типов данных**. Из колонки `gold` прочитаем число 50 и передадим его в `set_gold`.
А вот класс героя в игре устроен сложнее, чем строка `"mage"`. Передадим строку
в `HeroClass.by_code`. Получим класс мага. Он уже знает, сколько у мага здоровья в начале игры и как работает его барьер.

С предметами еще интереснее. В колонке `item_code` лежит строка `apprentice-staff`. У самого посоха
есть урон и разброс урона, а в таблице их вообще нет. В четвертой лабе мы с вами договорились
сохранять только код прототипа. По нему каталог найдет посох и вернет нам его копию.

```python
catalog = create_default_catalog()
staff = catalog.create_weapon("apprentice-staff")
```

Так мы заодно разобрались с **наследованием**. `Staff` наследуется от `Weapon`, а оружие и броня имеют общий базовый класс `Item`.
В БД мы обошлись одной таблицей `hero_items`. Какой именно предмет создать по коду, знает каталог.

Теперь про **связи**. От героя мы можем перейти к его оружию, а узнать у посоха, кто его владелец, не можем.
В таблицах получилось наоборот. Идентификатор владельца хранится у предмета в `hero_id`.
Причем для оружия, брони и всего инвентаря внешний ключ один и тот же. Куда положить предмет при загрузке,
мы определяем по значению `slot`.

Вернемся к результату `join`. Тут нам нужно разобраться еще и с **идентичностью объектов**.
В Python выражение `first is second` проверяет, один ли это объект. Сравнение через `==` зависит от реализации `__eq__`.
В БД мы отличаем одну запись от другой по первичному ключу. По одинаковому `hero_id` в двух строках
понимаем, что это один персонаж, а по разным `item_id` понимаем, что предмета у него два.
При следующем чтении мы вполне можем собрать новый объект героя с теми же данными.

Отсюда и разница в том, **как мы получаем связанные данные**. У готового персонажа мы просто берем оружие.
В SQL описываем, какие строки хотим выбрать и по какому условию их соединить. В одном случае мы получили
две строки одним запросом, в другом отправили три запроса. Для самой игры результат одинаковый.

Все эти различия в том, как мы представляем данные и работаем с ними в программе и в реляционной БД,
называют **несоответствием объектной и реляционной моделей** (object-relational impedance mismatch).

Соберем эти различия в одну табличку.

| | Объектная модель | Реляционная модель |
|---|---|---|
| Типы данных | Поле может содержать объект со своим поведением | Для каждого столбца указываем тип данных, который поддерживает СУБД |
| Наследование и полиморфизм | С разными объектами можно работать через общий тип | Выбираем, в каких таблицах хранить данные разных типов и как отличать их друг от друга |
| Связи | От одного объекта переходим к другому по ссылке | Связываем строки по значениям ключей |
| Идентичность | Различаем экземпляры в памяти, даже если у них совпадают все значения | Запись определяем по первичному ключу |
| Получение данных | Обращаемся к полям и методам нужных объектов | Описываем запрос, в результате получаем набор строк |

### Что такое ORM

Допустим, мы научились собирать одного героя из результата `join`. Чтобы получить всех героев, в SQL
достаточно убрать `where h.name = 'Merlin'`. А в программе придется разбираться, какие строки относятся
к одному персонажу, создавать предметы и раздавать их владельцам. При сохранении проделаем все в обратном
порядке. Из одного героя получится несколько записей в разных таблицах.

И ведь если мы решим сохранять еще и журнал экспедиций, придется снова читать колонки, разбирать типы
и копировать значения в поля. Давайте опишем соответствие полей и столбцов один раз и поручим эту работу библиотеке.

Такой способ связать объектную и реляционную модели называется **ORM** (Object-Relational Mapping,
объектно-реляционное отображение). Само описание соответствий часто называют **маппингом**.
Ну и библиотеки, которые все это умеют делать, тоже называют ORM.

В нашей лабе такой библиотекой будет **SQLAlchemy**. SQLAlchemy составит SQL по описанию классов, прочитает
строки и свяжет полученные объекты.

В `FileHeroRepository` у нас уже было отдельное представление героя для записи в JSON. С БД поступим похоже.
Объект, которому соответствует строка со своим ключом, будем называть **сущностью**. Два одинаковых посоха
в инвентаре будут двумя сущностями. Код прототипа у них один, а ключи разные.

Можно было бы подогнать под таблицы самого героя. Только для игры удобно иметь отдельно оружие, броню
и инвентарь, а в БД все они попадают в одну таблицу. Да и текущее здоровье мы с вами в JSON никогда
не записывали. Оставим игровые классы в покое. Для хранения опишем свою модель, а превращать ее в героя
и обратно будем в отдельном маппере, как уже делали с данными для API.

## Подключаем базу и ORM

С теорией пока хватит, давайте писать код! Продолжим проект из шестой лабы. Пути к файлам будем указывать
от папки с `requirements.txt`, команды тоже будем выполнять из нее. SQL из примера выше запускать не надо.
При первом запуске сервера создадим таблицы для героев, предметов, достижений и зачарований.

Возьмем SQLite. Устанавливать сервер СУБД, заводить пользователей и раздавать им права нам пока не придется.
Вся БД игры поместится в одном файле `heroes.sqlite`. Добавьте `*.sqlite` и `*.sqlite-*` в `.gitignore`.
Своих героев на GitHub выкладывать не будем :)

В шестой лабе мы описывали запросы и ответы FastAPI с помощью Pydantic. Там нас интересовало,
например, можно ли из присланного JSON получить запрос на покупку. А сейчас нужно описать таблицы,
связать их и выполнять запросы в БД. Для этого возьмем SQLAlchemy. Модели Pydantic останутся у контроллеров.

Добавим в конец `requirements.txt` одну зависимость. Драйвер SQLite уже есть в стандартной библиотеке Python.

```text
fastapi==0.129.2
pydantic==2.14.4
uvicorn==0.55.0
SQLAlchemy==2.0.59
```

Активируем то же виртуальное окружение, что и в шестой лабе, и установим зависимости.

```sh
python -m pip install -r requirements-test.txt
```

В `requirements-test.txt` у нас уже есть строка `-r requirements.txt`. Так мы установили и зависимости
приложения, и все нужное для тестов.

В `labs/lab6` заведем пакет `entity`. Положите в него пустой `__init__.py`. Работать будем
с обычной синхронной сессией SQLAlchemy. Методы фасада и репозитория у нас тоже синхронные.

## Описываем сущности

Вернемся к двум табличкам из начала лабы. У героя есть имя, по которому мы его ищем в игре,
и `id`, по которому на него ссылаются предметы. Попросим БД следить, чтобы имена не повторялись.
Это ограничение пригодится и в том случае, если кто-нибудь решит добавить героя прямо в таблицу,
в обход нашего фасада.

У каждого предмета будет свой `id`. Запишем еще код прототипа, идентификатор владельца и место,
где лежит вещь. Договоримся, что у оружия в руках будет `WEAPON`, у надетой брони `ARMOR`,
а у всего содержимого инвентаря `BACKPACK`. Даже если мы положили туда еще один посох.

`labs/lab6/entity/model.py`

```python
from __future__ import annotations

from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class HeroEntity(Base):
    __tablename__ = "heroes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    class_code: Mapped[str]
    hero_level: Mapped[int]
    experience: Mapped[int]
    gold: Mapped[int]
    items: Mapped[list[HeroItemEntity]] = relationship(
        back_populates="hero", cascade="all, delete-orphan", order_by="HeroItemEntity.id"
    )
    achievements: Mapped[set[AchievementEntity]] = relationship(cascade="all, delete-orphan")


class HeroItemEntity(Base):
    __tablename__ = "hero_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"), index=True)
    hero: Mapped[HeroEntity] = relationship(back_populates="items")
    item_code: Mapped[str]
    slot: Mapped[str]
    enchantments: Mapped[list[EnchantmentEntity]] = relationship(
        cascade="all, delete-orphan", order_by="EnchantmentEntity.enchantment_index"
    )


class AchievementEntity(Base):
    __tablename__ = "hero_achievements"

    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"), primary_key=True)
    code: Mapped[str] = mapped_column(primary_key=True)


class EnchantmentEntity(Base):
    __tablename__ = "item_enchantments"

    item_id: Mapped[int] = mapped_column(ForeignKey("hero_items.id"), primary_key=True)
    enchantment_index: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str]
```

Все четыре класса наследуются от `Base`. В `Base.metadata` SQLAlchemy соберет сведения обо всех
наших таблицах. В `__tablename__` задаем имя таблицы, а в `Mapped` указываем тип значения, с которым
будем работать в Python. По `Mapped[int]` у `gold` SQLAlchemy поймет, что нужна целочисленная колонка
и `NULL` в ней мы не ждем. Дополнительные ограничения вроде `unique` и `primary_key` укажем через `mapped_column`.

У предмета есть сразу два поля с похожими именами. `hero_id` соответствует колонке в таблице.
А через `hero` мы можем обратиться к самому владельцу. Для этого и нужен `relationship`.
Благодаря `from __future__ import annotations` в описании героя можно сослаться на класс предмета,
который мы объявим ниже.

### Как связаны герой и его предметы

Одному герою могут принадлежать сразу несколько предметов. При этом у каждого экземпляра предмета ровно один
владелец. Если смотреть со стороны героя, получится связь **один ко многим**. Если посмотреть на нее
со стороны предмета, получим **многие к одному**. Внешний ключ в обоих случаях один и тот же.

В `ForeignKey("heroes.id")` мы указали, на какую колонку ссылается `hero_id`. В `relationship`
осталось связать два свойства в Python. Для этого в `back_populates` с каждой стороны передали имя
свойства с другой стороны. Теперь после `hero.items.append(staff)` выражение `staff.hero is hero`
даст `True`. А значение `hero_id` SQLAlchemy проставит при записи, когда будет известен ключ героя.

С помощью `index=True` попросили создать индекс по `hero_id`. Именно по этой колонке
мы будем искать все вещи мага.

Из `cascade="all, delete-orphan"` нам сейчас интересны две вещи. При добавлении нового героя в сессию
в нее попадут и его предметы. А если убрать предмет из коллекции загруженного героя, при записи изменений
SQLAlchemy удалит оставшуюся без владельца строку. Просто записать `NULL` в `hero_id` у нас
не получится, ведь у каждого предмета должен быть владелец.

Бывают еще две разновидности связей. Допустим, мы решили вынести данные об уровне и опыте
в отдельную таблицу. У каждого героя ровно одна такая запись, и относится она к одному герою.
Получили бы связь **один к одному**. В таблице прогресса можно сделать `hero_id` одновременно
первичным и внешним ключом. Вторую запись с тем же героем БД уже не примет.

А вот одно и то же достижение могут открыть разные герои, и у каждого героя их может быть несколько.
Если хранить в БД еще и справочник достижений, получится связь **многие ко многим**.
Заведем между двумя таблицами третью и будем хранить в ней пары ключей героя и достижения.

В SQLAlchemy в первом случае с обеих сторон у `relationship` будет одиночный объект, а во втором укажем
промежуточную таблицу в параметре `secondary`.

### Сохраняем достижения и зачарования

Допустим, у Артура два одинаковых меча. На тот, что лежит в инвентаре, мы дважды наложили
огненное зачарование. В `hero_items` найдем оба меча.

| id | hero_id | item_code  | slot     |
|---:|--------:|------------|----------|
| 21 |       7 | iron-sword | WEAPON   |
| 22 |       7 | iron-sword | BACKPACK |

По `item_code` эти мечи не отличишь. Зато у каждого есть свой `id`! Посмотрим на `item_enchantments`.

| item_id | enchantment_index | code  |
|--------:|------------------:|-------|
|      22 |                 0 | fiery |
|      22 |                 1 | fiery |

У обеих строк `item_id = 22`, так что меч в руках останется без зачарований. Зато меч из инвентаря
получит оба бонуса. Если бы мы хранили только разные коды, один из них потеряли бы.

У достижений все наоборот. Одно и то же достижение герой получает только один раз.
Справочник достижений у нас уже есть в игре, в БД запишем только ключ героя и код достижения.

Для `hero_achievements` взяли составной первичный ключ из идентификатора героя и кода достижения.
Для `item_enchantments` в ключ войдут идентификатор предмета и **позиция** зачарования.

В `relationship` порядок чтения задали через `order_by`. А за уникальностью пары ключей в таблице достижений
следит сама БД, даже если в `set` положить два разных объекта с одним кодом.

### Создаем таблицы

Теперь у `Base` есть сведения о четырех таблицах. Создадим `Engine`. Через него SQLAlchemy
будет открывать соединения с БД. Передадим `echo=True`, чтобы видеть SQL и параметры в консоли.

`labs/lab6/entity/database.py`

```python
from sqlalchemy import Engine, create_engine, event

from .model import Base


def open_database(url: str, *, echo: bool = True) -> Engine:
    engine = create_engine(url, echo=echo)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def configure_sqlite(connection, _):
            connection.isolation_level = None
            connection.execute("PRAGMA foreign_keys=ON")

        @event.listens_for(engine, "begin")
        def begin(connection):
            connection.exec_driver_sql("BEGIN")

    Base.metadata.create_all(engine)
    return engine
```

При подключении к SQLite включим проверку внешних ключей. Заодно договоримся с драйвером, что
началом транзакции заведует SQLAlchemy. При событии `begin` явно отправим `BEGIN`. Так в одну
транзакцию попадут и несколько последовательных `select`. Оба обработчика относятся только к SQLite.
В конце вызываем `create_all`. SQLAlchemy проверит, какие таблицы уже есть, и создаст недостающие.

С помощью `create_all` мы подготовили пустую БД. Если добавить поле к уже существующей таблице в модели,
`create_all` сам колонку не добавит.
Для лабы этого хватит. В проектах, где нужно обновлять БД с данными, изменения схемы обычно оформляют
отдельными **миграциями**. Например, с помощью [Alembic](https://alembic.sqlalchemy.org/).
Так мы будем знать, какие изменения уже применили к БД и какие еще предстоит выполнить.

## Преобразуем героя в сущность и обратно

В шестой лабе у нас появился маппер, который по герою собирал ответ для API.
Напишем еще один. В `to_entity` подготовим данные для записи, а в `to_hero` из прочитанных
данных соберем привычного нам `Hero`.

`labs/lab6/entity/mapper.py`

```python
from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.armor import Armor
from labs.lab3.item.enchantment import by_code
from labs.lab3.item.item import Item
from labs.lab3.item.item_catalog import ItemCatalog
from labs.lab3.item.weapon import Weapon
from labs.lab3.progress.achievement import Achievement

from .model import AchievementEntity, EnchantmentEntity, HeroEntity, HeroItemEntity


def to_item_entity(item: Item, slot: str) -> HeroItemEntity:
    return HeroItemEntity(
        item_code=item.code, slot=slot,
        enchantments=[
            EnchantmentEntity(enchantment_index=i, code=e.code)
            for i, e in enumerate(item.enchantments)
        ],
    )


def to_entity(hero: Hero, entity: HeroEntity) -> HeroEntity:
    entity.name = hero.name
    entity.class_code = hero.hero_class.code
    entity.hero_level = hero.level
    entity.experience = hero.experience
    entity.gold = hero.gold
    entity.items = [
        to_item_entity(hero.weapon, "WEAPON"),
        to_item_entity(hero.armor, "ARMOR"),
        *(to_item_entity(item, "BACKPACK") for item in hero.inventory),
    ]
    existing = {a.code: a for a in entity.achievements}
    entity.achievements = {
        existing.get(a.code) or AchievementEntity(code=a.code) for a in hero.achievements
    }
    return entity


def to_hero(entity: HeroEntity, catalog: ItemCatalog) -> Hero:
    builder = (Hero.Builder().set_name(entity.name)
               .set_hero_class(HeroClass.by_code(entity.class_code))
               .set_level(entity.hero_level).set_experience(entity.experience)
               .set_gold(entity.gold)
               .set_achievements([Achievement.by_code(a.code) for a in entity.achievements]))
    inventory: list[Item] = []
    for saved in entity.items:
        item = catalog.create(saved.item_code)
        for enchantment in saved.enchantments:
            item.enchant(by_code(enchantment.code))
        if saved.slot == "WEAPON" and isinstance(item, Weapon):
            builder.set_weapon(item)
        elif saved.slot == "ARMOR" and isinstance(item, Armor):
            builder.set_armor(item)
        elif saved.slot == "BACKPACK":
            inventory.append(item)
        else:
            raise ValueError(f"Предмет {saved.item_code} не подходит для слота {saved.slot}")
    return builder.set_inventory(inventory).build()
```

В `to_entity` передадим пустую сущность, если создаем нового героя, или уже загруженную,
если меняем существующего. Список предметов соберем заново. А достижения разложим в словарь
по коду. Если достижение уже есть, оставим ту же сущность с тем же составным ключом.

При чтении сначала создаем по коду копию предмета из каталога, потом накладываем на нее зачарования.
И только после этого по `slot` решаем, в какой метод строителя передать вещь. Предметы из `BACKPACK`
соберем отдельно и передадим строителю весь инвентарь. Читать вещи будем по возрастанию ключа.
Отдельную позицию в рюкзаке мы не сохраняем.

Если маг купит кольчугу, мапперу не придется высчитывать, сколько у него осталось денег.
Количество монет возьмем у самого героя. Все правила торговли по-прежнему живут у торговца.

## Реализуем репозиторий через SQLAlchemy

Откройте `HeroRepository` из четвертой лабы. В нем три метода. Ищем одного героя по имени
через `find_by_name`, получаем всех через `find_all` и записываем героя через `save`.
Во всех трех методах игра работает с героями. Преобразования между игровой моделью и моделью
хранения спрячем внутри репозитория.

Спрячем за нашим интерфейсом работу с `Session`. Она нужна, пока мы читаем и меняем сущности.
Сам `Engine` оставим общим для всего приложения. В каждой операции откроем свою сессию и закроем
ее по выходе из `with`. Поиск по имени запишем с помощью `select` и `where`.

`labs/lab6/entity/repository.py`

```python
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from labs.lab3.hero.hero import Hero
from labs.lab3.item.item_catalog import ItemCatalog
from .mapper import to_entity, to_hero
from .model import HeroEntity, HeroItemEntity


class SqlAlchemyHeroRepository:
    def __init__(self, engine: Engine, catalog: ItemCatalog):
        self.engine = engine
        self.catalog = catalog

    def find_by_name(self, name: str) -> Hero | None:
        with Session(self.engine) as session:
            entity = session.scalar(select(HeroEntity).where(HeroEntity.name == name))
            return to_hero(entity, self.catalog) if entity else None

    def find_all(self) -> list[Hero]:
        query = select(HeroEntity).order_by(HeroEntity.id)
        with Session(self.engine) as session:
            return [to_hero(entity, self.catalog) for entity in session.scalars(query)]

    def save(self, hero: Hero) -> None:
        with Session(self.engine) as session, session.begin():
            entity = session.scalar(select(HeroEntity).where(HeroEntity.name == hero.name))
            session.add(to_entity(hero, entity or HeroEntity()))
```

В Python наш `HeroRepository` объявлен через `Protocol`. Адаптеру достаточно реализовать методы
с нужными сигнатурами. При поиске `session.scalar` вернет одну сущность или `None`. Для списка
используем `session.scalars` и пройдемся по всему результату. Обратите внимание, что в обоих случаях
маппер мы вызываем **внутри** `with`. Чуть дальше увидим, какие запросы он при этом вызывает.

## Передаем репозиторий в игру

А теперь самое приятное. Торговца, предметы, достижения и логику экспедиций мы вообще не трогаем.
Поменяем то место, в котором раньше сами создавали файловый репозиторий по пути к сохранениям.
Оставим этот способ запуска для консольной игры и тестов из прошлых лаб.

В конструктор `GameFacade` по-прежнему можно передать путь к файлу. А можно передать функцию,
которая получит каталог предметов и вернет репозиторий. Назовем ее тип `RepositoryFactory`.
Тогда при покупке предмета и при загрузке героя из БД мы будем пользоваться одним каталогом.

`labs/lab3/game/game_facade.py`

```python
from collections.abc import Callable
from pathlib import Path

from ..core.game_errors import HeroAlreadyExistsError, HeroNotFoundError
from ..camp.merchant import Merchant
from ..combat.outcome import Outcome
from ..core.unknown_code_error import UnknownCodeError
from ..hero.hero import Hero
from ..hero.hero_class import HeroClass
from ..item.default_catalog import (
    create_default_catalog,
    IRON_SWORD,
    ELVEN_BOW,
    EMBER_STAFF,
    CHAINMAIL,
    PLATE_ARMOR,
)
from ..item.item import Item
from ..item.item_catalog import ItemCatalog
from ..world.forest import Forest
from ..world.haunted_manor import HauntedManor
from ..world.crypt import Crypt
from ..world.dragon_lair import DragonLair
from ..world.location_registry import LocationRegistry
from ..world.expedition_report import ExpeditionReport
from ..tactic.balanced_tactic import BalancedTactic
from ..tactic.aggressive_tactic import AggressiveTactic
from ..tactic.cautious_tactic import CautiousTactic
from ..tactic.tactic import Tactic
from ..event.game_event import GameEvent
from ..event.game_event_type import GameEventType
from ..event.game_event_publisher import GameEventPublisher
from ..progress.achievement_tracker import AchievementTracker
from ..progress.expedition_journal import ExpeditionJournal
from ..storage.hero_repository import HeroRepository
from ..storage.file_hero_repository import FileHeroRepository
from ..storage.caching_hero_repository import CachingHeroRepository


RepositoryFactory = Callable[[ItemCatalog], HeroRepository]


class GameFacade:
    def __init__(self, source: Path | RepositoryFactory) -> None:
        self._catalog = create_default_catalog()
        self._locations = LocationRegistry(
            [
                Forest(self._catalog),
                HauntedManor(self._catalog),
                Crypt(self._catalog),
                DragonLair(self._catalog),
            ]
        )
        self.tactics = (BalancedTactic(), AggressiveTactic(), CautiousTactic())
        self._merchant = Merchant(self._catalog, [IRON_SWORD, ELVEN_BOW, EMBER_STAFF, CHAINMAIL, PLATE_ARMOR])
        self._heroes: HeroRepository = (
            CachingHeroRepository(FileHeroRepository(source, self._catalog))
            if isinstance(source, Path) else source(self._catalog)
        )
        self._events = GameEventPublisher()
        self._journal = ExpeditionJournal()
        achievements = AchievementTracker()
        self._events.subscribe(GameEventType.VICTORY, achievements)
        self._events.subscribe(GameEventType.LEVEL_UP, achievements)
        self._events.subscribe(GameEventType.VICTORY, self._journal)
        self._events.subscribe(GameEventType.DEFEAT, self._journal)

    @property
    def hero_classes(self):
        return tuple(HeroClass)

    def get_starter_kit(self, code: str) -> tuple[Item, Item]:
        kit = HeroClass.by_code(code).starter_kit(self._catalog)
        return kit.create_weapon(), kit.create_armor()

    @property
    def locations(self):
        return self._locations.all

    def get_location(self, code: str):
        return self._locations.get(code)

    def get_tactic(self, code: str) -> Tactic:
        for tactic in self.tactics:
            if tactic.code == code:
                return tactic
        raise UnknownCodeError("Тактика", code)

    @property
    def showcase(self):
        return self._merchant.showcase

    def sell_price(self, item: Item) -> int:
        return self._merchant.sell_price(item)

    @property
    def heroes(self) -> list[Hero]:
        return self._heroes.find_all()

    def get_hero(self, name: str) -> Hero:
        hero = self._heroes.find_by_name(name)
        if hero is None:
            raise HeroNotFoundError(name)
        return hero

    def create_hero(self, name: str, code: str) -> Hero:
        if self._heroes.find_by_name(name) is not None:
            raise HeroAlreadyExistsError(name)
        hero_class = HeroClass.by_code(code)
        hero = (
            Hero.Builder()
            .set_name(name)
            .set_hero_class(hero_class)
            .set_starter_kit(hero_class.starter_kit(self._catalog))
            .build()
        )
        self._heroes.save(hero)
        return hero

    def explore(self, hero_name: str, location_code: str, tactic_code: str) -> ExpeditionReport:
        hero = self.get_hero(hero_name)
        report = self.get_location(location_code).explore(hero, tactic=self.get_tactic(tactic_code))
        result = GameEventType.VICTORY if report.battle.outcome == Outcome.VICTORY else GameEventType.DEFEAT
        self._events.publish(GameEvent(result, hero, report))
        if report.rewards.levels_gained > 0:
            self._events.publish(GameEvent(GameEventType.LEVEL_UP, hero, report))
        self._heroes.save(hero)
        return report

    def equip(self, hero_name: str, index: int) -> Item:
        hero = self.get_hero(hero_name)
        item = hero.inventory[index]
        hero.equip(item)
        self._heroes.save(hero)
        return item

    def buy(self, hero_name: str, code: str) -> Item:
        hero = self.get_hero(hero_name)
        item = self._merchant.buy(hero, code)
        self._heroes.save(hero)
        return item

    def sell(self, hero_name: str, index: int) -> int:
        hero = self.get_hero(hero_name)
        price = self._merchant.sell(hero, hero.inventory[index])
        self._heroes.save(hero)
        return price

    def get_journal(self, name: str):
        return self._journal.get_entries(name)
```

Обратите внимание, что `CachingHeroRepository` у нас остался только у файлового репозитория.
Чтобы найти одного мага в JSON, все равно приходилось читать весь файл. Поэтому при первом
обращении к `find_by_name` наш заместитель вызывал `find_all` и складывал в кеш сразу всех героев.

А теперь у нас есть запрос с условием на имя. Если обернуть новый репозиторий в тот же заместитель,
при поиске одного мага мы заодно загрузим из БД всех остальных героев, все их вещи и зачарования!

Есть и еще одна проблема. В кеше лежит сам изменяемый герой. Если торговец уже списал деньги,
а запись в БД не удалась, откат транзакции не вернет монеты в этот объект. К этой проблеме
мы еще вернемся в дополнительном задании.

### Что поменяется в GameApiService

Вернемся к [идентичности объектов из начала лабы](#чем-отличаются-объектная-и-реляционная-модели).
Перед продажей мы получаем героя, чтобы проверить индекс предмета в инвентаре. Внутри фасада
для самой продажи опять запрашиваем героя по имени. Раньше оба раза мы получали из кеша
ссылку на одного и того же героя. Теперь из БД прочитали строку с тем же ключом, а маппер собрал нам второй экземпляр.
Торговец заберет робу у второго. Если собрать ответ по первому, в нем роба так и останется!

Поэтому в `sell` и `equip` после вызова фасада получим героя заново через `self.hero(name)`. При покупке мы уже так и делали.

`labs/lab6/service.py`

```python

from labs.lab3.game.game_facade import GameFacade
from labs.lab3.hero.hero import Hero
from labs.lab3.item.item import Item

from .inventory_errors import InventoryIndexError
from .mapper import ApiMapper
from .requests import CreateHeroRequest, ExpeditionRequest, InventoryRequest, PurchaseRequest


class GameApiService:
    def __init__(self, game: GameFacade):
        self.game = game
        self.mapper = ApiMapper(game)

    def heroes(self):
        return [self.mapper.to_hero_response(hero) for hero in self.game.heroes]

    def hero(self, name: str):
        return self.mapper.to_hero_response(self.game.get_hero(name))

    def create_hero(self, request: CreateHeroRequest):
        hero = self.game.create_hero(request.name, request.hero_class_code)
        return self.mapper.to_hero_response(hero)

    def hero_classes(self):
        return [self.mapper.to_hero_class_response(c) for c in self.game.hero_classes]

    def locations(self):
        return [self.mapper.to_location_response(loc) for loc in self.game.locations]

    def tactics(self):
        return [self.mapper.to_tactic_response(tactic) for tactic in self.game.tactics]

    def shop(self):
        return [self.mapper.to_item_response(item) for item in self.game.showcase]

    def buy(self, name: str, request: PurchaseRequest):
        item = self.game.buy(name, request.item_code)
        return self.mapper.to_trade_response(item, -item.price, self.hero(name))

    def sell(self, name: str, request: InventoryRequest):
        hero = self.game.get_hero(name)
        item = self._check_inventory(hero, request)
        price = self.game.sell(name, request.inventory_index)
        return self.mapper.to_trade_response(item, price, self.hero(name))

    def equip(self, name: str, request: InventoryRequest):
        hero = self.game.get_hero(name)
        self._check_inventory(hero, request)
        item = self.game.equip(name, request.inventory_index)
        return self.mapper.to_equipment_response(item, self.hero(name))

    def explore(self, name: str, request: ExpeditionRequest):
        report = self.game.explore(name, request.location_code, request.tactic_code)
        return self.mapper.to_expedition_result_response(report, self.hero(name))

    def journal(self, name: str):
        self.game.get_hero(name)
        return [self.mapper.to_expedition_response(report) for report in self.game.get_journal(name)]

    def _check_inventory(self, hero: Hero, request: InventoryRequest) -> Item:
        if not 0 <= request.inventory_index < len(hero.inventory):
            raise InventoryIndexError()
        return hero.inventory[request.inventory_index]
```

### Выбираем репозиторий в настройках

Подключимся к БД при старте FastAPI. В `lifespan` код до `yield` выполняется при запуске,
после него при остановке. Создадим `Engine` один раз и в `finally` освободим его соединения.
В `lambda` нам уже доступен `engine`, а каталог передаст сам фасад. Если в `create_app` явно передали
путь к файлу, как в тестах шестой лабы, используем его.

`labs/lab6/app.py`

```python
import os
from asyncio import Lock
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from labs.lab3.game.game_facade import GameFacade
from .api_error import ApiError
from .controllers import catalog, gameplay, heroes
from .entity.database import open_database
from .entity.repository import SqlAlchemyHeroRepository
from .handlers import register_handlers
from .service import GameApiService


def create_app(save_file: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        storage = "file" if save_file is not None else os.getenv("GAME_STORAGE", "orm")
        if storage == "file":
            game = GameFacade(save_file or Path(os.getenv("GAME_SAVE_FILE", "saves/api-heroes.json")))
            app.state.game = GameApiService(game)
            yield
        elif storage == "orm":
            # Для PostgreSQL установите psycopg и передайте postgresql+psycopg://... в GAME_DATABASE_URL.
            engine = open_database(os.getenv("GAME_DATABASE_URL", "sqlite:///heroes.sqlite"))
            try:
                game = GameFacade(lambda catalog: SqlAlchemyHeroRepository(engine, catalog))
                app.state.game = GameApiService(game)
                yield
            finally:
                engine.dispose()
        else:
            raise ValueError(storage)

    app = FastAPI(
        lifespan=lifespan,
        title="API игры", version="1.0", openapi_url="/openapi", docs_url="/docs",
        swagger_ui_parameters={"tryItOutEnabled": True},
        responses={
            "4XX": {"model": ApiError, "description": "Ошибка запроса"},
            500: {"model": ApiError, "description": "Внутренняя ошибка сервера"},
        },
    )
    app.state.game_lock = Lock()
    app.include_router(catalog.router)
    app.include_router(heroes.router)
    app.include_router(gameplay.router)
    register_handlers(app)
    return app


app = create_app()
```

Путь к БД можно поменять через `GAME_DATABASE_URL`. Для SQLite, например, `sqlite:///another.sqlite`. Для
возврата к JSON задайте переменную окружения `GAME_STORAGE=file` перед запуском.
Два хранилища у нас независимые. Герои из старого JSON сами в новую БД не переедут.

## Запускаем сервер и проверяем руками

Давайте повторим [поход в магазин из шестой лабы](../../laba6/practice/python.md#магазин-экипировка-и-продажа).
Запустите сервер из виртуального окружения проекта.

```sh
python -m uvicorn labs.lab6.app:app --host localhost --port 8080
```

Откройте [Swagger UI](http://localhost:8080/docs). Как и в прошлый раз, назовем мага Merlin.
Для подсчета запросов начнем с пустой БД. Если вы уже успели поиграть, укажите в настройках другое
имя файла БД и перезапустите сервер. Так у вас останутся и старые сохранения, и отдельная БД для примера.

1. В `POST /api/v1/heroes` передайте `{"name":"Merlin","heroClassCode":"mage"}`.
   У мага 50 монет, в руках посох ученика, надета льняная роба.
2. В `POST /api/v1/heroes/Merlin/purchases` передайте `{"itemCode":"chainmail"}`.
   В поле `hero` увидим мага с 10 монетами и кольчугой в инвентаре.
3. В `POST /api/v1/heroes/Merlin/equipment-changes` передайте `{"inventoryIndex":0}`.
   Теперь на герое кольчуга, а в инвентаре под индексом 0 лежит льняная роба.
4. Продайте робу через `POST /api/v1/heroes/Merlin/sales` с тем же телом запроса `{"inventoryIndex":0}`.
   За нее нам дадут 7 монет.

Сохраните лог, нам еще пригодятся запросы, которые выполнялись при покупке кольчуги.
Остановите сервер сочетанием Ctrl+C и запустите его из той же папки. Выполните `GET /api/v1/heroes/Merlin`.
У мага должно быть 17 монет, на нем кольчуга, инвентарь пуст. Получается, игра пережила перезапуск.

## Смотрим, какие запросы уходят в БД

Теперь разберемся, что происходило в БД, пока мы ходили в магазин. Начнем с последнего запроса,
которым мы получили мага после перезапуска, а потом посмотрим, как сохранилась покупка кольчуги.

### Как загружается герой

При выполнении `GET /api/v1/heroes/Merlin` фасад вызвал `find_by_name("Merlin")`. Найдите в консоли
запросы, которые появились после этого вызова. Для удобства чтения сократим псевдонимы таблиц
и списки колонок. Имя героя передаем параметром, его значение подставит драйвер.

```python
entity = session.scalar(select(HeroEntity).where(HeroEntity.name == name))
```

Вызов `select` создает объект запроса, `where` добавляет к нему условие. Оператор `==`
у свойства класса `HeroEntity.name` здесь перегружен. Мы получили выражение для SQL.
Когда передадим запрос в `session.scalar`, в БД уйдет первый `select`.

```sql
select * from heroes where name = ?;
select * from hero_achievements where hero_id = ?;
select * from hero_items where hero_id = ? order by id;
select * from item_enchantments where item_id = ? order by enchantment_index;
select * from item_enchantments where item_id = ? order by enchantment_index;
```

А откуда еще четыре? В `to_hero` мы передали строителю достижения. При первом обращении
к `entity.achievements` SQLAlchemy сходила за ними в БД. Дальше в цикле обратились
к `entity.items` и получили оба предмета. Наконец, для посоха и для кольчуги по очереди
попросили `saved.enchantments`. Посмотрите на параметры последних двух запросов. Там разные ключи вещей.

У второго запроса за зачарованиями вы увидите пометку `[cached since ...]`. А мы разве подключали кеш?
SQLAlchemy повторно использовала уже составленный SQL. Значение параметра поменялось, и за зачарованиями
кольчуги мы все равно сходили в БД. В подсчете это два запроса.

Это **ленивая загрузка**. Пока не понадобилось содержимое связи, мы за ним в БД не ходили.
При повторном обходе той же загруженной коллекции в этой транзакции запроса уже не будет. А если закрыть сессию
и только после этого попробовать впервые прочитать `entity.items`, получим `DetachedInstanceError`.
Теперь понятно, зачем мы позвали маппер внутри `with`.

### Зачем нам транзакция при сохранении героя

Вернемся к покупке кольчуги за 40 монет. В фасаде мы сначала попросили торговца выдать предмет и списать
деньги, а затем передали героя репозиторию.

К моменту вызова `save` у мага осталось 10 монет, в инвентаре лежит кольчуга, а надета все еще роба.
Чтобы сохранить это одним вызовом `save`, нам как минимум нужно поменять количество золота в `heroes`
и добавить запись о кольчуге в `hero_items`.

Допустим, мы записали новое количество золота, а при добавлении кольчуги получили ошибку. Если каждое
изменение сохранять независимо, после загрузки у мага окажется 10 монет и пустой инвентарь. Можно, конечно,
поменять запросы местами. Тогда при ошибке на втором запросе у нас появится возможность бесплатно получать
кольчуги :)

Давайте объединим все изменения в одну **транзакцию**. При ее успешном завершении зафиксируем изменения
в БД (`COMMIT`). Если в процессе сохранения что-то пойдет не так, откатим все изменения этой транзакции
(`ROLLBACK`). В итоге в базе у мага либо 50 монет и пустой инвентарь, либо 10 монет и кольчуга в инвентаре.
Это свойство транзакции называется **атомарностью**.

У нас границы транзакции записи задает `with session.begin()`. Если блок завершился успешно,
SQLAlchemy отправит в БД накопившиеся изменения и выполнит `COMMIT`. При исключении транзакция
откатится, а исключение дойдет до вызывающего кода.

Обратите внимание на соседние строки `BEGIN (implicit)` и `BEGIN`. Первую напечатала SQLAlchemy,
когда начала работу с транзакцией. Вторая появилась из-за нашего обработчика, который отправил в SQLite
команду `BEGIN`. Транзакция у нас одна. В логе после обычного чтения тоже можно увидеть
`ROLLBACK`. При первом запросе сессия открыла транзакцию, а при закрытии завершила ее без записи.
Нашего мага из БД это не удалит :)

Граница транзакции у нас проходит по методу репозитория. Например, чтение мага фасадом перед
разговором с торговцем произошло раньше и в транзакцию записи не попало.

### Как SQLAlchemy замечает изменения

В первый раз `session.scalar` вернул `None`. Получили новый `HeroEntity()`, заполнили
и передали в `session.add`. Теперь сессия знает, что этот объект нужно вставить в БД.
А вот при покупке кольчуги из запроса мы уже получили мага с ключом 1 и 50 монетами.
Маппер записал 10 в поле `gold` **этого же объекта**. Как сессия его узнает?

Проверим на небольшом примере. Подставьте ключ своего мага. Если выполняете код в методе
репозитория, передайте в `Session` наш `self.engine`.

```python
with Session(engine) as session:
    first = session.get(HeroEntity, 1)
    assert first is not None
    second = session.get(HeroEntity, 1)
    print(first is second)  # True
```

Если такой маг есть, в БД сходили один раз. В сессии есть **карта идентичности** (identity map).
По классу сущности и первичному ключу сессия нашла уже загруженный объект. Если выполнить два обычных
`select` по имени, запросов будет два, а экземпляр мага в этой сессии все равно один.

При присваивании `entity.gold = 10` SQLAlchemy отмечает объект как измененный. Перед записью
проверит, действительно ли значение изменилось. Называется такая проверка **dirty checking**.
Уже загруженному объекту повторный `add` для этого не нужен.

### Когда запросы попадают в БД

Синхронизация состояния сессии с БД называется **flush**. Она произойдет перед `COMMIT`,
может произойти перед следующим ORM-запросом, а еще мы можем сами вызвать `session.flush()`.
Посмотрите на лог покупки. В `to_entity` мы поменяли `gold`, а затем заменили `entity.items`.
Чтобы разобраться, какие предметы теперь нужно удалить, SQLAlchemy прочитала старую коллекцию.
Перед этим `select` сессия успела отправить `update`. Это и есть пример автоматического `flush`.
Оставим в логе только команды записи и для наглядности подставим значения параметров.

```sql
update heroes set gold = 10 where id = 1;
insert into hero_items (hero_id, item_code, slot) values (1, 'apprentice-staff', 'WEAPON');
insert into hero_items (hero_id, item_code, slot) values (1, 'linen-robe', 'ARMOR');
insert into hero_items (hero_id, item_code, slot) values (1, 'chainmail', 'BACKPACK');
delete from hero_items where id = ?;
```

Купили только кольчугу, а вставляем три вещи! В `to_entity` мы собрали новый список.
У каждой вещи новая сущность без ключа. А старые посох и робу SQLAlchemy удалит благодаря
`delete-orphan`. Для двух удалений в логе можно увидеть одну команду с двумя наборами параметров.
До `COMMIT` все эти изменения еще можно откатить.

### Состояния сущности

| Состояние | Как в него попадает объект |
|---|---|
| Transient | Только что создали `HeroEntity()` |
| Pending | Передали новый объект в `session.add`, вставка еще впереди |
| Persistent | Выполнили вставку при `flush` или загрузили объект из БД |
| Deleted | Вызвали `session.delete` и при `flush` выполнили удаление, транзакция еще открыта |
| Detached | Например, закрыли сессию, а ранее загруженный объект у нас остался |

Во всех этих примерах речь шла о сущности `HeroEntity`. У игрового героя `Hero` никаких
таких состояний нет. Если торговец поменяет ему количество золота, SQLAlchemy об этом не узнает.
Поэтому в фасаде нам по-прежнему нужен вызов `save`. И если транзакция откатится уже после
выполнения `update`, в БД снова будет 50 монет, а у героя в игре останется 10.

### Пишем свой запрос

До сих пор мы с вами получали из БД героя целиком. Допустим теперь, что нам нужны только имена
владельцев посоха ученика. Можно вызвать `find_all` и пройтись по всем вещам каждого героя.
Правда, тогда мы заодно создадим в памяти кучу предметов, которые тут же выкинем.
Давайте лучше вернемся к `join` из введения.

```sql
select distinct h.name
from heroes h join hero_items i on i.hero_id = h.id
where i.item_code = ?
order by h.name;
```

Если у мага один посох в руках и еще один в инвентаре, в результате соединения будут две строки.
С помощью `distinct` оставим его имя один раз. Вот как можно выполнить такую выборку.
Для примера передадим код `apprentice-staff`. Добавлять метод в игровой репозиторий не нужно.

```python
query = (select(HeroEntity.name)
         .join(HeroEntity.items)
         .where(HeroItemEntity.item_code == "apprentice-staff")
         .distinct()
         .order_by(HeroEntity.name))
with Session(engine) as session:
    names = session.scalars(query).all()
```

Здесь `engine` тот же, что и в конструкторе репозитория. В `join` передали свойство `items`. Условие соединения SQLAlchemy составит по описанию связи.
В `select` указали одно поле, поэтому теперь `scalars` вернет нам строки с именами. Объектов
`HeroEntity` в сессии из этого запроса не появится.

### Загружаем список героев

С загрузкой одного героя разобрались. Посмотрим теперь, сколько раз придется сходить в БД
при одном вызове `find_all`.

Создадим еще двух героев. По очереди отправьте в `POST /api/v1/heroes` следующие данные.

```json
{"name":"Артур","heroClassCode":"warrior"}
```

```json
{"name":"Лина","heroClassCode":"ranger"}
```

Выполним `GET /api/v1/heroes`. В ответе у нас три героя, у каждого по два предмета. У мага после похода
в магазин остались посох и кольчуга, а у Артура и Лины пока стартовые наборы.

Дальше считаем только запросы на чтение, которые выполнились за **один** `GET /api/v1/heroes`.
Запросы при запуске сервера и создании героев в этот подсчет не входят.

### Откуда берется проблема N+1

В `find_all` мы составили запрос за героями. А вот их снаряжение впервые понадобилось нам внутри цикла.

```python
return [to_hero(entity, self.catalog) for entity in session.scalars(query)]
```

Найдите в логе запросы после нашего `GET`.

Для начала оставим только обращения к двум таблицам, `heroes` и `hero_items`. Упростим SQL,
для наглядности подставим значения параметров. В вашей БД ключи могут отличаться.

```sql
select * from heroes order by id;

select * from hero_items where hero_id = 1;
select * from hero_items where hero_id = 2;
select * from hero_items where hero_id = 3;
```

Получилось **четыре запроса**. Одним запросом мы получили трех персонажей. В первой итерации цикла
загрузили оба предмета мага. О вещах Артура по-прежнему ничего не знаем, ведь в условии указали
только мага. Во второй итерации сходили за вещами Артура, в третьей за вещами Лины.

Получили один запрос за всеми героями и еще N запросов за их предметами, где N — количество героев.
Это и есть **проблема N+1**. Для ста персонажей только на этом этапе выполнили бы уже 101 запрос.

Вернемся к мапперу. В `to_hero` мы обходим `entity.achievements` один раз для каждого героя, а `saved.enchantments`
уже по одному разу для каждой вещи. В логе сразу за текстом SQLAlchemy выводит параметры запроса.
Вот какие запросы мы пропустили у одного только мага.

```sql
select * from hero_achievements where hero_id = 1;

-- Посох
select * from item_enchantments where item_id = ?;
-- Кольчуга
select * from item_enchantments where item_id = ?;
```

Достижения принадлежат герою. Три героя дают **еще три запроса**. А вот зачарования принадлежат
отдельным предметам. У посоха и кольчуги разные ключи, в два последних запроса подставим разные
значения. У каждого из трех героев по две вещи, получаем **еще шесть запросов**.
Ни достижений, ни зачарований у них пока нет. Но чтобы выяснить, что коллекции пустые,
нам все равно пришлось за ними сходить :)

| Таблица             | Как часто обращаемся                | Количество запросов |
|---------------------|-------------------------------------|--------------------:|
| `heroes`            | Один раз за всем списком героев     |                   1 |
| `hero_items`        | По одному разу для каждого героя    |                   3 |
| `hero_achievements` | По одному разу для каждого героя    |                   3 |
| `item_enchantments` | По одному разу для каждого предмета |                   6 |
| **Итого**           |                                     |              **13** |

Повторите `GET /api/v1/heroes`. В логе снова 13 запросов. На этот раз мы открыли новую сессию,
она ничего не знает о трех героях, которых загружали в прошлый раз.

### Загружаем предметы вместе с героями

Для списка мы заранее знаем, что маппер обойдет все коллекции. Давайте выберем для этой операции
**жадную загрузку**. Укажем нужные связи в `options` у запроса. Для начала возьмем только предметы.
Добавьте `joinedload` к импорту из `sqlalchemy.orm` и замените метод `find_all` в репозитории.

```python
    def find_all(self) -> list[Hero]:
        query = select(HeroEntity).order_by(HeroEntity.id).options(joinedload(HeroEntity.items))
        with Session(self.engine) as session:
            return [to_hero(entity, self.catalog) for entity in session.scalars(query).unique()]
```

```sql
select h.*, i.* from heroes h
left join hero_items i on h.id = i.hero_id
order by h.id, i.id;
```

При `joinedload` SQLAlchemy добавит в запрос `left join` по условию из нашей модели. Опять получили
по две строки на героя, как во введении. По ключу сессия поймет, что это один объект. А `unique()`
нужен, чтобы в результате обхода мы получили его один раз. Для `joinedload` коллекции SQLAlchemy
просит нас указать это явно.

Перезапустите сервер и повторите `GET /api/v1/heroes`. В логе теперь **10 запросов**.
Из четырех запросов за героями и вещами сделали один. Осталось еще девять. Если присоединить и достижения, то для героя
с двумя предметами и тремя достижениями получим уже шесть строк. Попробуем другой способ.

### Загружаем достижения и зачарования

С помощью [`selectinload`](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)
попросим SQLAlchemy собрать ключи уже полученных объектов и подставить их в условие `in`.
Обратите внимание, откуда начинаем путь к зачарованиям. Вначале от героя переходим к его предметам
через `joinedload`, а затем от предметов к зачарованиям через `selectinload`.

Кстати, а при поиске одного мага мы от этой проблемы избавились? В начале разбора лога у нас
было два запроса за зачарованиями. Если положить в инвентарь еще десять предметов, запросов станет
уже двенадцать! И при замене старых вещей в `save` сессия тоже читает их зачарования.

Вынесем общий запрос в `HERO_WITH_EQUIPMENT`. В `find_all` добавим к нему сортировку, а в
`find_by_name` и `save` условие на имя. Метод `one_or_none()` после `unique()` вернет нам
одного героя или `None`. Вот репозиторий целиком.

`labs/lab6/entity/repository.py`

```python
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, joinedload, selectinload

from labs.lab3.hero.hero import Hero
from labs.lab3.item.item_catalog import ItemCatalog
from .mapper import to_entity, to_hero
from .model import HeroEntity, HeroItemEntity


HERO_WITH_EQUIPMENT = select(HeroEntity).options(
    joinedload(HeroEntity.items).selectinload(HeroItemEntity.enchantments),
    selectinload(HeroEntity.achievements),
)


class SqlAlchemyHeroRepository:
    def __init__(self, engine: Engine, catalog: ItemCatalog):
        self.engine = engine
        self.catalog = catalog

    def find_by_name(self, name: str) -> Hero | None:
        query = HERO_WITH_EQUIPMENT.where(HeroEntity.name == name)
        with Session(self.engine) as session:
            entity = session.scalars(query).unique().one_or_none()
            return to_hero(entity, self.catalog) if entity else None

    def find_all(self) -> list[Hero]:
        query = HERO_WITH_EQUIPMENT.order_by(HeroEntity.id)
        with Session(self.engine) as session:
            return [to_hero(entity, self.catalog) for entity in session.scalars(query).unique()]

    def save(self, hero: Hero) -> None:
        query = HERO_WITH_EQUIPMENT.where(HeroEntity.name == hero.name)
        with Session(self.engine) as session, session.begin():
            entity = session.scalars(query).unique().one_or_none()
            session.add(to_entity(hero, entity or HeroEntity()))
```

Перезапустите сервер и повторите `GET /api/v1/heroes`. К запросу с `left join` добавились еще два.

```sql
select * from item_enchantments where item_id in (?, ?, ?, ?, ?, ?) order by enchantment_index;
select * from hero_achievements where hero_id in (?, ?, ?);
```

За зачарованиями сходили один раз для всех шести предметов, за достижениями один раз для трех героев.
По внешним ключам SQLAlchemy разложит результат по коллекциям. Когда в `to_hero` мы дойдем до посоха,
его зачарования уже будут в памяти. Для нашей выборки получилось **три запроса вместо тринадцати**.
У очень больших списков ключи для `in` могут разбиваться на несколько порций.

Повторите теперь `GET /api/v1/heroes/Merlin`. В первом запросе добавилось условие на имя,
во втором осталось два ключа предметов, в третьем один ключ героя. Получили **три запроса вместо пяти**.
В `save` к моменту вызова маппера старые коллекции тоже уже загружены. Теперь для их замены не нужен
дополнительный `select`, а значит, и замеченный нами перед ним `flush` произойдет позже, при выходе
из `session.begin()`.

На этом с экспериментами закончили, сервер можно остановить.

## Проверяем репозиторий на SQLite

В пятой лабе мы проверяли, что после записи в JSON можем загрузить героя со всем снаряжением.
Давайте теперь сделаем то же самое для БД. Мок репозитория нам здесь не поможет. Мы как раз
хотим проверить, что правильно описали таблицы и связи, записали данные и сумели прочитать их обратно.
Такой тест называется **интеграционным**.

Создадим для теста отдельную БД в памяти. Пусть у мага будет 17 монет. Если при загрузке мы забыли
передать количество золота строителю, получим стандартные 50 и тест упадет. А по кодам оружия и брони
проверим, что из таблицы предметов мы достали обе вещи и положили их куда надо.

`tests/test_orm_repository.py`

```python
from labs.lab3.hero.hero import Hero
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.item.default_catalog import create_default_catalog
from labs.lab6.entity.database import open_database
from labs.lab6.entity.repository import SqlAlchemyHeroRepository


def test_saves_hero_with_equipment():
    engine = open_database("sqlite://", echo=False)
    try:
        catalog = create_default_catalog()
        repository = SqlAlchemyHeroRepository(engine, catalog)
        mage = HeroClass.MAGE
        hero = (Hero.Builder().set_name("Лина").set_hero_class(mage)
                .set_starter_kit(mage.starter_kit(catalog)).set_gold(17).build())
        repository.save(hero)
        loaded = repository.find_by_name("Лина")

        assert loaded is not None
        assert loaded.gold == 17
        assert loaded.weapon.code == "apprentice-staff"
        assert loaded.armor.code == "linen-robe"
        assert len(repository.find_all()) == 1
    finally:
        engine.dispose()
```

Адрес `sqlite://` без имени файла откроет БД в памяти. В этом тесте все вызовы идут в одном потоке,
и сессии пользуются одним соединением. Вызов `save` уже закрыл свою сессию, когда мы открыли новую
в `find_by_name`. Тот же объект из карты идентичности вернуть не получится. В `finally` освободим
соединения, даже если проверка упала.

Запустим все тесты, в том числе из прошлых лабораторных.

```sh
python -m pytest
```

А если сама игра работает с PostgreSQL? В таком случае полезно прогнать интеграционные тесты
на той же СУБД. Например, синтаксис SQL и ограничения на типы данных могут отличаться.
Для тестов можно поднять отдельный PostgreSQL в Docker, передать настройки подключения тестовому
приложению и после проверки удалить контейнер. С помощью [Testcontainers](https://testcontainers.com/)
запуск контейнера и его остановку можно поручить самому тесту. Для проверки на SQLite Docker нам не понадобится.

## Дополнительное задание — кеш после ошибки сохранения

В режиме `GAME_STORAGE=file` мы по-прежнему пользуемся `CachingHeroRepository`. Если торговец уже
выдал магу кольчугу, а записать JSON не удалось, при следующем чтении мы получим из кеша мага
с кольчугой и 10 монетами. Хотя в файле у него все еще 50 монет и пустой инвентарь.

Исправьте `CachingHeroRepository` так, чтобы ошибка сохранения дошла до вызывающего кода, а при следующем
чтении через `find_by_name` или `find_all` мы получили последнее успешно сохраненное состояние героя.
В нашем примере без перезапуска приложения мы должны увидеть у мага 50 монет и пустой инвентарь.

Для проверки можно дополнить [тесты кеширующего заместителя из пятой лабы](../../laba5/practice/python.md#тесты-кеширующего-заместителя).
Пусть мок хранилища при вызове `save` выбросит исключение. При повторном чтении из самого хранилища
верните новый экземпляр героя с исходными данными. Если оба раза вернуть один и тот же объект, торговец
успеет поменять данные и в вашем моке :)

## Дополнительное задание — журнал экспедиций

В [конце шестой лабы](../../laba6/practice/python.md#что-происходит-после-перезапуска) мы перезапустили сервер
и снова запросили журнал экспедиций. Самого героя мы нашли, а вот журнал у него оказался пустым.

Попробуйте теперь сохранять в БД еще и журнал. Опишите связь между героем и записями о его экспедициях.
Сохраните данные, которые API возвращает в отчете, и при загрузке восстановите порядок записей.

## Что получилось

Ну, теперь наша игра превратилась в полноценный REST сервер, с хранением данных в реляционной БД. Считайте почти продакшн-реди система.
Поздравляю!

Главное не забудьте запушить код в ваш репозиторий.
