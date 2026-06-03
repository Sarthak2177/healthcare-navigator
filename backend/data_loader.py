"""
Data Loader — Unified Pipeline
────────────────────────────────
Reads all collected data files from backend/data/ and merges them
into the PostgreSQL database.

Usage:
    python data_loader.py                  # Load everything available
    python data_loader.py --only cghs      # Load only CGHS rates
    python data_loader.py --only doctors   # Load only doctor profiles
    python data_loader.py --dry-run        # Preview what would be loaded

Data files (all loaded into DB by this pipeline):
    data/cghs_rates.xlsx       → updates procedure base costs
    data/nhp_hospitals.csv     → adds new hospitals from NHP registry
    data/nabh_list.csv         → marks NABH-accredited hospitals
    data/practo_doctors.json   → adds scraped doctor profiles
    data/places_enriched.json  → updates ratings/lat-lng from Google Places
    data/procedure_costs.json  → updates private market price ranges
"""

import json
import csv
import os
import sys
import re
import argparse
from pathlib import Path
from typing import Optional

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    print("Missing psycopg2. Install with: pip install psycopg2-binary")
    sys.exit(1)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── Paths ─────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/healthcare")

# ── Database Helpers ──────────────────────────────────────

def get_connection():
    return psycopg2.connect(DATABASE_URL)


def count_table(cur, table: str) -> int:
    cur.execute(f"SELECT COUNT(*) FROM {table}")
    return cur.fetchone()[0]


# ── 1. CGHS Rates Loader ─────────────────────────────────

