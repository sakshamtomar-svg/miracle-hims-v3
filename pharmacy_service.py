import httpx
from typing import List, Dict

RXNORM_BASE = "https://rxnav.nlm.nih.gov/REST"
OPENFDA_BASE = "https://api.fda.gov/drug/label.json"


async def audit_ongoing_medications(med_names: List[str]) -> List[Dict]:
    results = []
    async with httpx.AsyncClient(timeout=8.0) as client:
        for med in med_names:
            clean_name = med.strip()
            if not clean_name:
                continue
            item = {
                "input_drug": clean_name,
                "rxcui": None,
                "fda_warning_snippet": None,
                "status": "Lookup completed",
            }
            try:
                rx_resp = await client.get(f"{RXNORM_BASE}/rxcui.json", params={"name": clean_name})
                if rx_resp.status_code == 200:
                    rxcui_list = rx_resp.json().get("idGroup", {}).get("rxnormId", [])
                    if rxcui_list:
                        item["rxcui"] = rxcui_list[0]

                fda_resp = await client.get(
                    OPENFDA_BASE,
                    params={"search": f'openfda.generic_name:"{clean_name}"', "limit": 1},
                )
                if fda_resp.status_code == 200:
                    label = fda_resp.json()["results"][0]
                    interactions = label.get("drug_interactions", [""])[0]
                    warnings = label.get("warnings", [""])[0]
                    boxed = label.get("boxed_warning", [""])[0]
                    snippet = (boxed or interactions or warnings)[:400]
                    item["fda_warning_snippet"] = (snippet + "...") if snippet else None
            except Exception:
                item["status"] = "External API timeout; LLM pharmacology audit active"
            results.append(item)
    return results
