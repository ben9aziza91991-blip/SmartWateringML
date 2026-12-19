from contextlib import contextmanager
import os
from pathlib import Path
from typing import Iterator

import pymysql
from pymysql.cursors import DictCursor

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None


def _load_env_file() -> None:
    if load_dotenv is None:
        return

    here = Path(__file__).resolve().parent  # .../miniproject/app
    root = here.parent  # .../miniproject
    for candidate in (root / ".env", here / ".env"):
        if candidate.is_file():
            load_dotenv(dotenv_path=candidate, override=False)
            break


_load_env_file()


def _get_env(primary: str, fallback: str) -> str | None:
    for key in (primary, fallback):
        val = os.getenv(key)
        if val is not None and val.strip() != "":
            return val.strip()
    return None


def _require_env(primary: str, fallback: str) -> str:
    val = _get_env(primary, fallback)
    if not val:
        raise RuntimeError(f"Missing required environment variable: {primary} or {fallback}")
    return val


def _parse_port(raw_port: str) -> int:
    try:
        port = int(raw_port)
    except ValueError as exc:
        raise RuntimeError(f"Invalid database port value: {raw_port!r}") from exc
    if not (1 <= port <= 65535):
        raise RuntimeError(f"Database port out of range: {port}")
    return port


def connect(autocommit: bool = False) -> pymysql.Connection:
    _load_env_file()

    host = _require_env("TIDB_HOST", "HOST")
    port = _parse_port(_require_env("TIDB_PORT", "PORT"))
    user = _require_env("TIDB_USER", "USER")
    password = _require_env("TIDB_PASSWORD", "PASSWORD")
    database = _require_env("TIDB_DB_NAME", "DB_NAME")

    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=autocommit,
        connect_timeout=10,
        read_timeout=30,
        write_timeout=30,
        ssl_verify_cert=False,
        ssl_verify_identity=False,
    )


@contextmanager
def database_connection(autocommit: bool = False) -> Iterator[pymysql.Connection]:
    connection = connect(autocommit=autocommit)
    try:
        yield connection
        if not autocommit:
            connection.commit()
    except Exception:
        if not autocommit:
            try:
                connection.rollback()
            except pymysql.MySQLError:
                pass
        raise
    finally:
        try:
            connection.close()
        except pymysql.MySQLError:
            pass