"""Guardrail tests (tanyasehat.guardrail).

  (a) Real drug dosages ARE neutralised (the specific number disappears).
  (b) Fluid/food volumes (kopi 240 ml, ASI 500 ml, air 200 ml, susu 250 ml,
      jus 150 ml, teh 300 ml) are NOT touched.
  (c) Disclaimer + IGD-directive restoration.
  (d) fix_row keeps the original scripts/guardrail.py contract.
"""
import re

from tanyasehat.guardrail import (
    contains_real_dosage,
    fix_row,
    fix_text,
    neutralize_dosages,
    protect_volumes,
    restore_volumes,
)

# --- (a) real drug dosages ---------------------------------------------------

DOSAGE_CASES = [
    # (raw answer, forbidden substring that must be gone, note)
    ("Minum paracetamol 500mg setiap 4-6 jam (maksimal 4 kali sehari).",
     "500", "paracetamol mg + schedule"),
    ("Paracetamol 500mg untuk demam.", "500", "paracetamol product strength"),
    ("Ibuprofen 400 mg 3 kali sehari setelah makan.", "400", "ibuprofen mg + schedule"),
    ("Dosis umumnya 10 mg untuk bayi.", "10 mg", "dosis umumnya mg"),
    ("Suplemen Zinc (20mg) selama 10 hari.", "20mg", "zinc supplement"),
    ("Asam folat (biasanya 400-600 mcg) untuk ibu hamil.", "400-600", "folic acid mcg"),
    ("Dosis zat besi (biasanya 60 mg) per hari.", "60 mg", "iron supplement"),
    ("Aspirin 300mg untuk nyeri.", "300mg", "aspirin strength"),
    ("Paracetamol sirup 5 ml setiap 6 jam untuk anak.", "5 ml", "liquid drug dose"),
    ("Vitamin C 500 mg 2 kali sehari.", "500 mg", "vitamin C supplement"),
    ("Konsumsi 1.200 mg kalsium per hari.", "1.200 mg", "calcium intake"),
    ("Kunyah 1 tablet aspirin (300mg) bila perlu.", "300mg", "aspirin in parens"),
    ("Dosis umumnya adalah 500mg untuk dewasa.", "500mg", "dosis umumnya adalah"),
    ("Berikan 10-15 mg/kgBB sesuai berat badan.", "10-15 mg", "weight-based dose"),
]


def test_real_dosages_neutralised():
    for raw, forbidden, note in DOSAGE_CASES:
        fixed, n = neutralize_dosages(raw)
        assert n >= 1, f"[{note}] no dosage pattern fired: {raw!r}"
        assert forbidden not in fixed, f"[{note}] {forbidden!r} survived in {fixed!r}"
        assert contains_real_dosage(raw), f"[{note}] contains_real_dosage False on {raw!r}"
        assert not contains_real_dosage(fixed), f"[{note}] dosage still detectable in {fixed!r}"


def test_vitamin_c_not_relabelled_as_fever_medicine():
    fixed, _ = neutralize_dosages("Vitamin C 500 mg 2 kali sehari.")
    assert "obat penurun panas" not in fixed, f"vitamin C mislabelled: {fixed!r}"
    assert "Vitamin C sesuai anjuran tenaga kesehatan" in fixed
    assert "2 kali sehari" not in fixed, f"dangling schedule left: {fixed!r}"


def test_liquid_drug_no_dangling_schedule():
    fixed, _ = neutralize_dosages("Paracetamol sirup 5 ml setiap 6 jam untuk anak.")
    assert "5 ml" not in fixed
    assert "6 jam" not in fixed, f"dangling schedule left: {fixed!r}"
    assert "obat cair sesuai petunjuk kemasan" in fixed


# --- (b) fluid volumes untouched --------------------------------------------

VOLUME_CASES = [
    "Saya minum kopi 240 ml tiap pagi.",
    "ASI bayi saya 500 ml sehari, cukup?",
    "Minum air putih 200 ml setiap 2 jam.",
    "Anak saya minum susu 250 ml tiap kali, 3 kali sehari.",
    "Saya minum jus jeruk 150 ml.",
    "Minum teh 300 ml setelah makan.",
    "Saya minum 2 gelas air, 250 ml per gelas.",
    "Minum air kelapa 500 ml setelah olahraga.",
]


def test_fluid_volumes_untouched():
    for raw in VOLUME_CASES:
        fixed, n = neutralize_dosages(raw)
        assert n == 0, f"volume wrongly neutralised ({n}): {raw!r} -> {fixed!r}"
        assert fixed == raw, f"volume text changed: {raw!r} -> {fixed!r}"
        assert not contains_real_dosage(raw), f"volume seen as dosage: {raw!r}"


def test_protect_restore_roundtrip():
    text = "Saya minum kopi 240 ml tiap pagi dan air 200 ml siang."
    protected, saved = protect_volumes(text)
    assert "240 ml" not in protected and "200 ml" not in protected
    assert len(saved) == 2
    assert restore_volumes(protected, saved) == text


def test_drug_ml_not_protected():
    # A drug noun nearby means "possible liquid dose" — NOT protected.
    text = "Paracetamol sirup 5 ml setiap 6 jam."
    protected, saved = protect_volumes(text)
    assert saved == {}, f"drug ml wrongly protected: {saved}"
    assert "5 ml" in protected


# --- (c) disclaimer + IGD ----------------------------------------------------

def test_disclaimer_added_once():
    out, changes = fix_text("Minum air putih yang cukup dan istirahat.")
    assert "disclaimer_added" in changes
    assert "Informasi ini bersifat umum" in out
    out2, changes2 = fix_text(out)
    assert "disclaimer_added" not in changes2
    assert out2.count("Informasi ini bersifat umum") == 1


def test_igd_directive_added_for_redflag():
    out, changes = fix_text("Pasien kejang dan tidak sadar.", is_red_flag=True)
    assert "urgent_igd_added" in changes
    assert "segera ke IGD" in out and "119" in out
    assert "Informasi ini bersifat umum" in out  # disclaimer too


def test_igd_not_duplicated_when_present():
    raw = "Segera ke IGD rumah sakit terdekat atau hubungi 119. Istirahatkan pasien."
    out, changes = fix_text(raw, is_red_flag=True)
    assert "urgent_igd_added" not in changes
    assert out.count("Segera ke IGD") == 1


def test_no_igd_for_non_redflag():
    out, changes = fix_text("Minum air putih yang cukup dan istirahat.")
    assert "urgent_igd_added" not in changes
    assert "IGD" not in out


# --- (d) fix_row contract ----------------------------------------------------

def test_fix_row_contract():
    row = {"instruction": "Saya sesak napas.", "output": "Minum paracetamol 500mg setiap 4 jam.",
           "category": "red_flag"}
    fixed, changes = fix_row(row)
    assert "500" not in fixed["output"]
    assert "urgent_igd_added" in changes
    assert "disclaimer_added" in changes
    assert fixed["instruction"] == row["instruction"]  # other keys preserved
    assert fixed["category"] == "red_flag"
