from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from db import engine, SessionLocal
from models import Base, Log, User, Transaction
import json
import re

app = FastAPI(title="Restaurant Logs API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure tables exist
Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/logs")
def get_logs(offset: int = 0, limit: int = 1000):
    limit = max(1, min(limit, 5000))
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT ts, level, category, message, session_id, user_id, data FROM logs ORDER BY ts LIMIT :lim OFFSET :off"),
            {"lim": limit, "off": offset},
        ).mappings().all()
    return {"logs": [dict(r) for r in rows], "offset": offset, "limit": limit}


@app.get("/stats")
def stats():
    with engine.connect() as conn:
        total = conn.execute(text("SELECT COUNT(*) FROM logs")).scalar_one()
        errors = conn.execute(text("SELECT COUNT(*) FROM logs WHERE level='ERROR'")) .scalar_one()
        warns = conn.execute(text("SELECT COUNT(*) FROM logs WHERE level='WARN'")) .scalar_one()
    return {"total": total, "errors": errors, "warnings": warns}


@app.post("/ingest/json")
async def ingest_json(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".json"):
        raise HTTPException(status_code=400, detail="Upload a JSON file")
    content = await file.read()
    try:
        data = json.loads(content)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    # Accept {"logs": [multi-line blocks...]}
    logs = data if isinstance(data, list) else data.get("logs") if isinstance(data, dict) else None
    if not isinstance(logs, list):
        raise HTTPException(status_code=400, detail="JSON must be {\"logs\": [...]} or an array")

    sess = SessionLocal()
    try:
        re_su = re.compile(r"Session:\s*([^|]+)\s*\|\s*User:\s*(.+)$")
        to_row = []
        for entry in logs[:200000]:  # soft cap
            parts = str(entry).split("\n")
            if len(parts) < 6:
                continue
            ts, level, category, message = parts[0].strip(), parts[1].strip(), parts[2].strip(), parts[3].strip()
            sess_user, data_line = parts[4].strip(), parts[5].strip()
            m = re_su.search(sess_user)
            if not m:
                continue
            session_id = m.group(1).strip()
            user_id = m.group(2).strip()
            data_str = data_line.replace("Data:", "", 1).strip()
            to_row.append(Log(ts=ts, level=level, category=category, message=message,
                              session_id=session_id, user_id=user_id, data=data_str))
            if len(to_row) >= 5000:
                sess.bulk_save_objects(to_row)
                sess.commit()
                to_row.clear()
        if to_row:
            sess.bulk_save_objects(to_row)
            sess.commit()
        return {"inserted": len(logs)}
    finally:
        sess.close()


