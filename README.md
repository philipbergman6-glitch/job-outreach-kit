# Job outreach kit

A folder you hand to your AI assistant. It then works as your job-search partner, end to end:

1. **Gets to know you.** It reads your CV and interviews you the way a good career coach would: what you want, why now, what you can prove, what the market pays, where your CV falls short of the jobs you want, and who you already know.
2. **Finds jobs that fit.** It reads companies' job boards directly (posting date, salary and visa wording included) and searches the web. Each job gets a 1-5 score backed by a sentence copied from the posting, so you can see exactly why it was picked or dropped. The boards you care about are checked again at the start of each session, at most once a day, and only postings you have not seen yet are shown. Tell it which jobs you would really apply to and it measures how well its picks match yours, then proposes changes to what it looks for.
3. **Tailors your CV and applies** through the company's official form. For each job it proposes up to three changes that bring your most relevant true facts forward, using the job's own words; you approve each one, and the kit prints the tailored PDF (or, if you keep your CV in your own layout, you save it from your document). You see every filled form before it is submitted.
4. **Finds the people who matter.** The head of the team you would join, the recruiter, and the head of HR: from the posting, the company's own site, semantic web search, public records, and (only if you allow it) your own LinkedIn or job-board account.
5. **Finds their email addresses** without depending on any paid service: the company's published addresses, its email pattern, its public code, and its mail server, plus any free email-finder accounts you add. Each address gets a High / Medium / Low confidence with the evidence behind it.
6. **Writes to them** in your voice, in your language, with your CV attached. Each email names the one piece of your work that best proves what the job asks for, with its link only if you have said that link may be shared. Someone you know at the company? It drafts a referral request for you to send first.
7. **Sends only after you say so.** The emails wait in your Drafts folder, your CV attached, and nothing leaves until you open each one, read it and press Send. (Prefer not to open your mail? Optional automatic sending shows the emails on a page in your browser with a code, and nothing leaves until you give your assistant that code.)
8. **Follows up and learns.** It checks for replies, drafts your answer to each, sends one polite nudge after a week, keeps a tracker, and reviews what is working every few replies so the next applications do better. Ask it to sweep your inbox and it goes through every new email about your applications; ask for your board and you get one page with every application, who was contacted, what came back and what is due next: drag a card from Applied to Interview, add notes and interview dates, and add jobs you applied to on your own, all from that page.
9. **Prepares you** for each interview: it researches who will interview you, then plays that person in a mock interview (technical with a hands-on expert, conceptual with a manager, plain-language with a recruiter), opening with "tell me about yourself", and debriefs you with a stronger version of each answer. You can practise for any job you applied to, before an invite arrives.

## What you need

- An AI assistant that can work with files on your computer and run commands. Recommended: **Claude Code** (in the Claude desktop app or the terminal; it needs a paid Claude plan). Codex, Cursor, Gemini CLI and Grok also work (see **Other assistants** below). A chat-only app can do the interview and the writing; you would then submit and send by hand.
- Your CV, ideally as a PDF. A Word or Google Docs file is fine: your assistant shows you how to save it as a PDF.
- A Gmail account to send from. Your assistant puts each email in your Drafts folder, your CV already attached, and you press Send. For that it needs a Gmail app password, created once in about three minutes (your assistant walks you through it); it stays in a file on your computer. Without one, connect Gmail to your assistant (in Claude: Settings → Connectors → Gmail): the drafts still appear, and you drag your CV into each before sending. Connecting Gmail also lets your assistant spot replies.
- Python 3.9 or newer, and Node.js for the browser that fills in application forms. Your assistant installs what is missing during setup, before the one restart it asks of you: reopening it in the kit's folder.
- Optional: an email-finder account (Prospeo, Hunter, Apollo and Tomba have free tiers; Anymail Finder and Findymail are paid), a semantic search key (Exa or Brave, both with free monthly credit). The kit works without any of them.
- Optional: your LinkedIn or job-board login. You decide, use by use, what your assistant may do there.

## How long it takes

