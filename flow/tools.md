# Capabilities

Test each row by doing it, then record the results in `profile/onboarding.md` (create it) under a "Capabilities" heading. "Read the owner's mailbox" and "Save mail drafts" wait for session 2: once step 7 of [`ONBOARDING.md`](../ONBOARDING.md) allows `mailbox`, test each after `python3 scripts/accounts.py record <mail site> mailbox "capability test"`.

| Capability | Used for | Test | When absent |
|---|---|---|---|
| Run commands | every script | `python3 --version` prints 3.9 or newer; else try `python --version`, then `py -3 --version` (Windows). Use whichever passed wherever these docs say `python3`. None → Python setup below | Validate messages by reading the rules in `flow/messages.md`; the owner sends from their own mail client |
| Read and write files here | everything | write then delete `profile/.probe` | Stop: this kit needs an agent with file access. Say so and suggest one (Claude Code, Codex, Cursor, Gemini CLI) |
| Web search | finding jobs, people discovery | search for today's date | The owner pastes job links and LinkedIn People-page text |
| Fetch a page | reading job descriptions | fetch `https://example.com` | The owner pastes the job description |
| Drive a browser | submitting application forms | open `https://example.com` in a controlled browser and read its heading | Claude Code: § Claude Code fast path below; another assistant: [`README.md`](../README.md) § Set up for an AI assistant step 4. Still none: every application is a handoff: give the owner the link, the field values and the CV path |
| Print a PDF | the kit's CV layout ([`ONBOARDING.md`](../ONBOARDING.md) step 6) | `python3 scripts/cv.py pdf playbooks/cv-template.html outreach/print-test.pdf` prints `OK` and `A4`; delete the file | No browser found → install Google Chrome as [`README.md`](../README.md) § Set up for an AI assistant step 4 says, then test again; still failing → `cv layout: own` |
| Read the owner's mailbox | prior-contact check, bounce and reply tracking | list the newest message subject | Ask the owner to search their mail for the company name before each application |
| Check a mail server | email confidence without any paid finder | `python3 scripts/emails.py mx gmail.com` prints a provider; `emails.py probe` on a known address says exists, or names port 25 as blocked | Port 25 blocked: the finders in `.env` and the company's pattern carry the verdict, capped lower; say so |
| Save mail drafts | the default send route: the owner presses Send | with an app password in `.env`: `mail.py draft` on the first application (B1); else save a draft to the owner's own address with a small attachment through the mail tool, read it back, delete it (B2) (`flow/send.md` § Setup B) | the script route (`flow/send.md` § Setup A), else copy-ready text (§ Setup C) |

## Python setup

No interpreter passed the test → walk the owner through it, one step at a time:
- **Windows**: run `winget install -e --id Python.Python.3.12` yourself (it puts Python on the PATH), then the owner closes and reopens the assistant. No `winget`, or it fails → the owner downloads the installer from `python.org/downloads`, ticks "Add python.exe to PATH" on its first screen, finishes, then closes and reopens the assistant. Typing `python3` there may open the Microsoft Store instead; use `python` or `py -3`.
- **macOS**: the developer tools bring Python 3.9: install them as [`README.md`](../README.md) § Set up for an AI assistant step 3 says (no reopen needed: `/usr/bin/python3` then works). Or the installer from `python.org/downloads`: that one ships without the certificates Python needs for secure websites, so straight after installing, open the new `/Applications/Python 3.x` folder and double-click `Install Certificates.command` (once per Python version installed this way).

Then prove the internet works from Python: `python3 scripts/jobs.py list greenhouse:anthropic --days 30` prints a line ending in "match", not a `HARD-FAIL` (any public board works; `jobs.py detect <careers link>` names one). A `CERTIFICATE_VERIFY_FAILED` → the certificates step above was skipped; on a work laptop it can also mean the company network inspects secure traffic, so try a home network before anything else. `the internet is blocked` → follow what the line says: a cloud session gets § Cloud session below; any other network, a home network or the VPN off.

Then run the test again, and `python3 -m unittest discover tests`: `OK` means the scripts work on this computer.

