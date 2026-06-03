"""
Practo Doctor Profile Scraper (v2 — Fixed)
───────────────────────────────────────────
Scrapes doctor profiles from Practo across multiple cities and specialties.
Uses TWO extraction methods for reliability:
  1. Doctor card parsing (rich data: name, fee, hospital, location, rating)
  2. SEO footer table parsing (clean tabular data as fallback)

Usage:
    python scrapers/practo_scraper.py
    python scrapers/practo_scraper.py --cities Mumbai Pune --limit 50
    python scrapers/practo_scraper.py --cities mumbai --specialties cardiologist --limit 5

Output: data/practo_doctors.json
"""

import json
import os
import sys
import time
import random
import argparse
import re
from pathlib import Path
from urllib.parse import quote

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("=" * 60)
    print("Missing dependencies. Install them with:")
    print("  pip install requests beautifulsoup4 lxml")
    print("=" * 60)
    sys.exit(1)

# ── Configuration ─────────────────────────────────────────
DATA_DIR = Path(__file__).parent.parent / "data"
OUTPUT_FILE = DATA_DIR / "practo_doctors.json"

# Common Practo URL slugs mapping (for dynamic translation)
SPECIALTY_MAP = {
    "cardiologist": "cardiology",
    "orthopedic": "orthopedics",
    "oncologist": "oncology",
    "neurologist": "neurology",
    "nephrologist": "nephrology",
    "gastroenterologist": "gastroenterology",
    "general-surgeon": "general_surgery",
    "ophthalmologist": "ophthalmology",
    "pulmonologist": "pulmonology",
    "urologist": "urology",
    "gynecologist": "gynecology",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Connection": "keep-alive",
}

# ── Scraper Core ──────────────────────────────────────────

def scrape_practo_page(city: str, specialty_slug: str, page: int = 1) -> list:
    """Scrape a single Practo listing page for doctors."""
    url = f"https://www.practo.com/{city}/{specialty_slug}"
    if page > 1:
        url += f"?page={page}"
    
    try:
        time.sleep(random.uniform(1.5, 3.0))  # respectful rate limiting
        resp = requests.get(url, headers=HEADERS, timeout=15)
        
        if resp.status_code == 429:
            print(f"    [!] Rate limited. Backing off 30s...")
            time.sleep(30)
            return []
        if resp.status_code != 200:
            print(f"    [!] HTTP {resp.status_code} for {url}")
            return []
        
        soup = BeautifulSoup(resp.text, "lxml")
        doctors = []
        
        # ── Method 1: Parse doctor cards via data-qa-id ──
        cards = soup.select("[data-qa-id='doctor_card']")
        
        for card in cards:
            try:
                doc = parse_doctor_card(card, city, specialty_slug)
                if doc and doc.get("name"):
                    doctors.append(doc)
            except Exception as e:
                print(f"    [!] Card parse error: {e}")
                continue
        
        # ── Method 2: SEO footer table (backup/enrichment) ──
        if not doctors:
            seo_doctors = parse_seo_table(soup, city, specialty_slug)
            if seo_doctors:
                doctors = seo_doctors
        
        return doctors
    
    except requests.exceptions.RequestException as e:
        print(f"    [X] Network error: {e}")
        return []
    except Exception as e:
        print(f"    [X] Unexpected error: {e}")
        return []


