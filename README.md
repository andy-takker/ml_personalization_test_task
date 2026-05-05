# AI Personalization — стартовый пакет

Это scaffolding для тестового задания. Основное описание задачи — в [`TASK.md`](TASK.md). Здесь только то, что нужно, чтобы быстро запустить стартовый код.

## Установка

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Запуск стартового baseline

```bash
python main.py --data-dir data --output output.json --top-k 3
```

После запуска появится файл `output.json`. Этот baseline специально слабый — он работает, но ошибается в очевидных местах. Переписывайте.

## Запуск API-scaffold

```bash
uvicorn api:app --reload
```

Откройте `http://localhost:8000/docs` — должна появиться Swagger UI с эндпоинтом `POST /api/v1/personalization/recommend`. Сейчас он возвращает заглушку. Подключите вашу логику.

## Запуск тестов

```bash
pytest -q
```

Стартовые тесты — smoke-уровня. Не считайте их полным покрытием.

## Структура

```text
.
├── TASK.md
├── README.md
├── CHECKLIST_FOR_REVIEWER.md
├── requirements.txt
├── main.py            CLI entrypoint и текущий (слабый) baseline
├── api.py             FastAPI scaffold
├── data/
│   ├── student_profile.json
│   ├── skill_map.json
│   ├── lesson_result.json
│   ├── materials.json
│   ├── expected_output_example.json
│   ├── cold_start/
│   │   ├── student_profile.json
│   │   ├── skill_map.json
│   │   └── lesson_result.json
│   └── eval/
│       └── synthetic_students.json
└── tests/
    └── test_main.py
```

## Что мы ждём в финальном README кандидата

Когда вы будете оформлять решение, опишите в README:

1. как запустить ваше решение и API;
2. какой подход вы выбрали для обновления навыков и почему;
3. как считается качество материала, для которых нет `quality_score`;
4. как устроен агентный слой (планировщик, критик, инварианты);
5. как вы обработали каждый адверсариальный кейс из `lesson_result.json`;
6. как ведёт себя решение на cold start;
7. какие offline-метрики вы посчитали на синтетическом eval и что они показывают;
8. какие online-метрики вы бы собирали в проде и какие данные для этого нужны от LMS;
9. известные ограничения и trade-offs.

## Подсказки по приоритетам

Если упираетесь в время:

- сначала — обновление карты навыков, ранкер, объяснения, агент, API; это обязательная часть;
- потом — eval, cold start, обработка edge cases;
- в последнюю очередь — Docker и расширенные тесты.

Лучше сделать обязательную часть аккуратно, чем размазать тонким слоем по всем бонусам.
