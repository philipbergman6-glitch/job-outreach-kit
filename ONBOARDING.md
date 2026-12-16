# Onboarding

Two sessions. **Session 1** (steps 1 to 5, about 45 to 60 minutes) ends with the owner looking at real jobs picked for them. **Session 2** (steps 6 to 10, about 1.5 to 2.5 hours, any later day, and it can stop and resume between steps) makes them ready to apply: the coaching interview, their accounts, email, and one supervised application. A career change, two languages, or a first-time Python install push both toward the long end. Tell the owner this at the start, and that nothing is sent to anyone without their say: session 1 sends nothing, and the one application in session 2 goes in only after they see the filled form, its emails only when they open each draft in their own mailbox and press Send (or, on the script route they can opt into, give the code from their preview page).

Each step ends on its **Done when** line; move on only when it holds, then append `Step N done` (with the date) to `profile/onboarding.md`. A later session resumes at the first step lacking that line.

## Interview style

Every question to the owner is asked in **rounds**, in this file and in every flow. A round is one topic: at most five questions, numbered, each with your recommended answer drawn from the CV, earlier answers or your own research, and worded so "yes" accepts it:

```
Round 1 of 5: Targets

1. Titles you want: Instructional Designer, Learning Experience Designer. Right?
2. Close enough: Training Specialist, L&D Coordinator. Right?
3. Skip: anything with "Sales Trainer". Right?
4. Level: mid-level, 3 to 5 years. Right?

Reply "yes" for all, or e.g. "yes, but 3: also skip Teacher".
```

The owner answers the whole round in one reply. A question whose answer depends on another in the same round waits for the next round. A vague answer gets one follow-up that offers two or three concrete options. Facts are your job: never ask what the CV settles or what a search can find. Say where you are ("Round 1 of 5: Targets") so the owner sees the end coming.

# Session 1: first shortlist

## 1. Check what you can do

Follow [`flow/tools.md`](flow/tools.md): test each capability, then tell the owner in two or three sentences which parts will be automatic and which they will do by hand.

**Done when** every capability row except "Save mail drafts" (session 2 tests it when sending is set up) has a tested yes or no written in `profile/onboarding.md`, and the owner has heard the result.

## 2. Get the CV

Ask for the CV as a PDF in `profile/`, the folder of that name inside the kit folder. Tell them how: open the kit folder in Finder (macOS) or File Explorer (Windows), then drag the PDF into its `profile` folder. Easier still, they can tell you where it is ("it's in Downloads, called cv.pdf") and you copy it there yourself. They have a Word or Google Docs file → walk them through it: Word: File > Save As > PDF. Google Docs: File > Download > PDF document. Pages: File > Export To > PDF. Keep the original next to it; they will edit that one later. Only a photo or scan of a paper CV → it must be retyped; offer to type it from the image for them to check.

Read the PDF fully and save its text beside it as `<same name>.txt` (`profile/cv.pdf` → `profile/cv.txt`), line by line: `validate.py` checks every figure and claim in the messages against it. Text that comes out jumbled, or no text at all, means application sites will read it the same way: ask for a fresh export from the original document. Read back a ten-line summary: name, contact details, current role, past roles with dates, education, languages, links. Ask what is wrong or out of date.

More than one CV version (by language, market or role type) → collect them all and ask when each is used.

**Done when** the owner has confirmed the summary, every CV is a readable PDF in `profile/` with its `.txt` beside it, and `profile/onboarding.md` notes which file is the original they edit.

## 3. Quick interview (the five things a search needs)

Output: the first version of `profile/brief.md`, shaped like [`profile/brief.example.md`](profile/brief.example.md), with these sections filled; the rest come in step 6.

