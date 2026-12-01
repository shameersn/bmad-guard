# Setup guide for IT admins and DevOps

| | |
|---|---|
| Ticket | GUARD-3 (pilot pack) |
| For | The IT admin or DevOps person who runs the event collector and gives people their keys |
| Time | About 30 minutes the first time. About 2 minutes for each new person. |
| Other guides | [Lead / architect setup](setup-lead.md), [BA first-time setup](setup-ba.md) |
| Full details | [Collector README](../../deploy/collector/README.md), [hosting plan](../../deploy/collector/HOSTING.md), [managed settings rollout](../managed-settings-rollout.md) |

## What you set up

```text
Laptops (guards + Claude Code)  --HTTPS + key-->  Collector (port 4318)  -->  ClickHouse  -->  Grafana (dashboards)
```

- Every laptop sends **guard events** to one **collector**.
- The collector checks the person's **key**. It writes the person's **developer id** on every event. A laptop cannot fake it.
- Events hold no prompt text, no file content and no email.
- Events are kept 180 days.

You have three jobs:

| Part | What | Needed? |
|---|---|---|
| A | Start the collector stack | Yes, once |
| B | Create, change and remove people's keys | Yes, for each person |
| C | Machine install and managed settings (Claude Code's own telemetry, locked hooks) | Optional. **Not yet tested on a real machine.** |

## Words used here

| Word | Meaning |
|---|---|
| **Developer id** | A short name for one person, for example `asha.k`. It shows in the dashboards. |
| **Key** | A secret password for that one person. It is shown **once**, when you create it. |
| **Collector URL** | The address laptops send to, for example `https://guard-events.example.com`. No path at the end. |
| **Project name** | A label the Architect/lead sets inside each project. **You do not create it**, and it does not need to match anything here. |

**One key per person.** Never give one key to a whole team. With a shared key every event shows the same person, and you
cannot block one person without blocking everyone.

---

## Part A: start the collector (once)

### A1. Check what you need

| You need | Check with |
|---|---|
| Docker with Compose v2.20 or newer | `docker compose version` |
| Python 3.10 or newer | `python3 --version` |
| git | `git --version` |
| Read access to the bmad-guard repo | Ask the Architect/lead |
| A place in the company password manager | For the stack passwords and the key list |

### A2. Get the code on the server

```bash
git clone git@github.com:shameersn/bmad-guard.git ~/bmad-guard
```

```bash
cd ~/bmad-guard && git checkout <pilot tag>
```

- `<pilot tag>` is the version the Architect/lead gives you, for example `pilot-1`. Do not use `main`.

### A3. Create the stack passwords

```bash
cd ~/bmad-guard/deploy/collector && python3 keys.py init
```

- This creates `secrets.local.ini` (random passwords) and an empty key file `local/devkeys.htpasswd`.
- It never overwrites them if they already exist.
- Copy the content of `secrets.local.ini` into the password manager now.
- **Never commit** `secrets.local.ini` or `local/`. They are git-ignored. Keep it that way.

### A4. Start the stack

```bash
docker compose up -d
```

```bash
docker compose ps
```

- Wait until `clickhouse` shows `healthy`. The first start takes about a minute.
- Open Grafana: <http://127.0.0.1:3000>. User `admin`. Password: `GRAFANA_ADMIN_PASSWORD` from `secrets.local.ini`.

### A5. Test the stack

```bash
python3 run_live_tests.py
```

- All tests must pass. The test makes two fake users and removes them at the end.
- If a test fails, stop. Send the output to the Architect/lead.

### A6. Give the collector an address the team can reach

**Read this carefully.** The stack binds every port to `127.0.0.1`. As it is, only the server itself can send to it.
After deployment you must give the team **one address**: a **domain / subdomain** (recommended) or the server's
**public IP**. That address becomes the **collector URL** you send to every person in Part B.

**Rules for both options:**

- The address **must use HTTPS**. Laptops refuse a plain `http://` URL (`endpoint must use https`), unless it is
  `127.0.0.1` or `localhost`.
- The certificate must be trusted by a normal laptop (a public CA such as Let's Encrypt, or your company CA that IT
  installs on every laptop). The sender checks the certificate. A self-signed certificate is refused.
- Put an HTTPS **reverse proxy** on the server (Caddy, nginx with certbot, or a cloud load balancer). It listens on
  port **443** and forwards to `127.0.0.1:4318`. Do **not** change the `127.0.0.1` bindings in `stack.yml`.
- Open port **443 only** in the firewall. Never open `4318`, `8123` (ClickHouse) or `3000` (Grafana) to the network.
- If you can, allow 443 only from the office or VPN IP ranges. With an open port, the only protection is each
  person's key. The [hosting plan](../../deploy/collector/HOSTING.md) prefers VPN only.

#### Option 1: domain or subdomain (recommended)

1. In DNS, add an `A` record, for example `guard-events.<company domain>`, pointing to the server's public IP.
2. Install the reverse proxy. Example for Caddy (it gets a free Let's Encrypt certificate by itself). File
   `/etc/caddy/Caddyfile`:

   ```text
   guard-events.example.com {
       reverse_proxy 127.0.0.1:4318
   }
   ```

   This example is not tested in this repo. nginx or a cloud load balancer work the same way: HTTPS on 443, forward to
   `127.0.0.1:4318`.

3. Open port 443 (and port 80 if Caddy or certbot needs it to get the certificate).
4. **Collector URL:** `https://guard-events.example.com` (no path, no port).

#### Option 2: public IP only (no domain)

Use this only if you cannot get a domain name.

1. You still need HTTPS on the IP address, with a certificate a laptop trusts. Many certificate providers do not issue
   certificates for a bare IP. Your company CA can, if IT installs it on every laptop.
2. Set up the reverse proxy as in Option 1, with that certificate.
3. **Collector URL:** `https://<public IP>` (no path, no port).

I'm not sure how hard Option 2 is for your provider. If you get stuck on the certificate, use Option 1.

#### Check the address from a laptop

```bash
curl -sS -o /dev/null -w '%{http_code}\n' -X POST https://<your address>/v1/logs
```

- `401` means the address works: it reached the collector, which wants a key. Good.
- A certificate error, a timeout, `502` or `000` means it does not work yet. Check DNS, the proxy, the firewall and the
  certificate.

#### Pilot on one machine only

No proxy needed. The collector URL is `http://127.0.0.1:4318`. Only people working on that same machine can send.

#### Grafana stays private

Do not publish Grafana. Open it through an SSH tunnel from your laptop, then go to <http://127.0.0.1:3000>:

```bash
ssh -L 3000:127.0.0.1:3000 <you>@<server>
```

Write down the final **collector URL**. You send it to every person in Part B.

### A7. Turn on backups

```bash
./backup.sh backup
```

```bash
./backup.sh verify guard-<time>.zip
```

- Run `./backup.sh backup` every day (cron or launchd). Copy the file off the machine (`./backup.sh copy`).
- Run `verify` after the first backup and then every month.
- Also keep a copy of `local/devkeys.htpasswd` in the password manager. Backups do not include it.

---

## Part B: manage people (each person)

Run every command in this part from `~/bmad-guard/deploy/collector`.

### B1. Pick the developer id

- Lower-case letters, digits, `.`, `_` or `-`. 2 to 64 characters. No spaces. **No `@`.**
- Use one pattern for everyone. Two good choices:
  - `firstname.l`, for example `asha.k`
  - the **part of the org email before the `@`**, for example `asha.k@company.com` → `asha.k`
- The full email address does not work: `keys.py` refuses the `@`.
- One id per person. The same id works for all projects.
- The id shows in the dashboards, so everyone with Grafana access can see who did what.

### B2. Create the key

```bash
python3 keys.py add <developer id>
```

- It prints the key **once**. Copy it straight into a one-time share in the password manager.
- If you lose it before you share it, run `rotate` (B5) to make a new one.
- Only a hash is saved on the server. Nobody can read the key back later.

### B3. Reload the collector

```bash
docker compose restart otelcol
```

The collector reads the key file only when it starts. Without this step the new key gets an error (HTTP 401).

### B4. Send three things to the person

Send them as **one one-time share** in the password manager, to that person only:

1. Their **developer id** (for example `asha.k`)
2. Their **key**
3. The **collector URL** (from A6)

- **Never** by email, chat, ticket or a shared document.
- Tell them to follow the [BA first-time setup](setup-ba.md) guide (or the [lead guide](setup-lead.md) if they set up the project).
- Keep a list of "developer id → person" in the password manager. Do not put the keys in it.

### B5. Someone lost their key, or it may have leaked

```bash
python3 keys.py rotate <developer id>
```

```bash
docker compose restart otelcol
```

- Same id, new key. The person's history stays together.
- After the restart the old key stops working.
- Share the new key as in B4. The person runs their setup again with `--force` (see the BA guide, "My key changed").
- Their events wait on their laptop until then. Nothing is lost.

### B6. Someone leaves the project

```bash
python3 keys.py remove <developer id>
```

```bash
docker compose restart otelcol
```

Old events stay (they are the audit trail). New events from that key are refused.

### B7. Check that a person's events arrive

- Ask the person to start Claude Code in their project once.
- In Grafana, open the **Guard events** dashboard. Look for their developer id in the panel "Guard events per user and
  verdict".
- Nothing after 10 minutes? See "Problems" at the end.

---

## Part C: machine install and managed settings (optional)

**Status: built and tested in temp folders only. Not yet run on a real machine.** Do it on **one** pilot machine first,
with the full test list in [managed-settings-rollout.md](../managed-settings-rollout.md).

### What it gives you

- Claude Code's **own** telemetry (sessions, tokens, cost, tool decisions) goes to the same collector. Without this,
  only guard events arrive.
- The guard hooks are locked. A developer cannot switch them off.

### What it costs

- `allowManagedHooksOnly` also switches off people's **personal** Claude Code hooks and plugin hooks. Tell them first.
- `python3` 3.10 or newer must be on every user's `PATH`. Otherwise every tool call in a guarded project is blocked.
- Claude Code 2.1.295 or newer on every machine.

### Steps (macOS and Linux, as root)

1. Install the machine folder **first**:

   ```bash
   python3 scripts/install_machine.py --dry-run
   ```

   ```bash
   python3 scripts/install_machine.py
   ```

   ```bash
   python3 scripts/install_machine.py --check
   ```

   `--check` must exit 0. Run it again as a normal user: it must also exit 0.

2. Copy the template for the OS to the managed file path:

   | OS | Template | Managed file |
   |---|---|---|
   | macOS | `module/managed-settings/managed-settings.macos.json` | `/Library/Application Support/ClaudeCode/managed-settings.json` |
   | Linux | `module/managed-settings/managed-settings.linux.json` | `/etc/claude-code/managed-settings.json` |

3. In the copied file, replace `https://REPLACE-WITH-COLLECTOR-HOST` with the collector URL. Left as it is, telemetry
   fails without any message.

4. Check the JSON. A broken file stops Claude Code from starting.

   ```bash
   python3 -m json.tool managed-settings.json
   ```

5. On the machine, start Claude Code and run `/status`. It must show `Enterprise managed settings (file)`.

- **No key goes in the managed file.** Each person's key stays in their own credential file (Part B, step B4).
- **Remove in this order:** first the managed file, then `install_machine.py --uninstall`. The other order blocks
  every tool call.

---

## Problems

| What you see | Likely cause | Fix |
|---|---|---|
| The person sees HTTP 401 | Wrong id or key, or you forgot `docker compose restart otelcol` | Check the id. Restart the collector. If still 401, rotate (B5). |
| `keys.py` says it cannot run docker | Docker is not running | Start Docker. `keys.py` uses Docker to make the hash. |
| `clickhouse` is not `healthy` | First start, or a bad password file | Wait one minute. Then `docker compose logs clickhouse`. |
| No events for a person | They did not run the credentials step, or their laptop cannot reach the URL | Ask them to run `setup_guard.py --project . --check` and send you the output. |
| `endpoint must use https` on a laptop | The URL starts with `http://` and is not localhost | Give an `https://` URL (A6). |
| You changed a password in `secrets.local.ini` and now things fail | The database keeps the old password | See the [collector README](../../deploy/collector/README.md), "Start". |

Anything else: send the output (never a key or password) to the Architect/lead.
