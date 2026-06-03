# MediGuide 10x Roadmap

The foundation (Decoupled Infrastructure, Synchronous Scraping, Cost Intelligence, UI Tabs) is fully operational. This roadmap covers every remaining feature to make MediGuide production-grade.

---

## ✅ Already Built
- Decoupled Hospital + Doctor data pipelines
- Smart synchronous scraping (scrape only when needed)
- Dynamic Practo scraper (no hardcoded cities/specialties)
- Cost estimation engine with tier-based pricing
- Clinical pathway mapping (ICD-10 / SNOMED)
- Hospital ranking algorithm (specialty match, rating, proximity, accreditation, affordability)
- Loan EMI calculator
- Hospital comparison tool
- Responsible AI disclaimers
- Top Doctors tab with clickable contacts/maps
- Hospital cards with address, phone, website links

---

## 🚀 Phase 1: Interactive Hospital Map View — *No Data Needed*
Render all filtered hospitals on a Leaflet.js map with color-coded pins.

| What I Build | Your Part |
|---|---|
| New `MapTab` component with Leaflet.js | Nothing — lat/lng already scraped |
| Color-coded pins (green=budget, blue=mid, gold=premium) | |
| Click pin → show hospital mini-card | |

---

## 🚀 Phase 2: Emergency Mode — *No Data Needed*
If user types "emergency/accident/urgent", bypass cost logic and sort by nearest hospital.

| What I Build | Your Part |
|---|---|
| Emergency detection in LLM parser | Nothing |
| Red banner UI with nearest hospital + call button | |
| Distance-only sorting, skip cost calculations | |

---

## 🚀 Phase 3: Treatment Timeline Visualizer — *No Data Needed*
Visual step-by-step journey: Tests → Admission → Surgery → ICU → Recovery → Discharge.

| What I Build | Your Part |
|---|---|
| Horizontal timeline component in ResultsPage | Nothing — data in config_data.py |
| Cost per phase breakdown | |
| Animated progression with day counts | |

---

## 🚀 Phase 4: PDF Report Generator — *No Data Needed*
One-click "Download Report" → professional PDF with hospital comparison, costs, loan EMI, clinical pathway.

| What I Build | Your Part |
|---|---|
| PDF generation using jsPDF/html2canvas | Nothing |
| Report template with branding | |
| Download button in UI | |

---

## 🚀 Phase 5: NLP "Vibe Check" Review Decoder — *No Data Needed*
Feed scraped Google reviews through Groq LLM to extract Patient Experience Scores.

| What I Build | Your Part |
|---|---|
| `sentiment_engine.py` with Groq batch processing | Nothing — reviews already scraped |
| 4-axis scoring: Cleanliness, Wait Time, Doctor Empathy, Billing Transparency | |
| Radar chart or badge cluster on hospital cards | |

---

## 🏛️ Phase 6: Government Scheme Integration (PM-JAY / CGHS) — *Needs Your Data*
Show patients which hospitals accept Ayushman Bharat and what procedures are subsidized to ₹0.

| What I Build | Your Part |
|---|---|
| Database schema for `accepts_pmjay`, `subsidized_procedures` | Download datasets (see below) |
| Cost engine override for subsidized procedures | |
| Green "PM-JAY Covered" badge on hospital cards | |
| Filter toggle: "Show only government scheme hospitals" | |

---

## 💰 Phase 7: Official Poonawalla Fincorp Loan Integration — *Needs Your Data*
Replace generic EMI logic with official Poonawalla Fincorp medical loan rates, tenure options, and eligibility criteria.

| What I Build | Your Part |
|---|---|
| Updated `estimate_loan()` with official rate slabs | Get official rate card (see below) |
| Eligibility checker (income, age, credit score) | |
| Interactive EMI calculator with slider UI | |
| "Apply Now" redirect link to Poonawalla portal | |

---

## 🤖 Phase 8: "Ask the AI" Second-Opinion Chat — *No Data Needed*
Contextual AI chat that knows what the user is currently viewing.

| What I Build | Your Part |
|---|---|
| Floating `ChatWidget.js` on Results page | Nothing |
| Context injection (current hospital, cost, procedure) into LLM prompt | |
| Medical disclaimer guardrails | |

---

## 🌐 Phase 9: Multi-Language Support — *No Data Needed*
Hindi/Marathi toggle for Tier 2/3 city accessibility.

| What I Build | Your Part |
|---|---|
| i18n framework with translated UI labels | Nothing |
| Groq prompt modification for Hindi explanations | |
| Language selector in header | |

---

# 📋 Datasets You Need to Download

> [!IMPORTANT]
> Place all downloaded files into `backend/data/` folder. I will build ingestion scripts for each.

### 1. Ayushman Bharat (PM-JAY) Empanelled Hospitals
- **Source:** [pmjay.gov.in](https://pmjay.gov.in/hospital) → "Find Hospital" → Select State → Download/Export
- **Alternative:** [NHA Hospital Search Portal](https://hospitals.pmjay.gov.in/Search/empanlogin.htm)
- **What to get:** Hospital Name, City, State, Empanelment Status, Specialties Covered
- **Format:** CSV or Excel. Search for your target cities: **Pune, Nagpur, Mumbai, Delhi, Bangalore**
- **Save as:** `backend/data/pmjay_hospitals.csv`

### 2. CGHS Procedure Rate Schedule
- **Source:** [cghs.gov.in](https://cghs.gov.in/) → Circulars → "Revised CGHS Package Rates"
- **Alternative:** Search Google for "CGHS rate list 2024 PDF" — multiple govt circulars available
- **What to get:** Procedure Name, Package Rate (₹), Category, Specialty
- **Format:** PDF or Excel (I can parse either)
- **Save as:** `backend/data/cghs_rates.csv` or `backend/data/cghs_rates.pdf`

### 3. Poonawalla Fincorp Medical Loan Rate Card
- **Source:** [poonawallafincorp.com](https://www.poonawallafincorp.com/medical-loan.php) → Product page
- **What to get:** Interest rate range (%), Tenure options (months), Minimum/Maximum loan amount, Processing fee %, Eligibility criteria (min income, age range)
- **Format:** Just note down the numbers from their website, or screenshot the rate table
- **Save as:** `backend/data/poonawalla_rates.json` (I'll give you the exact JSON structure)

### 4. (Optional) State-wise Government Hospital Directory
- **Source:** [NHM State Health Society websites](https://nhm.gov.in/) or respective state health department portals
- **What to get:** Government hospital names, addresses, bed counts per city
- **Save as:** `backend/data/govt_hospitals.csv`

---

# Execution Order

```
NOW (I start immediately — no data needed):
  → Phase 1: Map View
  → Phase 2: Emergency Mode  
  → Phase 3: Treatment Timeline
  → Phase 4: PDF Report
  → Phase 5: NLP Vibe Check

WHEN YOU PROVIDE DATA:
  → Phase 6: PM-JAY / CGHS Integration
  → Phase 7: Poonawalla Fincorp Official Rates

FINAL POLISH:
  → Phase 8: AI Chat Widget
  → Phase 9: Multi-Language
```
