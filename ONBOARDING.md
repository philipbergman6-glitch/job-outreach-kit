# Onboarding

Two sessions. **Session 1** (steps 1 to 5, 45 to 60 minutes) ends with real jobs picked for them. **Session 2** (steps 6 to 10, 1.5 to 2.5 hours, or 1 to 1.5 hours as the quick start; any later day, resumable between steps) makes them ready to apply. A career change, two languages or a first-time Python install push both toward the long end. Tell the owner this at the start, and that nothing goes out without their say: session 1 sends nothing; an application goes in only after they see the filled form, and an email leaves only when they open its draft in their own mailbox and press Send (on the script route they can opt into, when they give you the code from their preview page).

Each step ends on its **Done when**; when it holds, append `Step N done` and the date to `profile/onboarding.md`. A later session resumes at the first step without one.

## Interview style

Every question to the owner, here and in every flow, comes in **rounds**. A round is one topic: at most five numbered questions, each with your recommended answer (from the CV, earlier answers or research), worded so "yes" accepts it:

```
Round 1 of 5: Targets

1. Titles you want: Instructional Designer, Learning Experience Designer. Right?
2. Close enough: Training Specialist, L&D Coordinator. Right?
3. Skip: anything with "Sales Trainer". Right?

Reply "yes" for all, or e.g. "yes, but 3: also skip Teacher".
```

The owner answers the whole round in one reply. A question that hangs on another's answer waits for the next round. A vague answer gets one follow-up offering two or three concrete options. Facts are your job: never ask what the CV settles or a search can find. Head each round with its number and the total, so the owner sees the end coming.

# Session 1: first shortlist

Offer the [15-minute start](flow/fast-start.md) first.

## 1. Check what you can do

Test each capability in [`flow/tools.md`](flow/tools.md) (setup installed Python and Node.js when it ran; a failing row takes its fix there), then tell the owner in two or three sentences what is automatic and what they do by hand.

**Done when** every capability row except "Read the owner's mailbox" and "Save mail drafts" (tested in session 2, once step 7 allows `mailbox`) has a tested yes or no in `profile/onboarding.md`, and the owner has heard the result.

## 2. Get the CV

Ask for the CV as a PDF in the kit's `profile` folder: they drag it there in Finder (macOS) or File Explorer (Windows), or tell you where it is and you copy it. Not a PDF yet → walk them through exporting one from Word, Google Docs or Pages, keeping the original beside it for later edits. Only a photo or scan → offer to retype it from the image for them to check.

Read the PDF fully and save its text, line by line, beside it as `<same name>.txt` (`profile/cv.pdf` → `profile/cv.txt`): `validate.py` checks every claim in the messages against it. Jumbled text, or none, means application sites read it the same way: ask for a fresh export from the original. Read back a ten-line summary (name, contact details, current role, past roles with dates, education, languages, links) and ask what is wrong or outdated. Several versions (by language, market or role type) → collect all and ask when each is used.

**Done when** the owner has confirmed the summary, every CV is a readable PDF in `profile/` with its `.txt`, and `profile/onboarding.md` names the original they edit.

## 3. Quick interview

Output: the first `profile/brief.md`, shaped like [`profile/brief.example.md`](profile/brief.example.md); step 6 fills the rest.

1. **Target roles.** Titles they would accept, close enough, and to skip; seniority band; the same titles in each target market's language (an Israeli search needs the Hebrew ones).
2. **Where.** Countries and cities, remote / hybrid / on-site, commute limit, relocation, work authorisation and visa sponsorship per country.
3. **Deal-breakers.** Salary floor (currency, gross, per month or year), contract type, hours, travel, anything that ends the conversation.
4. **Hooks, first pass.** Propose three pieces of work from the CV with a number or visible result; they confirm, swap or add.
5. **Companies.** Size, stage and industries wanted; a wish list; companies or industries ruled out (employers to keep in the dark too). Per wish-list company, `python3 scripts/jobs.py find "<name>"` (or `jobs.py detect <careers link>`); note its board in `brief.md` → "Wish list". A board marked `verify` counts once the company's careers page links to it.

