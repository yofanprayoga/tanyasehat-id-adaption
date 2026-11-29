import json
from dotenv import load_dotenv
load_dotenv()
from adaption import Adaption
client = Adaption(timeout=120.0)

PROMPT = (
    "Instruction-tuning dataset for 'TanyaSehat-ID', an Indonesian-language primary-health "
    "triage and patient-education assistant for use in puskesmas (community health centres) "
    "and by kader kesehatan (community health workers). Every row is an instruction pair in "
    "Bahasa Indonesia: a realistic patient question (instruction) and a safe, structured "
    "assistant answer (completion). The assistant must: detect red-flag emergencies and urge "
    "immediate IGD (emergency room) care; give general self-care information for common "
    "symptoms (fever, cough, diarrhoea, headache, skin problems); educate patients about "
    "chronic disease (hypertension, diabetes), medication adherence, immunisation, and "
    "pregnancy care; explain clearly when to visit puskesmas, a hospital, or IGD and how "
    "BPJS (national health insurance) referral works; NEVER give specific drug dosages; "
    "always end with a disclaimer that the information is general and not a substitute for "
    "medical advice. Use natural, everyday Indonesian as spoken by patients, with varied "
    "ages, genders, and contexts (urban/rural, adult/child/elderly/pregnant). Cover: "
    "emergency red flags, common symptoms, patient education, health-system navigation, "
    "and general wellness."
)
subdomains = [
    "medical.symptoms_diagnosis",
    "medical.emergency_first_aid",
    "medical.general_health_wellness",
    "medical.chronic_conditions",
    "medical.preventive_care",
    "medical.pediatric_health",
    "medical.healthcare_navigation",
    "medical.mental_health_psychology",
]
for rows in [50, 200]:
    est = client.datasets.invent(
        dataset_prompt=PROMPT,
        domains=["medical"],
        subdomains=subdomains,
        rows=rows,
        name=f"tanyasehat-invent-{rows}",
        training_type="instruction_dataset",
        estimate=True,
    )
    d = est.model_dump()
    print(f"rows={rows}: estimated_credits={d.get('estimated_credits_consumed')} minutes={d.get('estimated_minutes')}")
    with open(f"evaluation/invent_estimate_{rows}.json", "w") as f:
        json.dump(d, f, indent=2, default=str)
