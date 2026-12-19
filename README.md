# Новогодняя почта Деда Мороза

Семейный сайт на FastAPI. Форма отправляет письма в закрытую Google Таблицу.

## Локальный запуск в PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --port 8001
```

Откройте http://127.0.0.1:8001. Без настроек включён предпросмотр, письма не сохраняются.

## Подключение таблицы

Скопируйте `.env.example` в `.env`, если файла ещё нет. Укажите `LETTERS_BACKEND=sheets`, ID таблицы в `GOOGLE_SHEET_ID`, название вкладки в `GOOGLE_SHEET_TAB` и JSON ключа сервисного аккаунта в кодировке Base64 в `GOOGLE_SERVICE_ACCOUNT_B64`. Включите Google Sheets API и предоставьте сервисному аккаунту права редактора таблицы.

Столбцы A–H по порядку — ID, время, имя, добрые дела, шалости, желание, запасное желание, марка.

Для проверки чтения и запуска выполните `.\.venv\Scripts\python.exe start_letters.py`. Для тестов выполните `.\.venv\Scripts\python.exe -m unittest`.

## Сервер

Установите зависимости из `requirements.txt`. Задайте переменные окружения через настройки сервера. Храните ключ и содержимое писем вне Git. Команда запуска для порта 8000 —

```sh
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Проверка состояния — `GET /health`. Она показывает режим работы без проверки прав на запись.
