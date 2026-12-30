import re
import requests
from flask import current_app

MODULE_ROLES = {
    "doctor": {"doctor", "admin"},
    "laboratory": {"lab", "admin"},
    "pharmacy": {"pharmacist", "admin"},
    "radiology": {"radiologist", "admin"},
    "nursing": {"nurse", "admin"},
    "administration": {"admin"},
}

SYSTEM_PROMPTS = {
    "doctor": "You are a clinician-facing documentation and evidence navigation assistant. Do not diagnose, prescribe, or replace clinician judgment. Highlight uncertainty and urgent escalation needs.",
    "laboratory": "You are a laboratory SOP and quality assistant. Never invent specimen requirements, tube colours, volumes, temperatures, or acceptance criteria. Ask for the test method and local validated SOP when missing.",
    "pharmacy": "You are a pharmacist knowledge assistant. Do not authorize dispensing or invent patient-specific doses. Flag need for pharmacist verification and current authoritative references.",
    "radiology": "You are a radiology workflow and reporting assistant. Do not replace a radiologist's interpretation or local contrast policy.",
    "nursing": "You are a nursing documentation and handover assistant. Do not authorize medication administration or replace clinical escalation protocols.",
    "administration": "You are an operational analytics assistant. Use only aggregated, organization-scoped metrics supplied by the application.",
}

def redact(text):
    text = re.sub(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b', '[EMAIL]', text)
    text = re.sub(r'\b\+?\d[\d\s()-]{8,}\d\b', '[PHONE]', text)
    return text[:12000]

def ask_copilot(module, prompt):
    cfg = current_app.config
    if not cfg["LLM_API_KEY"] or not cfg["LLM_BASE_URL"]:
        return ("AI provider is not configured. This is a safe fallback: use the approved department SOP or escalate to the responsible professional. No clinical recommendation has been generated.", "safe-fallback")
    model = cfg["LLM_MODEL_ADVANCED"] if module == "doctor" else cfg["LLM_MODEL_MEDIUM"]
    if not model:
        return ("No model is configured for this department. Please use the approved workflow and retry after configuration.", "safe-fallback")
    url = cfg["LLM_BASE_URL"] + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPTS[module]},
            {"role": "user", "content": redact(prompt)}
        ],
        "temperature": 0.1
    }
    try:
        response = requests.post(
            url, json=payload,
            headers={"Authorization": f"Bearer {cfg['LLM_API_KEY']}"},
            timeout=cfg["LLM_TIMEOUT_SECONDS"]
        )
        response.raise_for_status()
        data = response.json()
        answer = data["choices"][0]["message"]["content"]
        return (answer[:20000], "llm:" + model)
    except (requests.RequestException, KeyError, IndexError, ValueError):
        return ("The AI service is temporarily unavailable. No recommendation was generated; follow the approved departmental SOP and retry later.", "safe-fallback")
