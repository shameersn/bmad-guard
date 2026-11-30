# /// script
# requires-python = ">=3.10"
# ///
"""Warden confirmations (GUARD-3 review follow-up, item 3): the hooks, not the skill text, check the two questions.

Before this, Warden's two confirmations were a rule in the skill text: a model that ran `grant_approval.py` itself was
not stopped. Now the person's own typed reply is the proof. The model cannot make a `UserPromptSubmit` event (a nested
`claude` run is blocked, see APPROVAL_NESTED_SESSION).

The flow, four parts:

1. Request (the command line side of this file, run by Warden):
       python3 <project>/.claude/skills/tool-guard/scripts/approval_confirm.py request --doc-path P --doc-type T
   It stores a request: a random code, the project-relative path, the doc type, the SHA-256 of the file as it is now,
   and the time. It prints the code. Warden shows the code to the person. A request alone allows nothing.
2. Confirm (`confirm`, called by the prompt-guard `UserPromptSubmit` hook): when the WHOLE prompt is
   `approve <code>` (first question) or `read <code>` (second question), the hook records that step with the
   prompt's `session_id`, and tells the person, in its own words, which document and which step was recorded.
   `read` counts only after `approve`. Any other prompt is left alone.
3. Check (`check`, a guard in the `PreToolUse` dispatcher): a Bash call that runs `grant_approval.py` is allowed only
   when it is one plain command with known options, the state file is the project's own, and a request for that
   `--doc-path` and `--doc-type` has both steps, from the session that makes the call, the file still has the hash of
   the request, the request is at most REQUEST_MINUTES old and the second step at most GRANT_MINUTES old. The hook
   then issues a one-time ticket on the request. Any other shape that could run, copy or rename the script is blocked.
4. Ticket (`use_ticket`, called by `grant_approval.py` itself): inside Claude Code (its Bash tool sets `CLAUDECODE`)
   in a guarded project, the script writes nothing unless it finds and uses up a fresh ticket for the same document,
   doc type and the SHA-256 of the exact bytes it is about to approve. So a command shape the hook did not see has no
   ticket, and a document swapped between the hook and the script does not match.

A person who runs `grant_approval.py` in their own terminal is not affected: no hook runs there and `CLAUDECODE` is not
set (tech-stack list, demo set-up, tests). `reopen_document.py` is not checked: it only makes the state stricter.

Reason codes (they block the Bash call):
  APPROVAL_NOT_CONFIRMED   no request with both answers for this document from this session, or it expired, or the
                           document changed after the request, or it was used already.
  APPROVAL_CALL_SHAPE      the command runs, copies, links or rewrites `grant_approval.py` in a shape the guard cannot
                           check (a pipe, `&&`, a glob or variable in a script path, `cp`, `sh -c`, an unknown or
                           repeated option, another state file). Run it as one plain command.
  APPROVAL_ENV_CLEARED     the command clears Claude Code's environment (`env -i`, `env -u CLAUDE...`, `unset
                           CLAUDE...`), which the script uses to know it runs inside Claude Code.
  APPROVAL_NESTED_SESSION  the command starts another Claude Code session (`claude`, `npx @anthropic-ai/claude-code`):
                           its prompts would look typed by a person. `claude --version` and `--help` are allowed.
  APPROVAL_SCHEDULED_ANSWER  a tool that sends or schedules a prompt (CronCreate, ScheduleWakeup, RemoteTrigger,
                           SendMessage) carries text that looks like an answer (`approve <code>`, `read <code>`): it
                           could arrive later as if the person typed it.

The store is `.bmad-guard/approvals/requests.json` (git-ignored, local). The agent's own writes to it are blocked
(`DOC_APPROVAL_STATE`, document_guard.py and bash_write_guard.py). Known limits are in references/guard-rules.md
("Warden confirmations"): a script file or `python -c` that writes the store or `approval-state.json` is not seen.

Events carry the rule id, the step, the session id and the document's path and hash. Never the code, never the prompt.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import hook_common as hc  # noqa: E402 - sibling modules, found through the line above
import shell_parse as sp  # noqa: E402

try:
    import fcntl
except ImportError:  # Windows: no lock, the same as the event queue (ADR 0009)
    fcntl = None

GUARD = "warden-confirm"
STORE_DIR_REL = ".bmad-guard/approvals"
STORE_REL = f"{STORE_DIR_REL}/requests.json"
LOCK_REL = f"{STORE_DIR_REL}/.lock"
STATE_REL = "_bmad/custom/approval-state.json"
SCRIPT_NAME = "grant_approval.py"
SCRIPT_MARK = "grant_approval"
REQUEST_MINUTES = 60  # time to read the document between the request and the second answer
GRANT_MINUTES = 10  # time between the second answer and the grant call
TICKET_SECONDS = 120  # time between the hook's check and the script's own check
KEEP_HOURS = 24  # old requests are dropped from the store
CODE_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # no 0/o, 1/l/i
CODE_LEN = 6
STEPS = ("approve", "read")
PROMPT_RE = re.compile(r"\s*(approve|read)\s+([a-z0-9]{6})\s*\.?\s*", re.IGNORECASE)
PYTHON_RE = re.compile(r"python(3(\.\d+)?)?(\.exe)?")
INTERPRETERS = {"uv", "uvx", "pipx", "node", "perl", "ruby", "source", ".", "exec", "eval", "xargs"}
READ_ONLY = {
    "cat",
    "head",
    "tail",
    "less",
    "more",
    "grep",
    "egrep",
    "rg",
    "wc",
    "ls",
    "file",
    "stat",
    "diff",
    "find",
    "tree",
}
FIND_WRITES = {"-delete", "-fprint", "-fprint0", "-fprintf", "-fls", "-ok", "-okdir"}
DOC_TYPE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/\-]{0,200}")
# The options of grant_approval.py (its parser sets allow_abbrev=False). Value options, then flags.
VALUE_OPTIONS = ("--doc-path", "--doc-type", "--state-file", "--status-field", "--approved-value", "--approved-by",
                 "--requested-at", "--hash-mode")  # fmt: skip
FLAG_OPTIONS = ("--create-status-field", "--no-commit")
CLAUDE_ENV = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PID")
ENV_CLEAR_RE = re.compile(
    r"\benv\b[^;&|\n]*\s(-[a-zA-Z]*i\b|--ignore-environment\b|-u\s*CLAUDE|--unset[= ]CLAUDE)"
    r"|\bunset\b[^;&|\n]*\bCLAUDE"
)
NESTED_NAMES = {"claude", "claude-code"}
NESTED_MARK = "@anthropic-ai/claude-code"
AGENT = f"{hc.GUARD}/PreToolUse"
USAGE = "usage: approval_confirm.py request --doc-path <file> --doc-type <state-file key>"


class ConfirmError(ValueError):
    """A request cannot be made. The message says why."""


def now() -> datetime:
    return datetime.now(timezone.utc)


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_time(text: object) -> datetime | None:
    try:
        return datetime.strptime(str(text), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    return sha256_of(path.read_bytes())


def real_root(root: Path) -> Path:
    return Path(os.path.realpath(str(root)))


def rel_path(root: Path, text: str, cwd: str | Path) -> str | None:
    """The project-relative POSIX path of a document named on a command line, or None when it is outside the
    project. Symlinks are followed, so two spellings of one file give one key."""
    target = os.path.realpath(os.path.join(str(cwd), text))
    base = os.path.realpath(str(root))
    try:
        rel = os.path.relpath(target, base)
    except ValueError:  # another drive on Windows
        return None
    if rel == os.curdir or rel.startswith(os.pardir + os.sep) or rel == os.pardir or os.path.isabs(rel):
        return None
    return Path(rel).as_posix()


# --- the store ------------------------------------------------------------------------------------------------


def store_path(root: Path) -> Path:
    return real_root(root) / STORE_REL


@contextlib.contextmanager
def locked(root: Path) -> Iterator[None]:
    """Hold the store's lock for one load-change-save (the hooks, the request command and the script can overlap)."""
    path = real_root(root) / LOCK_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def load(root: Path) -> list[dict]:
    """The requests in the store. A missing or broken store is an empty one: nothing is confirmed then."""
    try:
        data = json.loads(store_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    items = data.get("requests") if isinstance(data, dict) else None
    return [r for r in items if isinstance(r, dict)] if isinstance(items, list) else []


def save(root: Path, requests: list[dict]) -> None:
    """Write the store atomically, dropping requests older than KEEP_HOURS."""
    cutoff = now() - timedelta(hours=KEEP_HOURS)
    kept = [r for r in requests if (parse_time(r.get("created_at")) or cutoff) > cutoff]
    path = store_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps({"requests": kept}, indent=2) + "\n").encode("utf-8")
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".requests.", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.replace(name, path)
    except BaseException:
        try:
            os.unlink(name)
        except OSError:
            pass
        raise


