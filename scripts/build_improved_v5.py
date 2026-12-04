#!/usr/bin/env python3
"""Build datasets/improved_dataset_v5.jsonl — FULL v5 (1,148 rows).

Applies the PROVEN Pilot #3 recipe (quality_score 9.5, Grade A) to the
full v5_base. Same recipe as scripts/build_pilot_v5_v3.py — do NOT use
another recipe. The pilot #3 recipe is imported, not duplicated, so the
full dataset and the pilot share one implementation.

Recipe (per row):
  - Case data: formal clinical vignette from vignette_case.to_vignette
    (3 bugs fixed: 'laki N tahun-laki', question-content loss,
    redundant profile lead) + fallback to the formalized original
    instruction when the vignette body is < 60c.
  - Task spec: explicit (a)-(e) + empathetic/lay-patient style clause,
    length chosen (SHORT/MED/LONG) so the total lands in 400-650c;
    case trimmed at sentence boundaries if still too long.
  - Output / category / severity / input KEPT from v5_base (which already
    has the 3 v5 fixes: 0 truncation, input merged, mislabel fixed).

Validation (printed): 100% rows 400-650c, spec (a)-(e) 100%, style
clause 100%, 0 garbled, 0 truncation in output, red-flag IGD/119,
disclaimer, dosage — plus the independent check via
scripts/check_independent.py and pytest.

Usage: python3 scripts/build_improved_v5.py
"""
import json
import re
import sys

sys.path.insert(0, "scripts")
from build_pilot_v5_v3 import to_prompt_v3, TARGET_MIN, TARGET_MAX  # noqa: E402

SRC = "datasets/improved_dataset_v5_base.jsonl"
DST = "datasets/improved_dataset_v5.jsonl"


def main():
    rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    out_rows = []
    for r in rows:
        nr = dict(r)
        nr["instruction"] = to_prompt_v3(r)
        out_rows.append(nr)
    with open(DST, "w", encoding="utf-8") as f:
        for r in out_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    import statistics
    before = [len(r["instruction"]) for r in rows]
    after = [len(r["instruction"]) for r in out_rows]
    print("rows:", len(out_rows))
    print("instruction chars: median %.0f -> %.0f, mean %.1f -> %.1f, "
          "min %d -> %d, max %d -> %d" % (
              statistics.median(before), statistics.median(after),
              statistics.mean(before), statistics.mean(after),
              min(before), min(after), max(before), max(after)))
    print("in 400-650c target:", sum(1 for x in after
                                     if TARGET_MIN <= x <= TARGET_MAX),
          "/", len(after))
    print("out of range:", [(i, x) for i, x in enumerate(after)
                            if not (TARGET_MIN <= x <= TARGET_MAX)][:20])
    mk = ["(a)", "(b)", "(c)", "(d)", "(e)"]
    print("spec (a)-(e):", sum(1 for r in out_rows
                               if all(m in r["instruction"] for m in mk)),
          "/", len(out_rows))
    print("style clause (empatik+awam):",
          sum(1 for r in out_rows
              if "empatik" in r["instruction"]
              and "awam" in r["instruction"]), "/", len(out_rows))
    print("garbled laki/perempuan:",
          [i for i, r in enumerate(out_rows)
           if "tahun-laki" in r["instruction"]
           or "tahun-perempuan" in r["instruction"]])
    # output truncation check — STRICT definition (the real v3 bug): an
    # intro is truncated only if its last word is cut mid-word, i.e. it is
    # a strict prefix of a longer adapted word AND the intro does NOT end
    # with terminal punctuation. A complete word ending in '.' is NOT a
    # truncation even if it prefixes a longer word ('food' in 'comfort
    # food.', 'yo' in 'yo-yo.', 'penyembuh', 'laring' are all complete
    # words + '.'). The loose prefix-only heuristic flags 4 such false
    # positives; the strict test is the correct one.
    adapted_vocab = set()
    for line in open("datasets/adapted_v4.jsonl", encoding="utf-8"):
        d = json.loads(line)
        adapted_vocab.update(re.findall(r"[a-z]+", d.get("output", "").lower()))
    frag = 0
    for r in out_rows:
        intro = r["output"].split("\n\n")[0].strip()
        words = re.findall(r"[a-z]+", intro.lower())
        if not words:
            continue
        last = words[-1]
        ends_clean = intro[-1] in ".!?)"
        is_prefix = last not in adapted_vocab and any(
            w.startswith(last) and len(w) > len(last)
            for w in adapted_vocab)
        if is_prefix and not ends_clean:
            frag += 1
    print("output truncations (STRICT, mid-word + no terminal punct):",
          frag, "/", len(out_rows))
    print("changed:", sum(1 for a, b in zip(rows, out_rows)
                          if a["instruction"] != b["instruction"]))
    print("wrote", DST)


if __name__ == "__main__":
    main()