def load_cghs_rates(cur, dry_run: bool = False):
    """
    Load procedure rates from official CGHS Excel file.
    Handles the real cghs.gov.in format:
      Row 0: Title row (e.g. "Cghs Rate List1500.00")
      Row 1: Headers: SNo., Procedure Name, Speciality Classification, Tier, Facility, Ward, Cghs Code No., Rate (₹)
      Row 2+: Data rows
    Also supports generic format where headers are in row 0.
    """
    # Try multiple possible filenames
    xlsx_path = None
    for candidate in sorted(DATA_DIR.glob("*cghs*.*"), key=lambda p: p.stat().st_size, reverse=True):
        if candidate.suffix in (".xlsx", ".xls"):
            xlsx_path = candidate
            break
    
    if not xlsx_path:
        print("  ⊘ No CGHS rate file found (expected *cghs*.xlsx in data/) — skipping")
        return 0
    
    print(f"  Found CGHS file: {xlsx_path.name}")
    
    try:
        import openpyxl
    except ImportError:
        print("  ✗ openpyxl not installed. Run: pip install openpyxl")
        return 0
    
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    ws = wb.active
    
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        print("  ⊘ CGHS file is empty")
        return 0
    
    # ── Detect header row ──
    # The real CGHS file has a title in row 0, actual headers in row 1
    # We detect headers by looking for "Procedure Name" or "Rate" in the row
    header_row_idx = 0
    for idx, row in enumerate(rows[:5]):  # check first 5 rows
        row_strs = [str(c).lower().strip() if c else "" for c in row]
        if any("procedure" in s for s in row_strs) and any("rate" in s for s in row_strs):
            header_row_idx = idx
            break
    
    header = [str(h).lower().strip() if h else "" for h in rows[header_row_idx]]
    data_rows = rows[header_row_idx + 1:]
    
    print(f"  Header row: {header_row_idx} → {[h for h in header if h]}")
    
    # ── Map columns ──
    col_map = {}
    for i, h in enumerate(header):
        if "procedure" in h and "name" in h:
            col_map["name"] = i
        elif any(kw in h for kw in ["procedure", "surgery", "treatment"]) and "name" not in col_map:
            col_map["name"] = i
        
        if "rate" in h:
            col_map["rate"] = i
        elif any(kw in h for kw in ["cost", "price", "amount", "charges"]) and "rate" not in col_map:
            col_map["rate"] = i
        
        if any(kw in h for kw in ["speciality", "specialty", "classification", "department"]):
            col_map["specialty"] = i
        
        if "tier" in h:
            col_map["tier"] = i
        
        if "facility" in h:
            col_map["facility"] = i
        
        if "ward" in h:
            col_map["ward"] = i
        
        if any(kw in h for kw in ["code no", "cghs code"]):
            col_map["cghs_code"] = i
        
        if any(kw in h for kw in ["icd", "icd10"]):
            col_map["icd10"] = i
        
        if "snomed" in h:
            col_map["snomed"] = i
    
    # Fallbacks
    if "name" not in col_map:
        col_map["name"] = 1 if len(header) > 1 else 0  # Usually column B
    if "rate" not in col_map:
        # Find last numeric column
        for i in range(len(header) - 1, -1, -1):
            if data_rows and data_rows[0][i] and isinstance(data_rows[0][i], (int, float)):
                col_map["rate"] = i
                break
    
    if "rate" not in col_map:
        print(f"  ✗ Could not detect rate column in CGHS file")
        print(f"    Headers: {header}")
        wb.close()
        return 0
    
    print(f"  Column mapping: {col_map}")
    
    loaded = 0
    skipped = 0
    
    for row in data_rows:
        if not row or len(row) <= col_map["name"]:
            skipped += 1
            continue
        
        raw_name = str(row[col_map["name"]]).strip() if row[col_map["name"]] else ""
        if not raw_name or raw_name.lower() in ("total", "grand total", "", "none"):
            skipped += 1
            continue
        
        # Skip serial number column if accidentally mapped
        try:
            int(raw_name)
            skipped += 1
            continue
        except ValueError:
            pass
        
        # Get rate
        try:
            rate_val = row[col_map["rate"]] if len(row) > col_map["rate"] else None
            rate = float(rate_val) if rate_val else None
        except (ValueError, TypeError):
            skipped += 1
            continue
        
        if not rate or rate <= 0:
            skipped += 1
            continue
        
        # Normalize procedure name to snake_case
        proc_name = normalize_procedure_name(raw_name)
        if not proc_name:
            skipped += 1
            continue
        
        # Extract specialty from "Speciality Classification" column
        specialty = ""
        if "specialty" in col_map:
            raw_spec = str(row[col_map["specialty"]]).strip() if row[col_map["specialty"]] else ""
            specialty = normalize_specialty(raw_spec)
        
        # Extract CGHS code if present
        cghs_code = ""
        if "cghs_code" in col_map and len(row) > col_map["cghs_code"]:
            cghs_code = str(row[col_map["cghs_code"]]).strip() if row[col_map["cghs_code"]] else ""
        
        # ICD10 / SNOMED if available
        icd10 = ""
        if "icd10" in col_map and len(row) > col_map["icd10"]:
            icd10 = str(row[col_map["icd10"]]).strip() if row[col_map["icd10"]] else ""
            if icd10 == "None":
                icd10 = ""
        
        snomed = ""
        if "snomed" in col_map and len(row) > col_map["snomed"]:
            snomed = str(row[col_map["snomed"]]).strip() if row[col_map["snomed"]] else ""
            if snomed == "None":
                snomed = ""
        
        # Estimate private market rates from CGHS base
        private_mid = int(rate * 1.8)
        private_premium = int(rate * 3.2)
        
        # Estimate stay days based on rate magnitude
        if rate < 1000:
            avg_stay = 0  # diagnostic/consultation
        elif rate < 10000:
            avg_stay = 1  # minor procedure
        elif rate < 50000:
            avg_stay = 2  # moderate procedure
        elif rate < 150000:
            avg_stay = 4  # major procedure
        else:
            avg_stay = 6  # complex surgery
        
        if dry_run:
            print(f"    [DRY] {proc_name}: Rs.{rate:,.0f} ({specialty}) [{cghs_code}]")
        else:
            cur.execute("""
                INSERT INTO procedures (name, cghs_floor, private_mid, private_premium, 
                    components, avg_stay_days, icd10, snomed, specialty, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (name) DO UPDATE SET 
                    cghs_floor = EXCLUDED.cghs_floor,
                    private_mid = EXCLUDED.private_mid,
                    private_premium = EXCLUDED.private_premium,
                    avg_stay_days = CASE WHEN procedures.avg_stay_days > 0 THEN procedures.avg_stay_days ELSE EXCLUDED.avg_stay_days END,
                    icd10 = CASE WHEN EXCLUDED.icd10 != '' THEN EXCLUDED.icd10 ELSE procedures.icd10 END,
                    snomed = CASE WHEN EXCLUDED.snomed != '' THEN EXCLUDED.snomed ELSE procedures.snomed END,
                    specialty = CASE WHEN EXCLUDED.specialty != '' THEN EXCLUDED.specialty ELSE procedures.specialty END
            """, (
                proc_name,
                int(rate),
                private_mid,
                private_premium,
                json.dumps({"procedure": 0.55, "stay": 0.20, "diagnostics": 0.12, "medicines": 0.08, "contingency": 0.05}),
                avg_stay,
                icd10,
                snomed,
                specialty,
                raw_name,  # original name as description
            ))
        
        loaded += 1
    
    wb.close()
    print(f"  ✓ CGHS rates: {loaded} loaded, {skipped} skipped")
    return loaded


