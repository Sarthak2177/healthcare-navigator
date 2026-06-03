"""
Configuration data for Healthcare Navigator
Based on real CGHS rates and clinical reference data
Includes SNOMED CT / ICD-10 mappings for clinical standardization

NOTE: Hospital and Doctor data comes ONLY from scrapers (Google Places, OSM, Practo).
      This file contains only reference/config data that doesn't come from scraping.
"""

# Symptom -> Condition -> Procedure clinical pathway mappings
CLINICAL_PATHWAYS = {
    "chest_pain": {
        "symptoms": ["chest pain", "chest tightness", "angina", "chest discomfort while walking", "heart pain"],
        "condition": "Coronary Artery Disease",
        "icd10": "I25.1",
        "snomed": "53741008",
        "possible_procedures": ["angiography", "angioplasty", "bypass_surgery"],
        "specialty": "cardiology",
        "risk_note": "Chest pain can indicate serious cardiac conditions. Seek immediate medical attention if symptoms are acute."
    },
    "knee_pain": {
        "symptoms": ["knee pain", "knee swelling", "knee stiffness", "difficulty walking", "joint pain in knee"],
        "condition": "Knee Osteoarthritis",
        "icd10": "M17.1",
        "snomed": "239873007",
        "possible_procedures": ["knee_replacement", "arthroscopy"],
        "specialty": "orthopedics",
        "risk_note": "Severity assessment needed. Conservative treatment may be tried before surgery."
    },
    "hip_pain": {
        "symptoms": ["hip pain", "groin pain", "difficulty in hip movement", "hip stiffness"],
        "condition": "Hip Osteoarthritis",
        "icd10": "M16.1",
        "snomed": "239872002",
        "possible_procedures": ["hip_replacement"],
        "specialty": "orthopedics",
        "risk_note": "X-ray and MRI needed for severity assessment before deciding on surgery."
    },
    "cancer": {
        "symptoms": ["cancer", "tumor", "lump", "unexplained weight loss", "malignancy"],
        "condition": "Malignant Neoplasm",
        "icd10": "C80.1",
        "snomed": "363346000",
        "possible_procedures": ["chemotherapy", "robotic_surgery", "radiotherapy"],
        "specialty": "oncology",
        "risk_note": "Cancer treatment requires biopsy confirmation and staging before treatment plan."
    },
    "back_pain": {
        "symptoms": ["back pain", "spine pain", "lower back pain", "disc problem", "sciatica", "herniated disc"],
        "condition": "Lumbar Disc Disease",
        "icd10": "M51.1",
        "snomed": "76107001",
        "possible_procedures": ["spine_surgery", "laminectomy"],
        "specialty": "orthopedics",
        "risk_note": "MRI required. Many cases respond to conservative treatment before surgery is considered."
    },
    "gallstone": {
        "symptoms": ["gallstone", "gallbladder pain", "upper abdomen pain after eating", "bile duct"],
        "condition": "Cholelithiasis",
        "icd10": "K80.2",
        "snomed": "235919008",
        "possible_procedures": ["cholecystectomy", "laparoscopy"],
        "specialty": "gastroenterology",
        "risk_note": "Ultrasound confirmation needed. Laparoscopic removal is standard of care."
    },
    "appendicitis": {
        "symptoms": ["appendicitis", "appendix pain", "right side stomach pain", "lower right abdomen pain"],
        "condition": "Acute Appendicitis",
        "icd10": "K37",
        "snomed": "74400008",
        "possible_procedures": ["appendectomy"],
        "specialty": "general_surgery",
        "risk_note": "Can be emergency. Delayed treatment increases perforation risk."
    },
    "kidney_failure": {
        "symptoms": ["kidney failure", "renal failure", "kidney disease", "high creatinine", "dialysis needed"],
        "condition": "Chronic Kidney Disease",
        "icd10": "N18.6",
        "snomed": "46177005",
        "possible_procedures": ["dialysis"],
        "specialty": "nephrology",
        "risk_note": "Requires ongoing management. Transplant evaluation may be needed for advanced stages."
    },
    "eye_cataract": {
        "symptoms": ["cataract", "blurry vision", "cloudy vision", "eye surgery needed"],
        "condition": "Age-related Cataract",
        "icd10": "H26",
        "snomed": "193570009",
        "possible_procedures": ["cataract_surgery"],
        "specialty": "ophthalmology",
        "risk_note": "Outpatient procedure with high success rate. Vision recovery within days."
    },
    "heart_valve": {
        "symptoms": ["heart valve", "valve problem", "murmur", "valve replacement needed"],
        "condition": "Valvular Heart Disease",
        "icd10": "I35.0",
        "snomed": "368009",
        "possible_procedures": ["valve_replacement", "bypass_surgery"],
        "specialty": "cardiology",
        "risk_note": "Echocardiography needed for assessment. Both surgical and catheter-based options available."
    },
    "hernia": {
        "symptoms": ["hernia", "bulge in groin", "inguinal swelling", "abdominal bulge", "groin pain"],
        "condition": "Inguinal Hernia",
        "icd10": "K40.9",
        "snomed": "396232000",
        "possible_procedures": ["hernia_repair", "laparoscopy"],
        "specialty": "general_surgery",
        "risk_note": "Surgery is the definitive treatment. Laparoscopic repair offers faster recovery."
    },
    "cesarean": {
        "symptoms": ["cesarean", "c-section", "pregnancy complication", "delivery", "childbirth"],
        "condition": "Complicated Pregnancy",
        "icd10": "O82",
        "snomed": "11466000",
        "possible_procedures": ["cesarean_section"],
        "specialty": "gynecology",
        "risk_note": "C-section decision should be made by the obstetrician based on clinical assessment."
    },
    "kidney_stones": {
        "symptoms": ["kidney stone", "renal calculus", "flank pain", "blood in urine", "urinary stone"],
        "condition": "Urolithiasis",
        "icd10": "N20.0",
        "snomed": "95570007",
        "possible_procedures": ["lithotripsy", "laparoscopy"],
        "specialty": "urology",
        "risk_note": "Treatment depends on stone size. Small stones may pass naturally; larger ones need intervention."
    },
}