- **The easy way, 15 minutes to start:** your CV, the job titles you want and where, then a first shortlist of real jobs. The rest of the setup comes in short steps, each when you need it: connecting your LinkedIn or job-board account right after the first list (3 to 5 minutes), your favourite companies when you search again, and email and the coaching interview the first time you want to apply.
- **First session, 45 to 60 minutes:** your CV, five key questions, a market reality check, and your first shortlist of real jobs.
- **Second session, roughly 1.5 to 2.5 hours, any later day (you can stop and pick up again):** the coaching interview, your accounts and permissions, email setup, and your first application with your assistant explaining each step. The interview asks only what your first application needs; the rest (who you know, your notice period, salary questions on forms) comes up later, one short question at a time, the first time it matters.
- **Or a quick start, roughly 1 to 1.5 hours:** the interview, email drafts, and your first application. Your LinkedIn and job-board accounts and the full list of job sources wait until after that application.
- **After that, about 15 to 25 minutes of your time per application:** you approve the CV changes, approve the form, read the emails in your Drafts folder and press Send.

People changing careers, or applying in two languages, should expect the second session at the long end.

## Start

Open your AI assistant on your own computer, in any folder (Claude desktop app: the **Code** tab, your computer under **Local**), and paste: **Set up the job outreach kit on my computer: print https://raw.githubusercontent.com/philipbergman6-glitch/job-outreach-kit/main/README.md with curl (curl.exe on Windows) and follow its "Set up for an AI assistant".** It puts the kit in a folder named `job-outreach-kit` in your Documents (in your home folder when Documents syncs to iCloud or OneDrive), installs Python and Node.js if they are missing, tells you where, and asks you to open it again in that folder and type **continue**; onboarding starts there.

By hand instead: click the green **Code** button on this page, then **Download ZIP**, and unzip it into Documents (or your home folder, if Documents syncs to the cloud). It unpacks to `job-outreach-kit-main` (on Windows, Extract All puts that inside a second folder of the same name): rename the one that contains `AGENTS.md` to `job-outreach-kit`, open it in your assistant ("Open folder" or "Open project") and type **Read AGENTS.md and start my onboarding.**

### Other assistants

Every assistant below reads the same instructions (`AGENTS.md`).

