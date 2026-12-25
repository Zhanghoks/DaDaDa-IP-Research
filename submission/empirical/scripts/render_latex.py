"""Generate a compilable, native LaTeX manuscript from the resolved Markdown."""

import re
import sys
from paths import MANUSCRIPT

# Escape ordinary prose, then restore the Markdown inline markup intentionally
# used by the manuscript. Tables use literal content (including p-value stars).
SPECIAL = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
    "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}
INLINE = re.compile(r"https?://[^\s]+|\.\./[A-Za-z0-9_/.-]+|(?<![a-z0-9])[a-f0-9]{40}(?![a-f0-9])|\*\*[^*]+\*\*|\*[^*]+\*")


def escape(text):
    return "".join(SPECIAL.get(c, c) for c in text)


def inline(text):
    parts = []
    start = 0
    for match in INLINE.finditer(text):
        parts.append(escape(text[start:match.start()]))
        token = match.group()
        if token.startswith("http"):
            parts.append(r"\url{" + token + "}")
        elif token.startswith("../") or re.fullmatch(r"[a-f0-9]{40}", token):
            parts.append(r"\nolinkurl{" + token + "}")
        elif token.startswith("**"):
            parts.append(r"\textbf{" + escape(token[2:-2]) + "}")
        else:
            parts.append(r"\emph{" + escape(token[1:-1]) + "}")
        start = match.end()
    parts.append(escape(text[start:]))
    return "".join(parts)


def table_widths(title, count):
    if title.startswith("表 11"):
        return [15, 30, 27, 28]
    if title.startswith("表 E2"):
        return [21, 10, 12, 12, 11, 9, 15, 10]
    if title.startswith("表 D") and count == 5:
        return [15, 15, 25, 30, 15]
    if title.startswith("表 G"):
        return [21, 43, 36]
    if title.startswith("表 E1"):
        return [32, 39, 29]
    return {
        3: [29, 36, 35], 4: [14, 45, 17, 24],
        5: [24, 19, 19, 19, 19], 6: [25, 15, 15, 15, 15, 15],
        7: [23, 15, 14, 12, 12, 10, 14],
        8: [20, 12, 12, 12, 11, 10, 11, 12],
    }[count]


def render_table(title, contents, note):
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in contents.splitlines() if not re.fullmatch(r"[| :\-]+", line)
    ]
    count = len(rows[0])
    assert all(len(row) == count for row in rows), title
    spec = "@{}"
    for index, width in enumerate(table_widths(title, count)):
        align = r"\RaggedRight" if index == 0 or count == 3 or title.startswith("表 11") or (count == 4 and index == 1) else r"\Centering"
        spec += ">{"+align+r"\arraybackslash}p{\dimexpr"+f"{width/100:.2f}\\linewidth-2\\tabcolsep\\relax"+"}"
    spec += "@{}"

    def row_line(row, header=False):
        cells = [escape(cell) for cell in row]
        if header:
            cells = [r"\textbf{" + cell + "}" for cell in cells]
        return " & ".join(cells) + r" \\"

    header = row_line(rows[0], True)
    label = escape(title)
    result = [
        r"{\small",
        r"\begin{longtable}{" + spec + "}",
        r"\caption*{" + label + r"}\\",
        r"\toprule", header, r"\midrule", r"\endfirsthead",
        r"\caption*{" + label + r"（续）}\\",
        r"\toprule", header, r"\midrule", r"\endhead",
        r"\midrule", r"\endfoot",
        r"\bottomrule", r"\endlastfoot",
        *(row_line(row) for row in rows[1:]),
        r"\end{longtable}",
        r"}",
        r"\papernote{" + escape(note.removeprefix("注　")) + "}",
    ]
    return "\n".join(result)


def render():
    blocks = (MANUSCRIPT / "paper.md").read_text().strip().split("\n\n")
    title, subtitle, english = blocks[:3]
    output = [
        "% !TEX program = xelatex",
        "% Generated from manuscript/markdown and empirical/results by compose.py.",
        (MANUSCRIPT / "layout.tex").read_text().strip(),
        r"\begin{center}",
        r"{\LARGE\bfseries " + inline(title[2:]) + r"\par}",
        r"\vspace{.45em}",
        r"{\large ——" + inline(subtitle[3:]) + r"\par}",
        r"\vspace{.45em}",
        r"{\normalsize " + inline(english) + r"\par}",
        r"\end{center}",
        r"\medskip",
    ]
    references = False
    i = 3
    while i < len(blocks):
        block = blocks[i].strip()
        if re.match(r"表 [A-Z]?\d+　", block):
            output.append(render_table(block, blocks[i+1], blocks[i+2]))
            i += 3
            continue
        if block.startswith("# "):
            heading = block[2:]
            references = heading == "参考文献"
            output.extend([
                r"\Needspace{6\baselineskip}",
                r"\section*{" + inline(heading) + "}",
                r"\phantomsection",
                r"\addcontentsline{toc}{section}{" + inline(heading) + "}",
            ])
        elif block.startswith("## "):
            output.append(r"\subsection*{" + inline(block[3:]) + "}")
        elif block.startswith("$$") and block.endswith("$$"):
            if r"\tag*{H1}" in block:
                output.append(r"\Needspace{9\baselineskip}")
            output.append("\n".join([r"\begin{equation*}", block[2:-2].strip(), r"\end{equation*}"]))
        elif block.startswith("!["):
            caption, filename = re.fullmatch(r"!\[(.*)\]\((.*)\)", block).groups()
            # The vector PDF is generated from exactly the same figure as its PNG.
            vector = filename.removesuffix(".png") + ".pdf"
            assert (MANUSCRIPT / vector).is_file()
            note = blocks[i+1].strip()
            output.extend([
                r"\begin{center}\begin{minipage}{.96\linewidth}\centering",
                r"\includegraphics[width=.95\linewidth]{" + vector + "}",
                r"\captionof*{figure}{" + inline(caption) + "}",
                r"\papernote{" + escape(note.removeprefix("注　")) + "}",
                r"\end{minipage}\end{center}",
            ])
            i += 2
            continue
        elif references:
            output.append(r"{\small\noindent\hangindent=2em\hangafter=1 " + inline(block) + r"\par\smallskip}")
        elif block.startswith(("摘要　", "关键词　")):
            name, content = block.split("　", 1)
            output.append(r"\noindent\textbf{" + name + r"}\quad " + inline(content) + r"\par\smallskip")
        elif block:
            output.append(inline(block) + "\n")
        i += 1
    output.append(r"\end{document}")
    rendered="\n\n".join(output)+"\n"
    if "--check" in sys.argv:
        assert (MANUSCRIPT/"main.tex").read_text()==rendered,"LaTeX source mismatch"
    else:
        (MANUSCRIPT/"main.tex").write_text(rendered)


if __name__ == "__main__":
    render()
