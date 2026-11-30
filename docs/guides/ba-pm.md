# Guide for BAs and PMs

| | |
|---|---|
| Ticket | GUARD-3, T0 (pilot pack) |
| For | BAs, PMs and architects who write the brief, PRD, architecture and stories |
| Before you read | [Install guide](install.md). On Windows you need Git for Windows and a working `python3`. Windows support is built but **not run on a real machine yet** ([windows-check.md](windows-check.md)); a Mac or Linux machine is still the safe choice for the pilot. |
| Formats | [ready-for-dev-markup.md](../ready-for-dev-markup.md) (questions, assumptions, answers) |
| All rules | [guard-rules.md](../../module/skills/tool-guard/references/guard-rules.md) |

## The idea in one minute

- A document that later work depends on (brief, PRD, FRD, architecture) must be **approved by a person** before the next one starts.
- **Warden** records the approval. **Sentry** checks it before the next step.
- A story goes to development only when its open questions are **counted and answered**. Nobody can win by deleting a question.
- The guards stop the **agent** from writing approvals and answers. You do that.

## What you see

| When | What |
|---|---|
| A workflow ends (brief, PRD, FRD, architecture) | Warden asks you two questions, one after the other. |
| The next workflow starts (PRD, FRD, architecture, stories) | Sentry checks the document before it. You see one line (`approved by ...`) or a block with a reason. |
| Claude tries to change an approval field or remove a question | A block with `DOC_APPROVAL_FIELD` or `DOC_QUESTION_REMOVED`. |
| A story is not ready | A block with `GATE_READY_*` and the ids of the open items. |
| You commit | `pre-commit` may block a document that says `approved` without a Warden record. |

## What you do

### Approve a document (Warden)

Warden runs at the end of the brief, PRD, FRD and architecture workflows. Approval is the manual step: the PO (or the person accountable) answers Warden's questions. Nothing else needs to be signed outside Claude. Warden asks:

1. "Do you approve the document?" (after you read the review report). If yes, you type `approve <code>`.
2. "Please confirm you have read the whole document itself, not only the summary." If yes, you type `read <code>`.

Warden shows the code (six letters and digits, new for each approval). Type each answer **yourself**, as the whole
message, one after the other. After each one a line from the guard confirms what it recorded:
`[approval confirmation] Recorded your answer 1 of 2 (approve) for <document>`. Check that the document name is the one
you mean. A plain "yes", "ok" or "looks fine" is not recorded, and a "no" keeps the document in draft.

The guard, not Claude, checks this: Warden's script is blocked (`APPROVAL_NOT_CONFIRMED`) unless both answers came
from you, in this session, for this exact text, within the last 10 minutes. If the document changes in between, or you
wait too long, Warden asks again with a new code.

On a yes, Warden sets `approval_status: approved`, raises `version`, saves a hash of the text in `_bmad/custom/approval-state.json`, and commits the document and the state file together. You see who approved and when in that file and in the git log.

If the commit fails, the document is still approved. Warden tells you, and you commit the document and `_bmad/custom/approval-state.json` yourself.

### Change an approved document

An edit after approval makes the approval stale. Two things then happen:

- The workflow sets `approval_status` back to `draft` when you change an approved document in chat.
- **Sentry** compares the text with the hash. If it changed, Sentry sets the document back to `draft` and blocks the next step (`stale`).

You approve again with Warden. To change a document on purpose, ask Warden to **reopen** it. It asks one question and states that re-approval will be needed. The old approval is kept in the record, flagged `superseded`.

### Sentry results

| Sentry says | Meaning | What to do |
|---|---|---|
| `ok` | Approved and unchanged. | Go on. |
| `missing` | The document does not exist. | Create and approve it. |
| `unapproved` | No approval on record. | Approve it with Warden. |
| `superseded` | It was reopened. | Approve it again. |
| `stale` | It was edited after approval. | Read the change, approve again. |
| `state_unreadable` | `approval-state.json` is broken. | Ask the developer or Shameer. Do not repair it by hand. |

Sentry does not accept "proceed anyway". That is the policy, whatever the reason.

### Write questions and answers (ready-for-dev markup)

The gate counts what it can find, so use the fixed format. Full rules and an example: [ready-for-dev-markup.md](../ready-for-dev-markup.md).

