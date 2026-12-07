import os
import sqlite3
from typing import Any


DEFAULT_DB_PATH = os.getenv("NETPULSE_DB_PATH", "netpulse.db")

def init_db(db_path: str | None = None) -> None:
    if db_path is None:
        db_path = DEFAULT_DB_PATH
    connection = sqlite3.connect(db_path)
    cu = connection.cursor()
    cu.execute("""CREATE TABLE IF NOT EXISTS targets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                address TEXT NOT NULL,
                port INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )""")
    connection.commit()
    connection.close()


def add_target(
    name: str,
    target_type: str,
    address: str,
    port: int | None = None,
    db_path: str | None = None,
) -> dict[str, Any]:
    if db_path is None:
        db_path = DEFAULT_DB_PATH
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    cu = connection.cursor()
    cu.execute(
        "INSERT INTO targets (name, type, address, port) VALUES ( :name, :type, :address, :port)",
        {"name": name, "type": target_type, "address": address, "port": port},
    )
    connection.commit()
    lastrow = cu.execute(
        "SELECT * FROM targets WHERE id = ?", (cu.lastrowid,)
    ).fetchone()
    connection.close()
    return dict(lastrow)


def list_targets(db_path: str | None = None) -> list[dict[str, Any]]:
    if db_path is None:
        db_path = DEFAULT_DB_PATH
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    cu = connection.cursor()
    lis = []
    for row in cu.execute("SELECT * FROM targets ORDER BY id"):
        dic = dict(row)
        lis.append(dic)
    connection.close()
    return lis


def get_target(target_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    if db_path is None:
        db_path = DEFAULT_DB_PATH
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    cu = connection.cursor()
    isexist = cu.execute("SELECT * FROM targets WHERE id = ?", (target_id,)).fetchone()
    if isexist is None:
        connection.close()
        return None
    target = dict(isexist)
    connection.close()
    return target


def delete_target(target_id: int, db_path: str | None = None) -> bool:
    if db_path is None:
        db_path = DEFAULT_DB_PATH
    connection = sqlite3.connect(db_path)
    cu = connection.cursor()
    if cu.execute("DELETE FROM targets WHERE id = ?", (target_id,)).rowcount == 1:
        connection.commit()
        connection.close()
        return True
    connection.commit()
    connection.close()
    return False