def new_code(taken: set[str]) -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LEN))
        if code not in taken:
            return code


def new_request(root: Path, doc_path: str, doc_type: str, cwd: str | Path | None = None) -> dict:
    """Store a request for one document and return it. An open request for the same document and type is replaced,
    so only the newest code counts."""
    if not DOC_TYPE_RE.fullmatch(doc_type or ""):
        raise ConfirmError("--doc-type needs the state-file key of the document, for example prd or frd-F-001.")
    rel = rel_path(root, doc_path, cwd or Path.cwd())
    if rel is None:
        raise ConfirmError("--doc-path must be a file inside this project.")
    full = real_root(root) / rel
    if not full.is_file():
        raise ConfirmError(f"no such file: {rel}")
    with locked(root):
        requests = [r for r in load(root) if not (r.get("doc_path") == rel and r.get("doc_type") == doc_type)]
        request = {
            "code": new_code({str(r.get("code")) for r in requests}),
            "doc_path": rel,
            "doc_type": doc_type,
            "sha256": file_sha256(full),
            "created_at": stamp(now()),
            "steps": {},
            "used_at": "",
        }
        save(root, [*requests, request])
    return request


def _open(request: dict, at: datetime) -> bool:
    created = parse_time(request.get("created_at"))
    return (
        created is not None
        and not request.get("used_at")
        and created <= at + timedelta(seconds=5)
        and at - created <= timedelta(minutes=REQUEST_MINUTES)
    )


