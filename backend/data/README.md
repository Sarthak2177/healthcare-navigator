# Data Folder — What Goes Here

This folder holds all raw collected data files.
The `data_loader.py` script reads these and pushes them into the PostgreSQL database.

---

## Files to collect (in order of priority)

### 1. cghs_rates.xlsx  ← MOST IMPORTANT
- **Where**: https://cghs.gov.in → Rate List → Download Excel
- **What**: 1,400+ procedures with official government rates
- **Why**: This is your price anchor — all cost estimates are built on top of this

### 2. nhp_hospitals.csv
- **Where**: https://nhp.gov.in/hfd → Select state → Export CSV
- **What**: Hospital names, districts, bed counts, type
- **Download for**: Maharashtra, Delhi, Karnataka, Tamil Nadu, Telangana

### 3. nabh_list.csv
- **Where**: https://nabh.co/accreditations.aspx → Export or copy to CSV
- **What**: Names of NABH-accredited hospitals
- **Why**: Used to mark `nabh=1` in your hospital records

### 4. practo_doctors.json  ← Run the scraper
- **How**: `python scrapers/practo_scraper.py`
- **What**: Doctor name, specialty, degree, experience, hospital, rating, fee
- **Target**: ~600 profiles across 5 cities × 8 specialties

### 5. hospital_doctors.json  ← Manual scrape (1-2 hrs)
- **Where**: Apollo (apollohospitals.com/our-doctors), Fortis, Manipal, Narayana
- **What**: Specialist name, degree, department, fellowship
- **How**: Use BeautifulSoup on their /doctors pages

### 6. places_enriched.json  ← Run the enricher
- **How**: `python scrapers/places_enricher.py` (need GOOGLE_PLACES_API_KEY)
- **What**: Live ratings, review counts, exact lat/lng for each hospital
- **Free tier**: 28,500 calls/month — more than enough

### 7. procedure_costs.json  ← Manual scrape (30 mins)
- **Where**: pristyncare.com/cost-of-[procedure]-surgery-in-[city]
- **What**: Real private market price ranges for 15 procedures across 6 cities
- **Format**:
```json
[
  {"procedure": "knee_replacement", "city": "Pune", "private_mid": 210000, "private_premium": 380000},
  {"procedure": "angioplasty", "city": "Mumbai", "private_mid": 185000, "private_premium": 320000}
]
```

---

## After collecting data

```bash
cd backend
python data_loader.py
```

This will print how many hospitals, doctors, and procedures are in your DB.

---

## Minimum for a strong demo

| File | Time | Impact |
|------|------|--------|
| cghs_rates.xlsx | 30 min | High — credibility with judges |
| practo_doctors.json | 2 hrs | High — real doctor profiles |
| nabh_list.csv | 30 min | Medium — quality signal |
| places_enriched.json | 1 hr | Medium — live ratings |

Hospital and doctor data comes exclusively from scrapers and the data files above.
Run `python data_loader.py` after collecting data to populate the database.
Reference config (procedure costs, clinical pathways, city multipliers) lives in `config_data.py`.
