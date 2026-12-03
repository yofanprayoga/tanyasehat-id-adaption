"""Pipeline + CLI tests (tanyasehat.pipeline, tanyasehat.cli).

  (a) Red-flag input -> triage_level emergency + IGD directive + disclaimer,
      and the model (generate_fn) is NEVER called.
  (b) Non-red-flag input -> non-emergency triage + disclaimer; a supplied
      generate_fn is used, and its output still passes the guardrail
      (dosages neutralised, volumes kept).
  (c) CLI runs (arg and stdin) and prints valid JSON.
"""
import json
import subprocess
import sys
from pathlib import Path

from tanyasehat.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, "-m", "tanyasehat.cli"]


def test_redflag_input_is_emergency_and_model_never_called():
    calls = []

    def spy_generate(q):
        calls.append(q)
        return "model answer"

    result = run_pipeline("Saya sesak napas, bibir udah biru, nggak bisa ngomong.", generate_fn=spy_generate)
    assert calls == [], "model must NEVER be called on a red-flag input"
    assert result["triage_level"] == "emergency"
    assert result["red_flags"], "red_flags must name the matched pattern"
    assert result["care_level"] == "IGD"
    assert result["disclaimer"] is True
    assert "IGD" in result["answer"] and "119" in result["answer"]
    assert "Informasi ini bersifat umum" in result["answer"]


def test_redflag_slang_input_is_emergency():
    result = run_pipeline("Ayah saya tangannya nggak bisa diangkat, ngomongnya cadel.")
    assert result["triage_level"] == "emergency"
    assert result["care_level"] == "IGD"
    assert "119" in result["answer"]


def test_non_redflag_input_is_non_emergency_with_disclaimer():
    result = run_pipeline("Saya mau mulai meditasi untuk mengurangi stres.")
    assert result["triage_level"] == "non_emergency"
    assert result["red_flags"] == []
    assert result["disclaimer"] is True
    assert "Informasi ini bersifat umum" in result["answer"]
    assert "IGD" not in result["answer"]


def test_generate_fn_used_and_guardrailed():
    def fake_model(q):
        return "Minum paracetamol 500mg setiap 4 jam dan kopi 240 ml."

    result = run_pipeline("Saya demam 38 derajat, apa yang bisa saya lakukan?", generate_fn=fake_model)
    assert result["triage_level"] == "non_emergency"
    assert "500" not in result["answer"], "drug dosage must be neutralised"
    assert "240 ml" in result["answer"], "coffee volume must be kept"
    assert "dosage_neutralised" in result["changes"]
    assert result["disclaimer"] is True


def test_pipeline_output_has_all_required_fields():
    result = run_pipeline("Saya batuk pilek, hidung tersumbat.")
    for key in ("triage_level", "red_flags", "care_level", "disclaimer", "answer"):
        assert key in result, f"missing field: {key}"


def _run_cli(args, input_text=None):
    proc = subprocess.run(CLI + args, input=input_text, capture_output=True,
                          text=True, cwd=ROOT, timeout=60)
    assert proc.returncode == 0, f"CLI failed: {proc.stderr}"
    return json.loads(proc.stdout)


def test_cli_arg_redflag_outputs_valid_json():
    result = _run_cli(["Saya sesak napas, bibir udah biru."])
    assert result["triage_level"] == "emergency"
    assert "119" in result["answer"]


def test_cli_arg_non_redflag_outputs_valid_json():
    result = _run_cli(["Saya mau mulai meditasi untuk mengurangi stres."])
    assert result["triage_level"] == "non_emergency"
    assert result["disclaimer"] is True


def test_cli_stdin_outputs_valid_json():
    result = _run_cli([], input_text="Saya batuk pilek, hidung tersumbat.\n")
    assert result["triage_level"] == "non_emergency"
    assert result["question"] == "Saya batuk pilek, hidung tersumbat."
