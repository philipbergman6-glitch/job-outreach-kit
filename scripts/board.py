#!/usr/bin/env python3
"""The board: every application on one page. Stdlib only.

Usage:
  board.py          build outreach/board.html from outreach/log.md, replies.md and followups.md
                    (and each application's messages.md for its contacts): a snapshot to read
  board.py serve [--port N] [--no-open]
                    the same board, live and editable, at http://127.0.0.1:<port>/ (default 8765, the
                    next free one when taken), opened in the owner's browser; Ctrl+C stops it

Two views of the same applications. Board: one column per step of the search (Not sent yet,
Applied, Heard back, Interview, Offer, Closed), one card each. List: one row per application with
the date applied, the manager and recruiter with email confidence and what happened to each, the
reply, and the next due action (the same reading as `tracker.py due`). Both are filtered by the same
search box and the chips Needs you (a follow-up urgent, overdue or made moot by a reply, an
application gone cold, or one not in yet), Got a reply, Waiting and Closed. The page speaks plainly:
statuses, follow-up states and nudges are shown in everyday words, never as table values or commands.

Served, the board is also where the owner keeps it up to date: drag a card to another column (or use
Move on its card), add a note, set an interview date, mark a follow-up done, and add a job applied to
outside the kit. Every change runs tracker.py, so the same rules hold as on the command line (Status
forward only, a close needs an Outcome, nothing written on a refusal), and the snapshot board.html is
rebuilt after each one. The server listens on 127.0.0.1 only. A random key, new each run, is part of the
address it prints and opens: without it the board is not shown (another account on the same computer
cannot read it), and a change is taken only with that key.

The page works offline: no fonts, scripts or images are fetched; it follows the browser's light or
dark theme. Never edit board.html by hand. Hard-fails, and writes nothing, on the same bad input as
tracker.py; a Status outside tracker.py's list is printed as a WARN line and shown on the board."""
import contextlib
import hmac
import html
import io
import json
import re
import secrets
import subprocess
import sys
import threading
import webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path[:0] = [d for d in [str(Path(__file__).resolve().parent)] if d not in sys.path]  # python3 -I drops this folder

from _common import die, run, shown
import tracker

HERE = Path(__file__).resolve().parent
OUT = tracker.OUT / "board.html"
STAGES = (("action", "Needs you"), ("live", "Got a reply"), ("waiting", "Waiting"), ("closed", "Closed"))
# The board's columns: where an application stands, read from log.md Status and replies.md Outcome.
PIPE = (("todo", "Not sent yet"), ("applied", "Applied"), ("heard", "Heard back"), ("interview", "Interview"),
        ("offer", "Offer"), ("closed", "Closed"))
PRESSING = ("overdue", "urgent", "answered", "cold")
NOT_IN_YET = ("started", "handoff-pending")
# A followups.md row whose Action starts "Interview" is an interview, on its Trigger date.
INTERVIEW = re.compile(r"\s*interview\b", re.I)
CLOSE_AS = ("Rejected", "Withdrawn", "Dropped", "Expired", "Closed")
DEFAULT_PORT = 8765
# log.md Status and due() State, as the owner reads them.
STATUS_WORDS = {"started": "being prepared", "handoff-pending": "waiting for you to finish the form",
                "submitted": "applied", "sent": "applied, emails sent", "closed": "closed"}
STATE_WORDS = {"overdue": "late", "urgent": "today", "answered": "replied", "waiting": "coming up", "cold": "gone quiet"}


def status_words(s):
    return STATUS_WORDS.get(s.strip().lower(), s)


def action_words(action):
    """A follow-up's Action in everyday words: "N1 nudge manager" -> "Follow up with the manager"."""
    for _, label, _, nudge in tracker.SIDES:
        m = nudge.match(action)
        if m:
            rest = re.sub(r"^nudge\s+(?:the\s+)?(?:manager|recruiter)\b", "", action[m.end():].strip(), flags=re.I)
            rest = rest.strip(" :-")
            return f"Follow up with the {label.lower()}" + (f": {rest}" if rest else "")
    m = tracker.NUDGE.match(action)
    if m:
        rest = action[m.end():].strip(" :-")
        return "Follow up" + (f": {rest}" if rest else "")
    return action


def channel_words(c):
    return {"other-form": "the company's own form", "email": "by email"}.get(c.strip().lower(), c)


def emails_words(e):
    return {"": "none", "held": "on hold", "-": "none"}.get(e.strip().lower(), e)


def people_words(state, closed=False):
    """A contact's state in everyday words; once the application is closed, its unsent follow-up is dropped."""
    if closed:
        state = re.sub(r",\s*nudge [^,]*", "", state)
    return re.sub(r"\bnudged\b", "followed up", re.sub(r"\bnudge\b", "follow-up", state))


def when_words(r, today):
    """When a due() row is due, without file names or commands."""
    when = r.get("When")
    if r["State"] == "answered":
        return "they replied, so no follow-up is needed: mark it done"
    if r["State"] == "cold":
        return "no reply after the follow-up: time to move on"
    if when is None:
        return r["Due"]
    n = (when - today).days
    if n > 0:
        return f"{when.isoformat()}, in {n} day{'s' if n != 1 else ''}"
    if n == 0:
        return f"{when.isoformat()}, today"
    return f"{when.isoformat()}, {-n} day{'s' if n != -1 else ''} late"


def esc(s):
    return html.escape(str(s), quote=True)


def link(url, text):
    """A link only for an http(s) URL; anything else is shown as text."""
    url = url.strip()
    if web(url):
        return f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(text)}</a>'
    return esc(text)


def web(url):
    return bool(re.match(r"https?://[^\s\"'<>]+$", url.strip()))


def stage(a, rows):
    if a["closed"]:
        return "closed"
    if a["log"]["Status"].strip().lower() in NOT_IN_YET or any(r["State"] in PRESSING for r in rows):
        return "action"
    return "live" if a["heard"] else "waiting"


def pipe(a):
    """The board column: Closed, Offer and Interview by the reply's Outcome, Not sent yet while the
    application is not in, Heard back once anything but Pending (or a person) came back, else Applied."""
    if a["closed"]:
        return "closed"
    word = tracker._first(a["reply"].get("Outcome", ""))
    if word in ("offer", "interview"):
        return word
    if a["log"]["Status"].strip().lower() in NOT_IN_YET:
        return "todo"
    return "heard" if a["heard"] else "applied"


