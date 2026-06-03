<div align="center">
  <h1>🏥 MediGuide</h1>
  <p><b>AI-Powered Healthcare Navigator & Cost Estimator</b></p>
  
  [![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
  [![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://reactjs.org/)
  [![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)
  [![Groq](https://img.shields.io/badge/Groq_LLaMA_3-F55036?style=for-the-badge)](https://groq.com/)
</div>

<br />

> **Problem Statement 4B** | Built with FastAPI + React + Groq (LLaMA 3) + SQLite

---

## 📑 Table of Contents

- [Project Structure](#-project-structure)
- [AI/ML Features](#-aiml-features)
- [Setup & Installation](#-setup--installation)
  - [Backend Setup](#1-backend-setup)
  - [Frontend Setup](#2-frontend-setup)
- [API Endpoints](#-api-endpoints)
- [Data Sources](#-data-sources)
- [Key Differentiators](#-key-differentiators)

---

## 📂 Project Structure

```text
healthcare-navigator/
├── backend/
│   ├── main.py              # FastAPI app + all routes
│   ├── llm.py               # Groq LLM — NLU, explanation, chat
│   ├── ranking.py           # Hospital ranking engine (weighted scoring)
│   ├── cost_engine.py       # Cost estimation + comorbidity adjustment + loan EMI
│   ├── database.py          # SQLite setup + queries
│   ├── config_data.py       # Clinical pathways, procedure costs, city multipliers
│   ├── .env.example         # Example environment variables
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/                 # React source code (Pages, Components)
│   ├── public/              # Static assets
│   ├── package.json         # Node dependencies
│   └── tailwind.config.js   # Tailwind CSS configuration
└── README.md
```

---

## 🤖 AI/ML Features

| Module | Description | Technology |
|--------|-------------|------------|
| **NLU** | Parses queries (e.g. "chest pain in Pune under 3L, diabetic") into structured JSON | **Groq LLaMA 3** (structured prompt) |
| **Hospital Ranking** | Scores hospitals on 5 dimensions | **Weighted scoring model** (sklearn-style) |
| **Cost Estimation** | Estimates ₹ range with component breakdown | **CGHS anchored formula** + multipliers |
| **Comorbidity Adjustment**| Raises cost/risk if patient has diabetes, BP etc. | **Bayesian factor multiplication** |
| **Explanation** | Generates plain English summary of results | **Groq LLaMA 3** |
| **Chat** | Answers follow-up questions | **Groq LLaMA 3** with context |

---

## 🚀 Setup & Installation

### 1. Backend Setup

1. **Navigate to the backend folder & install dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Environment Variables:**
   Copy the example environment file and add your credentials:
   ```bash
   cp .env.example .env
   ```
   Add your keys to the new `.env` file:
   - `GROQ_API_KEY`: Get your free key from [Groq Console](https://console.groq.com)
   - `APIFY_API_TOKEN`: Your Apify token
   - `DATABASE_URL`: Your PostgreSQL URL (or use SQLite as default)

3. **Start the server:**
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   > The API will be live at `http://localhost:8000`

### 2. Frontend Setup

1. **Navigate to the frontend folder & install dependencies:**
   ```bash
   cd frontend
   npm install
   ```

2. **Start the frontend:**
   ```bash
   npm start
   ```
   > The app opens at `http://localhost:3000`. The frontend automatically proxies all `/api/*` requests to the backend.

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/search` | Main search — takes query, returns hospitals + cost + loan |
| `POST` | `/api/chat` | Chat assistant for follow-up questions |
| `GET`  | `/api/cities` | List of available cities |
| `GET`  | `/api/procedures` | List of available procedures |
| `GET`  | `/api/health` | Health check |

### Example Search Request
```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "knee replacement in Pune, patient has diabetes, budget 3 lakhs"}'
```

---

## 📊 Data Sources

- **Hospital data**: Based on real hospitals with NABH accreditation status.
- **Procedure costs**: Anchored to **CGHS** (Central Government Health Scheme) official rate schedules.
- **City multipliers**: Based on healthcare cost index across Indian cities.
- **Comorbidity factors**: Based on clinical literature on comorbidity impact on surgical outcomes.
- **Doctor profiles**: Realistic profiles based on publicly available specialist data.

---

## ⭐ Key Differentiators

1. **Comorbidity-aware cost adjustment** — Realistically shifts cost estimates based on conditions like diabetes or hypertension.
2. **Transparent ranking** — Shows exactly why a hospital scored what it did across 5 dimensions.
3. **CGHS-anchored pricing** — Costs are tied to official government rates.
4. **Loan integration** — Full NBFC loop closed: find hospital → estimate cost → get EMI options.
5. **Confidence scoring** — Every estimate includes a confidence score and explanation of uncertainty.
6. **Responsible AI** — Clear disclaimers, decision-support framing, and no diagnostic claims.
