"""Claude Code PreToolUse hook for the shell tools (Bash, PowerShell, Monitor): refuses a command
that names the secrets file or a file of mail.py's green light, or reaches one through a pattern,
a variable or a recursive read. Stdlib only.

Contract (code.claude.com/docs/en/hooks): the tool call arrives as JSON on stdin; exit 0 lets it
go on to the permission rules, exit 2 blocks it and shows stderr to the assistant. Input that
cannot be read is refused (exit 2), never let through.

A heuristic over the command text: it stops the usual spellings and the cheap tricks (quotes,
escapes, braces, globs, grep -r), not every way to reach a file, such as a script written to
disk first. AGENTS.md § Green light is the rule; this is a second line."""
import codecs
import json
import os
import posixpath
import re
import shlex
import sys
from fnmatch import fnmatchcase
from pathlib import Path

ENV = "." + "env"
ROOT = Path(__file__).resolve().parent.parent.parent  # the kit: .claude/hooks/guard.py
STATE = r"preview\.html|pending\.json|approval\.json|sent\.json|drafted\.json"
NAMED = re.compile(
    r"(?<![\w$])\.env(?![\w-])(?!\.example\b)"  # the secrets file, any copy, not the template
    r"|(?<![\w$])\.e(?:nv?)?[*?\[]"  # a glob that can reach it
    rf"|(?<![\w-])(?:{STATE})", re.IGNORECASE)
# The guarded files, by path segment under the kit; "<slug>" is any application folder.
GUARDED = [(ENV,), ("outreach", "preview.html"), ("outreach", "pending.json")] + [
    ("outreach", "<slug>", f) for f in ("approval.json", "sent.json", "drafted.json")]
# Whole commands that never show the file's contents: make it from the template, never over an
# existing one, or open it in the owner's text editor (flow/send.md § Setup, ONBOARDING.md step 8).
# Not cp: the Edit deny rule on the file refuses cp, while a Python child process is not checked.
MAKE = f"-c \"open('{ENV}', 'x', encoding='utf-8').write(open('{ENV}.example', encoding='utf-8').read())\""
ALLOWED = {f"open -e {ENV}", f"notepad {ENV}"} | {f"{py} {MAKE}" for py in ("python3", "python", "py -3")}
SHELLS = ("Bash", "PowerShell")

GLOB = re.compile(r"[*?\[]")
DYNAMIC = re.compile(r"[$`]")
WORDS = re.compile(r"[\s;&|<>()]+")
WRAPPERS = {"sudo", "env", "command", "exec", "nohup", "time", "nice", "builtin"}
CD = {"cd", "pushd", "chdir", "set-location", "sl"}
LISTERS = {"ls", "dir", "echo", "printf", "write-output", "gci", "get-childitem"}  # print names, never contents
RECURSORS = {"rg", "ag", "ack", "find", "tar", "zip", "7z", "rsync", "scp", "robocopy", "xcopy"}
GREPS = {"grep", "egrep", "fgrep", "zgrep"}
COPIES = {"cp", "copy", "copy-item", "cpi"}
LISTS_DEEP = {"gci", "get-childitem", "dir", "ls"}  # with -Recurse they feed files down a pipe
PIPE_READERS = {"xargs", "get-content", "gc", "cat", "type", "select-string", "sls", "foreach-object", "%",
                "parallel", "copy-item", "cpi", "cp"}
ENV_VARS = re.compile(r"\$\{?(HOME|USERPROFILE|PWD|CLAUDE_PROJECT_DIR)\}?|\$env:(HOME|USERPROFILE)", re.I)


def refuse(why):
    print(f"kit guard: {why}", file=sys.stderr)
    sys.exit(2)


def texts(tool_input):
    """Every string the tool would run, its description aside."""
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k != "description":
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(tool_input)
    return out


# ---------- normalizing: what the shell would see ----------

def ansi_c(m):
    try:
        return codecs.decode(m.group(1), "unicode_escape")
    except (UnicodeDecodeError, ValueError):
        return m.group(0)


def braces(text):
    """bash brace expansion, one {a,b} word at a time: pre{view,x}.html -> preview.html prex.html."""
    for _ in range(20):
        m = re.search(r"\S*?\{([^{}\s]*,[^{}\s]*)\}\S*", text)
        if not m:
            return text
        word = m.group(0)
        inner = re.search(r"\{([^{}\s]*,[^{}\s]*)\}", word)
        pre, post = word[:inner.start()], word[inner.end():]
        text = text[:m.start()] + " ".join(pre + alt + post for alt in inner.group(1).split(",")) + text[m.end():]
    return text


def expand(text, cwd):
    """ANSI-C strings decoded, $IFS a space, $@ empty, the known folders filled in."""
    s = re.sub(r"\$'((?:[^'\\]|\\.)*)'", ansi_c, text)
    s = re.sub(r"\$\{?IFS\}?", " ", s)
    s = re.sub(r"\$\{?[@*]\}?", "", s)
    return ENV_VARS.sub(lambda m: cwd if (m.group(1) or "").upper() == "PWD"
                        else os.environ.get((m.group(1) or m.group(2)).upper(), m.group(0)).replace("\\", "/"), s)


