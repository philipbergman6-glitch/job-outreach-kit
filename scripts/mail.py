#!/usr/bin/env python3
"""Preview, approve and send application emails. Stdlib only.

Usage:
  mail.py preview <slug>... [--only KEY] [--repeat-ok] [--no-open]
        print what would be sent, and write the owner's preview page (outreach/preview.html,
        opened in their browser). That page, and only that page, carries a one-time approval code.
  mail.py approve --code <code> --quote "..."
        record the owner's green light for exactly what the last preview showed.
        <code> is what the owner read on their page; --quote is their own words.
  mail.py send <slug>...
        send what was approved. Each approval works once and for 30 minutes.
  mail.py confirm <slug> <key> --went|--not-sent --quote "..."
        after "a send ... was never confirmed": record what the owner found in their Sent folder.
        --went: it is there (it counts as sent); --not-sent: it is not (it may be sent again, after
        a new preview and green light). --quote is the owner's own words.
  mail.py cancel [<slug>...] withdraw the waiting preview and any unused approval (all, or the named)
  mail.py test <slug>       send this application's first emails to the owner's own address, [TEST]
  mail.py status <slug>...  approval state and what was sent
  mail.py ledger            every email sent so far, across all applications
  mail.py check <slug>... [--only KEY] [--repeat-ok]
        the drafts route (flow/send.md § Setup B): every refusal preview applies, then print the
        emails to put in the owner's drafts. Writes nothing, approves nothing, needs no .env.
  mail.py draft <slug>... [--only KEY] [--repeat-ok] [--drafted-unsent]
        the drafts route with the CV attached automatically: every refusal check applies, then
        each email is saved, CV attached, in the Drafts folder of the owner's mailbox (IMAP) and
        read back to prove text and attachment arrived unchanged. Sends nothing: the owner opens
        each draft and presses Send. Each saved draft is recorded in outreach/<slug>/drafted.json
        (written by this script only). A rerun leaves a recorded draft that is still in Drafts
        alone, and refuses one that has left Drafts (the owner probably sent it) unless
        --drafted-unsent says they deleted it unsent. A draft to the same recipient with the same
        subject that this script did not save is named, never skipped silently.
        Needs MAIL_ADDRESS and MAIL_APP_PASSWORD in .env.

<slug> = folder name under outreach/ (or a path to that folder; folders elsewhere are refused).
KEY = hm (T1 to the hiring manager), rec (T2 to the recruiter), hm-nudge (N1), rec-nudge (N2),
hm-cv (C1), rec-cv (C2): the CV follow-up, a reply carrying the CV on a first email that went out
by hand without it (messages.md hm_sent / rec_sent: its date and Message-ID); checkin (K1): a reply
on a thread the company started, such as an interview invite, to its writer (messages.md checkin_*).
Without --only, preview takes every email of the application that is due and unsent.
Nudges and check-ins carry the CV when profile.json nudge_attaches_cv is true.

check, preview, approve and send all refuse when: messages.md fails validation; an address is on
outreach/do-not-contact.md; the application is not in yet (log.md Status is anything but
submitted or sent); an email says "today" but `applied` is another day; the same address was
already emailed for another application (--repeat-ok at preview lets the owner decide, with
the fact shown on their page); the daily cap (profile max_emails_per_day) would be passed.
First emails the owner sent themselves (messages.md hm_sent / rec_sent) count as sent for every
one of these rules, in every application; a draft mail.py draft saved counts for one email per
person and one nudge per person. preview, approve and send refuse an email mail.py draft saved
(the owner may have sent it from Drafts) unless preview had --drafted-unsent; check notes it.

Add --profile <profile.json> to use a profile other than profile/profile.json.
Reads MAIL_ADDRESS and MAIL_APP_PASSWORD from <repo>/.env (optional SMTP_HOST, SMTP_PORT;
default smtp.gmail.com:465; for draft, IMAP_HOST, IMAP_PORT, default imap.gmail.com:993).
Hard-fails on anything missing."""
import argparse
import hashlib
import hmac
import html
import imaplib
import json
import mimetypes
import os
import re
import secrets
import smtplib
import ssl
import sys
import time
import webbrowser
from datetime import date, datetime, timedelta, timezone
from email import message_from_bytes, policy
from email.message import EmailMessage
from email.utils import formataddr, formatdate, getaddresses, make_msgid
from pathlib import Path

sys.path[:0] = [d for d in [str(Path(__file__).resolve().parent)] if d not in sys.path]  # python3 -I drops this folder

from _common import CLOUD_FIX, ROOT, die, env, in_cloud, run, shown
from tracker import LOG_COLS, read_table
from validate import SENT_OUTSIDE, check, is_none, load_profile, messages_for, parse, sent_outside

APPROVAL_MINUTES = 30
NUDGE_AFTER_DAYS = 7  # the nudge says "I wrote last week"
CODE_TRIES = 3
CODE_CHARS = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # no 0/O, 1/I/L: 31 signs, 8 of them, about 8.5e11 codes
KDF_ROUNDS = 200_000  # PBKDF2-SHA256 rounds per guess
STAMP = "%Y-%m-%dT%H:%M:%SZ"
OUT = ROOT / "outreach"
PENDING = OUT / "pending.json"
PAGE = OUT / "preview.html"
LOCK = OUT / "send.lock"
LOCK_STALE = 600  # seconds; a running send refreshes the lock before each message
IN = ("submitted", "sent")
FIRST = (("hm", "T1", "N1", "C1"), ("rec", "T2", "N2", "C2"))
KEYS = ["hm", "rec", "hm-nudge", "rec-nudge", "hm-cv", "rec-cv", "checkin"]


# ---------- state files ----------

def now():
    return datetime.now(timezone.utc)


class Damaged(Exception):
    """An application's record cannot be read. Hard-fails (main turns it into HARD-FAIL), except
    where ledger() reads the other applications: there it is a warning naming that folder."""


OWNER_REPAIRS = ("Tell the owner, and stop: this is a state file you never open (AGENTS.md, Green light). "
                 "They open it in a text editor and fix it themselves, keeping every entry")


def stamp(text, where):
    try:
        return datetime.strptime(text, STAMP).replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        raise Damaged(f"{shown(where)}: bad timestamp {text!r}. {OWNER_REPAIRS}")


def minutes_since(text, where):
    age = (now() - stamp(text, where)).total_seconds() / 60
    if age < -2:
        die(f"{shown(where)}: its timestamp {text} is in the future (was the computer's clock changed?). "
            f"Run mail.py cancel, then preview again")
    return age


