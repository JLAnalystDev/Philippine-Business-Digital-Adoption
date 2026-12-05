"""Build the SQLite database from the cleaned CSV, run the SQL files and save each result.

Run from anywhere:  python sql/run_sql.py     (standard library only)
Creates:            data/processed/ict_adoption.db  and  sql/results/<query name>.csv
"""
import csv
import re
import sqlite3
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parent
DATA_DIR = SQL_DIR.parent / "data" / "processed"
OUT_DIR = SQL_DIR / "results"


def load_csv(con):
    types = {r[1]: r[2] for r in con.execute("PRAGMA table_info(ict)")}
    with open(DATA_DIR / "cleaned_dataset.csv", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        missing = set(types) - set(cols)
        if missing:
            raise SystemExit(f"CSV is missing columns: {sorted(missing)}")

        def convert(col, v):
            if v == "":
                return None
            if v in ("True", "False", "TRUE", "FALSE"):
                return int(v.lower() == "true")
            if types[col] == "INTEGER":
                return int(float(v))
            if types[col] == "REAL":
                return float(v)
            return v

        rows = [[convert(c, row[c]) for c in cols] for row in reader]
    con.executemany(f"INSERT INTO ict ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", rows)


def run_queries(con, path):
    for block in re.split(r"^-- name: ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        name, sql = block.split("\n", 1)
        cur = con.execute(sql.strip().rstrip(";"))
        header = [d[0] for d in cur.description]
        rows = cur.fetchall()
        with open(OUT_DIR / f"{name.strip()}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        print(f"\n== {name.strip()} ({len(rows)} rows)")
        print(" | ".join(header))
        for r in rows[:12]:
            print(" | ".join("" if v is None else str(v) for v in r))


def main():
    OUT_DIR.mkdir(exist_ok=True)
    con = sqlite3.connect(DATA_DIR / "ict_adoption.db")
    con.executescript((SQL_DIR / "01_schema.sql").read_text(encoding="utf-8"))
    load_csv(con)
    con.commit()
    for name in ("02_data_quality_checks.sql", "03_analysis_queries.sql"):
        run_queries(con, SQL_DIR / name)
    con.close()


if __name__ == "__main__":
    main()