# --- part 2: the prompt hook ----------------------------------------------------------------------------------


def confirm(root: Path, prompt: str, session: str) -> dict | None:
    """Record `approve <code>` or `read <code>`. None when the prompt is not a confirmation (the normal case).
    Else {"user": text for the person, "model": text for the model, "event": (verdict, code, fields)}. The texts name
    the document and the step, never the code."""
    match = PROMPT_RE.fullmatch(prompt or "")
    if not match:
        return None
    step, code = match.group(1).lower(), match.group(2).lower()
    tag = "[approval confirmation]"
    if not (isinstance(session, str) and session):
        text = f"{tag} Not recorded: the hook input has no session id. Ask the developer to check the hook setup."
        return {"user": text, "model": text, "event": ("warn", "APPROVAL_CONFIRM_NO_SESSION", {})}
    with locked(root):
        at = now()
        requests = load(root)
        found = [r for r in requests if str(r.get("code", "")).lower() == code and _open(r, at)]
        if not found:
            text = (
                f"{tag} Not recorded: no open approval request has that code (it may be older than {REQUEST_MINUTES} "
                "minutes, used already, or replaced by a newer one). Ask agent-approval-grant (Warden) to ask again."
            )
            return {"user": text, "model": text, "event": ("warn", "APPROVAL_CONFIRM_UNKNOWN", {"detail": step})}
        request = found[0]
        steps = request.get("steps") if isinstance(request.get("steps"), dict) else {}
        doc = f"{request.get('doc_path')} ({request.get('doc_type')})"
        first = steps.get("approve")
        if step == "read" and not (isinstance(first, dict) and first.get("session") == session):
            text = f"{tag} Not recorded: answer the first question (approve) for {doc} before the second one (read)."
            return {"user": text, "model": text, "event": ("warn", "APPROVAL_CONFIRM_ORDER", {"detail": step})}
        steps[step] = {"session": session, "at": stamp(at)}
        if step == "approve":
            steps.pop("read", None)  # a new first answer starts the pair again
        request["steps"] = steps
        save(root, requests)
    number = STEPS.index(step) + 1
    user = f"{tag} Recorded your answer {number} of 2 ({step}) for {doc}."
    if step == "read":
        user += f" agent-approval-grant (Warden) may now approve it in this session, within {GRANT_MINUTES} min."
    model = f"{tag} The person typed confirmation {number} of 2 ({step}) for {doc}. " + (
        "Ask the second question now." if step == "approve" else "You may run the grant command now."
    )
    fields = {"detail": step, "target_path": request.get("doc_path", ""), "target_sha256": request.get("sha256", "")}
    return {"user": user, "model": model, "event": ("info", "APPROVAL_CONFIRMED", fields)}