# ── 2. NHP Hospitals Loader ───────────────────────────────

def load_nhp_hospitals(cur, dry_run: bool = False):
    """Load hospitals from NHP CSV export."""
    csv_path = DATA_DIR / "nhp_hospitals.csv"
    
    if not csv_path.exists():
        print("  ⊘ nhp_hospitals.csv not found — skipping")
        return 0
    
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    if not rows:
        print("  ⊘ nhp_hospitals.csv is empty")
        return 0
    
    # Get the next available hospital ID
    cur.execute("SELECT COALESCE(MAX(id), 0) FROM hospitals")
    next_id = cur.fetchone()[0] + 1
    
    loaded = 0
    
    for row in rows:
        # NHP CSV columns vary. Common: Hospital Name, State, District, Type, Beds
        name = (row.get("Hospital Name") or row.get("hospital_name") or 
                row.get("Name") or row.get("name") or "").strip()
        
        if not name:
            continue
        
        city = (row.get("District") or row.get("City") or 
                row.get("district") or row.get("city") or "").strip().title()
        state = (row.get("State") or row.get("state") or "").strip()
        
        beds_str = row.get("Beds") or row.get("beds") or row.get("Total Beds") or "0"
        try:
            beds = int(re.sub(r"[^\d]", "", str(beds_str))) if beds_str else 0
        except ValueError:
            beds = 0
        
        hosp_type = (row.get("Type") or row.get("type") or 
                     row.get("Hospital Type") or "").strip().lower()
        
        # Determine tier based on bed count and type
        if beds >= 400 or "super" in hosp_type:
            tier = "premium"
        elif beds >= 150:
            tier = "mid"
        else:
            tier = "budget"
        
        # Determine city tier
        metro_cities = {"mumbai", "delhi", "bangalore", "chennai", "hyderabad", "kolkata"}
        city_tier = 1 if city.lower() in metro_cities else 2
        
        # Skip if hospital already exists (by name + city)
        cur.execute(
            "SELECT id FROM hospitals WHERE LOWER(name) = LOWER(%s) AND LOWER(city) = LOWER(%s)",
            (name, city)
        )
        if cur.fetchone():
            continue
        
        if dry_run:
            print(f"    [DRY] #{next_id} {name}, {city} ({beds} beds, {tier})")
        else:
            cur.execute("""
                INSERT INTO hospitals (id, name, city, city_tier, tier, lat, lng, rating, 
                    review_count, nabh, beds, specialties, procedure_volume, sentiment_score, review_highlights)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                next_id, name, city, city_tier, tier,
                0.0, 0.0,  # lat/lng — will be enriched by places_enricher
                0.0, 0,     # rating/reviews — will be enriched
                0,          # nabh — will be updated by nabh loader
                beds,
                json.dumps(["general_medicine"]),  # default specialty
                0, 0.0, json.dumps([])
            ))
        
        next_id += 1
        loaded += 1
    
    print(f"  ✓ NHP hospitals: {loaded} new hospitals loaded")
    return loaded


# ── 3. NABH Accreditation Loader ──────────────────────────

def load_nabh_list(cur, dry_run: bool = False):
    """Mark hospitals as NABH-accredited by matching names."""
    csv_path = DATA_DIR / "nabh_list.csv"
    
    if not csv_path.exists():
        print("  ⊘ nabh_list.csv not found — skipping")
        return 0
    
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    if not rows:
        print("  ⊘ nabh_list.csv is empty")
        return 0
    
    matched = 0
    
    for row in rows:
        nabh_name = (row.get("Hospital Name") or row.get("hospital_name") or
                     row.get("Name") or row.get("name") or "").strip()
        
        if not nabh_name:
            continue
        
        # Fuzzy match: check if any word sequence matches an existing hospital
        # Use SQL ILIKE for partial matching
        search_terms = nabh_name.split()[:3]  # first 3 words
        like_pattern = f"%{'%'.join(search_terms)}%"
        
        if dry_run:
            print(f"    [DRY] Marking NABH: {nabh_name}")
        else:
            cur.execute(
                "UPDATE hospitals SET nabh = 1 WHERE LOWER(name) ILIKE LOWER(%s)",
                (like_pattern,)
            )
            if cur.rowcount > 0:
                matched += 1
    
    print(f"  ✓ NABH list: {matched} hospitals marked as accredited")
    return matched


# ── 4. Practo Doctors Loader ─────────────────────────────

def load_practo_doctors(cur, dry_run: bool = False):
    """Load scraped doctor profiles from Practo."""
    json_path = DATA_DIR / "practo_doctors.json"
    
    if not json_path.exists():
        print("  ⊘ practo_doctors.json not found — skipping")
        print("    Run: python scrapers/practo_scraper.py")
        return 0
    
    with open(json_path, "r", encoding="utf-8") as f:
        doctors = json.load(f)
    
    if not doctors:
        print("  ⊘ practo_doctors.json is empty")
        return 0
    
    # Get next doctor ID
    cur.execute("SELECT COALESCE(MAX(id), 0) FROM doctors")
    next_id = cur.fetchone()[0] + 1
    
    loaded = 0
    
    for doc in doctors:
        name = doc.get("name", "").strip()
        if not name:
            continue
        
        city = doc.get("city", "").strip()
        specialty = doc.get("specialty", "").strip()
        hospital_name = doc.get("hospital", "").strip()
        
        # Try to match to an existing hospital
        hospital_id = None
        if hospital_name and city:
            cur.execute("""
                SELECT id FROM hospitals 
                WHERE LOWER(city) = LOWER(%s) 
                AND (LOWER(name) ILIKE LOWER(%s) OR LOWER(name) ILIKE LOWER(%s))
                LIMIT 1
            """, (city, f"%{hospital_name.split()[0]}%", f"%{hospital_name}%"))
            row = cur.fetchone()
            if row:
                hospital_id = row[0]
        
        # If no hospital match, we do NOT force assign them to a random hospital anymore.
        # They remain as Independent Specialists.
        
        # Skip if doctor already exists (by name + hospital OR name + clinic if hospital is null)
        if hospital_id:
            cur.execute(
                "SELECT id FROM doctors WHERE LOWER(name) = LOWER(%s) AND hospital_id = %s",
                (name, hospital_id)
            )
        else:
            cur.execute(
                "SELECT id FROM doctors WHERE LOWER(name) = LOWER(%s) AND hospital_id IS NULL AND LOWER(clinic_name) = LOWER(%s)",
                (name, hospital_name)
            )
        
        if cur.fetchone():
            continue
        
        # Map known procedures from specialty
        procedures = get_procedures_for_specialty(specialty)
        
        if dry_run:
            print(f"    [DRY] #{next_id} {name} — {specialty} @ hospital #{hospital_id}")
        else:
            cur.execute("""
                INSERT INTO doctors (id, hospital_id, name, specialty, sub_specialty, 
                    degree, experience_years, rating, consultation_fee, procedures, clinic_name, city)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (id) DO NOTHING
            """, (
                next_id, hospital_id, name, specialty,
                doc.get("sub_specialty", ""),
                doc.get("degree", ""),
                doc.get("experience_years") or 0,
                doc.get("rating") or 0.0,
                doc.get("consultation_fee") or 0,
                json.dumps(procedures),
                hospital_name,  # store their raw clinic name
                city            # store their city
            ))
        
        next_id += 1
        loaded += 1
    
    print(f"  ✓ Practo doctors: {loaded} new profiles loaded")
    return loaded


# ── 5. Google Places Enrichment Loader ────────────────────

def load_places_enriched(cur, dry_run: bool = False):
    """Update hospitals with Google Places data (ratings, lat/lng, reviews)."""
    json_path = DATA_DIR / "places_enriched.json"
    
    if not json_path.exists():
        print("  ⊘ places_enriched.json not found — skipping")
        print("    Run: python scrapers/places_enricher.py")
        return 0
    
    with open(json_path, "r", encoding="utf-8") as f:
        enriched = json.load(f)
    
    updated = 0
    
    for place in enriched:
        if place.get("enrichment_status") != "success":
            continue
        
        hospital_id = place.get("id")
        if not hospital_id:
            # Try to match by name
            name = place.get("name_original", "")
            cur.execute("SELECT id FROM hospitals WHERE LOWER(name) = LOWER(%s)", (name,))
            row = cur.fetchone()
            hospital_id = row[0] if row else None
        
        if not hospital_id:
            continue
        
        if dry_run:
            print(f"    [DRY] Enriching #{hospital_id}: "
                  f"rating={place.get('rating')}, reviews={place.get('review_count')}")
        else:
            updates = []
            params = []
            
            if place.get("rating"):
                updates.append("rating = %s")
                params.append(place["rating"])
            if place.get("review_count"):
                updates.append("review_count = %s")
                params.append(place["review_count"])
            if place.get("lat"):
                updates.append("lat = %s")
                params.append(place["lat"])
            if place.get("lng"):
                updates.append("lng = %s")
                params.append(place["lng"])
            if place.get("review_highlights"):
                updates.append("review_highlights = %s")
                params.append(json.dumps(place["review_highlights"]))
            
            if updates:
                params.append(hospital_id)
                cur.execute(
                    f"UPDATE hospitals SET {', '.join(updates)} WHERE id = %s",
                    params
                )
                updated += 1
    
    print(f"  ✓ Places enrichment: {updated} hospitals updated")
    return updated


# ── 6. Private Market Costs Loader ────────────────────────

def load_procedure_costs(cur, dry_run: bool = False):
    """Update procedure costs from manual market research."""
    json_path = DATA_DIR / "procedure_costs.json"
    
    if not json_path.exists():
        print("  ⊘ procedure_costs.json not found — skipping")
        return 0
    
    with open(json_path, "r", encoding="utf-8") as f:
        costs = json.load(f)
    
    updated = 0
    
    for entry in costs:
        proc_name = entry.get("procedure", "").strip()
        if not proc_name:
            continue
        
        if dry_run:
            print(f"    [DRY] {proc_name}: mid={entry.get('private_mid')}, "
                  f"premium={entry.get('private_premium')}")
        else:
            updates = []
            params = []
            
            if entry.get("private_mid"):
                updates.append("private_mid = %s")
                params.append(entry["private_mid"])
            if entry.get("private_premium"):
                updates.append("private_premium = %s")
                params.append(entry["private_premium"])
            if entry.get("cghs_floor"):
                updates.append("cghs_floor = %s")
                params.append(entry["cghs_floor"])
            
            if updates:
                params.append(proc_name)
                cur.execute(
                    f"UPDATE procedures SET {', '.join(updates)} WHERE LOWER(name) = LOWER(%s)",
                    params
                )
                if cur.rowcount > 0:
                    updated += 1
    
    print(f"  ✓ Procedure costs: {updated} procedures updated with market rates")
    return updated

# ── 7a. Apify Scraped Hospitals Loader ────────────────────

def load_apify_hospitals(cur, dry_run: bool = False):
    """Load hospitals scraped via Apify Google Maps scraper.
    Format: {source, name, city, address, lat, lng, rating, review_count, 
             google_place_id, categories, raw_reviews}
    """
    json_path = DATA_DIR / "apify_hospitals.json"
    
    if not json_path.exists():
        print("  ⊘ apify_hospitals.json not found — skipping")
        print("    Run: python scrapers/apify_scraper.py")
        return 0
    
    with open(json_path, "r", encoding="utf-8") as f:
        hospitals = json.load(f)
    
    if not hospitals:
        print("  ⊘ apify_hospitals.json is empty")
        return 0
    
    cur.execute("SELECT COALESCE(MAX(id), 0) FROM hospitals")
    next_id = cur.fetchone()[0] + 1
    
    # Category → specialty mapping
    category_specialty_map = {
        "eye": "ophthalmology", "ophthal": "ophthalmology", "vision": "ophthalmology",
        "heart": "cardiology", "cardiac": "cardiology", "cardio": "cardiology",
        "ortho": "orthopedics", "bone": "orthopedics", "joint": "orthopedics",
        "cancer": "oncology", "onco": "oncology",
        "neuro": "neurology", "brain": "neurology",
        "kidney": "nephrology", "nephro": "nephrology", "dialysis": "nephrology",
        "gastro": "gastroenterology", "digestive": "gastroenterology",
        "dental": "dentistry", "teeth": "dentistry",
        "skin": "dermatology", "derma": "dermatology",
        "child": "pediatrics", "paediatric": "pediatrics", "pediatric": "pediatrics",
        "women": "gynecology", "gynec": "gynecology", "maternity": "gynecology",
        "ent": "ent", "ear": "ent",
        "lung": "pulmonology", "chest": "pulmonology", "pulmon": "pulmonology",
        "urol": "urology",
    }
    
    metro_cities = {"mumbai", "delhi", "bangalore", "bengaluru", "chennai", "hyderabad", "kolkata"}
    
    loaded = 0
    skipped = 0
    
    for h in hospitals:
        name = h.get("name", "").strip()
        city = h.get("city", "").strip()
        
        if not name or not city:
            skipped += 1
            continue
        
        # Skip duplicates
        cur.execute(
            "SELECT id FROM hospitals WHERE LOWER(name) = LOWER(%s) AND LOWER(city) = LOWER(%s)",
            (name, city)
        )
        if cur.fetchone():
            skipped += 1
            continue
        
        # Infer specialties from Google categories
        categories = h.get("categories", [])
        specialties = set()
        categories_lower = " ".join(c.lower() for c in categories)
        name_lower = name.lower()
        combined = categories_lower + " " + name_lower
        
        for keyword, spec in category_specialty_map.items():
            if keyword in combined:
                specialties.add(spec)
        
        if not specialties:
            specialties = {"general_medicine"}
        
        # Infer tier from rating + review count
        rating = h.get("rating", 0) or 0
        review_count = h.get("review_count", 0) or 0
        if rating >= 4.5 and review_count >= 500:
            tier = "premium"
        elif rating >= 3.8 and review_count >= 100:
            tier = "mid"
        else:
            tier = "budget"
        
        city_tier = 1 if city.lower() in metro_cities else 2
        
        # Extract review highlights from raw_reviews
        raw_reviews = h.get("raw_reviews", []) or []
        review_highlights = []
        for review in raw_reviews[:5]:
            text = str(review).strip()[:100]
            if text:
                review_highlights.append(text)
        
        # Estimate procedure volume from review count
        procedure_volume = int(review_count * 0.3) if review_count else 0
        
        if dry_run:
            print(f"    [DRY] #{next_id} {name}, {city} "
                  f"(rating={rating}, reviews={review_count}, {tier}, specs={list(specialties)})")
        else:
            cur.execute("""
                INSERT INTO hospitals (id, name, city, city_tier, tier, lat, lng, rating,
                    review_count, nabh, beds, specialties, procedure_volume, sentiment_score, 
                    review_highlights, address, phone)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                next_id, name, city,
                city_tier, tier,
                h.get("lat", 0.0),
                h.get("lng", 0.0),
                rating,
                review_count,
                0,  # nabh - unknown from Apify
                0,  # beds - not available from Apify
                json.dumps(sorted(list(specialties))),
                procedure_volume,
                round(rating / 5.0, 2) if rating else 0.0,
                json.dumps(review_highlights),
                h.get("address", ""),
                h.get("phone", "")
            ))
        
        next_id += 1
        loaded += 1
    
    print(f"  ✓ Apify hospitals: {loaded} new hospitals loaded, {skipped} skipped")
    return loaded


