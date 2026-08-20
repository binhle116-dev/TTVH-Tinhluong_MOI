# Lean Executor Prompt Standard

Renamed from the legacy `CODEX_PROMPT_STANDARD.md` naming convention. Default executors are `Claude Code` and `Antigravity`; `Codex` is legacy/non-default (see Section 13).

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Lean Prompt Rule](#2-lean-prompt-rule)
- [2.1 First-Prompt Governance Gate](#21-first-prompt-governance-gate)
- [3. Active-Ticket Delta Prompt Rule](#3-active-ticket-delta-prompt-rule)
- [4. Validation Levels](#4-validation-levels)
- [5. Mandatory Handoff](#5-mandatory-handoff)
- [6. Ticket Manifest Readiness Gate](#6-ticket-manifest-readiness-gate)
- [7. Post-Onboarding Behavior](#7-post-onboarding-behavior)
- [8. Minimal Default Template](#8-minimal-default-template)
- [9. Output Standard](#9-output-standard)
- [10. Technical Validation vs PO UI Acceptance](#10-technical-validation-vs-po-ui-acceptance)
- [11. Additional PO/User Decision Rule](#11-additional-pouser-decision-rule)
- [12. Conversation Context Capacity and Fresh-Chat Handoff](#12-conversation-context-capacity-and-fresh-chat-handoff)
- [13. Executor Selection Rule](#13-executor-selection-rule)
- [13.1 Claude Code Model Selection](#131-claude-code-model-selection)
- [14. Two Reporting Channels](#14-two-reporting-channels)

## 1. Purpose

This document defines the lean execution prompt standard that Claude coordination must use after onboarding PASS on **TTVH-Tinhluong**.

The repository already owns the authoritative onboarding chain (`README_AI.md` → `docs/PROJECT_SNAPSHOT.md` → ticket manifest, if any) and the ticket-specific working context. Execution prompts should stay concise and avoid repeating repository state already stored in governance documents.

## 2. Lean Prompt Rule

When the executor has access to the repository, the generated prompt must normally stay concise and avoid duplicating authoritative repository content.

The prompt should usually include only:

- Project
- Active ticket
- Instruction to read the repository onboarding chain
- Ticket objective
- Any Product Owner or user decision not yet stored in the repository
- Scope restriction
- Required completion and handoff instruction

The prompt must not duplicate: manifest content already in the ticket file, business rules already in `PROJECT_RULES.md`, standard Governance rules, standard commit/push/documentation/PO/handoff instructions, or repository state already owned by `docs/PROJECT_SNAPSHOT.md`.

If the ticket named in the generated prompt does not match the Current Ticket in `docs/PROJECT_SNAPSHOT.md`, the executor must stop and report the conflict instead of choosing either ticket by assumption.

## 2.1 First-Prompt Governance Gate

In every new AI/chat session, `README_AI.md` must route the AI to this Prompt Standard before the first execution prompt is written. Until this Prompt Standard has been read, the AI must not write either `Prompt cho Claude Code` or `Prompt cho Antigravity`.

The first execution prompt for Claude Code or Antigravity defaults to one independently verifiable defect or objective, delta-only scope, and fewer than `250` words unless a Governance-approved exception applies.

Executor selection is two-layer, and the model is not interchangeable across executors — see Section 13 for the full, authoritative pairing:

- `Executor`: `Claude Code` (model: `Sonnet` or `Opus`) or `Antigravity` (model fixed: `Gemini`)
- the prompt must state the resulting pairing explicitly: `Claude Code (Sonnet)`, `Claude Code (Opus)`, or `Antigravity (Gemini)`

`Codex` is no longer the default executor and must not be selected unless the Product Owner explicitly authorizes it for a specific ticket.

## 3. Active-Ticket Delta Prompt Rule

Active-ticket follow-up prompts must describe only the new defect, delta, or decision. They must not repeat the manifest, business-rule text, ticket history, accepted evidence, or existing file lists.

Each active-ticket follow-up prompt must identify only: affected component/file/service/UI area, direct authority or accepted decision for the delta, expected observable result, explicit exclusions, validation level.

Local defects default to `LEVEL 1` validation. Escalation above `LEVEL 1` requires a one-sentence justification.

Required workflow: `Khoanh vùng → đọc tối thiểu → xác minh nguyên nhân → sửa đúng chỗ → test đúng phạm vi → dừng.`

The under-250-word default remains mandatory unless a documented exception applies.

### Single-defect remediation

When the Product Owner reports multiple independent defects, each remediation prompt must handle only one independently verifiable defect. Do not mix frontend, backend, or business-logic fixes unless evidence proves one shared root cause.

Choose the executor by defect boundary:

- Claude Code (Sonnet for bounded work, Opus for complex/cross-module planning): backend, data/warehouse queries, business logic, local/bounded discovery, tests, contracts, documentation, and Git.
- Antigravity (Gemini, fixed): UI/UX, visual polish, and Windows launcher/runtime inspection.

The Product Owner must confirm the current defect `PASS` before the next defect begins.

### Workspace Hygiene

Use the canonical Git repository (`binhle116-dev/TTVH-Tinhluong_MOI`, active branch as assigned) whether running locally on Windows via `.bat`/`.ps1` launchers or in a remote Claude Code session. Do not create sibling clone/worktree folders to bypass a dirty, locked, or wrong-branch canonical workspace — stop and report the exact blocker instead.

## 4. Validation Levels

`LEVEL 1 - Targeted Checks` — default for active-ticket local defects and deltas. Read only directly affected files/components. Run focused `pytest`/API/database checks that prove the fix. Do not run broad regression unless evidence requires escalation.

`LEVEL 2 - Module Regression` — use when the defect can affect a module contract, shared service, API surface, or repeated workflow (e.g. payroll calculation, warehouse rebuild). Include focused checks plus relevant module regression tests. Escalation from `LEVEL 1` requires one-sentence justification.

`LEVEL 3 - Handoff / Release Validation` — use for ticket closure, PO handoff, release readiness, or high-risk cross-module changes (e.g. payroll formula, LAN deployment). Include focused checks, module regressions, build/lint where applicable, runtime/API/database proof where required, and handoff evidence. Escalation requires one-sentence justification.

## 5. Mandatory Handoff

The executor must perform all applicable actions before reporting completion:

- update the current ticket manifest status (if the ticket used one)
- record validation and PO status
- close related PO findings when authorized
- identify the next ticket from `docs/PROJECT_SNAPSHOT.md` or the roadmap
- update `docs/PROJECT_SNAPSHOT.md`
- when Current Ticket changes, append exactly one new line to `PROJECT_PROGRESS.md`'s ticket history; never edit or delete prior lines
- register new documents in `docs/DOCUMENT_INDEX.md`
- review whether `CLAUDE.md` needs an update when this ticket changes governance workflow, executor roles, or model rules
- commit using One Ticket = One Commit
- push to the active branch
- verify the remote commit
- run a fresh onboarding simulation starting only from `README_AI.md`
- confirm that a fresh AI can reach the active ticket, read Required Reading, and generate the next prompt without repository search, guessing, or user clarification

## 6. Ticket Manifest Readiness Gate

For tickets substantial enough to warrant a manifest (see `docs/TICKET_MANIFEST_TEMPLATE.md`), before activating a next ticket the executor must inspect the proposed manifest even when the file already exists.

A manifest is not valid merely because its file exists or `PROJECT_SNAPSHOT.md` points to it. Readiness before activation:

- describes the actual active ticket
- contains sufficient implementation authority or an explicit blocker state
- defines In Scope and Out of Scope
- defines technical, runtime, testing, documentation, PO, and handoff requirements
- does not require repository searching, guessing, or user clarification

Mutable live state ownership: `docs/PROJECT_SNAPSHOT.md` exclusively owns mutable current project state (Current Phase, Current Ticket, Current Manifest, Current Branch, PO Status). Ticket manifests must reference `docs/PROJECT_SNAPSHOT.md` for mutable live state rather than duplicating it.

Small, purely local defects do not require a manifest file — the prompt itself, plus `PROJECT_PROGRESS.md`, is sufficient evidence.

## 7. Post-Onboarding Behavior

Audience: Claude/CTO → Product Owner channel only. When onboarding PASS completes, behavior depends on the active ticket:

- if the active ticket authorizes implementation and no governance blocker exists, Claude coordination must immediately produce the implementation prompt without waiting for another user request
- if the ticket explicitly indicates `BLOCKED`, `WAITING FOR PO`, `WAITING FOR BUSINESS RULE`, or another governance-defined blocking state, the executor may stop after explaining the blocker precisely

The required autonomous output is exactly:

1. `### Phân tích kết quả` — fewer than 5 sentences, no-code PO language
2. `### Phương án` — fewer than 5 sentences, no-code PO language
3. exactly one of `### Prompt cho Claude Code`, `### Prompt cho Antigravity`, or `### Yêu cầu PO quyết định`

This under-5-sentence constraint applies only to Product Owner-facing reporting. AI-to-AI coordination and technical handoff preserve full technical context and are not subject to the 5-sentence limit.

## 8. Minimal Default Template

```text
PROJECT
TTVH-Tinhluong

TICKET
[Active Ticket]

Read and follow the repository onboarding chain:

README_AI.md
→ docs/PROJECT_SNAPSHOT.md
→ Current ticket manifest (if any)

Implement the active ticket exactly within its stated scope.

Additional PO/User Decision:
[Only include a decision that is not yet stored in the repository, otherwise write: None]

Restrictions:
- Do not infer missing business/payroll rules; PROJECT_RULES.md is authoritative.
- Do not modify frozen files or unrelated modules.
- Do not read or edit data/, backup/, exports/, logs/, temp/.
- Apply the mandatory validation, documentation, commit, push, and handoff workflow defined by Governance.
- Do not perform PO UI acceptance. Do not self-award PO PASS.
- Provide a concise manual PO checklist for visible changes.

Report:
- report using the Technical Execution Report defined in Section 14.2 (Result; Cause/Key Evidence if applicable; Changes Made; Validation; Real Residuals if any; Git Handoff) — full technical detail, no 5-sentence limit, no no-code-language restriction;
- do not write `### Phân tích kết quả`, `### Phương án`, or a `### Prompt cho ...` heading — that Product Owner-facing format is authored by Claude/CTO only, from your Technical Execution Report (Section 14.1/14.4);
- include implementation, validation, PO check, commit, remote push, and handoff status only when applicable.
```

## 9. Output Standard

The prompt is considered valid when it is sufficient for the selected executor to implement the ticket by following the repository onboarding chain, while staying below 250 words unless a documented exception applies. Technical detail belongs in the executor prompt, validation evidence, or a separate technical note — never in the PO-facing sections.

## 10. Technical Validation vs PO UI Acceptance

Claude Code owns technical validation: implementation, unit/integration tests, build/lint, targeted database checks, direct API validation, contract validation, narrow runtime diagnosis.

Product Owner owns: visible UI correctness, chart/table presentation, filter behavior, label/wording review, readability, final product acceptance.

Ready for PO Check handoff requires the applicable technical pass, runtime/API pass where relevant, and a state of `READY FOR PO CHECK`. The PO handoff checklist should stay concise: screen URL/route, required test context, filters/actions to perform, expected visible result, PASS/WARNING/FAIL criteria.

## 11. Additional PO/User Decision Rule

The `Additional PO/User Decision` field may contain only temporary execution clarification that does not change business rules, scope, contracts, PO acceptance, or frozen behavior. Any authoritative change must first be recorded in `PROJECT_RULES.md` or the correct repository document. The executor must not implement an authoritative change that exists only in chat or in the execution prompt.

## 12. Conversation Context Capacity and Fresh-Chat Handoff

The executor must monitor whether the current conversation has become excessively long or likely to lose critical project context. One execution conversation serves one ticket or one major delivery wave.

The fresh-chat handoff must include: repository, current branch, current phase, current ticket, current manifest (if any), latest remote commit, PO status, next required action, unresolved decisions or blockers.

The new conversation must begin from `README_AI.md`, not from copied chat memory alone.

## 13. Executor Selection Rule

Claude (Coordinator) is the CTO / Coordinator / Technical Decision Authority. Only Claude coordination may redirect work between Antigravity and Claude Code.

The default executors are `Claude Code` and `Antigravity`. `Codex` is no longer the default executor and must not be selected unless the Product Owner explicitly authorizes it for a specific ticket.

Every project prompt must use exactly one of these explicit headings: `Prompt cho Claude Code` or `Prompt cho Antigravity`. Do not use a combined heading.

Model is a fixed pairing per executor:

- `Antigravity` — model is `Gemini`, fixed. There is no Sonnet/Opus choice for Antigravity.
- `Claude Code` — model is `Sonnet` or `Opus`, chosen per Section 13.1 below.
- `Codex` — only when the Product Owner explicitly names it for a specific ticket.

Do not use a pairing that does not exist (e.g. `Antigravity–Sonnet`, `Claude Code–Gemini`) — these are a defect if written.

When risk is high (architecture change, payroll formula change, cross-module defect), the same executor/model pairing must not both implement the change and self-approve or self-review it.

## 13.1 Claude Code Model Selection

- `Claude Code Opus` — complex or cross-module planning, architecture decisions, and high-risk technical decisions (e.g. payroll formula redesign, warehouse schema change).
- `Claude Code Sonnet` — local/bounded discovery, implementing a plan already approved, tests, documentation, and Git. Default for ordinary, quota-efficient work.
- Sonnet → Opus handoff is narrow: only to have Opus review a small number (1-3) of specific sensitive decisions Sonnet's work already surfaced.

Use Claude Code as the primary executor for: local/bounded technical discovery; implementation of an already-approved plan; business logic; API, backend, and database work; data flow and contracts; validation; tests; refactors; documentation and Git.

Use Antigravity as the primary executor for: UI/UX visual work, layout, typography, spacing, responsive behavior; visual polish; chart/table presentation; browser runtime visual check; Windows launcher/runtime inspection and evidence.

For mixed tickets: Claude Code handles logic and contract work first; Antigravity completes interface/visual/runtime work after the logic/contract boundary is stable; Claude coordination chooses the execution order.

## 14. Two Reporting Channels

### 14.1 Channel A — Claude/CTO → Product Owner

Audience: Product Owner. Author: Claude/CTO only. `### Phân tích kết quả`, `### Phương án`, and exactly one of `### Prompt cho Claude Code`, `### Prompt cho Antigravity`, or `### Yêu cầu PO quyết định`. Under 5 sentences per section, management/no-code language.

### 14.2 Channel B — Executor → Claude/CTO (Technical Execution Report)

Audience: Claude/CTO. Authors: Antigravity, Claude Code, or an explicitly authorized Codex. Not subject to the 5-sentence limit or no-code-language rule; technical terms, file paths, and commands are expected when they matter. Not an audit log either — enough for Claude/CTO to understand and verify the result.

Default minimum, for most tasks:

- `Result` — what is done, not done, or blocked.
- `Cause / Key Evidence` — only if there was a defect or a non-obvious finding.
- `Changes Made` — files/areas actually changed and their effect.
- `Validation` — what was actually run/checked and the real outcome, not just `PASS`.
- `Real Residuals` — only genuine open risk or deferred item.
- `Git Handoff` — files changed, commit SHA, remote HEAD, push result, when Git is involved.

Merge or drop sections that don't apply. Target length: roughly 100-250 words for a simple/docs-only change; 250-500 words for a real technical defect with root cause. Never cut real evidence just to stay short.

### 14.3 Per-Executor Additions

Antigravity adds, only when relevant: environment/zoom, reproduction steps, expected vs observed, affected screen/component, screenshot or runtime evidence.

Claude Code adds, only when relevant: code path/dependency involved, exact test command and real output, migration/schema/data or regression impact.

### 14.4 Boundary Between the Channels

An executor's Technical Execution Report is never forced into no-code language or the three-part PO format by the executor itself. Claude/CTO's PO-facing report is never expanded with raw technical evidence beyond what the PO needs to decide.
