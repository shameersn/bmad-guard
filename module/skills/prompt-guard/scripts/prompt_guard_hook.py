# /// script
# requires-python = ">=3.10"
# ///
"""Claude Code UserPromptSubmit hook: check every prompt locally before Claude sees it (ADR 0006).

Wired into the project's `.claude/settings.json` by the setup script (and the managed-settings template) as:
    python3 "${CLAUDE_PROJECT_DIR}/.claude/skills/prompt-guard/scripts/prompt_guard_hook.py"

Reads the hook JSON ({"prompt", "session_id", "cwd", ...}) from stdin and answers:
  block -> {"decision": "block", "reason": ...}: Claude never sees the prompt. The reason names the
           categories and rule ids, never the matched text.
  warn  -> the prompt goes through; a warning is shown and added to Claude's context.
  allow -> no output (record-only findings are still recorded as an event).

Decisions fail closed: a "block" blocks. An internal error in the guard itself (Phase 2, T5) depends on the project:
  HIPAA project (`phi = "block"`, or the setting cannot be read) -> the prompt is BLOCKED: it was not checked, and
                         unchecked PHI must not reach the model. A GUARD_ERROR block event records it.
  other projects      -> the prompt goes through with a warning, and a GUARD_ERROR warn event records that it was
                         not checked. A bug in this script must not stop all work in Claude Code.
The same rule is used by the content scan on file writes (tool-guard `content_scan.py`). A prompt hook that
gets input it cannot read (not JSON, no prompt text) has nothing to check and lets it through, as before.

The unguarded-project rule comes first (ADR 0008): a project with no `_bmad/`, or with `_bmad/` and no setup manifest
(`_bmad/custom/guard/manifest.json`), is allowed silently: no output, no event, no file written. Any doubt about which
project it is means guarded.

The warning, the block reason and the events carry rule ids and the error type only, never any part of the prompt.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import prompt_check as pc  # noqa: E402 - sibling module, found through the line above

CONFIRM_SCRIPT = HERE.parents[1] / "tool-guard" / "scripts" / "approval_confirm.py"

TAG = "[prompt-guard]"
AGENT = f"{pc.GUARD}/HOOK"


def hook_output(result: dict, warnings: list[str]) -> dict | None:
    """Turn a check result into the hook's JSON answer (None = say nothing, let it through)."""
    summary = pc.decision_summary(result)
    notes = f" Config warnings: {'; '.join(warnings)}." if warnings else ""
    if result["result"] == "block":
        return {
            "decision": "block",
            "reason": f"Prompt blocked by prompt-guard: {summary}. Remove that value (or use an obvious fake) "
            f"and send again. The prompt was not sent.{notes}",
        }
    if result["result"] == "warn":
        return {
            "systemMessage": f"{TAG} Warning: {summary}. The prompt was sent.{notes}",
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": f"{TAG} This prompt may contain {summary}. Do not copy such values into "
                "files, logs, commits or other tools.",
            },
        }
    if warnings:
        return {"systemMessage": f"{TAG}{notes}"}
    return None


def _confirmations():
    """The Warden confirmation module of the sibling tool-guard skill (approval_confirm.py), or None when it is not
    installed. Loaded only for a prompt that looks like a confirmation."""
    if not CONFIRM_SCRIPT.is_file():
        return None
    if "approval_confirm" in sys.modules:
        return sys.modules["approval_confirm"]
    tool_scripts = str(CONFIRM_SCRIPT.parent)
    if tool_scripts not in sys.path:
        sys.path.append(tool_scripts)  # its own siblings (hook_common, shell_parse); after this skill's folder
    spec = importlib.util.spec_from_file_location("approval_confirm", CONFIRM_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["approval_confirm"] = module
    spec.loader.exec_module(module)
    return module


def confirmation(prompt: str, root: Path, session: str) -> dict | None:
    """The hook answer for `approve <code>` / `read <code>` (Warden's two questions), or None for any other prompt.
    The prompt still goes to the model. A failure here never blocks a prompt: the grant is then refused later."""
    if not (len(prompt) <= 40 and prompt.strip().lower().startswith(("approve", "read"))):
        return None
    try:
        module = _confirmations()
        found = module.confirm(root, prompt, session) if module else None
    except Exception as err:
        text = f"[approval confirmation] Not recorded: the hook failed ({type(err).__name__}). Ask Warden again."
        pc.emit("warn", "APPROVAL_CONFIRM_ERROR", root, AGENT, error=type(err).__name__)
        return {"systemMessage": text}
    if not found:
        return None
    verdict, code, fields = found["event"]
    pc.emit(verdict, code, root, AGENT, session_id=session, **fields)
    return {
        "systemMessage": found["user"],
        "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": found["model"]},
    }


