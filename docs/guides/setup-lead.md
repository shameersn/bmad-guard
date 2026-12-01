# Setup guide for the lead or architect

| | |
|---|---|
| Ticket | GUARD-3 (pilot pack) |
| For | The one person who adds bmad-guard to a project, new or existing. You do this **once per project**. |
| Time | About 20 minutes |
| Other guides | [IT admin setup](setup-it-admin.md), [BA first-time setup](setup-ba.md) |
| Full details | [Install guide](install.md) (all options, conflicts, Windows, uninstall) |

## The idea

- **You** set up the project once and commit it. The guard files then live in the repo.
- **Everyone else** clones the repo and runs one short setup command. They follow the [BA first-time setup](setup-ba.md).
- Sending events to the collector is **per person**, not per project. Each person gets their own developer id and key
  from IT.

## Two names: which one must match?

| Name | Who sets it | Must it match something? |
|---|---|---|
| **Developer id** (for example `asha.k`) | IT, one per person | **Yes.** Each person types exactly the id IT gave them. |
| **Project name** (for example `clinic-booking`) | **You**, in step 6 | **No.** It is only a label on the events. IT does not create it. |

---

## Step 1. Check what you need

| You need | Check with | Notes |
|---|---|---|
| Python 3.10 or newer, as `python3` | `python3 --version` | The macOS system Python (3.9) is too old. |
| git | `git --version` | |
| Node.js (LTS) with `npx` | `npx --version` | Only to install BMAD (step 4). Get it from <https://nodejs.org>. |
| Claude Code 2.1.295 or newer, signed in | `claude --version` | |
| `uv` (recommended) | `uv --version` | BMAD skills use it. |
| Read access to the bmad-guard repo | Ask the bmad-guard maintainer | |
| Your developer id, key and collector URL | From IT | Only for step 9. You can do steps 2 to 8 without them. |

Something missing? How to install Git, Python, Claude Code and `uv`, and the accounts you need: "Prerequisites" in
the [first-time setup guide](setup-ba.md).

On Windows: use Git Bash for every command, and read "Windows" in the [install guide](install.md) first. Windows is
**not yet tested on a real machine**. A Mac or Linux machine is the safe choice for the lead.

## Step 2. Get bmad-guard (once per computer)

Clone it **outside** your project. One copy serves every project on your computer.

```bash
git clone git@github.com:shameersn/bmad-guard.git ~/tools/bmad-guard
```

```bash
cd ~/tools/bmad-guard && git checkout <pilot tag>
```

- `<pilot tag>` is the version the bmad-guard maintainer announces, for example `pilot-1`. Do not use `main`.
- Use `git clone`, not a ZIP. The setup reads its version from git.

## Step 3. Prepare the project

Pick **one** of the two.

**A. New project**

```bash
mkdir ~/Projects/<project folder> && cd ~/Projects/<project folder> && git init
```

**B. Existing project**

```bash
cd <your project> && git status
```

- `git status` must say `nothing to commit, working tree clean`. If not, commit or stash your work first.
- Make a branch for the setup, following your team's branch rules:

  ```bash
  git switch -c chore/add-bmad-guard
  ```

- Does the project already use **Husky** or another git hooks tool? Run `git config core.hooksPath`. If it prints
  anything, **stop and ask the bmad-guard maintainer** before you go on. Setup would need to replace it.

## Step 4. Install BMAD (skip if the project has BMAD 6.12.4)

The guards are tested only with BMAD **6.12.4**. If the project has another BMAD version, stop and ask the bmad-guard maintainer.

```bash
npx -y bmad-method@6.12.4 install --directory . --modules bmm --tools claude-code,github-copilot --user-name "<your name>" --yes
```

- Keep the output folder at the default, `_bmad-output`.
- Commit it on its own:

  ```bash
  git add -A && git commit -m "Add BMAD 6.12.4"
  ```

## Step 5. Run the guard setup

First see the plan. It changes nothing:

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project . --dry-run
```

- Read the list. Lines start with `create`, `set` or `append`.
- If you see `conflict`, stop. Read "When setup reports a conflict" in the [install guide](install.md).

Then run it for real:

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project .
```

