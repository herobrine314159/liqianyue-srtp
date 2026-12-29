import sqlite3, pathlib
db = pathlib.Path(__file__).with_name("app.db")
schema = pathlib.Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
with sqlite3.connect(db) as conn:
    conn.executescript(schema)
print("数据库已初始化:", db)