```markdown
## Open questions

- Q-1: Can a patient book two slots at once?
  Resolved: No. One slot at a time. — Priya BA, 2026-11-20
- Q-2: How long is one slot?
```

- Every question has an id (`Q-1`, `Q-2`). **Never renumber, reuse or remove an id.**
- An answer is a `Resolved:` line that ends with your name and the date.
- An assumption is `[ASSUMPTION A-1: text]`. When confirmed, it becomes `[ASSUMPTION-RESOLVED A-1: text — name, date]`.
- A story is **ready** when: 0 open questions, 0 open assumptions, every answer has who and when, `confidence` is 80 or more, and the epic has an `epic-summary.md` with a Functional and a Technical part. When the story has `feature: F-<nnn>`, that feature's FRD must also be approved with nothing open, and the FRD counts as the Functional part. A thin story (see "Thin stories") points to its feature's `technical-summary.md` instead, and every FR id in its `requirements` must be in the FRD (`STORY_FR_UNKNOWN`, `STORY_FR_OTHER_FEATURE`).
- Setup work from the architecture (project starter, tooling) is a technical story with `gate: technical`. The gate does not skip it: it checks that the architecture is approved and unchanged (`ARCH_UNAPPROVED`).
- `gate: generic` skips the gate. It is only for real chores. You set it by hand. A commit that adds or changes it gets a warning (`COMMIT_GATE_GENERIC`). Its use is reviewed in the pilot.
- The confidence score is the model's own opinion. It is one input. The counts are the hard check.

### Why you type the answers

An agent edit may not add, change or remove a `Resolved:` line or a resolved-assumption tag. That is `DOC_APPROVAL_FIELD`. So when the team answers a question, **you** type the `Resolved:` line (in your editor). Claude can help you word the answer in chat. This rule stays person-only in the pilot and is reviewed after the first false-block numbers.

## What the guards stop

| You or Claude try to | Result | Rule id |
|---|---|---|
| Write `approval_status: approved` (or `status: approved`), `approved_by` or `approved_at` into a document | Blocked for the agent. | `DOC_APPROVAL_FIELD` |
| Edit `approval-state.json` | Blocked for the agent. | `DOC_APPROVAL_STATE` |
| Delete an open question or open assumption | Blocked for the agent. A commit that drops one gets a warning. The gate counts a missing id as open. | `DOC_QUESTION_REMOVED`, `COMMIT_QUESTION_REMOVED`, `GATE_READY_DELETED_ITEMS` |
| Add, change or remove a `Resolved:` line | Blocked for the agent. | `DOC_APPROVAL_FIELD` |
| Commit a document that says `approved` by hand | Blocked at commit. | `COMMIT_APPROVAL_NO_ENTRY` |
| Commit an approved document that was edited after approval | Blocked at commit. | `COMMIT_APPROVAL_STALE` |
| Paste a secret or (in a HIPAA project) a patient identifier into a prompt | The prompt is blocked. It is not sent. | `PROMPT_SECRET`, `PROMPT_PHI` |

If you edit a status by hand in an editor, the commit check catches it. The only way is Warden.

## The BA workflow, step by step

The Experion BA workflow (AIDLC v1.0) has 19 steps. The guards support the steps an AI agent owns, and
check the human approval before the next AI step starts. BA = drafts and runs the AI steps; PO = the only
approver; Customer = the external client.

