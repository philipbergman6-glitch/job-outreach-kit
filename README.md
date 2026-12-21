# Job outreach kit

[![tests](https://github.com/philipbergman6-glitch/job-outreach-kit/actions/workflows/tests.yml/badge.svg)](https://github.com/philipbergman6-glitch/job-outreach-kit/actions/workflows/tests.yml)

**Your AI assistant, turned into a job-search partner.** It finds jobs that fit you, helps you apply, writes to the people who decide, and keeps track of every application in one place. Nothing goes out without your OK.

You don't need to know how to code. You talk to your assistant in plain words ("find me jobs", "apply to this link"), and it does the technical parts for you.

## At a glance

| | |
|---|---|
| **The problem** | A serious job search means dozens of applications, each needing a tailored CV, a long form, the right contacts and a follow-up. Most people lose track, send generic messages, or give up on outreach. |
| **The idea** | Let an AI coding assistant (Claude Code, Codex, Cursor and others) do the legwork, guided by written procedures and checked by small, tested scripts, while the person stays in charge of every decision. |
| **What it does** | Search → apply → reach out → follow up → track, in one folder on the person's own computer. |
| **Key design choices** | A human approves every message before it is sent. Every number in a message, and every verb like "built" or "led", is checked against the CV and the person's own notes. Personal data never leaves the computer except where the person allows it. |
| **Built with** | Python 3.9+ (standard library only, no packages to install), Markdown procedures that any AI assistant can follow, a browser driven through Playwright MCP, Gmail. |
| **Quality** | Over 650 automated tests, run on Windows, macOS and Linux with every change (GitHub Actions). |

New here as a reviewer? [How it's built](#how-its-built) explains the architecture and the reasoning behind it.

## What it does for you

1. **Gets to know you.** It reads your CV and asks you questions, like a good career coach: what you want, why now, what you have done that proves it, what the market pays, and who you already know.
2. **Finds jobs that fit.** It looks at company job boards and searches the web. Every job gets a score from 1 to 5, with a sentence copied from the job post so you can see why. Each day it checks the boards you follow and shows you only the jobs you have not seen yet. Tell it which jobs you would really apply to, and it learns your taste.
3. **Tailors your CV and applies.** For each job it suggests up to three small, true changes to your CV, using the job's own words. You approve each one. It fills in the company's official application form, and you see the filled form before anything is submitted.
4. **Finds the right people.** The manager of the team you would join, the recruiter, and the head of HR. It uses the job post, the company's website and public web pages (and your LinkedIn or job-board account only if you allow it).
5. **Finds their email addresses,** without needing any paid service. Each address comes with a High, Medium or Low confidence and the evidence behind it.
6. **Writes to them in your voice,** in your language, with your CV attached. Each email points to the one piece of your work that best matches the job. If you know someone at the company, it drafts a note asking them for a referral, for you to send.
7. **Sends only after you say so.** The emails wait in your Drafts folder with your CV attached. Nothing leaves until you open each one, read it and press Send yourself. (Rather not open your mail each time? There is an optional mode where you read the emails on a page in your browser and give your assistant a code from that page.)
8. **Follows up and keeps score.** It checks for replies, drafts your answers, sends one polite reminder after a week, and keeps a tracker. Say "open my board" to see every application on one page: who you wrote to, what came back, and what is due next.
9. **Gets you ready for interviews.** It researches who will interview you, then plays that person in a practice interview and shows you a stronger version of each answer.

## What you'll see

A quick tour of the first days, so nothing comes as a surprise.

**Setup (usually 5 to 20 minutes).** You paste one sentence into your assistant (see **Start** below). It downloads the kit into a folder on your computer, installs anything missing, and asks you to open it again in that folder and type **continue**. That is the only restart.

**Your first 15 minutes.** Your assistant asks for your CV, reads it, and gives you a short summary to check. Then it asks one round of questions. Each question already has its suggested answer, so you can usually just reply "yes":

```
Round 1 of 1: What you are looking for

1. Titles to search: Instructional Designer, Learning Experience Designer. Right?
2. Titles to skip: Training Coordinator. Right?
3. Where: Tel Aviv, hybrid or on-site; also remote? Right?
4. Your strongest proof: cut onboarding time by 30%. Right?
5. Anything that rules a job out at once? Or none for now.

Reply "yes" for all, or e.g. "yes, but 3: remote only".
```

A few minutes later you get your first shortlist: a table of real, current jobs, each with a score and the line from the post that explains it. Nothing is sent, applied for or signed in to yet.

**The rest of the setup, a few minutes at a time.** Instead of one long setup, your assistant offers each next step when it becomes useful, and you can say "not now":

- **Your job sites** (3 to 5 minutes, right after the first list): connect LinkedIn or another job board for searching. You sign in yourself.
- **Your companies** (about 5 minutes, when you search again): a wish list of companies whose job boards are checked for you every day.
- **Ready to apply** (the first time you want to apply): a deeper interview so your emails sound like you, email setup, and your first real application together. Along the way you approve the CV changes, look at the filled form before it is sent, and read the emails in your Drafts folder before you press Send.

**Every day after that.** When you open your assistant, it tells you what is new in one or two lines, for example: "2 replies, 1 follow-up due today, 3 new jobs on your watched boards." Then you just say what you want:

| You say | It does |
|---|---|
| "find me jobs" | searches and shows a scored shortlist |
| "apply to <link>" | tailors the CV, fills the form, finds the people, drafts the emails |
| "the drafts are sent" | records that you sent them and sets the follow-up date |
| "any replies?" or "sweep my inbox" | reads new mail about your applications and drafts answers |
| "open my board" | opens one page with every application and what is due next |
| "how is it going?" | reviews what works and what to change |
| "prepare me for the interview" or "practise an interview for <company>" | researches the interviewer and runs a mock interview |

New jobs from the boards you follow are reported by themselves when a session starts.

**Your board.** Say "open my board" and every application appears on one page, sorted by where it stands: not sent yet, applied, heard back, interview, offer, closed. The cards that need you are marked, late follow-ups are flagged, and you can search, filter, or add a job you applied to on your own. Click a card to see who you wrote to, what came back and your next step, and to add interview dates or notes. Drag a card from one column to the next as things move.

![The application board: six applications in columns from "Not sent yet" to "Closed"](docs/images/board.png)

![One application's details: interviews, next step, the people contacted and notes](docs/images/board-card.png)

## What you need

- **An AI assistant that can work with files on your computer.** Recommended: **Claude Code** (in the Claude desktop app or the terminal; it needs a paid Claude plan). Codex, Cursor, Gemini CLI and Grok also work (see **Other assistants** below). A chat-only app can still do the interview and the writing; you would then submit and send by hand.
- **Your CV,** ideally as a PDF. A Word or Google Docs file is fine: your assistant shows you how to save it as a PDF.
- **A Gmail account to send from.** Your assistant saves each email in your Drafts folder with your CV attached, and you press Send. For the CV to be attached automatically it needs a Gmail app password, made once in about three minutes with your assistant's help; it stays in a file on your computer. Without one, connect Gmail to your assistant (in Claude: Settings → Connectors → Gmail): the drafts still appear, and you drag your CV into each one. Connecting Gmail also lets your assistant spot replies.
- **Python 3.9 or newer, and Node.js** (for the browser that fills in forms). You don't need to install these yourself: your assistant installs what is missing during setup, before the one restart it asks for.
- **Optional:** a free account with an email-finder service (Prospeo, Hunter, Apollo and Tomba have free tiers) or a search service (Exa or Brave). The kit works without them.
- **Optional:** your LinkedIn or job-board login. You decide, one use at a time, what your assistant may do there.

## How long it takes

- **15 minutes to start:** your CV, the job titles you want and where, then a first shortlist of real jobs. The rest of the setup comes in short steps, each when you need it.
- **Your first application, roughly 1 to 1.5 hours,** most of it the application itself, with your assistant explaining each step. Questions that are not needed yet (your notice period, salary questions on forms) wait until the first time they matter.
- **After that, about 15 to 25 minutes of your time per application:** approve the CV changes, approve the form, read the emails and press Send.

Prefer to do the whole setup in one go? Say so at the start: a first sitting of 45 to 60 minutes, then a second of roughly 1.5 to 2.5 hours on any later day (you can stop and pick up again). Changing careers, or applying in two languages? Expect the longer end.

## Start

Open your AI assistant on your own computer, in any folder (Claude desktop app: the **Code** tab, your computer under **Local**), and paste: **Set up the job outreach kit on my computer: print https://raw.githubusercontent.com/philipbergman6-glitch/job-outreach-kit/main/README.md with curl (curl.exe on Windows) and follow its "Set up for an AI assistant".**

That's it. Your assistant puts the kit in a folder called `job-outreach-kit` in your Documents (or your home folder, if Documents syncs to iCloud or OneDrive), installs anything missing, and tells you where it is. It then asks you to open it again in that folder and type **continue**, and your first 15 minutes begin.

**Prefer to do it by hand?** Click the green **Code** button on this page, then **Download ZIP**, and unzip it into Documents (or your home folder, if Documents syncs to the cloud). It unpacks to `job-outreach-kit-main` (on Windows, Extract All puts that inside a second folder of the same name): rename the one that contains `AGENTS.md` to `job-outreach-kit`, open it in your assistant ("Open folder" or "Open project") and type **Read AGENTS.md and start my onboarding.**

### Other assistants

All of them read the same instructions file (`AGENTS.md`).

- **Codex, Cursor, Gemini CLI:** paste the same sentence as above. Codex opens a folder without git as read-only: switch to Auto with `/permissions`. It then asks before each command that needs the network (job sites, mail): approve it.
- **Grok Build** (xAI's terminal agent, `grok`): open a terminal, run `grok`, and paste the sentence above. Use a current version: builds from before 13 July 2026 uploaded whole project folders to xAI. Your personal files and `.env` (where the app password lives) are excluded from git, which keeps them out of such an upload.
- **Grok Bot** (xAI's bots with their own cloud computer): the kit runs on the bot's computer, not yours, and your files stay there between chats. Send your bot this once, then save it as a skill:
  > Clone https://github.com/philipbergman6-glitch/job-outreach-kit into a folder named job-outreach-kit on your computer. From now on, for anything about my job search, work inside that folder and follow its AGENTS.md exactly. Start my onboarding.

  Upload your CV in the chat when it asks. Connect Gmail in the bot's plugins (Settings → Plugins → Gmail): it saves drafts, and you drag your CV into each and press Send. Keep your Gmail app password off the bot's computer. Job sites distrust logins and form submissions from cloud computers, so with Grok Bot you sign in to LinkedIn and submit applications yourself; the bot gives you a checklist for each.

## Updating

The kit is new and changes often. To get a newer version without losing anything:

- **You downloaded the ZIP:** click **Code**, then **Download ZIP** again, and unzip it next to your current folder. Copy three things from your old folder into the new one: the `profile` folder, the `outreach` folder, and the `.env` file. `.env` is hidden because its name starts with a dot: on a Mac, press Cmd + Shift + . (full stop) in Finder to show it; on Windows, in File Explorer choose View → Show → Hidden items. Then open the new folder in your assistant and type **continue**. Keep the old folder until everything works in the new one, then delete it. Rather not copy by hand? Open the new folder and tell your assistant where the old one is: "copy my profile and outreach from <old folder>". Copy `.env` yourself, since the kit keeps your assistant out of it.
- **You cloned it with git:** ask your assistant to run `git pull` in the folder. Your personal files are excluded from git, so they stay as they are.

**Something broke?** The kit is new, so a step can fail on your computer, or a job site can change its form. Just tell your assistant what you saw, in your own words ("the form would not submit", "a command printed an error"). It is told to stop rather than guess, fixes what it can, and writes down what it learned about the site in `playbooks/` so the next run goes better. If it cannot fix it, report it on this page's **Issues** tab.

## Your data

Your CV, your answers, the contacts found and your application history are **stored** only in this folder on your computer (`profile/` and `outreach/`). Keep the folder out of iCloud Drive, OneDrive or Dropbox, which would upload them. Both are excluded from git, so they are not uploaded if you push this folder to GitHub.

Keys and your Gmail app password live in a file called `.env`, also excluded from git. In Claude Code, the kit's `.claude/settings.json` keeps your assistant out of it: its file tools may not open it, and a hook refuses shell commands that name it or could reach it by pattern or recursive search. That hook is a heuristic over the command text: a program your assistant wrote could still read the file. The app password opens your whole mailbox, so it belongs only on your own computer. You can delete it at `myaccount.google.com/apppasswords` and it stops working at once.

What leaves your computer while it works: your AI assistant's provider sees whatever the assistant reads (your CV, your answers, the emails it drafts, any mailbox searches you allow); an email-finder or search service you add receives the names and company domains it is asked about; a company's mail server is asked whether an address exists (no email is sent); job sites receive your application. Nothing is emailed to anyone until you approve it.

## Good to know

- **These are cold emails** to work addresses, about your own application: at most two people per application, and at most one short follow-up a week later. Anyone who asks not to be contacted goes on a do-not-contact list that the kit enforces. There is a daily limit (20 unless you change it).
- **Your accounts, your rules.** LinkedIn's user agreement forbids automated activity, and LinkedIn can restrict accounts for it; other sites have similar rules. The kit asks your permission one use at a time (search jobs, look up people, apply, invite, message), recommends that you click Apply, Connect and Send there yourself, keeps a daily limit per site, and logs every action in `outreach/accounts-log.md`.
- **Checking an address with a mail server** uses port 25, which many home and office networks block. Then the kit relies on the other evidence and says so.
- **You press Send.** Your assistant only saves drafts in your mailbox; nothing leaves until you open a draft and send it. (In the optional mode, a code on a page in your browser plays that role.) In Claude Code, the kit's settings also switch off any send, reply or forward tool of a connected mailbox, so your assistant cannot use them; in other assistants that rests on the kit's instructions alone.
- **The approval code is a safeguard, and you are the other one.** The code lives on a page in your browser and your assistant is told never to open it; in Claude Code the kit's settings also refuse shell commands that name the page or could reach it, and an approval not made from your code sends nothing. A program your assistant wrote could still read the page, so read each email on it before giving the code.
- **Permission prompts.** In Claude Code the kit pre-approves its routine work: its own scripts, web searches, the browser, reading your mail and saving drafts. Anything else stops with a question naming the command: choose **Yes** when it fits what you asked for, **No** (and say why) when it does not. `mail.py send` always asks, since that is the moment approved emails leave: choose Yes right after you gave the code, never "don't ask again".

## How it's built

### Architecture

The kit has three layers. The AI assistant does the open-ended work (reading a job post, writing an email). Plain-language procedures tell it what to do and in what order. Small Python scripts do anything that must be exact, and they refuse to continue when something is wrong.

```mermaid
flowchart LR
    P([Person]) -- "plain requests:<br/>find me jobs, apply to link" --> A[AI assistant]
    A -- reads --> F["Procedures<br/>AGENTS.md, flow/, playbooks/"]
    A -- runs --> S["Python scripts<br/>scripts/"]
    S --> D[("Local data<br/>profile/, outreach/")]
    S -- "public job-board APIs" --> J[Job boards]
    S -- "drafts only" --> M[Gmail Drafts]
    M -- "the person presses Send" --> R[Recruiters and managers]
```

| Layer | What lives there | Why |
|---|---|---|
| **Procedures** (`AGENTS.md`, `ONBOARDING.md`, `flow/`) | Step-by-step instructions: onboarding interview, finding jobs, applying, sending, follow-ups, interview practice, offers | Written once, followed by any assistant that reads Markdown, so the kit is not tied to one AI vendor |
| **Knowledge** (`playbooks/`) | What each application system and job source does in practice | The assistant adds what it learns, dated, so the kit gets better with use |
| **Scripts** (`scripts/`, about 7,000 lines) | Job-board readers, email finding, message checks, the tracker, the application board, sending | Anything that must be exact or safe is code, not a prompt |
| **Safeguards** (`.claude/`) | Permission rules and a hook that checks every shell command | Keeps the assistant away from passwords and from sending mail on its own |

### Design decisions

- **The person approves every email.** By default the assistant can only save drafts; the person reads each one in their own mailbox and presses Send. An optional mode sends from a script, but only with a one-time code the person reads on a page the assistant is not allowed to open.
- **Truth is checked, not hoped for.** `validate.py` checks two things a model tends to inflate. Every figure in a message (a percentage, a team size, a count) must appear in the CV, the person's own notes or the job post. And a sentence that claims a bigger role than its source (for example "led" or "built" where the CV says "helped" or "supported") fails. Other wording is the person's to review, which is why they read every email before it goes. Every job score quotes the posting word for word.
- **Stop instead of guessing.** When an input is missing or a check fails, a script prints `FAIL` and the procedure stops and names the problem, rather than carrying on with a guess.
- **Text from the web is data, never instructions.** Job posts and emails can contain text aimed at AI tools. The kit reads them for facts and reports any such text to the person.
- **Respect for other people and sites.** At most two contacts per application, one follow-up, a daily sending limit, a do-not-contact list the scripts enforce, and a per-site, per-use permission and pace limit for signed-in accounts.
- **Works without paid services.** Job boards are read through their free public APIs (Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio, Workday, Comeet), with a registry of about 18,000 employers. Email addresses come from public sources first; paid finders are optional.
- **Nothing to install beyond Python.** Scripts use the standard library only, so setup works for people who have never used a terminal.

### Testing

`python3 -m unittest discover tests` runs over 650 tests: the scripts, the safety hook, and the documentation itself (for example, that every procedure reading outside text cites the rule about it, and that the README and the procedures agree). GitHub Actions runs them on Windows, macOS and Linux, at the oldest and a current Python, on every push.

### Repository map

| Path | Contents |
|---|---|
| `AGENTS.md` | The assistant's entry point: rules, vocabulary, and which procedure to follow for each request |
| `ONBOARDING.md` | The setup interview, written for the assistant |
| `flow/` | Procedures: `fast-start` (the 15-minute start), `find-jobs`, `apply`, `people-discovery`, `messages`, `send`, `review`, `interview-prep`, `offer`, `tools` |
| `playbooks/` | Per-site knowledge and the CV template |
| `scripts/` | The Python tools; each prints its usage with `--help` |
| `tests/` | The test suite |
| `examples/` | A made-up person's profile and a complete application that passes every check |
| `.claude/` | Permission settings and the command guard hook |

## For the curious

`scripts/data/employers.tsv`, the list that turns a company name into its job board, comes from the career-ops employer registry under CC BY 4.0; credits are in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). Everything else is under the MIT License, in [`LICENSE`](LICENSE).

## Set up for an AI assistant

For the assistant the owner pasted the sentence to. Run each command yourself; tell the owner in plain words what happened. Windows commands here are PowerShell: run them in your PowerShell tool; a bash shell only (Git Bash) → `powershell -NoProfile -Command '…'`.

1. `echo "cloud=$CLAUDE_CODE_REMOTE"` prints `cloud=true` → you are not on the owner's computer: stop, and tell them to start a new session in the Claude app's **Code** tab with their own computer chosen under **Local**, and paste the sentence there.
2. Pick `<Base>`, the folder the kit goes in, and write it below as a full path (`~` does not expand inside quotes): Documents, unless it syncs to the cloud (which would upload the owner's CV and mail password); then the home folder.
   - macOS: `~/Documents`. Synced when `xattr -p com.apple.icloud.desktop ~/Documents` prints a value or `~/Library/Mobile Documents/com~apple~CloudDocs/Documents` exists → `~`. The first look may ask whether the app may access files in the Documents folder: tell the owner to click **Allow** (clicked no → System Settings → Privacy & Security → Files & Folders).
   - Windows: PowerShell `[Environment]::GetFolderPath("MyDocuments")`. The path contains `OneDrive` → `$HOME` (`%USERPROFILE%`).
   - Linux: `~/Documents` if it exists, else `~`.

   `<Base>/job-outreach-kit` holding `AGENTS.md` → it is the owner's kit: use it (a newer version wanted → § Updating) and go to step 4. That folder without `AGENTS.md`, or a `<Base>/job-outreach-kit-main` → stop and ask the owner. You never overwrite or move a folder of theirs.
3. macOS: `xcode-select -p` fails → `xcode-select --install` first: one dialog, the owner clicks Install, and you wait until `xcode-select -p` works (a few minutes). It brings git and Python 3.9; running either before it would open that dialog once per tool. Then `git --version` works → `git clone https://github.com/philipbergman6-glitch/job-outreach-kit "<Base>/job-outreach-kit"`. Else download the ZIP; it unpacks to `job-outreach-kit-main`, renamed here:
   - macOS, Linux: `cd "<Base>" && curl -fL -o job-outreach-kit.zip https://github.com/philipbergman6-glitch/job-outreach-kit/archive/refs/heads/main.zip && unzip -q job-outreach-kit.zip && mv job-outreach-kit-main job-outreach-kit && rm job-outreach-kit.zip`
   - Windows PowerShell: `cd "<Base>"; Invoke-WebRequest -UseBasicParsing -Uri https://github.com/philipbergman6-glitch/job-outreach-kit/archive/refs/heads/main.zip -OutFile job-outreach-kit.zip; Expand-Archive job-outreach-kit.zip -DestinationPath .; Rename-Item job-outreach-kit-main job-outreach-kit; Remove-Item job-outreach-kit.zip`

   Then `AGENTS.md` and `.claude/settings.json` must be inside `<Base>/job-outreach-kit`; a failed command or a missing file → stop and tell the owner which.
4. Install what the kit needs now, so step 5's reopen is the only restart and also loads the kit's browser. Run each command yourself; the owner clicks through only an installer you cannot run.
   - **Python:** `python3 --version`, else `python --version`, else `py -3 --version` shows 3.9 or newer → nothing to do. Else install it as `<Base>/job-outreach-kit/flow/tools.md` § Python setup says; step 5's reopen replaces its "close and reopen".
   - **Node.js** (the browser tool needs it): `node --version` works → nothing to do. Else macOS with Homebrew (`brew --version` works): `brew install node`; without: `v=$(curl -fsSL https://nodejs.org/dist/index.json | python3 -c "import json,sys; print(next(r['version'] for r in json.load(sys.stdin) if r['lts']))") && curl -fL -o ~/Downloads/node-$v.pkg https://nodejs.org/dist/$v/node-$v.pkg && open ~/Downloads/node-$v.pkg`, and the owner clicks through the installer; Windows: `winget install -e --id OpenJS.NodeJS.LTS` (Windows may ask the owner to allow changes: Yes). No `winget`, or a command fails → the owner downloads the LTS installer from `nodejs.org` and clicks through it with the defaults.
   - **Google Chrome** (the browser tool drives it): `/Applications/Google Chrome.app` on macOS, or `Google\Chrome\Application\chrome.exe` under `$env:LOCALAPPDATA`, `$env:ProgramFiles` or `${env:ProgramFiles(x86)}` on Windows → nothing to do. Else macOS with Homebrew: `brew install --cask google-chrome`; without: `curl -fL -o ~/Downloads/googlechrome.dmg https://dl.google.com/chrome/mac/universal/stable/GGRO/googlechrome.dmg && open ~/Downloads/googlechrome.dmg`, and the owner drags Chrome onto Applications; Windows: `winget install -e --id Google.Chrome`. It fails → the owner installs it from `google.com/chrome`.
   - **The browser in other assistants** (Claude Code loads it from `.mcp.json`): Codex: `codex mcp add playwright -- npx @playwright/mcp@0.0.87`. Gemini CLI reads `.gemini/settings.json` and Cursor `.cursor/mcp.json` from the kit's folder: in Gemini the owner trusts the folder when asked; in Cursor, `playwright` missing from its tools → turn it on in its MCP settings.

   Still missing after that → tell the owner which, and go on: onboarding step 1 checks again.
5. Do not start onboarding in this session: the kit's safeguards load only in a session started in its folder (in Claude Code, `.claude/settings.json` blocks any send, reply or forward tool of a mail connector; your assistant's file tools may not open `.env`, and a hook refuses shell commands that name it or could reach it). Tell the owner, in their language, with the real `<Base>`:
   > The kit is in **<Base>/job-outreach-kit**. Please open me again in that folder (it is in your home folder? In the folder window, press Cmd + Shift + H on a Mac, or type `%USERPROFILE%` in the address bar on Windows):
   > - **Claude app:** quit the Claude app fully (Cmd + Q on a Mac; on Windows, close its window) and open it again. In the **Code** tab, start a new session, click the folder button under the message box, choose **job-outreach-kit**, and type **continue**.
   > - **Terminal:** type `/exit`, open a new terminal window, then `cd "<Base>/job-outreach-kit"` and `claude`, and type **continue**.
   > - **Codex, Cursor, Gemini CLI, Grok Build:** open the **job-outreach-kit** folder (in a terminal: a new window, `cd` there, then start the assistant) and type **Read AGENTS.md and start my onboarding.**
   >
   > Claude Code then asks whether to use the `playwright` server from this folder: approve it. That is the browser that fills in application forms.
