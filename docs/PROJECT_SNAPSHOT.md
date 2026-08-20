# PROJECT SNAPSHOT

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Current Snapshot](#2-current-snapshot)
- [3. Usage Rules](#3-usage-rules)
- [4. Continuation Notes](#4-continuation-notes)

## 1. Purpose

This document is the current-state snapshot for AI onboarding on TTVH-Tinhluong. It is the shortest safe entry point for a new AI session.

**This document intentionally does not accumulate history.** Every closed ticket gets exactly one line in `PROJECT_PROGRESS.md`; this file only ever holds the current state plus a short continuation note for the ticket in flight. Do not paste multi-paragraph ticket narratives here — that caused the equivalent snapshot in the prior project to grow to 300+ lines over time, and this project explicitly avoids repeating that.

## 2. Current Snapshot

| Field | Value |
| --- | --- |
| Current Phase | `GOVERNANCE-BOOTSTRAP — standing up the AI collaboration document set (README_AI.md, AI_COLLABORATION_PROTOCOL.md, DEVELOPE_PROMT_STANDARD.md, PO_UI_ACCEPTANCE_WORKFLOW.md, DEVELOPE_DOCUMENTATION_STANDARD.md, PROJECT_SNAPSHOT.md, CLAUDE.md) adapted from a prior standardized project.` |
| Current Ticket | `GOVERNANCE-BOOTSTRAP-001 — create and commit the governance document set on branch claude/project-document-workflow-kq9au0.` |
| Next Ticket | `None — awaiting Product Owner review/merge of GOVERNANCE-BOOTSTRAP-001, then normal ticket flow begins.` |
| Last PO Status | `Product Owner approved the adaptation plan: dedicated UI/UX executor = Antigravity (Gemini); flat docs/ structure (no subfolders); file #5 renamed to DEVELOPE_DOCUMENTATION_STANDARD.md. Pushed to origin/claude/project-document-workflow-kq9au0 and verified (PR #2, open); commit history is in PROJECT_PROGRESS.md, not duplicated here. Independent Opus review completed with 3 content defects found and fixed same session (see PROJECT_PROGRESS.md); awaiting PO review/merge.` |
| Current Branch | `claude/project-document-workflow-kq9au0` |
| Current Manifest | `None — this bootstrap ticket is documentation-only and does not require a docs/TICKET_*_MANIFEST.md file.` |
| Current State | `Documentation-only. No product code, schema, or database changed.` |
| Technical Status | `Not applicable — no build/test surface touched by this ticket.` |
| Runtime Status | `Not applicable.` |
| PO UI Check Required | `No — this ticket produces no visible product/UI change; it only adds governance documents.` |
| PO Product Status | `Not yet reviewed.` |
| Last Closed Ticket | `None — this is the first governance ticket recorded in this snapshot.` |
| Last Closed Manifest | `Not applicable.` |
| Governance Version | `V1 (TTVH-Tinhluong adaptation of the prior project's Governance V2 model)` |
| Last Updated | `2026-08-20` |

## 3. Usage Rules

- Read this document immediately after `README_AI.md`.
- Treat this document as the single live project-state snapshot for AI onboarding.
- Do not infer current state from chat history when this snapshot is available.
- Do not use this document to override `PROJECT_RULES.md`, frozen architecture, or Product Owner decisions.
- Whenever `Current Ticket` changes (a ticket closes or a new ticket activates), append exactly one new line to `PROJECT_PROGRESS.md`'s ticket history in the same update; never edit or delete prior lines. This snapshot does not itself keep historical entries — if a continuation note below grows past a short paragraph, move the excess into `PROJECT_PROGRESS.md` instead of leaving it here.
- `Claude Code` reads this document as its single live-state source instead of re-reading the full `README_AI.md` chain every session; see `CLAUDE.md` for the condensed onboarding equivalent.

## 4. Continuation Notes

This snapshot is intentionally narrow. It exists to answer only the questions a fresh AI needs in order to continue: where the project is, what ticket is active, what comes next, what branch is active, what (if any) manifest governs the current reading scope.

Bootstrap note (`2026-08-20`): Product Owner requested the AI collaboration document set be rebuilt for TTVH-Tinhluong, modeled on a prior standardized project (`tntTan2292/TTVH-DHCL`, branch `codex/da-impl-006`). Roles were adapted rather than copied verbatim: Product Owner unchanged; `Claude` remains CTO/Coordinator; `Claude Code` remains the backend/data/tests/docs/Git executor; `Antigravity (Gemini)` is the dedicated UI/UX + Windows-launcher-runtime executor (Product Owner-confirmed, same tool/model pairing as the prior project); `Codex` is preserved as legacy/non-default, consistent with its existing footprint in `AGENTS.md`/`AGENTS.full.md`. Structural change from the source project: governance documents live flat inside `docs/` (Product Owner decision) rather than under a `01_GOVERNANCE/`/`10_TICKETS/` subfolder split; `docs/DOCUMENT_INDEX.md` and the `docs/TICKET_<NAME>_MANIFEST.md` naming convention keep them discoverable without subfolders. `docs/CODEX_PROMPT_STANDARD.md` and `docs/CODEX_DOCUMENTATION_STANDARD.md` equivalents were renamed to `docs/DEVELOPE_PROMT_STANDARD.md` and `docs/DEVELOPE_DOCUMENTATION_STANDARD.md` per explicit Product Owner instruction. The source project's `AUTO-BACKFILL-UI_PLAN.md` was not copied (it was ticket-specific to that project) — it was replaced by a generic, reusable `docs/TICKET_MANIFEST_TEMPLATE.md` illustrating the same Backend-first → UI-second delivery pattern. A separate `PO_FINDINGS_REGISTER.md` file was folded into `docs/PO_UI_ACCEPTANCE_WORKFLOW.md` Section 7 instead of kept standalone, to avoid growing the flat `docs/` folder with a file that is empty until the first PO finding exists.
