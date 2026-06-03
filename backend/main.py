from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import json

from database import init_db, get_all_cities, get_all_procedures
from llm import parse_query, generate_explanation, chat_response
from ranking import rank_hospitals, get_doctors_for_hospital, get_independent_specialists
from cost_engine import estimate_cost, estimate_loan
from config_data import CLINICAL_PATHWAYS, PROCEDURE_COSTS
from clinical_rag import initialize_clinical_rag

app = FastAPI(title="Healthcare Navigator API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize DB on startup
@app.on_event("startup")
def startup():
    initialize_clinical_rag()
    init_db()
    print("Healthcare Navigator API started.")


# ── Models ──────────────────────────────────────────────
class SearchRequest(BaseModel):
    query: str
    user_lat: Optional[float] = None
    user_lng: Optional[float] = None
    # Optional structured inputs (from advanced search)
    age: Optional[int] = None
    gender: Optional[str] = None
    comorbidities: Optional[List[str]] = None
    budget_lakhs: Optional[float] = None

class ChatRequest(BaseModel):
    messages: list
    context: Optional[dict] = None

class CompareRequest(BaseModel):
    hospital_ids: List[int]
    procedure: str
    city: str
    age: Optional[int] = None
    comorbidities: Optional[List[str]] = None


# ── Responsible AI Metadata ─────────────────────────────
RESPONSIBLE_AI = {
    "disclaimer": "MediGuide provides decision support only. This is NOT medical advice. Always consult a qualified healthcare professional for diagnosis and treatment decisions.",
    "data_sources": [
        "CGHS (Central Government Health Scheme) rate schedules",
        "NABH accreditation database",
        "Publicly available hospital information",
        "OpenStreetMap geographic data",
        "Synthetic cost benchmarks based on market research"
    ],
    "limitations": [
        "Cost estimates are indicative ranges, not guarantees",
        "Hospital ratings are based on publicly available data",
        "Comorbidity adjustments use population-level averages",
        "Actual costs may vary based on individual clinical circumstances"
    ],
    "ethical_boundaries": [
        "No diagnostic claims are made",
        "No specific treatment recommendations — decision support only",
        "All confidence scores reflect model uncertainty honestly",
        "Users are advised to verify information independently"
    ]
}


# ── Main search endpoint ─────────────────────────────────
@app.post("/api/search")
async def search(req: SearchRequest):
    """
    Main endpoint: takes natural language query, returns
    ranked hospitals + doctors + cost estimate + loan options + clinical pathway.
    """
    # Step 1: Parse query with LLM (or fallback)
    parsed = parse_query(req.query)
    if not parsed["success"] or not parsed["data"]:
        raise HTTPException(status_code=422, detail="Could not understand your query. Please try rephrasing.")
    
    intent = parsed["data"]

    # Override with structured inputs if provided
    city = intent.get("city") or "Pune"
    specialty = intent.get("specialty") or "cardiology"
    procedure = intent.get("procedure") or "angioplasty"
    budget_lakhs = req.budget_lakhs or intent.get("budget_lakhs")
    age = req.age or intent.get("age")
    comorbidities = req.comorbidities or intent.get("comorbidities") or []
    hospital_preference = intent.get("hospital_preference") or "any"
    gender = req.gender or intent.get("gender")
    
    # Step 2: Build clinical pathway
    clinical_pathway = intent.get("clinical_pathway", None)
    procedure_info = PROCEDURE_COSTS.get(procedure, {})
    
    pathway_data = {
        "user_query": req.query,
        "extracted_symptoms": intent.get("symptoms", []),
        "mapped_condition": intent.get("condition", ""),
        "recommended_procedure": procedure,
        "procedure_description": procedure_info.get("description", ""),
        "icd10_code": procedure_info.get("icd10", ""),
        "snomed_ct_code": procedure_info.get("snomed", ""),
        "specialty": specialty,
        "clinical_reasoning": intent.get("clinical_reasoning", ""),
        "mapping_confidence": intent.get("confidence", 0),
        "parse_mode": intent.get("parse_mode", "unknown"),
    }
    
    # Merge enriched pathway data if available
    if clinical_pathway:
        pathway_data["matched_pathway"] = clinical_pathway
    
    # Step 3: Get cost estimate for ranking context
    tiers_to_try = ["premium", "mid", "budget"] if hospital_preference == "any" else [hospital_preference]
    
    cost_tier = tiers_to_try[1] if len(tiers_to_try) > 1 else tiers_to_try[0]
    cost = estimate_cost(procedure, city, cost_tier, age, comorbidities)
    
    if "error" in cost:
        procedure = "angioplasty"
        cost = estimate_cost(procedure, city, cost_tier, age, comorbidities)
    
    procedure_cost_mid = cost.get("total_low_inr", 150000)
    
    # Step 4: Rank hospitals
    ranked = rank_hospitals(
        city=city,
        specialty=specialty,
        budget_lakhs=budget_lakhs,
        user_lat=req.user_lat,
        user_lng=req.user_lng,
        procedure_cost_mid=procedure_cost_mid,
        limit=15
    )
    
    if not ranked:
        # Prevent wasting credits: Only scrape if NO hospitals were found.
        import subprocess
        print(f"🚀 No hospitals found in {city} for {specialty}. Triggering synchronous web scraper...")
        
        try:
            subprocess.run(
                f"python scrapers/apify_scraper.py --cities \"{city}\" --queries \"{specialty} hospital\" && python scrapers/practo_scraper.py --cities \"{city}\" --specialties \"{specialty}\" --limit 30 && python data_loader.py",
                shell=True,
                check=True
            )
            
            # Re-fetch everything after scrapping
            ranked = rank_hospitals(
                city=city,
                specialty=specialty,
                budget_lakhs=budget_lakhs,
                user_lat=req.user_lat,
                user_lng=req.user_lng,
                procedure_cost_mid=procedure_cost_mid,
                limit=15
            )
        except subprocess.CalledProcessError as e:
            print(f"❌ Scraping failed: {e}")
            
        if not ranked:
            raise HTTPException(
                status_code=404, 
                detail=f"Data for {city} is currently empty and live-scraping failed or yielded no results. Please try another query."
            )
    
    # Step 5: Format hospitals
    hospitals_with_doctors = []
    for h in ranked[:15]:
        h_copy = dict(h)
        if isinstance(h_copy.get("specialties"), str):
            h_copy["specialties"] = json.loads(h_copy["specialties"])
        hospitals_with_doctors.append(h_copy)
    
    # Step 6: Generate cost estimates per tier
    cost_estimates = {}
    for tier in ["premium", "mid", "budget"]:
        c = estimate_cost(procedure, city, tier, age, comorbidities)
        if "error" not in c:
            cost_estimates[tier] = c
    
    primary_cost = cost_estimates.get(cost_tier, cost_estimates.get("mid", cost))
    
    # Step 7: Loan calculation
    loan = estimate_loan(primary_cost["total_low_inr"], primary_cost["total_high_inr"])
    
    # Step 8: Get independent specialists
    independent_specialists = get_independent_specialists(city, specialty, limit=30)
    
    # Step 9: Build response
    results = {
        "query": req.query,
        "intent": intent,
        "city": city,
        "specialty": specialty,
        "procedure": procedure,
        "comorbidities": comorbidities,
        "age": age,
        "gender": gender,
        "clinical_pathway": pathway_data,
        "hospitals": hospitals_with_doctors,
        "independent_specialists": independent_specialists,
        "cost_estimate": primary_cost,
        "cost_by_tier": cost_estimates,
        "loan": loan,
        "responsible_ai": RESPONSIBLE_AI,
    }
    
    # Step 10: Generate LLM explanation
    explanation = generate_explanation(req.query, results)
    results["explanation"] = explanation
    
    return results


# ── Compare endpoint ─────────────────────────────────────
@app.post("/api/compare")
async def compare(req: CompareRequest):
    """Compare 2-3 hospitals side-by-side with cost estimates."""
    from database import get_connection
    
    conn = get_connection()
    cur = conn.cursor()
    
    hospitals = []
    for hid in req.hospital_ids[:3]:  # max 3
        cur.execute("SELECT * FROM hospitals WHERE id = %s", (hid,))
        columns = [col.name for col in cur.description]
        row = cur.fetchone()
        if row:
            h = dict(zip(columns, row))
            h["specialties"] = json.loads(h["specialties"]) if isinstance(h.get("specialties"), str) else h.get("specialties", [])
            h["review_highlights"] = json.loads(h["review_highlights"]) if isinstance(h.get("review_highlights"), str) else h.get("review_highlights", [])
            
            # Get doctors
            doctors = get_doctors_for_hospital(hid, "")
            h["doctors"] = doctors
            
            # Get cost for this hospital's tier
            cost = estimate_cost(req.procedure, req.city, h.get("tier", "mid"), req.age, req.comorbidities or [])
            h["cost_estimate"] = cost if "error" not in cost else None
            
            hospitals.append(h)
    
    cur.close()
    conn.close()
    
    if not hospitals:
        raise HTTPException(status_code=404, detail="No matching hospitals found")
    
    return {"hospitals": hospitals, "procedure": req.procedure, "city": req.city}


# ── Chat endpoint ────────────────────────────────────────
@app.post("/api/chat")
async def chat(req: ChatRequest):
    """General conversational endpoint for follow-up questions."""
    response = chat_response(req.messages)
    return {"response": response}


# ── Utility endpoints ────────────────────────────────────
@app.get("/api/cities")
def get_cities():
    return {"cities": get_all_cities()}

@app.get("/api/procedures")
def get_procedures():
    return {"procedures": get_all_procedures()}

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Healthcare Navigator API"}

@app.get("/api/pathways")
def get_pathways():
    """Return available clinical pathway mappings for transparency."""
    return {
        "pathways": {
            key: {
                "symptoms": p["symptoms"],
                "condition": p["condition"],
                "icd10": p["icd10"],
                "snomed_ct": p["snomed"],
                "procedures": p["possible_procedures"],
                "specialty": p["specialty"]
            }
            for key, p in CLINICAL_PATHWAYS.items()
        }
    }