# CGHS-anchored procedure costs (base rates in INR)
# Now includes SNOMED CT codes for clinical standardization
PROCEDURE_COSTS = {
    "angioplasty": {
        "cghs_floor": 95000, "private_mid": 175000, "private_premium": 300000,
        "components": {"procedure": 0.55, "stay": 0.20, "diagnostics": 0.12, "medicines": 0.08, "contingency": 0.05},
        "avg_stay_days": 3, "icd10": "Z95.5", "snomed": "41339005", "specialty": "cardiology",
        "description": "Percutaneous Coronary Intervention (PCI) to open blocked coronary arteries"
    },
    "bypass_surgery": {
        "cghs_floor": 175000, "private_mid": 320000, "private_premium": 550000,
        "components": {"procedure": 0.60, "stay": 0.22, "diagnostics": 0.08, "medicines": 0.06, "contingency": 0.04},
        "avg_stay_days": 7, "icd10": "Z95.1", "snomed": "232717009", "specialty": "cardiology",
        "description": "Coronary Artery Bypass Grafting (CABG) using grafts to bypass blocked arteries"
    },
    "knee_replacement": {
        "cghs_floor": 120000, "private_mid": 200000, "private_premium": 380000,
        "components": {"procedure": 0.58, "stay": 0.18, "diagnostics": 0.10, "medicines": 0.09, "contingency": 0.05},
        "avg_stay_days": 5, "icd10": "Z96.65", "snomed": "609588000", "specialty": "orthopedics",
        "description": "Total Knee Arthroplasty (TKA) — replacement of damaged knee joint with prosthesis"
    },
    "hip_replacement": {
        "cghs_floor": 130000, "private_mid": 220000, "private_premium": 400000,
        "components": {"procedure": 0.58, "stay": 0.18, "diagnostics": 0.10, "medicines": 0.09, "contingency": 0.05},
        "avg_stay_days": 5, "icd10": "Z96.64", "snomed": "52734007", "specialty": "orthopedics",
        "description": "Total Hip Arthroplasty (THA) — replacement of damaged hip joint"
    },
    "chemotherapy": {
        "cghs_floor": 25000, "private_mid": 55000, "private_premium": 120000,
        "components": {"procedure": 0.65, "stay": 0.10, "diagnostics": 0.12, "medicines": 0.10, "contingency": 0.03},
        "avg_stay_days": 2, "icd10": "Z51.1", "snomed": "367336001", "specialty": "oncology",
        "description": "Systemic chemotherapy — per cycle cost. Multiple cycles typically required."
    },
    "angiography": {
        "cghs_floor": 12000, "private_mid": 22000, "private_premium": 40000,
        "components": {"procedure": 0.60, "stay": 0.15, "diagnostics": 0.15, "medicines": 0.07, "contingency": 0.03},
        "avg_stay_days": 1, "icd10": "Z01.818", "snomed": "33367005", "specialty": "cardiology",
        "description": "Coronary Angiography — diagnostic imaging to assess coronary artery blockages"
    },
    "spine_surgery": {
        "cghs_floor": 140000, "private_mid": 250000, "private_premium": 450000,
        "components": {"procedure": 0.60, "stay": 0.20, "diagnostics": 0.09, "medicines": 0.07, "contingency": 0.04},
        "avg_stay_days": 6, "icd10": "M54.5", "snomed": "54956002", "specialty": "orthopedics",
        "description": "Spinal decompression or fusion surgery for disc herniation or spinal stenosis"
    },
    "laparoscopy": {
        "cghs_floor": 35000, "private_mid": 65000, "private_premium": 120000,
        "components": {"procedure": 0.55, "stay": 0.22, "diagnostics": 0.12, "medicines": 0.07, "contingency": 0.04},
        "avg_stay_days": 2, "icd10": "K80.20", "snomed": "108191006", "specialty": "gastroenterology",
        "description": "Laparoscopic surgery — minimally invasive abdominal surgery"
    },
    "dialysis": {
        "cghs_floor": 1500, "private_mid": 3000, "private_premium": 5500,
        "components": {"procedure": 0.70, "stay": 0.05, "diagnostics": 0.12, "medicines": 0.10, "contingency": 0.03},
        "avg_stay_days": 0, "icd10": "Z99.2", "snomed": "108241001", "specialty": "nephrology",
        "description": "Hemodialysis — per session. Typically 2-3 sessions per week."
    },
    "cataract_surgery": {
        "cghs_floor": 15000, "private_mid": 30000, "private_premium": 65000,
        "components": {"procedure": 0.65, "stay": 0.05, "diagnostics": 0.15, "medicines": 0.12, "contingency": 0.03},
        "avg_stay_days": 0, "icd10": "H26", "snomed": "54885007", "specialty": "ophthalmology",
        "description": "Phacoemulsification with IOL implantation — day-care procedure"
    },
    "appendectomy": {
        "cghs_floor": 30000, "private_mid": 60000, "private_premium": 110000,
        "components": {"procedure": 0.55, "stay": 0.25, "diagnostics": 0.10, "medicines": 0.07, "contingency": 0.03},
        "avg_stay_days": 3, "icd10": "K37", "snomed": "80146002", "specialty": "general_surgery",
        "description": "Appendectomy — surgical removal of the appendix (laparoscopic preferred)"
    },
    "cholecystectomy": {
        "cghs_floor": 28000, "private_mid": 55000, "private_premium": 100000,
        "components": {"procedure": 0.55, "stay": 0.25, "diagnostics": 0.10, "medicines": 0.07, "contingency": 0.03},
        "avg_stay_days": 2, "icd10": "K81.0", "snomed": "38102005", "specialty": "gastroenterology",
        "description": "Cholecystectomy — surgical removal of gallbladder (laparoscopic preferred)"
    },
    "hernia_repair": {
        "cghs_floor": 25000, "private_mid": 50000, "private_premium": 95000,
        "components": {"procedure": 0.50, "stay": 0.25, "diagnostics": 0.10, "medicines": 0.10, "contingency": 0.05},
        "avg_stay_days": 2, "icd10": "K40.9", "snomed": "396232000", "specialty": "general_surgery",
        "description": "Inguinal hernia repair — laparoscopic or open mesh repair"
    },
    "cesarean_section": {
        "cghs_floor": 18000, "private_mid": 45000, "private_premium": 120000,
        "components": {"procedure": 0.45, "stay": 0.30, "diagnostics": 0.10, "medicines": 0.10, "contingency": 0.05},
        "avg_stay_days": 4, "icd10": "O82", "snomed": "11466000", "specialty": "gynecology",
        "description": "Cesarean section — surgical delivery of the baby"
    },
    "lithotripsy": {
        "cghs_floor": 20000, "private_mid": 40000, "private_premium": 80000,
        "components": {"procedure": 0.55, "stay": 0.20, "diagnostics": 0.12, "medicines": 0.08, "contingency": 0.05},
        "avg_stay_days": 1, "icd10": "N20.0", "snomed": "95570007", "specialty": "urology",
        "description": "Extracorporeal Shock Wave Lithotripsy (ESWL) — non-invasive kidney stone removal"
    },
}

