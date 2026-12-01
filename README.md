# 🌳 Tree Structure — оргструктура компании на Django

[![CI](https://github.com/khasanovmma/Tree-Structure/actions/workflows/ci.yml/badge.svg)](https://github.com/khasanovmma/Tree-Structure/actions/workflows/ci.yml)

Веб-страница с деревом подразделений и сотрудниками каждого отдела. Тестовые данные: 5 уровней вложенности, 3 905 подразделений и 50 000 сотрудников.

![Скриншот](screenshot.png)

## Стек

Python 3.12 · Django 5.2 LTS · Django REST Framework · PostgreSQL 16 · django-mptt · Faker · Docker · GitHub Actions

## Что сделано

### Производительность

Замеры локально на PostgreSQL 16 на одних и тех же данных (3 905 подразделений, 50 000 сотрудников):

| | Было | Стало |
|---|---|---|
| Генерация тестовых данных | 82,5 с | 7,6 с |
| SQL-запросов на открытие подразделения | 2 + N, где N — число дочерних отделов | не больше 3 при любом размере |
| Сотрудники в ответе | все сразу | страницами по 50 |

- **Признак «есть дочерние отделы»** считается по полям MPTT (`rght - lft > 1`), а не отдельным запросом `children.exists()` на каждый дочерний отдел.
- **Количество сотрудников** приходит тем же запросом, что и подразделение (`annotate(Count)`).
- **Сотрудники отдаются страницами.** Составной индекс `(organization, full_name)` позволяет брать страницу отсортированного списка без сортировки всей таблицы.
- **Генерация данных:** `bulk_create` по уровням дерева и пачками по 5 000 сотрудников, затем один `rebuild()` дерева MPTT вместо 54 000 отдельных `INSERT`.

### Исправленные ошибки

- На главной не показывался первый корневой отдел (срез `[1:]` в `get_queryset`).
- В интерфейсе не выводились сотрудники отделов без дочерних подразделений: строки таблицы рисовались в цикле по дочерним отделам.
- Данные из API вставлялись в HTML без экранирования (XSS). Теперь текст выводится только через `textContent`.
- Несуществующий отдел отдавал 500 вместо 404.
- Команда генерации данных падала: пакета `django-seed` не было в `requirements`.
- `DEBUG=False` из окружения читался как строка `"False"` и включал режим отладки.

### Качество

- Обновление с Django 3.2 (поддержка закончилась в 2024 году) на Django 5.2 LTS.
- 12 тестов: дерево, пагинация, 404, генерация данных и проверка через `assertNumQueries`, что число запросов не растёт с размером отдела.
- CI в GitHub Actions: black, isort, flake8, проверка миграций, тесты на PostgreSQL и smoke-тест `docker compose`.

## API

`GET /<id>/?page=1` — подразделение, его дочерние отделы и страница сотрудников:

```json
{
  "id": 3,
  "name": "АО «Матвеев Чернова»",
  "children": [{"id": 16, "name": "ЗАО «Лобанов-Кабанова»", "has_children": true}],
  "employees": {
    "count": 9,
    "page": 1,
    "pages": 1,
    "next_page": null,
    "results": [
      {"id": 41402, "full_name": "Гаврилов Андрон Александрович", "position": "Дирижёр", "hire_date": "2025-11-05", "salary": 182876}
    ]
  }
}
```

Списки `children` и `results` здесь сокращены до одного элемента.

## Запуск

### Docker

```bash
docker compose up --build
docker compose exec web python manage.py generate_fake_data --seed 42
```

Откройте http://localhost:8000.

### Локально

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env   # укажите DATABASE_URL
python manage.py migrate
python manage.py generate_fake_data --seed 42
python manage.py runserver
```

Параметры генерации: `--levels 5 --per-level 5 --employees 50000 --seed 42 --clear`.

## Тесты и линтеры

```bash
python manage.py test
black --check . && isort --check-only . && flake8 apps config
```

## Структура

```
apps/tree/
├── models.py        # Organization (MPTT) и Employee, индекс (organization, full_name)
├── services.py      # выборка подразделения: не больше 3 SQL-запросов
├── views.py         # страница дерева и JSON-эндпоинт
├── utils.py         # генератор тестовых данных (bulk_create + rebuild)
└── tests.py
```