1. **Target roles.** Exact titles they would accept, titles close enough, titles to skip, seniority band. Also the same titles in the local language of each target market (an Israeli search needs the Hebrew titles too).
2. **Where.** Countries and cities, remote / hybrid / on-site, commute limit, relocation, and work authorisation per country, including whether they need visa sponsorship.
3. **Deal-breakers.** Salary floor (currency, gross, per month or year), contract type, hours, travel, anything that ends the conversation.
4. **Hooks, first pass.** Propose three pieces of work from the CV that carry a number or a visible result. They confirm, swap, or add. The full proof comes in step 6.
5. **Companies.** The size, stage and industries they want; a wish list of companies they would love to work for; and companies or industries they rule out (current and past employers they want kept in the dark go here too). For each wish-list company, run `python3 scripts/jobs.py find "<name>"` (or `jobs.py detect <its careers link>`) and note the board in `brief.md` → "Wish list", so searches read it directly. A board marked `verify` counts once the company's careers page links to it.

Then the **reality check**, before writing anything down: for the main target title and place, look up what such roles pay (two independent salary sources, with the year in the search) and how many open postings a quick search finds. Tell the owner plainly when the target and the CV are far apart: a salary floor above the market, a title two levels up, a city with few such jobs, a career change with no evidence yet. Offer one or two adjustments and let them decide. Record the market numbers and their sources in `brief.md` → "Market check".

**Done when** sections Targets, Where, Deal-breakers, Hooks (names), Companies and Market check of `brief.md` have concrete answers and the owner has read them.

## 4. Write the first profile

Write `profile/profile.json` from [`profile/profile.example.json`](profile/profile.example.json). It holds only what forms and the validator need; reasons and nuance stay in `brief.md`. Leave `form_answers`, `accounts` and `languages` for session 2 (`accounts` empty means every signed-in use is refused, which is the safe default).

`portfolio` is the catalog of the owner's work: one entry per hook from step 3, with what `brief.md` already says: an unknown text stays `""` and `shareable` stays `false` until step 6 settles them with the owner. The owner has a GitHub account → `python3 scripts/portfolio.py github <their user name>` lists their public repositories as suggested entries: show them, and add only the ones the owner confirms are theirs and worth showing. A profile written before the catalog existed (a `hooks` list of names) → `python3 scripts/portfolio.py migrate` prints entries prefilled from `brief.md` → "Hooks"; fill what it leaves open with the owner and put them in place of `hooks`.

`watch` starts here, so new jobs show up from the next session on, quick start included: the wish-list boards that step 3 found (`jobs.py find`), `title` from the target titles of "Targets" (the local-language ones too), `location` a pattern of the places in "Where", with `remote` when they would work remotely, `days` 30. Step 9 adds the rest of the sources.

**Done when** `python3 scripts/validate.py --check-profile` prints `PROFILE OK`.

## 5. First shortlist

Run [`flow/find-jobs.md`](flow/find-jobs.md) in its **quick** form: the wish-list companies through `scripts/jobs.py` where their boards allow it, plus one search per target title, at most ten searches in all. Score against the hook names from step 3 and treat "Stretch" as none until session 2. Show the A table.

Then say what happens next: "Next time we do a deeper interview so the emails sound like you, connect your accounts, and send your first application. Say 'continue onboarding' whenever you're ready." They may pick jobs now; those wait in the triage file until step 10.

**Done when** a triage file passes `python3 scripts/triage.py check` and the owner has seen it.

# Session 2: ready to apply

**Two ways through.** Ask once, at the start of session 2, with your recommendation: full setup, unless they want their first application today.

- **Full setup:** steps 6 to 10 in order.
- **Quick start:** step 6 (its rounds before the first application), then step 7's `mailbox` question only (drafts, replies and bounces need it), then step 8 items 1, 4 and 6 only, then step 10. Sending uses the drafts route: B1 if they create the app password now, else B2, else C (`flow/send.md` § Setup). Skipped for now: the rest of step 7 (no job-site account is in `accounts`, so those uses are refused and the kit works from public pages and hands them checklists), step 9 (`brief.md` → "Job sources" reads `public boards and web search (quick start)`, and `watch` holds only the wish-list boards from step 4), and step 8 items 2, 3 and 5. Write `Quick start` in `profile/onboarding.md`, and `Step 7 deferred` and `Step 9 deferred`; `Step 10 done` still ends onboarding. After the first application, and again at the first review, offer each deferred step once, in one line ("continue onboarding" runs it); a step wanting a signed-in use before then gets the public route or a checklist, as `accounts.py` `DENIED` always does.

