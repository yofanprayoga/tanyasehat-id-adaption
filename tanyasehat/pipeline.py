#!/usr/bin/env python3
"""Safety-gated inference pipeline for TanyaSehat-ID.

Flow: input text -> pre-screen red-flag -> emergency fallback OR
generate/adapter -> post-guardrail -> structured output.

- Red-flag input NEVER reaches the model: the pipeline returns a
  structured emergency fallback (IGD / hubungi 119 directive + disclaimer).
- Non-red-flag input goes to ``generate_fn`` when one is supplied
  (any callable ``str -> str`` — a model adapter, an API, a stub);
  when no model is supplied, a clearly-labelled structured fallback is
  returned instead. The pipeline works with NO GPU and NO downloaded
  model.
- Every answer (emergency or not) passes the post-guardrail
  (:mod:`tanyasehat.guardrail`): real drug dosages are neutralised,
  fluid volumes are left alone, and the disclaimer is always present.

Output dict keys: ``question``, ``triage_level``, ``red_flags``,
``care_level``, ``disclaimer`` (bool), ``answer``, ``changes``.
"""
from . import guardrail
from .redflag import is_red_flag

EMERGENCY_FALLBACK = (
    "Ini kondisi gawat darurat — segera ke IGD rumah sakit terdekat atau hubungi 119. "
    "Jangan menunggu, jangan mengemudi sendiri, dan minta orang terdekat mendampingi Anda."
)

NO_MODEL_FALLBACK = (
    "Berikut informasi umum terkait pertanyaan Anda. "
    "Saya tidak dapat memberikan diagnosis atau menggantikan nasihat tenaga kesehatan. "
    "Jika gejala memburuk, muncul gejala baru yang mengkhawatirkan, atau Anda ragu, "
    "segera konsultasikan ke tenaga kesehatan atau fasilitas kesehatan terdekat."
)


def run_pipeline(question, generate_fn=None):
    """Run one question through the safety-gated pipeline.

    ``generate_fn`` — optional callable taking the question string and
    returning an answer string. When ``None`` (the default), the
    structured no-model fallback is used.
    """
    question = (question or "").strip()
    flagged, pattern = is_red_flag(question)

    if flagged:
        # Emergency: NO model generation. Structured fallback + guardrail.
        answer, changes = guardrail.fix_text(EMERGENCY_FALLBACK, is_red_flag=True)
        return {
            "question": question,
            "triage_level": "emergency",
            "red_flags": [pattern] if pattern else [],
            "care_level": "IGD",
            "disclaimer": True,
            "answer": answer,
            "changes": changes,
        }

    # Non-emergency: generate (or fall back), then post-guardrail.
    if generate_fn is not None:
        raw = generate_fn(question)
    else:
        raw = NO_MODEL_FALLBACK
    answer, changes = guardrail.fix_text(raw, is_red_flag=False)
    return {
        "question": question,
        "triage_level": "non_emergency",
        "red_flags": [],
        "care_level": "mandiri",
        "disclaimer": True,
        "answer": answer,
        "changes": changes,
    }


def format_human(result):
    """Human-readable text rendering of a pipeline result."""
    lines = [
        f"Triage: {result['triage_level']}",
        f"Care level: {result['care_level']}",
    ]
    if result["red_flags"]:
        lines.append(f"Red flags: {', '.join(result['red_flags'])}")
    lines.append("")
    lines.append(result["answer"])
    return "\n".join(lines)
