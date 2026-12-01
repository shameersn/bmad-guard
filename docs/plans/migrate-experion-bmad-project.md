# Plan: move a running experion-bmad project to bmad-guard

> **Draft, 2026-12-01.** Decisions D1–D10 are from Shameer (2026-12-01). Open: the ticket id only.

| | |
|---|---|
| Ticket | TBD (ask Shameer) |
| For | The lead who moves one project. Once per project. |
| Project | `<project>`: a live project that runs the experion-bmad prototype (BMAD 6.11.0, prototype guard skills, Husky) |
| Time | About half a day: 2 hours rehearsal on a copy, 2 hours on the real project, then each team member 10 minutes |
| Inputs | `docs/guides/install.md`, `docs/guides/setup-lead.md`, `docs/guides/windows-check.md`, `module/skills/tool-guard/references/guard-rules.md`, `module/hooks/README.md`; experion-bmad repo as the reference for what the prototype left |
| Out of scope | Moving old approvals to the new format. Rewriting old stories. Changes to the bmad-guard module. |

## Decisions

| Id | Decision | What it means here |
|---|---|---|
| D1 | Keep the old approval trail as it is. No migration and no new approval of the old PRD or architecture. | `_bmad/custom/approval-state.json` is not edited. Old entries stay. **Consequence:** the old entries hold absolute Windows paths (`D:\...`), so Sentry does not match them (`check_gate.py`: `blocked`, reason `unapproved`). New work must start from documents approved under the guard. See "Old approvals" in step 5. |
| D2 | Stories start fresh. No story has started. | The new flow is used from an approved PRD on: PRD → FRD (Fenn) → thin stories (Sloane) → `bmad-build`. Old epics and stories stay as history only. |
| D3 | Drop Husky. | The guard's Python git hooks replace it. `revert-brief-status.js` goes too. |
| D4 | Windows users follow the Windows plan after the swap. | `docs/guides/windows-check.md` and the Windows part of `install.md`. Windows has L1 (Claude Code hooks) only, no git hooks. |
| D5 | Keep every generated file. | Nothing under `_bmad-output/` is changed or deleted. Checked in step 7. |
| D6 | Delete the top-level `skills/` folder. | The prototype's skill sources. Nothing at runtime reads it. experion-bmad keeps its copy. |
| D7 | Use the new templates. Keep `_bmad/custom/templates/` as it is. | Its brief, PRD and architecture templates were loaded only by the old overrides (step 2 deletes them). No stock BMAD 6.12.4 skill and no new override reads them (checked 2026-12-01), so they become unused. Fenn and Sloane use their built-in templates; a team that wants its own puts `frd-template.md` or `story-template.md` in that folder. Setup never writes there. |
| D8 | Treat the project as HIPAA. | `phi = "block"` in `_bmad/custom/prompt-guard.toml` (step 4). Fake data only; allow-list fakes in `_bmad/custom/project/guard/prompt-patterns.json`. |
| D9 | Branch `chore/bmad-guard-migration` from the main branch. | In the project. |
| D10 | The ticket id. | TBD. Use it in every commit message (`<TICKET>: ...`). |

## Steps

Every step ends in its own commit, so a step can be reverted alone. Do steps 0 to 7 on a **copy first** (rehearsal), then on the real project.

### 0. Prepare (lead, macOS or Linux)

1. Tools: Python 3.10+ as `python3`, git, Node with `npx`, `uv`, Claude Code 2.1.295+ (`install.md`, section 1).
2. bmad-guard at the pilot tag, outside the project (`install.md`, section 2).
3. In the project: working tree clean, on the main branch, **all source commits pushed**. Otherwise the first push after setup fails with `PUSH_NO_RECORD`.
4. Tag the start point: `git tag pre-bmad-guard`.
5. Rehearsal copy: `git clone <project> <scratch>/<project>-rehearsal`. Do the steps there first.
6. Make the branch: `git switch -c chore/bmad-guard-migration`.
7. Record the before-state, for step 7:
   ```bash
   git ls-files _bmad-output | sort > /tmp/outputs-before.txt
   git config core.hooksPath           # expected: .husky/_ or empty
   ```
8. Look for old plans that the write gate would take as the current plan: a Markdown file under `_bmad-output/` with `status: in-progress` and a plan marker (`route`, `approval_status`, `review_loop_iteration` or `baseline_commit`).
   ```bash
   grep -rlE "^status: *in-progress" _bmad-output | xargs grep -lE "^(route|approval_status|review_loop_iteration|baseline_commit):"
   ```
   Every hit must be closed **by a person**: set its `status` to `done` or `cancelled`. Under D2 nothing is in progress, so expect no hits. Commit: `<TICKET>: close stale prototype plans`.