def variants(text, cwd):
    """The command as written, and flattened: expanded, quotes dropped, braces expanded; backslashes
    dropped (an escape) or made slashes (a Windows path). For finding names only."""
    s = braces(expand(text, cwd).replace('"', "").replace("'", ""))
    return [text, s.replace("\\", ""), s.replace("\\", "/")]


def split(text):
    """Statements, each a list of pipeline parts, cut only at operators outside quotes."""
    statements, part, quote, i = [[]], "", None, 0
    while i < len(text):
        c = text[i]
        if quote:
            part += c
            if c == quote:
                quote = None
            elif c == "\\" and quote == '"' and i + 1 < len(text):
                part += text[i + 1]
                i += 1
        elif c in "'\"":
            quote, part = c, part + c
        elif c == "\\" and i + 1 < len(text):
            part += c + text[i + 1]
            i += 1
        elif text.startswith(("&&", "||"), i) or c in ";\n" or (
                c == "&" and not part.endswith(">") and not text.startswith("&>", i)):
            statements[-1].append(part)
            statements.append([])
            part = ""
            i += 1 if text.startswith(("&&", "||"), i) else 0
        elif c == "|":
            statements[-1].append(part)
            part = ""
        else:
            part += c
        i += 1
    statements[-1].append(part)
    return [s for s in statements if any(p.strip() for p in s)]


def words(part, cwd):
    """The words the shell would pass, in two readings: backslash as escape, and as a Windows path."""
    out = []
    for s in (expand(part, cwd), expand(part, cwd).replace("\\", "/")):
        try:
            lex = shlex.shlex(s, posix=True, punctuation_chars=True)
            lex.whitespace_split = True
            ws = list(lex)
        except ValueError:  # unbalanced quotes: read it flat
            ws = WORDS.split(s.replace('"', " ").replace("'", " "))
        out.append([w for x in ws for w in braces(x).split(" ") if w and not re.fullmatch(r"[;&|<>()]+", w)])
    return out


# ---------- paths ----------

def segs(path):
    return [p for p in path.replace("\\", "/").split("/") if p not in ("", ".")]


def absolute(base, token):
    t = token.replace("\\", "/")
    if t.startswith("~"):
        t = os.path.expanduser(t).replace("\\", "/")
    if not (t.startswith("/") or re.match(r"[A-Za-z]:/", t)):
        t = base.rstrip("/") + "/" + t
    return posixpath.normpath(t)


def real(path):
    return os.path.realpath(path).replace("\\", "/")


def same(a, b):
    return "<slug>" in (a, b) or a.lower() == b.lower()


def under(a, b):
    """Path a is b or inside it (segment lists; '<slug>' in b is any name)."""
    return len(a) >= len(b) and all(same(x, y) for x, y in zip(a, b))


def guarded():
    root = segs(real(str(ROOT)))
    return [root + list(g) for g in GUARDED], root + ["outreach"]


def seg_match(name, pat):
    if name == "<slug>":
        return True
    if name.startswith(".") and not pat.startswith("."):  # a shell * skips dotfiles
        return False
    try:
        return fnmatchcase(name.lower(), pat.lower())
    except re.error:  # a bracket no shell reads as a range ([--x] on Python 3.9): literal text
        return name.lower() == pat.lower()


def glob_reach(base, token):
    """'file' if this glob can match a guarded file, 'dir' if a folder holding one, else None."""
    path = absolute(base, token)
    parts = path.split("/")
    i = next(k for k, p in enumerate(parts) if GLOB.search(p))
    head = segs(real("/".join(parts[:i]) or "/"))
    pattern = [p for p in parts[i:] if p]
    files, _ = guarded()
    found = None
    for g in files:
        if not under(g, head) or len(g) == len(head):
            continue
        rest = g[len(head):]
        if "**" in pattern:
            return "file"
        n = min(len(pattern), len(rest))
        if all(seg_match(rest[k], pattern[k]) for k in range(n)):
            if len(pattern) >= len(rest):
                return "file"
            found = "dir"
    return found


# ---------- the command ----------

def command_word(tokens):
    for k, t in enumerate(tokens):
        name = t.replace("\\", "/").rsplit("/", 1)[-1].lower()
        name = name[:-4] if name.endswith(".exe") else name
        if "=" in t and not t.startswith("-") or name in WRAPPERS:
            continue
        return name, tokens[k + 1:]
    return "", []


def recursive(cmd, args, tool):
    flags = [a.lower() for a in args if a.startswith("-")]
    if cmd in RECURSORS:
        return True
    if cmd in GREPS:
        return any(re.fullmatch(r"-[a-z]*r[a-z]*", f) or f in ("--recursive", "--dereference-recursive",
                                                                 "--directories=recurse") for f in flags) \
            or "recurse" in [a.lower() for a in args]
    if cmd in COPIES:
        return any(re.fullmatch(r"-[a-z]*[ra][a-z]*", f) or f.startswith(("--recursive", "--archive", "-rec"))
                   for f in flags)
    if cmd in LISTS_DEEP and (tool == "PowerShell" or cmd != "ls"):
        return any(f.startswith("-r") or f in ("-s", "/s") for f in flags)
    return False


