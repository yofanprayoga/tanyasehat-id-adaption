"""TanyaSehat-ID Fase 2 — Invent LANJUTAN 750 baris (QC ACC ronde 1).

Pilot 50 LOLOS QC (dataset d29f6ac7, 5 kredit, saldo 973):
- Bahasa Indonesia: 0 baris Inggris-berat, 0 kosong.
- Dosis: 1 temuan '500ml/hari' = volume susu botol (bukan dosis obat) — false positive, sama kelasnya dgn kopi '240 ml'.
- Disclaimer: 20/50 tanpa disclaimer — ditangani guardrail v3 (sama seperti Invent-200).
- Red-flag: 8/8 menyebut IGD/119.
- Duplikat: 0 exact + 0 near-dup (dalam pilot, vs held-out 80, vs improved 347, vs Invent 200).

Lanjutan ini memakai prompt + subdomain yang SAMA dengan pilot (Fase 2, 15 subdomain).
Total Invent Fase 2 = 50 (pilot) + 750 = 800 baris (80 kredit).
Setelah ini: gabung + Adapt (~16 kredit) -> total Fase 2 data ~96 kredit (batas keras 100).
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
est = client.datasets.invent(
    dataset_prompt=PROMPT,
    domains=["medical"],
    subdomains=subdomains,
    rows=750,
    name="tanyasehat-invent-750",
    training_type="instruction_dataset",
    estimate=True,
)
print("ESTIMATE invent 750:", json.dumps(est.model_dump(), default=str)[:300])
with open("evaluation/invent_estimate_750.json", "w") as f:
    json.dump(est.model_dump(), f, indent=2, default=str)

ds = client.datasets.invent(
    dataset_prompt=PROMPT,
    domains=["medical"],
    subdomains=subdomains,
    rows=750,
    name="tanyasehat-invent-750",
    training_type="instruction_dataset",
)
print("invent 750 started:", json.dumps(ds.model_dump(), default=str)[:400])
with open("evaluation/invent_run_750.json", "w") as f:
    json.dump(ds.model_dump(), f, indent=2, default=str)
print("invent 750 dataset id:", ds.id)
with open("datasets/adaption_invent_750_id.txt", "w") as f:
    f.write(ds.id)
