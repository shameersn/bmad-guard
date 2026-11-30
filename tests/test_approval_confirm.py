# /// script
# requires-python = ">=3.10"
# ///
"""Unit tests for the Warden confirmations (GUARD-3 review follow-up, item 3): approval_confirm.py.

The person's typed answers (`approve <code>`, `read <code>`) are recorded by the prompt hook; the PreToolUse guard then
allows `grant_approval.py` once, for that document, from that session. The tests check both directions: a grant
without both answers is blocked, and the normal flow is allowed. Fake projects and fake documents only.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
from datetime import timedelta
from unittest import mock

from tests.guard_harness import ROOT, GuardTestCase

ac = importlib.import_module("approval_confirm")

GRANT = ".claude/skills/agent-approval-grant/scripts/grant_approval.py"
DOC = "_bmad-output/planning-artifacts/prd.md"
STATE = "_bmad/custom/approval-state.json"
CALL = f"python3 {GRANT} --doc-path {DOC} --doc-type prd --state-file {STATE} --approved-by dev"
PROMPT_HOOK = ROOT / "module/skills/prompt-guard/scripts/prompt_guard_hook.py"


class ConfirmCase(GuardTestCase):
    def setUp(self):
        super().setUp()
        self.write(DOC, "---\napproval_status: review\n---\n# PRD\nFake product.\n")

    def request(self, doc: str = DOC, doc_type: str = "prd") -> str:
        return ac.new_request(self.project, doc, doc_type, cwd=self.project)["code"]

    def answer(self, text: str, session: str = "s-test") -> dict | None:
        return ac.confirm(self.project, text, session)

    def grant(self, command: str = CALL, session: str = "s-test") -> list[str]:
        raw = json.dumps(self.payload("Bash", {"command": command}, session_id=session))
        return [v.code for v in ac.check(json.loads(raw), self.project)]

    def confirmed(self, session: str = "s-test") -> str:
        code = self.request()
        self.answer(f"approve {code}", session)
        self.answer(f"read {code}", session)
        return code

    def store(self) -> list[dict]:
        return ac.load(self.project)


class CommandShapeTests(ConfirmCase):
    def test_commands_that_do_not_touch_the_script(self):
        for command in ("ls", "git status", f"python3 {GRANT.replace('grant_approval', 'reopen_document')} --x y"):
            with self.subTest(command=command):
                self.assertEqual(ac.grant_call(command), ("none", None))

    def test_reading_the_script_is_allowed(self):
        for command in (
            f"cat {GRANT}",
            f"grep -n main {GRANT}",
            f"head -5 {GRANT} | wc -l",
            f"ls -l {GRANT}",
            'find . -name "grant_approval.py" -not -path "./.git/*" ; ls docs/ ; cat x.md | head -80',  # live
        ):
            with self.subTest(command=command):
                self.assertEqual(ac.grant_call(command)[0], "read")
                self.assertEqual(self.grant(command), [])

    def test_one_plain_call_is_checked(self):
        kind, argv = ac.grant_call(CALL)
        self.assertEqual(kind, "call")
        self.assertEqual(argv[:2], ["--doc-path", DOC])
        self.assertEqual(ac.grant_call(f'python3 "$CLAUDE_PROJECT_DIR/x/{ac.SCRIPT_NAME}" --help')[0], "shape")

    def test_other_shapes_are_blocked(self):
        for command in (
            f"{CALL} && echo done",
            f"cat {GRANT} | python3 - --doc-path {DOC}",
            f"cp {GRANT} /tmp/g.py",
            f"mv {GRANT} x.py",
            f"ln -s {GRANT} x.py",
            f"sh -c '{CALL}'",
            f'bash -c "{CALL}"',
            f"X=1 {CALL}",
            f"python3 {GRANT} --doc-path $DOC --doc-type prd",
            f"python3 - <<'EOF'\nimport runpy; runpy.run_path('{GRANT}')\nEOF",
            f"uv run {GRANT} --doc-path {DOC} --doc-type prd",
            f"sed -i s/a/b/ {GRANT}",
            f"cat {GRANT} > copy.py",
            f"find . -name grant_approval.py -exec python3 {{}} --doc-path {DOC} \\;",
            "find . -name grant_approval.py -delete",
            f'python3 {GRANT} --doc-path {DOC} --doc-type prd "unclosed',
            # from the independent security review (2026-11-30)
            f"python3 {GRANT.replace('grant_approval', 'grant_approva?')} --doc-path {DOC} --doc-type prd",
            f"python3 .claude/skills/agent-approval-grant/scripts/*.py --doc-path {DOC} --doc-type prd",
            f"python3 $SCRIPT --doc-path {DOC} --doc-type prd",
            f"cat {GRANT} | tee /tmp/w/g.py",
            f"{CALL} --doc-pa docs/b.md",
            f"{CALL} --doc-path {DOC}",
            CALL.replace(STATE, ".claude/settings.json"),
            f"{CALL} --hash-mode build",
            f"{CALL} --approved-at 2026-01-01T00:00:00Z",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.grant(command), ["APPROVAL_CALL_SHAPE"])

    def test_help_is_allowed(self):
        self.assertEqual(self.grant(f"python3 {GRANT} --help"), [])
        self.assertEqual(
            self.grant("cd .claude/skills/agent-approval-grant && python3 scripts/grant_approval.py -h"), []
        )
        self.assertEqual(self.grant(f"python3 {GRANT} --help > out.txt"), ["APPROVAL_CALL_SHAPE"])


class FlowTests(ConfirmCase):
    def test_no_request_blocks(self):
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_both_answers_allow_one_grant(self):
        self.confirmed()
        self.assertEqual(self.grant(), [])
        self.assertTrue(self.store()[0]["used_at"])
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])  # used up

    def test_a_request_alone_or_one_answer_blocks(self):
        code = self.request()
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])
        self.answer(f"approve {code}")
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_read_before_approve_is_not_recorded(self):
        code = self.request()
        found = self.answer(f"read {code}")
        self.assertEqual(found["event"][1], "APPROVAL_CONFIRM_ORDER")
        self.answer(f"approve {code}")
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])  # the early read did not count

    def test_a_new_approve_starts_the_pair_again(self):
        code = self.confirmed()
        self.answer(f"approve {code}")
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_answers_from_another_session_do_not_count(self):
        self.confirmed(session="s-other")
        self.assertEqual(self.grant(session="s-test"), ["APPROVAL_NOT_CONFIRMED"])
        code = self.request()
        self.answer(f"approve {code}", "s-test")
        self.assertEqual(self.answer(f"read {code}", "s-other")["event"][1], "APPROVAL_CONFIRM_ORDER")

    def test_a_document_changed_after_the_request_blocks(self):
        self.confirmed()
        self.write(DOC, "---\napproval_status: review\n---\n# PRD\nChanged after the questions.\n")
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_another_document_or_doc_type_blocks(self):
        self.write("_bmad-output/planning-artifacts/arch.md", "# Arch\n")
        self.confirmed()
        self.assertEqual(
            self.grant(CALL.replace("--doc-type prd", "--doc-type architecture")), ["APPROVAL_NOT_CONFIRMED"]
        )
        other = CALL.replace(DOC, "_bmad-output/planning-artifacts/arch.md")
        self.assertEqual(self.grant(other), ["APPROVAL_NOT_CONFIRMED"])
        self.assertEqual(self.grant(), [])  # the confirmed one still works

    def test_the_same_file_by_another_spelling_counts(self):
        self.confirmed()
        self.assertEqual(self.grant(CALL.replace(DOC, f"./{DOC}")), [])

    def test_a_late_grant_blocks(self):
        self.confirmed()
        later = ac.now() + timedelta(minutes=ac.GRANT_MINUTES + 1)
        with mock.patch.object(ac, "now", return_value=later):
            self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_an_old_request_cannot_be_answered(self):
        code = self.request()
        later = ac.now() + timedelta(minutes=ac.REQUEST_MINUTES + 1)
        with mock.patch.object(ac, "now", return_value=later):
            self.assertEqual(self.answer(f"approve {code}")["event"][1], "APPROVAL_CONFIRM_UNKNOWN")

    def test_a_new_request_replaces_the_old_code(self):
        old = self.request()
        new = self.request()
        self.assertNotEqual(old, new)
        self.assertEqual(self.answer(f"approve {old}")["event"][1], "APPROVAL_CONFIRM_UNKNOWN")
        self.assertEqual(len(self.store()), 1)

    def test_a_broken_store_confirms_nothing(self):
        self.write(ac.STORE_REL, "{not json")
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_a_missing_session_blocks(self):
        self.confirmed()
        payload = self.payload("Bash", {"command": CALL})
        payload.pop("session_id")
        self.assertEqual([v.code for v in ac.check(payload, self.project)], ["APPROVAL_NOT_CONFIRMED"])


class PromptTests(ConfirmCase):
    def test_only_an_exact_answer_counts(self):
        code = self.request()
        for text in (f"approve {code} and ship it", f"I approve {code}", "approve", f"approve  {code}x", "read me"):
            with self.subTest(text=text):
                self.assertIsNone(self.answer(text))
        self.assertEqual(self.answer(f"  APPROVE {code.upper()}.  ")["event"][1], "APPROVAL_CONFIRMED")

    def test_messages_name_the_document_never_the_code(self):
        code = self.request()
        found = self.answer(f"approve {code}")
        self.assertIn(DOC, found["user"])
        self.assertIn("1 of 2", found["user"])
        self.assertNotIn(code, found["user"] + found["model"] + json.dumps(found["event"]))

    def test_no_session_is_not_recorded(self):
        code = self.request()
        self.assertEqual(self.answer(f"approve {code}", "")["event"][1], "APPROVAL_CONFIRM_NO_SESSION")


class RequestCommandTests(ConfirmCase):
    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.project)}),
            mock.patch("os.getcwd", return_value=str(self.project)),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = ac.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_request_prints_the_two_answers(self):
        code, out, _ = self.run_cli("request", "--doc-path", str(self.project / DOC), "--doc-type", "prd")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["first_answer"], f"approve {data['code']}")
        self.assertEqual(data["doc_path"], DOC)
        self.assertEqual(self.store()[0]["sha256"], ac.file_sha256(self.project / DOC))

    def test_bad_requests_are_refused(self):
        outside = self.home / "elsewhere.md"
        outside.write_text("x")
        for args in (
            ("request",),
            ("request", "--doc-path", str(self.project / DOC)),
            ("request", "--doc-path", str(outside), "--doc-type", "prd"),
            ("request", "--doc-path", str(self.project / "missing.md"), "--doc-type", "prd"),
            ("request", "--doc-path", str(self.project / DOC), "--doc-type", "bad type!"),
            ("grant", "--doc-path", str(self.project / DOC), "--doc-type", "prd"),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli(*args)[0], 2)
        self.assertEqual(self.store(), [])


class StoreProtectionTests(ConfirmCase):
    def test_the_agent_cannot_write_the_store(self):
        self.request()
        store = ac.STORE_REL
        self.assertEqual(
            self.codes("Write", {"file_path": str(self.project / store), "content": "{}"}), ["DOC_APPROVAL_STATE"]
        )
        self.assertBlocks(f"echo '{{}}' > {store}", "DOC_APPROVAL_STATE")
        self.assertBlocks(f"rm -rf {ac.STORE_DIR_REL}", "CMD_RM_RECURSIVE", "DOC_APPROVAL_STATE")
        self.assertBlocks(f"rm {ac.STORE_REL}", "DOC_APPROVAL_STATE")
        self.assertAllows(f"cat {store}", "ls .bmad-guard/events")

    def test_the_request_command_is_allowed(self):
        script = ROOT / "module/skills/tool-guard/scripts/approval_confirm.py"
        self.assertAllows(f"python3 {script} request --doc-path {DOC} --doc-type prd")


class DispatcherTests(ConfirmCase):
    def test_the_guard_is_registered_and_blocks_through_the_entry(self):
        raw = json.dumps(self.payload("Bash", {"command": CALL}))
        code, _, err = self.entry(raw)
        self.assertEqual(code, 2)
        self.assertIn("APPROVAL_NOT_CONFIRMED", err)
        self.assertIn("approve <code>", err)

    def test_the_whole_flow_through_the_entry(self):
        self.confirmed()
        code, _, err = self.entry(json.dumps(self.payload("Bash", {"command": CALL})))
        self.assertEqual((code, err), (0, ""))


class PromptHookTests(ConfirmCase):
    """The prompt-guard hook as Claude Code runs it: a child process with the hook JSON on stdin."""

    def run_hook(self, prompt: str, session: str = "s-test") -> dict | None:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("BMAD_GUARD_", "CLAUDE_"))}
        env["CLAUDE_PROJECT_DIR"] = str(self.project)
        payload = {
            "prompt": prompt,
            "session_id": session,
            "cwd": str(self.project),
            "hook_event_name": "UserPromptSubmit",
        }
        proc = subprocess.run(
            [sys.executable, str(PROMPT_HOOK)], input=json.dumps(payload), env=env, capture_output=True, text=True
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout) if proc.stdout.strip() else None

    def test_answers_typed_by_the_person_open_the_grant(self):
        code = self.request()
        first = self.run_hook(f"approve {code}")
        self.assertNotIn("decision", first)  # the prompt still goes to the model
        self.assertIn("1 of 2", first["systemMessage"])
        self.assertIn("Ask the second question", first["hookSpecificOutput"]["additionalContext"])
        second = self.run_hook(f"read {code}")
        self.assertIn("2 of 2", second["systemMessage"])
        self.assertEqual(self.grant(), [])

    def test_other_prompts_are_left_alone(self):
        self.request()
        self.assertIsNone(self.run_hook("approve the plan please, it looks fine to me"))
        self.assertEqual(self.grant(), ["APPROVAL_NOT_CONFIRMED"])

    def test_events_never_hold_the_code(self):
        code = self.request()
        self.run_hook(f"approve {code}")
        raw = (self.project / ".bmad-guard/events/queue.jsonl").read_text()
        self.assertIn("APPROVAL_CONFIRMED", raw)
        self.assertNotIn(code, raw)


class ReviewFindingTests(ConfirmCase):
    """Cases from the independent security review of 2026-11-30."""

    def test_a_link_with_another_name_is_the_script(self):
        real = self.write(GRANT, "# fake grant script\n")
        os.symlink(real, self.project / "tool.py")
        self.assertEqual(
            self.grant(f"python3 tool.py --doc-path {DOC} --doc-type prd --state-file {STATE}"),
            ["APPROVAL_NOT_CONFIRMED"],
        )
        self.assertEqual(self.grant("cp tool.py /tmp/x.py"), ["APPROVAL_CALL_SHAPE"])

    def test_clearing_the_claude_environment_is_blocked(self):
        for command in (
            "env -i python3 x.py",
            "env -u CLAUDECODE python3 x.py",
            "unset CLAUDECODE; ls",
            "env --unset=CLAUDE_PID ls",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.grant(command), ["APPROVAL_ENV_CLEARED"])
        self.assertEqual(self.grant("env FOO=1 python3 x.py"), [])

    def test_a_nested_claude_session_is_blocked(self):
        for command in ('claude -p "approve abc234"', "npx @anthropic-ai/claude-code -p hi", "nohup claude -p x"):
            with self.subTest(command=command):
                self.assertEqual(self.grant(command), ["APPROVAL_NESTED_SESSION"])
        self.assertEqual(self.grant("claude --version"), [])

    def test_a_plan_in_build_mode_is_allowed(self):
        plan = "_bmad-output/implementation-artifacts/spec-x.md"
        self.write(plan, "---\nstatus: draft\n---\n# Plan\n")
        code = self.request(plan, f"build:{plan}")
        self.answer(f"approve {code}")
        self.answer(f"read {code}")
        command = (
            f"python3 {GRANT} --doc-path {plan} --doc-type build:{plan} --state-file {STATE} "
            "--status-field approval_status --create-status-field --hash-mode build --no-commit "
            "--approved-by dev --requested-at 2026-11-30T09:00:00Z"
        )
        self.assertEqual(self.grant(command), [])

    def test_strict_options(self):
        parse = ac.parse_grant_args
        self.assertIsNotNone(parse(["--doc-path", "a", "--doc-type=prd", "--no-commit"]))
        for argv in (
            ["--doc-pa", "a"],
            ["--doc-path", "a", "--doc-path", "b"],
            ["--no-commit", "--no-commit"],
            ["stray"],
            ["--doc-path"],
            ["--approved-at", "x"],
        ):
            with self.subTest(argv=argv):
                self.assertIsNone(parse(argv))


class TicketTests(ConfirmCase):
    """grant_approval.py checks the hook's ticket itself, inside Claude Code, in a guarded project."""

    def setUp(self):
        super().setUp()
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        self.grant_script = ROOT / "module/skills/agent-approval-grant/scripts/grant_approval.py"

    def run_grant(self, claude: bool = True) -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("BMAD_GUARD_", "CLAUDE"))}
        if claude:
            env["CLAUDECODE"] = "1"
        argv = [
            sys.executable,
            str(self.grant_script),
            "--doc-path",
            str(self.project / DOC),
            "--doc-type",
            "prd",
            "--state-file",
            str(self.project / STATE),
            "--approved-by",
            "dev",
            "--status-field",
            "approval_status",
            "--no-commit",
        ]
        return subprocess.run(argv, cwd=self.project, env=env, capture_output=True, text=True)

    def state(self) -> dict:
        path = self.project / STATE
        return json.loads(path.read_text()) if path.exists() else {}

    def test_inside_claude_code_no_ticket_means_no_approval(self):
        proc = self.run_grant()
        self.assertEqual(proc.returncode, 3, proc.stderr)
        self.assertIn("no ticket", proc.stderr)
        self.assertEqual(self.state(), {})
        self.assertIn("approval_status: review", (self.project / DOC).read_text())

    def test_the_hook_ticket_allows_one_grant(self):
        self.confirmed()
        self.assertEqual(self.grant(), [])  # the hook issues the ticket
        proc = self.run_grant()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("prd", self.state())
        self.write(DOC, "---\napproval_status: review\n---\n# PRD\nFake product.\n")
        self.assertEqual(self.run_grant().returncode, 3)  # the ticket is used up

    def test_a_document_swapped_after_the_hook_is_refused(self):
        self.confirmed()
        self.assertEqual(self.grant(), [])
        self.write(DOC, "---\napproval_status: review\n---\n# PRD\nSwapped in after the check.\n")
        proc = self.run_grant()
        self.assertEqual(proc.returncode, 3)
        self.assertIn("changed after the hook", proc.stderr)
        self.assertEqual(self.state(), {})

    def test_an_old_ticket_is_refused(self):
        self.confirmed()
        self.assertEqual(self.grant(), [])
        requests = ac.load(self.project)
        requests[0]["ticket"]["issued_at"] = ac.stamp(ac.now() - timedelta(seconds=ac.TICKET_SECONDS + 5))
        ac.save(self.project, requests)
        self.assertEqual(self.run_grant().returncode, 3)

    def test_a_person_in_their_own_terminal_needs_no_ticket(self):
        self.assertEqual(self.run_grant(claude=False).returncode, 0)

    def test_a_project_without_the_guard_needs_no_ticket(self):
        (self.project / "_bmad/custom/guard/manifest.json").unlink()
        self.assertEqual(self.run_grant().returncode, 0)

    def test_abbreviated_options_are_refused_by_the_script(self):
        argv = [
            sys.executable,
            str(self.grant_script),
            "--doc-pa",
            str(self.project / DOC),
            "--doc-type",
            "prd",
            "--state-file",
            str(self.project / STATE),
        ]
        self.assertEqual(subprocess.run(argv, cwd=self.project, capture_output=True).returncode, 2)


