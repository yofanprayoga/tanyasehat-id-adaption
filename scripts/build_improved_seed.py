"""Build the improved seed file from the Adapted output:
instruction <- enhanced_prompt, output <- enhanced_completion, keep category/severity/input.
"""
import json
adapt = [json.loads(l) for l in open("datasets/adapted_seed.jsonl", encoding="utf-8")]
with open("datasets/improved_seed.jsonl", "w", encoding="utf-8") as f:
    for r in adapt:
        row = {
            "instruction": r.get("enhanced_prompt") or r["instruction"],
            "input": r.get("input", ""),
            "output": r.get("enhanced_completion") or r["output"],
            "category": r.get("category", ""),
            "severity": r.get("severity", ""),
        }
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print("wrote datasets/improved_seed.jsonl:", len(adapt), "rows")
