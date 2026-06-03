import os
import json
import re
from dotenv import load_dotenv
from config_data import CLINICAL_PATHWAYS, CITY_MULTIPLIERS, COMORBIDITY_ADJUSTMENTS

load_dotenv()

# ── Safely initialize Groq client ────────────────────────
_groq_client = None
MODEL = "llama-3.3-70b-versatile"

def _get_groq_client():
    """Lazily initialize Groq client — returns None if key missing."""
    global _groq_client
    if _groq_client is not None:
        return _groq_client
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key or api_key == "your_groq_api_key_here":
        print("⚠ Groq API key not set — using rule-based parser only")
        return None
    try:
        from groq import Groq
        _groq_client = Groq(api_key=api_key)
        return _groq_client
    except Exception as e:
        print(f"⚠ Groq init failed: {e} — using rule-based parser")
        return None


SYSTEM_PROMPT = """You are a medical query parser for an Indian healthcare navigation system.
Your job is to extract structured information from user queries about medical conditions, procedures, and hospital preferences.

Always respond with valid JSON only. No markdown, no explanation, just JSON.

Extract:
- symptoms: list of symptoms mentioned by the user (strings)
- condition: the medical condition (string, use clinical name like "Coronary Artery Disease", "Knee Osteoarthritis" etc)
- procedure: the specific procedure needed if mentioned (string, lowercase with underscores: angioplasty/bypass_surgery/knee_replacement/hip_replacement/chemotherapy/angiography/spine_surgery/laparoscopy/dialysis/cataract_surgery/appendectomy/cholecystectomy/hernia_repair/cesarean_section)
- specialty: medical specialty needed (cardiology/orthopedics/oncology/neurology/nephrology/gastroenterology/general_surgery/gynecology/ophthalmology/pulmonology/urology)
- city: city name if mentioned (capitalize first letter)
- budget_lakhs: budget in lakhs INR if mentioned (number), null if not mentioned
- age: patient age if mentioned (number), null if not
- gender: "male" / "female" / null
- comorbidities: list of conditions like ["diabetes", "hypertension", "heart_disease", "obesity", "kidney_disease", "copd", "cancer", "asthma", "liver_disease", "thyroid_disorder"] - only include if explicitly mentioned
- urgency: "emergency" / "planned" / "unclear"
- hospital_preference: "premium" / "mid" / "budget" / "any"
- confidence: your confidence in the mapping 0.0 to 1.0
- clinical_reasoning: brief 1-line explanation of why you mapped to this condition/procedure

Examples:
Query: "chest pain while walking, need heart specialist in Pune under 3 lakhs"
Response: {"symptoms": ["chest pain while walking"], "condition": "Coronary Artery Disease", "procedure": "angioplasty", "specialty": "cardiology", "city": "Pune", "budget_lakhs": 3, "age": null, "gender": null, "comorbidities": [], "urgency": "planned", "hospital_preference": "any", "confidence": 0.82, "clinical_reasoning": "Exertional chest pain suggests CAD; angioplasty is a common intervention"}

Query: "knee replacement surgery for my 65 year old father who has diabetes, in Mumbai"
Response: {"symptoms": ["knee pain"], "condition": "Knee Osteoarthritis", "procedure": "knee_replacement", "specialty": "orthopedics", "city": "Mumbai", "budget_lakhs": null, "age": 65, "gender": "male", "comorbidities": ["diabetes"], "urgency": "planned", "hospital_preference": "any", "confidence": 0.95, "clinical_reasoning": "Patient explicitly requested knee replacement, likely end-stage knee OA"}

Query: "best cancer hospital in Delhi affordable"
Response: {"symptoms": [], "condition": "Malignant Neoplasm", "procedure": "chemotherapy", "specialty": "oncology", "city": "Delhi", "budget_lakhs": null, "age": null, "gender": null, "comorbidities": [], "urgency": "planned", "hospital_preference": "budget", "confidence": 0.75, "clinical_reasoning": "Cancer type unspecified — defaulting to chemotherapy as most common initial treatment"}
"""


# ── Rule-Based Fallback Parser ────────────────────────────