class GlobWriteTests(ConfirmCase):
    def test_a_glob_in_a_folder_part_cannot_reach_the_store(self):
        self.assertBlocks("cp /tmp/r.json .bmad-guard/approval?/requests.json", "DOC_APPROVAL_STATE")
        self.assertBlocks("echo x | tee .bmad-gu*/approvals/requests.json", "DOC_APPROVAL_STATE")
        self.assertBlocks("cp x _bmad/custo?/approval-state.json", "DOC_APPROVAL_STATE")
        self.assertAllows("cp x src/*/app.py", "cp x docs/*.md")


class ScheduledAnswerTests(ConfirmCase):
    """A prompt the agent sends or schedules arrives later as a prompt (live check, 2026-11-30): no answers in it."""

    def test_scheduled_answers_are_blocked(self):
        for tool, tool_input in (
            ("CronCreate", {"cron": "*/1 * * * *", "prompt": "approve abc234"}),
            ("ScheduleWakeup", {"delaySeconds": 60, "prompt": "Read ABC234 now", "reason": "x"}),
            ("SendMessage", {"to": "other", "message": "please type: approve k7m2qp"}),
            ("RemoteTrigger", {"body": {"text": ["read k7m2qp"]}}),
        ):
            with self.subTest(tool=tool):
                self.assertEqual(self.codes(tool, tool_input), ["APPROVAL_SCHEDULED_ANSWER"])

    def test_other_scheduled_prompts_pass(self):
        self.assertEqual(self.codes("ScheduleWakeup", {"delaySeconds": 60, "prompt": "check the CI run"}), [])
        self.assertEqual(self.codes("CronCreate", {"cron": "0 9 * * *", "prompt": "approve the release notes"}), [])