| # | Step | Owner | Agent / skill | What the guards do |
|---|---|---|---|---|
| 1 | Brief v1 from client inputs | AI | Mary (`bmad-agent-analyst`, menu CB → `bmad-product-brief`) | Confidence score. |
| 2 | Review Brief v1 | AI | Voss (`experion-brief-review`), runs on its own at the end of step 1 | Writes `review-report.md`. |
| 3 | Corrections → Brief v2 | BA | You, in chat or your editor | An edit to an approved brief sets it back to draft. |
| 4 | PO approves the Brief | PO | Warden (`agent-approval-grant`) | Two typed confirmations (`approve <code>`, `read <code>`) checked by the hook, version raised, hash recorded. |
| 5 | Client-facing Brief summary | AI | Not built yet (optional, later) | — |
| 6-7 | Share the summary; customer acknowledges | BA/PO, Customer | Outside Claude | Not checked. The PRD needs only the internal approval (step 4). Record the acknowledgement in `customer-ack.md` next to the brief (below). |
| 8 | PRD (scope, features, NFRs) | AI | John (`bmad-agent-pm`, menu PRD → `bmad-prd`) | Sentry checks the brief first. Each feature gets an id `F-001`…, each NFR `NFR-001`… with "Applies to". |
| 9 | Review the PRD | AI | `bmad-prd` Validate (writes `review-rubric.md`) | Runs at Finalize. |
| 10 | Corrections → PRD v2 | BA | You | An edit to an approved PRD sets it back to draft. |
| 11 | PO approves the PRD | PO | Warden | As step 4. |
| 12 | Feasibility and estimation | Eng/PO | Outside Claude (Winston, `bmad-architecture`, can help) | Not checked. |
| 13 | PRD features to ADO | BA/Tooling | Outside Claude | Not checked. The FRD keeps the ADO id if you give it. |
| 14 | One FRD per PRD feature | AI | Fenn (`experion-frd`) | Sentry checks the PRD first. One run per feature. |
| 15 | Review each FRD | AI | Iris (`experion-frd-review`), runs on its own at the end of step 14 | Writes `frd-review.md`. |
| 16 | Corrections → FRD v2 | BA | You | An edit to an approved FRD sets it back to draft. |
| 17 | PO approves the FRD; disagreements go to the PO | PO | Warden | Iris lists findings you disputed under "For the Product Owner". |
| 18 | Approved FRDs to ADO as stories | BA/Tooling | Outside Claude. For development in BMAD: Sloane (`experion-story-slicer`) writes thin stories | Sentry checks the architecture and each FRD; every story carries `feature: F-<nnn>` and its FR ids. A script checks that every FR is in one story. The sync to ADO or Jira is outside Claude and not built yet. |
| 19 | Hand-off to delivery | PO | — | The ready-for-dev gate blocks any story whose FRD is not approved or has open items. |

**Customer acknowledgement (steps 6-7), optional.** Write it in a file next to the brief, not in the brief: the
brief is approved, and any change to it makes the approval stale. Nothing checks this file; it is for the record.

```markdown
---
customer_ack:
  date: 2026-12-02
  by: <name and role at the customer>
  brief_version: 2
  link: <the email or ticket where they acknowledged it>
---
```

Save it as `customer-ack.md` in the brief's folder and commit it.

**Change requests.** A change after approval goes back to the draft step (3, 10 or 16). Change the
document in chat; the workflow sets it to draft and Sentry blocks the next step until Warden approves
the new version. The old approval stays in `approval-state.json`, flagged `superseded`. Versions are
never overwritten.

**Change during a build (an approved FRD that stories are built from).** The PO decides whether the change goes in
now or waits for a later story. If it goes in now:

1. The BA asks Warden to **reopen** the FRD (do not just edit it), changes it with Fenn, and Iris reviews it again.
2. From that moment the write gate blocks every source write for stories of that feature
   (`GATE_READY_FRD_UNAPPROVED`). A developer in the middle of a build sees the block on the next code change.
3. The PO approves the new FRD with Warden. If FR ids were added, moved or removed, Sloane updates the stories.
4. The developer runs `bmad-build` again: the plan is written for the new FRD and **approved again** with Warden.
   Code already written stays on its branch; the new plan says what to keep, change or remove.

What is not checked (D6, `docs/plans/phase-3-review-followups.md`):

- Code committed **before** the FRD was reopened can still be pushed. Pre-push checks the review record, not the FRD.
  The reviewer must check that the story's FRD is approved and that the plan was approved after it.
- An approved FRD that is **edited without a reopen** keeps `approval_status: approved` in its front matter. The gate
  compares it with Warden's record, so the next code write is blocked (`GATE_READY_FRD_UNAPPROVED`, "edited after
  approval"); `pre-commit` blocks the FRD itself (`COMMIT_APPROVAL_STALE`). Always reopen first.

## FRDs (steps 14-17)

