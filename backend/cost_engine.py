import json
from typing import Optional, List
from database import get_connection, get_city_multiplier
from config_data import TIER_MULTIPLIERS

def estimate_cost(
    procedure_name: str,
    city: str,
    hospital_tier: str,
    age: Optional[int] = None,
    comorbidities: List[str] = [],
) -> dict:
    """
    Estimate treatment cost with full breakdown and comorbidity adjustment.
    Returns range (low, high) with component breakdown and confidence score.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM procedures WHERE LOWER(name) = LOWER(%s)", (procedure_name,)
    )
    columns = [col.name for col in cur.description]
    row = cur.fetchone()
    
    if not row:
        cur.close()
        conn.close()
        return {"error": f"Procedure '{procedure_name}' not found in database"}
    
    proc = dict(zip(columns, row))
    proc["components"] = json.loads(proc["components"])
    
    city_mult = get_city_multiplier(city)
    tier_range = TIER_MULTIPLIERS.get(hospital_tier, TIER_MULTIPLIERS["mid"])
    
    # Base cost range
    base_low = proc["cghs_floor"] * city_mult * tier_range["min"]
    base_high = proc["cghs_floor"] * city_mult * tier_range["max"]
    
    # Clamp to known private market rates
    if hospital_tier == "premium":
        base_high = min(base_high, proc["private_premium"] * city_mult)
        base_low = min(base_low, proc["private_mid"] * city_mult)
    elif hospital_tier == "mid":
        base_low = max(base_low, proc["cghs_floor"] * city_mult)
        base_high = min(base_high, proc["private_mid"] * city_mult * 1.2)
    
    # Age adjustment (elderly patients tend to have longer stays)
    age_factor = 1.0
    age_note = None
    if age is not None:
        if age >= 70:
            age_factor = 1.18
            age_note = f"Age {age}: higher risk of complications, longer recovery likely"
        elif age >= 60:
            age_factor = 1.10
            age_note = f"Age {age}: moderate age-related risk adjustment applied"
        elif age <= 12:
            age_factor = 1.08
            age_note = f"Paediatric patient: specialised care requirements"
    
    # Comorbidity adjustments
    comorbidity_factors = []
    total_comorbidity_factor = 1.0
    icu_risk_levels = []
    stay_days_add = 0
    
    for c_name in comorbidities:
        cur.execute(
            "SELECT * FROM comorbidities WHERE LOWER(name) = LOWER(%s)", (c_name,)
        )
        c_columns = [col.name for col in cur.description]
        c_row = cur.fetchone()
        if c_row:
            c = dict(zip(c_columns, c_row))
            total_comorbidity_factor *= c["cost_factor"]
            icu_risk_levels.append(c["icu_risk"])
            stay_days_add += c["stay_days_add"]
            comorbidity_factors.append({
                "condition": c_name,
                "cost_increase": f"+{round((c['cost_factor']-1)*100)}%",
                "note": c["note"],
                "icu_risk": c["icu_risk"]
            })
    
    cur.close()
    conn.close()
    
    # Final cost with all adjustments
    final_low = base_low * age_factor * total_comorbidity_factor
    final_high = base_high * age_factor * total_comorbidity_factor
    
    # Stay days
    base_stay = proc["avg_stay_days"]
    adjusted_stay = base_stay + stay_days_add
    
    # Component breakdown based on final costs
    components = proc["components"]
    breakdown_low = {k: round(final_low * v / 100000, 2) for k, v in components.items()}
    breakdown_high = {k: round(final_high * v / 100000, 2) for k, v in components.items()}
    
    # ICU risk
    icu_risk = "high" if "high" in icu_risk_levels else ("medium" if "medium" in icu_risk_levels else "low")
    
    # Confidence score
    confidence = 0.85
    if len(comorbidities) > 2:
        confidence -= 0.10
    if age and age >= 70:
        confidence -= 0.05
    if city_mult == 1.0:  # city not in database
        confidence -= 0.15
    confidence = max(0.50, round(confidence, 2))
    
    # SHAP-style drivers
    drivers = []
    if city_mult > 1.2:
        drivers.append(f"{city} metro premium (+{round((city_mult-1)*100)}% vs base)")
    if hospital_tier == "premium":
        drivers.append("Premium hospital — highest quality, highest cost")
    elif hospital_tier == "budget":
        drivers.append("Budget hospital — cost-effective option")
    if age_note:
        drivers.append(age_note)
    for cf in comorbidity_factors:
        drivers.append(f"{cf['condition'].title()}: {cf['note']}")
    
    return {
        "procedure": procedure_name,
        "city": city,
        "hospital_tier": hospital_tier,
        "total_low_inr": round(final_low),
        "total_high_inr": round(final_high),
        "total_low_lakhs": round(final_low / 100000, 2),
        "total_high_lakhs": round(final_high / 100000, 2),
        "breakdown_low_lakhs": breakdown_low,
        "breakdown_high_lakhs": breakdown_high,
        "avg_stay_days": adjusted_stay,
        "icu_risk": icu_risk,
        "confidence": confidence,
        "drivers": drivers,
        "comorbidity_adjustments": comorbidity_factors,
        "cghs_reference": round(proc["cghs_floor"] / 100000, 2),
        "icd10": proc["icd10"],
    }


def estimate_loan(total_low_inr: float, total_high_inr: float) -> dict:
    """Calculate Poonawalla Fincorp medical loan EMI options."""
    # Midpoint as recommended loan amount
    recommended_loan = round((total_low_inr + total_high_inr) / 2)
    
    # Poonawalla Fincorp Medical Loan terms
    # Typical rates start ~9.99% - 11.99%. We will use 10.99% as a realistic baseline.
    interest_rate_annual = 0.1099
    monthly_rate = interest_rate_annual / 12
    
    options = []
    for tenure_months in [12, 24, 36, 60]:
        if monthly_rate > 0:
            emi = recommended_loan * monthly_rate * (1 + monthly_rate)**tenure_months / ((1 + monthly_rate)**tenure_months - 1)
        else:
            emi = recommended_loan / tenure_months
        total_payable = emi * tenure_months
        options.append({
            "tenure_months": tenure_months,
            "tenure_label": f"{tenure_months // 12} year{'s' if tenure_months >= 24 else ''}",
            "emi_per_month": round(emi),
            "total_payable": round(total_payable),
            "total_interest": round(total_payable - recommended_loan),
        })
    
    return {
        "recommended_loan_inr": recommended_loan,
        "recommended_loan_lakhs": round(recommended_loan / 100000, 2),
        "interest_rate_percent": 10.99,
        "emi_options": options,
        "emi_per_month": options[2]["emi_per_month"],  # default 36 months
        "note": "Estimated via Poonawalla Fincorp Medical Loan parameters at 10.99% p.a. Zero hidden charges and quick approval."
    }
