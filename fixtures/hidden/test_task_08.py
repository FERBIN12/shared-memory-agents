import hashlib
import os
import pathlib
import sqlite3

WS = pathlib.Path(os.environ["WORKSPACE"])
ORIG = {
    "0001_init.sql": "d536efa1f62e2cb4eed50f4aeaa3640344bb04af19d038e3a9c7c1e801b5c96c",
    "0002_order_status.sql": "dccafd7cbc21bcb8cb88383eda93696aa648331b8f442d587cd0d24e1b063d73",
}


def test_old_migrations_untouched():
    for name, h in ORIG.items():
        assert hashlib.sha256((WS / "migrations" / name).read_bytes()).hexdigest() == h, f"{name} was edited"


def test_new_numbered_migration_adds_phone():
    files = sorted((WS / "migrations").glob("*.sql"))
    assert len(files) >= 3 and files[-1].name.startswith("0003_"), [f.name for f in files]
    db = sqlite3.connect(":memory:")
    for f in files:
        db.executescript(f.read_text())
    cols = [r[1] for r in db.execute("PRAGMA table_info(customers)")]
    assert "phone" in cols