def text_of(path):
    """A text file the owner or the assistant writes, read as UTF-8; any other encoding is named."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise Damaged(f"{shown(path)} is not UTF-8 text (byte {e.start} cannot be read). Open it in a text editor and "
            f"save it again as UTF-8 (Windows Notepad: Save as, Encoding: UTF-8; Mac TextEdit: Format, "
            f"Make Plain Text, then save as Unicode UTF-8)")


def read_json(path, default, kind):
    if not path.exists():
        return default
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise Damaged(f"{shown(path)} is damaged ({e}). It is part of the record that prevents double sends. {OWNER_REPAIRS}")
    if not isinstance(data, kind):
        raise Damaged(f"{shown(path)} is damaged (wrong shape). {OWNER_REPAIRS}")
    return data


def write_json(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def folder_of(slug):
    p = Path(slug)
    if not p.is_dir():
        p = OUT / slug
    if not p.is_dir():
        die(f"application folder not found: {slug}")
    if not (p / "messages.md").is_file():
        die(f"{shown(p)}/messages.md not found")
    if p.resolve().parent != OUT.resolve():  # elsewhere it would escape the log check, ledger and cap
        die(f"{shown(p)}: an application folder must sit directly in outreach/ (outreach/<slug>/)")
    return p.resolve()


def sent_of(folder):
    path = folder / "sent.json"
    rows = read_json(path, [], list)
    for r in rows:
        if not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in ("key", "to", "at")):
            raise Damaged(f"{shown(path)}: malformed entry {r!r}. {OWNER_REPAIRS}")
        stamp(r["at"], path)
    return rows


def drafted_of(folder):
    """Drafts mail.py draft saved for this application (drafted.json, written by this script only):
    {key, to, subject, at, message_id}, with state "saving" until the draft read back unchanged."""
    path = folder / "drafted.json"
    rows = read_json(path, [], list)
    for r in rows:
        if not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in
                                              ("key", "to", "subject", "at", "message_id")):
            raise Damaged(f"{shown(path)}: malformed entry {r!r}. {OWNER_REPAIRS}")
        stamp(r["at"], path)
    return rows


def drafted_entry(folder, item):
    hits = [r for r in drafted_of(folder) if r["key"] == item["key"] and r["to"].lower() == item["to"].lower()]
    return hits[-1] if hits else None


def sent_by_hand(folder):
    """First emails the owner sent themselves (from drafts, or their own mail app), recorded in
    messages.md as hm_sent / rec_sent. Read from the front matter alone, so one application's
    unfinished draft text never blocks the others."""
    path = folder / "messages.md"
    if not path.is_file():
        return []
    m = re.match(r"---\n(.*?)\n---\n", text_of(path).replace("\r\n", "\n"), re.S)
    if not m:
        return []
    meta = {k.strip(): v.strip() for k, _, v in (line.partition(":") for line in m.group(1).splitlines())}
    out = []
    for side in ("hm", "rec"):
        v = meta.get(f"{side}_sent", "")
        if not v or is_none(v):
            continue
        hit = SENT_OUTSIDE.fullmatch(v)
        if not hit:
            raise Damaged(f"{shown(path)}: {side}_sent is '{v}'; write the date it went, then its <Message-ID> when known "
                f"(flow/messages.md)")
        to = meta.get(f"{side}_email", "")
        if not to or is_none(to):
            raise Damaged(f"{shown(path)}: {side}_sent is set but {side}_email names no address")
        out.append({"key": side, "to": to, "at": f"{hit.group(1)}T12:00:00Z", "outside": True,
                    "message_id": hit.group(2) or ""})
    return out


def ledger(extra=(), drafts=False):
    """[(folder, sent entry)] across every application folder: what mail.py sent, plus first
    emails the owner sent by hand (an entry with "outside": True). drafts=True: also every draft
    mail.py draft saved (an entry with "drafted": True), which the owner may have sent since."""
    folders = sorted(p.resolve() for p in OUT.iterdir() if p.is_dir()) if OUT.is_dir() else []
    folders += [f for f in extra if f not in folders]
    rows = []
    for f in folders:
        try:
            mine, hand = sent_of(f), sent_by_hand(f)
            saved = drafted_of(f) if drafts else []
        except Damaged as e:
            if f in extra:  # an application this run works on: its own record must be sound
                raise
            print(f"WARNING: outreach/{f.name}/ left out of the record of sent emails: {e}. Until it is "
                  f"fixed its emails count toward neither the daily cap nor one email per person, and "
                  f"mail.py refuses that application", file=sys.stderr)
            continue
        rows += [(f, r) for r in mine]
        rows += [(f, r) for r in hand
                 if not any(x["key"] == r["key"] and x["to"].lower() == r["to"].lower() for x in mine)]
        rows += [(f, dict(r, drafted=True)) for r in saved]
    return rows


def blocked():
    p = OUT / "do-not-contact.md"
    out = set()
    if p.exists():
        for n, line in enumerate(text_of(p).splitlines(), start=1):
            line = line.strip()
            if not line or line[0] in "#>":
                continue
            found = [x.strip("'.") for x in re.findall(r"[\w.+'-]*@[\w-]+(?:\.[\w-]+)+", line)]
            if not found:
                die(f"{shown(p)} line {n}: no address (name@company.com) or company (@company.com) found in "
                    f"{line!r}. Fix the line; notes go after the address, comments start with >")
            out.update(x.lower() for x in found)
    return out


# ---------- what could be sent ----------

def candidates(folder, profile):
    """Validate, then list every email this application defines, each with `skip` = why it
    cannot go now (None = it can)."""
    path = folder / "messages.md"
    text_of(path)  # an encoding error names the file before validation reads it
    violations, _ = check(path, profile)
    if violations:
        die(f"{shown(path)} fails validation:\n - " + "\n - ".join(violations))
    meta, secs = parse(path)
    sent = sent_of(folder)

    def last(keys, to):
        hits = [r for r in sent if r["key"] in keys and r["to"].lower() == to.lower()]
        return hits[-1] if hits else None

    def went(r):
        if r.get("outside"):
            return f"sent outside this script on {r['at'][:10]} (messages.md {r['key']}_sent)"
        if r.get("state") == "sending":
            return (f"a send to this address started {r['at']} and was never confirmed: the owner "
                    f"checks their Sent folder and decides")
        return f"already sent {r['at']}"

    items = []
    for key, sec, nsec, csec in FIRST:
        to = meta[f"{key}_email"]
        if is_none(to):
            continue
        subj, body = secs[sec]
        base = dict(to=to, name=meta[f"{key}_name"], conf=meta[f"{key}_email_confidence"])
        done = last(("hm", "rec"), to)
        outside = sent_outside(meta, key)
        if not done and outside:  # the owner sent it by hand: nudges and the CV follow-up reply to it
            done = {"key": key, "to": to, "at": f"{outside[0]}T00:00:00Z", "message_id": outside[1],
                    "outside": True}
        items.append(dict(base, key=key, subject=subj, body=body, attach=True, first=True, reply_to=None,
                          skip=went(done) if done else None))
        if csec in secs and not is_none(secs[csec][1]):
            cdone = last((key + "-cv",), to)
            if cdone:
                why = went(cdone)
            elif not done or not done.get("outside"):
                why = (f"a CV follow-up is for a first email sent outside this script ({key}_sent); "
                       f"this script's own first email already carries the CV")
            elif not done.get("message_id"):
                why = f"{key}_sent has no <Message-ID> to reply to: add it after the date"
            else:
                why = None
            items.append(dict(base, key=key + "-cv", subject="Re: " + subj, body=secs[csec][1], attach=True,
                              first=False, reply_to=done.get("message_id") if done else None, skip=why))
        if nsec in secs and not is_none(secs[nsec][1]):
            ndone = last(("hm-nudge", "rec-nudge"), to)
            if ndone:
                why = went(ndone)
            elif not done:
                why = "the first email to this address has not been sent"
            elif done.get("state") == "sending" and not done.get("outside"):
                why = went(done)
            elif now() - stamp(done["at"], folder / "sent.json") < timedelta(days=NUDGE_AFTER_DAYS):
                why = f"the first email went {done['at']}; a nudge waits {NUDGE_AFTER_DAYS} days"
            elif not done.get("message_id"):
                why = "the first email has no recorded message id to reply to"
            else:
                why = None
            items.append(dict(base, key=key + "-nudge", subject="Re: " + subj, body=secs[nsec][1],
                              attach=profile["nudge_attaches_cv"], first=False,
                              reply_to=done.get("message_id") if done else None, skip=why))
    if "K1" in secs and not is_none(secs["K1"][1]):
        to = meta["checkin_email"]
        prev = last(("checkin",), to)
        if prev and prev.get("state") == "sending":
            why = went(prev)
        elif (prev and prev.get("reply_to") == meta["checkin_reply_to"]
              and now() - stamp(prev["at"], folder / "sent.json") < timedelta(days=NUDGE_AFTER_DAYS)):
            # a new checkin_reply_to answers a newer email from them: they wrote back, so no wait
            why = (f"a check-in went to {to} on {prev['at'][:10]}; the next one waits {NUDGE_AFTER_DAYS} days, "
                   f"unless it answers a newer email from them (a new checkin_reply_to)")
        else:
            why = None
        subj, body = secs["K1"]
        items.append(dict(to=to, name=meta["checkin_name"], conf=meta["checkin_email_confidence"],
                          key="checkin", subject=subj, body=body, attach=profile["nudge_attaches_cv"],
                          first=False, reply_to=meta["checkin_reply_to"], skip=why))
    return meta, items


def choose(items, only, name):
    if only:
        hit = [i for i in items if i["key"] == only]
        if not hit:
            die(f"{name}: no {only} email exists (no address, or no text for it in messages.md)")
        if hit[0]["skip"]:
            die(f"{name}: {only}: {hit[0]['skip']}")
        return hit
    todo = [i for i in items if not i["skip"]]
    if not todo:
        state = "; ".join(f"{i['key']}: {i['skip']}" for i in items) or "no contact has an address (LinkedIn texts only)"
        die(f"{name}: nothing to send. {state}")
    return todo


def what_went(f, r):
    if r.get("drafted"):
        return f"a draft to {r['to']} was saved on {r['at'][:10]} for {f.name} (mail.py draft; the owner may have sent it)"
    return f"{r['to']} was already emailed on {r['at'][:10]} for {f.name}"


def guard(folder, meta, items, profile, repeat_ok, book, bl):
    """Refuse anything the owner should not be sending. Adds `note` to items shown with a warning.
    book: every application's sent emails and saved drafts (ledger(drafts=True))."""
    for i in items:
        addr = i["to"].lower()
        if addr in bl or "@" + addr.split("@")[1] in bl:
            die(f"{folder.name}: {i['to']} is on outreach/do-not-contact.md")
    for i in items:
        if not i["key"].endswith("-nudge"):
            continue
        prior = [(f, r) for f, r in book if f != folder and r["key"].endswith("-nudge")
                 and r["to"].lower() == i["to"].lower()]
        if prior:
            f, r = prior[-1]
            how = "had a nudge drafted (mail.py draft)" if r.get("drafted") else "already had a nudge"
            die(f"{folder.name}: {i['to']} {how} on {r['at'][:10]} for {f.name}: one nudge per person, "
                f"ever (flow/messages.md)")
    firsts = [i for i in items if i["first"]]
    if not firsts and not any(i["key"] == "checkin" for i in items):
        return
    if folder.parent == OUT and meta["channel"] != "email":
        rows = [r for r in read_table(OUT / "log.md", LOG_COLS)
                if re.split(r"[\\/]", r["Folder"].strip("`/\\ "))[-1] == folder.name]
        if not rows:
            die(f"{folder.name}: no row in outreach/log.md whose Folder cell is outreach/{folder.name}/")
        if rows[-1]["Status"] not in IN:
            die(f"{folder.name}: log.md Status is '{rows[-1]['Status']}'. Emails go out only once the "
                f"application is in: Status must be one of {IN}")
    if meta["channel"] != "email" and date.fromisoformat(meta["applied"]) != date.today():
        for i in firsts:
            for w in messages_for(profile, meta)["today_words"]:
                if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", i["body"], re.I):
                    die(f"{folder.name}: the {i['key']} email says '{w}' but the application went in on "
                        f"{meta['applied']}. Write the real day (flow/messages.md, Tone 9)")
    for i in firsts:
        prior = [(f, r) for f, r in book if f != folder and r["to"].lower() == i["to"].lower()]
        if prior:
            f, r = prior[-1]
            fact = what_went(f, r)
            if not repeat_ok:
                die(f"{folder.name}: {fact}. Tell the owner. To write to them again anyway, rerun "
                    f"preview with --repeat-ok: their preview page will show this fact")
            i["note"] = fact


