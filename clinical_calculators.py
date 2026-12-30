import math
from typing import Dict, List, Optional


def calculate_vitals_and_risks(
    age_years: float,
    weight_kg: float,
    height_cm: float,
    systolic_bp: Optional[int],
    diastolic_bp: Optional[int],
    heart_rate: Optional[int],
    resp_rate: Optional[int],
    spo2: Optional[int],
    temp_c: Optional[float],
    blood_glucose_mg_dl: Optional[float],
    symptoms_text: str,
) -> Dict:
    # 1. Anthropometrics
    height_m = height_cm / 100.0 if height_cm > 0 else 1.7
    bmi = round(weight_kg / (height_m ** 2), 2)
    bsa = round(math.sqrt((height_cm * weight_kg) / 3600.0), 2) if height_cm > 0 else 0.0

    if bmi < 18.5:
        bmi_category = "Underweight"
    elif bmi < 23.0:
        bmi_category = "Normal (Asian-Indian cut-off)"
    elif bmi < 25.0:
        bmi_category = "Overweight (Asian-Indian cut-off)"
    else:
        bmi_category = "Obese (Asian-Indian cut-off)"

    # 2. Mean Arterial Pressure (MAP)
    map_mmhg = None
    if systolic_bp is not None and diastolic_bp is not None:
        map_mmhg = round((systolic_bp + (2 * diastolic_bp)) / 3.0, 1)

    # 3. Age Group
    if age_years < 0.08:
        age_group = "Neonate"
    elif age_years < 18:
        age_group = "Pediatric"
    elif age_years >= 65:
        age_group = "Geriatric"
    else:
        age_group = "Adult"

    # 4. Deterministic Red Flags (Vitals + Critical Symptoms)
    red_flags: List[str] = []
    if spo2 is not None and spo2 < 92:
        red_flags.append(f"Hypoxia alert: SpO2 {spo2}% (<92%). Immediate O2 & ER stabilization.")
    if systolic_bp is not None and systolic_bp < 90:
        red_flags.append(f"Hypotension/Shock risk: SBP {systolic_bp} mmHg (<90).")
    if map_mmhg is not None and map_mmhg < 65:
        red_flags.append(f"Low perfusion pressure: MAP {map_mmhg} mmHg (<65).")
    if systolic_bp is not None and systolic_bp >= 180:
        red_flags.append(f"Hypertensive crisis range: SBP {systolic_bp} mmHg.")
    if heart_rate is not None and (heart_rate > 130 or heart_rate < 45):
        red_flags.append(f"Critical Heart Rate: {heart_rate} bpm.")
    if resp_rate is not None and (resp_rate > 24 or resp_rate < 9):
        red_flags.append(f"Critical Respiratory Rate: {resp_rate}/min.")
    if temp_c is not None and temp_c >= 40.0:
        red_flags.append(f"Hyperpyrexia: {temp_c}°C.")
    if blood_glucose_mg_dl is not None:
        if blood_glucose_mg_dl < 70:
            red_flags.append(f"Hypoglycemia: CBG {blood_glucose_mg_dl} mg/dL (<70). Immediate glucose protocol.")
        elif blood_glucose_mg_dl > 350:
            red_flags.append(f"Severe Hyperglycemia: CBG {blood_glucose_mg_dl} mg/dL. Screen for DKA/HHS.")

    s_lower = symptoms_text.lower()
    if any(k in s_lower for k in ["chest pain", "radiating to arm", "diaphoresis", "crushing pain"]):
        red_flags.append("CRITICAL SYMPTOM: Suspected Acute Coronary Syndrome (ACS). Immediate 12-lead ECG.")
    if any(k in s_lower for k in ["slurred speech", "facial droop", "one side weakness", "hemiparesis", "seizure"]):
        red_flags.append("CRITICAL NEUROLOGICAL ALERT: Suspected Stroke/Seizure. Immediate neuroimaging protocol.")
    if any(k in s_lower for k in ["hematemesis", "blood in vomit", "melena", "hemoptysis", "anaphylaxis", "stridor"]):
        red_flags.append("CRITICAL HEMORRHAGE/AIRWAY ALERT: Urgent ER resuscitation required.")

    # 5. Bridging Therapy Safety Locks (Hard Guardrails)
    safety_locks: List[str] = []
    if any(k in s_lower for k in ["dengue", "retro-orbital", "platelet", "petechiae", "bleeding", "melena"]):
        safety_locks.append(
            "BLOCK NSAIDs/Aspirin: Suspected dengue or bleeding risk. Prefer Paracetamol if clinically indicated."
        )
    if any(k in s_lower for k in ["severe abdominal pain", "acute abdomen", "rigidity", "guarding", "rebound"]):
        safety_locks.append(
            "CAUTION Strong Analgesics: Do not mask surgical acute abdomen prior to surgical evaluation."
        )
    if age_group == "Pediatric":
        safety_locks.append(
            "PEDIATRIC DOSING LOCK: All symptomatic bridging doses must be weight-based (mg/kg/dose); avoid Aspirin (Reye syndrome risk)."
        )
    if age_group == "Geriatric":
        safety_locks.append(
            "GERIATRIC SAFETY LOCK: Audit renal clearance (eGFR) and Beers Criteria before NSAIDs/sedatives."
        )

    return {
        "bmi": bmi,
        "bmi_category": bmi_category,
        "bsa_m2": bsa,
        "map_mmhg": map_mmhg,
        "age_group": age_group,
        "red_flags": red_flags,
        "bridging_safety_locks": safety_locks,
        "is_emergency": len(red_flags) > 0,
    }