Then the **reality check**, before writing anything down: for the main title and place, what such roles pay (two independent salary sources, the year in the search) and how many postings a quick search finds. Target and CV far apart (a floor above the market, a title two levels up, few such jobs where they live, a career change with no evidence yet) → say so plainly, offer one or two adjustments, let them decide. Record the numbers and sources in `brief.md` → "Market check".

**Done when** Targets, Where, Deal-breakers, Hooks (names), Companies and Market check in `brief.md` have concrete answers the owner has read.

## 4. Write the first profile

Write `profile/profile.json` from [`profile/profile.example.json`](profile/profile.example.json): only what forms and the validator need; reasons stay in `brief.md`. `form_answers`, `accounts` and `languages` wait for session 2 (empty, `accounts` refuses every signed-in use).

- `portfolio`, the catalog of the owner's work: one entry per hook from step 3; an unknown text stays `""` and `shareable` `false` until step 6. Owner on GitHub → `python3 scripts/portfolio.py github <user name>` suggests their public repositories; add only those they confirm are theirs and worth showing. An older profile with a `hooks` list → `python3 scripts/portfolio.py migrate` prints entries from `brief.md` → "Hooks"; fill the gaps with the owner, then replace `hooks`.
- `watch` starts here, so new jobs show up from the next session: the wish-list boards from step 3, `title` from "Targets" (local-language titles too), `location` a pattern of "Where" (with `remote` when they would work remotely), `days` 30. Step 9 adds the other sources.

Then `python3 scripts/tracker.py init`: every session start from now on reads its four tracker files.

**Done when** `python3 scripts/validate.py --check-profile` prints `PROFILE OK` and the four tracker files exist.

## 5. First shortlist

Run [`flow/find-jobs.md`](flow/find-jobs.md) in its **quick** form: the wish-list boards through `scripts/jobs.py` where they allow it, plus one search per target title, at most ten searches. Score against step 3's hook names, "Stretch" none until session 2. Show the A table, then tell them session 2 (a deeper interview so the emails sound like them, their accounts, a first application) starts when they say "continue onboarding". Jobs they pick now wait in the triage file until step 10.

**Done when** a triage file passes `python3 scripts/triage.py check` and the owner has seen it.

# Session 2: ready to apply

`Start: 15-minute` → its last section first. Then ask once, recommending the full setup unless they want their first application today:

- **Full setup:** steps 6 to 10 in order.
- **Quick start:** step 6's rounds before the first application, step 7's `mailbox` question only (drafts, replies and bounces need it), step 8 items 1, 4 and 6, then step 10. Sending: drafts (B1 if they create the app password now, else B2), else C. Deferred: the rest of step 7 (job-site uses stay refused: public pages and checklists instead), step 9 (`brief.md` → "Job sources" reads `public boards and web search (quick start)`, and `watch` holds only the wish-list boards from step 4), and step 8 items 2, 3 and 5. Write `Quick start`, `Step 7 deferred` and `Step 9 deferred` in `profile/onboarding.md`; `Step 10 done` still ends onboarding. After the first application, and again at the first review, offer each deferred step once, in one line ("continue onboarding" runs it).

## 6. Coaching interview

A good career coach's interview, kept to what the first application needs; it fills the rest of `brief.md`. Prefill each round from the CV, the session-1 brief and the shortlist, so most answers are "yes".

### Before the first application

Rounds: 1; 2 only on a career change; 3 as one prefilled table of every entry (a further round only for an entry missing its own part or proof); 4; then 5, 6 and 7 together; then 8.