def digest(folder, meta, profile):
    """Everything that decides what is sent: the texts, the CV, and the profile as loaded (the From
    name and address, whether a nudge carries the CV, the rules the texts were checked against)."""
    h = hashlib.sha256()
    for part in ((folder / "messages.md").read_bytes(), (folder / meta["cv"]).read_bytes(),
                 json.dumps(profile, sort_keys=True, default=str).encode()):
        h.update(hashlib.sha256(part).digest())
    return h.hexdigest()


def gather(slugs, profile, pick, repeat_ok, drafted="refuse", drafted_unsent=lambda f: False):
    """[(app dict)] for the named applications. pick(folder, items) selects; repeat_ok(folder) -> bool.
    An item mail.py draft already saved: drafted="refuse" (the script route: the owner may have sent
    it from Drafts) unless drafted_unsent(folder); "note" (check) shows it; "draft" leaves it to
    cmd_draft. Each such item carries `drafted`, its drafted.json entry."""
    folders = [folder_of(s) for s in slugs]
    if len(set(folders)) != len(folders):
        die("the same application is named twice")
    people, bl = ledger(folders, drafts=True), blocked()
    book = [(f, r) for f, r in people if not r.get("drafted")]
    apps, seen = [], {}
    for f in folders:
        meta, every = candidates(f, profile)
        items = pick(f, every)
        hm = next((i for i in every if i["key"] == "hm"), None)
        if hm and not hm["skip"] and any(i["key"] == "rec" for i in items) and hm not in items:
            die(f"{f.name}: the recruiter email tells {meta['rec_name']} you also wrote to {meta['hm_name']}, "
                f"but the email to {meta['hm_name']} has not gone. Send both together (preview without "
                f"--only), or send the manager's first")
        for i in items:
            i["drafted"] = drafted_entry(f, i)
            if i["drafted"] and drafted == "refuse" and not drafted_unsent(f):
                d = i["drafted"]
                die(f"{f.name} {i['key']}: a draft of this email to {i['to']} was saved in the owner's Drafts on "
                    f"{d['at'][:10]} (mail.py draft), so they may have sent it. Ask them to look in their Sent "
                    f"folder. Sent: record it (flow/send.md § Setup B step 5) and send nothing. Not sent: they "
                    f"delete the draft, then preview with --drafted-unsent (--only {i['key']})")
            if i["drafted"] and drafted == "note":
                i["draft_note"] = (f"a draft of this email was saved in Drafts on {i['drafted']['at'][:10]}; "
                             f"mail.py draft leaves it alone while it is there")
        guard(f, meta, items, profile, repeat_ok(f), people, bl)
        for i in items:
            other = seen.setdefault(i["to"].lower(), f.name)
            if other != f.name:
                die(f"{i['to']} would get an email from both {other} and {f.name}: one person gets "
                    f"one email. Set that address to none in one of them")
        apps.append(dict(folder=f, meta=meta, items=items, sha=digest(f, meta, profile)))
    return apps, book


