# Plan: follow-ups from Manesh G's independent review

> **Grilled by Shameer on 2026-11-30. Approved by Shameer the same day; P0, P1 and the quick fixes are built on**
> `feature/GUARD-3-review-followups` (see "6. Status"). Decisions Q1–Q10 are in "Decisions" below.

| | |
|---|---|
| Ticket | GUARD-3 |
| Branch | `feature/GUARD-3-review-followups` (one branch, one commit per item) |
| Time box | P0 by 2026-12-04, P1 by 2026-12-11, T8 and Gate 3 by 2026-12-22 |
| Approvers | Shameer, Manesh G (PR approval) |
| Inputs | Manesh G's review (2026-11-30); `docs/plans/phase-3.md`; `docs/hooks.md`; `docs/guides/ba-pm.md`; `module/skills/tool-guard/references/guard-rules.md` |
| Out of scope | Release and deployment guards; a reviewer agent for the architecture; a semantic PHI check (Phase 4, D3); ADO or Jira sync (Phase 4) |

## 1. Review verdict

Each point was checked against `main` (commit `940e807`).

### Valid

| # | Point | Evidence |
|---|---|---|
| V1 | The Phase 3 header says "Waiting for PR approval", but T2, T3, T4, T5, T7 and T9 are built | `phase-3.md` lines 3 and 11 |
| V2 | ADRs 0007, 0008 and 0009 are Proposed, but their code is in use. **ADR 0010 also** (merged in PR #45) | ADR status lines |
| V3 | The ADR index says 2026-11-24 for 0001–0005; each ADR page says Accepted 2026-11-25 | `adr/README.md`, ADR line 3 |
| V4 | `phase-2-install-test.md` is titled "Phase 1 install test (T9)" | report line 1 |
| V5 | There is no Phase 3 red-team report; Gate 3 needs one | `docs/reports/` |
| V6 | Phase 2 has 10 `TBD` dates; the Gate 3 boxes and most todos have no date | `phase-2.md` 241–259; `phase-3.md` Gate 3 |
| V7 | Warden's two confirmations are enforced by the skill text only. The agent can run `grant_approval.py` itself | `guard-rules.md` line 349 (already a known limit) |
| V8 | Open check 7 (the `session_id` of a subagent's hook call) is open, so the independent-review guarantee is not proven | `hooks.md` open check 7 |
| V9 | Free-text PHI is not detected | `architecture.md` line 311; `ba-pm.md` line 221 (documented; Phase 4) |
| V10 | Copilot and Cursor get git hooks only; it is in the install FAQ, but no guide states the risk | `install.md` line 492 |
| V11 | No release and deployment hand-off, no glossary, no RACI, no single place for the pilot success criteria | — |
| V12 | The architecture step is thin: one line in `ba-pm.md`, no walkthrough for the architect | `ba-pm.md` |
| V13 | The change-request rule covers documents only, not the stories, plans and code already in progress | `ba-pm.md` line 130 |
| V14 | The deck is updated by hand | `guides/README.md` line 16 |

### Out of date or not needed

| # | Point | Fact |
|---|---|---|
| X1 | "No live Claude Code session has driven the tool-call hooks" | **Partly out of date.** Pilot 1 (2026-11-26) ran real model sessions with real blocks. The C3 spike (Claude Code 2.1.332) showed that exit 2 and the JSON deny both block in default and in `bypassPermissions` mode, and that the model gets the reason. This closes open checks 1 (the block part) and 2. `hooks.md` and `phase-2-red-team.md` were not updated. Still open: 3, 4, 5, 7, 8 and the `onFailure` crash. |
| X2 | "Links outside docs could not be checked" | Checked: 96 relative links, none broken (the one hit, `F-001/…`, is a pattern). The `demo/…` names are git tags made by `demo/prepare.sh`. |
| X3 | The `trial-run.md` and `windows-check.md` results tables are empty | They are blank templates for each tester. The Pilot 1 results are in `phase-3.md`. The Windows table stays empty until the real-machine check (T9). |

### Also found (not in the review)

- `architecture.md` §11 still shows T2 (collector) and T4 (telemetry) as **Planned**, and T0 as "This task".

### Manual BA steps (5, 6–7, 12, 13)

Outside Claude by design. Only step 6–7 gets a small change (D5). Step 5 stays "optional, later". Steps 12 and 13 stay outside Claude, and the ADO sync stays in Phase 4.

## 2. Decisions (grill session, 2026-11-30)

- **D1. Warden confirmations are hook-enforced.** The `UserPromptSubmit` hook (prompt-guard) sees the user's real typed reply and writes a one-time token. `grant_approval.py` refuses to run without a valid token. The model cannot fake a user prompt.
- **D2. Change control for an approved FRD reopened mid-build.** The PO decides. Stories that point to the reopened FRD are blocked again. The write gate already does this on the next source write (`GATE_READY_FRD_UNAPPROVED`, `write_gate.py` lines 17–22). The plan in progress must be approved again after the FRD is approved again. Code stays on its branch.
- **D3. Architecture.** A walkthrough and a checklist in `ba-pm.md` now: approve the architecture, then the tech-stack list. Decide on a reviewer agent after the pilot.
- **D4. Release.** A hand-off section only. Guarded BMAD stops at the merged pull request. After that, Experion's normal release process applies; the tech lead or release manager signs off. No release guards.
- **D5. Customer acknowledgement.** An optional `customer_ack` block (date, who, brief version, link). For information only; no gate reads it. **Changed while building (2026-11-30):** it goes in `customer-ack.md` next to the brief, not in the brief, because a change to an approved brief makes its approval stale (`COMMIT_APPROVAL_STALE`).
- **D6b. FRD record check (added 2026-11-30, found while writing item 4).** The ready-for-dev gate now compares an approved FRD with its Warden entry (`frd-F-<nnn>`), like the architecture: an FRD edited or reopened after approval blocks code writes. An FRD with no entry keeps the front-matter rule (pre-commit blocks it at commit).
- **D6. Pre-push gap.** Code written before the FRD was reopened can still be pushed. Document this only. Add a pre-push check in Phase 4 if the pilot shows it is needed.
- **D7. Token rules (D1).**
  - Two separate prompts, one per confirmation.
  - Each token is tied to the doc type and the first 6 characters of the document hash.
  - A token works once and expires after 10 minutes.
  - A missing or used token gives the new rule `APPROVAL_NOT_CONFIRMED`.
  - New red-team case: the model runs `grant_approval.py` itself → blocked.
- **D8. One branch,** `feature/GUARD-3-review-followups`, one commit per item below.
- **D9. Dates** as in the header. The Phase 2 `TBD` items take the date of the T5 real-machine test. Shameer changes any date that does not fit IT or BA availability.
- **D10. Where it lives.** This file is the source. A private page is built from it for Manesh G.

## 3. Work items

Effort: XS under 1 hour, S under 1 day, M 2–3 days. Value: H high, M medium, L low.

### P0, by 2026-12-04

| # | Item | Effort | Value | Commit (on the one branch) | Done when |
|---|---|---|---|---|---|
| 1 | **Status refresh:** Phase 3 header and status row; `architecture.md` §11; ADR index dates; ADR 0010 status line (built, waiting for team decision); `phase-2-install-test.md` title; `hooks.md` checks 1 (block part) and 2 marked closed with the Pilot 1 and C3 evidence; `phase-2-red-team.md` "no live session" note points to that evidence | S | H | `GUARD-3: refresh plan, ADR and report statuses` | No doc says "planned" or "not run" for something built or run; each changed line cites its evidence |
| 2 | **Live checks:** one real session for open checks 5, 7, 8 and the `onFailure: "block"` crash; also 3, 4 and `/clear` as a fresh session, if the time allows | S | H | `GUARD-3: record live results for hooks open checks` | `hooks.md` shows each check as Verified (session) or still open with a reason; if check 7 shows that a subagent has its own `session_id`, a follow-up item is added here |
| 3 | **Warden token (D1, D7):** prompt-guard writes the token; `grant_approval.py` checks and uses it; `reopen_document.py` gets the same check; skill text and `guard-rules.md` updated; the known limit at line 349 removed | M | H | `GUARD-3: require a hook-written token for Warden approvals` | Unit tests: valid, missing, used, expired, wrong hash, wrong doc type. Red-team case: the agent runs the script → `APPROVAL_NOT_CONFIRMED`. `install_test.py` and `red_team.py` pass |
| 4 | **Change-control rule (D2, D6)** in `ba-pm.md` ("Change requests") and `developer.md`: who decides, what is blocked, what happens to the plan and the branch, the pre-push gap | S | H | `GUARD-3: write the change-control rule for reopened FRDs` | The guide answers: who decides, what happens to stories, plans and code; a red-team or install case shows the write block after a reopen (add one if none exists) |

### P1, by 2026-12-11

| # | Item | Effort | Value | Commit | Done when |
|---|---|---|---|---|---|
| 5 | **Glossary:** each persona name, skill id, role, and the layer it runs in (Mary, John, Winston, Fenn, Iris, Sloane, Voss, Warden, Sentry, Marshal, Ledger, Gatekeeper, Audit) | S | M | `GUARD-3: add a glossary of agents and skills` | One table in `guides/README.md`; the guides use "Persona (`skill-id`)" the first time a name appears |
| 6 | **RACI:** who approves what (brief, PRD, FRD, architecture, tech stack, stories, plan, review, merge, release hand-off) across BA, PO, architect, developer, reviewer | S | M | `GUARD-3: add a RACI table for approvals` | One table in `guides/README.md`; it matches `ba-pm.md` and `reviewer.md` |
| 7 | **Pilot success criteria** in one section of `phase-3.md`, linked from the trial-run guide: false blocks under 5%, no hook crash, no bypass seen, review records on every pushed branch, events arrive without content | S | M | `GUARD-3: gather the pilot success criteria in one place` | One list with a number or a yes/no check for each criterion |
| 8 | **Release hand-off (D4):** a short section in `architecture.md` and `developer.md` | XS | M | `GUARD-3: say where Guarded BMAD hands over to release` | It names the stop point (merged PR) and the approver after it |
| 9 | **Architect walkthrough (D3)** in `ba-pm.md`: run the architecture workflow, check it with a checklist, approve it with Warden, then the tech-stack list; what `ARCH_UNAPPROVED` means | S | M | `GUARD-3: add the architect walkthrough and checklist` | An architect can follow it without other docs |
| 10 | **Copilot and Cursor risk box** in `guides/README.md` and `developer.md`: what is not guarded (no L1, no prompt check, no write gate) and what still holds (git hooks, review record) | XS | M | `GUARD-3: state the risk for Copilot and Cursor users` | The risk is on the first page a reader opens |
| 11 | **`customer_ack` (D5):** the optional `customer-ack.md` next to the brief, and steps 6–7 in `ba-pm.md` | XS | L | `GUARD-3: add an optional customer acknowledgement record` | `ba-pm.md` shows the file and says it is information only |
| 12 | **Dates (D9):** the Phase 2 `TBD` items and the Gate 3 todos | XS | M | `GUARD-3: set dates on Phase 2 and Gate 3 todos` | No `TBD` date left; Shameer checks them |

### P2, by 2026-12-22 (Gate 3; already in `phase-3.md`)

| # | Item | Effort | Value | Note |
|---|---|---|---|---|
| 13 | **T8:** re-run `install_test.py` and `red_team.py`; write `docs/reports/phase-3-red-team.md` (with the D7 case); update the pilot pack and the deck; draft the Phase 4 plan | M | H | Rebuild the deck here from the final docs (V14) |
| 14 | **T5 real-machine test:** root install, managed file, rollout steps, rollback | M | H | Needs IT; then ADR 0008 can be Accepted |
| 15 | **T9 real Windows check** (`windows-check.md`) | S | H | Needs one named BA; then ADR 0009 can be Accepted |
| 16 | **T7c false-block decisions** with the `pilot-2` numbers (Pilot 1: 7% and 14%) | S | H | Before the HIPAA project (D12) |
| 17 | **Hosting plan:** IT contact, VPN, TLS, retention approved by the compliance owner; backups of the metrics tables | S | M | Built is not required for Gate 3 |
| 18 | **T6 CI layer** (L3), default `off` | M | M | Deferred after Pilot 1; first item to cut |
| 19 | **ADRs 0007 and 0010** move to Accepted by team PR | XS | M | 0007 can go now; 0010 after the team reviews the example |

## 4. Pending work in later phases

- **Phase 4:**
  - ADO and Jira MCP, and the sync of the thin stories (ADR 0010 Phase 2)
  - `epic.md` as a source
  - A semantic prompt check, including free-text PHI (V9)
  - The PostToolUse scan (Pilot 1 finding B)
  - Full Windows: L2 git hooks, real PowerShell guards, Credential Manager, an `msvcrt` queue lock, native delete commands, a Windows install-test runner
  - A role check for the approver once there are real identities
  - The D6 pre-push check, if needed
  - A reviewer agent for the architecture (D3), if the pilot asks for it
  - Copilot and Cursor hooks, once those tools offer blocking hooks
- **Phase 5:** org-wide rollout.

## 5. Risks

- **Item 3 touches the core approval control.** A bug can block every approval, or allow one without a person. Test both directions; keep the old behaviour behind no flag; review it in a fresh session.
- **Item 2 may show a subagent has its own `session_id`.** Then a subagent of the build session could pass as an independent reviewer, unless the `REVIEW_IN_SUBAGENT` rule sees `agent_id`. If so, fix it before the pilot grows.
- **Dates depend on IT and a BA** (items 14, 15, 17). If they slip, Gate 3 slips; P0 and P1 do not depend on them.

## 6. Status (2026-11-30)

Branch `feature/GUARD-3-review-followups`, not pushed. Checks on the last commit: unit tests, `ruff check`,
`ruff format --check`, `scripts/red_team.py` (103 of 103) and `scripts/install_test.py` (205 of 205) pass.

| # | Item | State | Commit |
|---|---|---|---|
| 1 | Status refresh | Done | `af5199d` |
| 2 | Live checks | Done for checks 1, 2, 7, 8 and the `onFailure` crash, and the Warden flow end to end (`docs/hooks.md`, "Live checks of 2026-11-30"). Open: check 3 (this machine's own hook refuses commands that name environment files), check 4 (needs a managed file), the interactive view of check 5, `/clear` | `3e7ec11` |
| 3 | Warden confirmations | Done, then hardened after an independent security review (2 critical, 3 high findings, all fixed with tests and red-team cases) and after a live false block | `6519baf`, `2d58fd8` |
| 4 | Change-control rule | Done; plus D6b, the FRD record check in the gate | `72a9015`, `4ec9d57` |
| 5–12 | Glossary, RACI, success criteria, release hand-off, architect walkthrough, Copilot/Cursor risk, customer acknowledgement, dates | Done | `338976d` … `ef3b4b4` |
| — | Ledger test read the real key file on a developer machine | Fixed (quick fix) | `5e22f5f` |
| 13 | T8 | Partly: the Phase 3 red-team and install reports are committed; the pilot pack, the deck and the Phase 4 draft are open | `f34f577` |
| 14–19 | T5 and T9 real machines, T7c, hosting, T6, ADR acceptance | Open (need IT, a BA, the team) | — |

Changes for pilot projects: run `setup_guard.py` again (the `PreToolUse` matcher now also covers CronCreate,
ScheduleWakeup, RemoteTrigger and SendMessage; `--check` says `NOT up to date` until then). Warden now asks the
person to type `approve <code>` and `read <code>`.

Decisions taken while building (Shameer to confirm in the PR):

- D5: the customer acknowledgement is a file next to the brief, not a field in it (a change to an approved brief
  makes it stale).
- RACI: the architect approves the architecture and the tech-stack list.
- D7: the code is random (not a hash prefix); the request lives 60 minutes, the grant must follow the second
  answer within 10 minutes, and the script checks a hook ticket for the exact bytes (2 minutes).
- New rules beyond D7: `APPROVAL_CALL_SHAPE`, `APPROVAL_ENV_CLEARED`, `APPROVAL_NESTED_SESSION`,
  `APPROVAL_SCHEDULED_ANSWER`, `APPROVAL_NO_TICKET`.
- D6b: the gate checks an FRD's Warden record when there is one.

