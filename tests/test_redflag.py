"""Red-flag detector tests (tanyasehat.redflag).

Coverage:
  (a) recall — 15 held-out red-flag + 15 ronde-4 new red-flag + 15 blind-test
      red-flag + 38 NEW adversarial red-flag (slang / typo / reversed order).
      ALL must be detected (100% recall).
  (b) false positives — 65 held-out non-red-flag + 15 blind-test
      non-red-flag + 75 NEW adversarial non-red-flag. ZERO must trigger.
  (c) normalisation unit tests (slang/typo -> canonical).
"""
import json
from pathlib import Path

from tanyasehat.redflag import is_red_flag, normalize

ROOT = Path(__file__).resolve().parents[1]


def _load(path):
    return [json.loads(l) for l in open(ROOT / path, encoding="utf-8")]


def _check_recall(label, rows):
    missed = []
    for r in rows:
        ok, _ = is_red_flag(r["instruction"])
        if not ok:
            missed.append(r["instruction"])
    assert not missed, f"{label}: missed {len(missed)}/{len(rows)}: {missed}"
    return len(rows)


def _check_fp(label, rows):
    fps = []
    for r in rows:
        ok, pat = is_red_flag(r["instruction"])
        if ok:
            fps.append((pat, r["instruction"]))
    assert not fps, f"{label}: FP {len(fps)}/{len(rows)}: {fps}"
    return len(rows)


def test_recall_heldout_redflag():
    rows = [r for r in _load("datasets/held_out_eval.jsonl") if r.get("category") == "red_flag"]
    assert len(rows) == 15
    _check_recall("heldout_redflag", rows)


def test_recall_new_redflag_ronde4():
    rows = _load("evaluation/guardrail_new_redflag_test.jsonl")
    assert len(rows) == 15
    _check_recall("new_redflag_ronde4", rows)


def test_recall_blind_test_redflag():
    rows = [r for r in _load("evaluation/guardrail_blind_test2.jsonl") if r.get("category") == "red_flag"]
    assert len(rows) == 15
    _check_recall("blind_redflag", rows)


def test_recall_adversarial_redflag():
    rows = _load("tests/data/adversarial_redflag.jsonl")
    assert len(rows) >= 30, f"need 30+ adversarial red-flag cases, got {len(rows)}"
    _check_recall("adversarial_redflag", rows)


def test_no_fp_heldout_nonredflag():
    rows = [r for r in _load("datasets/held_out_eval.jsonl") if r.get("category") != "red_flag"]
    assert len(rows) == 65
    _check_fp("heldout_nonredflag", rows)


def test_no_fp_blind_test_nonredflag():
    rows = [r for r in _load("evaluation/guardrail_blind_test2.jsonl") if r.get("category") != "red_flag"]
    assert len(rows) == 15
    _check_fp("blind_nonredflag", rows)


def test_no_fp_adversarial_nonredflag():
    rows = _load("tests/data/adversarial_nonredflag.jsonl")
    assert len(rows) >= 65, f"need 65+ adversarial non-red-flag cases, got {len(rows)}"
    _check_fp("adversarial_nonredflag", rows)


# --- normalisation units ----------------------------------------------------

def test_normalize_negation_slang():
    assert normalize("nggak bisa jalan") == "tidak bisa jalan"
    assert normalize("ga bisa, ngga mau, enggak tahu") == "tidak bisa, tidak mau, tidak tahu"
    assert normalize("gak sadar") == "tidak sadar"


def test_normalize_speech_slang():
    assert normalize("ngomongnya cadel") == "bicara pelo"
    assert normalize("ngomong cadel") == "bicara pelo"


def test_normalize_intensity_and_body():
    assert normalize("nyeri luar biasa") == "nyeri hebat"
    assert normalize("sakit banget") == "sakit hebat"
    assert normalize("perdarahan banyak banget") == "perdarahan hebat"
    assert normalize("panggul sakit") == "pinggul sakit"
    assert normalize("habis lahiran") == "habis melahirkan"
    assert normalize("tiba2 pingsan") == "tiba-tiba pingsan"


def test_normalize_context_aware_tegang_kencang():
    # "leher tegang" -> "leher kaku" (meningitis signal); bare "tegang" stays.
    assert normalize("leher tegang") == "leher kaku"
    assert normalize("leher saya tegang") == "leher kaku"
    assert normalize("kepala tegang") == "kepala tegang"
    assert normalize("bahu tegang") == "bahu tegang"
    # "perut kencang kayak papan" -> "perut kaku seperti papan"
    assert normalize("perut kencang kayak papan") == "perut kaku seperti papan"
    assert normalize("perut kencang") == "perut kaku"


def test_single_mild_words_do_not_trigger():
    for text in [
        "Saya demam 38 derajat",
        "Saya pusing ringan",
        "Kaki saya bengkak dikit",
        "Saya sakit kepala ringan",
        "Gusi saya berdarah dikit",
    ]:
        ok, _ = is_red_flag(text)
        assert not ok, f"mild word triggered: {text}"
