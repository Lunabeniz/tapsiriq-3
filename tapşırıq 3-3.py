# load.py — ID 2026201240 (kitabxana domeni)
import csv
from datetime import date
from sqlalchemy import create_engine, text

SID = 2026201240
DOM = "kitabxana"          # sid % 4 == 0
engine = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/w3")

def read_csv(name):
    with open(f"{DOM}_{name}_{SID}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))

with engine.begin() as conn:
    # --- dim_date: bütün aralıq bir INSERT...SELECT ilə (2026-01-01 .. 2026-11-30) ---
    conn.execute(text("""
        INSERT INTO dim_date (date_key, full_date, year, month, month_name,
                              day_of_month, weekday_name, is_weekend)
        SELECT TO_CHAR(g.d, 'YYYYMMDD')::int, g.d::date,
               EXTRACT(YEAR  FROM g.d)::int, EXTRACT(MONTH FROM g.d)::int,
               TRIM(TO_CHAR(g.d, 'Month')),   EXTRACT(DAY   FROM g.d)::int,
               TRIM(TO_CHAR(g.d, 'Day')),     EXTRACT(ISODOW FROM g.d) IN (6,7)
        FROM generate_series('2026-01-01'::date, '2026-11-30'::date,
                             interval '1 day') AS g(d)
    """))

    # --- dim_branch: üç fayldan bütün filiallar ---
    branches = sorted({r["branch"] for r in read_csv("people")}
                      | {r["branch"] for r in read_csv("events")}
                      | {r["new_branch"] for r in read_csv("changes")})
    conn.execute(text("INSERT INTO dim_branch (branch_id, branch_name) VALUES (:b, :n)"),
                 [{"b": i, "n": b} for i, b in enumerate(branches, 1)])
    bid = {b: i for i, b in enumerate(branches, 1)}

    # --- dim_book ---
    conn.execute(text("""INSERT INTO dim_book (book_key, book_id, title, category, price)
                          VALUES (:k, :i, :t, :c, :p)"""),
                 [{"k": int(r["item_id"]), "i": int(r["item_id"]),
                   "t": r["title"], "c": r["category"], "p": float(r["price"])}
                  for r in read_csv("items")])

    # --- dim_reader: ilkin versiya (SCD 2-nin 1-ci versiyası) ---
    conn.execute(text("""INSERT INTO dim_reader
        (reader_key, reader_id, name, branch_id, plan, valid_from, valid_to, is_current)
        VALUES (:k, :i, :n, :b, :p, '1900-01-01', '9999-12-31', true)"""),
                 [{"k": int(r["person_id"]), "i": int(r["person_id"]), "n": r["name"],
                   "b": bid[r["branch"]], "p": r["plan"]} for r in read_csv("people")])

    # --- fact_borrow: gəlir = quantity × price ---
    price = {int(r["item_id"]): float(r["price"]) for r in read_csv("items")}
    conn.execute(text("""INSERT INTO fact_borrow
        (event_id, reader_key, book_key, branch_id, date_key, quantity, amount)
        VALUES (:e, :r, :bk, :br, :d, :q, :a)"""),
                 [{"e": int(r["event_id"]), "r": int(r["person_id"]),
                   "bk": int(r["item_id"]), "br": bid[r["branch"]],
                   "d": int(r["event_date"].replace("-", "")),
                   "q": int(r["quantity"]),
                   "a": round(int(r["quantity"]) * price[int(r["item_id"])], 2)}
                  for r in read_csv("events")])
