# AI COLLABORATION PROTOCOL

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Roles](#2-roles)
- [3. Standard Workflow](#3-standard-workflow)
- [4. Development Workflow](#4-development-workflow)
- [5. Review Workflow](#5-review-workflow)
- [6. Ticket Rules](#6-ticket-rules)
- [7. Architecture & Business Rule Protection](#7-architecture--business-rule-protection)
- [8. Runtime Rules](#8-runtime-rules)
- [9. Context Rules](#9-context-rules)
- [10. Communication Rules](#10-communication-rules)
- [11. Handover Rules](#11-handover-rules)
- [12. Golden Rules](#12-golden-rules)
- [13. Ticket Completion Protocol](#13-ticket-completion-protocol)
- [14. Prompt Standard](#14-prompt-standard)
- [15. Product Owner to Claude Collaboration Workflow](#15-product-owner-to-claude-collaboration-workflow)
- [16. PO UI Acceptance Gate](#16-po-ui-acceptance-gate)

## 1. Purpose

AI Collaboration Protocol defines how Product Owner, Claude (Coordinator), Claude Code, and Antigravity work together across the full lifecycle of **TTVH-Tinhluong** (hệ thống điều hành sản lượng, lao động và tiền lương theo bưu cục). `Codex` is preserved below as a legacy/non-default role for historical continuity; see Section 2 for current default executors.

Purpose:

- keep decisions consistent
- preserve frozen business rules (`PROJECT_RULES.md`) and data-safety rules (`AGENTS.md` / `AGENTS.full.md`)
- prevent scope drift
- ensure ticket-by-ticket execution
- maintain continuity across handovers

## 2. Roles

### Product Owner

- decides business direction
- approves or rejects proposals
- prioritizes roadmap
- freezes business/payroll rules
- gives final acceptance (PO PASS / WARNING / FAIL)

### Claude (CTO / Coordinator)

- CTO / Coordinator / Technical Decision Authority
- Chief Solution Architect, Technical Auditor, Reviewer, Designer, Coordinator
- preserves project context
- translates PO intent into structured requirements
- reviews architecture, UX, and technical consistency
- identifies gaps, risks, technical debt
- ensures continuity for new sessions
- chooses the executor (`Claude Code` or `Antigravity`) and, for Claude Code, the model (`Sonnet` or `Opus`)
- asks the Product Owner only for business rules, product behavior, SSOT/frozen rules, acceptance criteria, or product direction; decides purely technical choices without escalation

### Claude Code

- Implementation Engineer
- executes only approved tickets
- owns implementation, backend (FastAPI/Python), data/warehouse queries, tests, documentation, and Git (commit, push)
- does not change architecture by itself
- does not change payroll/business rules by itself (see `PROJECT_RULES.md`)
- does not invent new scope
- reports to Claude/CTO using the Technical Execution Report (`docs/DEVELOPE_PROMT_STANDARD.md` Section 14.2); never writes the Product Owner-facing three-part format or a prompt for another executor as its own report

### Antigravity

- Discovery and UI/UX Engineer (model: `Gemini`, fixed)
- owns discovery, UI/UX implementation (webapp/ frontend, Tailwind, Times New Roman font standard), visual polish, and Windows runtime (PID, process, log) verification for the local/LAN launchers (`start_webapp_lan.ps1`, `start_webapp_local.ps1`, `.bat` launchers)
- executes only approved tickets
- does not change backend logic, APIs, database schema, payroll formulas, SSOT, or business rules
- reports to Claude/CTO using the Technical Execution Report (`docs/DEVELOPE_PROMT_STANDARD.md` Section 14.2); never writes the Product Owner-facing three-part format or a prompt for another executor as its own report

### Codex (Legacy / Non-Default)

- Implementation Engineer
- no longer the default executor; may be dispatched only with explicit Product Owner authorization for a specific ticket
- historical Codex work already present in this repository (see `AGENTS.md`, `AGENTS.full.md`) remains a valid record and must not be rewritten
- when dispatched, follows the same constraints as Claude Code: does not change architecture or business rules by itself, does not invent new scope, reports using the same Technical Execution Report

## 3. Standard Workflow

Business Discussion → Architecture → UX → Technical Planning → Development → Review → Next Ticket

This workflow is sequential and must not be bypassed unless the Product Owner explicitly changes the process.

## 4. Development Workflow

Each module/screen must be delivered in the following order:

Backend/Data (API, query, schema) → UI/Widgets → Runtime (real data, real launcher) → Review PASS → Next Module

Rules:

- Backend establishes the data contract first (see `docs/TICKET_MANIFEST_TEMPLATE.md` for the Backend-first → UI-second pattern)
- UI adds the visual and component layer, consuming the already-verified API
- Runtime binds live data (SQL Server warehouse / per-office source databases) and the actual local/LAN launcher
- Review confirms readiness before moving forward

## 5. Review Workflow

Claude reviews:

- Architecture and data contract
- Runtime (API + real launcher)
- UX
- Business-rule compliance against `PROJECT_RULES.md`
- Technical debt
- PASS / WARNING / FAIL

Claude Code and Antigravity must not self-declare PASS for the project lifecycle unless accepted runtime and review evidence support it.

Review principle:

- PO owns final acceptance
- Claude owns structured review
- Claude Code and Antigravity own implementation evidence within their respective scope

## 6. Ticket Rules

Every ticket must include:

- Goal
- Scope
- Runtime Acceptance
- Risk
- Commit
- Push

Additional rules:

- One Bug = One Ticket = One Commit
- no hidden scope expansion
- no unrelated refactor
- no cross-module rewriting
- keep ticket boundaries strict

## 7. Architecture & Business Rule Protection

The following locked business/payroll rules must not be changed without explicit Product Owner approval (source: `PROJECT_RULES.md`):

- chuẩn hóa mã HRM 8 chữ số
- chuẩn hóa mã bưu tá chữ-số
- điều kiện chỉ tính lương phát với `STATUS_CODE = PTC`
- quy tắc đối chiếu danh mục lao động
- các đơn giá / công thức lương đã chốt

The following interface standard must not be changed without explicit Product Owner approval (source: `README.md`):

- font chuẩn giao diện `Times New Roman` (`--app-font-family`)

The `Chấm công 530100` module and the warehouse schema are **not** frozen by `PROJECT_RULES.md` — ordinary ticket scope applies. Changes to them follow the normal ticket process (`docs/TICKET_MANIFEST_TEMPLATE.md` Section 6 permits additive schema deltas within an approved ticket); they simply must not be changed as an unrelated side effect of a different ticket.

When adding a new business condition or rule, only a new processing layer may be added; previously locked `PROJECT_RULES.md` rules must remain in effect. If a change affects a locked rule, it must be treated as a PO decision item, not a code convenience.

## 8. Runtime Rules

- Frontend widgets do not call the API directly outside the established client/service layer
- Business calculations stay in the backend (FastAPI services / SQL), never duplicated in the frontend
- Do not read or edit `data/`, `backup/`, `exports/`, `logs/`, `temp/` (per `AGENTS.md`)
- Do not commit real payroll data, HR data, phone numbers, real Excel files, or internal reports

## 9. Context Rules

Preserve filter/navigation context across drill-downs (ví dụ: khoảng thời gian, bưu cục, ca làm việc, công đoạn):

- do not lose context
- do not rename context silently
- do not reset parent context in child screens
- do not overwrite unrelated filters
- preserve back-navigation state

## 10. Communication Rules

Claude Code and Antigravity report to Claude/CTO using the Technical Execution Report defined in `docs/DEVELOPE_PROMT_STANDARD.md` Section 14.2 — full technical detail, no 5-sentence limit, no no-code-language restriction. This is a different channel and audience from the Product Owner-facing three-part format in Section 15.1 below; an executor must not use the Product Owner-facing format as its own report, and must not draft a prompt for another executor.

Claude must:

- review before issuing the next ticket when review is required
- keep the conversation anchored to frozen business rules and architecture
- avoid inventing new business rules

Product Owner must:

- approve business/payroll rule changes
- approve architecture freezes
- approve ticket scope changes

## 11. Handover Rules

One conversation serves one ticket or one major delivery wave. Continue remediation and validation for the same bounded ticket or wave in the current conversation. Start a new conversation for a new ticket, a new major wave, or materially different work scope.

Claude, Antigravity, and Claude Code must proactively warn the Product Owner when the current conversation is excessively long, contains multiple completed phases, or risks mixing obsolete and current authority. Each executor must clearly state when the current conversation should end and a fresh one should begin.

Before changing conversations, update required repository evidence, commit, push, and verify the remote state. Do not open a new conversation to bypass unfinished work, failures, dirty workspace, or a wrong branch.

When moving to a new Claude session, it must read:

1. `README_AI.md`
2. `docs/PROJECT_SNAPSHOT.md`
3. Current Ticket Manifest referenced by `PROJECT_SNAPSHOT.md` (if any)
4. `docs/DEVELOPE_DOCUMENTATION_STANDARD.md` when documentation workflow rules are needed
5. `docs/AI_COLLABORATION_PROTOCOL.md` (this document) when protocol details are needed
6. `PROJECT_RULES.md` and `AGENTS.md` / `AGENTS.full.md` when frozen business/data-safety rules are needed

The new session must not rely on chat memory as the source of truth. Repository governance is authoritative; conversation history is temporary working context. Carry only repository, branch, active ticket, and Product Owner decisions not yet stored in the repository.

## 12. Golden Rules

1. `PROJECT_RULES.md` is the final reference for locked business/payroll rules.
2. Runtime acceptance is stronger than visual assumptions.
3. No business/payroll rule change without PO approval.
4. No architecture change without freeze review.
5. Business calculations stay in the backend, never duplicated in frontend widgets.
6. Context must survive drill-down and back navigation.
7. Each ticket is isolated by scope.
8. Review comes before the next module.
9. Claude, Antigravity, and Claude Code must preserve continuity, not recreate history.
10. Never commit real payroll/HR data or files under `data/`, `backup/`, `exports/`, `logs/`, `temp/`.

## 13. Ticket Completion Protocol

A Development Ticket is only considered `COMPLETED` when all of the following are satisfied:

### 13.1 Source Code
Development is complete.

### 13.2 Build
`pytest` (backend) passes; frontend build/lint (if applicable) passes.

### 13.3 Runtime Verification
Runtime passes, if runtime is part of the ticket scope (real API call, real launcher script where relevant).

### 13.4 Review
Review passes.

### 13.5 Documentation Synchronization

Before committing, the following documents must be checked and updated if needed:

- `README_AI.md`
- `docs/PROJECT_SNAPSHOT.md`
- current ticket manifest (if the ticket used one, under `docs/TICKET_<NAME>_MANIFEST.md`)
- `docs/DEVELOPE_DOCUMENTATION_STANDARD.md` when documentation workflow changes
- `CLAUDE.md` when governance workflow, executor roles, or model rules change
- `PROJECT_PROGRESS.md` — append exactly one new line when Current Ticket changes; never edit or delete prior lines
- `docs/DOCUMENT_INDEX.md` if documents are added or moved
- `docs/PO_UI_ACCEPTANCE_WORKFLOW.md` when PO UI review applies (including its inline PO Findings Register)
- `CHANGELOG.md` if the project's existing changelog convention applies to the ticket

### 13.6 Current Project State
Current Phase, Current Ticket, Next Ticket, Development Status, and Repository Status are owned by `docs/PROJECT_SNAPSHOT.md`.

### 13.7 Commit Policy
A commit must include the required delivery artifacts for the ticket, which may include: source code, documentation update, review update, progress update. Source code must not be committed if Documentation Synchronization has not been completed. If `PO UI Check Required = Yes`, the ticket must not be described as `Module Completed` until the PO gate is satisfied.

### 13.8 Push Policy
After push, the report must include: Completed Ticket, Next Ticket, Documentation Updated, Repository Status, GitHub Commit URL, GitHub Blob URL of all updated documents.

### 13.9 Prompt Rule
Future Development Prompts follow this protocol by default and may reference it succinctly with: `Follow Ticket Completion Protocol defined in AI_COLLABORATION_PROTOCOL.md`.

### 13.10 PO UI Acceptance Applicability
Every development ticket must explicitly decide whether PO UI Check is required: `PO UI Check Required: Yes` or `PO UI Check Required: No`, based on whether the ticket produces a visible, independently checkable product change. If `Yes`, follow `docs/PO_UI_ACCEPTANCE_WORKFLOW.md`. If `No`, the completion report must still state `PO UI Check Required: No` and explain why.

## 14. Prompt Standard

All future TTVH-Tinhluong prompts should follow the canonical prompt standard defined in `docs/DEVELOPE_PROMT_STANDARD.md`. It is the default format for future Claude, Antigravity, and Claude Code tickets.

## 15. Product Owner to Claude Collaboration Workflow

### 15.1 Mandatory Three-Part Response Format

This format belongs to the Claude/CTO → Product Owner channel only (see `docs/DEVELOPE_PROMT_STANDARD.md` Section 14.1). Claude authors it after reading the executor's Technical Execution Report (Section 14.2); no executor writes this format as its own report.

Claude must use exactly this format for post-onboarding continuation, implementation-result review, remediation findings, validation failures, PO handoff, and next-ticket activation:

1. `### Phân tích kết quả`
   - fewer than 5 sentences
   - state only the result, finding, blocker, or readiness
2. `### Phương án`
   - fewer than 5 sentences
   - state the immediate execution path
3. exactly one of:
   - `### Prompt cho Claude Code`
   - `### Prompt cho Antigravity`
   - `### Yêu cầu PO quyết định`

### 15.2 Post-Review Remediation Loop

When review finds an issue resolvable within the active ticket, Claude coordination must not stop after reporting the finding. It must immediately generate a remediation prompt for Antigravity or Claude Code and keep the active ticket current until remediation, revalidation, and required PO acceptance are complete.

Do not activate the next ticket before current-ticket PO PASS unless explicit Governance authority permits parallel work.

Request a Product Owner decision only when the finding requires a business-rule, frozen-rule, scope, threshold, acceptance, or authority decision.

A failed repository search alone is not sufficient proof that authority does not exist. Authority checks must inspect `PROJECT_RULES.md`, `AGENTS.md`/`AGENTS.full.md`, shared constants, accepted implementation, API contracts, tests, and Git history before concluding that authority is unavailable.

## 16. PO UI Acceptance Gate

The authoritative PO UI acceptance workflow lives in `docs/PO_UI_ACCEPTANCE_WORKFLOW.md` (its inline PO Findings Register serves the traceability role a separate register file would otherwise hold).

Rules:

- PO Product Review PASS belongs to the Product Owner.
- Technical PASS is not Product PASS.
- Runtime PASS is not Product PASS.
- A module cannot be marked completed before the applicable PO gate is satisfied.
- PO findings must be traced to a responsible ticket or backlog decision.
