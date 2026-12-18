"""Tests for network.py, cv.py, hunter.py, file encodings and isolated-mode startup. Stdlib only,
no network: each test works in a throwaway copy of scripts/, outside calls replaced by fakes."""
import contextlib
import importlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
MODS = ("_common", "network", "triage", "validate", "accounts", "cv", "hunter", "tracker")
CSV_HEAD = "First Name,Last Name,URL,Email Address,Company,Position,Connected On\n"


def no_network(*a, **k):
    raise AssertionError("a test tried to open a network connection")


class Sandbox(unittest.TestCase):
    def setUp(self):
        guard = mock.patch("socket.create_connection", no_network)
        guard.start()
        self.addCleanup(guard.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve() / "kit"
        shutil.copytree(REPO / "scripts", self.root / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        (self.root / "profile").mkdir()
        (self.root / "outreach" / "jobs").mkdir(parents=True)
        for m in MODS:
            sys.modules.pop(m, None)
        sys.path.insert(0, str(self.root / "scripts"))

    def tearDown(self):
        sys.path.remove(str(self.root / "scripts"))
        for m in MODS:
            sys.modules.pop(m, None)
        self.tmp.cleanup()

    def run_cmd(self, mod, *argv):
        module = importlib.import_module(mod)
        out, err, code = io.StringIO(), io.StringIO(), 0
        old = sys.argv
        sys.argv = [mod + ".py", *argv]
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                module.run(module.main)
        except SystemExit as e:
            code = e.code or 0
        finally:
            sys.argv = old
        return code, out.getvalue(), err.getvalue()

    def refused(self, mod, *argv, why=()):
        code, out, err = self.run_cmd(mod, *argv)
        self.assertEqual(code, 2, f"expected a hard-fail, got exit {code}\n{out}{err}")
        self.assertIn("HARD-FAIL", err)
        self.assertNotIn("unexpected", err)
        for w in why:
            self.assertIn(w, err)
        return err


class Encodings(Sandbox):
    """Excel and Windows Notepad save in a legacy code page, not UTF-8."""
    ROW = "Noa,Cohen,https://www.linkedin.com/in/noa-example,,Café Société,VP,03 Mar 2024\n"

    def csv(self, data):
        p = self.root / "profile" / "connections.csv"
        p.write_bytes(data)
        return p

    def test_a_windows_1252_csv_export_is_read(self):
        self.csv((CSV_HEAD + self.ROW).encode("cp1252"))
        code, out, err = self.run_cmd("network", "match", "Café Société")
        self.assertEqual(code, 0, out + err)
        self.assertIn("| exact | Noa Cohen |", out)

    def test_utf8_with_and_without_bom_and_utf16_are_read(self):
        for data in ((CSV_HEAD + self.ROW).encode("utf-8"), (CSV_HEAD + self.ROW).encode("utf-8-sig"),
                     (CSV_HEAD + self.ROW).encode("utf-16")):
            self.csv(data)
            code, out, err = self.run_cmd("network", "match", "Café Société")
            self.assertEqual(code, 0, out + err)
            self.assertIn("Noa Cohen", out)

    def test_a_csv_in_no_known_encoding_names_the_file_and_the_fix(self):
        self.csv(CSV_HEAD.encode() + b"Noa,Cohen,x,,Acme \x81\x8d,VP,03 Mar 2024\n")
        self.refused("network", "match", "Acme", why=("connections.csv", "UTF-8"))

    def test_a_shortlist_not_in_utf8_names_the_file_and_the_fix(self):
        p = self.root / "outreach" / "triage-2026-11-17.md"
        p.write_bytes("## Dropped\n| Company | Role | Link | JD file | Reason | Quote |\n|---|---|---|---|---|---|\n"
                      "| Café | x | https://c.io/1 | - | stale | - |\n".encode("cp1252"))
        self.refused("triage", "check", str(p), why=("triage-2026-11-17.md", "UTF-8"))

    def test_a_profile_not_in_utf8_names_the_file(self):
        p = self.root / "profile" / "profile.json"
        p.write_bytes('{"name": "José"}'.encode("cp1252"))
        self.refused("validate", "--check-profile", "--profile", str(p), why=("profile.json", "UTF-8"))


class KitPaths(Sandbox):
    """Messages name a kit file the way the docs do, outreach/acme/messages.md, on every system;
    Windows would otherwise print C:\\...\\kit\\outreach\\acme\\messages.md (CI run 50315477865)."""

    def test_a_windows_path_inside_the_kit_is_named_relative_with_forward_slashes(self):
        from pathlib import PureWindowsPath as W
        import _common
        root = W(r"C:\Users\Dana\job-outreach-kit")
        self.assertEqual(_common.shown(root / "outreach" / "acme" / "messages.md", root), "outreach/acme/messages.md")
        self.assertEqual(_common.shown(W(r"outreach\jobs\globex.md"), root), "outreach/jobs/globex.md")
        self.assertEqual(_common.shown(W(r"D:\Downloads\cv.pdf"), root), r"D:\Downloads\cv.pdf")

    def test_a_real_path_is_named_relative_to_the_kit(self):
        import _common
        self.assertEqual(_common.shown(self.root / "profile" / "profile.json"), "profile/profile.json")
        self.assertEqual(_common.shown(str(self.root / "outreach" / "log.md")), "outreach/log.md")
        outside = Path(self.tmp.name).resolve() / "elsewhere.md"
        self.assertEqual(_common.shown(outside), str(outside))

    def test_a_kit_file_in_a_hard_fail_is_named_without_the_kit_folder(self):
        p = self.root / "profile" / "profile.json"
        p.write_bytes('{"name": "José"}'.encode("cp1252"))
        err = self.refused("validate", "--check-profile", "--profile", str(p), why=("profile/profile.json is not UTF-8",))
        self.assertNotIn(str(self.root), err)





class SessionStartAfterSessionOne(Sandbox):
    """AGENTS.md runs tracker.py due at every start once `Step 5 done`; ONBOARDING.md step 4 runs
    tracker.py init, so the first start after session 1 lists nothing due instead of a HARD-FAIL."""

    def test_due_needs_init(self):
        self.refused("tracker", "due", why=("followups.md missing", "tracker.py init"))

    def test_due_after_init_is_quiet(self):
        self.assertEqual(self.run_cmd("tracker", "init")[0], 0)
        code, out, err = self.run_cmd("tracker", "due")
        self.assertEqual((code, out.strip()), (0, "nothing due"), err)


class NetworkCsv(Sandbox):
    """network.py match on exports that are not quite LinkedIn's Connections.csv."""
    def csv(self, data):
        p = self.root / "profile" / "connections.csv"
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return p

    def test_a_header_with_no_rows_finds_no_one(self):
        self.csv(CSV_HEAD)
        code, out, err = self.run_cmd("network", "match", "Acme")
        self.assertEqual(code, 1, out + err)
        self.assertIn("Acme: no connection found", out)

    def test_short_and_long_rows_do_not_crash(self):
        self.csv(CSV_HEAD + "Noa,Cohen,https://www.linkedin.com/in/noa-example,,Acme\n"
                 "Avi,Mor,https://www.linkedin.com/in/avi-example,,Acme,VP,01 Jan 2024,extra,cells\n")
        code, out, err = self.run_cmd("network", "match", "Acme")
        self.assertEqual(code, 0, out + err)
        self.assertIn("| exact | Noa Cohen |", out)
        self.assertIn("| exact | Avi Mor |", out)

    def test_an_excel_workbook_saved_as_csv_names_the_file(self):
        self.csv(b"PK\x03\x04\x14\x00\x06\x00\x08\x00\x00\x00!\x00[Content_Types].xml")
        self.refused("network", "match", "Acme", why=("connections.csv",))

    def test_a_file_that_is_not_the_export_is_named(self):
        self.csv("Name,Employer\nNoa Cohen,Acme\n")
        self.refused("network", "match", "Acme", why=("connections.csv", "First Name"))
        self.csv("")
        self.refused("network", "match", "Acme", why=("connections.csv",))

    def test_a_folder_or_missing_file_is_refused(self):
        self.refused("network", "match", "Acme", why=("ONBOARDING.md",))
        (self.root / "profile" / "dir.csv").mkdir()
        self.refused("network", "match", "Acme", "--file", str(self.root / "profile" / "dir.csv"),
                     why=("dir.csv",))


A4 = b"/MediaBox [0 0 594.95996 841.91998]"  # what Chrome writes for @page { size: A4 }
LETTER = b"/MediaBox [0 0 612 792]"


def a_pdf(*boxes):
    pages = b"".join(b"%d 0 obj << /Type /Page " % (i + 3) + box + b" >> endobj\n" for i, box in enumerate(boxes))
    return b"%PDF-1.4\n2 0 obj << /Type /Pages /Count " + str(len(boxes)).encode() + b" >> endobj\n" + pages + b"%%EOF\n"


class FakeBrowser:
    """Stands in for headless Chrome: records its command line, writes the PDF it is given."""
    def __init__(self, pdf=None, code=0, stderr=""):
        self.pdf, self.code, self.stderr, self.argv = pdf, code, stderr, None

    def __call__(self, argv, **k):
        self.argv = argv
        if self.pdf is not None:
            out = next(a for a in argv if a.startswith("--print-to-pdf=")).split("=", 1)[1]
            Path(out).write_bytes(self.pdf)
        return subprocess.CompletedProcess(argv, self.code, "", self.stderr)


class CvPdf(Sandbox):
    """cv.py pdf prints the kit's CV page through a headless Chromium browser at the paper size
    the page's own @page rule names, and keeps the PDF only when its pages are that size."""
    def setUp(self):
        super().setUp()
        self.browser = self.root / "Google Chrome"
        self.browser.write_text("", encoding="utf-8")
        self.out = self.root / "outreach" / "cv-acme.pdf"

    def page(self, size="A4", text=None, name="cv-acme.html"):
        p = self.root / "outreach" / name
        p.write_text(text if text is not None else
                     "<!doctype html><style>@page { size: %s; margin: 18mm; }</style><p>Dana Levi</p>" % size,
                     encoding="utf-8")
        return p

    def pdf(self, fake, *argv):
        import cv
        with mock.patch.object(cv.subprocess, "run", fake):
            return self.run_cmd("cv", "pdf", *argv)

    def test_prints_the_page_at_its_own_size(self):
        for size, box, name in (("A4", A4, "A4"), ("letter", LETTER, "Letter")):
            fake = FakeBrowser(a_pdf(box))
            code, out, err = self.pdf(fake, str(self.page(size)), str(self.out), "--browser", str(self.browser))
            self.assertEqual(code, 0, err)
            self.assertIn(f"1 page, {name}", out)
            self.assertEqual(self.out.read_bytes(), a_pdf(box))
            self.assertIn("--headless=new", fake.argv)
            self.assertIn("--no-pdf-header-footer", fake.argv)
            self.assertIn(self.page(size).as_uri(), fake.argv)
            profile = next(a for a in fake.argv if a.startswith("--user-data-dir="))
            self.assertFalse(Path(profile.split("=", 1)[1]).exists(), "the throwaway browser profile is removed")

    def refused_pdf(self, fake, *argv, why=()):
        import cv
        with mock.patch.object(cv.subprocess, "run", fake):
            return self.refused("cv", "pdf", *argv, why=why)

    def test_a_pdf_of_the_wrong_size_is_refused_and_the_old_one_kept(self):
        self.out.write_bytes(b"the PDF from last time")
        self.refused_pdf(FakeBrowser(a_pdf(A4, LETTER)), str(self.page("A4")), str(self.out),
                         "--browser", str(self.browser), why=("asks for A4", "612 x 792", "unchanged"))
        self.assertEqual(self.out.read_bytes(), b"the PDF from last time")
        self.assertEqual(sorted(f.name for f in self.out.parent.iterdir() if f.is_file()),
                         ["cv-acme.html", "cv-acme.pdf"], "no half-printed file is left behind")

    def test_a_page_that_names_no_a4_or_letter_size_is_refused(self):
        for text in ("<p>no rule</p>", "<style>@page { margin: 18mm; }</style>", "<style>@page { size: A5; }</style>",
                     "<style>@page { size: letter landscape; }</style>"):
            fake = FakeBrowser(a_pdf(A4))
            self.refused_pdf(fake, str(self.page(text=text)), str(self.out), "--browser", str(self.browser),
                             why=("size: A4", "size: letter"))
            self.assertIsNone(fake.argv, "nothing is printed")
        self.ok_pdf("<style>@page{size:a4 portrait;margin:0}</style>", A4)

    def ok_pdf(self, text, box):
        import cv
        with mock.patch.object(cv.subprocess, "run", FakeBrowser(a_pdf(box))):
            code, out, err = self.run_cmd("cv", "pdf", str(self.page(text=text)), str(self.out),
                                          "--browser", str(self.browser))
        self.assertEqual(code, 0, err)
        return out

    def test_two_pages_are_counted(self):
        self.assertIn("2 pages, Letter (612 x 792 pt)", self.ok_pdf("<style>@page { size: letter }</style>",
                                                                    LETTER + b" /Type /Page " + LETTER))

    def test_bad_paths_are_refused(self):
        page = str(self.page())
        self.refused("cv", "pdf", str(self.root / "outreach" / "nope.html"), str(self.out), why=("nope.html",))
        self.refused("cv", "pdf", str(self.page(text="", name="empty.html")), str(self.out), why=("empty",))
        self.refused("cv", "pdf", str(self.root / "outreach" / "messages.md"), str(self.out), why=(".html",))
        self.refused("cv", "pdf", page, str(self.root / "outreach" / "cv.docx"), why=(".pdf",))
        self.refused("cv", "pdf", page, str(self.root / "nowhere" / "cv.pdf"), why=("nowhere",))
        self.refused("cv", "pdf", page, str(self.out), "--browser", str(self.root / "Chrome"), why=("no such program",))

    def test_no_browser_found_says_what_to_install(self):
        import cv
        with mock.patch.object(cv, "browsers", lambda: [str(self.root / "missing")]):
            self.refused("cv", "pdf", str(self.page()), str(self.out), why=("Google Chrome", "--browser"))

    def test_a_browser_that_prints_nothing_is_one_hard_fail_line(self):
        err = self.refused_pdf(FakeBrowser(None, code=1, stderr="[ERROR] cannot open display"),
                               str(self.page()), str(self.out), "--browser", str(self.browser),
                               why=("printed no PDF", "cannot open display"))
        self.assertNotIn("Traceback", err)
        self.assertFalse(self.out.exists())

        def stuck(*a, **k):
            raise subprocess.TimeoutExpired(a[0], 120)
        self.refused_pdf(stuck, str(self.page()), str(self.out), "--browser", str(self.browser), why=("two minutes",))

    def test_a_real_browser_prints_a4_and_letter(self):
        """Live: needs Chrome, Edge or Chromium on this computer; skipped without one."""
        import cv
        if not any(Path(b).is_file() for b in cv.browsers()):
            self.skipTest("no Chrome, Edge or Chromium here")
        template = (REPO / "playbooks" / "cv-template.html").read_text(encoding="utf-8")
        for size, want in (("A4", "A4 (594.96 x 841.92 pt)"), ("letter", "Letter (612 x 792 pt)")):
            page = self.page(text=template.replace("size: A4;", f"size: {size};"))
            code, out, err = self.run_cmd("cv", "pdf", str(page), str(self.out))
            self.assertEqual(code, 0, err)
            self.assertIn(f"1 page, {want}", out)
            self.assertTrue(self.out.read_bytes().startswith(b"%PDF"))


class FakeReply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class Hunter(Sandbox):
    """hunter.py goes through _common.http: the kit's User-Agent, a wait and retry on 429, one
    HARD-FAIL line naming Hunter on an error, and the API key never printed."""
    KEY = "test-key-not-real-123"
    DOMAIN = {"data": {"domain": "acme.com", "pattern": "{first}.{last}", "organization": "Acme",
                       "emails": [{"value": "dana.levi@acme.com", "confidence": 94, "first_name": "Dana",
                                   "last_name": "Levi", "position": "VP Marketing"}]}}

    def setUp(self):
        super().setUp()
        (self.root / ".env").write_text(f"HUNTER_API_KEY={self.KEY}\n", encoding="utf-8")
        self.calls = []
        self.replies = []
        p = mock.patch.object(urllib.request.OpenerDirector, "open", self.urlopen)  # every request, pinned or not
        p.start()
        self.addCleanup(p.stop)
        s = mock.patch("time.sleep", lambda secs: None)
        s.start()
        self.addCleanup(s.stop)

    def urlopen(self, req, data=None, timeout=None):  # replaces OpenerDirector.open
        self.calls.append(req)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return FakeReply(json.dumps(r).encode())

    def error(self, code, body=b"", headers=None):
        return urllib.error.HTTPError("https://api.hunter.io/v2/x", code, "err", headers or {}, io.BytesIO(body))

    def test_domain_search_sends_the_kit_user_agent_and_prints_the_pattern(self):
        import _common
        self.replies = [self.DOMAIN]
        code, out, err = self.run_cmd("hunter", "domain", "acme.com")
        self.assertEqual(code, 0, err)
        self.assertIn("pattern={first}.{last}", out)
        self.assertIn("dana.levi@acme.com", out)
        self.assertEqual(self.calls[0].get_header("User-agent"), _common.UA)
        self.assertIn("domain=acme.com", self.calls[0].full_url)

    def test_a_429_is_waited_out_and_retried(self):
        self.replies = [self.error(429, b"slow down", {"Retry-After": "1"}), self.DOMAIN]
        code, out, err = self.run_cmd("hunter", "domain", "acme.com")
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.calls), 2)

    def test_an_api_error_is_one_line_naming_hunter_without_the_key(self):
        self.replies = [self.error(401, b'{"errors":[{"details":"No user found for the API key supplied"}]}')]
        err = self.refused("hunter", "verify", "dana@acme.com", why=("Hunter", "401", "No user found"))
        self.assertNotIn(self.KEY, err)

    def test_a_certificate_failure_names_the_fix(self):
        import ssl
        self.replies = [urllib.error.URLError(ssl.SSLCertVerificationError("certificate verify failed"))]
        err = self.refused("hunter", "quota", why=("Hunter", "Install Certificates"))
        self.assertNotIn(self.KEY, err)

    def test_missing_key_and_bad_usage_hard_fail(self):
        (self.root / ".env").write_text("OTHER=1\n", encoding="utf-8")
        self.refused("hunter", "quota", why=("HUNTER_API_KEY",))
        self.refused("hunter", "find", "acme.com", "Dana", why=("Usage",))
        self.assertEqual(self.calls, [])

    def test_find_and_quota_print_their_fields(self):
        self.replies = [{"data": {"email": "dana.levi@acme.com", "score": 91, "verification": {"status": "valid"},
                                  "position": "VP"}},
                        {"data": {"requests": {"searches": {"used": 3, "available": 25},
                                               "verifications": {"used": 1, "available": 50}},
                                  "reset_date": "2026-12-01"}}]
        out = self.run_cmd("hunter", "find", "acme.com", "Dana", "Levi")[1]
        self.assertIn("email=dana.levi@acme.com score=91", out)
        self.assertIn('"status": "valid"', out)
        out = self.run_cmd("hunter", "quota")[1]
        self.assertIn("searches 3/25", out)
        self.assertIn("reset=2026-12-01", out)

