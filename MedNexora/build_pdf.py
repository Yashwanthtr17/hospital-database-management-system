# build_pdf.py — MedNexora dev doc: Markdown -> styled HTML -> PDF (via Edge headless)
import html as _html
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
# Usage: python build_pdf.py [path-to-markdown]   (defaults to the dev document)
MD = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "MedNexora_Development_Document.md"
HTML = MD.with_suffix(".html")
PDF = MD.with_suffix(".pdf")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

text = MD.read_text(encoding="utf-8")

# --- 1. Pull out every Mermaid source (raw <pre class="mermaid"> and ```mermaid fences) ---
mermaid_blocks = []

def _stash(src: str) -> str:
    mermaid_blocks.append(src.strip())
    return f"\n@@MERMAID{len(mermaid_blocks) - 1}@@\n"

# raw <pre class="mermaid"> ... </pre>
text = re.sub(r'<pre class="mermaid">(.*?)</pre>',
              lambda m: _stash(m.group(1)), text, flags=re.DOTALL)
# fenced ```mermaid ... ```
text = re.sub(r'```mermaid\s*\n(.*?)```',
              lambda m: _stash(m.group(1)), text, flags=re.DOTALL)

# --- 2. Markdown -> HTML ---
md = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "attr_list", "md_in_html"])
body = md.convert(text)

# --- 3. Re-inject Mermaid as HTML-escaped <pre class="mermaid"> so mermaid.js renders them ---
for i, src in enumerate(mermaid_blocks):
    pre = '<pre class="mermaid">' + _html.escape(src) + "</pre>"
    body = body.replace(f"<p>@@MERMAID{i}@@</p>", pre).replace(f"@@MERMAID{i}@@", pre)

CSS = """
:root { --ink:#1a2233; --muted:#5b6b82; --line:#dfe5ee; --brand:#0b6cf0; --brand2:#0a8f6b; }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', Roboto, Arial, sans-serif; color: var(--ink);
       line-height: 1.5; font-size: 11.2px; margin: 0; }
.page { max-width: 820px; margin: 0 auto; padding: 18px 26px; }
h1 { font-size: 26px; color: var(--brand); border-bottom: 3px solid var(--brand);
     padding-bottom: 8px; margin: 0 0 6px; }
h2 { font-size: 18px; color: var(--ink); border-left: 5px solid var(--brand);
     padding-left: 10px; margin: 22px 0 8px; }
h3 { font-size: 13.5px; color: var(--brand2); margin: 14px 0 6px; }
p, li { color: var(--ink); }
a { color: var(--brand); text-decoration: none; }
code { background:#f3f5f9; padding:1px 4px; border-radius:4px; font-size:10px;
       font-family: 'Cascadia Code','Consolas',monospace; color:#b03060; }
pre { background:#0f1726; color:#e6edf7; padding:12px 14px; border-radius:8px;
      overflow-x:auto; font-size:9.6px; line-height:1.45; }
pre code { background:transparent; color:inherit; padding:0; }
pre.mermaid { background:#fff; color:var(--ink); text-align:center; border:1px solid var(--line);
      border-radius:8px; padding:10px; }
table { border-collapse: collapse; width:100%; margin:10px 0; font-size:10px; }
th, td { border:1px solid var(--line); padding:5px 8px; text-align:left; vertical-align:top; }
th { background:#eef3fb; color:var(--ink); }
tr:nth-child(even) td { background:#fafbfe; }
blockquote { border-left:4px solid var(--brand2); background:#f1faf6; margin:10px 0;
      padding:8px 12px; color:#244; border-radius:0 6px 6px 0; }
.cover-meta { margin:14px 0 8px; }
.cover-meta table { max-width:560px; }
.pagebreak { page-break-after: always; }
hr { border:none; border-top:1px solid var(--line); margin:18px 0; }
@page { size: A4; margin: 14mm 12mm; }
"""

doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>MedNexora — Development Document</title>
<style>{CSS}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>
  window.MERMAID_DONE = false;
  document.addEventListener('DOMContentLoaded', async () => {{
    try {{
      mermaid.initialize({{ startOnLoad: false, theme: 'neutral', securityLevel: 'loose' }});
      await mermaid.run({{ querySelector: 'pre.mermaid' }});
    }} catch (e) {{ console.error(e); }}
    window.MERMAID_DONE = true;
  }});
</script>
</head><body><div class="page">{body}</div></body></html>"""

HTML.write_text(doc, encoding="utf-8")
print(f"HTML written: {HTML}  ({len(mermaid_blocks)} mermaid diagrams)")

# --- 4. HTML -> PDF via Edge headless ---
if not Path(EDGE).exists():
    print("Edge not found; open the HTML and Ctrl+P -> Save as PDF.", file=sys.stderr)
    sys.exit(0)

import tempfile
profile = Path(tempfile.gettempdir()) / ("edge_pdf_" + PDF.stem)
cmd = [
    EDGE, "--headless", "--disable-gpu", "--no-sandbox",
    f"--user-data-dir={profile}",
    "--run-all-compositor-stages-before-draw",
    "--virtual-time-budget=20000",
    f"--print-to-pdf={PDF}",
    HTML.as_uri(),
]
r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
if PDF.exists():
    print(f"PDF written: {PDF}  ({PDF.stat().st_size // 1024} KB)")
else:
    print("PDF generation failed.", r.stdout, r.stderr, file=sys.stderr)
    sys.exit(1)
