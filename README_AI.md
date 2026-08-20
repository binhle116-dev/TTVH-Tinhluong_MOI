# TTVH-Tinhluong AI Entry Point

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Mandatory Start](#2-mandatory-start)
- [2.1 First-Prompt Governance Gate](#21-first-prompt-governance-gate)
- [3. Operating Rules](#3-operating-rules)
- [4. Mandatory Response Format](#4-mandatory-response-format)
- [5. Onboarding Route](#5-onboarding-route)
- [6. Quick Links](#6-quick-links)
- [7. Conversation Context Capacity and Fresh-Chat Handoff](#7-conversation-context-capacity-and-fresh-chat-handoff)
- [8. Golden Rule](#8-golden-rule)

## 1. Purpose

This repository belongs to **TTVH-Tinhluong** — hệ thống điều hành sản lượng, công đoạn, lao động và tiền lương theo bưu cục (VNPost).

It is designed so any AI can onboard quickly, without guessing workflow or reading random files. It is the single universal entry point for fresh AI continuity in this repository.

## 2. Mandatory Start

Every AI must:

1. Read `README_AI.md` (this document)
2. Read `docs/DEVELOPE_PROMT_STANDARD.md` before creating any first `Prompt cho Claude Code` or `Prompt cho Antigravity`
3. Read `docs/PROJECT_SNAPSHOT.md`
4. Read the current ticket manifest referenced by `PROJECT_SNAPSHOT.md`, if one exists
5. Read `PROJECT_RULES.md` and `AGENTS.md`/`AGENTS.full.md` before touching business rules, payroll data, or restricted folders (`data/`, `backup/`, `exports/`, `logs/`, `temp/`)
6. Use only the file paths embedded in this onboarding chain; do not depend on guessed paths for AI onboarding

Exception for Claude Code only: a Claude Code session may substitute reading `CLAUDE.md` for a full re-read of this chain every session, per `CLAUDE.md` Section 3. This exception is specific to the executor Claude Code and does not apply to Antigravity or Codex.

## 2.1 First-Prompt Governance Gate

Before writing the first execution prompt in any new AI/chat session, the AI must read `docs/DEVELOPE_PROMT_STANDARD.md`.

If the Prompt Standard has not been read, the AI must not write `Prompt cho Claude Code` or `Prompt cho Antigravity`.

The first execution prompt defaults to:

- one defect or objective only
- delta-only scope
- fewer than `250` words unless Governance explicitly allows an exception
- no repetition of manifest content, `PROJECT_RULES.md` text, ticket history, or repository-owned instructions

## 3. Operating Rules

AI must:

- follow `docs/AI_COLLABORATION_PROTOCOL.md`
- follow Roles (Section 2 of that protocol)
- not change locked business/payroll rules in `PROJECT_RULES.md`
- not skip Reading Order
- not change `PROJECT_RULES.md`'s locked rules, the `Times New Roman` interface standard, or any document the Product Owner has explicitly marked frozen (see `docs/AI_COLLABORATION_PROTOCOL.md` Section 7)
- not infer business rules
- own implementation, automated testing (`pytest`), build/lint, API validation, database validation, contract validation, and targeted technical runtime checks
- treat Product Owner visible UI and product acceptance as separate from executor technical validation
- stop at `READY FOR PO CHECK` when `PO UI Check Required = Yes`
- provide a concise manual PO checklist for visible changes
- not perform broad UI acceptance or award PO PASS
- before drafting or executing a prompt, follow `docs/DEVELOPE_PROMT_STANDARD.md` and `docs/DEVELOPE_DOCUMENTATION_STANDARD.md`; active-ticket follow-ups default to delta-only and LEVEL 1 unless broader scope is explicitly justified
- Claude (coordination) is the CTO / Coordinator / Technical Decision Authority: receives requests, analyzes tickets, finalizes scope, chooses the executor, writes the prompt, reviews results, and requests PO decisions only for business rules, product behavior, acceptance criteria, or product direction
- the default executors are `Claude Code` and `Antigravity`; only Claude coordination may redirect work between them
- `Codex` is not a default executor and must not be selected unless the Product Owner explicitly authorizes it for a specific ticket; its existing footprint in `AGENTS.md`/`AGENTS.full.md` remains a valid historical record
- every execution prompt must explicitly choose exactly one title: `Prompt cho Claude Code` or `Prompt cho Antigravity`, plus the executor/model pairing (`Claude Code (Sonnet)`, `Claude Code (Opus)`, or `Antigravity (Gemini)`)
- do not use the combined heading `Prompt cho Claude Code/Antigravity`
- when risk is high, the same executor/model pairing must not both implement a change and self-approve or self-review that same change
- there are two distinct reporting channels: Claude/CTO → Product Owner (three-part format, Section 4 below) and Antigravity/Claude Code/authorized Codex → Claude/CTO (Technical Execution Report, `docs/DEVELOPE_PROMT_STANDARD.md` Section 14.2)

## 4. Mandatory Response Format

Audience: Claude/CTO reporting to the Product Owner only. After onboarding and for post-onboarding continuation, implementation-result review, remediation findings, validation failures, PO handoff, and next-ticket activation, respond with exactly this three-part format:

1. `### Phân tích kết quả` — fewer than 5 sentences, PO management/no-code language
2. `### Phương án` — fewer than 5 sentences, PO management/no-code language
3. exactly one of: `### Prompt cho Claude Code`, `### Prompt cho Antigravity`, `### Yêu cầu PO quyết định`

Do not use class names, function names, code paths, raw logs, or technical jargon in the first two sections unless necessary for a Product Owner decision. Put technical detail in the executor prompt, validation evidence, or a separate technical note.

If the active ticket authorizes implementation and no governance blocker exists, continue immediately into prompt generation without waiting for another user request. If the active ticket conflicts with the current ticket named in `docs/PROJECT_SNAPSHOT.md`, stop and report the conflict instead of guessing.

## 5. Onboarding Route

The lightweight onboarding route is:

`README_AI.md` → `docs/DEVELOPE_PROMT_STANDARD.md` → `docs/PROJECT_SNAPSHOT.md` → current ticket manifest (if any, under `docs/TICKET_<NAME>_MANIFEST.md`) → Required Reading named in that manifest

Live project state is owned by `docs/PROJECT_SNAPSHOT.md`. Do not guess current state from chat history when the snapshot is available.

## 6. Quick Links

- `docs/AI_COLLABORATION_PROTOCOL.md` — full PO → CTO → Developers workflow
- `docs/DEVELOPE_PROMT_STANDARD.md` — how the CTO writes execution prompts
- `docs/DEVELOPE_DOCUMENTATION_STANDARD.md` — reading/update order, stop conditions, commit standard
- `docs/PO_UI_ACCEPTANCE_WORKFLOW.md` — PO UI PASS/WARNING/FAIL gate and findings register
- `docs/PROJECT_SNAPSHOT.md` — current live state
- `docs/DOCUMENT_INDEX.md` — registry of all governance and technical documents
- `docs/TICKET_MANIFEST_TEMPLATE.md` — reusable ticket manifest template (Backend-first → UI-second pattern)
- `PROJECT_PROGRESS.md` — append-only ticket history
- `PROJECT_RULES.md` — locked business/payroll rules
- `AGENTS.md` / `AGENTS.full.md` — Codex scope, restricted folders, data-safety rules
- `CLAUDE.md` — condensed auto-loaded onboarding for Claude Code

## 7. Conversation Context Capacity and Fresh-Chat Handoff

Any executor must monitor whether the current conversation has become excessively long, repetitive, difficult to navigate, or likely to lose critical project context.

One conversation serves one ticket or one major delivery wave. Continue remediation and validation for that same bounded ticket or wave in the current conversation. Start a new conversation only for a new ticket, a new major delivery wave, or materially different work scope.

When the conversation approaches practical context capacity, becomes noticeably heavy, or risks mixing obsolete and current authority, the assistant must proactively tell the Product Owner to open a new conversation. Do not wait until context is already lost.

Before changing conversations, update required repository evidence, commit, push, and verify the remote state. Do not open a new conversation to bypass unfinished work, failures, a dirty workspace, or a wrong branch.

Provide a concise fresh-chat handoff containing: repository, current branch, current phase, current ticket, current manifest (if any), latest remote commit, PO status, next required action, unresolved decisions or blockers.

The new conversation must begin from `README_AI.md`, not from copied chat memory alone. Repository governance is authoritative; conversation history is temporary working context.

## 8. Golden Rule

Every AI must start from `README_AI.md` and then follow the manifest-driven route above. `docs/AI_COLLABORATION_PROTOCOL.md` is the fallback reference whenever an authority conflict exists, or frozen architecture, business rules, or PO acceptance interpretation is involved. Do not skip the onboarding route.
