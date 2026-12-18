"""Claude Code PreToolUse hook for the shell tools (Bash, PowerShell, Monitor): refuses any command
that names the secrets file or a file of mail.py's green light. Stdlib only.

Contract (code.claude.com/docs/en/hooks): the tool call arrives as JSON on stdin; exit 0 lets it
go on to the permission rules, exit 2 blocks it and shows stderr to the assistant. Input that
cannot be read is refused (exit 2), never let through.

It reads the command text, so it stops the usual spellings (cat, head, python -c, Get-Content),
not every way to reach a file. AGENTS.md § Green light is the rule; this is a second line."""
import json
import re
import sys

ENV = "." + "env"
STATE = r"preview\.html|pending\.json|approval\.json|sent\.json|drafted\.json"
NAMED = re.compile(
    r"(?<![\w$])\.env(?![\w-])(?!\.example\b)"  # the secrets file, any copy, not the template
    r"|(?<![\w$])\.e(?:nv?)?[*?\[]"  # a glob that can reach it
    rf"|(?<![\w-])(?:{STATE})", re.IGNORECASE)
# Whole commands that never show the file's contents: make it from the template, never over an
# existing one, or open it in the owner's text editor (flow/send.md § Setup, ONBOARDING.md step 8).
# Not cp: the Edit deny rule on the file refuses cp, while a Python child process is not checked.
MAKE = f"-c \"open('{ENV}', 'x').write(open('{ENV}.example').read())\""
ALLOWED = {f"open -e {ENV}", f"notepad {ENV}"} | {f"{py} {MAKE}" for py in ("python3", "python", "py -3")}
SHELLS = ("Bash", "PowerShell")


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


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        refuse(f"the tool call could not be read ({e}), so it is refused")
    if not isinstance(call, dict) or not isinstance(call.get("tool_input"), dict):
        refuse("the tool call has no tool_input object, so it is refused")
    ti = call["tool_input"]
    if call.get("tool_name") in SHELLS and not isinstance(ti.get("command"), str):
        refuse("the shell call has no command text, so it is refused")
    for text in texts(ti):
        if " ".join(text.split()) in ALLOWED:
            continue
        m = NAMED.search(text)
        if not m:
            continue
        if m.group(0).lower().startswith(".e"):
            refuse(f"this command names {ENV}, which holds the owner's keys and mail password. The kit's "
                   f"scripts read it themselves; you never open it (AGENTS.md § Secrets). Allowed as whole "
                   f"commands: make it from the template with `python3 {MAKE}` (python or py -3 where "
                   f"python3 is missing), or open it for the owner to type in with `open -e {ENV}` (macOS) "
                   f"or `notepad {ENV}` (Windows).")
        refuse(f"this command names {m.group(0)}, a file of the green light that you never open, read or "
               f"write (AGENTS.md § Green light). mail.py reads and writes it itself; run mail.py. The "
               f"preview page is the owner's: ask the owner to open it and read you its code.")


if __name__ == "__main__":
    main()
