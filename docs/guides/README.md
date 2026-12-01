# Pilot pack

Guides for the people who use Guarded BMAD in the pilot (GUARD-3, T0). Start with the install guide. Then read the guide for your role.

| Document | For | What |
|---|---|---|
| [setup-it-admin.md](setup-it-admin.md) | IT admins, DevOps | Start the collector, create, rotate and remove each person's key, share it safely, optional managed settings. |
| [setup-lead.md](setup-lead.md) | The lead or architect | Add bmad-guard to a new or existing project once: setup, project name, HIPAA setting, commit, tell the team. |
| [setup-ba.md](setup-ba.md) | BAs and everyone who joins a set-up project | First-time setup in plain steps: check the computer, clone, run setup, connect to the dashboard, start Claude. |
| [install.md](install.md) | Everyone | Prerequisites, setup script, what it changes, HIPAA setting, how to read a block message, rollback by hand, FAQ. |
| [developer.md](developer.md) | Developers | Plan, approval, write gate, build record, pre-commit, sensitive paths, destructive commands. |
| [ba-pm.md](ba-pm.md) | BAs, PMs, POs, architects | The BA workflow step by step (who and which agent), FRDs per PRD feature, Warden approvals, the Sentry check, open questions, the ready-for-dev format. |
| [reviewer.md](reviewer.md) | Reviewers | Review in a fresh session, the review record, pre-push rules. |
| [windows-check.md](windows-check.md) | One BA on Windows, with a helper | The manual check for Windows (GUARD-3 T9): 11 steps, a results table. Not run yet. |
| [trial-run.md](trial-run.md) | Shameer | The clinic-booking trial: set-up, about 20 try-this / expect-that steps, a results table. |
| [demo-run.md](demo-run.md) | Shameer | The 45-minute live demo for senior review: prepare, rehearse and tag, live steps, Grafana close. Kit in [`demo/`](../../demo/README.md). |
| [../architecture.md](../architecture.md) | Everyone who wants to know how it works | Layers, guards, process flow, events and privacy, fail-closed behaviour, limits. |