## 6. Coaching interview

The step a good career coach would spend an hour on, kept short by asking only what the first application needs now; the rest is asked the first time a step needs it. It fills the remaining sections of `brief.md`. Prefill each round from the CV, the session-1 brief and the shortlist so most answers are "yes".

### Before the first application

Rounds: 1; 2 only on a career change; 3 as one table of every entry, prefilled, with a further round only for an entry still missing its own part or proof; 4; then 5, 10 and 11 together; then 12.

1. **The story.** Why they are looking now, and what they want more and less of in the next job. Then write their one-line pitch with them: who they are, the proof, what they want next. It opens every email; they must be able to say it aloud.
2. **Career change?** When the target differs from their past roles: name the transferable skills, the evidence for each (a project, a course, a result), and the gap a hiring manager will see first. Agree how the messages bridge it (one sentence, written now) and whether a work sample or portfolio would close the gap. Instructional design, design, writing, data and engineering roles are hired on samples: no sample → say so, and suggest the smallest one that proves the skill.
3. **Hooks, in full.** For each hook: what it was, their own part, the number or visible result, a public link if any (a repository, a write-up, a demo) and whether it is shareable (may it go to employers in an email?), the words a posting would use for what it proves, and which kinds of job it fits. Push for the number. A hook with no proof gets cut. The story goes in `brief.md` → "Hooks"; the entry in `profile.json` → `portfolio`; `python3 scripts/portfolio.py check` must print `CATALOG OK`.
4. **CV fit.** Take the requirements that recur in three to five shortlisted postings. Map each to a CV line; list the requirements with no line, and the CV lines that sell nothing for this target. Propose concrete edits (reorder, reword, add a missing fact the owner confirms, remove noise); never invent. Offer once: the kit can make every CV itself in a plain layout application sites read well (`playbooks/cv-template.html`), so tailored CVs need nothing from them later. Show it: their CV text in that layout as `profile/<cv name>.html`, its `@page` size `letter` if they live in the US or Canada, else `A4`, printed to a new file so their own export stays: `python3 scripts/cv.py pdf profile/<cv name>.html profile/<cv name>-kit.pdf`. Recommend it unless their field judges CVs on looks (design, illustration, architecture). Yes → `cv layout: kit` in `profile/onboarding.md`, and the edits below go into that page. No, or `cv.py pdf` finds no browser → `cv layout: own`, never offered again, and the owner makes the edits in their original document and exports a new PDF. Either way, add the PDF to `cvs` (`file`: `profile/<cv name>-kit.pdf` for the kit layout) with its `use_when`, and save its text beside it as in step 2. Shortlisted postings that fall into two or three kinds of role (say, corporate training and e-learning development) → one version per kind, at most three, each its own `cvs` entry. These versions are the base; each application tailors its own copy on top ([`flow/apply.md`](flow/apply.md) step 0.8). Tell the owner that, and confirm the original document stays where `profile/onboarding.md` says, because every tailored CV starts from it.
5. **Their LinkedIn profile.** Every email links to it. Read it: their public URL (on LinkedIn, click Me → View Profile; the address bar shows it, `linkedin.com/in/<name>`), or, when that page shows you little, they paste the text: headline, current role and dates matching the CV, a photo. List what to fix before the first email goes out.

10. **Current role line.** One sentence naming what they do now, and what about their employer stays private. Between jobs → empty, and agree how the story covers the gap.
11. **Off limits.** Facts that stay out of messages (gaps, reasons for leaving, side work, anything under NDA).
12. **Voice and languages.** Which language each market's messages use, formal or relaxed, phrases they would never write. Do not ask them to describe their style; ask for 2 to 3 messages they actually wrote recently (a work email, a LinkedIn message, a chat message to a colleague), one set per language, and paste them into `brief.md` → "Voice" → "Samples". From the samples note what they do: sentence length, how they open and sign off, words they repeat, words they never use. None to hand → write one short paragraph in two registers and let them pick; a paragraph written on request is the last resort, because people write stiffly when tested. The first real drafts in step 10 refine this. Messages in more than one language → set up `languages` in `profile.json` (step 8, item 5).

