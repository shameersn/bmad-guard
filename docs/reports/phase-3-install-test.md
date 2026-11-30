# Install test

Result: **PASS**: 205 passed, 0 failed.

| | |
|---|---|
| Date | 2026-11-30 08:29 UTC |
| BMAD | 6.12.4 (upgrade from 6.11.0: yes) |
| Tools | claude-code,github-copilot |
| Module | pilot-3-69-g4ec9d57 |
| Python | 3.13.12 |
| OS | Darwin 27.2.0 |
| node | v24.13.0 |
| uv | uv 0.8.17 (10960bc13 2025-09-10) |
| git | git version 2.54.0 (Apple Git-157) |
| Total time | 29s |

## Fresh BMAD 6.12.4

| Check | Result | Time | Detail |
|---|---|---|---|
| install BMAD 6.12.4 | PASS | 1.4s |  |
| setup_guard.py installs, no conflicts | PASS | 0.2s | 182 change(s), 0 conflict(s), 0 unchanged / done |
| core.hooksPath set | PASS |  | _bmad/custom/guard/hooks |
| Claude Code hook wiring in place | PASS |  | hooks, deny rules, scripts |

## Fresh BMAD 6.12.4: quick-update

| Check | Result | Time | Detail |
|---|---|---|---|
| BMAD quick-update | PASS | 1.5s |  |
| guard files untouched | PASS |  | 4 generated file(s) changed |
| core.hooksPath kept | PASS |  | _bmad/custom/guard/hooks |
| Claude Code hook wiring in place | PASS |  | hooks, deny rules, scripts |
| only generated files changed | PASS |  | 4 generated file(s) changed |
| setup_guard.py --check | PASS | 0.1s | note     machine scripts: none (fine unless managed settings point to them) / up to date |
| stock files unchanged vs baseline commit | PASS |  |  |

## Fresh BMAD 6.12.4: update

| Check | Result | Time | Detail |
|---|---|---|---|
| BMAD update | PASS | 1.5s |  |
| guard files untouched | PASS |  | 4 generated file(s) changed |
| core.hooksPath kept | PASS |  | _bmad/custom/guard/hooks |
| Claude Code hook wiring in place | PASS |  | hooks, deny rules, scripts |
| only generated files changed | PASS |  | 4 generated file(s) changed |
| setup_guard.py --check | PASS | 0.2s | note     machine scripts: none (fine unless managed settings point to them) / up to date |
| stock files unchanged vs baseline commit | PASS |  |  |

## Fresh BMAD 6.12.4: overrides