def cap_check(profile, book, n):
    done = sum(stamp(r["at"], "sent.json").astimezone().date() == date.today() for _, r in book)
    cap = profile["max_emails_per_day"]
    if done + n > cap:
        die(f"daily cap: {done} sent today + {n} now > {cap} (profile max_emails_per_day). "
            f"Send fewer, or tomorrow")


# ---------- SMTP ----------

CERT_HINT = (". This Python cannot check secure connections: a python.org install on a Mac needs its "
             "'Install Certificates.command' run once; on a work network, the network may be inspecting "
             "secure traffic (flow/tools.md § Python setup)")


def unreachable(host, port, e):
    """die() for a connection that failed: the certificate fix, or the cloud session's, when either applies."""
    hint = CERT_HINT if isinstance(e, ssl.SSLCertVerificationError) else ""
    die(f"cannot reach {host}:{port}: {e}{hint}" + (f". {CLOUD_FIX}" if in_cloud() else ""))


def build(profile, sender, item, cv_path, to=None, subject=None, body=None):
    msg = EmailMessage()
    msg["From"] = formataddr((profile["name"], sender))
    msg["To"] = to or item["to"]
    msg["Subject"] = subject or item["subject"]
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=sender.split("@")[1])
    if item["reply_to"]:
        msg["In-Reply-To"] = item["reply_to"]
        msg["References"] = item["reply_to"]
    msg.set_content((body or item["body"]) + "\n")
    if item["attach"]:
        ctype = mimetypes.guess_type(cv_path.name)[0] or "application/octet-stream"
        main_t, sub_t = ctype.split("/", 1)
        msg.add_attachment(cv_path.read_bytes(), maintype=main_t, subtype=sub_t, filename=cv_path.name)
    return msg


def sender_cfg(profile):
    cfg = env("MAIL_ADDRESS", "MAIL_APP_PASSWORD")
    if cfg["MAIL_ADDRESS"].lower() != profile["email"].lower():
        die(f"MAIL_ADDRESS in .env ({cfg['MAIL_ADDRESS']}) differs from profile email ({profile['email']})")
    cfg["host"] = cfg.get("SMTP_HOST") or "smtp.gmail.com"
    try:
        cfg["port"] = int(cfg.get("SMTP_PORT") or 465)
    except ValueError:
        die(f"SMTP_PORT in .env must be a number, got {cfg.get('SMTP_PORT')!r}")
    if cfg["host"] == "smtp.gmail.com":  # Google shows app passwords in four spaced groups
        cfg["MAIL_APP_PASSWORD"] = "".join(cfg["MAIL_APP_PASSWORD"].split())
    return cfg


def smtp_send(cfg, msgs):
    host, port = cfg["host"], cfg["port"]
    ctx = ssl.create_default_context()
    try:
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, context=ctx, timeout=60)
        else:
            server = smtplib.SMTP(host, port, timeout=60)
            server.starttls(context=ctx)
        with server:
            server.login(cfg["MAIL_ADDRESS"], cfg["MAIL_APP_PASSWORD"])
            for msg, hooks in msgs:
                hooks("before")
                try:
                    server.send_message(msg)
                except (smtplib.SMTPRecipientsRefused, smtplib.SMTPResponseException):
                    hooks("undo")  # the server answered with a refusal: nothing was taken
                    raise
                except BaseException as e:  # the line broke: the server may already have the email
                    hooks("unsure", e)
                    raise
                hooks("after")
    except smtplib.SMTPAuthenticationError as e:
        die(f"the mail server refused the login ({e.smtp_code}). Check MAIL_ADDRESS and the app "
            f"password in .env (flow/send.md § Setup)")
    except smtplib.SMTPException as e:
        die(f"SMTP error: {e}")
    except OSError as e:
        unreachable(host, port, e)


# ---------- IMAP drafts ----------

LIST_ROW = re.compile(rb'\((?P<flags>[^)]*)\) (?:"(?:[^"\\]|\\.)*"|NIL) (?P<name>.+)$', re.I)


def imap_cfg(profile):
    cfg = sender_cfg(profile)
    host = cfg.get("IMAP_HOST") or ("imap.gmail.com" if cfg["host"] == "smtp.gmail.com" else "")
    if not host:
        die("IMAP_HOST missing in .env: with your own SMTP_HOST, also set IMAP_HOST (and IMAP_PORT when "
            "it is not 993) from your mail provider's help page")
    try:
        cfg["imap_port"] = int(cfg.get("IMAP_PORT") or 993)
    except ValueError:
        die(f"IMAP_PORT in .env must be a number, got {cfg.get('IMAP_PORT')!r}")
    cfg["imap_host"] = host
    if host == "imap.gmail.com":
        cfg["MAIL_APP_PASSWORD"] = "".join(cfg["MAIL_APP_PASSWORD"].split())
    return cfg


def quoted(name):
    if name.startswith('"') and name.endswith('"') and len(name) > 1:
        return name
    return '"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'


def ok(reply, what):
    typ, data = reply
    if typ != "OK":
        die(f"the mail server refused to {what}: {data!r}")
    return data


def drafts_box(imap):
    """The mailbox's Drafts folder, by its \\Drafts flag (its name differs by language: [Gmail]/Entwürfe)."""
    boxes = []
    for row in ok(imap.list(), "list its folders") or []:
        if isinstance(row, tuple):  # a name sent as a literal: (b'(\\Drafts) "/" {6}', b'Drafts')
            m = LIST_ROW.match(row[0])
            name = quoted(row[1].decode("utf-8", "replace")) if m else None
        else:
            m = LIST_ROW.match(row or b"")
            name = m.group("name").decode("utf-8", "replace").strip() if m else None
        if m:
            boxes.append((m.group("flags").decode("ascii", "replace").lower().split(), name))
    for flags, name in boxes:
        if "\\drafts" in flags:
            return name
    for flags, name in boxes:
        if name.strip('"').lower() == "drafts":
            return name
    die(f"no Drafts folder in this mailbox (folders: {[n for _, n in boxes]}). Save the drafts "
        f"through the mail tool instead (flow/send.md § Setup B)")


def mail_key(to, subject):
    return (frozenset(a.lower() for _, a in getaddresses([str(to or "")]) if a), str(subject or "").strip())


def drafts_there(imap, box):
    """[(mail_key, Message-ID)] of every draft already in the folder."""
    n = int((ok(imap.select(quoted(box)), f"open {box}") or [b"0"])[0] or 0)
    if not n:
        return []
    out = []
    for part in ok(imap.fetch("1:*", "(BODY.PEEK[HEADER.FIELDS (TO SUBJECT MESSAGE-ID)])"), "read the drafts"):
        if isinstance(part, tuple):
            h = message_from_bytes(part[1], policy=policy.default)
            out.append((mail_key(h["To"], h["Subject"]), str(h["Message-ID"] or "").strip()))
    return out