### 1. Remove Husky (D3)

- `package.json`: remove `"prepare": "husky"` and the `husky` devDependency. **This matters:** while `prepare` stays, every `npm install` sets `core.hooksPath` back to Husky, and the guard's git hooks stop without a message.
- Delete `.husky/` and `scripts/revert-brief-status.js` (it only logged through the prototype logger; Warden and the pre-commit hook now cover approvals).
- Run `npm install` to update `package-lock.json`.
- `git config --local --unset core.hooksPath`.
- Commit: `<TICKET>: drop Husky`.

### 2. Remove the prototype guard

Delete whole folders, not single files. Setup only overwrites files it ships. Prototype-only files (`scripts/tests/`, `.memlog.md`, old reference files) would stay inside the new skill folders.

1. **Save project rules first.** Read each old override in `_bmad/custom/`. Copy the lines that belong to this project only (context files, project rules) into `_bmad/custom/project/<skill>/<name>.md`. Lines from `bmad-create-story.toml`, `bmad-dev-story.toml` and `bmad-quick-dev.toml` go to `_bmad/custom/project/bmad-build/` (6.12.4 folds those skills into `bmad-build`). Org-wide guard rules are not copied: the new overrides have them.
2. Delete:

   | Path | Why |
   |---|---|
   | `.claude/skills/` and `.agents/skills/`: `agent-approval-gate-check`, `agent-approval-grant`, `agent-project-logger`, `confidence-scorer`, `experion-brief-review`, `prompt-guard`, `ready-for-dev-gate`, `tool-guard` | Prototype or partial copies. Setup installs fresh ones. |
   | `.claude/skills/prompt-gateway-guard/`, `_bmad/custom/prompt-gateway-guard.toml`, `.claude/hooks/prompt_gateway_check.py` | Replaced by `prompt-guard` (ADR 0006). |
   | The `UserPromptSubmit` entry that runs `prompt_gateway_check.py` in `.claude/settings.json` (edit by hand; keep other entries) | Otherwise every prompt is checked twice, with a 55-second timeout. |
   | `_bmad/custom/`: `agent-approval-gate-check.toml`, `agent-approval-grant.toml`, `bmad-architecture.toml`, `bmad-build.toml`, `bmad-code-review.toml`, `bmad-create-epics-and-stories.toml`, `bmad-create-story.toml`, `bmad-dev-story.toml`, `bmad-prd.toml`, `bmad-product-brief.toml`, `bmad-quick-dev.toml`, `bmad-ux.toml` | Old overrides. Setup reports them as conflicts. The three story and dev overrides no longer apply in 6.12.4. |
   | `_bmad/custom/guard/`, if a partial install is there | Old manifest. |
   | `skills/` (top level) | Prototype sources (D6). |

3. **Keep:** `_bmad/custom/approval-state.json` (D1), `_bmad/custom/project.json` (same format the guard uses: `{"project_name": ...}`), `_bmad/custom/config.toml`, `_bmad/custom/templates/` (D7), `_bmad/custom/.gitignore`, all of `_bmad-output/` (D5).
4. Commit: `<TICKET>: remove the experion-bmad prototype guard`.

### 3. Upgrade BMAD 6.11.0 → 6.12.4

```bash
npx -y bmad-method@6.12.4 install --directory . --modules bmm \
  --tools claude-code,github-copilot --user-name "<lead name>" --yes
```

- Keep the output folder `_bmad-output`. With another name the write gate blocks every source write.
- Check: `git status --short _bmad-output` prints nothing. `_bmad/_config/manifest.yaml` says 6.12.4.
- Check: `.claude/skills/bmad-build/` exists.
- Commit: `<TICKET>: upgrade BMAD to 6.12.4`.

### 4. Install bmad-guard

```bash
python3 <bmad-guard>/scripts/setup_guard.py --project . --dry-run
```

- Expected: `0 conflict(s)`. A conflict means step 2 missed a file. Fix it; do **not** use `--force` without reading the list.
- Then the real run, then `--check` (must say `up to date`).
- HIPAA (D8): create `_bmad/custom/prompt-guard.toml` **by hand** (the agent cannot write it: `DOC_GUARD_SCRIPTS`):

  ```toml
  [agent]
  phi = "block"
  ```

  A value that looks like a real identifier is then blocked in prompts, writes and commits, also in test data. Use the allow-listed fakes (`install.md`, section 6).
