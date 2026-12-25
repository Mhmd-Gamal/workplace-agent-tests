"""Typeset REPORT.md as an A4 PDF with Typst (pip package `typst`).

Handles the Markdown the report uses: #/## headings, paragraphs, "- " lists, pipe tables,
**bold**, *italic*, `code` and [text](url) links.
    python scripts/report_pdf.py   ->  REPORT.pdf
"""
from __future__ import annotations

import re
from pathlib import Path

import typst

ROOT = Path(__file__).resolve().parent.parent
FONTS = None
try:  # RenderCV ships Source Sans 3; use it when present
    import rendercv_fonts
    FONTS = [str(Path(rendercv_fonts.__file__).parent)]
except ImportError:
    pass

PREAMBLE = r"""
#set page(paper: "a4", margin: (x: 1.8cm, y: 1.5cm), numbering: "1 / 1", number-align: center)
#set text(font: ("Source Sans 3", "Calibri", "Arial"), size: 9.6pt, lang: "en")
#set par(justify: false, leading: 0.52em, spacing: 0.75em)
#show heading.where(level: 1): it => block(below: 0.35em, text(size: 15pt, weight: "bold", fill: rgb(20, 40, 70), it.body))
#show heading.where(level: 2): it => block(above: 0.9em, below: 0.4em, text(size: 11pt, weight: "bold", fill: rgb(20, 40, 70), it.body))
#show link: set text(fill: rgb(20, 40, 70))
#set table(stroke: (x, y) => if y == 0 { (bottom: 0.6pt) } else { (bottom: 0.2pt + luma(200)) }, inset: (x: 4pt, y: 2.6pt))
#show table: set text(size: 8.4pt)
#show table: it => block(breakable: false, it)
#set list(spacing: 0.45em)
"""


def esc(s: str) -> str:
    return re.sub(r'([\\#$@<>\[\]~=_*`"])', r"\\\1", s)


def inline(s: str) -> str:
    out, i = [], 0
    pat = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`|\[([^\]]+)\]\(([^)]+)\)")
    for m in pat.finditer(s):
        out.append(esc(s[i:m.start()]))
        if m.group(1) is not None:
            out.append("#strong[" + inline(m.group(1)) + "]")
        elif m.group(2) is not None:
            out.append("#emph[" + inline(m.group(2)) + "]")
        elif m.group(3) is not None:
            out.append('#raw("' + m.group(3).replace("\\", "\\\\").replace('"', '\\"') + '")')
        else:
            out.append('#link("' + m.group(5) + '")[' + inline(m.group(4)) + "]")
        i = m.end()
    out.append(esc(s[i:]))
    return "".join(out)


def table(lines: list[str]) -> str:
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    header, body = rows[0], rows[2:]
    n = len(header)
    cols = "(" + ", ".join(["auto"] + ["1fr"] * (n - 1)) + ")" if n > 1 else "(1fr,)"
    cells = ["[" + "#strong[" + inline(c) + "]]" for c in header]
    for r in body:
        cells += ["[" + inline(c) + "]" for c in r]
    return f"#table(columns: {cols}, align: (x, y) => if x == 0 {{ left }} else {{ left }},\n  " + ", ".join(cells) + ")\n"


def convert(md: str) -> str:
    out, para, lines = [PREAMBLE], [], md.splitlines()
    i = 0

    def flush():
        if para:
            out.append(inline(" ".join(para)) + "\n")
            para.clear()

    while i < len(lines):
        l = lines[i]
        if not l.strip():
            flush(); i += 1; continue
        if l.startswith("#"):
            flush()
            level = len(l) - len(l.lstrip("#"))
            out.append("=" * level + " " + inline(l.lstrip("#").strip()) + "\n")
            i += 1; continue
        if l.lstrip().startswith("|"):
            flush()
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i]); i += 1
            out.append(table(block)); continue
        if l.startswith("- "):
            flush()
            while i < len(lines) and lines[i].startswith("- "):
                item = [lines[i][2:]]
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and not lines[i].startswith("- "):
                    item.append(lines[i].strip()); i += 1
                out.append("- " + inline(" ".join(item)) + "\n")
            continue
        para.append(l.strip()); i += 1
    flush()
    return "\n".join(out)


def main() -> None:
    src = convert((ROOT / "REPORT.md").read_text(encoding="utf-8"))
    (ROOT / "scripts" / "_report.typ").write_text(src, encoding="utf-8")
    pdf = typst.compile(str(ROOT / "scripts" / "_report.typ"), font_paths=FONTS or [])
    (ROOT / "REPORT.pdf").write_bytes(pdf)
    print("REPORT.pdf", len(pdf), "bytes")


if __name__ == "__main__":
    main()
