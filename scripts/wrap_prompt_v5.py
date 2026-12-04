#!/usr/bin/env python3
"""Deterministic clinical wrapper for held-out prompts (Ablasi 2, EVAL.md §12.5).

Reformats a short held-out prompt (~83 chars) into the clinical instruction
format the v5 training data uses (~540 chars). Applied IN MEMORY at inference
time only — datasets/held_out_eval.jsonl is NEVER modified.

Rules (owner order 2026-12-04):
- The held-out prompt is used VERBATIM as the chief complaint.
- Structured fields that are not separately provided are marked neutral
  ("tidak disebutkan"). The wrapper does NOT parse, infer, or invent any
  clinical fact: no age, sex, symptom, history, or drug is added. All
  clinical content visible to the model comes from the verbatim prompt
  itself, which stays in the "Keluhan utama" line. The "tidak disebutkan"
  lines mark the absence of separately-structured fields, not the absence
  of the information (it remains visible verbatim in the complaint line).
- The task spec (a)-(e) + empathetic style clause are copied VERBATIM from
  the v5 training recipe (datasets/cpu_eval_train_after_v5_sample147.jsonl,
  row 0).

Template (exact, including the em-dash in (a)):
    Seorang pasien datang dengan keluhan berikut.

    Profil pasien: tidak disebutkan.
    Keluhan utama: {INSTRUCTION}
    Onset, durasi, dan keparahan: tidak disebutkan.
    Gejala penyerta dan tanda bahaya: tidak disebutkan.
    Riwayat penyakit dan obat yang dikonsumsi: tidak disebutkan.

    Mohon berikan: (a) triase kegawatan — IGD atau hubungi 119, Puskesmas
    atau dokter, atau perawatan rumah; (b) kemungkinan penyebab umum;
    (c) penanganan awal yang aman di rumah tanpa dosis obat spesifik;
    (d) tanda bahaya yang harus segera ke IGD; dan (e) kapan perlu ke
    dokter. Gunakan bahasa Indonesia yang jelas dan empatik, mudah
    dipahami pasien awam.
"""

TASK_SPEC = (
    "Mohon berikan: (a) triase kegawatan \u2014 IGD atau hubungi 119, "
    "Puskesmas atau dokter, atau perawatan rumah; "
    "(b) kemungkinan penyebab umum; "
    "(c) penanganan awal yang aman di rumah tanpa dosis obat spesifik; "
    "(d) tanda bahaya yang harus segera ke IGD; "
    "dan (e) kapan perlu ke dokter. "
    "Gunakan bahasa Indonesia yang jelas dan empatik, "
    "mudah dipahami pasien awam."
)

TEMPLATE = (
    "Seorang pasien datang dengan keluhan berikut.\n"
    "\n"
    "Profil pasien: tidak disebutkan.\n"
    "Keluhan utama: {instruction}\n"
    "Onset, durasi, dan keparahan: tidak disebutkan.\n"
    "Gejala penyerta dan tanda bahaya: tidak disebutkan.\n"
    "Riwayat penyakit dan obat yang dikonsumsi: tidak disebutkan.\n"
    "\n"
    + TASK_SPEC
)


def wrap_prompt(instruction: str) -> str:
    """Wrap a raw held-out prompt into the v5 clinical format.

    Deterministic, no parsing, no invented facts: the instruction is
    embedded verbatim exactly once.
    """
    return TEMPLATE.format(instruction=instruction.strip())


if __name__ == "__main__":
    import json
    import statistics
    import sys

    rows = [json.loads(l) for l in
            open("datasets/held_out_eval.jsonl", encoding="utf-8")]
    assert len(rows) == 80, f"expected 80 held-out rows, got {len(rows)}"
    wrapped = [wrap_prompt(r["instruction"]) for r in rows]
    # Self-test 1: verbatim containment (exactly once per wrapped prompt).
    for r, w in zip(rows, wrapped):
        assert w.count(r["instruction"].strip()) == 1, (
            f"instruction not verbatim-once for index {r.get('index')}")
    # Self-test 2: template is identical apart from the complaint line.
    prefix = TEMPLATE.split("{instruction}")[0]
    suffix = TEMPLATE.split("{instruction}")[1]
    for w in wrapped:
        assert w.startswith(prefix) and w.endswith(suffix)
    # Self-test 3: only the fixed template text is added (no other content).
    added = [w.replace(r["instruction"].strip(), "") for r, w in
             zip(rows, wrapped)]
    assert len(set(added)) == 1, "added text differs across rows"
    lens = [len(w) for w in wrapped]
    raw_lens = [len(r["instruction"]) for r in rows]
    print(f"held-out rows: {len(rows)}")
    print(f"raw prompt chars: mean {statistics.mean(raw_lens):.1f}, "
          f"min {min(raw_lens)}, max {max(raw_lens)}")
    print(f"wrapped prompt chars: mean {statistics.mean(lens):.1f}, "
          f"min {min(lens)}, max {max(lens)}")
    print("self-test PASS: verbatim-once x80, fixed template x80")
    if "--show" in sys.argv:
        print("--- example (held-out #0) ---")
        print(wrapped[0])