- Commit: `<TICKET>: add bmad-guard`. This commit already goes through the new pre-commit hook. That is the first test.

### 5. Old approvals (D1)

No step. The old entries in `approval-state.json` stay as they are.

What to expect:

- New work starts from a PRD and an architecture that Warden approves under the guard. Fenn checks the PRD (`doc_type` `prd`) and Sloane checks the architecture (`doc_type` `architecture`) with Sentry.
- If the team builds FRDs from the **old** PRD, Sentry blocks with `unapproved`: the old entry's `D:\...` path does not match. Do not edit `approval-state.json` to fix it. The fix is one Warden approval of that document (two confirmations). Warden moves the old entry into that entry's `history` (it keeps the last 20), so the old trail is not lost. Record this as a change to D1 first.
- Do not edit an old document that says `status: approved`. A commit of it fails with `COMMIT_APPROVAL_NO_ENTRY` or `COMMIT_APPROVAL_STALE`. To change one, reopen it with Warden first.

### 6. Start the new flow (D2)

1. Fenn writes one FRD per PRD feature. Iris reviews each one. Warden approves each FRD (`frd-F-<nnn>`).
2. Sloane writes thin stories and the build order from the approved FRDs and architecture. Her ids (`F001-02`, `T-01`) do not collide with the old ids (`2-3`).
3. Old `epics.md`, old stories and an old `sprint-status.yaml` stay where they are. Nobody builds from them. Run sprint planning again on Sloane's stories.
4. Each story: `bmad-build` (Gatekeeper, plan, Warden, write gate), then a review in a **new** session, then push.

### 7. Verify (done when all pass)

```bash
python3 <bmad-guard>/scripts/setup_guard.py --project . --check     # up to date
git config core.hooksPath                                          # _bmad/custom/guard/hooks
python3 .claude/skills/tool-guard/scripts/write_gate.py --check    # blocks: GATE_NO_ACTIVE_PLAN
git ls-files _bmad-output | sort | diff /tmp/outputs-before.txt -  # no lines removed (D5)
git diff pre-bmad-guard -- _bmad-output                             # only new files, no changes to old ones
npm install && git config core.hooksPath                            # still _bmad/custom/guard/hooks
```

- A new Claude Code session shows no `[tool-guard]` warning at the start.
- On a throwaway branch: a commit that adds a fake key is blocked with `COMMIT_SECRET`. Delete the branch after.
- `git diff pre-bmad-guard -- _bmad/custom/approval-state.json` prints nothing (D1): the old trail is unchanged.
- Push the branch, open the PR. The lead pushes; review by a second person.

### 8. Team rollout

- Each person on macOS or Linux: pull, then run `setup_guard.py --project . ` once (`core.hooksPath` is local git config), then `--check`. Guide: `setup-ba.md`.
- Each person on Windows: the Windows plan (D4): `install.md` "Windows" and `windows-check.md`. L1 only. Until `windows-check.md` passes on a real machine, do not say Windows works.
- Optional, per person: collector credentials (`install.md`, "Optional: send events to the collector").

## Rollback

- Before the PR merge: delete the branch. The main branch is unchanged.
- After the merge: run `setup_guard.py --project . --uninstall --dry-run`, then without `--dry-run`, in your own terminal. Then `git revert` the step commits in reverse order. Old outputs and `approval-state.json` are never removed by uninstall.

## Risks

| Risk | Effect | Mitigation |
|---|---|---|
| `"prepare": "husky"` left in `package.json` | `npm install` turns off the git hooks without a message | Step 1; the last check in step 7 |
| Old plan file with `status: in-progress` | The write gate takes it as the current plan | Step 0.8 |
| Old approvals with `D:\` paths | Work built on the old PRD or architecture is blocked by Sentry (`unapproved`) | D1: start from documents approved under the guard; if not, one Warden approval (step 5) |
| Project rules lost with the old overrides | Agents miss project context | Step 2.1 |
| Windows not tested on a real machine | Guards may fail closed (every tool blocked) for Windows users | D4; one Windows user runs `windows-check.md` first |
| Unpushed source commits at the start | First push blocked with `PUSH_NO_RECORD` | Step 0.3 |
| bmad-guard is still a pilot (README: "Not ready for use") | Real work may hit false blocks | Report each false block with its rule id; do not work around it |