# --- part 3: the PreToolUse guard -----------------------------------------------------------------------------


def verdict_of(code: str, reason: str, path: str = "") -> hc.Verdict:
    return hc.Verdict(code, reason, GUARD, path=path)


def interpreter(name: str) -> bool:
    """True for a program that can run a script's text: Python, a shell, uv, or an unknown program name."""
    return not name or bool(PYTHON_RE.fullmatch(name)) or name in sp.SHELLS or name in INTERPRETERS


def _is_script(text: str, cwd: str) -> bool:
    """True when a word names the grant script: by its text, or a link (any name) that resolves to it."""
    if SCRIPT_MARK in text.lower():
        return True
    try:
        return os.path.basename(os.path.realpath(os.path.join(cwd, text))).lower() == SCRIPT_NAME
    except (OSError, ValueError):
        return False


def _touches(word: sp.Word, cwd: str) -> bool:
    return _is_script(word.text, cwd) or any(SCRIPT_MARK in s.lower() for s in word.subs)


def _python_target(inv: sp.Invocation) -> sp.Word | None:
    """The script word of `python3 [flags] <script> ...`: the first word that is not a flag. None for `-c`, `-m`, `-`,
    or no script."""
    for word in inv.args:
        if word.text in ("-c", "-m", "-"):
            return None
        if not word.text.startswith("-"):
            return word
    return None


def _help(inv: sp.Invocation, cwd: str) -> bool:
    """`python3 <...>/grant_approval.py --help`: prints the usage, changes nothing."""
    return (
        bool(PYTHON_RE.fullmatch(inv.name))
        and len(inv.args) == 2
        and not inv.args[0].dynamic
        and not inv.args[0].glob
        and _is_script(inv.args[0].text, cwd)
        and inv.args[1].text in ("--help", "-h")
        and not inv.redirects
        and not inv.stdin_texts
    )


def nested_session(inv: sp.Invocation) -> bool:
    """`claude ...` or `npx @anthropic-ai/claude-code ...`, except `--version` and `--help`."""
    texts = [w.text for w in inv.args]
    if inv.name in NESTED_NAMES:
        return texts not in (["--version"], ["-v"], ["--help"], ["-h"])
    return any(NESTED_MARK in t for t in texts)


def _reads(inv: sp.Invocation) -> bool:
    """A program that only reads: on the list, no redirect, no arguments from stdin; `find` without a write action
    (its -exec commands are separate invocations and are checked on their own)."""
    if inv.name not in READ_ONLY or inv.redirects or inv.dynamic_tail:
        return False
    return inv.name != "find" or not any(w.text in FIND_WRITES for w in inv.args)


def _plain_cd(inv: sp.Invocation) -> bool:
    """`cd <one fixed folder>`, nothing else."""
    return (
        inv.name == "cd"
        and len(inv.args) == 1
        and not inv.args[0].dynamic
        and not inv.args[0].glob
        and not inv.args[0].text.startswith("-")
        and not inv.redirects
    )


def call_folder(command: str, cwd: str) -> str:
    """The folder a grant call runs in: the Bash folder, or the folder of a leading `cd <folder> &&`."""
    try:
        invocations = list(sp.walk(command))
    except sp.ParseError:
        return cwd
    if len(invocations) == 2 and _plain_cd(invocations[0]):
        return os.path.realpath(os.path.join(cwd, invocations[0].args[0].text))
    return cwd