- **Codex, Cursor, Gemini CLI:** paste the sentence above, as in Claude Code. Codex opens a folder without git read-only: switch to Auto with `/permissions`; it then asks before each command that needs the network (job sites, mail): approve.
- **Grok Build** (xAI's terminal agent, `grok`): open a terminal, run `grok`, paste the sentence above. It reads `AGENTS.md` by itself. Use a current version: builds from before 13 July 2026 uploaded whole project folders to xAI. Your personal files and `.env` (where the app password lives) are excluded from git, which keeps them out of such an upload.
- **Grok Bot** (xAI's bots with their own cloud computer): the kit runs on the bot's computer, not yours, and your files stay there between chats. Send your bot this once, then save it as a skill:
  > Clone https://github.com/philipbergman6-glitch/job-outreach-kit into a folder named job-outreach-kit on your computer. From now on, for anything about my job search, work inside that folder and follow its AGENTS.md exactly. Start my onboarding.

  Then upload your CV in the chat when it asks. Connect Gmail in the bot's plugins (Settings → Plugins → Gmail): it saves drafts, you drag your CV into each and press Send. Keep your Gmail app password off the bot's computer. Job sites distrust logins and form submissions from cloud computers, so with Grok Bot you sign in to LinkedIn and submit applications yourself; the bot gives you a checklist for each.

After onboarding, a few sentences run everything: **"find me jobs"**, **"apply to <link>"**, **"the drafts are sent"**, **"any replies?"**, **"sweep my inbox"**, **"show my board"**, **"how is it going?"**, **"prepare me for the interview"**, **"practise an interview for <company>"**. New jobs from the boards you follow are reported by themselves when a session starts.

## Updating

The kit is new and changes often. To move to a newer version without losing anything:

- **You downloaded the ZIP:** on this page click **Code**, then **Download ZIP** again, and unzip it next to your current folder. From your old folder, copy three things into the new one: the `profile` folder, the `outreach` folder, and the `.env` file. `.env` is hidden because its name starts with a dot: on a Mac, press Cmd + Shift + . (full stop) in Finder to show it; on Windows, in File Explorer choose View → Show → Hidden items. Then open the new folder in your assistant and type **continue**. Keep the old folder until the first session in the new one works, then delete it. Rather not copy by hand? Open the new folder and tell your assistant where the old one is: "copy my profile and outreach from <old folder>"; `.env` you copy yourself, since the kit keeps your assistant out of it.
- **You cloned it with git:** ask your assistant to run `git pull` in the folder. Your personal files are excluded from git, so they stay as they are.

**Something broke?** Because the kit is new, a step can fail on your computer or a job site can change its form. Tell your assistant what you saw, in your own words ("the form would not submit", "a command printed an error"). It is instructed to stop rather than guess, fixes what it can, and writes what it learned about a site into `playbooks/` so the next run goes better. When it cannot fix it, report it on this page's **Issues** tab.

## Your data

Your CV, your answers, the contacts found and the application history are **stored** only in this folder on your computer (`profile/` and `outreach/`). Keep the folder out of iCloud Drive, OneDrive or Dropbox, which would upload them. Both are excluded from git, so they are not uploaded if you push this folder to GitHub. Keys and your Gmail app password live in a file called `.env`, also excluded. In Claude Code, the kit's `.claude/settings.json` keeps your assistant out of it: its file tools may not open it, and a hook refuses shell commands that name it or could reach it by pattern or recursive search. That hook is a heuristic over the command text: a program your assistant wrote could still read the file. The app password opens your whole mailbox, so it belongs only on your own computer: delete it at `myaccount.google.com/apppasswords` and it stops working at once.

What leaves your computer while it works: your AI assistant's provider sees whatever the assistant reads (your CV, your answers, the emails it drafts, any mailbox searches you let it run); an email-finder or search service you add receives the names and company domains it is asked about; a company's mail server is asked whether an address exists (no email is sent); job sites receive your application. Nothing is emailed to anyone until you approve it.

## Good to know

- **The emails are cold emails** to work addresses, about your own application: at most two people per application, and at most one short follow-up a week later. Anyone who asks not to be contacted goes on a do-not-contact list that the kit enforces. There is a daily limit (20 unless you change it).
- **Your accounts, your rules.** LinkedIn's user agreement forbids automated activity on an account and LinkedIn can restrict accounts for it; other sites have similar rules. The kit asks your permission use by use (search jobs, look up people, apply, invite, message), recommends that you click Apply, Connect and Send there yourself, keeps a daily limit per site, and logs every action it takes in `outreach/accounts-log.md`.
- **Checking an address with a mail server** uses port 25, which many home and office networks block. Then the kit relies on the other evidence and says so.
- **You press Send.** Your assistant only saves drafts in your mailbox; nothing leaves until you open a draft and send it. (With the optional automatic sending, a code on a page in your browser plays that role.) In Claude Code, the kit's settings also switch off any send, reply or forward tool of a connected mailbox, so your assistant cannot use them; in other assistants that rests on the kit's instructions alone.
- **The approval code is a safeguard, and you are the other one.** The code lives on a page in your browser and your assistant is instructed never to open it; in Claude Code the kit's settings also refuse shell commands that name the page or could reach it, and an approval not made from your code sends nothing. A program your assistant wrote could still read the page, so read each email on it before giving the code.
- **Permission prompts.** In Claude Code the kit pre-approves its routine work: its own scripts, web searches, the browser, reading your mail and saving drafts. Anything else stops with a question naming the command: choose **Yes** when it fits what you asked for, **No** (and say why) when it does not. `mail.py send` always asks, since that is the moment approved emails leave: choose Yes right after you gave the code, never "don't ask again".

## For the curious

`AGENTS.md` is the entry point your assistant reads. `ONBOARDING.md` is the two-session setup. `flow/` holds the procedures, `playbooks/` what is known about each application site and job source, `scripts/` small Python tools (standard library only: nothing to install beyond Python; the browser tool needs Node.js), `tests/` their tests (`python3 -m unittest discover tests`), `examples/` a fictional person's profile and messages.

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
