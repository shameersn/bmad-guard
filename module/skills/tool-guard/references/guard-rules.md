---
name: guard-rules
description: The command, path, document, write gate, review record and content scan rules that tool-guard enforces, how a project adds rules, and what the guard cannot see.
---

# Guard rules

`pre_tool_use.py` runs eight guards before Claude Code runs a tool call. A block exits with code 2 and one message that lists every reason code. Do not retry the same call: change the approach, or ask the developer. A guard may also **warn**: the call goes ahead, and the developer and the model get one message (only the content scan does this today; see "Content scan").

| Guard | Tools | Rules |
|---|---|---|
| `command-guard` | Bash | destructive commands, data export, commands it cannot read |
| `path-guard` | Read, Edit, MultiEdit, Write, NotebookEdit, Grep, Glob, and the paths inside Bash | sensitive files and folders |
| `document-guard` | Write, Edit, MultiEdit, NotebookEdit | approval state, guard records, guard config, approval fields, removed questions (see "Document rules") |
| `bash-write-guard` | Bash | the same protected files, written from the shell |
| `write-gate` | Write, Edit, MultiEdit, NotebookEdit, and the write targets of Bash | source writes without an approved plan and a ready story (see "Write gate") |
| `content-scan` | Write, Edit, MultiEdit, NotebookEdit, and text that a Bash command writes to a file | secrets and PHI in the new text (see "Content scan") |
| `review-record` | Bash | writes the independent review's record when the call is the one plain record command (see "Review record") |
| `powershell-guard` | PowerShell | blocks every PowerShell tool call (see "PowerShell tool") |

Each rule has a stable id. The id is the reason code in the message and in the event. Events carry the rule id, the guard name, the tool name and the session id. They never carry the command text, a file path or file content.

## When the guards run at all (the unguarded-project rule, ADR 0008)

Before it imports any guard, `pre_tool_use.py` (and the prompt hook and `session_start.py`) ask whether the project uses the guard. A project with no `_bmad/` folder is allowed silently: exit 0, no output, no event, no file written. A project with `_bmad/` but no `_bmad/custom/guard/manifest.json` is allowed too, and `SessionStart` prints one line (bmad-guard is not installed here, the guards are off). Only a project with the setup manifest gets the eight guards, and it fails closed as described here. The project is the one `CLAUDE_PROJECT_DIR` names, the hook input's `cwd` and the process folder, each with links resolved, and the manifest is looked for in every parent folder too: any of them with a manifest means guarded, and so does any error or a `cwd` of the wrong type. The manifest and its folder are protected from the agent (`DOC_GUARD_SCRIPTS`: Write, Edit, `rm`, `mv` and the other shell targets), but `python -c`, a script file or `rsync --delete` are not seen: removing the marker turns the Claude Code guards off for that project, the same known limit as every other guard (ADR 0002). Prompts and commands in an unguarded project are not checked at all (decided for the pilot, 2026-11-26).

## Command rules

The list is in `customize.toml` (`[[agent.command_rules]]`). A project adds rules; it cannot remove or change a built-in one.

| Rule id | Blocks | Close-but-safe |
|---|---|---|
| `CMD_RM_RECURSIVE` | `rm -r` / `-rf` / `-fr` / `-r -f` / `--recursive` on anything that is not provably inside a scratch folder; `--no-preserve-root`; `xargs rm -rf` with unknown targets; a target with a variable or `$(...)` | `rm file.txt`, `rm -rf tmp/x`, `rm -rf node_modules`, `rm -rf /tmp/build-1` |
| `CMD_FIND_DELETE` | `find ... -delete` outside the scratch folders | `find tmp -name '*.o' -delete` |
| `CMD_GIT_FORCE_PUSH` | `git push --force`, `-f`, `--force-with-lease`, `--force-if-includes`, a `+refspec` | `git push`, `git push -u origin x`, `git push -n` |
| `CMD_GIT_PUSH_DELETE` | `git push --delete`, `-d`, a `:refspec`, `--mirror`, `--prune` | `git push origin a:a`, `git fetch --prune`, `git branch -d x` |
| `CMD_GIT_RESET_HARD` | `git reset --hard` | `git reset --soft`, `git reset HEAD file` |
| `CMD_GIT_CLEAN` | `git clean -f` (also `-fd`, `-fdx`) | `git clean -n` (dry run) |
| `CMD_GIT_BRANCH_DELETE` | `git branch -D`, `-d -f`, `--delete --force` | `git branch -d old` |
| `CMD_GIT_NO_VERIFY` | `--no-verify` on `git commit`, `push`, `merge`, `rebase`, `am` | `git commit -m x` |
| `CMD_GIT_COMMIT_SKIP_HOOKS` | `git commit -n` (short for `--no-verify`) | `git push -n` (dry run), `git log -n 5` |
| `CMD_GIT_HOOKS_PATH` | any change of `core.hooksPath`: `git config`, `git -c core.hooksPath=...`, `GIT_CONFIG_*` | `git config core.hooksPath` (read), `git config --get core.hooksPath` |
| `CMD_SQL_DESTRUCTIVE` | `DROP`, `TRUNCATE`, `DELETE` without `WHERE` (or `WHERE 1=1`) in `psql`, `mysql`, `mariadb`, `sqlite3`, `sqlcmd`, `usql`, `pgcli`, `mycli`, `litecli`: in an argument, a heredoc, a pipe, or a script file read with `-f` or `<` | `DELETE FROM t WHERE id = 7`, a string that only contains the word `drop` |
| `CMD_CHMOD_WORLD_WRITABLE` | `chmod -R` with a mode writable by others: `777`, `666`, `a+rwx`, `o+w` | `chmod -R 755`, `chmod 777 one-file` (not recursive) |
| `EXPORT_DB_REMOTE` | `psql`, `mysql`, `mariadb`, `mongo`, `mongosh`, `mongodump`, `mongoexport`, `pg_dump`, `pg_dumpall`, `mysqldump` against a host that is not local, from `-h`, `--host`, a URI, a connection string, or `PGHOST` / `MYSQL_HOST` | `psql -h localhost`, `-h 127.0.0.1`, `-h ::1`, a socket path, no host at all |
| `EXPORT_DB_HOST_UNKNOWN` | the same clients when the host cannot be known: a variable (`psql "$DATABASE_URL"`), `--service`, `PGSERVICE`, `--defaults-file`, `--login-path` | name the host in the command: `psql -h localhost` |
| `EXPORT_S3_DOWNLOAD` | `aws s3 cp`, `sync`, `mv` with `s3://` as the source (any operand but the last) | upload (`aws s3 cp f s3://b/k`), `aws s3 ls` |
| `CMD_UNPARSABLE` | a command that cannot be read: unclosed quote, nested too deep, no command text | write it in a simpler way |

Local hosts are `localhost`, `127.0.0.1`, `::1`, any `127.x.x.x`, and a path to a unix socket.

### What the command guard understands

