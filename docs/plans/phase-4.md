# Phase 4 plan: Ticket sync, wider coverage and the server-side check

> **Draft, 2026-11-30. Not grilled yet.** Written from the Phase 3 plan, the review follow-ups
> (`docs/plans/phase-3-review-followups.md`), the Phase 2 todos and the ADRs. The open questions are in "Questions
> for the grill session" with a recommended answer each. Nothing here starts before Gate 3 passes.

| | |
|---|---|
| Ticket | GUARD-4 (proposed) |
| Time box | 5 weeks (proposed): 2027-01-04 to 2027-02-05, after Gate 3 (target 2026-12-22) and the year-end break |
| Approvers | Shameer, Manesh G (PR approval) |
| Status | Draft. To be grilled. |
| Inputs | Phase 3 plan (out of scope list, T7c, Todos, Gate 3); review follow-ups plan (status section); Phase 2 plan (open items 1 and 2, todos); ADR 0002 (L3), 0006 (semantic check later), 0007 (keychain later), 0009 (Windows follow-up), 0010 (ticket sync, its Phase 2); `docs/hooks.md` (open checks); pilot 1 results |

## Goal

Make Guarded BMAD fit for the wider pilot (more teams, a HIPAA project, Windows BAs):

1. The stories reach ADO or Jira from the approved FRDs, and the agent cannot plan from missing ticket data.
2. A pushed branch that skipped the local hooks is caught on the server (L3).
3. The gaps the pilot and the review found are closed: free-text PHI, writes the tool guard cannot see, Windows
   beyond L1, the rules not yet written.
4. The approval record says who really approved (an identity, not a name the agent typed).

## Entry condition

Gate 3 in `docs/plans/phase-3.md` is true. Whatever Gate 3 could not close (because it needs IT, a BA or the team)
comes in here as "Carried over", each with an owner and a date.

## Carried over from Phase 3 (not done when this draft was written)

| # | Item | Owner | Needs | Proposed date |
|---|---|---|---|---|
| C1 | T5 real-machine test: root install, managed file, rollout steps 1–12, rollback; then ADR 0008 Accepted and `managed-settings.json` (project paths) retired | Shameer with IT | Admin on one pilot machine | 2026-12-22 (Phase 3), else week 1 |
| C2 | T9 real Windows check (`docs/guides/windows-check.md`); then ADR 0009 Accepted | One named BA, with Shameer | A Windows laptop | Week 1 |
| C3 | T7c decisions with the `pilot-2` false-block numbers (pilot 1: 7% and 14%, target under 5%); the HIPAA project joins only after | Shameer | Pilot numbers | Week 1 |
| C4 | Hosting plan: IT contact, VPN, TLS, retention approved by the compliance owner; backups of the metrics tables | Shameer with IT and compliance | People | Week 2 |
| C5 | T8 rest: pilot pack for events, credentials and the Warden codes; the deck; a trial-run step for the Warden flow (type the code; a plain "yes" is refused) | Shameer | — | Before the wider pilot |
| C6 | ADRs 0007 and 0010 to Accepted by team PR (0008 and 0009 follow C1 and C2) | Team | A PR review | Week 1 |
| C7 | Live checks still open: open check 3 (the `.env.example` carve-out), 4 (managed and project hook run once or twice), 5 (interactive view of a `SessionStart` message), and whether `/clear` is a fresh session for the review guard | Shameer | An interactive session; a managed file (check 4) | Week 1 (3, 5, `/clear`), with C1 (4) |
| C8 | Housekeeping: tick the Phase 2 todos the live checks closed (subagent session ids, a real warning seen, a real block seen) and point them to `docs/hooks.md` | Shameer | — | Week 1 |

## Tasks

### T1. Ticket MCP spike and story sync (weeks 1–3)

Phase 2 open items 1 and 2; ADR 0010, its Phase 2.

- **Spike (week 1):** the Jira and ADO MCP servers in Claude Code. What fails when they do not connect (the agent
  plans without the ticket data, Phase 2 open item 1). Candidate: a `SessionStart` or Sentry-step check that the
  ticket source is reachable before a planning workflow, warn or block by project setting.
- **`epic.md` source (investigate):** how the existing `epic.md` is made, and whether it differs from the ADO data.
  Owner: Manesh G with one BA lead.
- **Sync:** approved FRD features and Sloane's thin stories to ADO or Jira (which one: question Q1). The ticket
  holds the FR ids and a link, never the requirement text (ADR 0010). The FRD keeps the ticket id. Idempotent: a
  second run updates, never duplicates.

**Done when:** on one project, Sloane's stories appear in the tracker with their FR ids; a second run changes
nothing; a planning workflow with the MCP down shows the agreed warning or block.

### T2. CI layer (L3) and the server-side record check (weeks 2–3)

Was Phase 3 T6 (deferred after pilot 1). ADR 0002.