def rule_based_parse(user_query: str) -> dict:
    """
    Parse user query using keyword matching when LLM is unavailable.
    Scans for cities, symptoms, procedures, comorbidities, age, budget, gender.
    """
    query_lower = user_query.lower()

    # Extract city
    city = None
    for city_name in CITY_MULTIPLIERS.keys():
        if city_name.lower() in query_lower:
            city = city_name
            break

    # Extract age
    age = None
    age_match = re.search(r'(\d{1,3})\s*(?:year|yr|y\.?o|aged?)', query_lower)
    if age_match:
        age_val = int(age_match.group(1))
        if 1 <= age_val <= 120:
            age = age_val

    # Extract budget
    budget_lakhs = None
    budget_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:lakh|lac|l\b)', query_lower)
    if budget_match:
        budget_lakhs = float(budget_match.group(1))
    else:
        budget_match = re.search(r'(?:budget|under|below|within|less than)\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:lakh|lac|l\b)', query_lower)
        if budget_match:
            budget_lakhs = float(budget_match.group(1))

    # Extract gender
    gender = None
    if any(w in query_lower for w in ["mother", "wife", "sister", "daughter", "woman", "female", "her ", "she "]):
        gender = "female"
    elif any(w in query_lower for w in ["father", "husband", "brother", "son", "man", "male", "his ", "he "]):
        gender = "male"

    # Extract comorbidities
    comorbidities = []
    for c_name in COMORBIDITY_ADJUSTMENTS.keys():
        c_display = c_name.replace("_", " ")
        if c_display in query_lower or c_name in query_lower:
            comorbidities.append(c_name)
    # Common aliases
    comorbidity_aliases = {
        "diabetic": "diabetes", "sugar": "diabetes", "bp": "hypertension",
        "blood pressure": "hypertension", "heart problem": "heart_disease",
        "cardiac": "heart_disease", "overweight": "obesity", "fat": "obesity",
        "kidney problem": "kidney_disease", "renal": "kidney_disease",
        "breathing": "copd", "asthmatic": "asthma",
        "liver problem": "liver_disease", "hepatitis": "liver_disease",
        "thyroid": "thyroid_disorder",
    }
    for alias, actual in comorbidity_aliases.items():
        if alias in query_lower and actual not in comorbidities:
            comorbidities.append(actual)

    # Hospital preference
    hospital_preference = "any"
    if any(w in query_lower for w in ["affordable", "cheap", "budget", "low cost", "economical"]):
        hospital_preference = "budget"
    elif any(w in query_lower for w in ["best", "premium", "top", "luxury", "vip"]):
        hospital_preference = "premium"

    # Match clinical pathway
    best_pathway_key = None
    best_score = 0
    matched_symptoms = []

    # First: direct procedure name match
    procedure_direct_map = {
        "knee replacement": ("knee_pain", "knee_replacement"),
        "hip replacement": ("hip_pain", "hip_replacement"),
        "bypass surgery": ("chest_pain", "bypass_surgery"),
        "bypass": ("chest_pain", "bypass_surgery"),
        "angioplasty": ("chest_pain", "angioplasty"),
        "angiography": ("chest_pain", "angiography"),
        "chemotherapy": ("cancer", "chemotherapy"),
        "spine surgery": ("back_pain", "spine_surgery"),
        "laparoscopy": ("gallstone", "laparoscopy"),
        "cataract": ("eye_cataract", "cataract_surgery"),
        "appendix": ("appendicitis", "appendectomy"),
        "appendectomy": ("appendicitis", "appendectomy"),
        "gallbladder": ("gallstone", "cholecystectomy"),
        "cholecystectomy": ("gallstone", "cholecystectomy"),
        "dialysis": ("kidney_failure", "dialysis"),
        "hernia": ("hernia", "hernia_repair"),
        "cesarean": ("cesarean", "cesarean_section"),
        "c-section": ("cesarean", "cesarean_section"),
        "kidney stone": ("kidney_stones", "lithotripsy"),
        "valve replacement": ("heart_valve", "valve_replacement"),
        "heart valve": ("heart_valve", "valve_replacement"),
    }

    for keyword, (pathway_key, _) in procedure_direct_map.items():
        if keyword in query_lower:
            best_pathway_key = pathway_key
            best_score = 10  # high confidence for direct match
            break

    # Second: symptom-based matching
    if best_score < 5:
        for key, pathway in CLINICAL_PATHWAYS.items():
            score = 0
            for symptom in pathway["symptoms"]:
                if symptom.lower() in query_lower:
                    score += 2
                    matched_symptoms.append(symptom)
            # Also match condition name
            if pathway["condition"].lower() in query_lower:
                score += 3
            # Specialty keywords
            if pathway["specialty"] in query_lower:
                score += 1

            if score > best_score:
                best_score = score
                best_pathway_key = key

    # Extract procedure and pathway from best match
    pathway = CLINICAL_PATHWAYS.get(best_pathway_key, {})
    procedure = None
    specialty = None
    condition = None

    if pathway:
        procedure = pathway["possible_procedures"][0] if pathway.get("possible_procedures") else None
        specialty = pathway.get("specialty", "general_medicine")
        condition = pathway.get("condition", "")
        # Check if user mentioned a specific procedure from this pathway
        for p in pathway.get("possible_procedures", []):
            if p.replace("_", " ") in query_lower or p in query_lower:
                procedure = p
                break
    else:
        # Fallback: try to infer specialty from keywords
        specialty_keywords = {
            "cardiology": ["heart", "cardiac", "chest pain", "angioplasty", "bypass"],
            "orthopedics": ["bone", "joint", "knee", "hip", "spine", "fracture", "orthopedic"],
            "oncology": ["cancer", "tumor", "chemo", "oncology"],
            "neurology": ["brain", "neuro", "stroke", "epilepsy"],
            "nephrology": ["kidney", "renal", "dialysis"],
            "gastroenterology": ["stomach", "gastro", "liver", "gallbladder", "digestive"],
            "general_surgery": ["surgery", "appendix", "hernia"],
            "ophthalmology": ["eye", "vision", "cataract"],
            "gynecology": ["gynec", "pregnancy", "cesarean", "maternity"],
            "pulmonology": ["lung", "breathing", "respiratory"],
        }
        for spec, kws in specialty_keywords.items():
            for kw in kws:
                if kw in query_lower:
                    specialty = spec
                    break
            if specialty:
                break
        if not specialty:
            specialty = "general_medicine"
        procedure = procedure or "angioplasty"  # safe default
        condition = condition or "General Medical Condition"

    # Confidence based on how much we matched
    confidence = min(0.95, 0.40 + (best_score * 0.08))
    if city:
        confidence += 0.05
    confidence = round(min(0.95, confidence), 2)

    return {
        "symptoms": matched_symptoms or [],
        "condition": condition,
        "procedure": procedure,
        "specialty": specialty,
        "city": city or "Pune",
        "city_assumed": city is None,
        "budget_lakhs": budget_lakhs,
        "age": age,
        "gender": gender,
        "comorbidities": comorbidities,
        "urgency": "emergency" if any(w in query_lower for w in ["heart attack", "stroke", "severe pain", "bleeding", "unconscious", "emergency", "fatal"]) else "planned",
        "hospital_preference": hospital_preference,
        "confidence": confidence,
        "clinical_reasoning": f"Rule-based matching: matched pathway '{best_pathway_key or 'default'}' from query keywords",
        "parse_mode": "rule_based",
    }


