from fastapi import FastAPI
import sqlite3, pathlib

app = FastAPI(title="SRTP 学习提醒系统")
DB = pathlib.Path(__file__).with_name("app.db")

@app.get("/health")
def health():
    tables = []
    if DB.exists():
        with sqlite3.connect(DB) as conn:
            tables = [r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return {"status": "ok", "tables": tables}

@app.get("/api/students")
def students():
    if not DB.exists():
        return {"students": []}
    with sqlite3.connect(DB) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT student_no, name, class_name FROM students").fetchall()
    return {"students": [dict(r) for r in rows]}
