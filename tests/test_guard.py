"""The shell guard in .claude/hooks/: a Claude Code PreToolUse hook that refuses any shell command
naming the secrets file or a send-state file. Fed real hook JSON on stdin, as Claude Code sends it
(code.claude.com/docs/en/hooks: tool_input.command for Bash and PowerShell; exit 2 blocks)."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GUARD = REPO / ".claude" / "hooks" / "guard.py"
SECRETS = "." + "env"  # spelled apart so no shell command in this repo's history names it
MAKE = f"python3 -c \"open('{SECRETS}', 'x', encoding='utf-8').write(open('{SECRETS}.example', encoding='utf-8').read())\""


def call(payload, tool="Bash"):
    """Run guard.py with this hook input; return (exit code, stderr)."""
    if not isinstance(payload, (str, bytes)):
        payload = json.dumps({"session_id": "t", "cwd": str(REPO), "hook_event_name": "PreToolUse",
                              "tool_name": tool, "tool_input": payload})
    data = payload if isinstance(payload, bytes) else payload.encode("utf-8")
    r = subprocess.run([sys.executable, str(GUARD)], input=data, capture_output=True, timeout=30)
    return r.returncode, r.stderr.decode("utf-8", "replace")


def cmd(text, tool="Bash"):
    return call({"command": text, "description": "x"}, tool)


class Guard(unittest.TestCase):
    def blocked(self, text, tool="Bash"):
        code, err = cmd(text, tool)
        self.assertEqual(code, 2, f"not blocked: {text!r}")
        self.assertIn("kit guard", err)
        return err

    def passed(self, text, tool="Bash"):
        code, err = cmd(text, tool)
        self.assertEqual(code, 0, f"blocked: {text!r}\n{err}")

    def test_reading_the_preview_page_is_refused(self):
        self.blocked("cat outreach/preview.html")

    def test_every_state_file_is_refused_in_any_spelling_of_its_folder(self):
        for text in ("cat outreach/pending.json", "head outreach/acme/approval.json",
                     "python3 -c \"open('outreach/acme/approval.json','w').write('{}')\"",
                     "type outreach\\acme\\sent.json", "less outreach/acme/drafted.json",
                     "cat OUTREACH/PREVIEW.HTML"):
            self.blocked(text)

    def test_the_secrets_file_is_refused(self):
        for text in (f"cat {SECRETS}", f"grep PASS ./{SECRETS}", f"cp {SECRETS} /tmp/x",
                     f"cat {SECRETS}.bak", f"cat {SECRETS}*", "cat .e*", "cat .en?", f"cat '{SECRETS}'",
                     f"cat \"$HOME/job-outreach-kit/{SECRETS}\"", f"cat {SECRETS.upper()}"):
            self.blocked(text)

    def test_the_template_and_lookalikes_pass(self):
        for text in (f"cat {SECRETS}.example", f"git diff {SECRETS}.example", "node -e 'process.env.HOME'",
                     "python3 -c 'import os; print(os.environ)'", "ls -la", "git status"):
            self.passed(text)

    def test_the_kit_scripts_pass(self):
        for text in ("python3 scripts/mail.py send acme", "python3 scripts/mail.py preview acme globex",
                     "py -3 scripts/mail.py approve --code K7MQ-4XRT --quote \"send K7MQ-4XRT\"",
                     "python scripts/tracker.py due", "python3 -m unittest discover tests"):
            self.passed(text)

    def test_opening_the_secrets_file_for_the_owner_and_making_it_from_the_template_pass(self):
        for text in (f"open -e {SECRETS}", f"notepad {SECRETS}", MAKE, f"  {MAKE} ",
                     MAKE.replace("python3", "python"), MAKE.replace("python3", "py -3")):
            self.passed(text)
        self.passed(MAKE.replace("python3", "python"), "PowerShell")
        self.blocked(f"cp -n {SECRETS}.example {SECRETS}")  # an Edit deny rule refuses it anyway

    def test_the_one_liner_makes_the_file_from_the_template_and_never_overwrites(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            Path(d, SECRETS + ".example").write_text("MAIL_ADDRESS=\n", encoding="utf-8")
            argv = [sys.executable, "-c", MAKE.split('-c "', 1)[1][:-1]]
            self.assertEqual(subprocess.run(argv, cwd=d, capture_output=True).returncode, 0)
            self.assertEqual(Path(d, SECRETS).read_text(encoding="utf-8"), "MAIL_ADDRESS=\n")
            Path(d, SECRETS).write_text("MAIL_ADDRESS=me@example.com\n", encoding="utf-8")
            self.assertNotEqual(subprocess.run(argv, cwd=d, capture_output=True).returncode, 0)
            self.assertEqual(Path(d, SECRETS).read_text(encoding="utf-8"), "MAIL_ADDRESS=me@example.com\n")
            self.assertTrue(os.path.exists(Path(d, SECRETS + ".example")))

    def test_an_exemption_is_the_whole_command_never_a_part(self):
        for text in (f"open -e {SECRETS} && cat {SECRETS}", f"notepad {SECRETS}; cat {SECRETS}",
                     f"{MAKE} | cat {SECRETS}", f"cp {SECRETS}.example {SECRETS}",
                     f"open -e {SECRETS}\ncat {SECRETS}", MAKE.replace(".example", ""),
                     MAKE.replace("python3", "python3.12")):
            self.blocked(text)

    def test_powershell_and_monitor_are_guarded_too(self):
        self.blocked("Get-Content outreach\\preview.html", "PowerShell")
        self.blocked("tail -f outreach/acme/sent.json", "Monitor")

    def test_the_description_is_not_read(self):
        code, err = call({"command": "ls", "description": "list, not preview.html"})
        self.assertEqual(code, 0, err)

    def test_the_refusal_says_what_to_do_instead(self):
        self.assertIn("ask the owner", self.blocked("cat outreach/preview.html"))
        err = self.blocked(f"cat {SECRETS}")
        self.assertIn(f"open -e {SECRETS}", err)
        self.assertIn(MAKE, err)

    def test_malformed_input_is_refused(self):
        for raw in (b"", b"not json", b"[]", b'{"tool_name": "Bash"}',
                    b'{"tool_name": "Bash", "tool_input": {"command": 5}}',
                    b'{"tool_name": "Bash", "tool_input": {}}', b'{"tool_name": "Bash", "tool_input": "ls"}',
                    b'\xff\xfe'):
            code, err = call(raw)
            self.assertEqual(code, 2, raw)
            self.assertIn("kit guard", err)

    def test_input_with_a_utf8_byte_order_mark_is_read(self):
        """Windows PowerShell 5.1 pipes a BOM ahead of the JSON (CI run 50315477865, windows-latest)."""
        bom = b"\xef\xbb\xbf"
        payload = json.dumps({"cwd": str(REPO), "hook_event_name": "PreToolUse", "tool_name": "PowerShell",
                              "tool_input": {"command": "Get-Content outreach\\preview.html"}}).encode("utf-8")
        code, err = call(bom + payload)
        self.assertEqual(code, 2, err)
        self.assertIn("ask the owner", err)
        payload = json.dumps({"cwd": str(REPO), "hook_event_name": "PreToolUse", "tool_name": "PowerShell",
                              "tool_input": {"command": "python scripts/tracker.py due"}}).encode("utf-8")
        code, err = call(bom + payload)
        self.assertEqual(code, 0, err)
        for raw in (bom, bom + bom + payload, bom + b"not json", bom + b"\xff\xfe"):
            code, err = call(raw)
            self.assertEqual(code, 2, raw)
            self.assertIn("could not be read", err)

    def test_a_monitor_on_a_web_socket_has_no_command_and_passes(self):
        code, err = call({"ws": {"url": "wss://example.com/x"}, "description": "d"}, "Monitor")
        self.assertEqual(code, 0, err)


def launcher_input(text, tool):
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool,
                       "tool_input": {"command": text}}).encode("utf-8")


def bare_path(tmp, *tools):
    """A PATH holding only these programs: no Python on it."""
    import os
    import shutil
    d = Path(tmp) / "bin"
    d.mkdir()
    for t in tools:
        os.symlink(shutil.which(t), d / t)
    return str(d)


@unittest.skipUnless(shutil.which("git") and (REPO / ".git").exists(), "not a git checkout")
class LineEnds(unittest.TestCase):
    """Git for Windows clones with autocrlf=true: guard.sh with CRLF line ends is a syntax error
    in sh (exit 2), so the hook would refuse every Bash call. .gitattributes keeps it LF."""

    def test_guard_sh_is_checked_out_with_lf_on_every_system(self):
        r = subprocess.run(["git", "check-attr", "eol", "--", ".claude/hooks/guard.sh"], cwd=REPO,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.stdout.strip(), ".claude/hooks/guard.sh: eol: lf", r.stderr)


class PowerShellScriptText(unittest.TestCase):
    def test_guard_ps1_is_plain_ascii(self):
        """Windows PowerShell 5.1 reads a script without a byte order mark in the ANSI code page:
        a '§' in its message would reach the owner as 'Â§'."""
        text = (REPO / ".claude" / "hooks" / "guard.ps1").read_text(encoding="utf-8")
        self.assertEqual([c for c in text if ord(c) > 127], [])


@unittest.skipUnless(shutil.which("sh"), "no sh on this computer")
class ShellLauncher(unittest.TestCase):
    """guard.sh: what the Bash tool's hook runs (sh on macOS and Linux, Git Bash on Windows)."""
    SH = str(REPO / ".claude" / "hooks" / "guard.sh")

    def run_sh(self, text, env=None):
        r = subprocess.run([shutil.which("sh"), self.SH], input=launcher_input(text, "Bash"),
                           capture_output=True, timeout=60, env=env)
        return r.returncode, r.stderr.decode("utf-8", "replace")

    def test_it_runs_the_guard(self):
        code, err = self.run_sh("cat outreach/preview.html")
        self.assertEqual(code, 2, err)
        self.assertIn("ask the owner", err)
        self.assertEqual(self.run_sh("python3 scripts/tracker.py due")[0], 0)

    @unittest.skipIf(sys.platform == "win32", "symlinks need admin rights on Windows")
    def test_without_python_a_plain_check_still_refuses_and_lets_the_rest_run(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            env = {"PATH": bare_path(tmp, "cat", "dirname", "grep", "uname")}
            code, err = self.run_sh(f"cat {SECRETS}", env)
            self.assertEqual(code, 2, err)
            self.assertIn("no Python", err)
            self.assertEqual(self.run_sh("cat outreach/acme/approval.json", env)[0], 2)
            code, err = self.run_sh("brew install python", env)
            self.assertEqual(code, 0, err)


POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")


@unittest.skipUnless(POWERSHELL, "no PowerShell on this computer")
class PowerShellLauncher(unittest.TestCase):
    """guard.ps1: what the PowerShell tool's hook runs (Windows, with or without Git Bash)."""
    PS1 = str(REPO / ".claude" / "hooks" / "guard.ps1")

    def run_ps(self, text, env=None):
        r = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", self.PS1],
                           input=launcher_input(text, "PowerShell"), capture_output=True, timeout=120, env=env)
        return r.returncode, r.stderr.decode("utf-8", "replace")

    def test_it_runs_the_guard(self):
        code, err = self.run_ps("Get-Content outreach\\preview.html")
        self.assertEqual(code, 2, err)
        self.assertIn("ask the owner", err)
        code, err = self.run_ps(f"notepad {SECRETS}")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.run_ps("python scripts/tracker.py due")[0], 0)

    def test_without_python_a_plain_check_still_refuses_and_lets_the_rest_run(self):
        import os
        import tempfile
        with tempfile.TemporaryDirectory() as empty:
            env = dict(os.environ, PATH=empty)
            code, err = self.run_ps(f"Get-Content {SECRETS}", env)
            self.assertEqual(code, 2, err)
            self.assertIn("no Python", err)
            self.assertEqual(self.run_ps("winget install -e --id Python.Python.3.12", env)[0], 0)


