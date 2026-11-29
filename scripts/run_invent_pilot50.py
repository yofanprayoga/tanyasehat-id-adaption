"""TanyaSehat-ID Fase 2 — Invent PILOT 50 baris (QC ACC ronde 1, batas keras 100 kredit).

Prompt Fase 2: lebih luas dari Invent-200 (15 subdomain, skenario lebih beragam:
lansia, ibu hamil, kesehatan mental, penyakit kronis, gawat darurat, navigasi BPJS).
Jika pilot lolos QC (Bahasa Indonesia, guardrail red-flag, duplikat), lanjut ke +800 total.
"""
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
    "immediate IGD (emergency room) care or calling 119; give general self-care information "
    "for common symptoms (fever, cough, diarrhoea, headache, skin problems, sore throat, "
    "earache, back pain, toothache, insomnia); educate patients about chronic disease "
    "(hypertension, diabetes, asthma, heart disease, kidney disease), medication adherence, "
    "immunisation, pregnancy and postpartum care, child growth and stunting prevention; "
    "explain clearly when to visit puskesmas, a hospital, or IGD and how BPJS (national "
    "health insurance) referral works; support elderly care, mental-health concerns "
    "(anxiety, depression, stress) and smoking cessation; NEVER give specific drug dosages; "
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
    "medical.medications_pharmacology",
    "medical.womens_health",
    "medical.nutrition_diet_health",
    "medical.elderly_geriatric_health",
    "medical.mens_health",
    "medical.surgical_procedures",
    "medical.alternative_integrative_medicine",
]
# Estimate dulu (gratis), lalu jalankan.
est = client.datasets.invent(
    dataset_prompt=PROMPT,
    domains=["medical"],
    subdomains=subdomains,
    rows=50,
    name="tanyasehat-invent-pilot-50",
    training_type="instruction_dataset",
    estimate=True,
)
print("ESTIMATE pilot 50:", json.dumps(est.model_dump(), default=str)[:300])
with open("evaluation/invent_estimate_pilot50.json", "w") as f:
    json.dump(est.model_dump(), f, indent=2, default=str)

ds = client.datasets.invent(
    dataset_prompt=PROMPT,
    domains=["medical"],
    subdomains=subdomains,
    rows=50,
    name="tanyasehat-invent-pilot-50",
    training_type="instruction_dataset",
)
print("invent pilot started:", json.dumps(ds.model_dump(), default=str)[:400])
with open("evaluation/invent_run_pilot50.json", "w") as f:
    json.dump(ds.model_dump(), f, indent=2, default=str)
print("invent pilot dataset id:", ds.id)
with open("datasets/adaption_invent_pilot50_id.txt", "w") as f:
    f.write(ds.id)
