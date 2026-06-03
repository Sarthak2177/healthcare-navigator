import json
import math
from typing import Optional
from database import get_connection, get_city_multiplier

# Ranking weights - transparent and explainable
WEIGHTS = {
    "specialty_match": 0.30,
    "rating": 0.25,
    "proximity": 0.20,
    "accreditation": 0.15,
    "affordability": 0.10,
}

def haversine_km(lat1, lng1, lat2, lng2) -> float:
    """Calculate distance between two coordinates in km."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    return R * 2 * math.asin(math.sqrt(a))

def specialty_match_score(hospital_specialties: list, required_specialty: str) -> float:
    """Score 0-1 based on whether hospital has the required specialty."""
    req_lower = required_specialty.lower()
    hosp_lower = [s.lower() for s in hospital_specialties]
    if req_lower in hosp_lower:
        return 1.0
    # Partial matches
    related = {
        "cardiology": ["cardiac_surgery"],
        "cardiac_surgery": ["cardiology"],
        "orthopedics": ["sports_medicine", "joint_replacement"],
        "oncology": ["radiation_oncology", "surgical_oncology"],
        "gastroenterology": ["general_surgery"],
        "general_surgery": ["gastroenterology"],
    }
    for rel in related.get(req_lower, []):
        if rel in hosp_lower:
            return 0.6
    return 0.0

def normalize(value, min_val, max_val) -> float:
    """Normalize to 0-1 range."""
    if max_val == min_val:
        return 0.5
    return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))

def affordability_score(hospital_tier: str, budget_lakhs: Optional[float], procedure_cost_mid: int) -> float:
    """Score hospitals based on budget fit."""
    if budget_lakhs is None:
        # No budget constraint - slight preference for value
        return {"premium": 0.5, "mid": 0.8, "budget": 0.9}.get(hospital_tier, 0.5)
    
    budget_inr = budget_lakhs * 100000
    city_mult = 1.0  # already applied elsewhere
    
    tier_costs = {
        "premium": procedure_cost_mid * 1.8,
        "mid": procedure_cost_mid * 1.2,
        "budget": procedure_cost_mid * 0.85,
    }
    estimated = tier_costs.get(hospital_tier, procedure_cost_mid)
    
    if estimated <= budget_inr * 0.8:
        return 1.0  # well within budget
    elif estimated <= budget_inr:
        return 0.7  # within budget
    elif estimated <= budget_inr * 1.2:
        return 0.3  # slightly over
    else:
        return 0.0  # way over budget

def rank_hospitals(
    city: str,
    specialty: str,
    budget_lakhs: Optional[float] = None,
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    procedure_cost_mid: int = 150000,
    limit: int = 5
) -> list[dict]:
    """
    Rank hospitals using weighted scoring model.
    Returns list of ranked hospitals with scores and score breakdown.
    """
    conn = get_connection()
    cur = conn.cursor()
    
    # Get hospitals in city
    cur.execute(
        "SELECT * FROM hospitals WHERE LOWER(city) = LOWER(%s)", (city,)
    )
    columns = [col.name for col in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    cur.close()
    conn.close()
    
    if not rows:
        return []
    
    hospitals = rows
    for h in hospitals:
        h["specialties"] = json.loads(h["specialties"])
    
    # Use city center as default user location if not provided
    city_centers = {
        "mumbai": (19.0760, 72.8777),
        "pune": (18.5204, 73.8567),
        "delhi": (28.6139, 77.2090),
        "bangalore": (12.9716, 77.5946),
        "nagpur": (21.1458, 79.0882),
    }
    if user_lat is None:
        center = city_centers.get(city.lower(), (20.5937, 78.9629))
        user_lat, user_lng = center
    
    # Compute distances
    for h in hospitals:
        h["distance_km"] = haversine_km(user_lat, user_lng, h["lat"], h["lng"])
    
    max_dist = max(h["distance_km"] for h in hospitals) or 1
    
    scored = []
    for h in hospitals:
        spec_score = specialty_match_score(h["specialties"], specialty)
        if spec_score == 0.0:
            continue  # skip hospitals without relevant specialty
        
        rating_score = normalize(h["rating"], 3.0, 5.0)
        prox_score = 1.0 - normalize(h["distance_km"], 0, max_dist)
        accred_score = 1.0 if h["nabh"] else 0.3
        afford_score = affordability_score(h["tier"], budget_lakhs, procedure_cost_mid)
        
        total = (
            WEIGHTS["specialty_match"] * spec_score +
            WEIGHTS["rating"] * rating_score +
            WEIGHTS["proximity"] * prox_score +
            WEIGHTS["accreditation"] * accred_score +
            WEIGHTS["affordability"] * afford_score
        )
        
        scored.append({
            **h,
            "score": round(total * 100, 1),
            "score_breakdown": {
                "specialty_match": round(spec_score * 100),
                "rating": round(rating_score * 100),
                "proximity": round(prox_score * 100),
                "accreditation": round(accred_score * 100),
                "affordability": round(afford_score * 100),
            },
            "distance_km": round(h["distance_km"], 1),
            "procedure_volume": h.get("procedure_volume", 0),
            "sentiment_score": h.get("sentiment_score", 0.0),
            "review_highlights": json.loads(h["review_highlights"]) if isinstance(h.get("review_highlights"), str) else h.get("review_highlights", []),
        })
    
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:limit]


def get_doctors_for_hospital(hospital_id: int, specialty: str) -> list[dict]:
    """Get and rank doctors for a given hospital and specialty."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM doctors WHERE hospital_id = %s AND specialty = %s",
        (hospital_id, specialty)
    )
    columns = [col.name for col in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    
    if not rows:
        # Try any doctor in that hospital
        cur.execute(
            "SELECT * FROM doctors WHERE hospital_id = %s", (hospital_id,)
        )
        columns = [col.name for col in cur.description]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    cur.close()
    conn.close()
    
    doctors = []
    for d in rows:
        d["procedures"] = json.loads(d["procedures"])
        doctors.append(d)
    
    doctors.sort(key=lambda x: (x["rating"], x["experience_years"]), reverse=True)
    return doctors[:3]


def get_independent_specialists(city: str, specialty: str, limit: int = 15) -> list[dict]:
    """Get top doctors for a given city and specialty."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT d.*, h.name as h_name 
        FROM doctors d 
        LEFT JOIN hospitals h ON d.hospital_id = h.id 
        WHERE (LOWER(d.city) = LOWER(%s) OR LOWER(h.city) = LOWER(%s))
        AND LOWER(d.specialty) = LOWER(%s)
        """,
        (city, city, specialty)
    )
    columns = [col.name for col in cur.description]
    rows = [dict(zip(columns, row)) for row in cur.fetchall()]
    
    if not rows:
        # Fallback to any specialist in the city
        cur.execute(
            """
            SELECT d.*, h.name as h_name 
            FROM doctors d 
            LEFT JOIN hospitals h ON d.hospital_id = h.id 
            WHERE (LOWER(d.city) = LOWER(%s) OR LOWER(h.city) = LOWER(%s))
            """,
            (city, city)
        )
        columns = [col.name for col in cur.description]
        rows = [dict(zip(columns, row)) for row in cur.fetchall()]
        
    cur.close()
    conn.close()
    
    doctors = []
    for d in rows:
        if isinstance(d.get("procedures"), str):
            try:
                d["procedures"] = json.loads(d["procedures"])
            except json.JSONDecodeError:
                d["procedures"] = []
        doctors.append(d)
    
    doctors.sort(key=lambda x: (x.get("rating", 0.0) or 0.0, x.get("experience_years", 0) or 0), reverse=True)
    return doctors[:limit]