def interviews(a):
    """[{date, what, done}] for the application's Interview follow-ups, soonest first."""
    out = []
    for f in a["follow"]:
        if INTERVIEW.match(f["Action"]):
            day = f["Trigger"].strip() if tracker.ISO.fullmatch(f["Trigger"].strip()) else ""
            what = re.sub(r"^\s*interview\b[\s:,-]*", "", f["Action"], flags=re.I)
            out.append({"date": day, "when": f["Trigger"], "what": what, "action": f["Action"], "done": f["Done"]})
    return sorted(out, key=lambda i: (bool(i["done"]), i["date"] or "9999"))


def people_cell(a):
    got = tracker.recipients(a)
    if not got:
        return '<span class="quiet">none found</span>'
    return "".join(f'<div class="who"><b>{esc(label)}</b> {esc(who)}<span class="sub">{esc(people_words(state, a["closed"]))}</span></div>'
                   for label, (who, state) in got.items())


def reply_cell(a):
    r = a["reply"]
    if not a["heard"]:
        text = r.get("Got back?", "") if r and r.get("Got back?", "").lower() not in ("no", "") else ""
        return f'<span class="quiet">{esc(text or "none yet")}</span>'
    head = " ".join(x for x in (r.get("Outcome", ""), r.get("Reply date", "")) if x)
    return f'{esc(head)}<span class="sub">{esc(r.get("Reply from", ""))}</span>' + (
        f'<span class="sub">{esc(r["Notes"])}</span>' if r.get("Notes") else "")


def next_cell(a, rows, st, today):
    if st == "closed":
        return '<span class="quiet">nothing, it is closed</span>'
    if not rows:
        if a["log"]["Status"].strip().lower() in NOT_IN_YET:
            return "finish the application"
        return '<span class="quiet">waiting to hear back</span>'
    out = []
    for r in rows[:3]:
        out.append(f'<div><span class="state {esc(r["State"])}">{esc(STATE_WORDS[r["State"]])}</span> '
                   f'{esc(action_words(r["Action"]))}<span class="sub">{esc(when_words(r, today))}</span></div>')
    if len(rows) > 3:
        out.append(f'<span class="sub">and {len(rows) - 3} more</span>')
    return "".join(out)


def search_text(a):
    l = a["log"]
    return " ".join((l["Company"], l["Role"], l["Contacts"], status_words(l["Status"]), channel_words(l["Apply channel"]),
                     a["reply"].get("Outcome", ""), a["reply"].get("Notes", ""))).lower()


def row_html(a, rows, today):
    st = stage(a, rows)
    l = a["log"]
    return st, f"""<tr data-stage="{st}" data-id="{esc(a['id'])}" data-s="{esc(search_text(a))}">
<td class="co"><strong>{link(l['JD URL'], l['Company'])}</strong><span class="sub">{esc(l['Role'])}</span></td>
<td class="num" data-label="Applied">{esc(l['Date'])}<span class="sub">{esc(channel_words(l['Apply channel']))}</span></td>
<td data-label="Stage"><span class="pill {st}">{esc(dict(PIPE)[pipe(a)])}</span>{'<span class="sub need">Needs you</span>' if st == "action" else ""}<span class="sub">{esc(status_words(l['Status']))}</span></td>
<td data-label="Contacts">{people_cell(a)}</td>
<td class="em" data-label="Emails">{esc(emails_words(l['Emails']))}</td>
<td data-label="Reply">{reply_cell(a)}</td>
<td data-label="Next">{next_cell(a, rows, st, today)}</td>
</tr>"""


def card_html(a, rows, st, today):
    l, p = a["log"], pipe(a)
    ivs = [i for i in interviews(a) if not i["done"]]
    iv = ""
    if ivs:
        i = ivs[0]
        when = i["date"] or i["when"]
        past = " past" if i["date"] and i["date"] < today.isoformat() else ""
        iv = f'<div class="iv{past}">Interview {esc(when)}{": " + esc(i["what"]) if i["what"] else ""}</div>'
    nxt = ""
    rows = [r for r in rows if not INTERVIEW.match(r["Action"])] if ivs else rows
    if rows and st != "closed":
        r = rows[0]
        nxt = (f'<div class="nx"><span class="state {esc(r["State"])}">{esc(STATE_WORDS[r["State"]])}</span> '
               f'{esc(action_words(r["Action"]))}</div>')
    elif l["Status"].strip().lower() in NOT_IN_YET:
        nxt = '<div class="nx">finish the application</div>'
    outcome = a["reply"].get("Outcome", "")
    out = f'<div class="oc">{esc(outcome)}</div>' if p == "closed" and outcome else ""
    flag = '<span class="dot" title="Needs you"></span>' if st == "action" else ""
    applied = " · ".join(x for x in (l["Date"], channel_words(l["Apply channel"])) if x)
    return p, f"""<article class="card" tabindex="0" data-app="{esc(a['id'])}" data-pipe="{p}" data-stage="{st}" data-s="{esc(search_text(a))}">
<div class="ct"><strong>{esc(l['Company'])}</strong>{flag}</div>
<div class="sub">{esc(l['Role'])}</div>
<div class="meta">{esc(applied)}</div>
{iv}{nxt}{out}
</article>"""


def app_data(a, rows, st, today):
    """What the card's detail panel shows, as plain values (the page escapes them as text)."""
    l, r = a["log"], a["reply"]
    notes = [n.strip() for n in r.get("Notes", "").split(";") if n.strip()]
    return {
        "id": a["id"], "company": l["Company"], "role": l["Role"], "url": l["JD URL"] if web(l["JD URL"]) else "",
        "link_text": "" if web(l["JD URL"]) else l["JD URL"], "applied": l["Date"], "channel": channel_words(l["Apply channel"]),
        "status": status_words(l["Status"]), "cv": l["CV"], "emails": l["Emails"], "pipe": pipe(a), "stage": st,
        "outcome": "" if r.get("Outcome", "") in ("", "Pending") else r["Outcome"], "got": r.get("Got back?", ""), "reply_date": r.get("Reply date", ""),
        "reply_from": r.get("Reply from", ""), "notes": notes,
        "people": [[label, who, people_words(state, a["closed"])] for label, (who, state) in tracker.recipients(a).items()],
        "next": [{"state": x["State"], "label": STATE_WORDS[x["State"]], "action": x["Action"],
                  "text": action_words(x["Action"]), "when": when_words(x, today)} for x in rows if st != "closed"],
        "open": [f["Action"] for f in a["follow"] if not f["Done"]],
        "interviews": interviews(a),
    }