### When first needed

Do not ask these now. Write `ask when needed` in the `brief.md` section each one fills ("Network", "Timeline", "Trade-offs", "Stretch", "Pace") and in each `form_answers` value nobody has settled yet. The step that first needs one asks it in one short round and writes the answer in (`AGENTS.md` → **Ask when needed**).

6. **Who they know.** A referral is worth many cold emails. Asked company by company, at each application's referral check ([`flow/apply.md`](flow/apply.md) step 0.6): do they know anyone there, or anyone who could introduce them? Names go into `brief.md` → "Network". The first time, offer once, optional: LinkedIn can export their connections so you can see who they know at every company. Checklist: on LinkedIn, Me → Settings & Privacy → Data privacy → Get a copy of your data → tick only "Connections" → Request archive; LinkedIn emails a download link, usually within minutes; download it and say where it landed. Move its `Connections.csv` (unzipped) to `profile/connections.csv` yourself, run `python3 scripts/network.py match "<company>" ...` on the wish list, and ask about the matches in rounds of five: an exact or strong one → well enough to ask a favour? (recommended: yes when they connected in the last few years); a weak one → does that person work there? Yes → "Network". Declined → write `connections: declined` in `profile/onboarding.md` and never offer again.
7. **Timeline.** When they could start (notice period, a school year, a project end), how urgent the search is, and interview availability. Asked when first needed: the notice period by the first form that asks for it (it is `form_answers` → `notice_period`), urgency and availability at the first interview invite.
8. **Trade-offs.** Rank what matters when two offers compete: money, role, company, commute, growth, stability. Three ranked items are enough. Asked at the first offer ([`flow/offer.md`](flow/offer.md)).
9. **Stretch.** How far above or below their level to reach, and what share of applications may be stretch. Asked the first time a full search scores jobs ([`flow/find-jobs.md`](flow/find-jobs.md)); until then `none`, as in session 1.

13. **Form answers.** Fill what the CV and session 1 already settle (work authorisation and sponsorship from "Where", the salary floor from "Deal-breakers") without asking; every other value starts as `ask when needed`: the first form that asks for it waits for the owner (the **Handoff** rule in `AGENTS.md`), and their answer is written into `form_answers` for every later form. The values: phone format, address (only if they want it on forms), notice period, salary expectation (a figure, or `ask me`: every form asking for it then waits for them), work authorisation and sponsorship per country, how to answer optional diversity questions.
14. **Pace.** Until asked: the most emails in one day is 20 (`max_emails_per_day`), and progress is reported after each application. Applications per week and how they want progress reported are asked at the first review ([`flow/review.md`](flow/review.md)) or when they raise it. Check the pace against what the email finders allow (step 8): two people are emailed per application, and each costs up to one lookup per configured finder when the free methods do not settle it first (`emails.py find` stops at the first finder that verifies an address). Ten applications a week can need up to eighty lookups a month per finder. Say what is realistic.

**Done when** every section of `brief.example.md` except "Accounts" (step 7), "Job sources" (step 9), "Interview notes" (filled by later mock interviews) and "Offer" (filled by `flow/offer.md`) has a concrete answer in `brief.md`, or `ask when needed` for a section § When first needed fills, the CV edits are made or declined, and the owner has read the whole brief and said it is right. Update `profile.json`: `portfolio`, `current_role_line`, `form_answers`, `max_emails_per_day`, `nudge_attaches_cv` (true: nudges carry the CV too), `cvs`, and `messages` (only keys that differ from `python3 scripts/validate.py --defaults`).

## 7. Accounts and permissions

The kit can work inside the owner's own signed-in accounts: LinkedIn, Jobify360 or another job board they use, their mailbox. It does nothing there without a recorded yes.

