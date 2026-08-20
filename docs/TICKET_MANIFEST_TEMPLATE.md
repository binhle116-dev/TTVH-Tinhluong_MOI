# Ticket Manifest Template

Copy this file to `docs/TICKET_<TICKET-NAME>_MANIFEST.md` when a ticket is substantial enough to need its own manifest (cross-module, multi-round, or spans both a backend delta and a UI delta). Small, purely local defects do not need a manifest — the execution prompt plus one `PROJECT_PROGRESS.md` line is sufficient (see `docs/DEVELOPE_PROMT_STANDARD.md` Section 6).

This template also illustrates the **Backend-first → UI-second** delivery pattern — a real example, adapted from the source project's `AUTO-BACKFILL-UI_PLAN.md`, of how a ticket with both a data/API delta and a visible UI delta should be sequenced and split into two dependent tickets rather than one mixed one.

---

## 1. Ticket Identity

- **Ticket name:** `<TICKET-NAME>`
- **Status:** `PLANNED / NOT ACTIVE` | `AUTHORIZED / READY FOR IMPLEMENTATION` | `IMPLEMENTED / READY FOR PO CHECK` | `COMPLETED / PO PASS / CLOSED` | `BLOCKED` | `WAITING FOR PO`
- **Owner executor(s):** `Claude Code (Sonnet|Opus)` and/or `Antigravity (Gemini)`
- **PO UI Check Required:** `Yes` | `No` — with a one-line reason

## 2. Goal

One sentence: what business/technical problem this ticket solves.

## 3. Backend-first → UI-second Sequencing (when the ticket has both)

```
+----------------------------------------------------------------+
| PHASE A: BACKEND/DATA DELTA (Ticket: <TICKET-NAME>-BACKEND)    |
| Executed FIRST by Claude Code                                  |
| Deliverables:                                                  |
|  - schema / migration (if any), additive only                  |
|  - service/query logic, API endpoint(s)                        |
|  - automated tests (pytest) proving the contract                |
+----------------------------------------------------------------+
                          │
                          ▼ Backend API verified & Technical PASS
+----------------------------------------------------------------+
| PHASE B: UI DELTA (Ticket: <TICKET-NAME>-UI)                   |
| Executed SECOND by Antigravity                                 |
| Deliverables:                                                  |
|  - integrate the real Phase A API (never a mock)                |
|  - visible screen/widget/export change                          |
|  - PO UI Acceptance Notice per docs/PO_UI_ACCEPTANCE_WORKFLOW.md |
+----------------------------------------------------------------+
```

Do not build UI against a mocked or assumed API shape. Phase B starts only after Phase A's API is implemented, tested, and Technical PASS.

## 4. In Scope / Out of Scope

- In Scope: `<explicit list>`
- Out of Scope: `<explicit list — anything not named here is out of scope>`

## 5. Required Reading

List only the files an executor must read beyond the standard onboarding chain (`README_AI.md` → `docs/PROJECT_SNAPSHOT.md`) — e.g. specific existing docs under `docs/`, specific source files, specific rows in `PROJECT_RULES.md`.

## 6. Technical Requirements

- Backend: endpoints, schema deltas (additive only unless PO explicitly approves a breaking change), business-rule references from `PROJECT_RULES.md`.
- Frontend: affected screen(s)/route(s), font/layout standard (`Times New Roman`, existing Tailwind bundle), no new CDN dependency.
- Data safety: confirm no `data/`, `backup/`, `exports/`, `logs/`, `temp/` file is read/edited or committed.

## 7. Validation Requirements

- Validation level (per `docs/DEVELOPE_PROMT_STANDARD.md` Section 4): `LEVEL 1` | `LEVEL 2` | `LEVEL 3`
- Automated tests to run: `pytest <path>`
- Runtime evidence required: `<API curl / real launcher check / none>`

## 8. PO UI Acceptance (only if `PO UI Check Required = Yes`)

Fill the `PO UI ACCEPTANCE REQUIRED` section defined in `docs/PO_UI_ACCEPTANCE_WORKFLOW.md` Section 4 when Phase B (or the ticket) reaches `READY FOR PO CHECK`.

## 9. Documentation & Handoff Checklist

- [ ] `docs/PROJECT_SNAPSHOT.md` updated
- [ ] `PROJECT_PROGRESS.md` — exactly one new line appended
- [ ] `docs/DOCUMENT_INDEX.md` updated if a new document was added
- [ ] `CLAUDE.md` reviewed if governance/executor/model rules changed
- [ ] Commit pushed to the active branch; remote commit verified
- [ ] Next ticket identified (or `None` if awaiting PO direction)

## 10. Closure Record

Filled in only at closure — one short paragraph, not a growing log: what was delivered, validation result, PO result (PASS/WARNING/FAIL) if applicable, and the final commit SHA. Move anything longer than this into `PROJECT_PROGRESS.md`'s history line for this ticket.