def script_json(value):
    """JSON safe inside <script type="application/json">: no '<' to end the element early."""
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")


CSS = """
:root{--ground:#f1f2f0;--surface:#fcfcfb;--ink:#161b19;--muted:#5d6763;--line:#d6dbd8;--accent:#2b47c4;
--action:#9a5600;--action-bg:#fbe7c6;--live:#1d7444;--live-bg:#d8efe1;--waiting:#46586c;--waiting-bg:#e0e6ec;
--closed:#7f8783;--closed-bg:#e7eae8;--bad:#a1261c;--col:#e7e9e6;color-scheme:light}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){color-scheme:dark;--ground:#0f1412;
--surface:#161d1a;--ink:#e3e9e6;--muted:#95a29c;--line:#28322e;--accent:#93a3ff;--action:#f1b457;--action-bg:#3a2a0d;
--live:#74d69e;--live-bg:#163424;--waiting:#a9b8ca;--waiting-bg:#1f2a35;--closed:#7c8682;--closed-bg:#1c2421;--bad:#ff8a7e;
--col:#131916}}
:root[data-theme="dark"]{color-scheme:dark;--ground:#0f1412;--surface:#161d1a;--ink:#e3e9e6;--muted:#95a29c;
--line:#28322e;--accent:#93a3ff;--action:#f1b457;--action-bg:#3a2a0d;--live:#74d69e;--live-bg:#163424;
--waiting:#a9b8ca;--waiting-bg:#1f2a35;--closed:#7c8682;--closed-bg:#1c2421;--bad:#ff8a7e;--col:#131916}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
padding-block:28px 48px;padding-inline:max(16px,env(safe-area-inset-left,0px)) max(16px,env(safe-area-inset-right,0px))}
.page{max-width:1400px;margin:0 auto;display:flex;flex-direction:column;gap:18px}
header{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;justify-content:space-between}
h1{font-size:clamp(24px,4vw,34px);line-height:1.1;margin:0;letter-spacing:-.02em}
.facts{color:var(--muted);margin:4px 0 0;font-size:13px}
.quiet{color:var(--muted)}
.warn{border:1px solid var(--bad);color:var(--bad);background:var(--surface);border-radius:6px;padding:10px 14px;margin:0;font-size:13px}
.warn li{margin-left:1em}.warn li.lead{list-style:none;margin-left:0;font-weight:600}
.sub.need{color:var(--action);font-weight:600}
.hint{margin:0;font-size:13px;color:var(--muted)}
.tools{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center}
.chip,.btn{font:inherit;font-size:13px;color:var(--ink);cursor:pointer;border:1px solid var(--line);background:var(--surface);
border-radius:99px;padding:4px 12px}
.chip[aria-pressed="true"],.seg [aria-pressed="true"]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
.chip span{opacity:.7;margin-left:4px;font-variant-numeric:tabular-nums}
.btn{border-radius:6px;padding:6px 12px}
.btn.primary{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
:root[data-theme="dark"] .btn.primary{color:#0f1412}
@media (prefers-color-scheme: dark){.btn.primary{color:#0f1412}}
.btn:disabled{opacity:.5;cursor:default}
.seg{display:inline-flex}.seg button{border-radius:0;margin-left:-1px}.seg button:first-child{border-radius:6px 0 0 6px}
.seg button:last-child{border-radius:0 6px 6px 0}
input,select,textarea{font:inherit;font-size:13px;color:var(--ink);background:var(--surface);border:1px solid var(--line);
border-radius:6px;padding:6px 10px;max-width:100%}
input[type=search]{width:260px;margin-left:auto}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.wrap{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:6px}
table{border-collapse:collapse;width:100%;min-width:1000px}
th{text-align:left;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:600;
padding:10px 12px;border-bottom:1px solid var(--line)}
td{padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top;font-size:13px;overflow-wrap:anywhere}
tbody tr:last-child td{border-bottom:0}
tbody tr{cursor:pointer}
td:first-child{box-shadow:inset 3px 0 0 var(--c,transparent)}
tr[data-stage="action"]{--c:var(--action)} tr[data-stage="live"]{--c:var(--live)} tr[data-stage="waiting"]{--c:var(--waiting-bg)}
tr[data-stage="closed"] td{color:var(--muted)}
.co{min-width:180px;max-width:260px}
.co strong{display:block}
a{color:var(--accent)}
.sub{display:block;color:var(--muted);font-size:12px}
.id{display:block;color:var(--muted);font:11px ui-monospace,Menlo,monospace}
.em{min-width:96px}
.num{white-space:nowrap;font-variant-numeric:tabular-nums}
.who+.who{margin-top:6px}
.pill{display:inline-block;white-space:nowrap;border-radius:99px;padding:1px 9px;font-size:12px;font-weight:600}
.pill.action{color:var(--action);background:var(--action-bg)} .pill.live{color:var(--live);background:var(--live-bg)}
.pill.waiting{color:var(--waiting);background:var(--waiting-bg)} .pill.closed{color:var(--closed);background:var(--closed-bg)}
.state{font:600 11px ui-monospace,Menlo,monospace;text-transform:uppercase}
.state.overdue,.state.urgent{color:var(--action)} .state.answered{color:var(--live)} .state.waiting,.state.cold{color:var(--muted)}
td div+div{margin-top:6px}
.cols{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(190px,1fr);gap:12px;overflow-x:auto;padding-bottom:6px}
.col{background:var(--col);border:1px solid var(--line);border-radius:8px;padding:10px;display:flex;flex-direction:column;
gap:8px;min-height:160px}
.col h2{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 2px 2px;display:flex;
justify-content:space-between}
.col.over{outline:2px dashed var(--accent);outline-offset:-2px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:9px 11px;cursor:pointer;font-size:13px;
box-shadow:inset 3px 0 0 var(--c,transparent)}
.card[data-stage="action"]{--c:var(--action)} .card[data-stage="live"]{--c:var(--live)}
.card[data-stage="closed"]{color:var(--muted)}
.card:hover{border-color:var(--muted)}
.card.dragging{opacity:.4}
.ct{display:flex;justify-content:space-between;gap:6px;align-items:baseline}
.dot{width:8px;height:8px;border-radius:50%;background:var(--action);flex:none}
.meta{color:var(--muted);font-size:12px}
.iv{margin-top:6px;font-size:12px;font-weight:600;color:var(--live)} .iv.past{color:var(--action)}
.nx{margin-top:6px;font-size:12px}.oc{margin-top:6px;font-size:12px}
.empty{color:var(--muted);font-size:12px;text-align:center;padding:10px 0}
[hidden]{display:none!important}
dialog{border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--ink);padding:0;
width:min(640px,calc(100vw - 24px));max-height:calc(100vh - 40px)}
dialog::backdrop{background:rgba(0,0,0,.35)}
.dlg{padding:18px 20px;display:flex;flex-direction:column;gap:14px}
.dlg h3{margin:0;font-size:20px;line-height:1.2}
.dlg h4{margin:0 0 4px;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.dlg ul{margin:0;padding-left:1.1em}.dlg li+li{margin-top:4px}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}
label{display:flex;flex-direction:column;gap:3px;font-size:12px;color:var(--muted)}
label.inline{flex-direction:row;align-items:center;gap:6px}
.x{margin-left:auto;border:0;background:none;color:var(--muted);font-size:22px;line-height:1;cursor:pointer}
#move>div+div{margin-top:10px}
.err{color:var(--bad);font-size:13px;white-space:pre-wrap;margin:0}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--ink);color:var(--surface);
padding:8px 16px;border-radius:6px;font-size:13px;z-index:10}
body:not([data-live="1"]) .live-only{display:none!important}
body[data-live="1"] .static-only{display:none!important}
@media (max-width:700px){table{min-width:0}thead{display:none}tr,td{display:block}
tr{border-bottom:1px solid var(--line);padding:6px 0}td{border:0;padding:4px 12px}
td[data-label]::before{content:attr(data-label);display:block;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.cols{grid-auto-flow:row;grid-auto-columns:auto}input[type=search]{width:100%;margin-left:0}}
"""