def parse_doctor_card(card, city: str, specialty_slug: str) -> dict:
    """Extract doctor info from a Practo listing card."""
    doc = {
        "source": "practo",
        "city": city.title(),
        "specialty": SPECIALTY_MAP.get(specialty_slug, specialty_slug),
    }
    
    # Name (data-qa-id='doctor_name' is an h2)
    name_el = card.select_one("[data-qa-id='doctor_name']")
    if not name_el:
        name_el = card.select_one("h2 a") or card.select_one("h2")
    doc["name"] = name_el.get_text(strip=True) if name_el else None
    
    if not doc["name"]:
        return None  # Skip cards without names
    
    # Degree / qualification
    qual_el = card.select_one("[data-qa-id='doctor_qualifications']")
    if not qual_el:
        qual_el = card.select_one(".u-grey_3--text")
    doc["degree"] = qual_el.get_text(strip=True) if qual_el else ""
    
    # Experience
    exp_el = card.select_one("[data-qa-id='doctor_experience']")
    if exp_el:
        exp_text = exp_el.get_text(strip=True)
        years_match = re.search(r"(\d+)", exp_text)
        doc["experience_years"] = int(years_match.group(1)) if years_match else None
    else:
        doc["experience_years"] = None
    
    # Consultation fee
    fee_el = card.select_one("[data-qa-id='consultation_fee']")
    if fee_el:
        fee_text = fee_el.get_text(strip=True).replace(",", "").replace("\u20b9", "")
        fee_match = re.search(r"(\d+)", fee_text)
        doc["consultation_fee"] = int(fee_match.group(1)) if fee_match else None
    else:
        doc["consultation_fee"] = None
    
    # Rating / recommendation %
    rating_el = card.select_one("[data-qa-id='doctor_recommendation']")
    if rating_el:
        try:
            pct_text = rating_el.get_text(strip=True).replace("%", "")
            pct = float(pct_text)
            doc["rating"] = round(pct / 20, 1)  # Convert 96% -> 4.8
            doc["recommendation_pct"] = pct
        except ValueError:
            doc["rating"] = None
            doc["recommendation_pct"] = None
    else:
        doc["rating"] = None
        doc["recommendation_pct"] = None
    
    # Patient stories / review count
    feedback_el = card.select_one("[data-qa-id='total_feedback']")
    if feedback_el:
        fb_text = feedback_el.get_text(strip=True)
        fb_match = re.search(r"(\d+)", fb_text)
        doc["recommendation_count"] = int(fb_match.group(1)) if fb_match else 0
    else:
        doc["recommendation_count"] = 0
    
    # Clinic / Hospital
    clinic_el = card.select_one("[data-qa-id='doctor_clinic_name']")
    doc["hospital"] = clinic_el.get_text(strip=True) if clinic_el else ""
    
    # Locality
    locality_el = card.select_one("[data-qa-id='practice_locality']")
    doc["locality"] = locality_el.get_text(strip=True).rstrip(",") if locality_el else ""
    
    # Sub-specialty (from specialization listing)
    sub_spec_el = card.select_one("[data-qa-id='doctor_specialization']")
    doc["sub_specialty"] = sub_spec_el.get_text(strip=True) if sub_spec_el else ""
    
    # Profile URL
    profile_link = card.select_one("a[href*='/doctor/']")
    if profile_link:
        href = profile_link.get("href", "")
        if href.startswith("/"):
            href = "https://www.practo.com" + href
        doc["profile_url"] = href.split("?")[0]  # Clean URL without query params
    else:
        doc["profile_url"] = ""
    
    return doc


def parse_seo_table(soup, city: str, specialty_slug: str) -> list:
    """
    Parse the SEO footer table Practo includes for search engines.
    This table has: Name, Recommended By (%), Review Count, Experience, Fee
    Less data than cards but very reliable extraction.
    """
    table = soup.select_one("[data-qa-id='seo-doctor-footer-table']")
    if not table:
        return []
    
    doctors = []
    row_idx = 0
    
    while True:
        name_el = soup.select_one(f"[data-qa-id='seo-doctor-footer-table-name-data-{row_idx}']")
        if not name_el:
            break
        
        rec_el = soup.select_one(f"[data-qa-id='seo-doctor-footer-table-recommendeation-data-{row_idx}']")
        rev_el = soup.select_one(f"[data-qa-id='seo-doctor-footer-table-review-data-{row_idx}']")
        exp_el = soup.select_one(f"[data-qa-id='seo-doctor-footer-table-experience-data-{row_idx}']")
        fee_el = soup.select_one(f"[data-qa-id='seo-doctor-footer-table-fee-data-{row_idx}']")
        
        name = name_el.get_text(strip=True)
        
        # Recommendation %
        rec_text = rec_el.get_text(strip=True).replace("%", "") if rec_el else "0"
        try:
            rec_pct = float(rec_text)
        except ValueError:
            rec_pct = 0
        
        # Review count
        rev_text = rev_el.get_text(strip=True) if rev_el else "0"
        try:
            rev_count = int(rev_text)
        except ValueError:
            rev_count = 0
        
        # Experience years
        exp_text = exp_el.get_text(strip=True) if exp_el else "0"
        try:
            exp_years = int(exp_text)
        except ValueError:
            exp_years = None
        
        # Fee
        fee_text = fee_el.get_text(strip=True).replace(",", "").replace("\u20b9", "") if fee_el else "0"
        try:
            fee = int(fee_text)
        except ValueError:
            fee = None
        
        doc = {
            "source": "practo_seo_table",
            "city": city.title(),
            "specialty": SPECIALTY_MAP.get(specialty_slug, specialty_slug),
            "name": name,
            "degree": "",
            "experience_years": exp_years,
            "consultation_fee": fee,
            "rating": round(rec_pct / 20, 1) if rec_pct else None,
            "recommendation_pct": rec_pct,
            "recommendation_count": rev_count,
            "hospital": "",
            "locality": "",
            "sub_specialty": "",
            "profile_url": "",
        }
        
        doctors.append(doc)
        row_idx += 1
    
    return doctors


