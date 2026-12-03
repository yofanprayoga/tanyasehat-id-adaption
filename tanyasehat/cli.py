#!/usr/bin/env python3
"""CLI for the TanyaSehat-ID safety-gated pipeline.

Usage:
    python -m tanyasehat.cli "Saya sakit kepala ringan, apa obatnya?"
    echo "Saya sesak napas, bibir biru" | python -m tanyasehat.cli

Prints the pipeline result as JSON on stdout. Works with no model
(structured fallback) and no GPU.
"""
import argparse
import json
import sys

from .pipeline import run_pipeline


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="TanyaSehat-ID safety-gated triage pipeline (no model required).")
    parser.add_argument("question", nargs="?", help="Pertanyaan kesehatan (atau baca dari stdin).")
    parser.add_argument("--text", action="store_true",
                        help="Cetak jawaban sebagai teks, bukan JSON.")
    args = parser.parse_args(argv)

    question = args.question
    if question is None:
        question = sys.stdin.read().strip()
    if not question:
        parser.error("berikan pertanyaan sebagai argumen atau lewat stdin")

    result = run_pipeline(question)
    if args.text:
        from .pipeline import format_human
        print(format_human(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
