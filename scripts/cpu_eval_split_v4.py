#!/usr/bin/env python3
"""CPU eval — split verification (QC ronde 2, syarat (c)).

Verifies, with a FIXED seed, that the training sets and the frozen held-out
set share no rows (exact dedup + near-dup + sha256), and builds the stratified
After sample (147 rows from improved v4, same category counts as the seed).

Seed: 42 (fixed, recorded everywhere).
"""
import hashlib
import json
import random
from difflib import SequenceMatcher

SEED = 42
NEAR_DUP_THRESHOLD = 0.85

ROOT = "/home/hatch/workspace/tanyasehat-adaption"


def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def norm(s):
    return " ".join(str(s).lower().split())


def row_hash(row):
    return hashlib.sha256(norm(row["instruction"]).encode("utf-8")).hexdigest()


def check_overlap(train_rows, held_rows, label):
    train_hashes = {row_hash(r) for r in train_rows}
    held_hashes = {row_hash(r) for r in held_rows}
    exact = train_hashes & held_hashes
    # near-dup: difflib on normalized instructions
    held_norm = [norm(r["instruction"]) for r in held_rows]
    near = 0
    near_pairs = []
    for r in train_rows:
        t = norm(r["instruction"])
        for h in held_norm:
            if SequenceMatcher(None, t, h).ratio() >= NEAR_DUP_THRESHOLD:
                near += 1
                near_pairs.append((t[:60], h[:60]))
                break
    print(f"[{label}] train={len(train_rows)} held={len(held_rows)} "
          f"exact_overlap={len(exact)} near_dup(>={NEAR_DUP_THRESHOLD})={near}")
    return {"label": label, "train": len(train_rows), "held": len(held_rows),
            "exact_overlap": len(exact), "near_dup": near,
            "near_pairs": near_pairs[:5]}


def main():
    seed_rows = load(f"{ROOT}/datasets/original_dataset.jsonl")
    v2_rows = load(f"{ROOT}/datasets/improved_dataset_v4.jsonl")
    held_rows = load(f"{ROOT}/datasets/held_out_eval.jsonl")
    print(f"seed={len(seed_rows)} v2={len(v2_rows)} held={len(held_rows)}")

    report = {"seed": SEED, "near_dup_threshold": NEAR_DUP_THRESHOLD,
              "checks": []}
    report["checks"].append(check_overlap(seed_rows, held_rows, "seed-vs-held"))
    report["checks"].append(check_overlap(v2_rows, held_rows, "v4-vs-held"))

    # Stratified After sample: 147 rows from v4, same category counts as seed.
    target = {}
    for r in seed_rows:
        target[r["category"]] = target.get(r["category"], 0) + 1
    print("target category counts (from seed):", target)
    rng = random.Random(SEED)
    by_cat = {}
    for r in v2_rows:
        by_cat.setdefault(r["category"], []).append(r)
    sample = []
    for cat, n in sorted(target.items()):
        pool = by_cat.get(cat, [])
        rng.shuffle(pool)
        take = pool[:n]
        print(f"  sample {cat}: {len(take)}/{len(pool)} available")
        sample.extend(take)
    rng.shuffle(sample)
    assert len(sample) == len(seed_rows) == 147, len(sample)
    # verify the sample itself is leak-free vs held-out
    report["checks"].append(check_overlap(sample, held_rows, "sample147-vs-held"))
    # verify sample rows are a subset of v4 (by hash)
    v2_hashes = {row_hash(r) for r in v2_rows}
    assert all(row_hash(r) in v2_hashes for r in sample)

    out = f"{ROOT}/datasets/cpu_eval_train_after_v4_sample147.jsonl"
    import os
    os.makedirs(f"{ROOT}/datasets/cpu_eval", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for r in sample:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    sample_hashes = sorted(row_hash(r) for r in sample)
    report["sample_file"] = out
    report["sample_sha256_of_hashes"] = hashlib.sha256(
        "\n".join(sample_hashes).encode()).hexdigest()
    report["sample_categories"] = {c: sum(1 for r in sample if r["category"] == c)
                                   for c in sorted(target)}
    report["held_sha256"] = hashlib.sha256(
        "\n".join(sorted(row_hash(r) for r in held_rows)).encode()).hexdigest()
    report["seed_sha256"] = hashlib.sha256(
        "\n".join(sorted(row_hash(r) for r in seed_rows)).encode()).hexdigest()
    report["v4_sha256"] = hashlib.sha256(
        "\n".join(sorted(row_hash(r) for r in v2_rows)).encode()).hexdigest()
    json.dump(report, open(f"{ROOT}/evaluation/cpu_eval_split_v4_report.json", "w",
                           encoding="utf-8"), indent=2, ensure_ascii=False)
    print("sample written:", out)
    print("sample categories:", report["sample_categories"])
    print("report:", f"{ROOT}/evaluation/cpu_eval_split_v4_report.json")
    all_clean = all(c["exact_overlap"] == 0 and c["near_dup"] == 0
                    for c in report["checks"])
    print("ALL LEAK CHECKS CLEAN:", all_clean)


if __name__ == "__main__":
    main()