def check_part(tokens, base, tool, outreach):
    """(refusal reason or None, whether it names a path in outreach/, the folder a cd moves to)."""
    cmd, args = command_word(tokens)
    if cmd in CD and args:
        return None, False, real(absolute(base, args[0]))
    deep, touched = recursive(cmd, args, tool), False
    paths = [a for a in args if not a.startswith("-")]
    for a in paths:
        if DYNAMIC.search(a):
            continue
        if GLOB.search(a):
            reach = glob_reach(base, a)
            if reach == "file" and cmd not in LISTERS or reach == "dir" and deep:
                return f"the pattern {a} can match a guarded file", touched, base
            continue
        p = segs(real(absolute(base, a)))
        touched = touched or under(p, outreach)
        if deep and under(outreach, p):
            return f"it reads {a} recursively, and outreach/ with it", touched, base
    if deep and cmd in RECURSORS | GREPS and not any(os.path.exists(absolute(base, a)) for a in paths):
        if under(outreach, segs(base)):  # no folder named: it searches the one it is in
            return f"{cmd} with no folder named searches {base} recursively, outreach/ with it", touched, base
    return None, touched, base


def check_dynamic(text, bases, outreach):
    """A variable or a command substitution inside a path under outreach/ can become any name."""
    for t in WORDS.split(text):
        m = DYNAMIC.search(t)
        if not m or "/" not in t[:m.start()].replace("\\", "/"):
            continue
        head = t[:m.start()].replace("\\", "/")
        folder = head if head.endswith("/") else head.rsplit("/", 1)[0] + "/"
        for b in bases:
            if under(segs(real(absolute(b, folder))), outreach):
                return f"{t} builds a path under outreach/ from a variable or a command"
    return None


def reach(text, tool, cwd):
    """Why this command reaches a guarded file without naming it, or None."""
    _, outreach = guarded()
    base, bases = cwd, [cwd]
    for statement in split(text):
        touched = False
        for n, part in enumerate(statement):
            readings = words(part, base)
            for tokens in readings:
                if n and touched and command_word(tokens)[0] in PIPE_READERS:
                    return "it pipes files from outreach/ into a command that opens them"
            results = [check_part(tokens, base, tool, outreach) for tokens in readings]
            why = next((r[0] for r in results if r[0]), None)
            if why:
                return why
            touched = touched or any(r[1] for r in results)
            base = results[0][2]
            bases.append(base)
    for form in variants(text, cwd)[1:]:
        why = check_dynamic(form, bases, outreach)
        if why:
            return why
    return None


def main():
    try:
        # utf-8-sig: Windows PowerShell 5.1 pipes one byte order mark ahead of the JSON (guard.ps1)
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as e:
        refuse(f"the tool call could not be read ({e}), so it is refused")
    if not isinstance(call, dict) or not isinstance(call.get("tool_input"), dict):
        refuse("the tool call has no tool_input object, so it is refused")
    ti, tool = call["tool_input"], call.get("tool_name")
    if tool in SHELLS and not isinstance(ti.get("command"), str):
        refuse("the shell call has no command text, so it is refused")
    cwd = call.get("cwd") if isinstance(call.get("cwd"), str) else os.getcwd()
    cwd = real(cwd)
    for text in texts(ti):
        if " ".join(text.split()) in ALLOWED:
            continue
        m = next((m for form in variants(text, cwd) for m in [NAMED.search(form)] if m), None)
        if m and m.group(0).lower().startswith(".e"):
            refuse(f"this command names {ENV}, which holds the owner's keys and mail password. The kit's "
                   f"scripts read it themselves; you never open it (AGENTS.md § Secrets). Allowed as whole "
                   f"commands: make it from the template with `python3 {MAKE}` (python or py -3 where "
                   f"python3 is missing), or open it for the owner to type in with `open -e {ENV}` (macOS) "
                   f"or `notepad {ENV}` (Windows).")
        if m:
            refuse(f"this command names {m.group(0)}, a file of the green light that you never open, read or "
                   f"write (AGENTS.md § Green light). mail.py reads and writes it itself; run mail.py. The "
                   f"preview page is the owner's: ask the owner to open it and read you its code.")
        try:
            why = reach(text, tool, cwd)
        except Exception as e:  # never let a command through unread
            refuse(f"the guard could not read this command ({type(e).__name__}: {e}), so it is refused")
        if why:
            refuse(f"{why}, so it could open {ENV} or a file of the green light, which you never open "
                   f"(AGENTS.md § Green light, § Secrets). Name the folders and files you need instead: "
                   f"under outreach/ each file by its name (outreach/<slug>/messages.md), and search with "
                   f"a folder named (grep -rn word flow/ scripts/) or with the Grep tool.")


if __name__ == "__main__":
    main()