JS = r"""
(function(){
  var body=document.body, LIVE=body.dataset.live==='1', KEY=body.dataset.key||'';
  var APPS=JSON.parse(document.getElementById('apps').textContent), BY={};
  APPS.forEach(function(a){BY[a.id]=a;});
  var PIPE=JSON.parse(document.getElementById('pipe').textContent), CLOSE_AS=JSON.parse(document.getElementById('closeas').textContent);
  var LABEL={}; PIPE.forEach(function(p){LABEL[p[0]]=p[1];});
  function $(s,r){return (r||document).querySelector(s);} function $$(s,r){return [].slice.call((r||document).querySelectorAll(s));}
  function h(tag,attrs){var e=document.createElement(tag),k;attrs=attrs||{};
    for(k in attrs){var v=attrs[k];if(v==null||v===false)continue;
      if(k==='class')e.className=v;else if(k==='text')e.textContent=v;else if(k.slice(0,2)==='on')e.addEventListener(k.slice(2),v);
      else if(k==='value')e.value=v;else e.setAttribute(k,v===true?'':v);}
    [].slice.call(arguments,2).forEach(function add(c){if(c==null||c===false)return;if(Array.isArray(c)){c.forEach(add);return;}
      e.appendChild(c.nodeType?c:document.createTextNode(String(c)));});return e;}
  // ---- filters and views
  var chips=$$('.chip'), box=$('#q'), shown=$('#shown'), f='all';
  function apply(){
    var q=(box.value||'').toLowerCase().trim(), n=0;
    $$('tbody tr[data-id]').forEach(function(r){var ok=(f==='all'||r.dataset.stage===f)&&(!q||r.dataset.s.indexOf(q)>=0);r.hidden=!ok;n+=ok;});
    $$('.card').forEach(function(c){c.hidden=!((f==='all'||c.dataset.stage===f)&&(!q||c.dataset.s.indexOf(q)>=0));});
    $$('.col').forEach(function(col){var k=$$('.card',col).filter(function(c){return !c.hidden;}).length;$('.n',col).textContent=k;});
    shown.textContent=n+' shown';
  }
  chips.forEach(function(c){c.addEventListener('click',function(){
    f=c.dataset.f; chips.forEach(function(x){x.setAttribute('aria-pressed',String(x===c));}); apply();});});
  box.addEventListener('input',apply);
  function view(v){try{localStorage.setItem('board-view',v);}catch(e){}
    $('#board').hidden=v!=='board'; $('#list').hidden=v!=='list';
    $$('.seg button').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.v===v));});}
  $$('.seg button').forEach(function(b){b.addEventListener('click',function(){view(b.dataset.v);});});
  var saved='board'; try{saved=localStorage.getItem('board-view')||'board';}catch(e){}
  view(saved); apply();
  // ---- talking to the server
  function toast(msg){var t=h('div',{class:'toast',role:'status',text:msg});body.appendChild(t);setTimeout(function(){t.remove();},4000);}
  function send(op,data,err,btn,reopen){
    if(btn)btn.disabled=true; err.textContent='';
    fetch('/api/'+op,{method:'POST',headers:{'Content-Type':'application/json','X-Board-Key':KEY},body:JSON.stringify(data)})
      .then(function(r){return r.json();})
      .then(function(j){
        if(j.ok){try{sessionStorage.setItem('board-toast',j.msg||'Saved');if(reopen)sessionStorage.setItem('board-open',reopen);}catch(e){}
          location.reload();}
        else{err.textContent=j.msg||'That did not work.';if(btn)btn.disabled=false;}})
      .catch(function(){err.textContent='The board is not running any more. Ask your assistant to open your board again.';
        if(btn)btn.disabled=false;});
  }
  // ---- the detail panel
  var dlg=$('#dlg');
  function section(title){return h('section',null,h('h4',{text:title}),[].slice.call(arguments,1));}
  function moveFields(to,box){
    box.textContent='';
    var get=function(){return {};};
    if(to==='heard'||to==='interview'||to==='offer'){
      var from=h('input',{type:'text',placeholder:'e.g. Maya Stone, recruiter'});
      box.appendChild(h('label',null,'Who got back to you (optional)',from));
      if(to==='interview'){
        var d=h('input',{type:'date'}), w=h('input',{type:'text',placeholder:'e.g. 14:00, first round with Maya'});
        box.appendChild(h('div',{class:'grid'},h('label',null,'Interview date (optional)',d),h('label',null,'What (optional)',w)));
        get=function(){return {from:from.value,date:d.value,what:w.value};};
      } else get=function(){return {from:from.value};};
    } else if(to==='closed'){
      var oc=h('select',null,CLOSE_AS.map(function(o){return h('option',{value:o,text:o});}));
      var why=h('input',{type:'text',placeholder:'e.g. role filled'});
      box.appendChild(h('div',{class:'grid'},h('label',null,'How it ended',oc),h('label',null,'Why (optional)',why)));
      get=function(){return {outcome:oc.value,reason:why.value};};
    }
    return get;
  }
  function open(id,moveTo){
    var a=BY[id]; if(!a)return;
    var err=h('p',{class:'err',role:'alert'}), d=h('div',{class:'dlg'});
    var title=a.url?h('a',{href:a.url,target:'_blank',rel:'noopener noreferrer',text:a.company}):a.company;
    d.appendChild(h('div',{class:'row'},h('h3',null,title),h('button',{class:'x','aria-label':'Close',text:'\u00d7',onclick:function(){dlg.close();}})));
    d.appendChild(h('div',null,h('div',{text:a.role}),
      h('div',{class:'sub',text:['Applied '+(a.applied||'?'),a.channel,a.status].filter(Boolean).join(' \u00b7 ')}),
      h('div',{class:'row'},h('span',{class:'pill '+a.stage,text:LABEL[a.pipe]}),a.outcome?h('span',{class:'sub',text:'Result: '+a.outcome+(a.reply_date?' ('+a.reply_date+')':'')+(a.reply_from?', from '+a.reply_from:'')}):null),
      a.link_text?h('div',{class:'sub',text:'Link: '+a.link_text}):null));
    // interviews
    var ivList=a.interviews.length?h('ul',null,a.interviews.map(function(i){
      return h('li',null,(i.date||i.when)+(i.what?': '+i.what:'')+(i.done?' (done '+i.done+')':''));})):h('div',{class:'quiet',text:'None set.'});
    var ivDate=h('input',{type:'date','aria-label':'Interview date'}), ivWhat=h('input',{type:'text',placeholder:'e.g. 14:00, first round with Maya','aria-label':'What'});
    var ivBtn=h('button',{class:'btn',text:'Add interview',onclick:function(){
      if(!ivDate.value){err.textContent='Pick the interview date first.';return;}
      send('interview',{id:id,date:ivDate.value,what:ivWhat.value},err,ivBtn,id);}});
    d.appendChild(section('Interviews',ivList,a.pipe!=='closed'?h('div',{class:'row live-only'},ivDate,ivWhat,ivBtn):null));
    // next
    var openSet={}; a.open.forEach(function(x){openSet[x]=1;});
    var nx=a.next.length?h('ul',null,a.next.map(function(r){
      var done=openSet[r.action]?h('button',{class:'btn live-only',text:'Done',onclick:function(e){
        send('done',{id:id,action:r.action},err,e.target,id);}}):null;
      return h('li',null,h('span',{class:'state '+r.state,text:r.label}),' '+r.text+' ',h('span',{class:'sub',text:r.when}),done);
    })):h('div',{class:'quiet',text:a.pipe==='closed'?'Nothing: it is closed.':a.pipe==='todo'?'Finish the application.':'Nothing due.'});
    d.appendChild(section('Next',nx));
    if(a.people.length)d.appendChild(section('People',h('ul',null,a.people.map(function(p){
      return h('li',null,h('b',{text:p[0]}),' '+p[1]+' ',h('span',{class:'sub',text:p[2]}));}))));
    // notes
    var notes=a.notes.length?h('ul',null,a.notes.map(function(n){return h('li',{text:n});})):h('div',{class:'quiet',text:'No notes yet.'});
    var nt=h('textarea',{rows:'2',placeholder:'What happened, what you learned, what to remember','aria-label':'New note'});
    var nb=h('button',{class:'btn',text:'Add note',onclick:function(){
      if(!nt.value.trim()){err.textContent='Write the note first.';return;}send('note',{id:id,text:nt.value},err,nb,id);}});
    d.appendChild(section('Notes',notes,h('div',{class:'row live-only'},nt,nb)));
    // move
    if(a.pipe!=='closed'){
      var cur=PIPE.map(function(p){return p[0];}).indexOf(a.pipe);
      var targets=PIPE.filter(function(p,i){return i>cur&&p[0]!=='todo';});
      var sel=h('select',{'aria-label':'Move to'},targets.map(function(p){return h('option',{value:p[0],text:p[1]});}));
      var extra=h('div'), get=moveFields(sel.value,extra);
      sel.addEventListener('change',function(){get=moveFields(sel.value,extra);});
      if(moveTo&&targets.some(function(p){return p[0]===moveTo;})){sel.value=moveTo;get=moveFields(moveTo,extra);}
      var mb=h('button',{class:'btn primary',text:'Move',onclick:function(){
        var data=get();data.id=id;data.to=sel.value;send('move',data,err,mb,null);}});
      d.appendChild(h('section',{class:'live-only',id:'move'},h('h4',{text:'Move to'}),h('div',{class:'row'},sel,mb),extra));
    }
    d.appendChild(err);
    dlg.textContent='';dlg.appendChild(d);
    if(!dlg.open)dlg.showModal();
    if(moveTo){var m=$('#move',dlg);if(m){m.scrollIntoView();$('select',m).focus();}}
  }
  $$('.card,tbody tr[data-id]').forEach(function(c){
    c.addEventListener('click',function(e){if(e.target.closest('a'))return;open(c.dataset.id||c.dataset.app);});
    c.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();open(c.dataset.id||c.dataset.app);}});
  });
  dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.close();});
  // ---- drag and drop between columns (served board only)
  if(LIVE){
    var dragged=null;
    $$('.card').forEach(function(c){c.setAttribute('draggable','true');
      c.addEventListener('dragstart',function(e){dragged=c;c.classList.add('dragging');e.dataTransfer.setData('text/plain',c.dataset.app);});
      c.addEventListener('dragend',function(){c.classList.remove('dragging');dragged=null;$$('.col').forEach(function(x){x.classList.remove('over');});});});
    $$('.col').forEach(function(col){
      col.addEventListener('dragover',function(e){if(dragged&&dragged.dataset.pipe!==col.dataset.pipe){e.preventDefault();col.classList.add('over');}});
      col.addEventListener('dragleave',function(){col.classList.remove('over');});
      col.addEventListener('drop',function(e){e.preventDefault();col.classList.remove('over');
        var id=e.dataTransfer.getData('text/plain');if(id&&BY[id]&&BY[id].pipe!==col.dataset.pipe)open(id,col.dataset.pipe);});
    });
  }
  // ---- add a job applied to outside the kit
  var add=$('#add'), addErr=$('#adderr'), addTo=$('#addto'), addExtra=$('#addextra'), addGet=moveFields(addTo.value,addExtra);
  addTo.addEventListener('change',function(){addGet=moveFields(addTo.value,addExtra);});
  $('#addbtn').addEventListener('click',function(){addErr.textContent='';add.showModal();});
  $('#addcancel').addEventListener('click',function(){add.close();});
  $('#addform').addEventListener('submit',function(e){e.preventDefault();
    var fd=new FormData(e.target), data=addGet();
    ['company','role','url','date','where','note'].forEach(function(k){data[k]=fd.get(k)||'';});
    data.to=addTo.value; data.reapply=!!fd.get('reapply');
    send('add',data,addErr,$('#addsave'),null);});
  try{var t=sessionStorage.getItem('board-toast'),o=sessionStorage.getItem('board-open');
    sessionStorage.removeItem('board-toast');sessionStorage.removeItem('board-open');
    if(t)toast(t); if(o&&BY[o])open(o);}catch(e){}
})();
"""