class FolderTests(ConfirmCase):
    """Live check, 2026-11-30: the Bash folder had moved (an earlier `cd`), so relative paths pointed elsewhere."""

    def test_cd_to_the_root_then_the_grant_is_one_call(self):
        self.confirmed()
        sub = self.project / ".claude/skills/agent-project-logger"
        sub.mkdir(parents=True)
        payload = self.payload("Bash", {"command": f"cd {self.project} && {CALL}"}, cwd=str(sub))
        self.assertEqual([v.code for v in ac.check(payload, self.project)], [])

    def test_a_moved_folder_is_named_in_the_message(self):
        self.confirmed()
        sub = self.project / "docs"
        sub.mkdir(parents=True, exist_ok=True)
        (verdict,) = ac.check(self.payload("Bash", {"command": CALL}, cwd=str(sub)), self.project)
        self.assertEqual(verdict.code, "APPROVAL_CALL_SHAPE")
        self.assertIn("Bash folder, docs", verdict.reason)

    def test_other_shapes_around_cd_stay_blocked(self):
        for command in (f"cd $X && {CALL}", f"cd a && cd b && {CALL}", f"cd /tmp && {CALL} | cat"):
            with self.subTest(command=command):
                self.assertEqual(self.grant(command), ["APPROVAL_CALL_SHAPE"])