Explain the trade first, in these terms: a signed-in LinkedIn is the best source of fresh jobs and of who works where, and job boards show more inside the login. LinkedIn's user agreement forbids automated activity on an account, and LinkedIn can restrict an account for it, sometimes for good; other sites have similar rules. Reading a few pages at a human pace is the low-risk end; submitting, inviting and messaging are the high-risk end. The kit keeps a daily limit for each use on each site (the defaults are in `python3 scripts/accounts.py --help`; `profile.json` → `account_caps` lowers or raises one, e.g. `{"linkedin": {"read_people": 10}}`) and logs every action in `outreach/accounts-log.md`, which they can read any time.

Then for each account they have, one round with the uses that fit it (the five below for a job site, `mailbox` for their email), and record each answer as `true` or `false` in `profile.json` → `accounts`, under the site's name in one lowercase word: `linkedin`, `jobify360`; for the mailbox `gmail` (Gmail and Google Workspace), else the provider (`outlook`). That word is the `<mail site>` of every `accounts.py record <mail site> mailbox` in the flows:

| Use | What it lets you do | Recommend |
|---|---|---|
| `search_jobs` | read job searches and postings inside the login, including "who posted this job" | yes |
| `read_people` | open a company's people page or a person's profile, to find and confirm the hiring manager, recruiter and head of HR | yes |
| `apply` | submit Easy Apply / quick apply for them, always shown to them first | no: they click it from your checklist |
| `invites` | send a connection invite with the T3 note, shown first | no: they click it |
| `messages` | send a message on the site, shown first | no |
| `mailbox` | in their email (its webmail page, or a mail tool connected to you): search for replies and bounces, save drafts. Never send: emails leave only through `mail.py send` or the owner pressing Send on a draft | yes |

The choice is theirs. Any yes → they sign in once in the browser window you control (they type the password; it stays out of chat and files). Check: `python3 scripts/accounts.py status` shows their answers.

**Done when** every account they named has an answer for each of its uses in `profile.json` → `accounts`, `--check-profile` passes, and any account with a yes is signed in in the controlled browser.

## 8. Email finding and sending

Email finding needs no keys. `.env` holds the optional keys (1 to 3) and the Gmail app password that lets the drafts carry the CV automatically (4): copy `.env.example` to `.env` and open it for the owner in a plain text editor (macOS: `open -e .env`; Windows: `notepad .env`); the file is hidden in file browsers because its name starts with a dot. They paste each value after its `=`, save (Cmd + S on a Mac, Ctrl + S on Windows) and close the window. Values go into the file, never in chat: one pasted into chat anyway → tell them to delete it and create a new key or app password, because the old one has now left their computer. The editor did not open → they open the file by hand: in Finder, open the kit folder, press Cmd + Shift + . (full stop) to show hidden files, right-click `.env` → Open With → TextEdit; in File Explorer, open the kit folder, choose View → Show → Hidden items, right-click `.env` → Open with → Notepad. TextEdit must keep it as plain text: Format → Make Plain Text when that menu item shows.