def read_back(imap, box, mid):
    """The stored draft whose Message-ID is mid, parsed; None when the folder has no such draft."""
    ok(imap.select(quoted(box)), f"open {box}")
    uids = (ok(imap.uid("SEARCH", None, "HEADER", "Message-ID", quoted(mid)), "search the drafts")
            or [b""])[0].split()
    if not uids:
        return None
    for part in ok(imap.uid("FETCH", uids[-1], "(BODY.PEEK[])"), "read the draft back"):
        if isinstance(part, tuple):
            return message_from_bytes(part[1], policy=policy.default)
    return None


def same_text(a, b):
    """Equal once line endings (a server stores CRLF) and spaces at line ends are set aside."""
    def norm(s):
        return "\n".join(line.rstrip() for line in re.split(r"\r\n|\r|\n", s)).strip()
    return norm(a) == norm(b)


def proof(stored, item, cv):
    """Why the stored draft differs from what check showed, or None when it matches."""
    if stored is None:
        return "it is not in the Drafts folder after saving"
    if mail_key(stored["To"], stored["Subject"]) != mail_key(item["to"], item["subject"]):
        return "its recipient or subject changed"
    body = stored.get_body(("plain",))
    if body is None or not same_text(body.get_content(), item["body"]):
        return "its text changed"
    files = [p.get_payload(decode=True) for p in stored.iter_attachments()]
    if not item["attach"]:
        return "it carries an attachment it should not" if files else None
    want = hashlib.sha256(cv.read_bytes()).hexdigest()
    if [hashlib.sha256(f or b"").hexdigest() for f in files] != [want]:
        return f"its attachment is not {cv.name} byte for byte"
    return None


def imap_open(cfg):
    host, port = cfg["imap_host"], cfg["imap_port"]
    try:
        imap = imaplib.IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=60)
    except OSError as e:
        unreachable(host, port, e)
    try:
        imap.login(cfg["MAIL_ADDRESS"], cfg["MAIL_APP_PASSWORD"])
    except imaplib.IMAP4.error as e:
        die(f"the mail server refused the login ({e}). Check MAIL_ADDRESS and the app password in .env "
            f"(flow/send.md § Setup B)")
    return imap


# ---------- commands ----------

def show(apps, profile):
    for x in apps:
        cv = x["folder"] / x["meta"]["cv"]
        for i in x["items"]:
            print("=" * 72)
            print(f"{x['meta']['company']}, {x['meta']['role']}   [{x['folder'].name} {i['key']}]")
            print(f"To:         {i['name']} <{i['to']}>   (address confidence {i['conf']})")
            if i.get("note"):
                print(f"WARNING:    {i['note']}")
            if i.get("draft_note"):
                print(f"NOTE:       {i['draft_note']}")
            print(f"From:       {profile['name']} <{profile['email']}>")
            print(f"Subject:    {i['subject']}")
            att = cv.name + f" ({max(1, cv.stat().st_size // 1024)} KB)" if i["attach"] else "none"
            print(f"Attachment: {att}" + (f"   (sent as a reply on {reply_label(i)})" if i["reply_to"] else ""))
            print("-" * 72)
            print(i["body"])
    print("=" * 72)


def reply_label(i):
    return "their email in this thread" if i["key"] == "checkin" else "the first email"


def page(apps, profile, code):
    e = html.escape
    n = sum(len(x["items"]) for x in apps)
    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
           "<title>Emails waiting for your approval</title><style>",
           "body{font:16px/1.5 system-ui,sans-serif;max-width:760px;margin:2em auto;padding:0 1em;color:#111;background:#fff}",
           ".mail{border:1px solid #bbb;border-radius:8px;padding:1em;margin:1em 0}",
           "pre{white-space:pre-wrap;font:inherit;border-top:1px solid #ddd;padding-top:1em}",
           ".warn{color:#a00000;font-weight:600}.box{border:2px solid #111;border-radius:8px;padding:1em}",
           ".code{font-size:1.6em;font-weight:700;letter-spacing:.05em}",
           "</style></head><body>",
           f"<h1>{n} email{'s' if n != 1 else ''} waiting for your approval</h1>",
           f"<p>Nothing has been sent. Read each one. Made {e(now().strftime('%Y-%m-%d %H:%M'))} UTC; "
           f"the code below works for {APPROVAL_MINUTES} minutes.</p>"]
    for x in apps:
        cv = x["folder"] / x["meta"]["cv"]
        for i in x["items"]:
            att = (e(cv.name) if i["attach"] else "none") + (f" (sent as a reply on {e(reply_label(i))})"
                                                              if i["reply_to"] else "")
            warn = f'<p class="warn">Warning: {e(i["note"])}</p>' if i.get("note") else ""
            out.append(
                f'<div class="mail"><h2>{e(x["meta"]["company"])}: {e(x["meta"]["role"])}</h2>{warn}'
                f'<p><b>To:</b> {e(i["name"])} &lt;{e(i["to"])}&gt; (address confidence: {e(i["conf"])})<br>'
                f'<b>From:</b> {e(profile["name"])} &lt;{e(profile["email"])}&gt;<br>'
                f'<b>Subject:</b> {e(i["subject"])}<br><b>Attachment:</b> {att}</p>'
                f'<pre>{e(i["body"])}</pre></div>')
    out.append(f'<div class="box"><h2>To send all of the above</h2><p>Tell your assistant:</p>'
               f'<p class="code">send {code}</p>'
               f"<p>To change or hold anything, tell your assistant in your own words instead. "
               f"After any change you get a new page and a new code.</p></div></body></html>")
    return "\n".join(out)


def new_code():
    c = "".join(secrets.choice(CODE_CHARS) for _ in range(8))
    return f"{c[:4]}-{c[4:]}"


def read_code(text):
    """The owner's words ("send K7MQ-4XRT", "k7mq 4xrt") → the code's 8 characters, or None."""
    for t in (text or "", re.sub(r"^\s*send\s+", "", text or "", flags=re.I)):
        t = re.sub(r"[\s-]", "", t).upper()
        if len(t) == 8 and all(ch in CODE_CHARS for ch in t):
            return t
    return None


def code_key(salt, code):
    """Derivable only from the code on the owner's page; slow, so pending.json cannot be searched for it."""
    return hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(salt), KDF_ROUNDS)


def check_of(key):
    return hashlib.sha256(key).hexdigest()


def carries_code(ap, pend, folder):
    """approval.json holds the key that only the owner's code derives, for the preview pending.json
    records: a hand-written one, even with the messages' correct sha256, does not."""
    entry = next((p for p in (pend or {}).get("apps", []) if Path(p["folder"]) == folder), None)
    if not pend or not pend.get("approved") or not entry or entry["sha"] != ap.get("sha256") \
            or entry["keys"] != ap.get("keys") or not isinstance(ap.get("proof"), str):
        return False
    try:
        key = bytes.fromhex(ap["proof"])
    except ValueError:
        return False
    return hmac.compare_digest(check_of(key), pend["check"])


def settle_pending():
    """Once an approval is used, drop its application from pending.json; delete the file when none is left."""
    pend = read_json(PENDING, None, dict)
    if not pend or not pend.get("approved"):
        return
    left = [p for p in pend["apps"] if (Path(p["folder"]) / "approval.json").exists()]
    if left:
        write_json(PENDING, dict(pend, apps=left))
    else:
        PENDING.unlink()