# ── 7b. Google Places Hospitals Loader ────────────────────

def load_google_hospitals(cur, dry_run: bool = False):
    """Load hospitals discovered via Google Places API scraper."""
    json_path = DATA_DIR / "google_hospitals.json"
    
    if not json_path.exists():
        print("  ⊘ google_hospitals.json not found — skipping")
        print("    Run: python scrapers/google_hospitals_scraper.py")
        return 0
    
    with open(json_path, "r", encoding="utf-8") as f:
        hospitals = json.load(f)
    
    if not hospitals:
        print("  ⊘ google_hospitals.json is empty")
        return 0
    
    # Get next available hospital ID
    cur.execute("SELECT COALESCE(MAX(id), 0) FROM hospitals")
    next_id = cur.fetchone()[0] + 1
    
    loaded = 0
    skipped = 0
    
    for h in hospitals:
        name = h.get("name", "").strip()
        city = h.get("city", "").strip()
        
        if not name or not city:
            skipped += 1
            continue
        
        # Skip if hospital already exists (by name + city)
        cur.execute(
            "SELECT id FROM hospitals WHERE LOWER(name) = LOWER(%s) AND LOWER(city) = LOWER(%s)",
            (name, city)
        )
        if cur.fetchone():
            skipped += 1
            continue
        
        if dry_run:
            print(f"    [DRY] #{next_id} {name}, {city} "
                  f"(rating={h.get('rating', 0)}, reviews={h.get('review_count', 0)}, {h.get('tier', 'mid')})")
        else:
            cur.execute("""
                INSERT INTO hospitals (id, name, city, city_tier, tier, lat, lng, rating,
                    review_count, nabh, beds, specialties, procedure_volume, sentiment_score, review_highlights, address, phone)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                next_id, name, city,
                h.get("city_tier", 2),
                h.get("tier", "mid"),
                h.get("lat", 0.0),
                h.get("lng", 0.0),
                h.get("rating", 0.0),
                h.get("review_count", 0),
                h.get("nabh", 0),
                h.get("beds", 0),
                json.dumps(h.get("specialties", ["general_medicine"])),
                h.get("procedure_volume", 0),
                h.get("sentiment_score", 0.0),
                json.dumps(h.get("review_highlights", [])),
                h.get("address", ""),
                h.get("phone", "")
            ))
        
        next_id += 1
        loaded += 1
    
    print(f"  ✓ Google Places hospitals: {loaded} new hospitals loaded, {skipped} skipped (duplicates)")
    return loaded


# ── 8. OpenStreetMap Hospitals Loader ─────────────────────

def load_osm_hospitals(cur, dry_run: bool = False):
    """Load hospitals discovered via OpenStreetMap Overpass API."""
    json_path = DATA_DIR / "osm_hospitals.json"
    
    if not json_path.exists():
        print("  ⊘ osm_hospitals.json not found — skipping")
        print("    Run: python scrapers/osm_hospitals_scraper.py")
        return 0
    
    with open(json_path, "r", encoding="utf-8") as f:
        hospitals = json.load(f)
    
    if not hospitals:
        print("  ⊘ osm_hospitals.json is empty")
        return 0
    
    cur.execute("SELECT COALESCE(MAX(id), 0) FROM hospitals")
    next_id = cur.fetchone()[0] + 1
    
    loaded = 0
    skipped = 0
    
    for h in hospitals:
        name = h.get("name", "").strip()
        city = h.get("city", "").strip()
        
        if not name or not city:
            skipped += 1
            continue
        
        # Skip duplicates
        cur.execute(
            "SELECT id FROM hospitals WHERE LOWER(name) = LOWER(%s) AND LOWER(city) = LOWER(%s)",
            (name, city)
        )
        if cur.fetchone():
            skipped += 1
            continue
        
        if dry_run:
            print(f"    [DRY] #{next_id} {name}, {city} ({h.get('tier', 'mid')})")
        else:
            cur.execute("""
                INSERT INTO hospitals (id, name, city, city_tier, tier, lat, lng, rating,
                    review_count, nabh, beds, specialties, procedure_volume, sentiment_score, review_highlights, address, phone)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                next_id, name, city,
                h.get("city_tier", 2),
                h.get("tier", "mid"),
                h.get("lat", 0.0),
                h.get("lng", 0.0),
                h.get("rating", 0.0),
                h.get("review_count", 0),
                h.get("nabh", 0),
                h.get("beds", 0),
                json.dumps(h.get("specialties", ["general_medicine"])),
                h.get("procedure_volume", 0),
                h.get("sentiment_score", 0.0),
                json.dumps(h.get("review_highlights", [])),
                h.get("address", ""),
                h.get("phone", "")
            ))
        
        next_id += 1
        loaded += 1
    
    print(f"  ✓ OSM hospitals: {loaded} new hospitals loaded, {skipped} skipped")
    return loaded