def classify(command: str, cwd: str) -> tuple[str, list[str] | None]:
    """What a Bash command does with the grant script:
    ("none", None) nothing; ("read", None) only reads it (or prints its help); ("call", argv) exactly one plain
    `python3 <...>/grant_approval.py args` with static arguments; ("shape", None) anything else that could run, copy
    or change it, including a Python call whose script path is a glob or a variable; ("env", None) clears Claude
    Code's environment; ("nested", None) starts another Claude Code session."""
    if ENV_CLEAR_RE.search(command):
        return "env", None
    try:
        invocations = list(sp.walk(command))
    except sp.ParseError:
        return ("shape", None) if SCRIPT_MARK in command.lower() else ("none", None)
    if any(nested_session(inv) for inv in invocations):
        return "nested", None
    for inv in invocations:
        if PYTHON_RE.fullmatch(inv.name):
            target = _python_target(inv)
            if target is not None and (target.dynamic or target.glob):
                return "shape", None  # cannot tell which script runs
    touching = [
        inv
        for inv in invocations
        if SCRIPT_MARK in inv.name.lower()
        or any(_touches(w, cwd) for w in inv.args)
        or any(_touches(w, cwd) for _, w in inv.redirects)
        or any(SCRIPT_MARK in t.lower() for t in inv.stdin_texts)
    ]
    if not touching:
        return ("shape", None) if SCRIPT_MARK in command.lower() else ("none", None)
    if all(_help(inv, cwd) for inv in touching):
        return "read", None
    if all(_reads(inv) for inv in invocations):
        return "read", None  # every program in the command only reads
    if len(invocations) == 2 and _plain_cd(invocations[0]):
        cwd = os.path.realpath(os.path.join(cwd, invocations[0].args[0].text))  # `cd <folder> && python3 ...`
        invocations = invocations[1:]
    if len(invocations) != 1:
        return "shape", None
    inv = invocations[0]
    if not PYTHON_RE.fullmatch(inv.name) or not inv.args or inv.redirects or inv.stdin_texts or inv.dynamic_tail:
        return "shape", None
    script = inv.args[0]
    if script.dynamic or script.glob or inv.env or not _is_script(script.text, cwd):
        return "shape", None
    rest = inv.args[1:]
    if any(w.dynamic or w.glob for w in rest) or any(_touches(w, cwd) for w in rest):
        return "shape", None
    return "call", [w.text for w in rest]


def grant_call(command: str, cwd: str = ".") -> tuple[str, list[str] | None]:
    """Kept for the tests and red-team helpers: `classify` with the cwd."""
    return classify(command, cwd)


def parse_grant_args(argv: list[str]) -> dict[str, str | bool] | None:
    """The options of a grant call, read the strict way: only the known names, written in full, each at most once.
    None for anything else (an abbreviation, an unknown option, a repeat, a stray word)."""
    found: dict[str, str | bool] = {}
    i = 0
    while i < len(argv):
        name, eq, value = argv[i].partition("=")
        if name in FLAG_OPTIONS and not eq:
            if name in found:
                return None
            found[name] = True
            i += 1
            continue
        if name not in VALUE_OPTIONS or name in found:
            return None
        if not eq:
            i += 1
            if i >= len(argv):
                return None
            value = argv[i]
        found[name] = value
        i += 1
    return found


NOT_CONFIRMED = (
    "agent-approval-grant (Warden) approves only after the person answers both questions by typing "
    "`approve <code>` and then `read <code>` in this session. "
)
SHAPE = (
    f"Run the grant as one plain command (`python3 <path>/{SCRIPT_NAME} --doc-path ... --doc-type ... "
    f"--state-file {STATE_REL} ...`), after the person answered the two questions of agent-approval-grant (Warden). "
)


def _shape(why: str) -> list[hc.Verdict]:
    return [verdict_of("APPROVAL_CALL_SHAPE", SHAPE + why)]


