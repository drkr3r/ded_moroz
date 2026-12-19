import json
import os
from collections import deque
from pathlib import Path
from time import monotonic

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from sheets import append_row, make_row

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", encoding="utf-8-sig")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
recent = deque()


@app.get("/health")
def health():
    return {"ok": True, "preview": os.getenv("LETTERS_BACKEND", "preview") == "preview"}


@app.post("/api/letters")
async def receive(request: Request):
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(415)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 32768:
            raise HTTPException(413)
        body.extend(chunk)
    try:
        row = make_row(json.loads(body.decode()))
    except (ValueError, RecursionError):
        raise HTTPException(422) from None
    now = monotonic()
    while recent and recent[0] <= now - 60:
        recent.popleft()
    if len(recent) >= 30:
        raise HTTPException(429)
    recent.append(now)
    if health()["preview"]:
        return {"delivered": False, "preview": True}
    if os.getenv("LETTERS_BACKEND") != "sheets":
        raise HTTPException(503)
    try:
        saved = await run_in_threadpool(append_row, row)
    except Exception:
        raise HTTPException(504) from None
    if not saved:
        raise HTTPException(502)
    return {"delivered": True}


app.mount("/", StaticFiles(directory=ROOT / "static", html=True))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)
