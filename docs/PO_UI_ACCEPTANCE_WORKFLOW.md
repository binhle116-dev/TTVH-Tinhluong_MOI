# PO UI Acceptance Workflow

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Applicability Decision](#2-applicability-decision)
- [3. Workflow](#3-workflow)
- [4. PO UI Acceptance Notice](#4-po-ui-acceptance-notice)
- [5. PO Result Definitions](#5-po-result-definitions)
- [6. Module Completion Rules](#6-module-completion-rules)
- [7. PO Findings Register](#7-po-findings-register)
- [8. Blocking Rules](#8-blocking-rules)
- [9. Authority](#9-authority)

## 1. Purpose

This document defines the mandatory Product Owner UI acceptance workflow for TTVH-Tinhluong tickets that produce visible, independently checkable product changes (webapp screens, bảng biểu, filter, export, badge trạng thái...).

It exists to separate: Technical PASS, Runtime PASS, API Contract PASS, PO Product Review PASS, Module Completed.

## 2. Applicability Decision

Every development ticket must explicitly state `PO UI Check Required: Yes` or `PO UI Check Required: No`, plus a concise decision reason.

Set `Yes` when the ticket affects any visible UI, navigation, screen, chart, table, filter, drill-down, workflow, label, export file, or other user-facing behavior.

Set `No` only when the ticket is purely internal (ví dụ: refactor backend nội bộ, tối ưu query không đổi kết quả) and produces no independently checkable user-visible change.

## 3. Workflow

### 3.1 When PO UI Check Required = Yes

Technical PASS → Runtime PASS or API Contract PASS where applicable → Ready for PO Check → Product Owner manual review → PO PASS / WARNING / FAIL → Review → Documentation Synchronization → Module Completed or Recovery

### 3.2 When PO UI Check Required = No

Technical PASS → Runtime PASS or Runtime Not Required → PO UI Check Required: No → Review → Documentation Synchronization → Module Completed

## 4. PO UI Acceptance Notice

When `PO UI Check Required = Yes`, the executor (Claude Code or Antigravity) must include a clearly visible section titled `PO UI ACCEPTANCE REQUIRED`, containing:

- PO Check Status
- Affected Module
- Affected Screen
- Menu Path / Route (URL trong webapp)
- Required Test Context (ví dụ: bưu cục, khoảng thời gian, ca)
- What Changed
- Expected Result
- Business Result
- PO Check Steps
- PO Acceptance Checklist
- Known Warnings
- Blocking Rule
- PO Response Required

The executor prepares the implementation and technical evidence but does not replace PO review, and must not self-award PO PASS. Screenshot evidence is optional unless needed for diagnosis or explicitly required. Any browser evidence captured by the executor remains technical evidence only.

If PO observations conflict with the executor's visual assessment, PO observations override.

## 5. PO Result Definitions

### PO PASS
Use when the visible output is correct, context is correct, navigation works, and no blocking product defect remains.

### PO WARNING
Use when the core behavior works but non-blocking issues remain. Must be linked to a responsible fix ticket or future ticket.

### PO FAIL
Use when the UI, data, workflow, navigation, or business result does not meet the expected product outcome. Blocks module completion until the approved fix path is closed.

## 6. Module Completion Rules

A module cannot be marked `Module Completed` unless: Technical PASS is achieved; Runtime PASS is achieved when applicable; API Contract PASS is achieved when applicable; PO PASS is achieved when `PO UI Check Required = Yes`.

Module completion must not be implied by build success alone. Technical PASS, Runtime PASS, API Contract PASS, PO PASS, and module completion remain separate gates.

## 7. PO Findings Register

This section is the single traceability register for PO findings (it replaces a separate `PO_FINDINGS_REGISTER.md` file, kept inline to fit the project's flat `docs/` structure). Every PO finding must be logged here with the fields below, then removed once fully closed and folded into the relevant ticket's closure note in `PROJECT_PROGRESS.md`.

| Finding ID | Date | Affected Module | Affected Screen | Route/URL | Related Ticket | Classification (PASS/WARNING/FAIL) | Immediate Action | Responsible Fix Ticket | Blocking? | PO Recheck Point | Closure Evidence | Final PO Result |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| _(none yet)_ | | | | | | | | | | | | |

## 8. Blocking Rules

- A PO FAIL blocks module completion.
- A PO WARNING does not block progress if governance allows continuation and the finding is linked to a responsible ticket.
- A finding cannot be closed by build PASS alone, or by runtime PASS alone.
- A finding cannot be closed without PO recheck evidence when PO review applies.
- When a PO WARNING or PO FAIL is resolvable within the active ticket, the active ticket remains current until remediation, revalidation, and required PO acceptance are complete.
- The next ticket must not be activated before current-ticket PO PASS unless explicit Governance authority permits parallel work.
- Claude coordination must generate a remediation prompt immediately for active-ticket findings that do not require a Product Owner decision.

### 8.1 PO Decision Boundary

Request a Product Owner decision only when a finding requires a business-rule, frozen-rule, scope, threshold, acceptance, or authority decision. A failed repository search alone is not enough to declare missing authority — `PROJECT_RULES.md`, `AGENTS.md`/`AGENTS.full.md`, accepted implementation, API contracts, tests, and Git history must be inspected first.

## 9. Authority

Product Owner has final authority over PO PASS, PO WARNING, and PO FAIL. Claude may classify and recommend, but cannot override Product Owner product acceptance. The executor must report the PO gate status explicitly and must not collapse technical acceptance into product acceptance.
