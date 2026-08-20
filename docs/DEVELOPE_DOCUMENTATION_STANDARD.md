# DEVELOPE DOCUMENTATION STANDARD

Renamed from the legacy `CODEX_DOCUMENTATION_STANDARD.md` naming convention (per Product Owner decision, the "Codex" label is dropped from filenames while `Codex` itself remains a legacy/non-default executor — see `docs/AI_COLLABORATION_PROTOCOL.md` Section 2).

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Scope](#2-scope)
- [3. Reading Order](#3-reading-order)
- [4. Update Order](#4-update-order)
- [5. Stop Conditions](#5-stop-conditions)
- [6. SSOT Rule](#6-ssot-rule)
- [7. Commit and Report Standard](#7-commit-and-report-standard)
- [8. Flat `docs/` Structure Rule](#8-flat-docs-structure-rule)

## 1. Purpose

This document standardizes how any executor (Claude Code, Antigravity, or an explicitly authorized Codex) must read, update, and stop when working in TTVH-Tinhluong.

The goal is to make every session deterministic and safe by forcing the workflow to start from:

`README_AI.md` → `docs/PROJECT_SNAPSHOT.md` → current ticket manifest (if any)

## 2. Scope

This standard applies to every ticket in TTVH-Tinhluong. It defines: which documents are read first; which documents may be updated; when to stop and escalate; how to commit and report changes. It does not change business/payroll rules, frozen architecture, runtime contracts, or PO approval rules.

## 3. Reading Order

Every executor must read in this order:

1. `README_AI.md`
2. `docs/DEVELOPE_PROMT_STANDARD.md` before writing or acting on any execution prompt
3. `docs/PROJECT_SNAPSHOT.md`
4. the current ticket manifest referenced by `docs/PROJECT_SNAPSHOT.md`, if one exists
5. `PROJECT_RULES.md` and `AGENTS.md`/`AGENTS.full.md` when the ticket touches business rules or data-safety scope
6. only the Required Reading listed in the manifest, or the files named directly in the execution prompt for manifest-less local defects

Must not: search random documents first; expand reading scope without instruction; skip `docs/PROJECT_SNAPSHOT.md`; infer missing state from memory or chat history.

Exception for Claude Code only: a Claude Code session may substitute reading `CLAUDE.md` for a full re-read of steps 1-2 every session, per `CLAUDE.md` Section 3. This exception is specific to the executor Claude Code and does not apply to Antigravity or Codex.

## 4. Update Order

May update only documents explicitly allowed by the current ticket/manifest scope, or the standard governance documents this protocol names (`docs/PROJECT_SNAPSHOT.md`, `PROJECT_PROGRESS.md`, `docs/DOCUMENT_INDEX.md`, `CLAUDE.md` when applicable).

Update order:

1. identify the exact ticket
2. read `docs/PROJECT_SNAPSHOT.md`
3. read the current ticket manifest, if any
4. read only required supporting documents (`PROJECT_RULES.md`, `AGENTS.md`/`AGENTS.full.md`, existing technical docs under `docs/`)
5. update only the allowed documents
6. validate consistency
7. commit one ticket in one commit
8. push only after validation passes

Must not update unrelated documents, even if they appear helpful.

## 5. Stop Conditions

Must stop and ask for help or escalate when:

- a frozen business/payroll rule in `PROJECT_RULES.md` conflicts with ticket instructions
- frozen architecture would need to change
- the ticket manifest and the ticket scope conflict
- a required document is missing or unreadable
- PO approval is required before proceeding
- the update would expand scope beyond the ticket
- the ticket named in a generated prompt does not match the Current Ticket in `docs/PROJECT_SNAPSHOT.md`

Must not continue by guessing when a stop condition is present.

## 6. SSOT Rule

One source of truth per responsibility:

- `docs/PROJECT_SNAPSHOT.md` owns live project state
- the current ticket manifest (when one exists) owns ticket reading scope
- `PROJECT_RULES.md` owns frozen business/payroll rules
- `AGENTS.md`/`AGENTS.full.md` own data-safety and Codex scope rules
- `docs/PO_UI_ACCEPTANCE_WORKFLOW.md` Section 7 (PO Findings Register) owns PO finding traceability
- `PROJECT_PROGRESS.md` owns the append-only ticket history

Must not copy live status into multiple documents unless the workflow explicitly requires it. The `Additional PO/User Decision` field may only carry temporary execution clarification — it must not be used to change business rules, scope, contracts, PO acceptance, or frozen behavior.

## 7. Commit and Report Standard

Commits must follow: one ticket = one commit; commit message must describe the ticket outcome; commit scope must match the ticket scope; no unrelated files should be staged.

Reports must include: files changed, business impact, governance summary, validation result, Git status, documentation updated, commit hash, GitHub URLs when available.

## 8. Flat `docs/` Structure Rule

Per explicit Product Owner decision, TTVH-Tinhluong keeps governance documents flat inside `docs/`, alongside the project's existing technical documentation (`ARCHITECTURE_CURRENT.md`, `SYSTEM_MAP_FOR_AI.md`, `RUNBOOK_LAN_OPERATION.md`, etc.) — there is no `01_GOVERNANCE/`/`10_TICKETS/` subfolder split.

To keep this discoverable without subfolders:

- governance documents are registered in `docs/DOCUMENT_INDEX.md` under a dedicated "Governance" group
- ticket manifests substantial enough to need one are named `docs/TICKET_<TICKET-NAME>_MANIFEST.md` (see `docs/TICKET_MANIFEST_TEMPLATE.md`), so they sort and grep together despite being flat
- small local defects do not need a manifest file at all — the execution prompt plus one `PROJECT_PROGRESS.md` line is sufficient

This is a structural simplification only; it does not remove or weaken any rule, gate, or reporting channel defined by `docs/AI_COLLABORATION_PROTOCOL.md`, `docs/DEVELOPE_PROMT_STANDARD.md`, or `docs/PO_UI_ACCEPTANCE_WORKFLOW.md`.
