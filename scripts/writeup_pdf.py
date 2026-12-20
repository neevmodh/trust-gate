"""docs/WRITEUP.md -> docs/WRITEUP.pdf via headless Chrome. python scripts/writeup_pdf.py"""
import subprocess
import sys
from pathlib import Path

import markdown

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
src = Path("docs/WRITEUP.md")
body = markdown.markdown(src.read_text(), extensions=["tables"])
css = """@page{size:A4;margin:12mm 14mm}
body{font:9.3pt/1.32 -apple-system,Helvetica,Arial,sans-serif;color:#111}
h1{font-size:15pt;margin:0 0 2px} h2{font-size:11pt;margin:8px 0 3px;border-bottom:1px solid #ccc}
p,ul{margin:3px 0} li{margin:1px 0} ul{padding-left:16px}
table{border-collapse:collapse;margin:4px 0;font-size:8.6pt} th,td{border:1px solid #ccc;padding:1px 5px;text-align:left}
th{background:#f2f2f2} code{font-size:8pt}
img{float:right;width:44%;margin:0 0 4px 10px}"""
html = Path("docs/WRITEUP.html")
html.write_text(f"<!doctype html><meta charset=utf-8><title>Trust Gate</title><style>{css}</style>{body}")
out = Path("docs/WRITEUP.pdf").resolve()
subprocess.run([sys.argv[1] if len(sys.argv) > 1 else CHROME, "--headless", "--disable-gpu",
                "--no-pdf-header-footer", f"--print-to-pdf={out}", html.resolve().as_uri()],
               check=True, capture_output=True)
html.unlink()
print("wrote", out)
