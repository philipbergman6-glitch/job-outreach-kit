# The 15-minute start

A first shortlist of real jobs from three things: the CV, the titles wanted and where. Everything else in session 1 of [`ONBOARDING.md`](../ONBOARDING.md) waits until a step needs it, and nothing in this start sends, applies or signs in anywhere.

Offer it before step 1 of session 1, recommended for anyone new to the kit: "I can have a first list of jobs for you in about 15 minutes, from your CV, the job titles you want and where. The rest of the setup comes later, only when it is needed. Or we do the full first session now, 45 to 60 minutes." Yes → write `Start: 15-minute` in `profile/onboarding.md` and run the steps below; each ends like an onboarding step, with `Step N done (15-minute)` and the date. No → session 1 as written.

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

As onboarding step 4, with less: `name`, `email`, `phone`, `location` and `links` from the CV, `cvs` with the one CV (`use_when`: `default`), and one `portfolio` entry per hook from step 3 (`link` null, `shareable` false, `what` and `proof` from the CV). No `watch` yet (step 9 starts it with the wish list); `accounts` refuses every signed-in use. Then `python3 scripts/tracker.py init`.

**Done when** `python3 scripts/validate.py --check-profile` prints `PROFILE OK` and the four tracker files exist.

## 5. First look (5 minutes)

Run [`flow/find-jobs.md`](find-jobs.md) in its **first look** size: one web search per target title in their place, at most five searches, postings from the last 30 days; a result on a board `jobs.py` reads → read that board with `jobs.py list` instead. Read at most 12 postings in full, scored against the CV and step 3's hooks; stop once 5 are kept. Write the triage file as usual; `triage.py check` must pass.

Show the A and B rows, then say in two sentences: these jobs are saved, and when they want to apply to one, or want more and better-matched jobs, they say "continue onboarding": that runs the setup a first application needs (session 2, with the quick start offered), starting with what this start left out. Then record their verdicts as find-jobs step 6 says.

**Done when** a triage file passes `python3 scripts/triage.py check` and the owner has seen it. Write `Step 5 done (15-minute)`.

## What session 2 finishes first

After a 15-minute start, session 2 opens with what session 1 would have asked, each in one round: "Companies" (onboarding step 3, item 5, with the wish-list boards and a `watch` as step 4 describes), the reality check into "Market check", and the full step-3 answers for "Targets", "Where" and "Deal-breakers". Then session 2 runs as written. The deferred capability rows are tested where step 1 above says.