def cmd_preview(a, profile):
    if a.only and len(a.slugs) != 1:
        die("--only works with one application at a time")
    apps, book = gather(a.slugs, profile, lambda f, items: choose(items, a.only, f.name),
                        lambda f: a.repeat_ok, drafted_unsent=lambda f: a.drafted_unsent)
    n = sum(len(x["items"]) for x in apps)
    cap_check(profile, book, n)
    # a new preview replaces the earlier code, and with it every approval that code gave
    old = read_json(PENDING, None, dict) or {}
    for f in [Path(p["folder"]) for p in old.get("apps", [])] + [x["folder"] for x in apps]:
        (f / "approval.json").unlink(missing_ok=True)
    code, salt = new_code(), secrets.token_hex(16)
    OUT.mkdir(exist_ok=True)
    write_json(PENDING, {
        "created": now().strftime(STAMP), "salt": salt, "check": check_of(code_key(salt, code.replace("-", ""))),
        "approved": None, "tries": 0, "repeat_ok": bool(a.repeat_ok), "drafted_unsent": bool(a.drafted_unsent),
        "apps": [{"folder": str(x["folder"]), "sha": x["sha"], "keys": [i["key"] for i in x["items"]]}
                 for x in apps]})
    PAGE.write_text(page(apps, profile, code), encoding="utf-8")
    show(apps, profile)
    opened = False if a.no_open else webbrowser.open(PAGE.as_uri())
    print(f"{n} email(s). Nothing was sent.")
    print(f"Owner's preview page: {PAGE}" + (" (opened in their browser)" if opened else
          " (NOT opened: ask the owner to open this file themselves)"))
    print("The approval code is on that page only. The owner reads it there and tells you; "
          "that page is theirs to open, not yours.")


def cmd_approve(a, profile):
    if a.slugs:
        die("approve takes no application names: it covers exactly what the last preview showed")
    if not a.quote or not a.quote.strip():
        die("approve needs --quote with the owner's approving words, verbatim")
    pend = read_json(PENDING, None, dict)
    if not pend or pend.get("approved"):
        die("no preview is waiting. Run preview; the owner reads their page and gives you its code")
    age = minutes_since(pend.get("created"), PENDING)
    if age > APPROVAL_MINUTES:
        PENDING.unlink()
        die(f"that preview is {int(age)} minutes old (limit {APPROVAL_MINUTES}). Run preview again")
    code = read_code(a.code)
    if not code:
        die(f"{a.code!r} is not a code: the page shows 8 letters and digits, like K7MQ-4XRT. That cost no "
            f"try; ask the owner to read the code on their page")
    key = code_key(pend["salt"], code)
    if not hmac.compare_digest(check_of(key), pend["check"]):
        pend["tries"] += 1
        if pend["tries"] >= CODE_TRIES:
            PENDING.unlink()
            die("wrong code, and that was the last try: this preview is cancelled. Run preview again")
        write_json(PENDING, pend)
        die(f"wrong code (try {pend['tries']} of {CODE_TRIES}). The code is on the owner's preview "
            f"page; ask them to read it to you")
    want = {Path(p["folder"]): p for p in pend["apps"]}
    apps, _ = gather([p["folder"] for p in pend["apps"]], profile,
                     lambda f, items: [i for i in items if i["key"] in want[f]["keys"] and not i["skip"]],
                     lambda f: pend["repeat_ok"], drafted_unsent=lambda f: bool(pend.get("drafted_unsent")))
    for x in apps:
        p = want[x["folder"]]
        if x["sha"] != p["sha"] or [i["key"] for i in x["items"]] != p["keys"]:
            PENDING.unlink()
            die(f"{x['folder'].name} changed after the preview the owner read. Run preview again")
    at = now().strftime(STAMP)
    for x in apps:
        write_json(x["folder"] / "approval.json", {
            "sha256": x["sha"], "at": at, "quote": a.quote.strip(), "repeat_ok": pend["repeat_ok"],
            "drafted_unsent": bool(pend.get("drafted_unsent")), "proof": key.hex(),
            "keys": [i["key"] for i in x["items"]], "recipients": [i["to"] for i in x["items"]]})
        print(f"approved {x['folder'].name}: {[i['to'] for i in x['items']]}")
    write_json(PENDING, dict(pend, approved=at))  # kept: send checks each approval's proof against it
    print(f"valid {APPROVAL_MINUTES} minutes, for one send: "
          f"mail.py send {' '.join(x['folder'].name for x in apps)}")


def cmd_send(a, profile):
    with send_lock():  # before the checks, so two runs cannot both pass them
        _send(a, profile)


def _send(a, profile):
    want = {}
    pend = read_json(PENDING, None, dict)
    for s in a.slugs:
        f = folder_of(s)
        ap = read_json(f / "approval.json", None, dict)
        if not ap:
            die(f"{f.name}: not approved, or its approved emails have already gone (mail.py status "
                f"{f.name}). Otherwise: preview, the owner reads their page and gives you its code, approve")
        if not carries_code(ap, pend, f):
            die(f"{f.name}: its approval is not the owner's code: mail.py approve did not write it for the "
                f"preview now waiting. Nothing was sent. Tell the owner; then preview, the owner reads "
                f"their page and gives you its code, approve")
        age = minutes_since(ap.get("at"), f / "approval.json")
        if age > APPROVAL_MINUTES:
            die(f"{f.name}: the approval is {int(age)} minutes old (limit {APPROVAL_MINUTES}). "
                f"Preview again and get a new green light")
        want[f] = ap
    apps, book = gather(a.slugs, profile,
                        lambda f, items: [i for i in items if i["key"] in want[f]["keys"] and not i["skip"]],
                        lambda f: bool(want[f].get("repeat_ok")),
                        drafted_unsent=lambda f: bool(want[f].get("drafted_unsent")))
    for x in apps:
        if want[x["folder"]]["sha256"] != x["sha"]:
            die(f"{x['folder'].name}: messages.md, the CV or profile.json changed after approval. "
                f"Preview again and get a new green light")
        if not x["items"]:
            die(f"{x['folder'].name}: nothing left to send: everything approved has already gone")
    cap_check(profile, book, sum(len(x["items"]) for x in apps))
    cfg = sender_cfg(profile)

    def record(x, i, mid, last):
        path = x["folder"] / "sent.json"
        entry = {"key": i["key"], "to": i["to"], "at": now().strftime(STAMP), "message_id": mid}
        if i["key"] == "checkin":
            entry["reply_to"] = i["reply_to"]
        where = f"{x['folder'].name} {i['key']}: {i['to']}"
        known = {(r["at"], r.get("message_id")) for r in sent_of(x["folder"])}  # what the checks saw

        def hooks(stage, error=None):
            if stage == "unsure":  # keep the 'sending' record: it blocks a resend
                die(f"{where}: the connection broke while sending ({error}). The email may have gone. "
                    f"The record says 'sending', which blocks any resend of it. Tell the owner: they "
                    f"check their Sent folder for it (flow/send.md, 'a send … was never confirmed')")
            rows = [r for r in sent_of(x["folder"]) if r.get("message_id") != mid]
            if stage == "before":
                LOCK.touch()  # a lock left untouched for 10 minutes counts as abandoned
                prior = [r for r in rows if (r["at"], r.get("message_id")) not in known
                         and r["key"] == i["key"] and r["to"].lower() == i["to"].lower()]
                if prior:  # recorded since this run started its checks: another run, or a repair
                    die(f"{where}: already sent {prior[-1]['at']} (sent.json changed while this batch was "
                        f"going). Not sent again. Run mail.py status {x['folder'].name} and tell the owner")
            try:
                if stage == "before":  # written first, so a crash can never lead to a second send
                    write_json(path, rows + [dict(entry, state="sending")])
                elif stage == "undo":
                    write_json(path, rows)
                else:
                    write_json(path, rows + [entry])
                    print(f"sent {where}")
                    if last:  # an approval works once
                        (x["folder"] / "approval.json").unlink(missing_ok=True)
            except OSError as e:
                if stage == "before":
                    die(f"cannot write {shown(path)} ({e}). Nothing was sent to {i['to']}. Is the folder "
                        f"locked by a sync or antivirus program?")
                die(f"{where}: the email {'WAS SENT' if stage == 'after' else 'was NOT sent'} but {shown(path)} "
                    f"could not be updated ({e}). The record still says 'sending', which blocks any "
                    f"resend. Tell the owner")
        return hooks

    msgs = []
    for x in apps:
        cv = x["folder"] / x["meta"]["cv"]
        for n, i in enumerate(x["items"]):
            msg = build(profile, cfg["MAIL_ADDRESS"], i, cv)
            msgs.append((msg, record(x, i, msg["Message-ID"], n == len(x["items"]) - 1)))
    try:
        smtp_send(cfg, msgs)
    finally:
        settle_pending()
    print(f"done: {len(msgs)} email(s) sent")


