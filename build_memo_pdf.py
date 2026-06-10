"""Render memo.md -> memo.pdf with print CSS tuned to fit two A4 pages.

Run: uv run --no-project --with markdown --with weasyprint python build_memo_pdf.py
"""

import os
import markdown
from weasyprint import HTML

ROOT = os.path.dirname(os.path.abspath(__file__))

CSS = """
@page { size: A4; margin: 1.3cm 1.5cm; }
* { box-sizing: border-box; }
body { font-family: -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif;
       font-size: 9.2pt; line-height: 1.34; color: #1a1a1a; }
h1 { font-size: 15pt; margin: 0 0 2pt 0; color: #111; }
h2 { font-size: 10.5pt; margin: 11pt 0 3pt 0; color: #c62828;
     border-bottom: 1px solid #eee; padding-bottom: 2pt; }
p { margin: 3pt 0; }
ul { margin: 3pt 0 3pt 0; padding-left: 16pt; }
li { margin: 1.5pt 0; }
strong { color: #111; }
img { display: block; width: 60%; margin: 6pt auto 4pt auto; page-break-inside: avoid; }
em { color: #555; }
"""

with open(os.path.join(ROOT, "memo.md")) as f:
    body = markdown.markdown(f.read(), extensions=["extra"])

html = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
HTML(string=html, base_url=ROOT).write_pdf(os.path.join(ROOT, "memo.pdf"))
print("wrote memo.pdf")
