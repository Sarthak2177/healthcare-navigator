# MediGuide — AI-Powered Healthcare Navigator & Cost Estimator

> Problem Statement 4B | Built with FastAPI + React + Groq (LLaMA 3) + SQLite

---

## Project Structure

```
healthcare-navigator/
├── backend/
│   ├── main.py              # FastAPI app + all routes
│   ├── llm.py               # Groq LLM — NLU, explanation, chat
│   ├── ranking.py           # Hospital ranking engine (weighted scoring)
│   ├── cost_engine.py       # Cost estimation + comorbidity adjustment + loan EMI
│   ├── database.py          # SQLite setup + queries
│   ├── config_data.py       # Clinical pathways, procedure costs, city/tier multipliers
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.js
│   │   ├── pages/
│   │   │   ├── SearchPage.js    # Landing + search input
│   │   │   └── ResultsPage.js   # Results with tabs
│   │   └── components/
│   │       ├── CostCard.js      # Cost breakdown + SHAP drivers
│   │       ├── LoanCard.js      # EMI options
│   │       └── ChatWidget.js    # Floating chat assistant
│   ├── public/index.html
│   ├── package.json
│   └── tailwind.config.js
└── README.md
```

---

## What AI/ML Does in This Project

| Module | What | How |
|--------|------|-----|
| **NLU** | Parses "chest pain in Pune under 3L, diabetic" into structured JSON | Groq LLaMA 3 with structured prompt |
| **Hospital Ranking** | Scores hospitals on 5 dimensions | Weighted scoring model (sklearn-style) |
| **Cost Estimation** | Estimates ₹ range with component breakdown | CGHS anchored formula + multipliers |
| **Comorbidity Adjustment** | Raises cost/risk if patient has diabetes, BP etc. | Bayesian factor multiplication |
| **Explanation** | Generates plain English summary of results | Groq LLaMA 3 |
| **Chat** | Answers follow-up questions | Groq LLaMA 3 with context |

---

## Setup — Backend

### 1. Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Set your Groq API key

Get your free key from https://console.groq.com

```bash
# Mac/Linux
export GROQ_API_KEY=your_key_here

# Windows
set GROQ_API_KEY=your_key_here
```

Or create a `.env` file in the backend folder:
```
GROQ_API_KEY=your_key_here
```

### 3. Start the backend server

```bash
cd backend
uvicorn main:app --reload --port 8000
```

The API will be live at http://localhost:8000

Test it:
```bash
curl http://localhost:8000/api/health
```

---

## Setup — Frontend

### 1. Install Node dependencies

```bash
cd frontend
npm install
```

### 2. Start the frontend

```bash
npm start
```

The app opens at http://localhost:3000

The frontend proxies all `/api/*` requests to the backend at port 8000 automatically.

---

## API Endpoints

| Method | Endpoint | What it does |
|--------|----------|-------------|
| POST | `/api/search` | Main search — takes query, returns hospitals + cost + loan |
| POST | `/api/chat` | Chat assistant for follow-up questions |
| GET | `/api/cities` | List of available cities |
| GET | `/api/procedures` | List of available procedures |
| GET | `/api/health` | Health check |

### Example search request

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "knee replacement in Pune, patient has diabetes, budget 3 lakhs"}'
```

---

## Example Queries to Demo

```
Knee replacement surgery in Pune under 3 lakhs
Best heart hospital in Mumbai for bypass surgery
Cancer treatment in Delhi, patient has diabetes and hypertension  
Angioplasty near Nagpur, 65 year old with heart disease
Spine surgery in Bangalore, budget 4 lakhs
Affordable laparoscopy in Pune
```

---

## Data Sources

- **Hospital data**: Based on real hospitals with NABH accreditation status
- **Procedure costs**: Anchored to CGHS (Central Government Health Scheme) official rate schedules
- **City multipliers**: Based on healthcare cost index across Indian cities
- **Comorbidity factors**: Based on clinical literature on comorbidity impact on surgical outcomes
- **Doctor profiles**: Realistic profiles based on publicly available specialist data

---

## Key Differentiators (Judging Criteria)

1. **Comorbidity-aware cost adjustment** — diabetes, hypertension, heart disease all shift cost estimates realistically
2. **Transparent ranking** — every hospital shows exactly why it scored what it did (5 dimension breakdown)
3. **CGHS-anchored pricing** — costs are tied to official government rates, not made up
4. **Loan integration** — full NBFC loop closed: find hospital → estimate cost → get EMI options
5. **Confidence scoring** — every estimate comes with a confidence score and explanation of uncertainty
6. **Responsible AI** — disclaimers, decision-support framing, no diagnosis claims

---

## Extending the Project

### Add real Practo scraping
```bash
pip install beautifulsoup4 requests
# Run scraper for more doctor/hospital data
python scrapers/practo_scraper.py --city Pune --specialty cardiology
```

### Add sentiment analysis on reviews
```bash
pip install transformers torch
# Uses cardiffnlp/twitter-roberta-base-sentiment from HuggingFace
```

### Add Google Places API for real ratings
```bash
# Set GOOGLE_PLACES_API_KEY in .env
# Enriches hospital data with live ratings and reviews
```