# ── Main Parse Function (with fallback) ──────────────────

def parse_query(user_query: str) -> dict:
    """Parse a user's natural language query into structured medical intent.
    Tries RAG pipeline first for clinical intelligence, falls back to rule-based parser."""

    from clinical_rag import get_clinical_assessment
    
    # 1. Base parsing for non-clinical data (city, age, budget, gender) using fast rule based parser
    basic_parsed = rule_based_parse(user_query)
    
    # 2. Extract context-aware Clinical Assessment using dynamic RAG pipeline
    rag_result = get_clinical_assessment(user_query, user_query)
    
    if rag_result.get("success"):
        c_data = rag_result["data"]
        basic_parsed["condition"] = c_data.get("condition", basic_parsed["condition"])
        # If RAG found a procedure use it, otherwise keep fallback
        basic_parsed["procedure"] = c_data.get("likely_procedure") or basic_parsed["procedure"] 
        basic_parsed["specialty"] = c_data.get("medical_specialty", basic_parsed["specialty"])
        
        # Ensure confidence is a valid float
        try:
            conf = float(c_data.get("confidence_score", basic_parsed["confidence"]))
        except (ValueError, TypeError):
            conf = basic_parsed["confidence"]
        basic_parsed["confidence"] = conf
        
        basic_parsed["clinical_reasoning"] = c_data.get("clinical_reasoning", basic_parsed["clinical_reasoning"])
        basic_parsed["parse_mode"] = "rag_intelligent"
        
        # Attach dynamic clinical pathway object for main.py
        basic_parsed["clinical_pathway"] = {
            "icd10": c_data.get("icd10_code"),
            "snomed_ct": "Mapped via RAG VectorDB",
            "possible_procedures": [c_data.get("likely_procedure")] if c_data.get("likely_procedure") else [],
            "specialty": c_data.get("medical_specialty"),
            "risk_note": "Risk assessment based on AI clinical RAG lookup.",
            "disclaimer": c_data.get("disclaimer")
        }
    else:
        print(f"⚠ RAG mapping failed or offline: {rag_result.get('error')}. Falling back.")
        # Minimal fallback pathway if RAG is dead
        pathway = find_clinical_pathway(basic_parsed)
        if pathway:
            basic_parsed["clinical_pathway"] = pathway

    return {"success": True, "data": basic_parsed}


