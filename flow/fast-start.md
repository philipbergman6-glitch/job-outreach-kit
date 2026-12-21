# The 15-minute start

The easy way through the whole onboarding: a first shortlist in 15 minutes, then the rest of the setup in add-ons of a few minutes each, each offered at the moment it is first needed. The owner never meets a long setup session or a choice between setups.

A first shortlist of real jobs from three things: the CV, the titles wanted and where. Everything else in session 1 of [`ONBOARDING.md`](../ONBOARDING.md) waits until a step needs it, and nothing in this start sends, applies or signs in anywhere.

It is how every new owner starts. Tell them before step 1: "I can have a first list of jobs for you in about 15 minutes, from your CV, the job titles you want and where. The rest of the setup comes in short steps, each when it is needed." Write `Start: 15-minute` in `profile/onboarding.md` and run the steps below; each ends like an onboarding step, with `Step N done (15-minute)` and the date. Session 1 as written runs only when the owner asks for the whole setup in one go.

## 1. Check the basics (2 minutes)

Test only four rows of [`flow/tools.md`](tools.md): Run commands (with its internet proof, `jobs.py list greenhouse:anthropic --days 30`), Read and write files here, Web search and Fetch a page. Write the other rows in `profile/onboarding.md` → "Capabilities" as `deferred`; each is tested where it is first needed: Print a PDF at onboarding step 6 (CV fit), Check a mail server at step 8, Drive a browser before the first application (step 10, or [`flow/apply.md`](apply.md) when the owner applies earlier). Say nothing to the owner about the deferred rows; tell them in one sentence that the basics work.

**Done when** the four rows have a tested yes or no. A failing row takes its fix in `flow/tools.md`, as in step 1.

## 2. Get the CV (3 minutes)

As onboarding step 2: a PDF in `profile/`, its text saved beside it as `.txt`. Read back a five-line summary only (name, current or last role, the two roles before it, where they live, email and phone) and ask "Anything wrong or out of date?" Several CVs → take the one they use most now; the others wait for step 6.

**Done when** the owner has confirmed the summary and the CV and its `.txt` are in `profile/`.

## 3. One round of questions (4 minutes)

One round, every answer prefilled from the CV so "yes" accepts it:

```
Round 1 of 1: What you are looking for

1. Titles to search: <two or three titles the CV supports>. Right?
2. Titles to skip: <one, e.g. a level below their current one>, or none. Right?
3. Where: <city from the CV>, hybrid or on-site; also remote? Right?
4. Your strongest proof: <up to three results from the CV, each with its number>. Right?
5. Anything that rules a job out at once (a salary floor, five days on-site, a kind of company)? Or none for now.

Reply "yes" for all, or e.g. "yes, but 3: remote only".
```

A target market in another language → item 1 names the local-language titles too. Missing email or phone in the CV → ask it in the same round, as item 6.

Write the first `profile/brief.md` from [`profile/brief.example.md`](../profile/brief.example.md): "Targets" (titles wanted, to skip, local-language titles; seniority from the CV), "Where" (locations, work mode), "Deal-breakers" (their answer to 5, or `ask when needed`), "Hooks" (one heading per result from 4, with its proof), "Job sources": `public boards and web search (15-minute start)`, "Stretch": `none`. Every other section reads `later (15-minute start)`.

**Done when** those sections have the owner's answers.

## 4. Write the minimum profile (1 minute)

As onboarding step 4, with less: `name`, `email`, `phone`, `location` and `links` from the CV, `cvs` with the one CV (`use_when`: `default`), and one `portfolio` entry per hook from step 3 (`link` null, `shareable` false, `what` and `proof` from the CV). No `watch` yet (the **Your companies** add-on starts it); `accounts` refuses every signed-in use. Then `python3 scripts/tracker.py init`.

**Done when** `python3 scripts/validate.py --check-profile` prints `PROFILE OK` and the four tracker files exist.

## 5. First look (5 minutes)

Run [`flow/find-jobs.md`](find-jobs.md) in its **first look** size: one web search per target title in their place, at most five searches, postings from the last 30 days; a result on a board `jobs.py` reads → read that board with `jobs.py list` instead. Read at most 12 postings in full, scored against the CV and step 3's hooks; stop once 5 are kept. Write the triage file as usual; `triage.py check` must pass.

Show the A and B rows and record their verdicts as find-jobs step 6 says. Then offer the first add-on below, **Your job sites**, in one line, and say in one sentence that the rest of the setup comes in short steps like it, each when it is needed.

**Done when** a triage file passes `python3 scripts/triage.py check` and the owner has seen it. Write `Step 5 done (15-minute)`.

## Then: the add-ons

After the 15-minute start there is no session 2 to schedule and no "full or quick" question. Each add-on below runs the named part of [`ONBOARDING.md`](../ONBOARDING.md) as written, in rounds, and ends by writing its marker in `profile/onboarding.md`. Offer one at a time, in one line with its time, when its trigger comes; an add-on the owner declines is offered again only when its trigger next comes, and never twice in one session. "continue onboarding" runs the next one not done, in the order below.

| Add-on | Trigger | Runs | Time | Marker |
|---|---|---|---|---|
| **Your job sites** | right after the first look | step 7 for the job sites they name (LinkedIn, Jobify360, any board), uses `search_jobs` and `read_people` only, recommended yes; they sign in themselves in the controlled browser. Test "Drive a browser" first. Then one search per target title on each site, scored into the same triage file | 3 to 5 min | `Add-on sites done` |
| **Your companies** | the second search, or when they name a company | step 3 item 5 (wish list, boards) and step 4's `watch`; then step 9 | 5 min | `Add-on companies done`, `Step 9 done` |
| **Ready to apply** | the first time they want to apply | session 2's **Quick start** exactly as `ONBOARDING.md` describes it, with the market check of step 3 in the first round; sending through drafts, B1 recommended (a Gmail app password, made once in about three minutes, so every draft has the CV attached), B2 only when they would rather not make one (a connected mailbox; they drag the CV into each draft). Ends with step 10 on the job they picked | 45 to 60 min, most of it the first application | `Quick start`, `Step 6 done` … `Step 10 done` as there |
| **The rest** | after the first application, then at the first review | the deferred parts session 2's Quick start lists (rest of step 7, step 8 items 2, 3 and 5), one per offer | 3 to 10 min each | as there |

Each deferred capability row of step 1 is tested in the add-on that first needs it: Drive a browser in **Your job sites** (or **Ready to apply** when that comes first), Print a PDF at step 6 item 4, Check a mail server at step 8 item 1.