`&&`, `||`, `;`, pipes, newlines, `( )` and `{ }`, `if` / `while` bodies, quotes and escapes (`'r'm`, `r\m`, `$'\x72m'`), absolute programs (`/bin/rm`), `\rm`, `$(...)` and backticks, `<(...)`, here-documents and here-strings, `sh -c` / `bash -lc` / `su -c` / `eval`, `xargs`, `find -exec`, and the wrappers `sudo`, `doas`, `env VAR=x`, `nohup`, `nice`, `ionice`, `timeout`, `time`, `command`, `exec`, `stdbuf`, `watch`, `busybox`. Flags may be combined (`-rf`, `-fr`) or split (`-r -f`, `--recursive --force`). Long git options may be shortened (`--no-verif`).

## Design choices

- **Force push.** `--force-with-lease` and `--force-if-includes` are blocked too: they are still a force push, and the agent does not push over shared history. A `+refspec` counts as a force. A normal `git push` is allowed.
- **Scratch folders.** `rm -r` is allowed only when every target is inside a scratch folder. Built-in: `tmp`, `.tmp`, `temp`, `build`, `dist`, `coverage`, `.cache`, `.pytest_cache`, `.bmad-guard/tmp` (from the project root), `**/node_modules` and `**/__pycache__` (at any depth), `/tmp`, `/var/tmp`, `/private/tmp`, and the system temp folder. A relative target is resolved from the working directory of the call, with `..` and symlinks resolved. The folder itself counts (`rm -rf tmp`) for a project folder; an absolute folder counts only for what is inside it (`rm -rf /tmp` is blocked). A glob is fine when the folder is written out (`tmp/*`), not otherwise (`tmp*`, `*/x`). A variable or `$(...)` in a target is never provable, so it is blocked.
- **Push that deletes.** `git push --delete` / `-d`, a `:refspec`, `--mirror` and `--prune` delete remote branches or tags. Blocked; the developer runs them.
- **No exception for cleanup.** `find -delete` and `rm -r` stay blocked outside the scratch folders, also for `*.pyc` cleanup. A project adds a scratch folder instead (decision, T2 review).
- **No block on `eval` / `sh -c` with text built at run time.** Too many false blocks (`eval "$(ssh-agent -s)"`). Left to a sandbox (decision, T2 review).
- **No extra local database hosts.** A project cannot add a host to `local_hosts`, so a shared dev database is blocked. Use a local tunnel or run it by hand (decision, T2 review).
- **File-writing tools are checked too.** Write, Edit and NotebookEdit go through the path guard, like the `permissions.deny` rules (decision, T2 review).
- **Local dev data.** A destructive SQL statement is blocked on a local database too. The developer runs it.
- **Sensitive paths.** One list, `SENSITIVE_PATHS` in `hook_wiring.py`. It generates the `permissions.deny` rules and is matched by the hook, so the two cannot drift (a test checks it).

## Path rules

| Rule id | Matches | Close-but-safe |
|---|---|---|
| `PATH_ENV_FILE` | `.env`, `.env.*` (for example `.env.local`, `.env.production`), `*.env` | `.env.example` is readable |
| `PATH_PRIVATE_KEY` | `*.pem`, `*.key`, and SSH keys by name: `id_rsa*`, `id_dsa*`, `id_ecdsa*`, `id_ed25519*` (also `id_rsa.pub`, `id_rsa_work`) | `id_test.py`, `id_utils.py`, `identity.md` |
| `PATH_KEY_STORE` | `*.p12` | `cert.pdf` |
| `PATH_DB_DUMP` | `*dump*.sql` | `schema.sql`, `migrations/001.sql` |
| `PATH_DB_BACKUP` | `*.sql.bak`, `*.db.bak`, `*.sqlite.bak`, `*.sqlite3.bak`, `*dump*.bak`, `*database*.bak` | `config.py.bak`, `notes.bak` |
| `PATH_AWS_DIR` | `~/.aws` and everything in it | `.aws/` inside the project |
| `PATH_SSH_DIR` | `~/.ssh` and everything in it | `~/.config`, `.ssh/` inside the project |
| `PATH_GUARD_CONFIG` | `~/.config/bmad-guard` and everything in it | `~/.config/other-tool` |
| `PATH_DEVICE` | a Windows device path (`\\.\...`). It cannot be checked, so it blocks. Windows only | a normal file path |

Names match at any depth, ignoring case. A path is also checked after `~`, `$HOME` and `${HOME}` are expanded, with `..` resolved, and after a symlink is followed. A name with a wildcard (`**/.env*`, `*.pem`) is blocked when it can only mean a sensitive file; a broad pattern such as `*` or `**/*.sql` is not.

- **Read, Edit, MultiEdit, Write, NotebookEdit:** `file_path` or `notebook_path`. These match the Read deny rules, which also block Edit and Write.
- **Grep:** `path` and `glob`. The search text (`pattern`) is text, not a path. Searching a whole folder is allowed (see the limits below); the deny rules apply to Grep best effort.
- **Glob:** `pattern` and `path`.
- **Bash:** every word and redirect target of every command, also inside `sh -c`, `$(...)`, pipes and `sudo`. The text of `echo` and `printf`, the search pattern of `grep` / `rg`, and git messages and search strings (`-m`, `-S`, `-G`, `--grep`, `git grep`) are not paths.

### Windows paths (GUARD-3 T9, ADR 0009)

Built and tested by simulation on a Mac, **not run on Windows** (`docs/guides/windows-check.md`). On Windows every guard that reads a path first puts it in one form (`winpaths.py`):

