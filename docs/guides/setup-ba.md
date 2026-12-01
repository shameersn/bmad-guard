# First-time setup for BAs (and everyone who joins a project)

| | |
|---|---|
| Ticket | GUARD-3 (pilot pack) |
| For | BAs, PMs, POs, developers: anyone who joins a project that the lead has already set up |
| Time | About 20 minutes, once |
| Other guides | [IT admin setup](setup-it-admin.md), [Lead / architect setup](setup-lead.md). After setup: [BA / PM guide](ba-pm.md) |

You do **not** need to be technical. You copy each command, paste it, and press **Enter**. This guide tells you what
you should see after each one.

## What this does

- **bmad-guard** is a safety tool. It stops Claude from doing risky things in the project, for example writing code
  before a document is approved, or sending a password to the model.
- It also sends a short record of each guard decision to the team dashboard. The record has **no** prompt text and
  **no** document content.

## Before you start: collect these

| What | From whom | Example |
|---|---|---|
| Your **developer id** | IT (password manager share) | `asha.k` |
| Your **key** (a secret) | IT, in the same share | a long mix of letters |
| The **collector URL** | IT, in the same share | `https://guard-events.example.com` |
| The **project link** | Your lead | `git@github.com:company/clinic-booking.git` |
| The **bmad-guard version** | Your lead | `pilot-1` |
| Access to the bmad-guard repo on GitHub | Ask Shameer | |

**Your key is like a password.** Never paste it into Claude, email, chat, a ticket or any file. You type it only once,
in step 6.

---

## Step 1. Open the terminal

The terminal is a window where you type commands.

- **Mac:** press `Cmd` + `Space`, type `Terminal`, press Enter.
- **Windows:** open the Start menu, type `Git Bash`, press Enter. (No Git Bash? Ask IT to install "Git for Windows".)
  Use Git Bash for **every** command in this guide. Not PowerShell, not CMD.

How to run a command:

1. Copy the grey box.
2. Click in the terminal window. Paste (Mac: `Cmd` + `V`; Git Bash: `Shift` + `Insert` or right-click → Paste).
3. Press **Enter**.
4. Read what it prints. Compare with "You should see".

Text in `<angle brackets>` is a placeholder. Replace the whole thing, brackets too, with your own value.

## Step 2. Check your computer (2 minutes)

Run each command. Compare with the right column.

| Command | You should see |
|---|---|
| `python3 --version` | `Python 3.10` or a higher number (3.11, 3.12, 3.13 ...) |
| `git --version` | `git version ...` (any number) |
| `claude --version` | `2.1.295` or higher |

- If a line shows a lower number, `command not found`, or a message about the Microsoft Store: **stop**. Send a
  screenshot of the terminal to IT or your lead. Do not try to fix it yourself.
- On a Mac, `Python 3.9` is **too old**, even though it is built in.
- On Windows, `python3` often needs a small fix. IT can follow "Windows: `python3` in Git Bash" in the
  [install guide](install.md). Windows is **not yet tested on a real machine**: tell your lead you use Windows.

## Step 3. Get the bmad-guard tool (once per computer)

```bash
git clone git@github.com:shameersn/bmad-guard.git ~/tools/bmad-guard
```

You should see: `Cloning into ...` and then the prompt again.

- `Permission denied (publickey)`: your GitHub access is not ready. Ask your lead for help with GitHub access.
- `already exists`: you have it already. Go on.

Now pick the version your lead gave you:

```bash
cd ~/tools/bmad-guard && git checkout <bmad-guard version>
```

You should see a line with `HEAD is now at ...`. A long note about "detached HEAD" is normal. Ignore it.

## Step 4. Get the project

```bash
git clone <project link> ~/Projects/<project folder name>
```

```bash
cd ~/Projects/<project folder name>
```

From now on, the terminal is "inside" the project folder.

## Step 5. Turn on the guards in the project (once per project)

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project .
```

You should see some lines, and `done` at the end. (Do not forget the `.` at the end of the command. It means "this
folder".)

Now check it:

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project . --check
```

You should see `up to date`. A line that starts with `note` about credentials is fine for now: step 6 fixes it.

- `NOT up to date`, or an error: send a screenshot to your lead.

## Step 6. Connect to the team dashboard (once per computer)

Have the share from IT open. Run (replace both placeholders):

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --credentials --endpoint <collector URL> --user <your developer id>
```

It asks:

```text
Ingest key (hidden):
```

1. Copy your **key** from the password manager.
2. Paste it into the terminal. **Nothing appears on screen. This is normal.** It hides the key on purpose.
3. Press **Enter**.

You should see a line with the file name, and `done` at the end.

- `endpoint must use https`: the URL is wrong. Check it with IT.
- `conflict ... use --force to replace it`: you set this up before with other values. If the new values are right,
  run the same command again and add ` --force` at the end.
- Pasted the wrong key? Run the same command again with ` --force` at the end.

You do this only **once per computer**. It works for every project.

## Step 7. Start Claude

Still in the project folder:

```bash
claude
```

- **Good:** Claude starts and there is **no** `[tool-guard]` warning at the top.
- **Warning `[tool-guard] ... SETUP_INCOMPLETE`:** step 5 did not finish. Do step 5 again.
- **Warning about HTTP 401:** your developer id or key is wrong. Ask IT.

You are done. Next, read the [BA / PM guide](ba-pm.md) to learn how approvals work.

---

## Every day after this

1. Open the terminal.
2. Go to the project and get the latest changes:

   ```bash
   cd ~/Projects/<project folder name> && git pull
   ```

3. Start Claude:

   ```bash
   claude
   ```

## When the lead says "new bmad-guard version"

```bash
cd ~/tools/bmad-guard && git fetch --tags && git checkout <new version>
```

```bash
cd ~/Projects/<project folder name> && git pull
```

```bash
python3 ~/tools/bmad-guard/scripts/setup_guard.py --project . --check
```

It should say `up to date`. If it says `NOT up to date`, tell your lead. (The lead updates the project files. You do not
commit them.)

## When IT gives you a new key

Run the step 6 command again, with ` --force` at the end. Paste the new key.

## Rules to keep

- Never paste your key into Claude, a document, email or chat.
- Never use real patient or customer personal data, not even to test. Use clear fakes.
- When Claude shows a **block** with a code (for example `GATE_READY_OPEN_QUESTIONS`), do not ask Claude to "find a way
  around it". Look up the code in the [BA / PM guide](ba-pm.md), or ask your lead.
- Approvals: type the answers to Warden **yourself**. Claude never answers them for you.

## Problems

| What you see | What to do |
|---|---|
| `command not found: python3` or `claude` | The tool is not installed. Ask IT. |
| `Python 3.9` | Too old. Ask IT for Python 3.10 or newer. |
| `Permission denied (publickey)` | GitHub access is not ready. Ask your lead. |
| `No such file or directory` | You are in the wrong folder. Run `cd ~/Projects/<project folder name>` and try again. |
| `[tool-guard]` warning when Claude starts | Do step 5 again. |
| HTTP 401 warning | Wrong id or key. Ask IT to check, then do step 6 again with ` --force`. |
| Anything else | Send a screenshot to your lead. **Hide your key** if it is on the screen. |