# City pricing multipliers (relative to CGHS base)
CITY_MULTIPLIERS = {
    "Mumbai": 1.45, "Delhi": 1.35, "Bangalore": 1.30,
    "Pune": 1.15, "Hyderabad": 1.20, "Chennai": 1.25,
    "Nagpur": 0.90, "Jaipur": 0.85, "Lucknow": 0.82,
    "Ahmedabad": 0.95, "Surat": 0.88, "Indore": 0.80,
}

# Hospital tier multipliers
TIER_MULTIPLIERS = {
    "premium": {"min": 2.2, "max": 3.5},
    "mid": {"min": 1.4, "max": 2.2},
    "budget": {"min": 0.9, "max": 1.4},
}

# Comorbidity adjustment factors
COMORBIDITY_ADJUSTMENTS = {
    "diabetes": {"cost_factor": 1.15, "stay_days_add": 2, "icu_risk": "medium", "note": "Diabetes increases infection risk and delays healing"},
    "hypertension": {"cost_factor": 1.10, "stay_days_add": 1, "icu_risk": "low", "note": "BP management needed during and after procedure"},
    "heart_disease": {"cost_factor": 1.25, "stay_days_add": 2, "icu_risk": "high", "note": "Cardiac monitoring required — ICU stay likely"},
    "obesity": {"cost_factor": 1.12, "stay_days_add": 1, "icu_risk": "medium", "note": "Increases surgical complexity and recovery time"},
    "kidney_disease": {"cost_factor": 1.20, "stay_days_add": 2, "icu_risk": "high", "note": "Post-operative kidney function monitoring required"},
    "copd": {"cost_factor": 1.15, "stay_days_add": 2, "icu_risk": "medium", "note": "Respiratory support may be required post-surgery"},
    "cancer": {"cost_factor": 1.30, "stay_days_add": 3, "icu_risk": "high", "note": "Immunocompromised state increases complications"},
    "asthma": {"cost_factor": 1.08, "stay_days_add": 1, "icu_risk": "low", "note": "Anaesthesia management needs extra care"},
    "liver_disease": {"cost_factor": 1.20, "stay_days_add": 2, "icu_risk": "high", "note": "Impaired liver function affects drug metabolism and bleeding risk"},
    "thyroid_disorder": {"cost_factor": 1.06, "stay_days_add": 0, "icu_risk": "low", "note": "Thyroid levels need pre-operative optimization"},
}