Deck: [Guarded BMAD pilot briefing](https://claude.ai/artifact/GZAHhyHojnMoc6Hn2hktkD) (10 slides, a Claude artifact; private until Shameer shares it; exports to .pptx or PDF). Built from these docs: if they change, update the deck.

> **Claude Code only.** The pilot guards Claude Code. If you use BMAD from **GitHub Copilot or Cursor**, only the git
> hooks (L2) guard your work. Not guarded there: the prompt check (secrets and patient identifiers go to the model),
> the command and path guards (`rm -rf`, `git reset --hard` and secret files are not stopped), the document guard (the
> agent can edit `approval-state.json` and approval fields), the write gate (code can be written with no approved plan
> or ready story), and the hook-written review record. Still guarded at `git commit` and `git push`: secrets and PHI in
> staged files, approval fields without a Warden entry, the tech-stack list, and a review record before a push (without the
> Claude Code hook there is no build record and the review record cannot be written by the hook, so it proves less). Use Claude Code for pilot work, or treat Copilot and Cursor work as unguarded until they
> offer blocking hooks (Phase 4).

## Names you will see

The guides use a person's name for each agent. The skill id is what you type or what Claude Code shows. The first
time a guide names an agent, it writes both: "Warden (`agent-approval-grant`)".

| Name | Skill id | Who made it | What it does | When it runs |
|---|---|---|---|---|
| Mary | `bmad-agent-analyst` | BMAD (stock) | Business analyst: writes the brief | Step 1, you start it |
| John | `bmad-agent-pm` | BMAD (stock) | Product manager: writes the PRD | Step 8, you start it |
| Winston | `bmad-agent-architect` (`bmad-architecture`) | BMAD (stock) | Architect: writes the architecture | After the PRD, you start it |
| Voss | `experion-brief-review` | Guarded BMAD | Reviews the brief, writes `review-report.md` | On its own, after the brief |
| Fenn | `experion-frd` | Guarded BMAD | Writes one FRD per PRD feature | You start it, once per feature |
| Iris | `experion-frd-review` | Guarded BMAD | Reviews each FRD, writes `frd-review.md` | On its own, after each FRD |
| Sloane | `experion-story-slicer` | Guarded BMAD | Writes thin stories from the approved FRDs | You start it |
| Warden | `agent-approval-grant` | Guarded BMAD | Asks you two questions, then records the approval | End of each document workflow and of the plan |
| Sentry | `agent-approval-gate-check` | Guarded BMAD | Checks that the document before is approved and unchanged | Start of the next workflow |
| Gatekeeper | `ready-for-dev-gate` | Guarded BMAD | Counts open questions and assumptions in a story and its FRD | Before a build, and on each code write |
| Turnstile | `tool-guard` | Guarded BMAD | The Claude Code hooks: commands, paths, documents, write gate, content scan, review record | Every tool call (L1) |
| Marshal | `prompt-guard` | Guarded BMAD | Checks each prompt for secrets, patient identifiers and injection | Every prompt (L1) |
| Audit | `confidence-scorer` | Guarded BMAD | Scores each changed code file (documents score their own confidence in their front matter) | After a build |
| Ledger | `agent-project-logger` | Guarded BMAD | Writes guard events to the local queue (no content); sends them when a collector is set | Every guard decision |

Other words: **L1** is the Claude Code hooks, **L2** the git hooks (`pre-commit`, `pre-push`), **L3** the CI check
(planned). **FRD** is the functional requirements document of one feature (`F-001`); **FR** is one requirement in it
(`FR-F001-02`). A **thin story** points to FR ids and holds no requirement text.

## Who approves what

R: does the work. A: approves, one person. C: asked before. I: told after. "Warden" means the approval is recorded by
Warden (`agent-approval-grant`) after two questions; the person in the A column answers them.

| What | BA | PO | Architect | Developer | Reviewer | Tech lead / release manager |
|---|---|---|---|---|---|---|
| Brief (Mary, Voss) | R | **A** (Warden) | I | | | |
| Customer acknowledgement of the brief summary | R | C | | | | |
| PRD (John) | R | **A** (Warden) | C (feasibility) | I | | |
| FRD per feature (Fenn, Iris) | R | **A** (Warden); decides disputed findings | C | I | | |
| Architecture (Winston) | C | C | R, **A** (Warden) | I | | I |
| Tech-stack list | | | R, **A** (Warden) | I | | |
| Thin stories (Sloane) | R | **A** (no Warden step; the coverage script checks them) | C (technical stories) | I | | |
| A change to an approved FRD during a build | R (reopen, edit) | **A** (in now or later) | C | I (re-plan) | I | |
| Plan of a story (`bmad-build`) | | | C | R, **A** (Warden) | | |
| Code | | | | R | | |
| Review and review record | | | | I | R, **A** (fresh session) | |
| Merge of the pull request | | | | R | C | **A** (outside Guarded BMAD) |
| Release and deployment | | I | C | C | | R, **A** (outside Guarded BMAD) |

The approver of a document must not be the agent. Claude never answers Warden's questions for you.

## Where the rules are

- Tool-call rules (`CMD_`, `PATH_`, `DOC_`, `GATE_`, `CONTENT_`, `REVIEW_`, `PS_`): [guard-rules.md](../../module/skills/tool-guard/references/guard-rules.md).
- Git hook rules (`COMMIT_`, `PUSH_`): [module/hooks/README.md](../../module/hooks/README.md).
- Question and answer format: [ready-for-dev-markup.md](../ready-for-dev-markup.md).
- How Claude Code hooks behave: [hooks.md](../hooks.md). Managed settings for IT: [managed-settings-rollout.md](../managed-settings-rollout.md).
- Decisions: [docs/adr/](../adr/README.md). The plan for the pilot: [phase-3.md](../plans/phase-3.md).

## Keep it true

Every command, flag, file path and rule id in these guides was checked against the code. When the code changes, change the guide in the same pull request. Phase 3 T8 updates the pack for events, credentials and CI.