# ── Utility Functions ─────────────────────────────────────

def normalize_procedure_name(raw: str) -> str:
    """Convert 'Angioplasty (PTCA)' → 'angioplasty'"""
    # Remove parenthetical content
    name = re.sub(r"\([^)]*\)", "", raw).strip()
    # Remove special chars, convert to snake_case
    name = re.sub(r"[^a-zA-Z0-9\s]", "", name)
    name = "_".join(name.lower().split())
    # Truncate long names
    if len(name) > 50:
        name = name[:50]
    return name


def normalize_specialty(raw: str) -> str:
    """Map raw specialty text to standard specialty slugs."""
    raw = raw.lower().strip()
    mapping = {
        "cardio": "cardiology",
        "heart": "cardiology",
        "cardiac": "cardiology",
        "ortho": "orthopedics",
        "bone": "orthopedics",
        "joint": "orthopedics",
        "onco": "oncology",
        "cancer": "oncology",
        "neuro": "neurology",
        "brain": "neurology",
        "nephro": "nephrology",
        "kidney": "nephrology",
        "gastro": "gastroenterology",
        "stomach": "gastroenterology",
        "liver": "gastroenterology",
        "general": "general_surgery",
        "eye": "ophthalmology",
        "ophthal": "ophthalmology",
        "lung": "pulmonology",
        "pulmon": "pulmonology",
        "chest": "pulmonology",
        "urol": "urology",
        "gynec": "gynecology",
        "obstet": "gynecology",
    }
    for key, val in mapping.items():
        if key in raw:
            return val
    return raw if raw else "general_medicine"


