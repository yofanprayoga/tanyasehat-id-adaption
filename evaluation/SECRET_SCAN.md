# Secret scan evidence

## Round 2 (2026-11-30, gitleaks 8.28.0) — as originally recorded

### Git history — CLEAN at the time
- Command: `gitleaks git --report-format json --report-path evaluation/gitleaks_git_report.json`
- Result: **17 commits scanned (~29.10 MB), 0 findings**.
- Note: this scan ran BEFORE the worktree report below was committed, so it
  did not see that file. See the incident section for what that missed.

### Working tree — 1 finding, NOT a leak
- Command: `gitleaks detect --source . --no-git`
- Result: **1 finding: `.env` line 1, rule `generic-api-key`** (the Adaption API key).
- Why this is not a leak:
  - `.env` is **untracked** and **git-ignored** (`.gitignore:2:*.env`).
  - File mode **600** (`-rw-------`), lives only on this VM.
  - The key is the credential the SDK needs; it belongs in `.env` and nowhere else.
- Independent grep check (API-key patterns `af_…`, `sk-…`, `AKIA…`, `ghp_…`,
  `hf_…`) over the working tree (excluding `.venv`, `.git`): **0 findings**.

## INCIDENT (found 2026-12-01, during the ronde 4 scan) — key in git history

**What happened.** Gitleaks embeds the actual secret value in its report
file's `"Secret"` field. The round-2 worktree report
(`evaluation/gitleaks_worktree_report.json`) therefore contained the real
Adaption API key — and that file was committed in `fe157d0` (2026-11-30).
The key then lived in local git history in 5 commits (`fe157d0`,
`ba9694b`, `473d711`, `5064acc`, `268164c`), all in that one file.
A re-run of `gitleaks git` on 2026-12-01 found **2 findings** (the same key,
twice, in that file). The v3 commit `c6b0ce0` also briefly contained the key
in a freshly generated `evaluation/gitleaks_git_report.json` (same cause:
the report embeds found secrets) before the purge.

**Exposure.** The repository has **no remote and was never pushed** to
GitHub or anywhere else. The key never left this VM. Exposure was
local-only. (This is verified: `git remote -v` is empty; `git branch -a`
shows only local `master`.)

**Remediation (2026-12-01).**
1. Deleted both report files from tracking.
2. `git filter-branch --index-filter` removed both files from ALL history;
   `refs/original/` deleted, reflog expired, `git gc --prune=now`.
   HEAD rewritten `c6b0ce0` → `d85f4af` (v3 commit, same content minus the
   two report files). All commit hashes from `fe157d0` onward changed.
3. Verified by direct search over every commit in the rewritten history:
   the key string appears **0 times**.
4. Re-ran gitleaks 8.28.0 after the purge: `gitleaks git` → **0 findings**;
   `gitleaks detect` (worktree) → **0 findings**.
5. Prevention: gitleaks report files are now git-ignored
   (`.gitignore`: `evaluation/gitleaks_*` — widened in ronde 5 after a
   pattern gap was found: the first patterns missed filenames without
   'report' in them). **Never commit a gitleaks report — it embeds the
   secrets it finds.** No gitleaks report file is tracked anymore.

**Open precaution.** The key was only ever on this VM, but as good practice
the Adaption API key should be **rotated** (new key in the Adaption
dashboard, update `.env`). This needs Yofan's hands (Adaption account
access) — it is NOT done yet. Until rotation, the old key remains the live
credential in `.env` (mode 600, git-ignored).

## Ronde 4 (2026-12-01, v3 commit) — corrected
- gitleaks 8.28.0 `protect --staged` on the v3 commit: **0 findings**.
- gitleaks 8.28.0 `git` (full history, re-run BEFORE the purge): **2 findings**
  — the incident above. After the purge: **0 findings**.
- `.env` remains untracked, git-ignored, mode 600.

## Ronde 5 (2026-12-01, pre-push verification)
- `git reflog expire --expire=now --all && git gc --prune=now --aggressive`
  run again; fresh clone to `/tmp/tanyasehat-clean-clone-v3` (25 commits,
  HEAD `3400842`).
- gitleaks 8.28.0 on the CLONE: `gitleaks git` → **24 commits scanned,
  0 findings ("no leaks found")**; `gitleaks detect` (clone worktree) →
  **0 findings**. (Reports live in /tmp, not committed — gitleaks reports
  are git-ignored by rule.)
- `.gitignore` proof: `git check-ignore -v .env` → `.gitignore:2:*.env`;
  `git check-ignore -v evaluation/gitleaks_git_report.json` →
  `.gitignore:15:evaluation/gitleaks_*`; same for
  `gitleaks_worktree_report.json`, `gitleaks_staged_v3.json`,
  `gitleaks_clean.json`. `git ls-files .env` → empty (untracked).

## Conclusion (current)
The repository as it would be pushed contains **zero secrets** (verified
after the purge: history scan 0 findings, worktree scan 0 findings). The
only credential lives in the git-ignored, mode-600 `.env` on this VM.