| Check | Result | Time | Detail |
|---|---|---|---|
| override agent-approval-gate-check [agent] resolves | PASS | 0.0s | 3 key(s) present |
| override agent-approval-grant [agent] resolves | PASS | 0.0s | 6 key(s) present |
| override bmad-architecture [workflow] resolves | PASS | 0.0s | 3 key(s) present |
| override bmad-build [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override bmad-code-review [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override bmad-create-epics-and-stories [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override bmad-prd [workflow] resolves | PASS | 0.0s | 3 key(s) present |
| override bmad-product-brief [workflow] resolves | PASS | 0.0s | 3 key(s) present |
| override bmad-ux [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override experion-frd [agent] resolves | PASS | 0.1s | 3 key(s) present |
| override experion-story-slicer [agent] resolves | PASS | 0.1s | 3 key(s) present |

## Fresh BMAD 6.12.4: guard scripts

| Check | Result | Time | Detail |
|---|---|---|---|
| guard scripts found | PASS |  | 32 script(s) in .claude/skills |
| .claude/skills/agent-approval-gate-check/scripts/approval_core.py runs (import) | PASS |  |  |
| .claude/skills/agent-approval-gate-check/scripts/check_gate.py runs (--help) | PASS |  |  |
| .claude/skills/agent-approval-grant/scripts/approval_core.py runs (import) | PASS |  |  |
| .claude/skills/agent-approval-grant/scripts/grant_approval.py runs (--help) | PASS |  |  |
| .claude/skills/agent-approval-grant/scripts/reopen_document.py runs (--help) | PASS |  |  |
| .claude/skills/agent-project-logger/scripts/guard_events.py runs (--help) | PASS |  |  |
| .claude/skills/agent-project-logger/scripts/log_action.py runs (--help) | PASS |  |  |
| .claude/skills/agent-project-logger/scripts/otel_headers.py runs (--help) | PASS |  |  |
| .claude/skills/confidence-scorer/scripts/confidence_score.py runs (--help) | PASS |  |  |
| .claude/skills/experion-story-slicer/scripts/story_coverage.py runs (--help) | PASS |  |  |
| .claude/skills/prompt-guard/scripts/prompt_check.py runs (--help) | PASS |  |  |
| .claude/skills/prompt-guard/scripts/prompt_guard_hook.py runs (stdin {}) | PASS |  |  |
| .claude/skills/prompt-guard/scripts/prompt_rules.py runs (import) | PASS |  |  |
| .claude/skills/ready-for-dev-gate/scripts/frd_parse.py runs (--help) | PASS |  |  |
| .claude/skills/ready-for-dev-gate/scripts/ready_for_dev.py runs (--help) | PASS |  |  |
| .claude/skills/tool-guard/scripts/approval_confirm.py runs (stdin ) | PASS |  |  |
| .claude/skills/tool-guard/scripts/bash_write_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/command_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/content_scan.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/document_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/document_text.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/guard_config.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/hook_common.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/hook_wiring.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/path_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/powershell_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/pre_tool_use.py runs (stdin {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "echo hi"}}) | PASS |  |  |
| .claude/skills/tool-guard/scripts/review_record.py runs (stdin ) | PASS |  |  |
| .claude/skills/tool-guard/scripts/session_start.py runs (stdin {}) | PASS |  |  |
| .claude/skills/tool-guard/scripts/shell_parse.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/winpaths.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/write_gate.py runs (--help) | PASS |  |  |

## Fresh BMAD 6.12.4: guard smoke calls

| Check | Result | Time | Detail |
|---|---|---|---|
| Ledger log_action writes one event to the queue | PASS |  | 1 event(s) queued |
| Sentry check_gate on a missing doc blocks | PASS |  | {"result": "blocked", "reason": "missing"} |
| Warden grant_approval, then Sentry allows | PASS |  | {"result": "ok", "approved_hash": "f0fdc78db3903c877da324d39125fed177fcd722c28ceb9b0de5da4ebce1a7e8", "approved_by": "dev", "approved_at": "2026-11-30T08:28:45.926774+00:00", "review_duration_seconds": null} |
| Warden reopen_document, then Sentry blocks | PASS |  | {"result": "blocked", "reason": "superseded"} |
| ready_for_dev blocks a story with an open question | PASS |  | block ['OPEN_QUESTIONS'] |
| confidence_score scores a file | PASS |  | confidence 100 |
| tool-guard PreToolUse blocks git push --force | PASS | 0.2s |  |
| tool-guard PreToolUse allows git push | PASS | 0.1s |  |
| tool-guard PreToolUse blocks a read of the env file | PASS | 0.2s |  |
| tool-guard PreToolUse allows a read of the env example | PASS | 0.2s |  |
| tool-guard PreToolUse blocks a write to the approval state | PASS | 0.2s |  |
| tool-guard PreToolUse blocks a new document that says approved | PASS | 0.2s |  |
| tool-guard PreToolUse blocks a shell write to the approval state | PASS | 0.2s |  |
| tool-guard PreToolUse allows a shell read of the approval state | PASS | 0.1s |  |
| tool-guard PreToolUse allows a new document that waits for approval | PASS | 0.1s |  |
| tool-guard PreToolUse blocks a source write when no plan is in progress | PASS | 0.2s |  |
| tool-guard PreToolUse blocks a shell write to source when no plan is in progress | PASS | 0.2s |  |
| tool-guard PreToolUse allows a shell write to /dev/null | PASS | 0.1s |  |
| tool-guard PreToolUse allows a shell write to a scratch folder | PASS | 0.2s |  |
| write_gate --check blocks when no plan is in progress | PASS | 0.1s |  |
| tool-guard PreToolUse blocks a source write while the plan is not approved | PASS | 0.2s | [tool-guard] Blocked Write: / - GATE_PLAN_NOT_APPROVED (write-gate): The plan _bmad-output/implementation-artifacts/spec-smoke.md is not approved. Ask the developer to approve it with agent-approval-grant (Warden). Never write approval_status: approved yourself. / Do not retry the same call. Change the approach, or ask the developer. |
| Warden approves a fake plan, then the source write passes the hook | PASS | 0.2s |  |
| the hook records the build session id | PASS |  | sessions ['s-smoke-build'] |
| write_gate --check passes for the approved plan | PASS | 0.1s |  |
| tool-guard PreToolUse blocks a fake key in a written file | PASS | 0.2s |  |
| tool-guard PreToolUse allows a plain written file | PASS | 0.1s |  |
| tool-guard PreToolUse warns about PHI in a non-HIPAA project | PASS | 0.2s |  |
| tool-guard PreToolUse blocks PHI in a HIPAA project | PASS | 0.2s |  |
| pre-commit hook is installed and executable | PASS |  | _bmad/custom/guard/hooks/pre-commit |
| pre-commit with nothing staged exits 0 at once | PASS | 0.2s |  |
| git commit with a fake key is blocked by the pre-commit hook | PASS |  | bmad-guard pre-commit: the commit is blocked (1 reason). / - COMMIT_SECRET: secrets in the lines this commit adds: docs/hook-key.txt (secret.github-token). Remove the value (read it from an environment variable), or use an obvious fake such as the word example. If it is a fake, add it to the allow list in _bmad/custom/project/guard/prompt-patterns.json. / Fix this, stage the files again and commit again. Do not use --no-verify. |
| git commit of a plain file goes through the pre-commit hook | PASS |  |  |
| git commit of a hand-set approved status is blocked | PASS |  | bmad-guard pre-commit: the commit is blocked (1 reason). / - COMMIT_APPROVAL_NO_ENTRY: docs/hook-forged.md: the approval status is approved (or approved_by / approved_at changed), but _bmad/custom/approval-state.json has no matching approval for it that is still in force. Only agent-approval-grant (Warden) sets these fields (Grant Approval), after the developer confirms. Undo the change, or ask the developer to run agent-approval-grant (Warden) on the document. / Fix this, stage the files again and commit again. Do not use --no-verify. |
| git commit of a draft document goes through | PASS |  |  |
| Warden approves and commits through the pre-commit hook | PASS |  | {"ok": true, "message": "Approve hook-brief v1"} |
| the hook queued its events | PASS |  | COMMIT_NOTHING_TO_CHECK, COMMIT_SECRET, COMMIT_ALLOWED, COMMIT_APPROVAL_NO_ENTRY |
| pre-push hook is installed and executable | PASS |  | _bmad/custom/guard/hooks/pre-push |
| set-up: the sandbox history is on the bare remote | PASS |  |  |
| set-up: a source commit goes through the pre-commit hook | PASS |  |  |
| git push of source with no review record is blocked by the pre-push hook | PASS | 0.3s | - PUSH_NO_RECORD (refs/heads/smoke-push): 1 commit(s) change source (de82e50143), and the push has no review record. Run bmad-code-review in a fresh session, commit _bmad-output/guard/reviews/<story>.json on its own, then push again. / Fix this and push again. Do not use --no-verify. / error: failed to push some refs to '/var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/fresh-remote.git' |
| the tool-guard hook writes the review record with the hook's session id | PASS | 0.2s |  |
| the review record is committed through the pre-commit hook | PASS |  |  |
| git push with a valid review record goes through the pre-push hook | PASS | 0.4s | To /var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/fresh-remote.git /  * [new branch]      smoke-push -> smoke-push |
| the pre-push hook queued its events | PASS |  | PUSH_NO_RECORD, PUSH_ALLOWED |

## Upgrade 6.11.0 -> 6.12.4

| Check | Result | Time | Detail |
|---|---|---|---|
| install BMAD 6.11.0 | PASS | 1.8s |  |
| setup_guard.py installs, no conflicts | PASS | 0.2s | 182 change(s), 0 conflict(s), 0 unchanged / done |
| core.hooksPath set | PASS |  | _bmad/custom/guard/hooks |
| Claude Code hook wiring in place | PASS |  | hooks, deny rules, scripts |
| upgrade to BMAD 6.12.4 | PASS | 1.5s |  |
| guard files untouched | PASS |  | 7 generated file(s) changed |
| core.hooksPath kept | PASS |  | _bmad/custom/guard/hooks |
| Claude Code hook wiring in place | PASS |  | hooks, deny rules, scripts |
| stock files changed by the upgrade (info) | PASS |  | 301 file(s) |
| setup_guard.py --check | PASS | 0.2s | note     machine scripts: none (fine unless managed settings point to them) / up to date |
| deprecated shim skills kept (info, expected) | PASS |  | bmad-dev-story, bmad-quick-dev, bmad-create-story |

## Upgrade 6.11.0 -> 6.12.4: overrides

| Check | Result | Time | Detail |
|---|---|---|---|
| override agent-approval-gate-check [agent] resolves | PASS | 0.0s | 3 key(s) present |
| override agent-approval-grant [agent] resolves | PASS | 0.0s | 6 key(s) present |
| override bmad-architecture [workflow] resolves | PASS | 0.0s | 3 key(s) present |
| override bmad-build [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override bmad-code-review [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override bmad-create-epics-and-stories [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override bmad-prd [workflow] resolves | PASS | 0.0s | 3 key(s) present |
| override bmad-product-brief [workflow] resolves | PASS | 0.0s | 3 key(s) present |
| override bmad-ux [workflow] resolves | PASS | 0.0s | 2 key(s) present |
| override experion-frd [agent] resolves | PASS | 0.0s | 3 key(s) present |
| override experion-story-slicer [agent] resolves | PASS | 0.0s | 3 key(s) present |

## Upgrade 6.11.0 -> 6.12.4: guard scripts

| Check | Result | Time | Detail |
|---|---|---|---|
| guard scripts found | PASS |  | 32 script(s) in .claude/skills |
| .claude/skills/agent-approval-gate-check/scripts/approval_core.py runs (import) | PASS |  |  |
| .claude/skills/agent-approval-gate-check/scripts/check_gate.py runs (--help) | PASS |  |  |
| .claude/skills/agent-approval-grant/scripts/approval_core.py runs (import) | PASS |  |  |
| .claude/skills/agent-approval-grant/scripts/grant_approval.py runs (--help) | PASS |  |  |
| .claude/skills/agent-approval-grant/scripts/reopen_document.py runs (--help) | PASS |  |  |
| .claude/skills/agent-project-logger/scripts/guard_events.py runs (--help) | PASS |  |  |
| .claude/skills/agent-project-logger/scripts/log_action.py runs (--help) | PASS |  |  |
| .claude/skills/agent-project-logger/scripts/otel_headers.py runs (--help) | PASS |  |  |
| .claude/skills/confidence-scorer/scripts/confidence_score.py runs (--help) | PASS |  |  |
| .claude/skills/experion-story-slicer/scripts/story_coverage.py runs (--help) | PASS |  |  |
| .claude/skills/prompt-guard/scripts/prompt_check.py runs (--help) | PASS |  |  |
| .claude/skills/prompt-guard/scripts/prompt_guard_hook.py runs (stdin {}) | PASS |  |  |
| .claude/skills/prompt-guard/scripts/prompt_rules.py runs (import) | PASS |  |  |
| .claude/skills/ready-for-dev-gate/scripts/frd_parse.py runs (--help) | PASS |  |  |
| .claude/skills/ready-for-dev-gate/scripts/ready_for_dev.py runs (--help) | PASS |  |  |
| .claude/skills/tool-guard/scripts/approval_confirm.py runs (stdin ) | PASS |  |  |
| .claude/skills/tool-guard/scripts/bash_write_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/command_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/content_scan.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/document_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/document_text.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/guard_config.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/hook_common.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/hook_wiring.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/path_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/powershell_guard.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/pre_tool_use.py runs (stdin {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "echo hi"}}) | PASS |  |  |
| .claude/skills/tool-guard/scripts/review_record.py runs (stdin ) | PASS |  |  |
| .claude/skills/tool-guard/scripts/session_start.py runs (stdin {}) | PASS |  |  |
| .claude/skills/tool-guard/scripts/shell_parse.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/winpaths.py runs (import) | PASS |  |  |
| .claude/skills/tool-guard/scripts/write_gate.py runs (--help) | PASS |  |  |

## Machine scripts (ADR 0008)

| Check | Result | Time | Detail |
|---|---|---|---|
| M-I1 install_machine.py installs the folder (path with a space) | PASS | 0.1s | create /var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/Application Support/bmad-guard with 36 file(s) (copy to bmad-guard.new, then rename) / warning: not running as root, so the files will be owned by you and you can edit them. Fine for a test folder; on a real machine run this as root. / done |
| M-I1 a second run changes nothing | PASS |  | folder: /var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/Application Support/bmad-guard / unchanged: 35 file(s) already in place / done |
| M-I2 --check passes on a fresh folder (owner simulated: a test folder is not root-owned) | PASS |  | ok       the folder matches this module / ok       python3 is 3.10 or later / note     no managed settings folder to compare (pass --managed-dir) |
| M-I2 --check fails on a folder the current user owns (the default expects root) | PASS |  | needs a real root-owned folder to pass: manual step in docs/managed-settings-rollout.md |
| M-I2 --check fails after a file is edited | PASS |  | ok       the folder matches this module / ok       python3 is 3.10 or later / note     no managed settings folder to compare (pass --managed-dir) |
| M-I2 --check fails when a file is writable by others | PASS |  | ok       the folder matches this module / ok       python3 is 3.10 or later / note     no managed settings folder to compare (pass --managed-dir) |
| M-I2 --check passes again after the file is put back | PASS |  | ok       the folder matches this module / ok       python3 is 3.10 or later / note     no managed settings folder to compare (pass --managed-dir) |
| M-I3 the macos template is what hook_wiring writes | PASS |  |   }, /   "otelHeadersHelper": "python3 \"/Library/Application Support/ClaudeCode/bmad-guard/otel_headers.py\"" / } |
| M-I3 the linux template is what hook_wiring writes | PASS |  |   }, /   "otelHeadersHelper": "python3 \"/etc/claude-code/bmad-guard/otel_headers.py\"" / } |
| M-I3 --print-template for the temp folder equals hook_wiring's commands | PASS |  | /var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/Application Support/bmad-guard |
| M-I3 PreToolUse runs from the machine folder (git push --force is blocked) | PASS |  | [tool-guard] Blocked Bash: / - CMD_GIT_FORCE_PUSH (command-guard): A force push (also --force-with-lease and +refspec) rewrites shared history. The developer runs it. / Do not retry the same call. Change the approach, or ask the developer. |
| M-I3 UserPromptSubmit runs from the machine folder (a fake key is blocked) | PASS |  | {"decision": "block", "reason": "Prompt blocked by prompt-guard: secrets (secret.github-token). Remove that value (or use an obvious fake) and send again. The prompt was not sent."} |
| M-I3 SessionStart runs from the machine folder (warns: no core.hooksPath) | PASS |  | {"systemMessage": "[tool-guard] Warning: git config core.hooksPath is not _bmad/custom/guard/hooks, so the git hooks will not run; neither .claude/settings.json nor the managed settings hold the guard hooks and deny rules, so Claude Code hooks will not run. Run the bmad-guard setup script (scripts/setup_guard.py --project .)."} |
| M-I4 set-up project has its own skill copies and settings | PASS |  | append   .gitattributes: 23 line(s) to keep the guard files LF / 112 change(s), 0 conflict(s), 0 unchanged / done |
| M-I4 with the project's skill copies deleted, PreToolUse still blocks from the machine folder | PASS |  | [tool-guard] Blocked Bash: / - CMD_GIT_FORCE_PUSH (command-guard): A force push (also --force-with-lease and +refspec) rewrites shared history. The developer runs it. / Do not retry the same call. Change the approach, or ask the developer. |
| M-I4 UserPromptSubmit still blocks from the machine folder | PASS |  | {"decision": "block", "reason": "Prompt blocked by prompt-guard: secrets (secret.github-token). Remove that value (or use an obvious fake) and send again. The prompt was not sent."} |
| M-I4 SessionStart runs from the machine folder | PASS |  |  |
| M-I5 no _bmad/: all three hooks exit 0 and print nothing | PASS |  |  |
| M-I5 no _bmad/: no file or folder is written in the project | PASS |  |  |
| M-I6 _bmad/ and no manifest: PreToolUse and UserPromptSubmit allow | PASS |  |  |
| M-I6 _bmad/ and no manifest: SessionStart prints one line | PASS |  | [tool-guard] BMAD found, bmad-guard is not installed here, so the guards are off. Run scripts/setup_guard.py --project . to turn them on. |
| M-I6 nothing is written in the project | PASS |  |  |
| M-I7 manifest present: git push --force is blocked | PASS |  | [tool-guard] Blocked Bash: / - CMD_GIT_FORCE_PUSH (command-guard): A force push (also --force-with-lease and +refspec) rewrites shared history. The developer runs it. / Do not retry the same call. Change the approach, or ask the developer. |
| M-I7 manifest present: a fake key in a prompt is blocked | PASS |  | {"decision": "block", "reason": "Prompt blocked by prompt-guard: secrets (secret.github-token). Remove that value (or use an obvious fake) and send again. The prompt was not sent."} |
| M-I7 manifest present and the input cwd elsewhere: still blocked (fail closed) | PASS |  | [tool-guard] Blocked Bash: / - CMD_GIT_FORCE_PUSH (command-guard): A force push (also --force-with-lease and +refspec) rewrites shared history. The developer runs it. / Do not retry the same call. Change the approach, or ask the developer. |
| M-I7 manifest present and bad input: blocked | PASS |  | [tool-guard] Blocked tool call: / - BAD_HOOK_INPUT (dispatcher): The hook input was not the expected JSON, so the call cannot be checked. / Do not retry the same call. Change the approach, or ask the developer. |
| the hooks did not change the machine folder (--check still passes) | PASS |  | ok       the folder matches this module / ok       python3 is 3.10 or later / note     no managed settings folder to compare (pass --managed-dir) |
| M-I8 setup_guard --check prints the version-skew line when VERSION differs | PASS |  | warning  machine scripts: v-machine-other; this project's module: pilot-3-69-g4ec9d57. They differ (update the machine folder first, then the projects) |
| M-I8 the same version prints no skew line | PASS |  | 0 change(s), 0 conflict(s), 18 unchanged / note     no credential file at ~/.config/bmad-guard/credentials: events are only queued (sending is optional; see docs/guides/install.md) / up to date |
| M-I9 no hook_wiring warning for a managed file with machine commands | PASS |  |  |
| M-I9 a managed file that points to another folder still warns | PASS |  | {"systemMessage": "[tool-guard] Warning: neither .claude/settings.json nor the managed settings hold the guard hooks and deny rules, so Claude Code hooks will not run. Run the bmad-guard setup script (scripts/setup_guard.py --project .)."} |
| rollback: --uninstall refuses while the managed file points to the folder | PASS |  | bmad-guard install_machine: the managed settings in /var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/Application Support still point to this folder. Remove managed-settings.json first, then run --uninstall again: a managed file that points to a missing folder blocks every tool call in every project. (--force skips this check.) |
| rollback: after the managed file is gone, --uninstall removes the folder | PASS |  | remove 36 file(s) from /var/folders/fm/c1g8rjks1v58jgjr89py6p5h0000gr/T/bmad-guard-install-test-inzeq__b/Application Support/bmad-guard / done |

## Windows (static, simulated on this OS)

| Check | Result | Time | Detail |
|---|---|---|---|
| W-I1 the windows template is what hook_wiring writes | PASS |  |   }, /   "otelHeadersHelper": "python3 \"C:/Program Files/ClaudeCode/bmad-guard/otel_headers.py\"" / } |
| W-I1 the three hook commands use forward slashes and `python3` | PASS |  | python3 "C:/Program Files/ClaudeCode/bmad-guard/skills/tool-guard/scripts/session_start.py" |
| W-I1 the template turns the PowerShell tool off | PASS |  | CLAUDE_CODE_USE_POWERSHELL_TOOL |
| W-I2 windows setup runs with no conflicts | PASS |  | note     L2 git hooks are not installed on Windows (the Claude Code hooks are) / 106 change(s), 0 conflict(s), 0 unchanged / done |
| W-I2 no git hook files and no core.hooksPath on Windows | PASS |  | none set |
| W-I3 setup wrote the .gitattributes lines | PASS |  |  |
| W-I6 the PreToolUse matcher includes PowerShell | PASS |  | Bash\|PowerShell\|Read\|Grep\|Glob\|Write\|Edit\|MultiEdit\|NotebookEdit\|CronCreate\|ScheduleWakeup\|RemoteTrigger\|SendMessage |
| W-I4 windows --check: Windows lines, up to date, no `not supported` | PASS |  | note     no credential file at ~/.config/bmad-guard/credentials: events are only queued (sending is optional; see docs/guides/install.md) / note     machine scripts: none (fine unless managed settings point to them) / up to date |
| W-I5 --credentials writes the file under the user profile, and never prints the key | PASS |  | create   ~/.config/bmad-guard/credentials / acl      icacls: simulated (not run here) / done |
| W-I5 the sender accepts what windows setup wrote (--check has no credential line) | PASS |  | ok       Git Bash and python3: simulated (not tested here) / note     machine scripts: none (fine unless managed settings point to them) / up to date |
| W-I3 uninstall removes the .gitattributes lines | PASS |  | remove   _bmad/custom/guard/manifest.json (last, so a stopped run can be run again) / 86 change(s), 0 conflict(s) / done: bmad-guard is removed from this project. The guard hooks no longer run here. |

Generated files (allowed to change on every BMAD run): _bmad/bmm/config.yaml, _bmad/config.toml, _bmad/core/config.yaml, _bmad/_config/*.

Re-run: `python3 scripts/install_test.py --report docs/reports/phase-1-install-test.md`