def check(payload: dict, root: Path) -> list[hc.Verdict]:
    command = payload["tool_input"].get("command")
    if not isinstance(command, str):
        return []
    cwd = payload.get("cwd")
    start = cwd if isinstance(cwd, str) and cwd and Path(cwd).is_absolute() else str(root)
    kind, argv = classify(command, start)
    if kind in ("none", "read"):
        return []
    if kind == "env":
        return [
            verdict_of(
                "APPROVAL_ENV_CLEARED",
                "This command clears Claude Code's environment (env -i, env -u or unset of CLAUDE variables). "
                "The guards use it; run the command without that part.",
            )
        ]
    if kind == "nested":
        return [
            verdict_of(
                "APPROVAL_NESTED_SESSION",
                "Starting another Claude Code session from Bash is blocked in a guarded project: its prompts would "
                "look typed by the developer. Ask the developer to run it in their own terminal.",
            )
        ]
    if kind == "shape":
        return _shape(f"This command runs, copies, links or changes {SCRIPT_NAME} in a shape the guard cannot check.")
    assert argv is not None
    start = call_folder(command, start)
    where = rel_path(root, start, start) or "the project root"
    if os.path.realpath(start) == os.path.realpath(str(root)):
        where = "the project root"
    folder = (
        f" (relative paths are read from the Bash folder, {where}; start with `cd <project root> &&` or use full paths)"
    )
    opts = parse_grant_args(argv)
    if opts is None:
        return _shape("The command has an unknown, shortened or repeated option.")
    doc_path, doc_type, state = opts.get("--doc-path"), opts.get("--doc-type"), opts.get("--state-file")
    rel = rel_path(root, doc_path, start) if isinstance(doc_path, str) and doc_path else None
    if rel is None or not isinstance(doc_type, str) or not DOC_TYPE_RE.fullmatch(doc_type):
        return _shape("It needs one --doc-path inside the project and one --doc-type" + folder + ".")
    if not isinstance(state, str) or rel_path(root, state, start) != STATE_REL:
        return _shape(f"--state-file must be the project's {STATE_REL}{folder}.")
    mode = opts.get("--hash-mode", "full")
    if mode not in ("full", "build"):
        return _shape("--hash-mode is full or build.")
    if mode == "build" and doc_type != f"build:{rel}":
        return _shape("--hash-mode build is only for a bmad-build plan, with --doc-type build:<its path>.")
    session = payload.get("session_id")
    with locked(root):
        at = now()
        requests = load(root)
        chosen, why = _confirmed(root, requests, rel, doc_type, session, at)
        if chosen is None:
            return [verdict_of("APPROVAL_NOT_CONFIRMED", NOT_CONFIRMED + why, rel)]
        chosen["used_at"] = stamp(at)
        chosen["ticket"] = {"issued_at": stamp(at), "session": session, "used_at": ""}
        save(root, requests)
    hc.emit(
        "tool",
        "allow",
        "APPROVAL_CONFIRMATION_USED",
        root,
        AGENT,
        rule=GUARD,
        tool="Bash",
        session_id=session if isinstance(session, str) else "",
        target_path=rel,
        target_sha256=str(chosen.get("sha256", "")),
    )
    return []


def _confirmed(
    root: Path, requests: list[dict], rel: str, doc_type: str, session: object, at: datetime
) -> tuple[dict | None, str]:
    """The open request for this document with both answers from `session`, or (None, the reason)."""
    why = "There is no open approval request for this document and doc type (ask the questions first)."
    for request in requests:
        if request.get("doc_path") != rel or request.get("doc_type") != doc_type or not _open(request, at):
            continue
        steps = request.get("steps") if isinstance(request.get("steps"), dict) else {}
        first, second = steps.get("approve"), steps.get("read")
        if not (isinstance(first, dict) and isinstance(second, dict)):
            why = "The person has not typed both answers for this request yet."
            continue
        if not (isinstance(session, str) and session and first.get("session") == session == second.get("session")):
            why = "The answers were typed in another session. Ask the questions again in this session."
            continue
        second_at = parse_time(second.get("at"))
        if second_at is None or at - second_at > timedelta(minutes=GRANT_MINUTES):
            why = f"The second answer is older than {GRANT_MINUTES} minutes. Ask the questions again."
            continue
        try:
            current = file_sha256(real_root(root) / rel)
        except OSError:
            why = "The document cannot be read."
            continue
        if current != request.get("sha256"):
            why = "The document changed after the person was asked. Ask the questions again for the new text."
            continue
        return request, ""
    return None, why