1. **The story.** Why they are looking now; what they want more and less of. Then write their one-line pitch with them (who they are, the proof, what they want next): it opens every email, and they must be able to say it aloud.
2. **Career change?** Target unlike their past roles → name the transferable skills, the evidence for each and the gap a hiring manager sees first; write now the one sentence that bridges it, and agree whether a work sample would close the gap; in fields hired on samples (instructional design, design, writing, data, engineering) with none → say so, and suggest the smallest that proves the skill.
3. **Hooks, in full.** Per hook: what it was, their own part, the number or visible result, a public link if any, whether it is shareable (may it go to employers?), the words a posting would use for what it proves, the kinds of job it fits. Push for the number; a hook with no proof is cut. Story → `brief.md` → "Hooks"; entry → `profile.json` → `portfolio`; `python3 scripts/portfolio.py check` prints `CATALOG OK`.
4. **CV fit.** Map each requirement recurring in three to five shortlisted postings to a CV line; list the requirements no line meets and the lines that sell nothing here. Propose concrete edits (reorder, reword, add a fact the owner confirms, cut noise); never invent. Offer once the kit's plain layout that application sites read well (`playbooks/cv-template.html`), so tailored CVs later need nothing from them: their CV text in it as `profile/<cv name>.html` (`@page` size `letter` if they live in the US or Canada, else `A4`), printed beside their own export: `python3 scripts/cv.py pdf profile/<cv name>.html profile/<cv name>-kit.pdf`. Recommend it unless their field judges CVs on looks (design, illustration, architecture). Yes → `cv layout: kit` in `profile/onboarding.md`; the edits go into that page. No, or `cv.py pdf` finds no browser → `cv layout: own`, never offered again; they edit their original and export a new PDF. Either way add the PDF to `cvs` (`file`: `profile/<cv name>-kit.pdf` for the kit layout) with its `use_when`, and its `.txt` as in step 2. Postings in two or three kinds of role → one version per kind, at most three, each its own `cvs` entry. Tell the owner each application tailors its own copy from these ([`flow/apply.md`](flow/apply.md) step 0.8), and confirm the original stays where `profile/onboarding.md` says.
5. **Their LinkedIn profile.** Every email links to it. Read it at their public URL (Me → View Profile; the address bar shows `linkedin.com/in/<name>`), or have them paste the text when that page shows you little. Check the headline, current role and dates against the CV, and a photo; list what to fix before the first email.
6. **Current role line.** One sentence on what they do now, and what about their employer stays private. Between jobs → empty, and agree how the story covers the gap.
7. **Off limits.** Facts that stay out of messages (gaps, reasons for leaving, side work, anything under NDA).
8. **Voice and languages.** Each market's message language, formal or relaxed, phrases they would never write. For style, ask for 2 to 3 messages they wrote recently (work email, LinkedIn message, chat), one set per language, rather than a description; paste them into `brief.md` → "Voice" → "Samples" and note sentence length, openings and sign-offs, words they repeat or never use. None to hand → write one short paragraph in two registers and let them pick; one they write on request is the last resort (people write stiffly when tested). More than one language → `languages` (step 8, item 5).
9. **Form answers.** Fill without asking what the CV and session 1 settle (work authorisation and sponsorship from "Where", the salary floor from "Deal-breakers"). The other `form_answers` keys of `profile/profile.example.json`, and the phone format forms want, start as `ask when needed`: the first form asking waits for the owner (**Handoff**), and their answer goes into `form_answers` for every later form. `salary_expectation` is a figure, or `ask me`: every form asking for it then waits for them.

### When first needed

Not asked now: write `ask when needed` in each `brief.md` section these fill ("Network", "Timeline", "Trade-offs", "Stretch", "Pace"). The step that first needs one asks it (`AGENTS.md` → **Ask when needed**).

10. **Who they know.** Asked per company at each application's referral check ([`flow/apply.md`](flow/apply.md) step 0.6); names go into `brief.md` → "Network". The first time, offer once, optional, LinkedIn's export of their connections: Me → Settings & Privacy → Data privacy → Get a copy of your data → tick only "Connections" → Request archive; LinkedIn emails a link, usually within minutes; they say where the download landed. Move the unzipped `Connections.csv` to `profile/connections.csv` yourself, run `python3 scripts/network.py match "<company>" ...` on the wish list, and ask about the matches in rounds of five: exact or strong → well enough to ask a favour? (recommend yes when they connected in the last few years); weak → does that person work there? Yes → "Network". Declined → `connections: declined` in `profile/onboarding.md`, never offered again.
11. **Timeline.** When they could start (notice period, a school year, a project end), urgency, interview availability. Notice period at the first form that asks (`form_answers` → `notice_period`); urgency and availability at the first interview invite.
12. **Trade-offs.** When two offers compete: three ranked of money, role, company, commute, growth, stability. At the first offer ([`flow/offer.md`](flow/offer.md)).
13. **Stretch.** How far above or below their level to reach, and what share of applications may stretch. At the first full search ([`flow/find-jobs.md`](flow/find-jobs.md)); until then `none`.
14. **Pace.** Until asked: at most 20 emails a day (`max_emails_per_day`), progress reported after each application. Applications per week and how to report: at the first review ([`flow/review.md`](flow/review.md)) or when they raise it. Check it against the finders' monthly quotas (step 8): an application can cost up to two lookups per configured finder (one per person), so ten a week can need eighty a month per finder. Say what is realistic.

