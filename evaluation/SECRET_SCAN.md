# Secret scan evidence (2026-11-30, gitleaks 8.28.0)

## Git history — CLEAN
- Command: `gitleaks git --report-format json --report-path evaluation/gitleaks_git_report.json`
- Result: **17 commits scanned (~29.10 MB), 0 findings** (`evaluation/gitleaks_git_report.json` = `[]`).
- This covers everything that would be pushed to GitHub.

## Working tree — 1 finding, NOT a leak
- Command: `gitleaks detect --source . --no-git`
- Result: **1 finding: `.env` line 1, rule `generic-api-key`** (the Adaption API key).
- Why this is not a leak:
  - `.env` is **untracked** (`git ls-files .env` → empty) and **git-ignored**
    (`.gitignore:2:*.env`; `git check-ignore -v .env` → `.gitignore:2:*.env`).
  - File mode **600** (`-rw-------`), lives only on this VM.
  - The key is the credential the SDK needs; it belongs in `.env` and nowhere else.
  - Report saved to `evaluation/gitleaks_worktree_report.json`.
- Independent grep check (API-key patterns `af_…`, `sk-…`, `AKIA…`, `ghp_…`,
  `hf_…`) over the working tree (excluding `.venv`, `.git`): **0 findings**.

## Conclusion
The repository as it would be pushed contains **zero secrets**. The only
credential lives in the git-ignored, mode-600 `.env` on this VM.

## Ronde 4 (2026-12-01, v3 commit)
- gitleaks 8.28.0 `protect --staged` on the v3 commit: **0 findings**
  (report: `evaluation/gitleaks_staged_v3.json`).
- gitleaks 8.28.0 `git` (full history, re-run): **0 findings**
  (report: `evaluation/gitleaks_git_report.json`, overwritten).
- `.env` remains untracked, git-ignored, mode 600 (the only finding ever
  was `.env` itself in the worktree scan — a credential file, not a leak).
