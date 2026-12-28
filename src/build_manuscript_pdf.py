"""Compile manuscript/revised_manuscript.md into a crisp, publication-grade PDF via WeasyPrint."""

from __future__ import annotations

from pathlib import Path

import markdown
import weasyprint

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "manuscript" / "revised_manuscript.md"
PDF_PATH = ROOT / "manuscript" / "revised_manuscript.pdf"

CSS = """
@page {
    size: letter;
    margin: 0.72in 0.7in 0.75in 0.7in;
    @bottom-center {
        content: "Arithmetic Audit & Uniform-Context Reproducibility Prototype (v3.1.1)  ·  Page " counter(page) " of " counter(pages);
        font-family: "DejaVu Sans", sans-serif;
        font-size: 7.5pt;
        color: #64748b;
    }
}
@page :first {
    @bottom-center {
        content: "Revised Audit Manuscript (v3.1.1)  ·  Page " counter(page) " of " counter(pages);
    }
}
body {
    font-family: "DejaVu Serif", Georgia, serif;
    font-size: 9.4pt;
    line-height: 1.42;
    color: #1e293b;
}
h1 {
    font-family: "DejaVu Sans", sans-serif;
    font-size: 17.5pt;
    line-height: 1.22;
    color: #0f172a;
    border-bottom: 2.5px solid #1b365d;
    padding-bottom: 8px;
    margin-top: 0;
    margin-bottom: 10px;
}
h2 {
    font-family: "DejaVu Sans", sans-serif;
    font-size: 12.2pt;
    color: #1b365d;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 3px;
    margin-top: 14px;
    margin-bottom: 6px;
    page-break-after: avoid;
}
h3 {
    font-family: "DejaVu Sans", sans-serif;
    font-size: 10.2pt;
    color: #0d7c7b;
    margin-top: 12px;
    margin-bottom: 5px;
    page-break-after: avoid;
}
p {
    margin: 0 0 7px 0;
    text-align: justify;
}
ul, ol {
    margin: 4px 0 8px 18px;
    padding: 0;
}
li {
    margin-bottom: 3px;
}
table {
    width: 100%;
    table-layout: auto;
    border-collapse: collapse;
    margin: 9px 0 11px 0;
    font-family: "DejaVu Sans", sans-serif;
    font-size: 5.9pt;
    line-height: 1.24;
    page-break-inside: auto;
    overflow-wrap: break-word;
}
thead {
    display: table-header-group;
}
tr {
    page-break-inside: avoid;
}
th {
    background-color: #1b365d;
    color: #ffffff;
    font-weight: 700;
    text-align: left;
    padding: 3.5px 3px;
    border: 0.4px solid #1b365d;
    word-break: normal;
}
th code {
    background-color: rgba(255, 255, 255, 0.16);
    color: #ffffff;
    font-size: 5.6pt;
    padding: 0 2px;
}
td {
    padding: 3px 3px;
    border: 0.4px solid #cbd5e1;
    vertical-align: top;
}
tbody tr:nth-child(even) {
    background-color: #f8fafc;
}
blockquote {
    border-left: 3.5px solid #0d7c7b;
    background-color: #f0fdfa;
    padding: 7px 11px;
    margin: 8px 0 10px 0;
    font-size: 8.8pt;
    color: #0f172a;
}
code {
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 8pt;
    background-color: #f1f5f9;
    padding: 1px 3px;
    border-radius: 2px;
}
pre {
    background-color: #f8fafc;
    border: 0.5px solid #cbd5e1;
    padding: 8px;
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 7.5pt;
    overflow-x: auto;
    line-height: 1.32;
}
img {
    max-width: 100%;
    height: auto;
    display: block;
    margin: 10px auto 4px auto;
    border: 0.5px solid #e2e8f0;
    padding: 3px;
    background: #ffffff;
}
"""


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    body_html = markdown.markdown(
        md_text,
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Arithmetic Audit and Uniform-Context Reproducibility Prototype (v3.1.1)</title>
<style>{CSS}</style>
</head>
<body>
{body_html}
</body>
</html>
"""
    # Resolve relative image paths cleanly from manuscript/
    weasyprint.HTML(string=html, base_url=str(MD_PATH.parent)).write_pdf(str(PDF_PATH))
    print(f"Compiled {PDF_PATH} ({PDF_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
