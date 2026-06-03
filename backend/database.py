import psycopg2
import psycopg2.extras
import json
import os
from dotenv import load_dotenv
from config_data import PROCEDURE_COSTS, CITY_MULTIPLIERS, TIER_MULTIPLIERS, COMORBIDITY_ADJUSTMENTS

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/healthcare")

def get_connection():
    conn = psycopg2.connect(DATABASE_URL)
    return conn

def _dict_row(cursor, row):
    """Convert a row to a dictionary using cursor description."""
    if row is None:
        return None
    columns = [col.name for col in cursor.description]
    return dict(zip(columns, row))

def _fetchall_dict(cursor):
    """Fetch all rows as list of dicts."""
    columns = [col.name for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def _fetchone_dict(cursor):
    """Fetch one row as dict."""
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [col.name for col in cursor.description]
    return dict(zip(columns, row))

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    # Only drop config/reference tables that get re-seeded from config_data.py
    # Hospital and doctor tables are PRESERVED — they contain scraped data
    cur.execute("DROP TABLE IF EXISTS procedures CASCADE")
    cur.execute("DROP TABLE IF EXISTS city_multipliers CASCADE")
    cur.execute("DROP TABLE IF EXISTS comorbidities CASCADE")
    conn.commit()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS hospitals (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            city TEXT NOT NULL,
            city_tier INTEGER,
            tier TEXT,
            lat DOUBLE PRECISION,
            lng DOUBLE PRECISION,
            rating DOUBLE PRECISION,
            review_count INTEGER,
            nabh INTEGER,
            beds INTEGER,
            specialties TEXT,
            procedure_volume INTEGER DEFAULT 0,
            sentiment_score DOUBLE PRECISION DEFAULT 0.0,
            review_highlights TEXT DEFAULT '[]',
            address TEXT DEFAULT '',
            phone TEXT DEFAULT ''
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id INTEGER PRIMARY KEY,
            hospital_id INTEGER REFERENCES hospitals(id),
            name TEXT,
            specialty TEXT,
            sub_specialty TEXT,
            degree TEXT,
            experience_years INTEGER,
            rating DOUBLE PRECISION,
            consultation_fee INTEGER,
            procedures TEXT,
            clinic_name TEXT DEFAULT '',
            city TEXT DEFAULT ''
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS procedures (
            id SERIAL PRIMARY KEY,
            name TEXT UNIQUE,
            cghs_floor INTEGER,
            private_mid INTEGER,
            private_premium INTEGER,
            components TEXT,
            avg_stay_days INTEGER,
            icd10 TEXT,
            snomed TEXT,
            specialty TEXT,
            description TEXT DEFAULT ''
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS city_multipliers (
            city TEXT PRIMARY KEY,
            multiplier DOUBLE PRECISION
        );
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS comorbidities (
            name TEXT PRIMARY KEY,
            cost_factor DOUBLE PRECISION,
            stay_days_add INTEGER,
            icu_risk TEXT,
            note TEXT
        );
    """)

    conn.commit()

    # NOTE: Hospitals and doctors are NOT seeded here.
    # They come exclusively from scrapers (Google Places, OSM, Practo) via data_loader.py.
    # Only reference/config data is seeded below.

    # Seed procedures
    cur.execute("DELETE FROM procedures")
    for name, p in PROCEDURE_COSTS.items():
        cur.execute("""
            INSERT INTO procedures (name, cghs_floor, private_mid, private_premium, components, avg_stay_days, icd10, snomed, specialty, description)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (name) DO NOTHING
        """, (name, p["cghs_floor"], p["private_mid"], p["private_premium"],
              json.dumps(p["components"]), p["avg_stay_days"], p["icd10"],
              p.get("snomed", ""), p["specialty"], p.get("description", "")))

    # Seed city multipliers
    cur.execute("DELETE FROM city_multipliers")
    for city, mult in CITY_MULTIPLIERS.items():
        cur.execute("INSERT INTO city_multipliers VALUES (%s,%s) ON CONFLICT (city) DO NOTHING", (city, mult))

    # Seed comorbidities
    cur.execute("DELETE FROM comorbidities")
    for name, c in COMORBIDITY_ADJUSTMENTS.items():
        cur.execute("""
            INSERT INTO comorbidities VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT (name) DO NOTHING
        """, (name, c["cost_factor"], c["stay_days_add"], c["icu_risk"], c["note"]))

    conn.commit()
    cur.close()
    conn.close()
    print("Database initialized successfully (PostgreSQL).")

def get_hospitals_by_city(city: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM hospitals WHERE LOWER(city) = LOWER(%s)", (city,))
    rows = _fetchall_dict(cur)
    cur.close()
    conn.close()
    return rows

def get_doctors_by_hospital(hospital_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM doctors WHERE hospital_id = %s", (hospital_id,))
    rows = _fetchall_dict(cur)
    cur.close()
    conn.close()
    result = []
    for d in rows:
        d["procedures"] = json.loads(d["procedures"])
        result.append(d)
    return result

def get_procedure(name: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM procedures WHERE LOWER(name) = LOWER(%s)", (name,))
    d = _fetchone_dict(cur)
    cur.close()
    conn.close()
    if d:
        d["components"] = json.loads(d["components"])
        return d
    return None

def get_all_procedures():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name, specialty, icd10 FROM procedures")
    rows = _fetchall_dict(cur)
    cur.close()
    conn.close()
    return rows

def get_city_multiplier(city: str) -> float:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT multiplier FROM city_multipliers WHERE LOWER(city) = LOWER(%s)", (city,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row[0] if row else 1.0

def get_comorbidity(name: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM comorbidities WHERE LOWER(name) = LOWER(%s)", (name,))
    d = _fetchone_dict(cur)
    cur.close()
    conn.close()
    return d

def get_all_cities():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT city FROM hospitals")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [r[0] for r in rows]

if __name__ == "__main__":
    init_db()
