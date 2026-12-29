import sqlite3
import time
from contextlib import closing
from datetime import UTC, datetime
from typing import Any

import httpx

DB_PATH = "monitor.db"


def check_website(url: str) -> dict[str, Any]:
    start = time.perf_counter()
    status = {
        "url": url,
        "is_up": False,
        "status_code": None,
        "latency_ms": 0,
        "error": None,
    }
    try:
        # Follow redirects: users reach the final page, so that's what we should measure
        response = httpx.get(url, timeout=5, follow_redirects=True)
        status["is_up"] = response.status_code < 400
        status["status_code"] = response.status_code
    except Exception as exc:  # noqa: BLE001 - one bad URL must not stop the whole run
        status["error"] = f"{type(exc).__name__}: {exc}"
    end = time.perf_counter()
    status["latency_ms"] = (end - start) * 1000
    return status


def create_table() -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS checks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT,
                is_up INTEGER,
                status_code INTEGER,
                latency_ms REAL,
                error TEXT,
                checked_at TEXT)""")
        conn.commit()


def save_result(res: dict[str, Any]) -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute(
            """
                INSERT INTO checks (url,is_up,status_code,latency_ms,error,checked_at) 
                VALUES (?,?,?,?,?,?)""",
            (
                res["url"],
                res["is_up"],
                res["status_code"],
                res["latency_ms"],
                res["error"],
                datetime.now(UTC).isoformat(),
            ),
        )
        conn.commit()


URLS = ["https://github.com/", "https://chatgpt.com/", "https://abc.invalid"]


def run_checks(urls: list[str]) -> None:
    for url in urls:
        save_result(check_website(url))


def main() -> None:
    create_table()
    run_checks(URLS)


if __name__ == "__main__":
    main()