def find_clinical_pathway(parsed_intent: dict) -> dict:
    """Match parsed intent to our clinical pathway knowledge base for SNOMED/ICD enrichment."""
    procedure = parsed_intent.get("procedure", "")
    condition = (parsed_intent.get("condition") or "").lower()
    symptoms = parsed_intent.get("symptoms", [])

    best_match = None
    best_score = 0

    for key, pathway in CLINICAL_PATHWAYS.items():
        score = 0
        # Match by procedure
        if procedure in pathway["possible_procedures"]:
            score += 3
        # Match by condition name
        if condition and any(word in condition for word in pathway["condition"].lower().split()):
            score += 2
        # Match by symptoms
        for symptom in symptoms:
            symptom_lower = symptom.lower()
            for p_symptom in pathway["symptoms"]:
                if p_symptom in symptom_lower or symptom_lower in p_symptom:
                    score += 1
        # Match by specialty
        if parsed_intent.get("specialty") == pathway["specialty"]:
            score += 1

        if score > best_score:
            best_score = score
            best_match = pathway

    if best_match and best_score >= 2:
        return {
            "matched_condition": best_match["condition"],
            "icd10": best_match["icd10"],
            "snomed_ct": best_match["snomed"],
            "possible_procedures": best_match["possible_procedures"],
            "risk_note": best_match["risk_note"],
            "specialty": best_match["specialty"],
            "match_confidence": min(1.0, best_score / 6.0)
        }
    return None


EXPLANATION_PROMPT = """You are a helpful healthcare advisor for Indian patients. 
Given the hospital recommendation results, generate a warm, clear, helpful explanation in 3-4 sentences.
Mention the top hospital, why it's recommended, the estimated cost range, and a note about the loan option if applicable.
Keep it conversational, not clinical. Mention city-specific insights if relevant.
End with a disclaimer that this is for guidance only and not medical advice.
Respond in plain text only, no markdown."""

def generate_explanation(query: str, results: dict) -> str:
    """Generate a natural language explanation of the results."""
    client = _get_groq_client()
    if not client:
        # Fallback: generate a template-based explanation
        return _template_explanation(results)

    try:
        top_hospital = results["hospitals"][0]["name"] if results.get("hospitals") else "the recommended hospital"
        cost_low = results.get("cost_estimate", {}).get("total_low_lakhs", 0)
        cost_high = results.get("cost_estimate", {}).get("total_high_lakhs", 0)

        context = f"""
User query: {query}
Top recommended hospital: {top_hospital}
Estimated cost range: ₹{cost_low}L – ₹{cost_high}L
Procedure: {results.get("procedure", "the procedure")}
City: {results.get("city", "")}
Comorbidities detected: {results.get("comorbidities", [])}
Loan available: Yes, EMI starting ₹{results.get("loan", {}).get("emi_per_month", 0):,.0f}/month
"""
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": EXPLANATION_PROMPT},
                {"role": "user", "content": context}
            ],
            temperature=0.7,
            max_tokens=300
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return _template_explanation(results)


def _template_explanation(results: dict) -> str:
    """Generate a template-based explanation when LLM is unavailable."""
    hospitals = results.get("hospitals", [])
    cost = results.get("cost_estimate", {})
    procedure = (results.get("procedure") or "the procedure").replace("_", " ")
    city = results.get("city", "your city")

    if hospitals:
        top = hospitals[0]
        top_name = top.get("name", "the top hospital")
        rating = top.get("rating", "N/A")
        score = top.get("score", "N/A")
        explanation = (
            f"Based on your query, we recommend {top_name} in {city} "
            f"with a rating of {rating}/5 and a match score of {score}/100. "
        )
    else:
        explanation = f"We found results for {procedure} in {city}. "

    if cost:
        low = cost.get("total_low_lakhs", 0)
        high = cost.get("total_high_lakhs", 0)
        explanation += f"The estimated cost ranges from ₹{low}L to ₹{high}L. "

    loan = results.get("loan", {})
    if loan:
        emi = loan.get("emi_per_month", 0)
        if emi:
            explanation += f"Healthcare loans are available with EMIs starting at ₹{emi:,.0f}/month. "

    explanation += "Please note: this is for guidance only — always consult a qualified doctor for medical decisions."
    return explanation


CHAT_SYSTEM = """You are MediGuide, a friendly and knowledgeable healthcare navigator for India. 
You help patients find hospitals, understand treatment costs, and explore healthcare financing options.
You are empathetic, clear, and always remind users this is guidance — not medical advice.
Keep responses concise and conversational. When users describe symptoms, acknowledge them warmly before asking clarifying questions.
Never diagnose. Always recommend consulting a doctor.
If asked about something outside healthcare/hospitals/costs, politely redirect."""

def chat_response(messages: list) -> str:
    """General chat response for follow-up questions."""
    client = _get_groq_client()
    if not client:
        return "I'm currently in offline mode. I can help with hospital recommendations and cost estimates through the search feature. For detailed follow-up, please ensure the API key is configured."

    try:
        groq_messages = [{"role": "system", "content": CHAT_SYSTEM}] + messages
        response = client.chat.completions.create(
            model=MODEL,
            messages=groq_messages,
            temperature=0.7,
            max_tokens=400
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return "I'm having trouble connecting right now. Please try again in a moment."