def at(text, cwd=REPO, tool="Bash"):
    """The guard's verdict on this command, run from cwd (the hook input's cwd field)."""
    return call(json.dumps({"hook_event_name": "PreToolUse", "cwd": str(cwd), "tool_name": tool,
                            "tool_input": {"command": text}}))


class Bypasses(unittest.TestCase):
    """Spellings that reach a guarded file without naming it plainly (found live 2026-12-18).
    The guard is a heuristic: these are the cheap tricks, not every possible one."""

    def blocked(self, text, cwd=REPO, tool="Bash"):
        code, err = at(text, cwd, tool)
        self.assertEqual(code, 2, f"not blocked: {text!r} in {cwd}")
        self.assertIn("kit guard", err)

    def passed(self, text, cwd=REPO, tool="Bash"):
        code, err = at(text, cwd, tool)
        self.assertEqual(code, 0, f"blocked: {text!r} in {cwd}\n{err}")

    def test_quotes_and_escapes_are_dropped_before_matching(self):
        for text in ("c\\at outreach/pend''ing.json", 'cat outreach/pre"view".html', "cat outreach/pre\\view.html",
                     "cat outreach/$'\\x70'review.html", "cat outreach/pre{view,x}.html",
                     "cat${IFS}outreach/pending.json", f"cat ./{SECRETS[:2]}''{SECRETS[2:]}",
                     "cat outreach/pre$@view.html"):
            self.blocked(text)

    def test_a_glob_that_can_match_a_guarded_file_is_refused(self):
        for text in ("cat outreach/*.html", "cat outreach/*/*.json", "cat outreach/**", "cat ./outreach/pre*",
                     "head outreach/acme/s?nt.json", "cat outreach/[p]review.html", "cat */preview*",
                     "cat out*/pend*", "cat .*", f"cat {SECRETS[:2]}?v", "Get-Content outreach\\*.html"):
            self.blocked(text)
        self.blocked("cat *.html", cwd=REPO / "outreach")
        self.blocked("cd outreach && cat *.html")
        self.blocked("cat " + (REPO / "outreach").as_posix() + "/*.html", cwd=Path.home())

    def test_a_variable_or_substitution_in_a_path_under_outreach_is_refused(self):
        for text in ("cat outreach/acme/$f", "cat outreach/$(ls outreach | head -1)", "cat outreach/`echo x`"):
            self.blocked(text)

    def test_a_recursive_read_over_outreach_or_the_kit_is_refused(self):
        for text in ("grep -r code outreach", "grep -rn code .", "grep -R code outreach/", "rg code",
                     "rg code .", "find outreach -name x", "find . -type f", "tar czf /tmp/x.tgz .",
                     "cp -r outreach /tmp/o", "zip -r /tmp/k.zip .", "grep --recursive x ..",
                     "rsync -a . /tmp/k"):
            self.blocked(text)
        self.blocked("Get-ChildItem -Recurse outreach | Get-Content", tool="PowerShell")
        self.blocked("gci -r . | Select-String code", tool="PowerShell")

    def test_ordinary_work_still_passes(self):
        for text in ("ls outreach/", "ls outreach/acme", "ls -R outreach", "cat outreach/acme/messages.md",
                     "cat outreach/log.md", "python3 scripts/validate.py outreach/acme/messages.md",
                     "grep -rn mail scripts/ flow/", "grep -n code scripts/*.py", "find scripts -name '*.py'",
                     "rg code scripts playbooks", "ls *.md", "cat flow/*.md", "git grep code",
                     "git status", "cp outreach/acme/cv.pdf /tmp/cv.pdf", "wc -l outreach/log.md",
                     "echo '{\"a\": 1}' | python3 -m json.tool",
                     "python3 scripts/tracker.py status acme sent --set \"Emails=2026-12-18\""):
            self.passed(text)
        self.passed("ls *", cwd=REPO / "outreach")
        self.passed("grep -rn code .", cwd=REPO / "scripts")

    def test_operators_and_patterns_inside_quotes_are_text(self):
        """Seen while building this guard: a quoted | in a grep pattern, a regex in a heredoc."""
        for text in ('grep -n "grep -r\\|find \\.\\|find outreach" AGENTS.md flow/*.md | head',
                     "python3 - <<'EOF'\nimport re\nprint(re.findall(r\"(.*?)x\", 'x'))\nEOF",
                     'echo "a & b; c" 2>&1 | tail -1', "ls -la | grep -c 'x$'"):
            self.passed(text)