SCHEDULE_TOOLS = ("CronCreate", "ScheduleWakeup", "RemoteTrigger", "SendMessage")
ANSWER_RE = re.compile(r"\b(approve|read)\s+[a-z0-9]{6}\b", re.IGNORECASE)


def _texts(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from _texts(item)


def check_scheduled(payload: dict, root: Path) -> list[hc.Verdict]:
    """A prompt the agent sends or schedules must not carry an answer to Warden's questions."""
    if any(ANSWER_RE.search(text) for text in _texts(payload["tool_input"])):
        return [
            verdict_of(
                "APPROVAL_SCHEDULED_ANSWER",
                "This tool would send or schedule a prompt that looks like an answer to agent-approval-grant "
                "(Warden) (`approve <code>` or `read <code>`). Only the developer types those answers.",
            )
        ]
    return []


GUARDS = [hc.Guard(GUARD, ("Bash",), check), hc.Guard(f"{GUARD}-schedule", SCHEDULE_TOOLS, check_scheduled)]


# --- part 4: the ticket, checked by grant_approval.py itself --------------------------------------------------


def in_claude_code() -> bool:
    """True when this process runs under Claude Code (its Bash tool sets these variables)."""
    return any(os.environ.get(name) for name in CLAUDE_ENV)


def use_ticket(root: Path, doc_path: Path, doc_type: str, data: bytes) -> str | None:
    """Use up the hook's ticket for this grant. None when there is one: issued at most TICKET_SECONDS ago for this
    document and doc type, for these exact bytes, not used yet. Else the reason to refuse."""
    rel = rel_path(root, str(doc_path), Path.cwd())
    if rel is None:
        return "the document is not inside the project"
    digest = sha256_of(data)
    with locked(root):
        at = now()
        requests = load(root)
        for request in requests:
            ticket = request.get("ticket")
            if request.get("doc_path") != rel or request.get("doc_type") != doc_type or not isinstance(ticket, dict):
                continue
            issued = parse_time(ticket.get("issued_at"))
            if ticket.get("used_at") or issued is None or not (0 <= (at - issued).total_seconds() <= TICKET_SECONDS):
                continue
            if request.get("sha256") != digest:
                return "the document changed after the hook checked it"
            ticket["used_at"] = stamp(at)
            save(root, requests)
            return None
    return "no ticket from the tool-guard hook for this approval (the person's two answers were not checked)"


# --- part 1: the command line side ----------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print(
            f"{USAGE}\nStores an approval request for agent-approval-grant (Warden) and prints its code. The person "
            "confirms by typing `approve <code>`, then `read <code>`; the hooks record and check the answers."
        )
        return 0 if args else 2
    if args[0] != "request":
        print(f"approval_confirm: unknown command. {USAGE}", file=sys.stderr)
        return 2
    rest = args[1:]
    found: dict[str, str] = {}
    i = 0
    while i < len(rest):
        name, eq, value = rest[i].partition("=")
        if name not in ("--doc-path", "--doc-type") or name in found:
            found = {}
            break
        if not eq:
            i += 1
            value = rest[i] if i < len(rest) else ""
        found[name] = value
        i += 1
    doc_path, doc_type = found.get("--doc-path"), found.get("--doc-type")
    if not doc_path or not doc_type:
        print(f"approval_confirm: {USAGE}", file=sys.stderr)
        return 2
    root = hc.project_root()
    try:
        request = new_request(root, doc_path, doc_type)
    except ConfirmError as err:
        print(f"approval_confirm: {err}", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"approval_confirm: the request could not be stored ({type(err).__name__}).", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "code": request["code"],
                "doc_path": request["doc_path"],
                "doc_type": request["doc_type"],
                "first_answer": f"approve {request['code']}",
                "second_answer": f"read {request['code']}",
                "valid_minutes": REQUEST_MINUTES,
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