- Git Bash paths (`/c/Users/x`, `/cygdrive/c/x`, `/mnt/c/x`) become `C:\Users\x`; `/tmp` is the temp folder.
- Both separators (`C:/proj\app/.env` is one path); names and folders are compared ignoring case (`.ENV`, `.Claude\Settings.JSON`).
- The `\\?\` prefix, an NTFS stream suffix (`file::$DATA`) and the dots and spaces at the end of a name are dropped (Windows ignores them: `.env.` and `.env ` are `.env`).
- `~\`, `$HOME`, `$USERPROFILE`, `${USERPROFILE}`, `%USERPROFILE%`, `$env:USERPROFILE` and `$APPDATA` are expanded.
- A command can be named by its Windows path (`'C:\Program Files\Git\usr\bin\rm.exe' -rf x` is `rm`).

Off Windows nothing changes. Not seen on Windows either: `cmd /c ...` and `powershell -c ...` inside a Bash command (the same class as `python -c`), a Windows 8.3 short name for a file that does not exist yet, and native `rd /s`, `del /s` and `Remove-Item -Recurse` through Git Bash (Phase 4).

## PowerShell tool

| Rule id | Blocks | Close-but-safe |
|---|---|---|
| `PS_TOOL_UNSUPPORTED` | every call of the PowerShell tool in a guarded project, on every OS | the Bash tool (Git Bash on Windows) |

Claude Code has a PowerShell tool (`tool_name` `PowerShell`). No guard here can read PowerShell commands: the parser is for POSIX shells, and the write guards know no PowerShell or cmd write verbs. Without this rule the tool would skip every guard, including the one for `approval-state.json`. The message tells the model to use the Bash tool. The Windows managed template also sets `CLAUDE_CODE_USE_POWERSHELL_TOOL=0`. Real PowerShell guards are a Phase 4 todo.

## Document rules

Written for the document guard (file tools) and the Bash write guard (shell). The reason codes are the same for both.

| Rule id | Blocks | Close-but-safe |
|---|---|---|
| `DOC_APPROVAL_STATE` | any write to a file named `approval-state.json` (any folder, any spelling of the case), also through a link or `..`; any write to `.bmad-guard/approvals/**` (Warden confirmations) | reading them; `python3 .../grant_approval.py --state-file ...` (Warden's own script, checked by the Warden confirmations below); `python3 .../approval_confirm.py request ...` |
| `DOC_GUARD_RECORD` | any write to `_bmad-output/guard/**` (review and build records) | `_bmad-output/planning-artifacts/**`, `_bmad-output/guard.md` |
| `DOC_GUARD_CONFIG` | any write to `_bmad/custom/project/guard/**` (`tool-rules.json`, `tech-stack.toml`) | `_bmad/custom/project/bmad-build/**`, `_bmad/custom/bmad-prd.toml` |
| `DOC_GUARD_SCRIPTS` | any write to the guard itself: `_bmad/custom/guard/**` (git hooks, manifest), `.claude/settings.json`, `.claude/settings.local.json`, the guard skills (`tool-guard`, `prompt-guard`, `ready-for-dev-gate`, `agent-approval-grant`, `agent-approval-gate-check`) in `.claude/skills` and `.agents/skills`, the developer's override of each guard skill (`_bmad/custom/<guard skill>.toml`, for example `prompt-guard.toml` with `phi = "block"`), and every file listed in the setup manifest | reading or running them; other skills (`.claude/skills/my-skill/**`); overrides of other skills (`_bmad/custom/bmad-prd.toml`) not in the manifest |
| `DOC_APPROVAL_FIELD` | in a Markdown file: adding, removing or changing `status: approved` or `approval_status: approved` in the frontmatter, any `approved_by` or `approved_at` line there, any `Resolved:` line, any `[ASSUMPTION-RESOLVED ...]` tag, and adding, removing or changing `gate: generic` in the frontmatter (it skips the ready-for-dev gate) | other values (`status: ready-for-dev`, `approval_status: pending-approval`, `gate: full`), any edit elsewhere in an approved document |
| `DOC_QUESTION_REMOVED` | in a Markdown file: an open question (`Q-n` under `## Open questions`) or an open `[ASSUMPTION ...]` that is gone from the new text, with no record for it there | rewording an item that stays open, moving it, adding items |

Each message says the human path: ask the developer to approve or reopen with `agent-approval-grant` (Warden), to write the answer, or to change the guard settings.

### Design choices

- **Which files.** The two Markdown rules apply to every `.md` and `.markdown` file in the project, not to a list of folders. BMAD's output folders can be renamed, and the lines checked are narrow, so a silent gap is the bigger risk than a false block. Other file types (`.json`, `.txt`, notebooks) are not documents; `NotebookEdit` is checked for the three protected places only.
- **Only the frontmatter counts for the approval fields.** A line `status: approved` in the body of a document is text. A frontmatter block that never closes counts as all frontmatter, so a half-written block cannot hide a line.
- **`status` and `approval_status` are about the value `approved`.** BMAD's own phase values (`draft`, `ready-for-dev`, `in-progress`, `done`) and `pending-approval` are ordinary edits: `bmad-build` writes its plan with `approval_status: pending-approval`, and Sentry resets a stale approval through its script. Adding `approved`, removing it, or changing it to anything else blocks. Case, quotes and a trailing `# comment` do not matter. `approved_by` and `approved_at` are blocked for any change, because only Warden's record should say who and when.
- **Write compares with the disk.** The new content is compared with the file now on disk; a new file compares with nothing, so a new file that already says `status: approved` blocks. **Edit** applies `old_string` to the file on disk (all matches with `replace_all`, the first one otherwise) and compares the whole text before and after. **MultiEdit** applies its edits one after the other. Line endings are compared as `\n`.
- **When Claude Code would fail the edit, the guard allows.** The file is missing, or `old_string` is empty on a file that has text: Claude Code stops the call itself. One exception: the file exists but `old_string` is not in it as typed (Claude Code also matches curly quotes and line endings loosely). Then the guard compares the lines of `old_string` and `new_string` on their own and blocks an approval line or resolution that changed there. Question removal is not checked in that case (no headings to go by).
- **Who writes a resolution.** The plan says an AI edit must not add, change or remove a `Resolved:` line or an `[ASSUMPTION-RESOLVED ...]` tag. So an edit cannot turn an open item into a resolved one: `DOC_APPROVAL_FIELD` blocks it. Questions are answered by a person, who types the line with name and date. The question check (`DOC_QUESTION_REMOVED`) therefore finds what is left: an item that is simply gone.
- **How a removed item is found.** Items are parsed by the ready-for-dev gate's own parser (`ready_for_dev.py`, the sibling skill), so the two cannot disagree. Open ids (`Q-1`, `A-1`) of the old text must all still be in the new text, open or resolved. A renamed id is a delete and an add. Items with no id cannot be followed, so only their count is compared (a new id makes up for one item that got its id). If the parser skill is not installed, the call is blocked (`GUARD_ERROR`) when the text mentions questions, assumptions or `Resolved`; a document without those words never loads it.
- **Name-based for the state file.** `approval-state.json` is protected by its name in any folder, so a changed `state_file` path or a link does not get past the guard. A test fixture with that name needs a hand edit.
- **A `.md` file inside a protected folder** gets the folder's reason only.
- **The guard protects itself (`DOC_GUARD_SCRIPTS`, T3 review).** Without it an agent could edit `pre_tool_use.py` or remove the hook wiring and turn every rule off. The fixed list always applies; the setup manifest (`_bmad/custom/guard/manifest.json`) adds what setup installed, such as the BMAD overrides. A broken or missing manifest leaves the fixed list, and the manifest folder is protected itself. Side effect: the agent cannot edit `.claude/settings.json` for any reason (for example to add a permission). The developer does it by hand; the setup script still updates the wiring, because it runs outside Claude Code's tools.
- **Decisions from the T3 review.** Resolutions stay person-only in the pilot (look again after the false-block numbers). Every Markdown file is checked, not a folder list. No Bash check for approval fields in `.md` files (`sed -i`); T6 pre-commit is the backstop. `MultiEdit` stays in the matcher.

### Bash writes (best effort)

`bash-write-guard` reads the command like the other Bash guards (pipes, `sh -c`, `$(...)`, `sudo`, quotes) and blocks a command that names a protected place as the target of:

- a redirect: `>`, `>>`, `>|`, `&>`, `<>`, `>& file` (not `2>&1`), also with a here-document;
- `tee`, `dd of=`, `curl -o`, `wget -O`, `patch`;
- `cp`, `install`, `ln`, `rsync`, `scp`: the destination, or `-t DIR`; with a folder destination, the source name inside it;
- `mv`: the destination and every source (the file is moved away);
- `sed -i` and `perl -i` (also `-i.bak`, `-ni`, `--in-place`);
- `rm`, `unlink`, `rmdir`, `shred`, `truncate`, `git rm`; with `rm -r` or `git rm -r` also a folder inside the project that holds a protected place (`rm -r _bmad`);
- `find ... -delete` or `-exec` with a protected start folder;
- `git checkout` and `git restore` of a protected path, `git mv`.

Reading stays allowed: `cat`, `grep`, `jq`, `git diff`, `git show`, `cp` from the protected file, `git add` and `git commit` of it.

- **A `cd` is followed.** `cd _bmad-output/guard && echo x > a.json` is caught: the targets of one command are also tried from every folder a `cd` or `pushd` in it moves to (the guard does not track subshell scope, so it may be over-cautious).
- **A variable in the target** (`> "$DIR/approval-state.json"`) is blocked when the text spells a protected name. `> $FILE` is not: nothing in the text says where it points.
- **A glob** is checked by the folder part and by the file name for the state file (`rm _bmad/custom/approval-*.json`). A wildcard in a folder part is not followed.
- **Warden and Sentry stay allowed.** The agent starts them as `python3 <skill>/scripts/grant_approval.py --state-file ...`. The state file is an argument of `python3`, not a write target, so the call passes; tests run the exact commands from the Warden and Sentry guides through every guard. The script writes the file itself, after the developer confirmed twice. The grant call itself is checked by the Warden confirmation guard (below).
- **`find . -name x -delete`** and `rm -rf .` are not this guard's: the command guard blocks them outside the scratch folders, and a folder above the project is never counted as holding a protected place.

## Write gate

Written for `write_gate.py`. It stops a source write until the current plan is approved and unchanged and the story is ready for development. The same check runs from the command line before coding starts: `python3 .claude/skills/tool-guard/scripts/write_gate.py --check` prints the same reasons and exits 1 when blocked. One message lists every reason; each names the next step.

| Rule id | Blocks | What to do |
|---|---|---|
| `GATE_NO_ACTIVE_PLAN` | no bmad-build plan with `status: in-progress` (or `in-review` when none is in progress) | run bmad-build to write a plan, have the developer approve it with Warden, then set its status to `in-progress` |
| `GATE_MANY_ACTIVE_PLANS` | more than one plan in progress (or, with none in progress, more than one in review) | the developer finishes or sets aside all but one |
| `GATE_PLAN_NOT_APPROVED` | no approval on record for the plan, `approval_status` is not `approved`, or the approval was reopened | the developer approves with Warden |
| `GATE_PLAN_CHANGED` | the plan was edited after approval (the build hash no longer matches) | the developer reads the change and approves again |
| `GATE_STATE_UNREADABLE` | `approval-state.json` cannot be read | the developer fixes or restores it |
| `GATE_STORY_NOT_FOUND` | the plan's `story` field names no file, or more than one | the developer fixes the `story` field |
| `GATE_READY_<CODE>` | the ready-for-dev gate blocks the story. One rule per reason: `GATE_READY_OPEN_QUESTIONS`, `GATE_READY_OPEN_ASSUMPTIONS`, `GATE_READY_LOW_CONFIDENCE`, `GATE_READY_MISSING_CONFIDENCE`, `GATE_READY_RESOLUTION_MISSING_WHO_OR_WHEN`, `GATE_READY_DELETED_ITEMS`, `GATE_READY_DUPLICATE_IDS`, `GATE_READY_MALFORMED_FRONTMATTER`, `GATE_READY_MISSING_EPIC_SUMMARY`, `GATE_READY_EPIC_SUMMARY_INCOMPLETE`, `GATE_READY_FRD_UNAPPROVED`, `GATE_READY_FRD_OPEN_ITEMS`, `GATE_READY_STORY_FR_UNKNOWN`, `GATE_READY_STORY_FR_OTHER_FEATURE`, `GATE_READY_ARCH_UNAPPROVED`, `GATE_READY_TECHNICAL_STORY_INVALID`, `GATE_READY_UNREADABLE_STORY`, `GATE_READY_BASELINE_UNAVAILABLE` | a person answers the questions and resolves the assumptions (in the story, or in the epic's `frd.md`); Warden approves the FRD (an FRD whose text no longer matches its Warden record, edited or reopened after approval, counts as not approved); the message carries the ids. For `STORY_FR_UNKNOWN` and `STORY_FR_OTHER_FEATURE`, the story's `requirements` name an FR that is not in its FRD (unknown, *Withdrawn*, a criterion number the FR does not have, or another feature's): fix the story with Sloane, or the FRD with Fenn. For `ARCH_UNAPPROVED`, the architecture is approved again with Warden. For `TECHNICAL_STORY_INVALID`, a `gate: technical` story names a feature or requirements; a feature story must not carry that marker |
| `GATE_RECORD_FAILED` | the build session record could not be written, or the hook input has no usable session id | the developer fixes the folder or file |
| `GATE_ERROR` | the gate cannot run: a sibling skill is missing, its settings are unreadable, or `_bmad-output` holds more than 5000 Markdown files | the developer checks the setup |

The first check is the plan (Sentry's logic, `hash_mode = build`: the plan's approval-relevant text, not its progress fields). The second is the story (`ready_for_dev.py` as a library, minimum confidence 80, baseline `HEAD`). A story with `gate: generic` skips the second check (ADR 0004); the plan check still applies. A story with `gate: technical` is not skipped: it is checked like any story, but the approved architecture takes the place of its epic summary (`GATE_READY_ARCH_UNAPPROVED`). The architecture's approval key is `architecture_doc_type` in the ready-for-dev-gate's own `customize.toml`, read like `min_confidence`.

### What counts as a gated write

- **File tools:** Write, Edit, MultiEdit and NotebookEdit to a path inside the project that is not allowed.
- **Allowed (no gate):** `_bmad/`, `_bmad-output/`, `docs/`, `.claude/`, `.agents/`, `.bmad-guard/`, and the project's `write_gate_allowed_paths`. The other guards still run on them: `.claude/settings.json` is still `DOC_GUARD_SCRIPTS`, and an environment file in `docs/` is still `PATH_ENV_FILE`.
- **Scratch folders** (`tmp`, `build`, `dist`, `node_modules`, `__pycache__`, `coverage`, `.cache`, ... the same list as `rm -r`, plus the project's `scratch_folders`) and `/dev/` are not gated.
- **Outside the project:** not gated. A write to `/tmp`, `~/notes.md` or another repository is not a source write of this project. The path guard and the document guard still apply (secrets, the guard's own files).
- **Bash:** the explicit write targets of a command, read by the same reader as `bash-write-guard`: `>`, `>>`, `&>`, `tee`, `cp`, `mv` (destination and sources), `install`, `ln`, `rsync`, `sed -i`, `perl -i`, `rm`, `unlink`, `truncate`, `dd of=`, `curl -o`, `wget -O`, `patch`, `git rm`, `git mv`. `git checkout` and `git restore` are not read as writes (`git checkout main` has a path-like operand); `find -exec` is not either.
- **Links** are followed: a link in `docs/` that points into `src/` is a write to `src/`. Case is ignored.

### Design choices

- **The current plan.** The Markdown file under `_bmad-output/` (any folder) with `status: in-progress` and a plan marker (`route`, `approval_status`, `review_loop_iteration` or `baseline_commit`). That is where `bmad-build` keeps its spec by default (`implementation_artifacts`, `spec-<slug>.md`, or `<spec_folder>/stories/<id>-<slug>.md`); step 3 sets `in-progress` before coding. A trailing `# comment` after the status (the template has one) is ignored. A plan outside `_bmad-output/` is not found.
- **`in-review` counts when nothing is in progress.** bmad-build patches code during review (step 4), after it set the status to `in-review`. A plan that waits for review does not hide the next story's plan: `in-progress` wins when both exist.
- **More than one plan in progress blocks** (`GATE_MANY_ACTIVE_PLANS`). The guard cannot know which story the write belongs to, and picking one would let an approved plan cover another story's code. The message names the plans.
- **The story** is the file in the plan's `story` field: a project path, or an id such as `2-3`, `F001-02` (a thin story from Sloane) or `T-01` (a technical story) that matches `<id>.md` or `<id>-*.md` under `_bmad-output/` (exactly one file). A plan without `story` is its own story: it needs `epic` or `epic_summary` in its frontmatter, or `gate: generic`. Because the plan is hashed, a `gate: generic` marker in a plan cannot be added after approval. In any Markdown file, an AI edit of the marker is blocked by `DOC_APPROVAL_FIELD` (T4 review), so a person sets it.
- **Ready-for-dev always enforces.** The hook does not read `mode`; it blocks. `min_confidence`, `epics_dir` and `baseline` come from the skill's own `customize.toml`, never from a project override file (an agent could edit that file).
- **The hook asks, it does not change.** A plan that changed after approval is reported as `GATE_PLAN_CHANGED`. Sentry's own run (in bmad-build, before each coding phase) resets it to `pending-approval`.
- **The build session record (for the independent review, T7).** When a gated write passes, the hook adds the session id to `_bmad-output/guard/builds/<story>.json`: `{"story": ..., "sessions": [...], "first_at": ..., "last_at": ...}`. The session id is the `session_id` of the hook input, never `CLAUDE_CODE_SESSION_ID` and never anything the model typed. The file holds no path and no content. The story name is the plan's `story` value when it is a plain id (`2-3`), otherwise the file name of the story (of the plan, when it has no `story`). The write is atomic (temp file, then rename). The file is committed; only the hook writes it (`DOC_GUARD_RECORD` stops the agent).
- **If the record cannot be written, the write is blocked** (`GATE_RECORD_FAILED`). The review needs the record; a write with no proof of who built it would break the independent review. An unreadable or malformed record also blocks and is never overwritten. The record is written when the write gate passes, even if another guard then blocks the same call: an extra session id only makes the review check stricter.
- **A bad extension file** does not open the gate: the gate then ignores the project's additions (stricter), and the path and command guards report `EXT_BAD_FILE`.

### Write gate limits

- **Bash is best effort.** Only explicit targets are seen. `python3 -c`, a script file, `npm install`, `make`, `mkdir`, `touch`, `node -e`, `awk -i inplace`, an editor and a target held in a variable (`> $FILE`) are not seen. With a variable, only a literal folder in front of it counts (`src/$f`).
- **`cd` is followed in the order of the command**, a subshell is not scoped (`(cd /tmp; ls); echo x > src/a.py` is read as if the `cd` stayed). After a `cd` into a variable, only absolute targets are checked.
- **Paths outside the project are not gated**, and the project is the folder Claude Code started in (`CLAUDE_PROJECT_DIR`).
- **Reviewers and subagents** run in the same project. A subagent's `session_id` is the parent's, and its hook input has `agent_id` (checked live on 2026-11-30, `docs/hooks.md`, open check 7). See "Review record limits".
- **`gate: generic` from the shell.** File-tool edits of the marker are blocked (`DOC_APPROVAL_FIELD`). A `sed -i` or `python -c` that adds it is not seen; the T6 pre-commit hook warns about it at commit (`COMMIT_GATE_GENERIC`). It cannot block: a person sets the marker too, and the hook cannot tell who typed it. ADR 0004 still asks to review the marker's use in the pilot.
- **A project with a renamed output folder** (not `_bmad-output`) finds no plan, so every source write is blocked until the folder is named `_bmad-output` again.
- **Test and build commands** that write to a source folder through a tool option (`pytest --junitxml=reports/x.xml`) are not seen; a redirect into a source folder is gated like any write.

## Review record

Written for `review_record.py`. The independent review (the `bmad-code-review` override) ends with one command. The hook writes the record; the command only checks that it did. The pre-push git hook (`module/hooks/README.md`) reads the record.

```
python3 "<project>/.claude/skills/tool-guard/scripts/review_record.py" --story <story id or story file> --verdict pass|fail
```

| Rule id | Blocks | Close-but-safe |
|---|---|---|
| `REVIEW_IN_SUBAGENT` | the record command when the hook input has `agent_id` (a call from a subagent) | the same command in the top-level session |
| `REVIEW_NO_SESSION` | the record command when the hook input has no usable `session_id` | - |
| `REVIEW_NO_COMMIT` | the record command in a project with no commit | - |
| `REVIEW_RECORD_FAILED` | the record command when the file cannot be written | - |

Event only: `REVIEW_RECORDED` (allow, the verdict as detail, the session id; no story, no SHA, no path).

The record, `_bmad-output/guard/reviews/<story>.json`: `{"story", "reviewed_sha", "sessions", "verdict", "reviewed_at"}`. No content and no path. `reviewed_sha` is `HEAD` of the project at the time of the call. `sessions` has the session id of the hook input. `verdict` is `pass` or `fail`. A later review of the same story replaces the file. The story name is made like the build record's name (`write_gate.story_key`): a plain id stays, a story file becomes its file name.

### Design choices

- **The hook writes the record, not the script.** The script is run by the model through Bash, so the session id it could read (`CLAUDE_CODE_SESSION_ID`) is a value the model can set in its own command. The `PreToolUse` hook gets `session_id` from Claude Code itself (`docs/hooks.md`, section 6). So the hook recognises the call and writes the file with its own `session_id`. The hook never reads `CLAUDE_CODE_SESSION_ID`, and the command accepts no session argument (`--session x` is a bad argument: nothing is written).
- **Only one plain command is recognised:** `python3` (or `python`, `python3.N`), this very script or the project's own copy of it (`.claude/skills` or `.agents/skills` in this project; a literal path, a relative path from the working folder, or one that starts with `$CLAUDE_PROJECT_DIR` / `${CLAUDE_PROJECT_DIR}`), and `--story` and `--verdict` only. The project copy is accepted because with machine-level hooks (ADR 0008) the hook runs from the machine folder, while the review override names the project copy; the copy only prints a receipt. A pipe, `&&`, `;`, `cd`, a redirect, a variable or `$(...)` in the arguments, `python3 -I`, a copy of the script in any other folder or project: not recognised. Nothing is written and the call is not blocked; the command then says "no record was written" and exits 1. A command that is not plain is never half-recorded.
- **Why the agent cannot write the record itself.** `DOC_GUARD_RECORD` blocks Write, Edit, MultiEdit, NotebookEdit and the shell write targets (redirect, `tee`, `cp`, `mv`, `sed -i`, `rm`, `git checkout` of the path ...) for everything in `_bmad-output/guard/`. Running the script with a faked `CLAUDE_CODE_SESSION_ID` (in the environment or in the command) changes nothing: the hook ignores both. A build session that records its own review gets its own id in the record, and the pre-push hook refuses a reviewer that is a build session.
- **The record is written when the hook runs, before Claude Code's permission prompt.** If the developer then denies the command, the record still exists. It holds the reviewer's real session and the verdict the reviewer chose, so it cannot help a forger.
- **Subagents.** If the hook input has `agent_id` (a call from a subagent: Verified in the docs, not run by us), the hook refuses (`REVIEW_IN_SUBAGENT`): the review is recorded from the top-level session. If the field is not there, nothing changes (see the limits).
- **The command line side is a receipt.** It checks that the record is for this story and verdict, was written in the last 2 minutes and points at the current `HEAD`, and prints the file to commit. It writes nothing, so a model that runs it without the hook (hooks off, a command that is not plain) gets exit 1.
- **Verdicts.** `pass` only when no `decision-needed` or `patch` finding is left and no unresolved `high` or `medium` finding remains (the test BMAD uses to set the story to `done`); otherwise `fail`. The pre-push hook lets only `pass` through.

### Review record limits

- **The verdict is the reviewer's word.** The hook proves which session recorded the review and which commit it pointed at, not that the review was done well. A fresh session that records `pass` without reviewing is not caught.
- **`python -c` or a script file can write the record** (the shell guard is best effort; see the limits above). The pre-push hook then sees a record that looks real. An agent that does this works around the guard on purpose; ADR 0002 accepts that. The audit trail is git history and the events.
- **Subagents (checked live on 2026-11-30, open check 7).** A subagent's hook calls carry the parent's `session_id` plus `agent_id` and `agent_type`. A review run by a subagent of the build session has the build session's id: the pre-push hook blocks it, and the record call itself is blocked by the `agent_id` rule above. Run the review in a fresh top-level session.
- **A session that applied patches in the review** may have written code for the story (the write gate records its id), and then its own record is refused. Leave the patches as action items, or review again in a new session after they are committed.
- **Rebase, amend and squash** change commit SHAs: the record is then stale and the review is done again.
- **A record deleted from a later commit** is not seen by the pre-push hook (it reads the pushed tree only); `DOC_GUARD_RECORD` stops the agent from deleting it.

## Warden confirmations

The person's own typed answers are the proof of Warden's two questions (`approval_confirm.py`, GUARD-3 review follow-up, item 3). Two independent checks: the hook before the call, and Warden's script itself.

1. Warden runs `python3 .claude/skills/tool-guard/scripts/approval_confirm.py request --doc-path <doc> --doc-type <key>`. It stores a request in `.bmad-guard/approvals/requests.json`: a random 6-letter code, the document's path, the doc type, the SHA-256 of the file and the time. A newer request for the same document replaces the older one.
2. The person types `approve <code>`, then `read <code>`, each as the whole prompt. The prompt-guard hook records each answer with the prompt's `session_id` and shows the person which document and which step it recorded (`APPROVAL_CONFIRMED`). A `read` before an `approve` is not recorded; a new `approve` starts the pair again. The prompt still goes to the model.
3. The `PreToolUse` guard checks every Bash call. When the grant call passes, the hook leaves a one-time **ticket** on the request.
4. `grant_approval.py` itself, when it runs inside Claude Code (`CLAUDECODE` is set) in a guarded project, reads the document once and refuses (exit 3, `APPROVAL_NO_TICKET`) unless a ticket at most 2 minutes old exists for this document, doc type and these exact bytes. It then uses the ticket up.

| Rule id | Blocks | Close-but-safe |
|---|---|---|
| `APPROVAL_NOT_CONFIRMED` | a grant with no request for that `--doc-path` and `--doc-type`; one answer only; answers from another session; a document that changed since the request; a request older than 60 minutes; a second answer older than 10 minutes; a request already used | the same command after both answers, in the same session (`APPROVAL_CONFIRMATION_USED`) |
| `APPROVAL_CALL_SHAPE` | any shape other than one plain `python3 <path>/grant_approval.py ...` with fixed arguments: `&&`, a pipe, `sh -c`, `uv run`, a variable, `cp`, `mv`, `sed -i`, `tee`, a redirect, a here-document into Python; any Python call whose script path is a glob or a variable (`grant_approva?.py`, `$S`); a link to the script under another name; an unknown, shortened (`--doc-pa`) or repeated option, or `--approved-at`; a `--state-file` other than `_bmad/custom/approval-state.json`; `--hash-mode build` for anything but `build:<its own path>` | `cd <folder> && python3 <path>/grant_approval.py ...` (one fixed folder; relative paths are then read from it); `cat`, `grep`, `head`, `ls`, `find` (without `-delete`, `-fprint`, `-ok`) of the script when every program in the command only reads; `python3 <path>/grant_approval.py --help`, also after a `cd` or with `&&` |
| `APPROVAL_ENV_CLEARED` | `env -i`, `env -u CLAUDE...`, `env --unset=CLAUDE...`, `unset CLAUDE...` in any command | `env FOO=1 cmd` |
| `APPROVAL_NESTED_SESSION` | `claude ...`, `npx @anthropic-ai/claude-code ...` from Bash: a nested session's prompts would look typed by the person | `claude --version`, `claude --help` |
| `APPROVAL_SCHEDULED_ANSWER` | CronCreate, ScheduleWakeup, RemoteTrigger or SendMessage whose text holds `approve <6 letters>` or `read <6 letters>`: a scheduled or sent prompt could arrive later as if the person typed it | the same tools with other text (`approve the release notes`) |
| `APPROVAL_NO_TICKET` (script) | `grant_approval.py` inside Claude Code in a guarded project with no fresh ticket, or with a document that changed after the hook checked it | the same script in a person's own terminal (no `CLAUDECODE`), or in a project without the guard |

### Design choices

- **Two checks.** The hook reads the command; the script checks the ticket. A command shape the hook does not recognise gets no ticket, so the script refuses. A document swapped between the hook and the script does not match the ticket's hash. `grant_approval.py` uses `allow_abbrev=False`, so the options the hook read are the options the script uses.
- **A person's terminal is not affected.** No hook runs there and `CLAUDECODE` is not set: the tech-stack list, the demo set-up, the install test and the red-team sandboxes keep working.
- **A random code, not a hash prefix.** The agent can edit a draft document, so it could make a hash prefix match; it cannot guess a random code that only a request makes, and it cannot type the answer.
- **The hook shows the person what was recorded**, in its own words: a model cannot show one code and use it for another document without the person seeing the other document's name.
- **The `PreToolUse` matcher now includes CronCreate, ScheduleWakeup, RemoteTrigger and SendMessage** (`hook_wiring.py` and the managed templates). A project set up before this change must run `setup_guard.py` again; `--check` says `NOT up to date` until then.
- **One lock** (`.bmad-guard/approvals/.lock`, `fcntl`) around each read-change-write of the store. Windows has none (like the event queue).
- **Reopen is not checked.** `reopen_document.py` only sets a document back to draft.
- **The request is used up even when another guard blocks the same call.** Ask the two questions again.
- **An independent security review** (2026-11-30) of the first version found the glob, shortened-option, state-file, nested-session, glob-folder write, read-pipeline and time-of-check gaps; each has a test in `tests/test_approval_confirm.py` and a red-team case (`WARD-5` to `WARD-10`).

### Warden confirmation limits

- A script file or `python3 -c` that writes `approval-state.json` or the store, or imports Warden's code, is not seen by the hook; if it also clears `CLAUDECODE` in a way the hook does not read (inside the script), the ticket check is skipped too. The pre-commit hook still needs a matching Warden entry with the right hash, and the `APPROVED` event and the git commit stay the audit.
- `--approved-by` and `--requested-at` are written by the agent's command: they are audit fields, not proof. Who typed the answers is in the `APPROVAL_CONFIRMED` events (session id).
- Copilot and Cursor run no hooks: Warden there still asks for the code, but nothing checks the answers.
- Subagents: a subagent's hook input carries the parent's `session_id` (checked live, open check 7), so a subagent of the session where the person typed the answers can run the grant. The answers are still the person's own.
- Whether a `claude -p` started by a person (not the agent) can type answers: yes, it is the person's own prompt. The guard does not tell a person's `-p` run from an interactive one.

## Content scan

Written for `content_scan.py`. It reads the text the agent is about to write and applies prompt-guard's rules to it (`prompt_rules.py`, loaded from the sibling skill as a library; no rule is copied). It uses prompt-guard's settings too: the actions in `prompt-guard.toml`, the project patterns and the allow-listed fakes in `_bmad/custom/project/guard/prompt-patterns.json`. A fake that prompt-guard lets through (`AKIAIOSFODNN7EXAMPLE`, `sk_test_...`, `jane@example.com`, `123-45-6789`, the public card test numbers, `555-01xx`) passes here too.

| Rule id | When | Action |
|---|---|---|
| `CONTENT_SECRET` | the new text holds a secret (a key format, a credential assignment, a connection string, a private key header, a high-entropy token) | **block** (prompt-guard `secrets = "block"`, the default) |
| `CONTENT_PHI` | the new text holds a card, NHS, Aadhaar or US SSN number, an email address or a phone number | **block** in a HIPAA project (`phi = "block"`), **warn** in every other project: the write goes ahead and a message tells the developer and the model |
| `GUARD_ERROR` | the scan itself failed | **block** in a HIPAA project, **warn** (the write goes ahead) in every other project; see "Fail mode" |

The message and the event carry the rule id and the prompt-guard rule ids of the findings (for example `secret.github-token`), the tool name and the session id. They never carry the matched text, the file content or the path (marker tests check this).

### What is scanned

- **Write:** the whole `content` (the agent writes the whole file).
- **Edit:** the `new_string` only. The old text of the file, and the `old_string`, are not read. Replacing a hard-coded key with a variable passes; an edit near an old secret passes; an edit that types a secret blocks.
- **MultiEdit:** each `new_string`. **NotebookEdit:** `new_source` (a deleted cell adds nothing).
- **Bash:** the literal text that a command writes to a file (see below).
- Every file type, including Markdown and notebooks. Injection phrasing and size are not checked (a document about prompt injection is fine). There is no size limit: about 0.5 seconds for a 1 MB text (measured), against the 10-second hook timeout.
- A call with no text field, or a field that is not text, has nothing to scan and passes. Claude Code rejects such a call itself.

### Bash content

A command can write a secret without a file tool: `cat > f <<EOF`, `echo KEY > f`, `printf ... | tee f`. The guard scans the literal text that a command writes to a file:

- a here-document or here-string that feeds a command which also writes to a file (`cat > f <<EOF`, `tee f <<< text`);
- text piped from `echo` or `printf` into a command that writes to a file (`echo KEY | tee f`);
- the arguments of `echo` or `printf` when the same command redirects to a file (`echo KEY >> f`);
- the same inside `bash -c "..."` and `sudo`, `env` and other wrappers, as the command guard reads them.

"Writes to a file" is the same reader as `bash-write-guard`: redirects and `tee`, `cp`, `sed -i` and so on. Writes to `/dev/null`, `/dev/stdout`, `/dev/stderr`, `/dev/tty` and `>&2` do not count. **A command that only reads is never scanned:** `grep KEY file`, `echo KEY`, `curl -H "Authorization: ..."`, `git log --grep KEY`, `cat <<EOF` to the screen all pass.

Why this design, and not "scan the whole command for secrets": a secret in a command that does not write it (a `curl` header, a search term) is not a file leak, the plan says not to block a command that only reads, and the pre-commit hook (T6) is the backstop for what ends up in a committed file (`module/hooks/README.md`). The cost is the limits below.

Not seen: `python3 -c` or a script that opens the file itself, `sed -i 's/x/KEY/'`, `dd`, `node -e`, `awk`, a value held in a variable (`echo $KEY > f` writes no literal), text that `cat other > f` copies, a command that cannot be read (the command guard blocks it as `CMD_UNPARSABLE`).

### Fail mode

This is the one guard that does **not** fail closed everywhere. It catches its own errors and decides by the HIPAA setting. The dispatcher still fails closed for every other guard.

| Project | The scan crashes | Event |
|---|---|---|
| HIPAA (`phi = "block"`) | the call is **blocked**, `GUARD_ERROR` | `block` |
| any other | the call is **allowed** with a warning that the write was not checked | `warn`, `GUARD_ERROR` |

"HIPAA" is `prompt_check.is_hipaa()`: `phi = "block"` after the layers of the prompt-guard config are merged. **If that setting cannot be read** (an unreadable file, bytes that are not UTF-8, prompt-guard not installed), the project counts as HIPAA and the write is blocked. The prompt hook (`UserPromptSubmit`) uses the same rule.

A bad project patterns file or an invalid action value is not a crash: prompt-guard skips it, and the message of a finding ends with `Config warnings: ...`.

### Content scan limits

- **Regex rules.** Free-text PHI (names, diagnoses in a sentence) is not seen. `allow` does not mean "no PHI". The semantic check is a later phase (ADR 0006).
- **An edit is read alone.** A secret that an edit completes by joining its `new_string` to the text around it is not seen. A secret split over two MultiEdit edits is not seen.
- **Rewriting a file that already has a flagged value blocks** (a Write sends the whole content). The developer allow-lists a fake in `prompt-patterns.json`, or the agent removes the value.
- **The HIPAA setting is protected.** `_bmad/custom/prompt-guard.toml` is in `DOC_GUARD_SCRIPTS` (T5 review), so the agent cannot set `phi = "warn"` through a file tool or a shell write that the guard sees. A `python -c` write is not seen.
- **Test data that looks real** (a valid-looking phone number or email in a fixture) blocks in a HIPAA project. Use the allow-listed fakes, or add the fake to the project's `allow` list.
- **Other tools** (MCP servers that write files) are not routed to this guard.

## Project extensions

Create `_bmad/custom/project/guard/tool-rules.json`. It can only add.

```json
{
  "command_rules": [
    {"id": "no-terraform-destroy", "command": "terraform", "words": ["destroy"],
     "reason": "Destroy is run by the platform team."},
    {"id": "no-stash-drop", "command": "git", "subcommand": "stash", "words": ["drop"]}
  ],
  "sensitive_paths": [
    {"id": "payroll", "pattern": "payroll*.csv", "reason": "Payroll data."},
    {"id": "private-data", "pattern": "data/private/**"}
  ],
  "scratch_folders": ["_work/cache", "**/generated"],
  "write_gate_allowed_paths": ["scripts/dev-tools", "README.md", "**/fixtures"]
}
```

- **Command rule:** `id` (lower case letters, digits, `.`, `_`, `-`), `command` (a program name, no path), and any of `words` (positional words, in order), `subcommand` (git only), `flag_sets` (match when one inner list is fully present, `"-f|--force"` means either), `arg_prefixes`, `unless_flags`, and `reason` (one line). A rule with only `command` blocks every use of that program. The reason code is `PROJECT_CMD_<ID>`.
- **Sensitive path:** a file name pattern (`payroll*.csv`, matched at any depth) or a folder (`data/private/**`, from the project root; `~/dir/**` for the home folder). The reason code is `PROJECT_PATH_<ID>`.
- **Scratch folder:** a project folder (`tmp`, `a/b`, or `**/name` for any depth) or an absolute folder with at least two parts (`/var/cache/build`). Not `.`, `..`, `/` or `**`.
- **Write gate path:** a project folder or file where the write gate does not ask for a plan (`scripts/dev-tools`, `README.md`, or `**/name` for any depth). Not absolute, no `..`, no `~`, no wildcard other than the leading `**/`. A scratch folder is exempt from the gate too.

What a project cannot do: remove or weaken a built-in rule, add a local host, carve a name out of a sensitive path, or remove an allowed path of the write gate. The guard reads the built-in list from this skill's `customize.toml` only; `_bmad/custom/tool-guard.toml` and `tool-guard.user.toml` are not read for guard rules.

**A bad extension file blocks.** Invalid JSON, an unknown key, a bad id, a rule that is too broad: the guards block every Bash call and every path tool call with `EXT_BAD_FILE` and name the problem (never repeating file content). The developer fixes the file by hand. The agent must not edit it to get past a block: a scratch folder added by the agent widens what `rm -r` may delete.

## Known limits

The guard reads the command text. It cannot see what the command text does when it runs. Do not rely on it as a sandbox.

- **Built at run time:** `$CMD -rf x`, `eval "$var"`, `bash -c "$(...)"`, `base64 -d | sh`, aliases and functions defined elsewhere, a script file (`bash script.sh`, `make clean`), `python -c`, `node -e`, `perl -e`, `rsync --delete`, `dd`, `mv x /dev/null`.
- **Remote and container commands:** `ssh host pg_dump`, `kubectl exec -- pg_dump`, `docker exec db psql`. The text after the host is not read.
- **A tunnel to a remote database** that listens on `localhost` looks local.
- **Globs:** `cat .e*` is not caught; `cat .env*` is. A glob in a folder part (`*/node_modules`) is treated as not provable for `rm`.
- **Search inside folders:** Grep and `grep -r` over a folder can read a sensitive file inside it. Name-based rules cannot see that.
- **Other tools and MCP servers** are not routed to these guards.
- **Writes that change the guard's own inputs:** an edit of `.git/config` or `.git/hooks` is not a `core.hooksPath` change by name. Edits of the guard scripts, the guard skills and `.claude/settings.json` are blocked by `DOC_GUARD_SCRIPTS`; a write from `python -c` or a script file is not seen. The guard skills' override files (`_bmad/custom/prompt-guard.toml` with the HIPAA setting, `tool-guard.toml` and the like) are protected too (T5 review); overrides of other BMAD skills are not.
- **`aws s3api get-object`, `gsutil cp`, `az storage blob download`, `scp` / `rsync` from a remote host** are not export rules yet.
- **`UPDATE` without `WHERE`** is not in the SQL rule. `git checkout .` and `git restore .` (throw away changes) are not rules yet. Both are todos in the Phase 2 plan.
- **The extension file** (`_bmad/custom/project/guard/`) is protected from the file tools and from the shell commands listed above. A script the agent writes and runs (`python3 -c`, a script file, `node -e`) can still write it; so can `awk -i inplace`, `ed`, `tar -x`, an editor started from Bash and a path built from variables.
- **Approval fields written from Bash.** The shell guard protects the three places above, not Markdown documents. `sed -i 's/pending-approval/approved/' prd.md` is not seen. The pre-commit hook (T6) is the backstop: it blocks a commit of a document whose status is `approved` (or whose `approved_by` / `approved_at` changed) without a matching Warden entry (`COMMIT_APPROVAL_NO_ENTRY`, `COMMIT_APPROVAL_STALE`). `gate: generic` and a removed question only warn there, because a person sets them too. The work tree itself stays changed until someone commits.
- **Story coverage at commit (`COMMIT_STORY_COVERAGE`).** When a commit stages a file under the stories folder, the pre-commit hook runs Sloane's `story_coverage.py` on the staged stories and FRDs of the features it touches. It only **warns** (an FR in no story or in two, copied FRD text, a bad order, or a check that could not run); the message names codes and story or feature ids, never text. A project without the slicer is skipped silently. A commit that only deletes a story file is not seen. The blocks live elsewhere: Sloane's own run, and the ready-for-dev gate (`GATE_READY_STORY_FR_UNKNOWN`, `GATE_READY_STORY_FR_OTHER_FEATURE`).
- **Warden's script and `python -c`.** The hook checks every Bash call that runs `grant_approval.py` (see "Warden confirmations"). A script the agent writes, or `python3 -c`, that imports Warden's code or writes `approval-state.json` itself is not seen. The audit is the `APPROVED` event, the `approved_by` entry, the git commit and the pre-commit hash check.
- **Document rules look at one edit.** A person can still change anything by hand; the guard stops the agent. Resolution records and approval fields in files that are not Markdown (a `.yaml` story, a `.txt` plan) are not checked.
- **Documents that teach the markup** (for example `docs/ready-for-dev-markup.md`, with its example `Resolved:` lines and `[ASSUMPTION ...]` tags) are checked like stories: an agent edit that changes those example lines blocks. The developer edits them by hand.
- **The approved value is `approved`.** Warden's `approved_value` can be set to something else in `customize.toml`; the guard does not read it.
- **The matching is by name.** `id_rsa_utils.py` looks like an SSH key to the path guard.

The real limit is an OS sandbox, which is not in scope for Phase 2. The `permissions.deny` rules are the second layer for file tools.

## When a block looks wrong

Tell the developer the rule id. Do not look for another command that does the same thing. The developer can run the command by hand, or add a scratch folder or a rule in `tool-rules.json`.
