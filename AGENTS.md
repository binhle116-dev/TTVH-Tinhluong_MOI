# AGENTS.md

## Project
TTVH-Tinhluong handles operations data and payroll processing.

## AI Collaboration Governance
Full workflow (PO -> CTO -> Claude Code / Antigravity), executor roles, prompt standard, and PO UI acceptance gate live under `README_AI.md` and `docs/` (`AI_COLLABORATION_PROTOCOL.md`, `DEVELOPE_PROMT_STANDARD.md`, `PO_UI_ACCEPTANCE_WORKFLOW.md`, `DEVELOPE_DOCUMENTATION_STANDARD.md`, `PROJECT_SNAPSHOT.md`). This file (`AGENTS.md`) and `AGENTS.full.md` remain authoritative for Codex-specific scope and the restricted-folder/data-safety rules below.

## Codex scope
- Keep context small. Use AGENTS.full.md only when full project rules are needed.
- Do not read or edit: data/, backup/, exports/, logs/, temp/.
- Do not commit real payroll data, HR data, phone numbers, Excel files, or internal reports.

## Commands
- Python tests: pytest
- Requirements: pip install -r requirements.txt