- A required check on the pull request: review record present, valid and not from a build session; secret and PHI
  scan of the added lines; story coverage. Reuse the hook code, not a copy.
- `setup_guard.py --with-ci`; `[ci] mode = "off" | "warn" | "enforce"`, default `off`.
- GitHub Actions first. Bitbucket Pipelines only if a pilot project is on Bitbucket (question Q2).
- The "pushed with `--no-verify`" case: the server check sees the missing or stale record.

**Done when:** in `enforce` mode a pull request that skipped the local hooks fails and a clean one passes; `off` does
nothing; setup without `--with-ci` writes no workflow.

### T3. Free-text PHI: the semantic prompt and content check (weeks 2–4)

Phase 3 D3; ADR 0006 ("later"); the review's point on HIPAA projects.

- The regex rules see identifiers with a format (SSN, MRN patterns, phone). A name or a diagnosis in a sentence
  passes. Options (question Q3): (a) a local named-entity model; (b) a local small language model as a classifier;
  (c) a list-based check (a project dictionary of patient-like terms). The text never leaves the machine (ADR 0006).
- Start in `warn` for every project; measure false blocks; `block` only for HIPAA projects, only after the numbers.
- Apply to the prompt (prompt-guard) and to written text (content scan) the same way.

**Done when:** a fake patient name with a diagnosis in a sentence is caught in a HIPAA test project; the latency per
prompt is measured and accepted; the false-block rate on the pilot's own prompts is written down.

### T4. Writes the tool guard cannot see (week 2)

Pilot 1 finding B; the Warden review's accepted limits.

- A `PostToolUse` scan: after a Bash call, scan the files it changed (git diff of the work tree) for secrets and PHI;
  warn, and tell the model. It cannot undo; pre-commit still blocks.
- The same scan notes writes to `approval-state.json`, the Warden confirmation store and the guard records that no
  guard script made (a `python -c` or a script file): an event and a warning.

**Done when:** the pilot 1 finding B case (a secret joined by `python3 -c`) gives a warning right after the write, and
a `python3 -c` write to `approval-state.json` gives an event; the red-team has a case for each.

### T5. Rules not yet written and false-block tuning (week 1, then with the numbers)

From the Phase 2 todos and Phase 3 T7c.

- New rules: `git checkout .` / `git restore .` (with a close-but-safe test for one file), `UPDATE` without `WHERE`,
  export rules (`aws s3api get-object`, `gsutil cp`, `az storage blob download`, `scp` / `rsync` from a remote host).
- Decide with the pilot numbers: person-only resolutions (`DOC_APPROVAL_FIELD` on `Resolved:` lines), `git checkout
  <path>` through the gate, `COMMIT_QUESTION_REMOVED` and `COMMIT_GATE_GENERIC` (warn or block), scanning the
  `old_string` of an Edit, an unparsable prompt input in HIPAA projects (block?), README and root files as source in
  pre-push, a plan outside `_bmad-output/` (read the BMAD config).

**Done when:** each new rule has a block case and a close-but-safe case in the red-team; each decision is written in
the plan with the number behind it.

### T6. Approval and review hardening (weeks 3–4)

- **Who approved:** `approved_by` comes from the developer key (ADR 0007), not from the agent's command; the
  `APPROVAL_CONFIRMED` events already carry the session. A role check: the PO approves the brief, PRD and FRDs, the
  architect the architecture and the tech-stack list (the RACI in `docs/guides/README.md`).
- **Pre-push FRD check** (review follow-up D6): a source commit whose story's FRD was reopened or approved again
  after the plan was approved warns (or blocks: question Q4).
- **Re-review shortcut** for a rebased, amended or squashed branch (Phase 2 todo): decide with the pilot whether it is
  needed.
- **Forged records report:** a committed review record or approval entry with no matching event (the Phase 3 T4
  reports, extended to `APPROVED` and `APPROVAL_CONFIRMATION_USED`).
- **Warden and plain TOML:** let Warden approve `tech-stack.toml` without the `---` block.
- **Scheduled answers, wider:** keep the `APPROVAL_SCHEDULED_ANSWER` tool list in step with Claude Code's tools that
  send or schedule a prompt (check at each Claude Code update).

**Done when:** an approval by someone without the role is refused with a clear rule id; the forged-record report
finds a hand-written record in a test; the pre-push FRD case is in the red-team.

### T7. Windows beyond L1 (weeks 3–5, only if C2 passes and the BAs need it)

ADR 0009 follow-up.

- Git hooks (L2) on Windows; an `msvcrt` lock for the event queue and the Warden confirmation store; the key in
  Windows Credential Manager (ADR 0007, Option B); rules for native delete commands (`rd /s`, `del /s`,
  `Remove-Item -Recurse` through Git Bash); the install test on a `windows-latest` runner.
