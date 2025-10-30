import sys, time, os, re, json
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from models import Base, User, Log, Transaction

def make_phone(i:int)->str:
    start = 6 + (i % 4)
    rest = f"{int(time.time()*1000 + i):09d}"[-9:]
    return f"+91{start}{rest}"

def main(json_path:str, db_path:str="restaurant_logs.sqlite"):
    if not os.path.exists(json_path):
        print("File not found:", json_path)
        return 1
    if os.path.exists(db_path):
        os.remove(db_path)
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    s = Session()

    # users
    now_ms = int(time.time()*1000)
    users = []
    for i in range(100):
        uid = f"user_{now_ms}_{i:04d}"
        users.append(User(user_id=uid, phone=make_phone(i), created_at=now_ms-(i*1234567)))
    s.bulk_save_objects(users)
    s.commit()

    re_su = re.compile(r"Session:\s*([^|]+)\s*\|\s*User:\s*(.+)$")
    def block_to_fields(block: str):
        p = block.split("\n")
        if len(p) < 6:
            return None
        ts, level, category, message = p[0].strip(), p[1].strip(), p[2].strip(), p[3].strip()
        m = re_su.search(p[4].strip())
        if not m:
            return None
        session_id, user_id = m.group(1).strip(), m.group(2).strip()
        data_str = p[5].strip().replace("Data:", "", 1).strip()
        return ts, level, category, message, session_id, user_id, data_str

    with open(json_path, "rb") as fh:
        data = json.load(fh)
        logs = data if isinstance(data, list) else data.get("logs", [])
        batch = []
        for i, block in enumerate(logs):
            f = block_to_fields(str(block))
            if not f:
                continue
            ts, level, category, message, session_id, user_id, data_str = f
            batch.append(Log(ts=ts, level=level, category=category, message=message,
                             session_id=session_id, user_id=user_id, data=data_str))
            if len(batch) >= 5000:
                s.bulk_save_objects(batch)
                s.commit()
                batch.clear()
        if batch:
            s.bulk_save_objects(batch)
            s.commit()
    s.close()
    engine.dispose()
    print("Seeded DB:", db_path)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "restaurant_logs_2025-10-29.json"))