It ends with `done`. Now check:

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project . --check
```

It must say `up to date`.

## Step 6. Set the project name

Create the file `_bmad/custom/project.json` **by hand** (in your editor) with this content:

```json
{"project_name": "<project name>"}
```

- Use a short, lower-case name, for example `clinic-booking`.
- It is a label only. It does **not** need to match anything IT made.
- Commit it (step 8), so the whole team sends the same name. If the file is missing, the guard asks each person for a
  name, and the names may not match.

## Step 7. HIPAA projects only

If the project handles health or patient data, create `_bmad/custom/prompt-guard.toml` **by hand** with:

```toml
[agent]
phi = "block"
```

- Then prompts, file writes and commits with a patient identifier are **blocked**, not only warned.
- Claude cannot write this file. You must.
- Details: "HIPAA setting" in the [install guide](install.md).

## Step 8. Commit

```bash
git status
```

- Check the list. You should see `.claude/`, `.agents/`, `_bmad/custom/`, `.gitignore`, `.gitattributes` and your
  `project.json`.
- Make sure no `.env` file or key is in the list.

```bash
git add -A && git commit -m "Add bmad-guard"
```

- The commit already runs through the new guard hook. That is expected.
- Push and open a pull request the way your team normally does. The first push after setup does not need a review.

## Step 9. Connect your own computer to the collector (once per computer)

Skip this until IT sends you your **developer id**, **key** and **collector URL**.

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --credentials --endpoint <collector URL> --user <your developer id>
```

- It asks `Ingest key (hidden):`. Paste the key and press Enter. **Nothing shows while you paste.** That is normal.
- It saves the key in `~/.config/bmad-guard/credentials`, readable by you only. Never in the project.
- **Do not** put the key in a shell profile (`export BMAD_GUARD_KEY=...`). Claude can read environment variables.

## Step 10. Check that it works

```bash
git config core.hooksPath
```

It prints `_bmad/custom/guard/hooks`. (On Windows it prints nothing. That is correct.)

```bash
python3 .claude/skills/tool-guard/scripts/write_gate.py --check
```

It prints a **block** (`GATE_NO_ACTIVE_PLAN`). That is correct: there is no approved plan yet.

```bash
claude
```

- No `[tool-guard]` warning at the start means the setup is fine.
- Events you make are sent when a session starts. Ask IT to look for your developer id in Grafana.

## Step 11. Tell the team

Send each person this (fill in the brackets). **Do not** include any key: IT sends keys directly.

> We now use bmad-guard on `<project name>`.
> 1. Ask IT for your developer id and key (if you do not have them yet).
> 2. Follow the first-time setup guide: `docs/guides/setup-ba.md` in the bmad-guard repo. It is for everyone,
>    developers too.
> 3. Project repo: `<repo URL>`. bmad-guard version: `<pilot tag>`.
> 4. **Do not start any work in the project until steps 1 to 7 of that guide are done**, and Claude starts with no
>    `[tool-guard]` warning.

### Why "setup before work" matters

Nothing **forces** a person to run setup before they work. This is what happens if they skip it:

| Part | Without the person's setup |
|---|---|
| Claude Code guards (prompt check, command, path and document guards, write gate) | **Work.** They come with the repo you committed. |
| Git hooks (`pre-commit`, `pre-push`: secrets, approvals, review before push) | **Do not run.** `core.hooksPath` is local to each clone, so commits and pushes are not checked. |
| Events to the dashboard | **Queue on the laptop only.** Nothing reaches the collector until the person adds their key. |
| Warning | Claude shows a `[tool-guard] ... SETUP_INCOMPLETE` warning at every session start. It never blocks. |

So the rule is a team rule: **setup first, then work.** The `SETUP_INCOMPLETE` warning helps you spot anyone who
skipped it. Events queued before the key is added are sent later, so nothing is lost.

---

## Later: when bmad-guard has a new version

The bmad-guard maintainer announces a new tag. Then, on a branch:

```bash
cd ~/tools/bmad-guard && git fetch --tags && git checkout <new pilot tag>
```

```bash
cd <your project> && python3 ~/tools/bmad-guard/scripts/setup_guard.py --project .
```

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project . --check
```

Commit the changes. Tell the team to update their bmad-guard copy and run setup once more.

## Problems

| What you see | Fix |
|---|---|
| `conflict ...` in the plan | Read "When setup reports a conflict" in the [install guide](install.md). Use `--force` only after `--dry-run --force`. |
| `NOT up to date` | Run setup again without `--check`. |
| Exit code 2 from setup | The folder is not a git repo, has no `_bmad/`, or bmad-guard is not a git checkout. |
| Every commit is blocked with a Python message | `python3` is older than 3.10. Install a newer one. |
| `[tool-guard]` warning at session start | Setup did not run on this computer. Run step 5 again. |
| HTTP 401 warning | Wrong developer id or key. Check with IT. |

To remove bmad-guard from a project, see "Roll back" in the [install guide](install.md).
