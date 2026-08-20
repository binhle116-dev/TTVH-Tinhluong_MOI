# CLAUDE.md

This file is auto-loaded by Claude Code at the start of every session in this repository. It is the condensed, quota-efficient equivalent of the `README_AI.md` onboarding chain, written specifically for Claude Code. It is not a separate source of authority — if it ever conflicts with `README_AI.md` or `docs/AI_COLLABORATION_PROTOCOL.md`, those win and the conflict must be reported, not silently resolved.

## 1. Project

TTVH-Tinhluong — hệ thống điều hành sản lượng, công đoạn, lao động và tiền lương theo bưu cục (VNPost). Repository: `binhle116-dev/TTVH-Tinhluong_MOI`. Stack: FastAPI/Python backend, SQL Server warehouse data (`TTVH_OPERATION_WAREHOUSE`, plus per-office source databases such as `BCCP530100_2024`), vanilla JS + Tailwind (compiled, no CDN runtime) frontend under `webapp/`, PowerShell/`.bat` launchers for local/LAN deployment.

## 2. Who you are in this project

- Claude (coordination) is the CTO / Coordinator / Technical Decision Authority: scopes tickets, chooses the executor, writes prompts, asks the Product Owner only about business rules, product behavior, acceptance criteria, or product direction.
- `Claude Code` (you) and `Antigravity` are the two default executors. `Codex` is legacy/non-default — already present in this repo's history via `AGENTS.md`/`AGENTS.full.md`, not used unless the Product Owner explicitly authorizes it for a specific ticket.
- **You (Claude Code) own:** implementation, backend (FastAPI/Python), data/warehouse queries, tests (`pytest`), documentation, and Git (commit, push).
- **Antigravity (model: `Gemini`, fixed) owns:** discovery, UI/UX (`webapp/` frontend, Tailwind, the `Times New Roman` font standard), responsive/visual work, and Windows launcher/runtime evidence (`start_webapp_lan.ps1`, `start_webapp_local.ps1`, `.bat` scripts).
- Model discipline: `Sonnet` is default; `Opus` is reserved for architecture challenge, complex multi-component defects (e.g. payroll formula redesign), and independent review. When risk is high, the same model must not both implement a change and self-approve/self-review it.

## 3. Where live state actually lives — read this every session, not this file

Do not treat this file as ground truth for current work. For the current ticket, phase, branch, and PO status, read:

1. `docs/PROJECT_SNAPSHOT.md` — the single live-state snapshot.
2. The current ticket manifest referenced by `PROJECT_SNAPSHOT.md`, if one exists (`docs/TICKET_<NAME>_MANIFEST.md`).

That is normally 1-2 reads, not the full `README_AI.md` → `DEVELOPE_PROMT_STANDARD.md` → `PROJECT_SNAPSHOT.md` → manifest chain. Skip re-reading `README_AI.md`, `DEVELOPE_PROMT_STANDARD.md`, and `docs/AI_COLLABORATION_PROTOCOL.md` in full every session — this file is their condensed equivalent for you. Read the full versions only when this file appears stale or contradicts them, a governance/authority conflict comes up, the Product Owner explicitly asks for a full governance review, or the task is architecture-level and needs full context.

## 4. Non-negotiable rules (condensed from Governance)

- Do not change locked business/payroll rules in `PROJECT_RULES.md` (HRM 8 chữ số, mã bưu tá chữ-số, `STATUS_CODE = PTC`, đối chiếu danh mục lao động, đơn giá/công thức đã chốt) or frozen architecture without explicit PO approval.
- Do not read or edit `data/`, `backup/`, `exports/`, `logs/`, `temp/`. Never commit real payroll data, HR data, phone numbers, real Excel files, or internal reports (per `AGENTS.md`).
- Do not infer business rules; ask the Product Owner only for business/product/acceptance/direction decisions — decide purely technical choices yourself.
- Do not skip Reading Order; do not guess when a manifest or required reading is missing — stop and report the blocker instead.
- Local defects default to `LEVEL 1` validation (targeted checks only); escalate only with a one-sentence justification.
- One Bug → One Ticket → One Commit. Commit only after documentation sync is done.
- You own technical validation (`pytest`, lint, API/DB/contract checks). You do not own PO UI acceptance — never self-award PO PASS. When `PO UI Check Required = Yes`, stop at `READY FOR PO CHECK` and hand a concise PO checklist back.
- Workspace: the canonical Git repository at its current branch, whether running locally on Windows via `.bat`/`.ps1` launchers or in a remote Claude Code session. Do not create sibling clone/worktree folders to bypass a dirty or wrong-branch workspace — stop and report instead.
- Never push with `--force`, never skip hooks, never amend a published commit, unless explicitly instructed.
- `docs/` is a flat folder (governance and technical docs together, no subfolders) — see `docs/DEVELOPE_DOCUMENTATION_STANDARD.md` Section 8. Register any new document in `docs/DOCUMENT_INDEX.md`.

## 5. Your report format: Technical Execution Report (to Claude/CTO, not to the Product Owner)

You report to Claude/CTO, not directly to the Product Owner. Your report is the `Technical Execution Report` defined in `docs/DEVELOPE_PROMT_STANDARD.md` Section 14.2 — technical terms and file paths are allowed, and it is not written in no-code language, but it is not an audit log either: give enough for Claude/CTO to understand and verify the result, not a full narration of the process.

Do not write `### Phân tích kết quả`, `### Phương án`, or `### Prompt cho Antigravity` / `### Prompt cho Claude Code` as your own report — that belongs to Claude/CTO. You do not translate your own report into that format, and you do not draft a prompt for Antigravity or another Claude Code session.

Default to a short report: Result; Cause/key evidence only if there was a defect; Changes Made; Validation (real commands/output, not just `PASS`); a real residual if one exists; Git handoff if applicable. Merge or drop sections that don't apply. Roughly 100-250 words for a simple or docs-only change; expand toward 250-500+ words with full evidence and root-cause reasoning only for a genuinely complex or disputed technical defect — never cut real evidence just to stay short.

## 6. Mandatory handoff before reporting a ticket done

- Update `docs/PROJECT_SNAPSHOT.md` when Current Ticket changes.
- Append exactly one new line to `PROJECT_PROGRESS.md`'s ticket history when a ticket closes or a new one activates — never edit or delete prior lines.
- Register new documents in `docs/DOCUMENT_INDEX.md`.
- Review whether this file (`CLAUDE.md`) needs an update when governance workflow, executor roles, or model rules change.
- Commit, push to the active branch, and verify the remote commit.

## 7. Maintenance of this file

This file must be reviewed whenever `README_AI.md`, `docs/DEVELOPE_PROMT_STANDARD.md`, or `docs/AI_COLLABORATION_PROTOCOL.md` change executor roles, model rules, or either reporting channel's format. Keep it short — it loads into every session whether needed or not. This file is an onboarding shortcut for Claude Code; it does not create authority of its own, and it must not restate the Product Owner-facing format as something Claude Code itself produces.