1. **Email finding needs no account.** `scripts/emails.py` finds addresses from the company's own pages, its public code, the mail server itself and the address pattern. Test it on a known address: `python3 scripts/emails.py mx <their own work or university domain>`. When `emails.py probe` reports port 25 blocked (common on home and cloud networks), the mail-server check is unavailable and API finders matter more. `emails.py github` and `portfolio.py github` read GitHub without a key, 60 requests an hour; optional, for an owner with a GitHub account: a free token raises that to 5,000 (GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token, no permissions needed, since every token reads public repositories), pasted into `.env` as `GITHUB_TOKEN=`.
2. **Optional finders, for more reach.** Prospeo (about 100 free a month), Hunter (about 25), Apollo (about 75, work email needed to sign up) and Tomba (about 25) have free tiers; Anymail Finder (trial) and Findymail (a few free credits) are paid. Recommend one or two free ones. Open the provider's sign-up page in the controlled browser; they sign up there (their own password), and once they are in, find its API key page with them (usually under Settings, Account or Dashboard → API) and point at the key. They copy it into `.env` as above; never read the key off the page yourself. `python3 scripts/emails.py providers` shows which are set and what is left. Tell them each lookup sends a contact's name and company domain to that provider.
3. **Optional semantic search.** An Exa key (about $10 of free searches a month) lets `scripts/search.py people` find "the head of data at Acme" by meaning. Your own web search covers the same ground more slowly; skip it unless they want speed.
4. **Sending.** Options and setup in [`flow/send.md`](flow/send.md) § Setup: drafts in their mailbox (B), saved by the script with the CV attached automatically once they create a Gmail app password (B1, recommended), or by a connected mail tool without one (B2, where they drag the CV in themselves). Recommend B: they see each email in their own mailbox and press Send. Offer the script route (A) to an owner who would rather not open their mail for each email: the same app password, and the emails leave once they have read them on a preview page in their browser and given you the code it shows. Connect Gmail as well, if it is not: it reads replies and bounces. The delivery test happens in step 10.
5. **Second language.** Messages in another language → add `languages` to `profile.json`, one entry per language with `subject`, `greeting`, `closing`, `opener_regex`, `fallback_opener_regex`, `attachment_phrases` and `today_words` in that language, `signature_name` when the name is spelled differently, and `hook_names` (each hook's name in that language). Each application's `messages.md` then says `language: <name>`; `--check-profile` checks the entry.
6. `python3 scripts/tracker.py init`. Ask whether anyone, or any company, must never be written to (a current manager, a former employer); add each to `outreach/do-not-contact.md`.

**Done when** `emails.py mx` answered, the send route (A, B1, B2 or C) is written in `profile/onboarding.md`, the four tracker files exist, and `--check-profile` passes.

## 9. Pick the job sources

From "Where" and "Targets", mark in `brief.md` → "Job sources" which sections of [`playbooks/sources.md`](playbooks/sources.md) apply, and add any job board the owner already uses. Each wish-list company still without a board → `python3 scripts/jobs.py find "<name>"`, and note the board name, so every search reads it directly.

Then complete the watchlist that step 4 started, `profile.json` → `watch` (its shape is in [`profile/profile.example.json`](profile/profile.example.json)): every wish-list board, and any other company board from the job sources that `jobs.py` reads; `title` a pattern of the titles in "Targets" (local-language titles too), `location` a pattern of the places in "Where", with `remote` when they would work remotely. Show the owner the list of boards in one round. Check it with `python3 scripts/validate.py --check-profile`, then run `python3 scripts/watch.py run` once and say how many postings it found. From then on it runs at the start of each session, at most once a day, and shows only postings not seen before.

**Done when** `brief.md` lists the job sources and the wish-list boards, and `profile.json` → `watch` lists the boards and passes `--check-profile`.

## 10. First run, supervised

1. Run [`flow/find-jobs.md`](flow/find-jobs.md) in full (or reuse a shortlist from step 5 that is under a week old). The owner picks one job they would truly apply to.
2. Run [`flow/apply.md`](flow/apply.md) on it, explaining each step in a sentence as you go.
3. **Voice round.** Once the emails are written and before the green-light gate, show the manager email in chat and ask: "Does this sound like you? Mark anything you would never write." Rewrite and show it again, up to three rounds, until they say it sounds like them. Turn each correction into a rule as `flow/send.md` describes ("Learned from edits").
4. At the green-light gate, on the drafts route, explain before saving them: the drafts land in their Drafts folder with the CV attached (B2: they drag it in), nothing goes until they press Send, and they open one to see the CV is there. On the script route, run `python3 scripts/mail.py test <slug>` first so the owner sees the emails arrive in their own inbox with the CV attached; then explain the preview page before it opens: it shows the real emails and a code, and giving you that code is how they say send.
5. Ask what felt wrong: tone, length, the hook chosen, the contacts found. Fix `brief.md` / `profile.json` accordingly.

**Done when** one real application is logged in `outreach/log.md` and the owner has either sent its emails or decided to hold them. Write `Step 10 done`, then tell them the sentences they will use from now on: "find me jobs", "apply to <link>", "the drafts are sent" (on the script route instead: "send <code>", the code from their preview page), "any replies?", "how is it going?", "prepare me for the interview", "practise an interview for <company>".
