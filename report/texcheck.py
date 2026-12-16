#!/usr/bin/env python3
"""Structural checks on report/main.tex, for a machine with no TeX installed.

    python3 report/texcheck.py report/main.tex

This is NOT a compiler and does not replace one: compile on Overleaf before trusting
formatting or the page count. It catches the five things that silently break this
document and that a careless edit actually causes:

  1. an \\input that points at a file that is not there
  2. a macro used but never defined -- every results number in this paper is a macro,
     and an undefined one renders as nothing at all rather than as an error you notice
  3. an unmatched \\begin / \\end
  4. a \\ref or \\cite with no target
  5. a tabular row whose cell count disagrees with its column spec

Point 5 earned its place: it found a real break in the paired-comparison table, where
two columns had been added to the rows and not to the spec. The first version of that
same counter then produced six false mismatches of its own, by reading the width
argument of a p{...} column as extra columns; it counts such a column as one column
now. A checker that cries wolf is worse than no checker, so when this script reports a
problem, the problem is meant to be real.
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else 'main.tex').resolve()
HERE = ROOT.parent

# Commands supplied by LaTeX itself, IEEEtran, or the packages the preamble loads.
# A name here is assumed to exist; anything else must be defined in this source tree.
KNOWN = set('''
documentclass usepackage hypersetup raggedright begin end section subsection subsubsection paragraph title
author maketitle appendix appendices setlength tabcolsep path input include item itemize enumerate description textbf textit
emph texttt caption label ref cite url footnote centering centerline toprule midrule
bottomrule cmidrule addlinespace multicolumn multirow textwidth columnwidth linewidth includegraphics
bibitem thebibliography newcommand renewcommand providecommand IEEEauthorblockN
IEEEauthorblockA IEEEkeywords mbox hbox checkmark times rho kappa chi alpha beta sigma
mu noindent indent itemsep parskip textbackslash textdegree quad qquad hline small
footnotesize scriptsize large Large LARGE normalsize par smallskip medskip bigskip
protect left right frac sqrt sum ldots dots cdot pm approx leq geq neq infty
newpage clearpage pagebreak vspace hspace vfill hfill today textcolor color definecolor
textsuperscript textsubscript and date thanks abstract bfseries itshape ttfamily
'''.split())


def expand(path, seen=()):
    """[(file, lineno, text)] with \\input resolved depth-first and comments stripped."""
    out = []
    for i, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        text = re.sub(r'(?<!\\)%.*$', '', line)
        mo = re.match(r'\s*\\input\{([^}]+)\}', text)
        if mo:
            name = mo.group(1)
            child = HERE / (name if name.endswith('.tex') else name + '.tex')
            if child.exists() and child not in seen:
                out += expand(child, seen + (child,))
            else:
                out.append((path.name, i, f'@@MISSING INPUT {name}'))
            continue
        out.append((path.name, i, text))
    return out


def ncols(spec):
    """Columns declared by a tabular spec, counting p{...} as one column."""
    spec = re.sub(r'[pmb]\{(?:[^{}]|\{[^{}]*\})*\}', 'p', spec)
    spec = re.sub(r'[@!]\{(?:[^{}]|\{[^{}]*\})*\}', '', spec)
    spec = re.sub(r'\*\{\d+\}\{([^}]*)\}', r'\1', spec)
    return len(re.findall(r'[lcrpXsS]', spec.replace('|', '')))


def main():
    lines = expand(ROOT)
    body = '\n'.join(t for _, _, t in lines)
    problems = []

    # 1. missing inputs
    for f, i, t in lines:
        if t.startswith('@@MISSING INPUT'):
            problems.append(f'{f}:{i}: {t[2:]}')

    # 2. macros used but never defined
    defined = set(re.findall(
        r'\\(?:newcommand|renewcommand|providecommand)\s*\*?\s*\{?\\([A-Za-z]+)', body))
    for name in sorted(set(re.findall(r'\\([A-Za-z]+)', body))):
        if name not in defined and name not in KNOWN:
            problems.append(f'UNDEFINED MACRO: \\{name}')

    # 3. environments
    stack = []
    for f, i, t in lines:
        for kind, name in re.findall(r'\\(begin|end)\{([^}]+)\}', t):
            if kind == 'begin':
                stack.append((name, f, i))
            elif not stack:
                problems.append(f'{f}:{i}: \\end{{{name}}} with nothing open')
            elif stack[-1][0] != name:
                problems.append(f'{f}:{i}: \\end{{{name}}} closes '
                                f'\\begin{{{stack[-1][0]}}} from {stack[-1][1]}:{stack[-1][2]}')
                stack.pop()
            else:
                stack.pop()
    for name, f, i in stack:
        problems.append(f'{f}:{i}: \\begin{{{name}}} never closed')

    # 4. cross-references
    labels = set(re.findall(r'\\label\{([^}]+)\}', body))
    for r in sorted(set(re.findall(r'\\ref\{([^}]+)\}', body))):
        if r not in labels:
            problems.append(f'DANGLING REF: {r}')
    keys = set(re.findall(r'\\bibitem\{([^}]+)\}', body))
    for group in sorted(set(re.findall(r'\\cite\{([^}]+)\}', body))):
        for one in group.split(','):
            if one.strip() not in keys:
                problems.append(f'DANGLING CITE: {one.strip()}')

    # 5. figures on disk
    for g in sorted(set(re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', body))):
        if not (HERE / g).exists():
            problems.append(f'MISSING FIGURE: {g}')

    # 6. tabular rows against their column spec
    tables = 0
    for m in re.finditer(
            r'\\begin\{tabular\}\{((?:[^{}]|\{[^{}]*\})*)\}(.*?)\\end\{tabular\}', body, re.S):
        tables += 1
        n = ncols(m.group(1))
        near = body[max(0, m.start() - 500):m.end()]
        found = re.findall(r'\\label\{([^}]+)\}', near)
        name = found[-1] if found else '(unlabelled table)'
        for row in m.group(2).split('\\\\'):
            row = re.sub(r'\\(top|mid|bottom)rule', '', row)
            row = re.sub(r'\\cmidrule(\([lr]{1,2}\))?\{[^}]*\}', '', row).strip()
            if not row:
                continue
            span = sum(int(x) - 1 for x in re.findall(r'\\multicolumn\{(\d+)\}', row))
            got = len(row.split('&')) + span
            if got != n:
                problems.append(f'{name}: spec declares {n} columns, row supplies {got}: '
                                f'{row[:64]!r}')

    print(f'{len(lines)} source lines, {len(labels)} labels, '
          f'{len(defined)} macros defined, {tables} tabulars')
    if problems:
        print(f'\n{len(problems)} PROBLEM(S):')
        for p in problems:
            print('  ' + p)
        return 1
    print('\nno structural problems')
    return 0


if __name__ == '__main__':
    sys.exit(main())