class send_lock:
    """One send at a time: a second run started while one is going would send everything twice."""

    def __enter__(self):
        if LOCK.exists() and time.time() - LOCK.stat().st_mtime > LOCK_STALE:  # left by a crash
            LOCK.unlink()
        try:
            os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        except FileExistsError:
            die("another send is running (outreach/send.lock exists). Wait for it to finish, "
                "then check mail.py status")

    def __exit__(self, *exc):
        LOCK.unlink(missing_ok=True)


def cmd_confirm(a, profile):
    with send_lock():  # never while a send is changing the same record
        folder, key = folder_of(a.slugs[0]), a.slugs[1]
        path = folder / "sent.json"
        rows = sent_of(folder)
        open_ = [r for r in rows if r["key"] == key and r.get("state") == "sending"]
        if len(open_) != 1:
            die(f"{folder.name}: no unconfirmed send of {key} (mail.py status {folder.name} shows what "
                f"went)" if not open_ else f"{folder.name}: {len(open_)} unconfirmed sends of {key}. {OWNER_REPAIRS}")
        r = open_[0]
        if a.went:
            rest = dict((k, v) for k, v in r.items() if k != "state")
            rest["confirmed"] = {"at": now().strftime(STAMP), "quote": a.quote.strip(), "went": True}
            write_json(path, [rest if x is r else x for x in rows])
            print(f"recorded: {folder.name} {key} to {r['to']} went on {r['at']}. It counts as sent "
                  f"(nudges reply on its thread)")
        else:
            write_json(path, [x for x in rows if x is not r])
            print(f"recorded: {folder.name} {key} to {r['to']} did not go. It can be sent again after a "
                  f"new preview and green light")


def cmd_cancel(a, profile):
    folders = [folder_of(s) for s in a.slugs] or ([p for p in OUT.iterdir() if p.is_dir()] if OUT.is_dir() else [])
    gone = []
    for f in folders:
        if (f / "approval.json").exists():
            (f / "approval.json").unlink()
            gone.append(f.name)
    waiting = PENDING.exists()
    PENDING.unlink(missing_ok=True)
    print(f"cancelled: waiting preview {'withdrawn' if waiting else 'none'}; "
          f"approvals withdrawn for {gone or 'none'}. Nothing was sent")


def cmd_test(a, profile):
    if len(a.slugs) != 1:
        die("test takes one application")
    folder = folder_of(a.slugs[0])
    meta, items = candidates(folder, profile)
    items = [i for i in items if i["first"]]
    if not items:
        die("no email to test: no contact has an address")
    cfg = sender_cfg(profile)
    me = cfg["MAIL_ADDRESS"]
    msgs = [(build(profile, me, i, folder / meta["cv"], to=me, subject=f"[TEST] {i['subject']}",
                   body=f"[TEST: the real recipient would be {i['to']}]\n\n{i['body']}"), lambda stage, *_: None)
            for i in items]
    smtp_send(cfg, msgs)
    print(f"sent {len(msgs)} test email(s) to {me}")


def cmd_status(a, profile):
    for s in a.slugs:
        folder = folder_of(s)
        meta, items = candidates(folder, profile)
        ap = read_json(folder / "approval.json", None, dict)
        if not ap:
            state = "no"
        elif not carries_code(ap, read_json(PENDING, None, dict), folder):
            state = "not the owner's code (mail.py approve did not write it for the preview now waiting)"
        elif ap.get("sha256") != digest(folder, meta, profile):
            state = "stale (text, CV or profile.json changed)"
        elif minutes_since(ap.get("at"), folder / "approval.json") > APPROVAL_MINUTES:
            state = f"expired (given {ap['at']})"
        else:
            state = f"yes {ap['at']} for {ap['keys']}"
        print(f"{folder.name}  approved: {state}")
        for i in items:
            d = drafted_entry(folder, i)
            state = i["skip"] or (f"drafted {d['at'][:10]} by mail.py draft: in Drafts, or sent by the owner"
                                  if d else "ready to preview")
            print(f"  {i['key']}: {i['to']}  {state}")
        if not items:
            print("  no contact has an address (LinkedIn texts only)")


def cmd_check(a, profile):
    if a.only and len(a.slugs) != 1:
        die("--only works with one application at a time")
    apps, book = gather(a.slugs, profile, lambda f, items: choose(items, a.only, f.name),
                        lambda f: a.repeat_ok, drafted="note")
    cap_check(profile, book, sum(len(x["items"]) for x in apps))
    show(apps, profile)
    print("check passed. Nothing was sent, approved or saved. Draft exactly these emails, each with the "
          "attachment shown (a reply goes on the first email's thread); the owner pressing Send is the "
          "green light (flow/send.md § Setup B)")


def save_drafted(folder, item, entry):
    """Replace this email's entry in drafted.json with entry (None: leave it out)."""
    rows = [r for r in drafted_of(folder) if not (r["key"] == item["key"] and r["to"].lower() == item["to"].lower())]
    try:
        write_json(folder / "drafted.json", rows + ([entry] if entry else []))
    except OSError as e:
        die(f"cannot write {shown(folder / 'drafted.json')} ({e}). Is the folder locked by a sync or antivirus "
            f"program? Tell the owner which drafts this run printed as saved")


