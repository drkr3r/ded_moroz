import base64
import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from uuid import UUID

LIMITS = {"name": 80, "good": 1000, "mischief": 1000, "wish": 1500, "backup": 700}


def make_row(data):
    if not isinstance(data, dict) or data.get("website"):
        raise ValueError
    letter_id = data.get("id")
    if not isinstance(letter_id, str) or str(UUID(letter_id)) != letter_id:
        raise ValueError
    now = datetime.now(timezone(timedelta(hours=3))).isoformat(timespec="seconds")
    row = [letter_id, now]
    for key, limit in LIMITS.items():
        value = data.get(key, "")
        if not isinstance(value, str):
            raise ValueError
        value = value.strip()
        if len(value) > limit or (key in ("name", "wish") and not value):
            raise ValueError
        value.encode("utf-8")
        row.append(value)
    stamp = data.get("stamp", "")
    if stamp not in ("", "Мандарин", "Снежинка", "Варежка"):
        raise ValueError
    return row + [stamp]


def log_rejection(response):
    reason = "UNKNOWN"
    try:
        error = response.json()["error"]
        for detail in error.get("details", []) + error.get("errors", []):
            candidate = detail.get("reason", "")
            if re.fullmatch(r"[A-Za-z_]{1,64}", candidate):
                reason = candidate
                break
        message = error.get("message", "")
        if message.startswith("Unable to parse range"):
            reason = "INVALID_RANGE"
        elif reason == "UNKNOWN":
            if "caller does not have permission" in message.lower():
                reason = "CALLER_PERMISSION_DENIED"
            elif "has not been used" in message or "is disabled" in message:
                reason = "SERVICE_DISABLED"
            elif error.get("status") == "PERMISSION_DENIED":
                reason = "PERMISSION_DENIED"
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    logging.getLogger(__name__).warning(
        "Google Sheets HTTP %s reason=%s", response.status_code, reason
    )


def sheet_connection(columns):
    from google.oauth2.service_account import Credentials

    sheet = os.environ["GOOGLE_SHEET_ID"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", sheet):
        raise ValueError
    tab = os.getenv("GOOGLE_SHEET_TAB", "Письма").replace("'", "''")
    target = quote(f"'{tab}'!{columns}", safe="")
    info = json.loads(base64.b64decode(os.environ["GOOGLE_SERVICE_ACCOUNT_B64"]))
    credentials = Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    return credentials, f"https://sheets.googleapis.com/v4/spreadsheets/{sheet}/values/{target}"


def append_row(row):
    from google.auth.transport.requests import AuthorizedSession

    credentials, url = sheet_connection("A:H")
    with AuthorizedSession(credentials, max_refresh_attempts=0, refresh_timeout=10) as session:
        response = session.post(
            f"{url}:append",
            params={"valueInputOption": "RAW", "insertDataOption": "INSERT_ROWS"},
            json={"values": [row]}, timeout=12, allow_redirects=False,
        )
        if 400 <= response.status_code < 500:
            log_rejection(response)
            return False
        if response.status_code != 200 or response.json()["updates"]["updatedRows"] != 1:
            raise RuntimeError
        return True