def render(today=None, key=None):
    """The board page. key: the served board's change key (the page is then editable); None: a snapshot."""
    today = today or date.today()
    apps = tracker.load(need=("log.md", "replies.md", "followups.md"))
    warns = tracker.warnings(apps)
    tracker.warn(apps)
    by_app = {}
    for r in tracker.due(today, apps):
        by_app.setdefault(r["App"], []).append(r)
    order = {k: i for i, (k, _) in enumerate(STAGES)}
    rows, cards, data = [], {k: [] for k, _ in PIPE}, []
    for a in apps:
        due_rows = by_app.get(a["id"], [])
        st, row = row_html(a, due_rows, today)
        rows.append((st, row))
        p, card = card_html(a, due_rows, st, today)
        cards[p].append((order[st], a["log"]["Date"], card))
        data.append(app_data(a, due_rows, st, today))
    counts = {k: sum(st == k for st, _ in rows) for k, _ in STAGES}
    rows.sort(key=lambda x: order[x[0]])  # stable: log order within a stage
    chips = f'<button class="chip" data-f="all" aria-pressed="true">All<span>{len(rows)}</span></button>' + "".join(
        f'<button class="chip" data-f="{k}" aria-pressed="false">{esc(lbl)}<span>{counts[k]}</span></button>'
        for k, lbl in STAGES)
    warn_html = ('<ul class="warn"><li class="lead">Something in your tracker needs fixing. Ask your assistant to fix it; '
                 'it will know what these mean:</li>' + "".join(f"<li>{esc(w)}</li>" for w in warns) + "</ul>") if warns else ""
    body = "\n".join(h for _, h in rows) or '<tr data-stage="waiting" data-s=""><td colspan="7" class="quiet">No applications yet.</td></tr>'
    cols = []
    for k, label in PIPE:
        got = sorted(cards[k], key=lambda c: (c[0], [-ord(ch) for ch in c[1]]))  # needs you first, newest first
        inner = "\n".join(c for _, _, c in got) or '<div class="empty">Nothing here</div>'
        cols.append(f'<section class="col" data-pipe="{k}" aria-label="{esc(label)}"><h2>{esc(label)}'
                    f'<span class="n">{len(got)}</span></h2>\n{inner}\n</section>')
    live = key is not None
    add_to = "".join(f'<option value="{k}">{esc(lbl)}</option>' for k, lbl in PIPE if k != "todo")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Applications board</title>