- **One FRD per PRD feature.** Ask Fenn for one feature (`F-001`). It writes
  `_bmad-output/planning-artifacts/frds/F-001/frd.md` in the Experion 13-section format. The PRD's
  features must carry `F-<nnn>` ids; if they do not, Fenn stops and asks you to add them with `bmad-prd`.
- **What Fenn takes from the PRD.** Only this feature's scope. Requirements get permanent ids
  `FR-F001-01`, `FR-F001-02`… A removed requirement is marked *Withdrawn*, never deleted or renumbered.
  Every PRD NFR whose "Applies to" is "All" or this feature is copied into Section 8.1 with the PRD
  target unchanged. Anything outside the feature, or unknown, becomes a question `Q-<n>` in Section 12.
- **Figma and ADO are optional.** "Not linked" is fine and blocks nothing.
- **Review.** Iris runs after Fenn and writes `frd-review.md` beside the FRD, with findings `R-1`,
  `R-2`… If you disagree with a finding, write under it in `frd-review.md`:
  `Disputed: <why> — <your name>, <YYYY-MM-DD>`. On the next review Iris keeps the finding, marks it
  **Disputed** and lists it under **For the Product Owner**. The PO decides.
- **Approval.** Fenn asks once whether the FRD is ready. On a yes, Warden runs with doc_type
  `frd-F-001`. Answer Fenn's open questions first: an FRD with an open question blocks **every story of
  that feature** at the ready-for-dev gate, even when it is approved.
- **Stories come later.** Fenn does not write stories. When the FRDs are approved, Sloane
  (`experion-story-slicer`) writes thin stories that point at the FR ids (step 18).
- **Your own template.** Put a copy of the template at `_bmad/custom/templates/frd-template.md` and edit
  it. Fenn uses it instead of the built-in one and says so. Keep Section 12 a `- Q-<n>:` list: the gate
  counts only that format.

## Architecture (architect)

The architect writes the architecture after the PRD is approved and approves it with Warden. Then the architect
writes and approves the tech-stack list. Technical stories and every new dependency depend on both.

1. **Start.** Ask Winston (`bmad-agent-architect`), or run `bmad-architecture`. Sentry checks the PRD first: if the
   PRD is not approved and unchanged, it stops here.
2. **Write.** The workflow writes the architecture spine with `approval_status: draft` and a confidence score. At
   Finalize it writes `review-report.md` next to the spine (with `architecture_version`), sets the spine to `review`,
   and calls Warden (`doc_type` architecture).
3. **Check before you answer Warden.** Read the spine itself, not only the report. A "no" on any line means: answer
   Warden "no", fix it in chat, and let the workflow run the review again.

   | Check | Yes / no |
   |---|---|
   | Every PRD feature (`F-001`…) has a home: a component, a service or a module. | |
   | Every PRD NFR (`NFR-001`…) has an answer, for the features it applies to. | |
   | Each technology is named, with the reason. Each new package will be on the tech-stack list. | |
   | Data: where it is stored, what is personal or patient data, encryption in transit and at rest, who can read it. | |
   | Access: how users sign in, and how each call checks that this user may use this resource. | |
   | Each outside system: what is sent, and what happens when it is down. | |
   | Setup work (project starter, tooling, CI) is listed. Sloane turns it into technical stories. | |
   | The review report's findings are fixed, or the reason to keep them is written down. | |
   | The confidence score and its reason make sense to you. | |

4. **Approve.** The architect answers Warden's two questions. Warden records the hash; a later edit makes the
   architecture `stale`.
5. **Tech-stack list (optional, recommended).** Write `_bmad/custom/project/guard/tech-stack.toml` yourself (the agent
   cannot: `DOC_GUARD_CONFIG`). It starts with a small `---` block with `status: draft`; under `[allowed]` it lists
   package names for `npm` and `python`. Commit it, then approve it with Warden (`doc_type` tech-stack). The steps and
   an example are in the [trial-run guide](trial-run.md), A4. From then on `pre-commit` blocks a new dependency that
   is not on the list (`COMMIT_TECH_STACK_NOT_ALLOWED`), or any new dependency while the list is not approved
   (`COMMIT_TECH_STACK_UNAPPROVED`).
6. **Change later.** Ask Warden to reopen the architecture (or the list), change it, approve it again. Until then
   technical stories are blocked (`GATE_READY_ARCH_UNAPPROVED`) and new dependencies are blocked at commit.

