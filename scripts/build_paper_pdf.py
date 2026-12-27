"""
Build docs/paper.pdf from docs/paper.md (pandoc to HTML with MathML, then headless Chrome).

    python scripts/build_paper_pdf.py                    # needs pandoc, Chrome or Chromium, and a maths font (fonts-texgyre-math)
    CHROME=/path/to/chrome python scripts/build_paper_pdf.py
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
HTML = DOCS / "_paper_build.html"                            # ignored by git

CSS = """
@page { size: letter; margin: 22mm 20mm; }
body { font: 11pt/1.4 "Liberation Serif", "Times New Roman", serif; color: #000; margin: 0; max-width: none; }
h1 { font-size: 20pt; line-height: 1.2; } h2 { font-size: 15pt; } h3 { font-size: 12.5pt; }
h1, h2, h3 { break-after: avoid; }
p, li { orphans: 3; widows: 3; overflow-wrap: break-word; }
a { color: #0b4f8a; text-decoration: none; }
img { display: block; max-width: 100%; max-height: 190mm; margin: 6pt auto; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; line-height: 1.3; margin: 8pt 0; }
th, td { border: .5pt solid #999; padding: 3pt 5pt; text-align: left; vertical-align: top; overflow-wrap: break-word; }
th { background: #eee; } thead { display: table-header-group; } tr { break-inside: avoid; }
code { font: 8.5pt "DejaVu Sans Mono", monospace; overflow-wrap: anywhere; }
pre { white-space: pre-wrap; background: #f5f5f5; padding: 6pt; }
math { font-family: "TeX Gyre Termes Math", "STIX Two Math", "Cambria Math", math; }
math[display=block] { margin: 8pt 0; }
blockquote { margin: 8pt 0; padding-left: 10pt; border-left: 2pt solid #999; }
"""


def main():
    chrome = os.environ.get("CHROME") or next(
        filter(None, map(shutil.which, ["google-chrome", "chromium", "chromium-browser", "chrome"])), None)
    assert chrome and shutil.which("pandoc"), "pandoc and Chrome or Chromium are required"
    md = (DOCS / "paper.md").read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", md, re.M).group(1)
    md = re.sub(r"```math\n(.*?)\n```", r"$$\n\1\n$$", md, flags=re.S)   # GitHub maths fences to TeX display maths
    body = subprocess.run(["pandoc", "-f", "gfm+tex_math_dollars", "-t", "html5", "--mathml"], input=md,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout
    body = re.sub(r"<col(group| ).*?>|</colgroup>", "", body)             # let the browser size the columns
    HTML.write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
                    f"<style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
    subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={DOCS / 'paper.pdf'}", HTML.as_uri()], check=True, capture_output=True)
    HTML.unlink()
    print("docs/paper.pdf written")


if __name__ == "__main__":
    main()
