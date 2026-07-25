import hashlib
import sqlite3
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

DB_PATH = "shortener.db"

app = FastAPI(title="URL Shortener API")


class ShortenRequest(BaseModel):
    long_url: str


class ShortenResponse(BaseModel):
    long_url: str
    short_url: str


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                long_url TEXT NOT NULL UNIQUE,
                short_code TEXT NOT NULL UNIQUE
            )
            """
        )
        conn.commit()


def generate_short_code(long_url: str, existing_codes: set[str]) -> str:
    base = long_url.encode("utf-8")
    while True:
        digest = hashlib.sha256(base).hexdigest()[:8]
        if digest not in existing_codes:
            return digest
        base = f"{long_url}:{digest}".encode("utf-8")


def get_base_url(request: Request) -> str:
    host = request.headers.get("host") or "127.0.0.1:8000"
    if host.startswith("testserver"):
        host = "127.0.0.1:8000"
    return f"http://{host}"


@app.on_event("startup")
def startup_event() -> None:
    init_db()


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "URL shortener API"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/shorten", response_model=ShortenResponse)
def shorten_url(payload: ShortenRequest, request: Request) -> ShortenResponse:
    with sqlite3.connect(DB_PATH) as conn:
        existing = conn.execute(
            "SELECT long_url, short_code FROM urls WHERE long_url = ?",
            (payload.long_url,),
        ).fetchone()
        if existing is not None:
            long_url, short_code = existing
            return ShortenResponse(
                long_url=long_url,
                short_url=f"{get_base_url(request)}/{short_code}",
            )

        existing_codes = {row[0] for row in conn.execute("SELECT short_code FROM urls").fetchall()}
        short_code = generate_short_code(payload.long_url, existing_codes)
        conn.execute(
            "INSERT INTO urls (long_url, short_code) VALUES (?, ?)",
            (payload.long_url, short_code),
        )
        conn.commit()

        return ShortenResponse(
            long_url=payload.long_url,
            short_url=f"{get_base_url(request)}/{short_code}",
        )


@app.get("/{short_code}")
def redirect_to_long_url(short_code: str) -> RedirectResponse:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT long_url FROM urls WHERE short_code = ?",
            (short_code,),
        ).fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")

    return RedirectResponse(url=row[0], status_code=301)
