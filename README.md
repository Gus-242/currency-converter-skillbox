# Currency Converter — кредитный калькулятор и конвертер валют

## Что за проект?

Учебный проект (Skillbox, «Разработка кода информационных систем», практическая работа 20.1):
консольно-оконное приложение на Python с графическим интерфейсом (tkinter), которое:

- рассчитывает кредит: ежемесячный платёж (аннуитет), сумму всех платежей и начисленные проценты;
- конвертирует рубли в любую доступную валюту по актуальному курсу ЦБ РФ;
- хранит курсы валют локально в базе SQLite и обновляет их по кнопке;
- ведёт лог действий пользователя в специальной панели.

## Технологии

- Python 3.10+
- tkinter / ttk — графический интерфейс
- SQLite (модуль `sqlite3`) — хранение курсов валют
- `requests` — API-запросы к ЦБ РФ (https://www.cbr-xml-daily.ru/daily_json.js)
- `unittest` — тесты (`test_db.py`, `test_api.py`, `test_main.py`)
- GitHub Actions — CI: линтер Black и запуск тестов

## Как запустить проект

1. Клонировать репозиторий:

   ```bash
   git clone https://github.com/<owner>/currency-converter-skillbox.git
   cd currency-converter-skillbox
   ```

2. Установить зависимости:

   ```bash
   pip install requests
   ```

3. Запустить приложение:

   ```bash
   python main.py
   ```

4. Запустить тесты:

   ```bash
   python -m unittest discover -v
   ```

## Структура проекта

| Файл | Назначение |
| --- | --- |
| `db.py` | Работа с SQLite: `init_db`, `save_rate`, `get_saved_rate` |
| `api.py` | API-запрос курсов валют ЦБ РФ (`fetch_rates`) |
| `main.py` | GUI-приложение `CurrencyConverterApp` (tkinter) |
| `test_db.py`, `test_api.py`, `test_main.py` | Тесты (unittest) |
| `.github/workflows/lint.yml` | GitHub Action: запуск линтера Black |
| `.github/workflows/test.yml` | GitHub Action: запуск тестов |