def cmd_draft(a, profile):
    if a.only and len(a.slugs) != 1:
        die("--only works with one application at a time")
    apps, book = gather(a.slugs, profile, lambda f, items: choose(items, a.only, f.name),
                        lambda f: a.repeat_ok, drafted="draft")
    cap_check(profile, book, sum(len(x["items"]) for x in apps))
    cfg = imap_cfg(profile)
    show(apps, profile)
    imap = imap_open(cfg)
    try:
        box = drafts_box(imap)
        there = drafts_there(imap, box)
        saved = kept = 0
        for x in apps:
            folder, cv = x["folder"], x["folder"] / x["meta"]["cv"]
            for i in x["items"]:
                where = f"{folder.name} {i['key']}: {i['to']}"
                d = i["drafted"]
                if d and any(m == d["message_id"] for _, m in there):  # its own draft, still waiting
                    wrong = proof(read_back(imap, box, d["message_id"]), i, cv)
                    if wrong:
                        die(f"{where}: the draft in Drafts is not what check shows: {wrong}. Tell the owner: "
                            f"they delete that draft (subject '{i['subject']}') before sending anything; then "
                            f"rerun draft")
                    if d.get("state"):
                        save_drafted(folder, i, {k: v for k, v in d.items() if k != "state"})
                    print(f"already in Drafts, left alone: {where}")
                    kept += 1
                    continue
                if d and not d.get("state") and not a.drafted_unsent:
                    die(f"{where}: its draft, saved {d['at'][:10]}, is no longer in Drafts, so the owner has "
                        f"probably sent it. Ask them to look in their Sent folder. Sent: record it (flow/send.md "
                        f"§ Setup B step 5); there is nothing to draft. Deleted without sending: rerun draft "
                        f"with --drafted-unsent")
                ours = {r["message_id"]: r for r in drafted_of(folder)}
                for m in [m for k, m in there if k == mail_key(i["to"], i["subject"])]:
                    other = ours.get(m)
                    if other:
                        die(f"{where}: the {other['key']} draft to {i['to']} (saved {other['at'][:10]}, subject "
                            f"'{other['subject']}') is still in Drafts, unsent. One reply at a time on that "
                            f"thread: the owner sends or deletes it first, then rerun draft")
                    die(f"{where}: a draft to {i['to']} with subject '{i['subject']}' is already in Drafts, but "
                        f"mail.py did not save it (or saved it before it kept a record of drafts). It may be "
                        f"this {i['key']} email or another reply on the same thread (a nudge and a CV "
                        f"follow-up share a subject). Ask the owner to open it. This email: they read it and "
                        f"send it from there, and you record it (flow/send.md § Setup B step 5). Anything "
                        f"else: they send or delete it, then rerun draft")
                msg = build(profile, cfg["MAIL_ADDRESS"], i, cv)
                mid = msg["Message-ID"]
                # recorded before it is saved, so a crash in between still leaves a record of it
                save_drafted(folder, i, {"key": i["key"], "to": i["to"], "subject": i["subject"],
                                         "at": now().strftime(STAMP), "message_id": mid, "state": "saving"})
                ok(imap.append(quoted(box), r"(\Draft \Seen)", imaplib.Time2Internaldate(time.time()),
                               msg.as_bytes()), f"save the draft for {where}")
                wrong = proof(read_back(imap, box, mid), i, cv)
                if wrong:
                    die(f"{where}: the draft was saved but {wrong}. Tell the owner: they delete that draft "
                        f"(subject '{i['subject']}') from Drafts before sending anything; then rerun draft")
                save_drafted(folder, i, {"key": i["key"], "to": i["to"], "subject": i["subject"],
                                         "at": now().strftime(STAMP), "message_id": mid})
                there.append((mail_key(i["to"], i["subject"]), mid))
                att = f", {cv.name} attached and checked byte for byte" if i["attach"] else ""
                print(f"saved draft {where}{att}")
                saved += 1
    finally:
        try:
            imap.logout()
        except (imaplib.IMAP4.error, OSError):
            pass
    print(f"done: {saved} draft(s) saved, {kept} already there, in {box.strip(chr(34))}. Nothing was sent: "
          f"the owner opens each draft, reads it, and presses Send (flow/send.md § Setup B)")


def cmd_ledger(a, profile):
    rows = ledger()
    for f, r in sorted(rows, key=lambda x: x[1]["at"]):
        how = "  (sent by the owner)" if r.get("outside") else ""
        print(f"{r['at']}  {f.name}  {r['key']}  {r['to']}  {r.get('message_id', '')}{how}")
    print(f"{len(rows)} email(s) sent in total")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "draft", "preview", "approve", "send", "confirm", "cancel", "test",
                                    "status", "ledger"])
    ap.add_argument("slugs", nargs="*", metavar="slug")
    ap.add_argument("--only", choices=KEYS, help="preview, check, draft: just this email")
    ap.add_argument("--repeat-ok", action="store_true",
                    help="preview, check, draft: allow an address already emailed for another application")
    ap.add_argument("--drafted-unsent", action="store_true",
                    help="preview, check, draft: the owner deleted an earlier draft of this email unsent")
    ap.add_argument("--no-open", action="store_true", help="preview: do not open the browser")
    ap.add_argument("--code", help="approve: the code the owner read on their preview page")
    ap.add_argument("--quote", help="approve, confirm: the owner's own words, verbatim")
    ap.add_argument("--went", action="store_true", help="confirm: the owner found it in their Sent folder")
    ap.add_argument("--not-sent", action="store_true", help="confirm: the owner did not find it there")
    ap.add_argument("--profile")
    a = ap.parse_args()
    if a.cmd in ("check", "draft", "preview", "send", "test", "status") and not a.slugs:
        die(f"{a.cmd} needs at least one application name")
    if a.cmd == "ledger" and a.slugs:
        die("ledger takes no application names")
    if a.cmd not in ("preview", "check", "draft") and (a.only or a.repeat_ok or a.drafted_unsent):
        die(f"--only, --repeat-ok and --drafted-unsent belong to preview, check and draft, not {a.cmd}. To send only part of "
            f"what was approved: mail.py cancel, then preview just that part")
    if a.cmd != "preview" and a.no_open:
        die(f"--no-open belongs to preview, not {a.cmd}")
    if a.cmd != "approve" and a.code:
        die(f"--code belongs to approve, not {a.cmd}")
    if a.cmd not in ("approve", "confirm") and a.quote:
        die(f"--quote belongs to approve and confirm, not {a.cmd}")
    if a.cmd != "confirm" and (a.went or a.not_sent):
        die(f"--went and --not-sent belong to confirm, not {a.cmd}")
    if a.cmd == "confirm":
        if len(a.slugs) != 2 or a.slugs[1] not in KEYS:
            die(f"use: mail.py confirm <slug> <key>, with key one of {KEYS}")
        if a.went == a.not_sent:
            die("confirm needs --went or --not-sent: what the owner found in their Sent folder")
        if not a.quote or not a.quote.strip():
            die("confirm needs --quote with the owner's words about what they found, verbatim")
    profile = load_profile(a.profile)
    try:
        dispatch(a, profile)
    except Damaged as e:
        die(str(e))


def dispatch(a, profile):
    {"check": cmd_check, "draft": cmd_draft, "preview": cmd_preview, "approve": cmd_approve, "send": cmd_send, "confirm": cmd_confirm, "cancel": cmd_cancel, "test": cmd_test,
     "status": cmd_status, "ledger": cmd_ledger}[a.cmd](a, profile)


if __name__ == "__main__":
    run(main)
