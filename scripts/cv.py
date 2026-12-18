#!/usr/bin/env python3
"""Print a CV page to PDF at the paper size its own @page rule names. Stdlib only.

Usage:
  cv.py pdf <cv.html> <out.pdf> [--browser <path>]

The page sets its size with `@page { size: A4; ... }` or `size: letter` (playbooks/cv-template.html).
Google Chrome, Microsoft Edge or Chromium, found in its usual place or named with --browser,
prints it headless in a throwaway profile. The PDF is kept only when every page has that size;
a wrong size, or no browser, leaves <out.pdf> as it was.

Exit 2 = hard-fail (bad input, no browser, or a PDF of the wrong size)."""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [d for d in [str(Path(__file__).resolve().parent)] if d not in sys.path]  # python3 -I drops this folder

from _common import die, run, shown

SIZES = {"a4": ("A4", 595.28, 841.89), "letter": ("Letter", 612.0, 792.0)}  # points
SLACK = 1.5  # Chrome rounds A4 to 594.96 x 841.92
MAC = ("Google Chrome.app/Contents/MacOS/Google Chrome", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
       "Chromium.app/Contents/MacOS/Chromium")
WIN = (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe")
UNIX = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge")


def page_size(html):
    """The paper size the page's @page rule names: A4 or letter, else hard-fail."""
    rule = re.search(r"@page\s*\{([^}]*)\}", html)
    size = rule and re.search(r"(?:^|;)\s*size\s*:\s*([^;]+)", rule.group(1))
    words = size.group(1).lower().split() if size else []
    if len(words) not in (1, 2) or words[0] not in SIZES or words[1:] not in ([], ["portrait"]):
        die("the page needs `@page { size: A4; }` or `@page { size: letter; }` (letter for an owner "
            "in the US or Canada): playbooks/cv-template.html has the rule")
    return SIZES[words[0]]


def browsers():
    """Chrome, Edge or Chromium where each installs itself, in that order."""
    if sys.platform == "darwin":
        dirs = ["/Applications", str(Path.home() / "Applications")]
        return [str(Path(d, a)) for a in MAC for d in dirs]
    if os.name == "nt":
        dirs = [os.environ[v] for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if os.environ.get(v)]
        return [str(Path(d, a)) for a in WIN for d in dirs]
    return [w for w in map(shutil.which, UNIX) if w]


def find_browser(named):
    if named:
        if not Path(named).is_file():
            die(f"--browser {named}: no such program")
        return named
    found = next((b for b in browsers() if Path(b).is_file()), None)
    if not found:
        die("no Google Chrome, Microsoft Edge or Chromium found to print with. Install Google Chrome "
            "(google.com/chrome), or name the browser's program with --browser")
    return found


def pdf_pages(pdf):
    """(page count, every MediaBox as (width, height)). Chrome writes both as plain text."""
    boxes = re.findall(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]", pdf)
    return (len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", pdf)),
            [(float(x1) - float(x0), float(y1) - float(y0)) for x0, y0, x1, y1 in boxes])


def print_pdf(page, out, browser, size):
    name, w, h = size
    tmp = out.with_name(f".{out.stem}.printing.pdf")
    profile = tempfile.mkdtemp(prefix="cv-print-")
    try:
        try:
            r = subprocess.run([browser, "--headless=new", "--no-pdf-header-footer", f"--user-data-dir={profile}",
                                "--no-first-run", f"--print-to-pdf={tmp}", page.as_uri()],
                               capture_output=True, encoding="utf-8", errors="replace", timeout=120, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            die(f"{Path(browser).name} took over two minutes to print {page.name}; {out.name} is unchanged")
        except OSError as e:
            die(f"could not start {browser}: {e}")
        if r.returncode or not tmp.is_file() or not tmp.stat().st_size:
            tail = " ".join((r.stderr or "").split()[-30:])
            die(f"{Path(browser).name} printed no PDF (exit {r.returncode}){': ' + tail if tail else ''}")
        pages, boxes = pdf_pages(tmp.read_bytes())
        if not pages or not boxes:
            die(f"could not read the page size of the printed PDF; {out.name} is unchanged")
        wrong = [f"{bw:g} x {bh:g}" for bw, bh in boxes if abs(bw - w) > SLACK or abs(bh - h) > SLACK]
        if wrong:
            die(f"the page asks for {name} ({w:g} x {h:g} pt) but {Path(browser).name} printed "
                f"{wrong[0]} pt; {out.name} is unchanged")
        os.replace(tmp, out)
        return pages, boxes[0]
    finally:
        if tmp.exists():
            tmp.unlink()
        shutil.rmtree(profile, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="pdf")
    s = sub.add_parser("pdf", help="print a CV page to PDF at its own @page size")
    s.add_argument("page")
    s.add_argument("out")
    s.add_argument("--browser", help="the browser program, when it is not in its usual place")
    a = ap.parse_args()
    page, out = Path(a.page).resolve(), Path(a.out).resolve()
    if page.suffix.lower() not in (".html", ".htm"):
        die(f"{page.name} is not an .html page: cv.py prints the CV page the PDF is made from")
    if not page.is_file() or not page.stat().st_size:
        die(f"{page} missing or empty")
    if out.suffix.lower() != ".pdf":
        die(f"{out.name} must end in .pdf")
    if not out.parent.is_dir():
        die(f"folder {shown(out.parent)} does not exist")
    size = page_size(page.read_text(encoding="utf-8-sig"))
    pages, (w, h) = print_pdf(page, out, find_browser(a.browser), size)
    print(f"OK {shown(out)}: {pages} page{'s' if pages > 1 else ''}, {size[0]} ({w:g} x {h:g} pt)")


if __name__ == "__main__":
    run(main)