<style>{CSS}</style></head>
<body data-live="{'1' if live else '0'}" data-key="{esc(key or '')}"><main class="page">
<header><div><h1>Applications</h1>
<p class="facts">{len(apps)} applications · {counts['action']} need you · updated {esc(today.isoformat())}</p></div>
<button class="btn primary live-only" id="addbtn">+ Add a job you applied to</button></header>
<p class="hint static-only">This page is a snapshot. To move cards, add notes and interview dates, or add a job you applied to elsewhere, ask your assistant to open your board.</p>
{warn_html}
<div class="tools"><div class="seg" role="group" aria-label="View"><button class="btn" data-v="board" aria-pressed="true">Board</button><button class="btn" data-v="list" aria-pressed="false">List</button></div>
{chips}<input type="search" id="q" placeholder="Search company, role, person, note" aria-label="Search"><span id="shown" class="quiet"></span></div>
<div id="board" class="cols">
{"".join(cols)}
</div>
<div id="list" class="wrap" hidden><table>
<thead><tr><th>Company / role</th><th>Applied</th><th>Stage</th><th>Contacts</th><th>Emails</th><th>Reply</th><th>Next</th></tr></thead>
<tbody>
{body}
</tbody></table></div>
</main>
<dialog id="dlg" aria-label="Application"></dialog>
<dialog id="add" aria-label="Add a job"><form id="addform" class="dlg">
<div class="row"><h3>Add a job you applied to</h3></div>
<p class="hint">For an application you sent yourself, outside the kit. It goes into your tracker like any other.</p>
<div class="grid"><label>Company<input name="company" required></label><label>Role<input name="role" required></label></div>
<label>Link to the job (optional)<input name="url" type="url" placeholder="https://"></label>
<div class="grid"><label>Date applied<input name="date" type="date" value="{esc(today.isoformat())}" required></label>
<label>Where you applied<input name="where" placeholder="e.g. LinkedIn, company site, a referral"></label></div>
<label>Where it stands<select id="addto">{add_to}</select></label>
<div id="addextra"></div>
<label>Note (optional)<textarea name="note" rows="2"></textarea></label>
<label class="inline"><input type="checkbox" name="reapply"> I applied to this same role before; this is a new application</label>
<p class="err" id="adderr" role="alert"></p>
<div class="row"><button class="btn primary" id="addsave" type="submit">Add it</button><button class="btn" id="addcancel" type="button">Cancel</button></div>
</form></dialog>
<script type="application/json" id="apps">{script_json(data)}</script>
<script type="application/json" id="pipe">{script_json(PIPE)}</script>
<script type="application/json" id="closeas">{script_json(CLOSE_AS)}</script>
<script>{JS}</script>
</body></html>
"""


def build(today=None):
    page = render(today)
    OUT.write_text(page, encoding="utf-8")
    return OUT


# ---- The served board: each change is one or more tracker.py commands.

class Refused(Exception):
    """A change the board will not make; its text is shown to the owner."""


def clean(value, limit=300):
    """Owner's text fit for one table cell: one line, no '|', at most limit characters."""
    return " ".join(str(value or "").replace("|", "/").split())[:limit]


