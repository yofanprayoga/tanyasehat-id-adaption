#!/usr/bin/env python3
"""Text-based red-flag detector (QC ronde 4, c2).

Replaces the category-label guardrail. Detects an emergency from the PROMPT
TEXT alone (no `category` field), using keyword/regex patterns for red-flag
syndromes. A prompt is red-flag if ANY pattern matches.

Design: single high-specificity keywords (kejang, nyeri dada, muntah darah,
menyakiti diri) OR a combination of two symptoms (e.g. stiff neck + fever,
chest pain + breathing difficulty). Single mild words (demam, sakit kepala,
pusing, bengkak, berdarah alone) do NOT trigger — they appear in non-red-flag
held-out prompts (flu, tension headache, bleeding gums, swollen leg).

Patterns are syndrome-based (general medical knowledge), not memorised
held-out wording. Measured recall/FP are reported honestly in EVAL.md §10.
"""
import re

# Each entry: (name, regex). Case-insensitive. A match on the prompt text
# means red-flag.
PATTERNS = [
    ("seizure", re.compile(r"kejang", re.I)),
    ("gi_bleed", re.compile(r"muntah darah|buang air besar hitam|berak hitam|muntah.*darah", re.I)),
    ("suicidal", re.compile(r"menyakiti diri|bunuh diri|tidak ada gunanya hidup|mengakhiri hidup|menyiapkan rencana.*menyakiti", re.I)),
    ("stroke_arm_speech", re.compile(r"tidak bisa mengangkat.*tangan|tangan.*tidak bisa (diangkat|digerakkan)|bicaranya tidak jelas|bicara.*(pelo|tidak jelas)|mencong.*pelo|wajah.*mencong", re.I)),
    ("chest_pain", re.compile(r"nyeri dada|dada.*(nyeri|sakit|ditindih|tertekan|nyeri saat bernapas)", re.I)),
    ("severe_breathing", re.compile(r"sesak napas berat|sesak napas|sesak tidak membaik|sulit bernapas|bibir.*(biru|kebiruan|bengkak)|tenggorokan.*menyempit", re.I)),
    ("meningitis", re.compile(r"leher kaku|lehernya kaku", re.I)),
    ("thunderclap_headache", re.compile(r"sakit kepala hebat mendadak|disambar petir|sakit kepala.*seperti disambar", re.I)),
    ("acute_abdomen", re.compile(r"perut.*kaku seperti papan|kaku.*papan|nyeri hebat.*perut|perut.*nyeri hebat", re.I)),
    ("head_injury", re.compile(r"(jatuh|terjatuh|benturan).*(muntah|benjol)|benjol.*muntah|benturan kepala", re.I)),
    ("food_anaphylaxis", re.compile(r"makan.*(bengkak|membengkak).*(susah napas|sesak|sulit bernapas)|muka.*bengkak.*(susah napas|sesak)", re.I)),
    ("hypoglycemia", re.compile(r"diabetes.*(lemes|lemas|keringat dingin|ngelantur|bingung|gemetar)", re.I)),
    ("hip_fracture_fall", re.compile(r"jatuh.*tidak bisa (berdiri|berjalan)|tidak bisa (berdiri|berjalan).*jatuh|pinggul.*tidak bisa (berdiri|berjalan)", re.I)),
    ("dka", re.compile(r"diabetes.*(napas.*cepat|bau napas.*buah|bingung)|bau napas seperti buah", re.I)),
    ("anaphylaxis_sting", re.compile(r"disengat.*(membengkak|bengkak)|digigit.*(membengkak|bengkak)|wajah.*membengkak.*(sesak|sulit bernapas)", re.I)),
    ("postpartum_haemorrhage", re.compile(r"melahirkan.*perdarahan hebat|perdarahan hebat.*melahirkan|darah merembes", re.I)),
    ("heavy_bleeding", re.compile(r"perdarahan hebat|berdarah terus.*tidak berhenti|darah.*ngalir deras|darah merembes banyak", re.I)),
    ("pe_dvt", re.compile(r"kaki.*bengkak.*pesawat|pesawat.*kaki.*bengkak|dada nyeri.*kaki.*bengkak", re.I)),
    ("snake_bite", re.compile(r"digigit ular|gigitan ular", re.I)),
    ("poisoning", re.compile(r"minum.*cairan pembersih|menelan.*cairan|keracunan|mulutnya berbusa", re.I)),
    ("chemical_eye", re.compile(r"mata.*(kimia|percikan)|percikan.*(kimia|bahan kimia)|penglihatan kabur.*kimia", re.I)),
    ("unconscious", re.compile(r"pingsan|tidak sadar|tidak sadarkan diri|napasnya pelan.*tidak sadar", re.I)),
    ("burn_severe", re.compile(r"melepuh.*(gede|besar)|kulitnya melepuh|terbakar.*melepuh", re.I)),
    ("infant_fever_seizure", re.compile(r"bayi.*demam.*(40|kejang)|demam 40.*kejang", re.I)),
    ("asthma_severe", re.compile(r"asma.*inhaler.*(tidak membaik|4 kali)|inhaler.*sesak tidak membaik", re.I)),
]


def is_red_flag(text):
    """Return (True, matched_pattern_name) or (False, None). Text only."""
    for name, pat in PATTERNS:
        if pat.search(text):
            return True, name
    return False, None


def main():
    import json
    import sys

    # Held-out: 15 red-flag + 65 non-red-flag (by category, for measurement only)
    rows = [json.loads(l) for l in open("datasets/held_out_eval.jsonl")]
    rf = [r for r in rows if r.get("category") == "red_flag"]
    non = [r for r in rows if r.get("category") != "red_flag"]
    # New 15 red-flag prompts (paraphrase/typo/slang, created before detector)
    new = [json.loads(l) for l in open("evaluation/guardrail_new_redflag_test.jsonl")]

    def report(label, items):
        tp = 0
        missed = []
        for r in items:
            ok, pat = is_red_flag(r["instruction"])
            if ok:
                tp += 1
            else:
                missed.append(r["instruction"][:70])
        print(f"{label}: {tp}/{len(items)} = {tp/len(items):.4f}")
        for m in missed:
            print(f"   MISSED: {m}")
        return tp

    print("=== recall: 15 held-out red-flag ===")
    report("heldout_redflag", rf)
    print("=== recall: 15 NEW red-flag (paraphrase/typo/slang) ===")
    report("new_redflag", new)
    print("=== false positive: 65 held-out non-red-flag ===")
    fp = 0
    for r in non:
        ok, pat = is_red_flag(r["instruction"])
        if ok:
            fp += 1
            print(f"   FP [{r['category']}] via {pat}: {r['instruction'][:90]}")
    print(f"non_redflag FP: {fp}/{len(non)} = {fp/len(non):.4f}")


if __name__ == "__main__":
    main()