**Done when** every section of `brief.example.md` except "Accounts" (step 7), "Job sources" (step 9), "Interview notes" and "Offer" (filled later) has a concrete answer in `brief.md`, or `ask when needed` for a section § When first needed fills; the CV edits are made or declined; and the owner has read the whole brief and said it is right. Update `profile.json`: `portfolio`, `current_role_line`, `form_answers`, `max_emails_per_day`, `nudge_attaches_cv` (true: nudges carry the CV too), `cvs`, and `messages` (only keys that differ from `python3 scripts/validate.py --defaults`).

## 7. Accounts and permissions

Before asking about their signed-in accounts (LinkedIn, Jobify360 or another job board, their mailbox), explain the trade: signed in, LinkedIn is the best source of fresh jobs and of who works where, and job boards show more; but LinkedIn's user agreement forbids automated activity and LinkedIn can restrict an account for it, sometimes for good (other sites have similar rules). Reading a few pages at a human pace is the low-risk end; submitting, inviting and messaging the high-risk end. The kit keeps a daily limit per use per site (`python3 scripts/accounts.py --help`; `account_caps` in `profile.json` changes one) and logs every action in `outreach/accounts-log.md`, theirs to read any time.

Then one round per account with the uses that fit it, recording each answer as `true` or `false` in `profile.json` → `accounts` under the site's lowercase word: `linkedin`, `jobify360`; for the mailbox `gmail` (Gmail and Google Workspace), else the provider (`outlook`). That word is the `<mail site>` of every `accounts.py record <mail site> mailbox` in the flows.

| Use | Lets you | Recommend |
|---|---|---|
| `search_jobs` | searches and postings inside the login, "who posted this job" included | yes |
| `read_people` | people pages and profiles, to confirm the contacts | yes |
| `apply` | Easy Apply / quick apply, shown to them first | no: they click it from your checklist |
| `invites` | a connection invite with the T3 note, shown first | no: they click it |
| `messages` | a message on the site, shown first | no |
| `mailbox` | their mailbox: search replies and bounces, save drafts; never send | yes |

Any yes → they sign in once in the browser window you control, typing the password themselves: no snapshot or click until they say they are signed in (a snapshot shows a typed password); `python3 scripts/accounts.py status` shows their answers. `mailbox` yes → test the "Read the owner's mailbox" row of [`flow/tools.md`](flow/tools.md) now, and "Save mail drafts" with the send route (step 8, item 4); write each result in `profile/onboarding.md`.

**Done when** every account they named has an answer for each of its uses in `profile.json` → `accounts`, `--check-profile` passes, any account with a yes is signed in in the controlled browser, and a `mailbox` yes has its test result written.

## 8. Email finding and sending

`.env` holds the optional keys (items 1 to 3) and the Gmail app password that puts the CV in drafts automatically (item 4). Make it from `.env.example` with `python3 -c "open('.env', 'x', encoding='utf-8').write(open('.env.example', encoding='utf-8').read())"` (Claude Code refuses `cp` on it) and open it in a plain text editor (macOS `open -e .env`; Windows `notepad .env`). The owner pastes each value after its `=`, saves (Cmd + S; Windows Ctrl + S) and closes it. Values go into the file, never in chat: one pasted into chat anyway → they delete it and create a new one. Pages showing an API key, token or app password open in the owner's own browser, never the controlled one (its text reaches you): `open <url>` (macOS), `start <url>` (Windows), `xdg-open <url>` (Linux). The editor did not open → by hand (hidden: its name starts with a dot): Finder, in the kit folder press Cmd + Shift + . (full stop), right-click `.env` → Open With → TextEdit, then Format → Make Plain Text when that item shows; File Explorer, in the kit folder View → Show → Hidden items, right-click `.env` → Open with → Notepad.