## Cloud session

The kit runs on the owner's own computer. A Claude Code cloud session (`CLAUDE_CODE_REMOTE` is `true`, or a script says `the internet is blocked for this session`) has none of their files, no browser they can see, no mailbox, and blocks job sites; allowing sites one by one does not fix the later steps (the CV, the approval page, sending), and the next cloud session starts without anything saved. So never ask the owner to allow sites, change network access or press "Update environment". Tell them this, in their language:

> I'm running on a computer in the cloud instead of yours, so I can't reach job sites or your files. Please:
> 1. In the Claude app, open the **Code** tab and start a new session.
> 2. Under the message box, click the first button (it shows the environment, like "Default" or a name with a cloud icon) and choose your own computer under **Local**.
> 3. Click the folder button next to it and choose the **job-outreach-kit** folder.
> 4. Type **continue**.
>
> If a window asks to update the environment, press **Deny**.

**A hosted assistant with its own lasting computer** (Grok Bot, and similar bots whose files survive between chats) is different: the kit can run there, since the files persist and the network is open. Three rules apply. Their CV arrives as a chat upload: save it into `profile/`. The bot's browser is on a data-center address, which job sites score as risky: set every job-site `accounts` use to `false` and hand the owner a checklist for each application and each LinkedIn lookup (the **Handoff** rule). Send through drafts (`flow/send.md` § Setup B).

Anything set up during a cloud session stayed there: on the owner's computer, onboarding resumes from what `profile/onboarding.md` on that computer says.

## Browser notes

- Run the browser **headed** (a visible window). Application sites score headless browsers as bots, and the owner needs a window to solve a CAPTCHA or sign in. If your browser tool was started headless, say so and fix its configuration before the first form.
- Use the owner's home connection; data-center and VPN addresses raise fraud scores on application sites.
- Upload files from inside this folder; some browser tools refuse paths outside the project.
- The browser tool's version is pinned, the same in every file that names `@playwright/mcp`. To move to a newer one: `npm view @playwright/mcp version`, open a page with it, then change every mention; `tests/test_docs.py` checks they match.
- Sites the owner signs into (LinkedIn, job boards, webmail): they type their own password in the visible window, once; the browser profile keeps the session. Passwords stay out of chat and out of files.

## Claude Code fast path

The kit's `.mcp.json` brings the browser (Playwright MCP, headed); it needs Node.js. [`README.md`](../README.md) § Set up for an AI assistant installs Node.js (step 4) before the reopen that loads the browser, so here only verify that the `playwright` tools are loaded. Not loaded → `node --version` fails: install Node.js as that step 4 says. Then Claude Code restarts so the browser loads: in the desktop app, the owner quits it fully (macOS Cmd + Q; Windows: close its window), reopens it, starts a new session in the **Code** tab on this folder and types **continue**; in a terminal, they open a new terminal window and type `claude` in this folder. On that start Claude Code asks whether to use the `playwright` server from this folder's `.mcp.json`: the owner approves it. `/mcp` lists it. A browser call answering `Chromium distribution 'chrome' is not found` → install Google Chrome as that step 4 says, then try again. Still missing → run `claude mcp add playwright -- npx @playwright/mcp@0.0.87` yourself and restart again. The browser keeps its sign-ins per kit folder: a moved or copied folder starts signed out. The Gmail connector gives mailbox reading (replies, bounces) and drafts without a password: in the Claude desktop or web app, Settings > Connectors > Gmail > Connect, then it appears in Claude Code too. Its send, reply and forward functions stay unused: in Claude Code this kit's `.claude/settings.json` denies them (they disappear from the tool list), while its draft functions stay allowed. A different mail connector, or another assistant (Codex, Cursor, Gemini CLI, Grok), has no such block from this kit: there the **Green light** rule alone keeps its send functions unused, so add the same block in that tool's own settings when it offers one. Drafts with the CV attached at any size come from `scripts/mail.py draft` (an app password in `.env`); sending, from `mail.py send` after the green light, or the owner pressing Send.