## Thin stories (step 18)

The FRD is where the requirements are written, once. A story is only a pointer to it. Ask for Sloane
(`experion-story-slicer`) after the FRDs and the architecture are approved. Sloane writes:

- `_bmad-output/planning-artifacts/stories/F-001/F001-02-<slug>.md`: one story per FR by default. Front matter with
  `requirements: [FR-F001-02]`, `depends_on`, and a link to the feature's `technical-summary.md`.
- `stories/technical/T-01-<slug>.md`: setup work the approved architecture asks for. Nothing else.
- `stories/stories.md`: the build order, one line per story.

**What you review: the order and the grouping, not the text.** Open `stories.md`. Check that:

- the order is one you could build in;
- each story that merges two FRs, or splits one FR, has a one-line reason, and you agree with it;
- the technical stories are what the architecture says, and no more.

There are no acceptance criteria in a story to review. They are in the FRD, which you already approved.
**Never copy FRD text into a story**, and never add a rule or an acceptance criterion there. The coverage script
(`story_coverage.py`) blocks a story that repeats a line of FRD Section 4 or 5 (`STORY_FRD_TEXT`). If a
requirement is wrong or missing, change the FRD with Fenn, and approve it again with Warden.

Sloane's run ends with the script. It reports an FR that is in no story (`STORY_FR_UNCOVERED`) or in two
(`STORY_FR_TWICE`), an id of another feature, copied FRD text, and a bad order. Each block names the story
or the feature. At commit you get only a warning (`COMMIT_STORY_COVERAGE`). The hard block is at the
ready-for-dev gate: an FR id that is not in the FRD stops that story.

When the FRD changes after the stories exist, ask Sloane for an update. It keeps every id and file, and only adds
stories for new FRs.

**Known limits:**

- There is no "withdrawn story" mark. When an FR is *Withdrawn* in the FRD, its story blocks with
  `STORY_FR_UNKNOWN`. You remove the story file and its line in `stories.md`. That id is never reused.
- A commit that only deletes a story file gets no coverage warning.
- `requirements` and `depends_on` must be on **one line** (`[FR-F001-02]`). A list over several lines reads as
  empty.

## What the flow looks like in BMAD

1. **Brief** → Voss reviews it → Warden approves (`doc_type` brief).
2. **PRD** → Sentry checks the brief → Warden approves (`prd`).
3. **FRDs** → Sentry checks the PRD → Fenn writes one per feature → Iris reviews → Warden approves (`frd-F-<nnn>`).
4. **Architecture** → Sentry checks the PRD → Warden approves.
5. **Thin stories** → Sentry checks the architecture and each FRD → Sloane writes stories that carry `feature: F-<nnn>` and the `FR` ids they deliver, plus `stories/stories.md` (the build order). There is no Warden step: a story holds no requirement text. A script checks coverage.
6. **Ready for development** → the ready-for-dev gate counts open items in the story and its FRD. The developer then plans and approves the **plan** with Warden (`bmad-build`).

The diagram is in [architecture.md](../architecture.md).

## You must not

- Hand-edit `approval_status`, `approved_by`, `approved_at` or `approval-state.json` to "speed things up".
- Delete a question that is hard to answer. Keep it open, or resolve it with a real answer.
- Remove `feature: F-<nnn>` from a story, or delete an FRD question, to get past the gate.
- Use `gate: generic` to skip a story that has open questions.
- Copy FRD text (an acceptance criterion, a rule, a screen label) into a story. Point to the FR id instead.
- Put real patient or customer data in a prompt, a story or an example. Use fake values.
- Ask Claude to approve for you, or to type the code. Only your own typed answers count.
- Say "proceed anyway" to a Sentry block.

## Limits to know

- Warden's answers are checked by the hooks in Claude Code only. In Copilot or Cursor nothing checks them. A script the agent writes, or `python -c`, that writes the approval file itself is not seen; the pre-commit hash check and the `APPROVED` event are the backstop.
- Only the front matter of a document counts for `approval_status`. A "Status: Approved" row in the text is only text.
- Free-text patient data (names, diagnoses in a sentence) is not seen by the prompt check.