class IsolatedMode(unittest.TestCase):
    """python3 -I (the safe way to run a script near downloaded files) leaves the script's own
    folder off the import path; every script must still find _common beside it."""
    SCRIPTS = ("accounts", "board", "cv", "emails", "fit", "hunter", "jobs", "mail", "network", "portfolio", "search", "sweep", "tracker", "triage", "validate", "watch")

    def test_each_script_starts_under_dash_I(self):
        with tempfile.TemporaryDirectory() as cwd:  # an unrelated folder, as a user's shell would be
            for name in self.SCRIPTS:
                r = subprocess.run([sys.executable, "-I", str(REPO / "scripts" / f"{name}.py"), "--help"],
                                   cwd=cwd, capture_output=True, encoding="utf-8", timeout=60)
                self.assertEqual(r.returncode, 0, f"{name}.py: {r.stderr[-400:]}")
                self.assertNotIn("ModuleNotFoundError", r.stderr, name)

    def test_the_folder_is_not_added_twice(self):
        r = subprocess.run([sys.executable, "-c", "import runpy, sys; sys.argv = ['triage.py', 'format']; "
                            f"sys.path.insert(0, {str(REPO / 'scripts')!r}); "
                            f"runpy.run_path({str(REPO / 'scripts' / 'triage.py')!r}, run_name='__main__'); "
                            f"print(sys.path.count({str(REPO / 'scripts')!r}), file=sys.stderr)"],
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.strip().splitlines()[-1], "1")

if __name__ == "__main__":
    unittest.main()