def run(payload: dict) -> dict | None:
    prompt = payload.get("prompt") or ""
    if not isinstance(prompt, str) or not prompt.strip():
        return None
    cwd = payload.get("cwd")
    root = pc.project_root(Path(cwd) if isinstance(cwd, str) and cwd else None)
    result, warnings = pc.check(prompt, root)
    session = str(payload.get("session_id", ""))
    pc.record(result, root, AGENT, session_id=session)
    answer = hook_output(result, warnings)
    if result["result"] == "block":
        return answer
    return merge(answer, confirmation(prompt, root, session))


def merge(answer: dict | None, extra: dict | None) -> dict | None:
    """One hook answer from the prompt check's (a warning, or nothing) and the confirmation's: both messages shown."""
    if not (answer and extra):
        return answer or extra
    joined = dict(answer)
    joined["systemMessage"] = "\n".join(m for m in (answer.get("systemMessage"), extra.get("systemMessage")) if m)
    contexts = [
        a.get("hookSpecificOutput", {}).get("additionalContext") for a in (answer, extra) if a.get("hookSpecificOutput")
    ]
    if any(contexts):
        joined["hookSpecificOutput"] = {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "\n".join(c for c in contexts if c),
        }
    return joined


def unguarded(payload: dict) -> bool:
    """True when the project does not use the guard (ADR 0008). Any error means guarded."""
    try:
        cwd = payload.get("cwd")
        root = pc.project_root(Path(cwd) if isinstance(cwd, str) and cwd else None)
        return pc.guard_state(root, cwd) != pc.GUARDED
    except Exception:
        return False


def main() -> int:
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    try:
        payload = json.loads(raw or "{}")
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    if unguarded(payload):
        return 0
    answer = run(payload)
    if answer:
        print(json.dumps(answer))
    return 0  # the decision travels in the JSON


def fail(err: Exception) -> None:
    """Internal error: block in a HIPAA project, else let the prompt through with a warning. Records GUARD_ERROR.
    Never raises."""
    name = type(err).__name__
    root = None
    try:
        root = pc.project_root()
        hipaa = pc.is_hipaa(root)
    except Exception:  # cannot tell: treat as HIPAA
        hipaa = True
    if hipaa:
        print(
            json.dumps(
                {
                    "decision": "block",
                    "reason": f"Prompt blocked by prompt-guard: the check failed ({name}) and this project is "
                    "marked HIPAA, so the prompt was not checked and was not sent. Tell the developer.",
                }
            )
        )
    else:
        print(json.dumps({"systemMessage": f"{TAG} Guard error ({name}); this prompt was NOT checked."}))
    try:
        pc.emit("block" if hipaa else "warn", "GUARD_ERROR", root or Path.cwd(), AGENT, error=name)
    except Exception:  # noqa: S110 - the answer above is already printed; nothing else to do
        pass


def entry() -> int:
    pc.utf8_output()
    try:
        return main()
    except Exception as err:  # a bug in the guard itself: the fail mode depends on the project (see top)
        fail(err)
        return 0


if __name__ == "__main__":
    sys.exit(entry())
