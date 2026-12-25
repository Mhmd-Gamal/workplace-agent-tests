"""Typeset REPORT.md as REPORT.pdf with Typst.

    pip install typst
    python scripts/report_pdf.py

Only covers the Markdown the report uses: headings, paragraphs, "- " lists, pipe tables,
**bold**, *italic*, `code` and links.
"""
from __future__ import annotations

import re
from itertools import groupby
from pathlib import Path

import typst

ROOT = Path(__file__).resolve().parent.parent

try:  # RenderCV ships Source Sans 3. Without it, Typst falls back to Calibri or Arial.
    import rendercv_fonts
    FONT_PATHS = [str(Path(rendercv_fonts.__file__).parent)]
except ImportError:
    FONT_PATHS = []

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

INLINE = re.compile(
    r"\*\*(?P<bold>.+?)\*\*"
    r"|\*(?P<italic>.+?)\*"
    r"|`(?P<code>.+?)`"
    r"|\[(?P<label>[^\]]+)\]\((?P<url>[^)]+)\)"
)


def escape(text: str) -> str:
    return re.sub(r'([\\#$@<>\[\]~=_*`"])', r"\\\1", text)


def inline(text: str) -> str:
    out, end = [], 0
    for m in INLINE.finditer(text):
        out.append(escape(text[end:m.start()]))
        if m["bold"]:
            out.append(f"#strong[{inline(m['bold'])}]")
        elif m["italic"]:
            out.append(f"#emph[{inline(m['italic'])}]")
        elif m["code"]:
            code = m["code"].replace("\\", "\\\\").replace('"', '\\"')
            out.append(f'#raw("{code}")')
        else:
            out.append(f'#link("{m["url"]}")[{inline(m["label"])}]')
        end = m.end()
    out.append(escape(text[end:]))
    return "".join(out)


def table(lines: list[str]) -> str:
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]
    header, body = rows[0], rows[2:]  # rows[1] is the |---| line
    columns = ", ".join(["auto"] + ["1fr"] * (len(header) - 1))
    cells = [f"[#strong[{inline(cell)}]]" for cell in header]
    cells += [f"[{inline(cell)}]" for row in body for cell in row]
    return f"#table(columns: ({columns}), align: left,\n  {', '.join(cells)})"


def bullets(lines: list[str]) -> str:
    items = []
    for line in lines:
        if line.startswith("- "):
            items.append(line[2:])
        else:
            items[-1] += " " + line.strip()
    return "\n\n".join(f"- {inline(item)}" for item in items)


def block(lines: list[str]) -> str:
    first = lines[0]
    if first.startswith("#"):
        marks, title = first.split(" ", 1)
        return "=" * len(marks) + " " + inline(title)
    if first.startswith("|"):
        return table(lines)
    if first.startswith("- "):
        return bullets(lines)
    return inline(" ".join(line.strip() for line in lines))


def convert(markdown: str) -> str:
    # Blocks in REPORT.md are always separated by a blank line.
    groups = groupby(markdown.splitlines(), key=lambda line: bool(line.strip()))
    blocks = [block(list(lines)) for has_text, lines in groups if has_text]
    return "\n\n".join([PREAMBLE, *blocks]) + "\n"


def main() -> None:
    source = ROOT / "scripts" / "_report.typ"
    source.write_text(convert((ROOT / "REPORT.md").read_text(encoding="utf-8")), encoding="utf-8")
    pdf = typst.compile(str(source), font_paths=FONT_PATHS)
    (ROOT / "REPORT.pdf").write_bytes(pdf)
    print(f"REPORT.pdf, {len(pdf):,} bytes")


if __name__ == "__main__":
    main()