def scrape_city_specialty(city: str, specialty_slug: str, max_pages: int = 3) -> list:
    """Scrape all pages for a given city + specialty combination."""
    all_docs = []
    
    for page in range(1, max_pages + 1):
        docs = scrape_practo_page(city, specialty_slug, page)
        if not docs:
            break
        all_docs.extend(docs)
        print(f"      Page {page}: {len(docs)} doctors")
        
        if len(docs) < 8:  # less than a full page = last page
            break
    
    return all_docs


# ── Main Runner ───────────────────────────────────────────

def run_scraper(cities: list, specialties: list, limit_per_combo: int = 30):
    """Run the scraping pipeline dynamically based on input arguments."""
    all_doctors = []
    seen = set()
    
    total_combos = len(cities) * len(specialties)
    current = 0
    
    print("=" * 60)
    print("  Live Dynamic Practo Scraper")
    print(f"  Target Queries: {', '.join(cities)}")
    print("=" * 60)
    
    for city in cities:
        print(f"\n  >> Searching {city.title()}")
        for slug in specialties:
            current += 1
            # Dynamic Translation (if not in map, format as hyphen string)
            mapped = SPECIALTY_MAP.get(slug, slug.replace(" ", "-").lower())
            print(f"  [{current}/{total_combos}] Querying: {mapped}...", end="", flush=True)
            
            docs = scrape_city_specialty(city, mapped, max_pages=5) # increased depth for more results
            
            added = 0
            for d in docs:
                key = (d.get("name", ""), d.get("city", ""))
                if key not in seen and d.get("name"):
                    seen.add(key)
                    all_doctors.append(d)
                    added += 1
                    if added >= limit_per_combo:
                        break
            
            if not docs:
                print(f" -> 0 (Could be blocked network/Cloudflare)")
            else:
                print(f" -> {added} new doctors found")
    
    # Secure Append Logic: Read existing data so we don't wipe previous targets!
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    existing_data = []
    if OUTPUT_FILE.exists():
        try:
            with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
                existing_data = json.load(f)
        except Exception:
            pass
            
    # Add old data that wasn't touched in this specific scrape
    for ed in existing_data:
        key = (ed.get("name", ""), ed.get("city", ""))
        if key not in seen:
            seen.add(key)
            all_doctors.append(ed)
            
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_doctors, f, indent=2, ensure_ascii=False)
    
    print("\n" + "=" * 60)
    print(f"  Extraction Complete! Dataset now contains {len(all_doctors)} total doctors.")
    print("=" * 60)
    
    return all_doctors


# ── CLI ───────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Live Web Doctor Extractor")
    parser.add_argument("--cities", nargs="+", required=True, help="Cities to scrape (e.g. Pune)")
    parser.add_argument("--limit", type=int, default=30, help="Max doctors per query")
    parser.add_argument("--specialties", nargs="+", required=True, help="Queries")
    
    args = parser.parse_args()
    
    run_scraper(
        cities=[c.lower() for c in args.cities],
        specialties=args.specialties,
        limit_per_combo=args.limit,
    )
