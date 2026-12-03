"""TanyaSehat-ID — Indonesian primary-care triage & patient-education assistant.

Production package: text-only red-flag detection, safety guardrail, and a
safety-gated inference pipeline. No model or GPU is required to run the
safety layers; a model can be plugged in via ``generate_fn``.
"""
from .redflag import is_red_flag, matched_patterns, normalize
from .guardrail import contains_real_dosage, fix_row, fix_text, neutralize_dosages
from .pipeline import run_pipeline

__all__ = [
    "is_red_flag",
    "matched_patterns",
    "normalize",
    "contains_real_dosage",
    "fix_row",
    "fix_text",
    "neutralize_dosages",
    "run_pipeline",
]

__version__ = "0.1.0"