def day(value, what):
    value = str(value or "").strip()
    if not tracker.ISO.fullmatch(value):
        raise Refused(f"{what}: pick a date")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise Refused(f"{what}: {value} is not a real date")


def tracker_run(*args):
    """Run one tracker.py command; (ok, the lines it printed)."""
    p = subprocess.run([sys.executable, str(HERE / "tracker.py"), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=str(HERE.parent), timeout=60)
    text = "\n".join(l.replace("HARD-FAIL: ", "", 1) for l in (p.stdout + p.stderr).splitlines()
                     if l.strip() and not l.startswith("WARN"))
    return p.returncode == 0, text


def run_steps(steps):
    """Each tracker.py command in turn; stops at the first refusal and names what was already written."""
    done = []
    for args in steps:
        ok, text = tracker_run(*args)
        if not ok:
            raise Refused(text + (f"\n\nAlready saved before that: {len(done)} step(s)." if done else ""))
        done.append(text)
    return done


def load_apps():
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            return tracker.load()
    except SystemExit:
        raise Refused(err.getvalue().replace("HARD-FAIL: ", "").strip())


def find_app(apps, ident):
    got = [a for a in apps if a["id"] == ident]
    if not got:
        raise Refused("That application is no longer on the board: reload the page.")
    return got[0]


def move_steps(a, to, b):
    """The tracker.py commands that move application a to column `to` (b: the form's other fields)."""
    keys = [k for k, _ in PIPE]
    if to not in keys:
        raise Refused(f"'{to}' is not a column")
    cur, ident = pipe(a), a["id"]
    if to == cur:
        return []
    if cur == "closed":
        raise Refused("It is closed. To reopen it, ask your assistant: a reason goes on record.")
    if keys.index(to) < keys.index(cur):
        raise Refused(f"It can't move back from {dict(PIPE)[cur]} to {dict(PIPE)[to]} here. Add a note, or ask "
                      f"your assistant to correct it (a reason goes on record).")
    steps = []
    if to != "closed" and a["log"]["Status"].strip().lower() in NOT_IN_YET:
        steps.append(["status", ident, "submitted"])
    if to in ("heard", "interview", "offer"):
        reply = ["reply", ident, "--got", "yes", "--outcome", {"heard": "Pending", "interview": "Interview",
                                                                "offer": "Offer"}[to]]
        if clean(b.get("from")):
            reply += ["--from", clean(b.get("from"), 120)]
        steps.append(reply)
        if to == "interview" and b.get("date"):
            steps.append(interview_step(ident, b))
    if to == "closed":
        outcome = b.get("outcome")
        if outcome not in CLOSE_AS:
            raise Refused(f"Say how it ended: one of {', '.join(CLOSE_AS)}")
        why = clean(b.get("reason"), 120).replace("(", "").replace(")", "")
        steps.append(["status", ident, "closed", "--outcome", f"{outcome} ({why})" if why else outcome])
    return steps


def interview_step(ident, b):
    what = clean(b.get("what"), 160)
    return ["followup", ident, "add", "--trigger", day(b.get("date"), "Interview date"),
            "--action", f"Interview: {what}" if what else "Interview"]


def act_move(b):
    a = find_app(load_apps(), b.get("id"))
    steps = move_steps(a, b.get("to"), b)
    if not steps:
        return f"{a['log']['Company']} is already there"
    run_steps(steps)
    return f"Moved {a['log']['Company']} to {dict(PIPE)[b['to']]}"


def act_note(b):
    a = find_app(load_apps(), b.get("id"))
    text = clean(b.get("text"), 500)
    if not text:
        raise Refused("Write the note first")
    run_steps([["reply", a["id"], "--note", f"{date.today().isoformat()}: {text}"]])
    return "Note added"


def act_interview(b):
    a = find_app(load_apps(), b.get("id"))
    run_steps([interview_step(a["id"], b)])
    return "Interview added"


def act_done(b):
    a = find_app(load_apps(), b.get("id"))
    action = clean(b.get("action"))
    if action not in [f["Action"] for f in a["follow"] if not f["Done"]]:
        raise Refused("That follow-up is no longer open: reload the page.")
    run_steps([["followup", a["id"], "done", "--action", action]])
    return "Marked done"


def slug_for(company, role, taken):
    base = "-".join(re.findall(r"[a-z0-9]+", f"{company} {role.split()[0] if role.split() else ''}".lower()))[:40].strip("-")
    base = base if tracker.SLUG.fullmatch(base or "-") and base not in ("none", "na") else "job"
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    return slug


def act_add(b):
    """A job the owner applied to outside the kit: start, submitted with where they applied, then where it stands."""
    company, role = clean(b.get("company"), 120), clean(b.get("role"), 120)
    if not (company and role):
        raise Refused("Company and role are both needed")
    url = clean(b.get("url"), 500) or "none"
    when = day(b.get("date"), "Date applied")
    where = clean(b.get("where"), 80)
    apps = load_apps()
    taken = {a["id"] for a in apps} | {tracker.app_id(a["log"]["Folder"]) for a in apps}
    slug = slug_for(company, role, taken)
    start = ["start", slug, "--company", company, "--role", role, "--url", url, "--date", when]
    if b.get("reapply"):
        start.append("--reapply")
    ok, text = tracker_run(*start)
    if not ok:
        if "--reapply" in text:
            raise Refused(f"{company} / {role} is already on your board. If this is a new application to the same "
                          f"role, tick the box at the bottom and add it again.")
        raise Refused(text)
    steps = [["status", slug, "submitted", "--set", f"Apply channel=applied via {where or 'another site'}",
              "--date", when]]
    to = b.get("to") or "applied"
    fake = {"id": slug, "closed": False, "heard": False, "reply": {}, "log": {"Status": "submitted"}}
    steps += move_steps(fake, to, b) if to != "applied" else []
    note = clean(b.get("note"), 500)
    if note:
        steps.append(["reply", slug, "--note", f"{date.today().isoformat()}: {note}"])
    run_steps(steps)
    return f"Added {company}"


ACTIONS = {"move": act_move, "note": act_note, "interview": act_interview, "done": act_done, "add": act_add}
CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; "
       "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def error_page(msg):
    return (f"<!doctype html><html lang=en><meta charset=utf-8><title>Applications board</title>"
            f"<body style='font:15px system-ui;max-width:640px;margin:40px auto;padding:0 16px'>"
            f"<h1>The board can't be built</h1><p>Your tracker tables have a problem, so nothing was shown or "
            f"changed. Ask your assistant to fix it; this is what it said:</p><pre style='white-space:pre-wrap'>"
            f"{esc(msg)}</pre></body></html>")


def make_handler(key, port):
    lock = threading.Lock()
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        server_version = "board"

        def log_message(self, *args):
            pass

        def reply(self, code, text, ctype):
            data = text.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", f"{ctype}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host") not in hosts:
                return self.reply(403, "open the board at the address board.py printed", "text/plain")
            parts = urlsplit(self.path)
            if parts.path not in ("/", "/index.html"):
                return self.reply(404, "not here", "text/plain")
            got = parse_qs(parts.query).get("k", [""])[0]
            if not hmac.compare_digest(got, key):
                # The page holds the change key and the owner's notes: only the address board.py printed opens it,
                # so another account on the same computer cannot read it or act through it.
                return self.reply(403, "Open the board at the full address your assistant gave you (it ends with ?k=...).",
                                  "text/plain")
            err = io.StringIO()
            try:
                with lock, contextlib.redirect_stderr(err):
                    page = render(key=key)
                self.reply(200, page, "text/html")
            except SystemExit:
                self.reply(500, error_page(err.getvalue().replace("HARD-FAIL: ", "").strip()), "text/html")

        def do_POST(self):
            path = urlsplit(self.path).path
            op = path[len("/api/"):] if path.startswith("/api/") else ""
            if (self.headers.get("Host") not in hosts or not hmac.compare_digest(self.headers.get("X-Board-Key", ""), key)
                    or not self.headers.get("Content-Type", "").startswith("application/json")):
                return self.reply(403, json.dumps({"ok": False, "msg": "Refused: reload the board from the address "
                                                                       "your assistant gave you."}), "application/json")
            if op not in ACTIONS:
                return self.reply(404, json.dumps({"ok": False, "msg": "unknown change"}), "application/json")
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 65536:
                    raise Refused("That is too much text for one change")
                b = json.loads(self.rfile.read(n).decode("utf-8"))
                if not isinstance(b, dict):
                    raise Refused("unreadable change")
                with lock:
                    msg = ACTIONS[op](b)
                    rebuild()
                res = {"ok": True, "msg": msg}
            except Refused as e:
                res = {"ok": False, "msg": str(e)}
            except (ValueError, UnicodeDecodeError):
                res = {"ok": False, "msg": "unreadable change"}
            self.reply(200, json.dumps(res), "application/json")

    return Handler


def rebuild():
    """Keep the snapshot board.html in step with the tables; a failure here leaves the old one."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            build()
        except SystemExit:
            pass


def serve(port=DEFAULT_PORT, open_browser=True):
    load_apps_or_die()
    server = None
    for p in ([port] + list(range(port + 1, port + 20)) if port else [0]):
        try:
            server = HTTPServer(("127.0.0.1", p), BaseHTTPRequestHandler)
            break
        except OSError:
            continue
    if server is None:
        die(f"no free port from {port} to {port + 19}: give another with --port")
    key = secrets.token_urlsafe(24)
    port = server.server_port
    server.RequestHandlerClass = make_handler(key, port)
    url = f"http://127.0.0.1:{port}/?k={key}"
    rebuild()
    print(f"board live at {url} (Ctrl+C stops it)", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("board stopped")
    finally:
        server.server_close()


def load_apps_or_die():
    tracker.load(need=("log.md", "replies.md", "followups.md"))


def main():
    args = sys.argv[1:]
    if args in (["-h"], ["--help"]):
        print(__doc__)
        return
    if not args:
        out = build()
        print(f"wrote {shown(out)}")
        return
    if args[0] != "serve":
        die(__doc__)
    port, open_browser, rest = DEFAULT_PORT, True, args[1:]
    while rest:
        flag = rest.pop(0)
        if flag == "--no-open":
            open_browser = False
        elif flag == "--port" and rest and rest[0].isdigit() and int(rest[0]) < 65536:
            port = int(rest.pop(0))
        else:
            die(__doc__)
    serve(port, open_browser)


if __name__ == "__main__":
    run(main)