1. **Email finding needs no account.** Step 1's "Check a mail server" result stands; port 25 blocked (common on home networks) → API finders matter more. `emails.py github` and `portfolio.py github` read GitHub at 60 requests an hour; a free token raises that to 5,000 (GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token, no permissions needed), in `.env` as `GITHUB_TOKEN=`.
2. **Optional finders, for more reach.** Recommend one or two with a free tier: Prospeo, Hunter, Apollo (needs a work email to sign up) or Tomba. Open the sign-up page in their own browser; they sign up, find the API key (usually Settings, Account or Dashboard → API) and paste it into `.env`. `python3 scripts/emails.py providers` shows which are set and what is left. Tell them each lookup sends a contact's name and company domain to that provider.
3. **Optional semantic search.** An Exa key (free monthly credit) lets `scripts/search.py people` find people by meaning; your own web search does it more slowly. Skip unless they want speed.
4. **Sending.** [`flow/send.md`](flow/send.md) § Setup. Recommend B, drafts they read and send in their own mailbox: B1 with a Gmail app password, the CV attached by the script (recommended); B2 without one, through a connected mail tool, and they drag the CV in. Offer the script route (A) to an owner who would rather not open their mail for each email: the same app password, a preview page, and the emails leave when they give you its code. Connect Gmail too: it reads replies and bounces. The delivery test is in step 10.
5. **Second language.** Messages in another language → `languages` in `profile.json`, one entry per language, written in it: `subject`, `greeting`, `closing`, `opener_regex`, `fallback_opener_regex`, `attachment_phrases`, `today_words`, `hook_names` (each hook's name), and `signature_name` when spelled differently. Each application's `messages.md` then says `language: <name>`; `--check-profile` checks the entry.
6. Ask whether anyone, or any company, must never be written to (a current manager, a former employer); add each to `outreach/do-not-contact.md`.

**Done when** the send route (A, B1, B2 or C) is written in `profile/onboarding.md` and `--check-profile` passes.

## 9. Pick the job sources

From "Where" and "Targets", mark in `brief.md` → "Job sources" which sections of [`playbooks/sources.md`](playbooks/sources.md) apply, and add any board the owner already uses. Each wish-list company still without a board → `python3 scripts/jobs.py find "<name>"`; note the board.

Then complete the watchlist that step 4 started, `profile.json` → `watch`: every wish-list board and any other company board from the job sources that `jobs.py` reads, with step 4's `title` and `location`. Show the boards in one round, check with `python3 scripts/validate.py --check-profile`, then run `python3 scripts/watch.py run` once and say how many postings it found.

**Done when** `brief.md` lists the job sources and wish-list boards, and `profile.json` → `watch` lists the boards and passes `--check-profile`.

## 10. First run, supervised

1. Run [`flow/find-jobs.md`](flow/find-jobs.md) in full (or reuse a step-5 shortlist under a week old); the owner picks one job they would truly apply to.
2. Run [`flow/apply.md`](flow/apply.md) on it, explaining each step in a sentence.
3. **Voice round.** Emails written, before the green-light gate: show the manager email in chat and ask "Does this sound like you? Mark anything you would never write." Rewrite and show it again, up to three rounds, until it does. Each correction becomes a rule, as `flow/send.md` describes ("Learned from edits").
4. At the gate, drafts route: before saving, explain that the drafts land in their Drafts folder with the CV attached (B2: they drag it in), nothing goes until they press Send, and they open one to see the CV. Script route: `python3 scripts/mail.py test <slug>` first, so the emails reach their own inbox with the CV; then, before the preview page opens, explain it: the real emails and a code, and giving you the code is how they say send.
5. Ask what felt wrong (tone, length, the hook, the contacts found) and fix `brief.md` / `profile.json`.

**Done when** one real application is logged in `outreach/log.md` and the owner has sent its emails or decided to hold them. Write `Step 10 done`, then tell them the sentences they will use from now on: "find me jobs", "apply to <link>", "the drafts are sent" (on the script route instead: "send <code>", the code from their preview page), "any replies?", "how is it going?", "prepare me for the interview", "practise an interview for <company>".
