# scd2.py — changes faylını dim_reader-a SCD 2 kimi tətbiq et
import csv
from datetime import date, timedelta
from sqlalchemy import create_engine, text

SID = 2026201240
engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/w3")

with open(f"kitabxana_changes_{SID}.csv", encoding="utf-8") as f:
    changes = sorted(csv.DictReader(f), key=lambda r: (r["changed_at"], int(r["person_id"])))

def to_key(ts):  # YYYYMMDDHHMMSS formalı unikal surroqat açar
    return int(ts.replace("-", "") + f"{int(r['person_id']):06d}")

with engine.begin() as conn:
    next_key = conn.execute(text("SELECT COALESCE(MAX(reader_key),0)+800 FROM dim_reader")).scalar()
    for r in changes:
        chg = date.fromisoformat(r["changed_at"])
        prev_day = chg - timedelta(days=1)
        # 1) köhnə cari versiyanı bağla
        conn.execute(text("""UPDATE dim_reader
            SET valid_to = :vt, is_current = false
            WHERE reader_id = :rid AND is_current"""),
            {"vt": prev_day, "rid": int(r["person_id"])})
        # 2) yeni versiya aç
        next_key += 1
        conn.execute(text("""INSERT INTO dim_reader
            (reader_key, reader_id, name, branch_id, plan, valid_from, valid_to, is_current)
            SELECT :nk, reader_id, name,
                   (SELECT branch_id FROM dim_branch WHERE branch_name = :nb),
                   :np, :vf, '9999-12-31', true
            FROM dim_reader WHERE reader_id = :rid AND valid_to = :vt_day
              AND is_current = false"""),
            {"nk": next_key, "nb": r["new_branch"], "np": r["new_plan"],
             "vf": chg, "rid": int(r["person_id"]), "vt_day": prev_day})