- Real PowerShell guards: only if a team needs the PowerShell tool (question Q5). Until then it stays blocked
  (`PS_TOOL_UNSUPPORTED`).

**Done when:** a BA on Windows runs the planning flow and commits with L1 and L2 on; the install test passes on the
Windows runner.

### T8. BA flow additions (week 4, small; only what the pilot asks for)

From the review: the architecture phase is thin, and steps 5–7 of the BA flow are outside Claude.

- An architecture reviewer (like Voss for the brief and Iris for each FRD), if the architects in the pilot ask for
  it after using the checklist in `docs/guides/ba-pm.md`.
- The client-facing brief summary (step 5): a short, approved-brief-only summary the BA can send.
- Feasibility and estimation (step 12) stays outside Claude unless the pilot shows a need.

### T9. Hosting build (weeks 4–5, if C4 is approved)

ADR 0003; Phase 3 D4 (plan only in Phase 3).

- The collector, ClickHouse and Grafana on the company network: TLS, VPN, the retention the compliance owner
  approved, backups of every table; IT owns the machine.
- Pilot machines send events (`BMAD_GUARD_ENDPOINT` set by managed settings).

**Done when:** a pilot session's guard and Claude Code events show in the hosted Grafana with no content; a
collector outage queues and drains; a restore from backup works.

### T10. Gate 4 preparation (week 5)

- Re-run `scripts/install_test.py` and `scripts/red_team.py`; write `docs/reports/phase-4-red-team.md`.
- Update the pilot pack and the deck.
- A decision paper for Phase 5 (org-wide rollout): what the pilot numbers say, what it costs, who runs it.

## Out of scope

- Phase 5, the org-wide rollout (a decision paper only, T10).
- A real OS sandbox for the agent (Phase 2: "the real limit is an OS sandbox").
- Copilot and Cursor hooks until those tools offer blocking hooks. Watch each release; a short check each month.
- Feasibility and estimation inside Claude (BA step 12).

## Gate 4

Phase 5 is decided only when all of these are true:

- [ ] Every "Carried over" item is closed, or has an owner, a date and a written reason.
- [ ] Stories sync to the tracker from approved FRDs on one project (T1).
- [ ] The CI check fails a pull request that skipped the local hooks on one project in `enforce` mode (T2).
- [ ] Free-text PHI is caught in a HIPAA test project, with the false-block rate written down (T3).
- [ ] The `PostToolUse` scan warns on the pilot 1 finding B case (T4).
- [ ] The new rules have red-team cases; the T5 decisions are written with their numbers.
- [ ] An approval by someone without the role is refused (T6).
- [ ] A Windows BA commits with L1 and L2 on, or T7 is recorded as not needed (T7).
- [ ] The hosted stack runs with the approved retention, or the hosting is recorded as postponed with a reason (T9).
- [ ] The pilot success criteria in `docs/plans/phase-3.md` (S1–S8) are met on two projects, one of them HIPAA.
- [ ] `install_test.py` and `red_team.py` pass; the Phase 4 red-team report is committed; the Phase 5 decision paper
  exists.

## Risks

- **Ticket MCPs are not stable** (Phase 2 open item 1). Mitigation: the spike first; the sync is a separate step a
  person can re-run; never block planning on a flaky MCP without a project setting.
- **The semantic PHI check is slow or noisy.** Mitigation: `warn` first; numbers before `block`; local only.
- **The CI check blocks merges for a reason the team cannot see.** Mitigation: `off` by default, `warn` before
  `enforce`, the same rule ids and messages as the local hooks.
- **People wait (IT, BAs, compliance).** C1, C2 and C4 can slip the whole phase. Mitigation: they are tracked as
  "Carried over" with dates, and the code tasks do not depend on them.
- **Claude Code changes its tools or hook input** (for example a new tool that sends a prompt). Mitigation: re-run
  the live checks (`docs/hooks.md`) at each Claude Code update the pilot takes.

## Questions for the grill session

1. **Q1. Which tracker first: ADO or Jira?** Recommended: ADO, because the BA flow already names ADO (steps 13 and
   18) and the FRD keeps the ADO id.
2. **Q2. CI: GitHub Actions only, or Bitbucket too?** Recommended: GitHub Actions only, unless a pilot project is on
   Bitbucket; then Bitbucket comes in the same task.
3. **Q3. Free-text PHI: which local method?** Recommended: spike (a) a local named-entity model and (c) a project
   dictionary for one week, then pick by the false-block numbers. No text leaves the machine.
4. **Q4. Pre-push FRD check: warn or block?** Recommended: warn first, block after two weeks with no wrong warnings.
5. **Q5. Real PowerShell guards: build or keep the tool blocked?** Recommended: keep it blocked unless a team asks;
   the Git Bash path covers the BAs.
6. **Q6. Time box: 5 weeks from 2027-01-04?** Recommended: yes, with T7 and T9 the first to cut.