def get_procedures_for_specialty(specialty: str) -> list:
    """Map specialty to common procedures."""
    mapping = {
        "cardiology": ["angioplasty", "angiography", "bypass_surgery"],
        "orthopedics": ["knee_replacement", "hip_replacement", "spine_surgery"],
        "oncology": ["chemotherapy"],
        "neurology": ["spine_surgery"],
        "nephrology": ["dialysis"],
        "gastroenterology": ["laparoscopy", "cholecystectomy"],
        "general_surgery": ["appendectomy", "laparoscopy", "cholecystectomy"],
        "ophthalmology": ["cataract_surgery"],
        "gynecology": ["laparoscopy"],
    }
    return mapping.get(specialty, [])


# ── Main Pipeline ─────────────────────────────────────────

def run_loader(only: str = None, dry_run: bool = False):
    """Run the complete data loading pipeline."""
    
    print("=" * 60)
    print("  MediGuide Data Loader")
    print(f"  Database: {DATABASE_URL.split('@')[-1]}")
    print(f"  Data dir: {DATA_DIR}")
    print(f"  Dry run:  {dry_run}")
    print("=" * 60)
    
    # List available data files
    print("\n📁 Available data files:")
    data_files = {
        "cghs_rates.xlsx": DATA_DIR / "cghs_rates.xlsx",
        "nhp_hospitals.csv": DATA_DIR / "nhp_hospitals.csv",
        "nabh_list.csv": DATA_DIR / "nabh_list.csv",
        "practo_doctors.json": DATA_DIR / "practo_doctors.json",
        "places_enriched.json": DATA_DIR / "places_enriched.json",
        "procedure_costs.json": DATA_DIR / "procedure_costs.json",
        "google_hospitals.json": DATA_DIR / "google_hospitals.json",
        "osm_hospitals.json": DATA_DIR / "osm_hospitals.json",
    }
    
    for name, path in data_files.items():
        status = "✓ found" if path.exists() else "✗ missing"
        size = f"({path.stat().st_size / 1024:.1f} KB)" if path.exists() else ""
        print(f"  {status}  {name} {size}")
    
    conn = get_connection()
    cur = conn.cursor()
    
    # Print current DB state
    print(f"\n📊 Current database state:")
    try:
        for table in ["hospitals", "doctors", "procedures", "city_multipliers", "comorbidities"]:
            print(f"  {table}: {count_table(cur, table)} rows")
    except Exception:
        print("  (tables not yet created — run database.py first)")
        cur.close()
        conn.close()
        return
    
    print(f"\n🔄 Loading data...\n")
    
    loaders = {
        "cghs": ("CGHS Rates", load_cghs_rates),
        "nhp": ("NHP Hospitals", load_nhp_hospitals),
        "nabh": ("NABH Accreditation", load_nabh_list),
        "doctors": ("Practo Doctors", load_practo_doctors),
        "places": ("Places Enrichment", load_places_enriched),
        "costs": ("Market Procedure Costs", load_procedure_costs),
        "apify": ("Apify Scraped Hospitals", load_apify_hospitals),
        "google": ("Google Places Hospitals", load_google_hospitals),
        "osm": ("OpenStreetMap Hospitals", load_osm_hospitals),
    }
    
    total_loaded = 0
    
    for key, (label, loader_fn) in loaders.items():
        if only and key != only:
            continue
        print(f"📦 {label}:")
        count = loader_fn(cur, dry_run=dry_run)
        total_loaded += count
    
    if not dry_run:
        conn.commit()
    
    # Print final DB state
    print(f"\n📊 Final database state:")
    for table in ["hospitals", "doctors", "procedures", "city_multipliers", "comorbidities"]:
        print(f"  {table}: {count_table(cur, table)} rows")
    
    cur.close()
    conn.close()
    
    print(f"\n{'=' * 60}")
    print(f"  {'[DRY RUN] ' if dry_run else ''}Total records processed: {total_loaded}")
    print(f"{'=' * 60}")


# ── CLI ───────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load collected data into healthcare DB")
    parser.add_argument("--only", choices=["cghs", "nhp", "nabh", "doctors", "places", "costs", "apify", "google", "osm"],
                        help="Load only a specific data source")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview what would be loaded without writing to DB")
    
    args = parser.parse_args()
    run_loader(only=args.only, dry_run=args.dry_run)
