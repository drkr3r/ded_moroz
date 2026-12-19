import os

import uvicorn

from main import health
from sheets import sheet_connection, log_rejection


def check_sheet():
    credentials, url = sheet_connection("B:B")
    from google.auth.transport.requests import AuthorizedSession
    with AuthorizedSession(credentials, refresh_timeout=10) as session:
        response = session.get(url, timeout=12, allow_redirects=False)
        if response.status_code != 200:
            log_rejection(response)
            if response.status_code == 403:
                print("Проверь доступ редактора для", credentials.service_account_email)
                print("Таблица:", url.split("/values/")[0].replace(
                    "https://sheets.googleapis.com/v4/spreadsheets/",
                    "https://docs.google.com/spreadsheets/d/",
                ))
            return False
        rows = response.json().get("values", [])
        print("Таблица доступна для чтения.")
        if len(rows) > 1 and rows[-1]:
            print("Время последней записи:", str(rows[-1][0])[:25])
        else:
            print("Под заголовком нет записей с датой.")
        return True


if __name__ == "__main__":
    if health()["preview"] or os.getenv("LETTERS_BACKEND") != "sheets":
        raise SystemExit("Проверь LETTERS_BACKEND в .env")
    try:
        if not check_sheet():
            raise SystemExit(1)
    except Exception as exc:
        raise SystemExit(f"Ошибка подключения к Google: {type(exc).__name__}") from None
    uvicorn.run("main:app", host="127.0.0.1", port=8001)
