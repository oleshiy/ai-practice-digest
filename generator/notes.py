"""Standalone Markdown pages, outside the edition and library collections."""
import html
import re
from .compact import plain_inline


HEAD = """<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<style>
main{max-width:52rem;margin:auto;padding:2rem clamp(1rem,4vw,2rem)}
h1{font-size:clamp(1.8rem,4.6vw,2.7rem);text-wrap:balance}
.prose li,.prose li p{margin-bottom:.55rem}
table{width:100%;margin:1.5rem 0;border-collapse:collapse;font-size:.94rem;
  font-variant-numeric:tabular-nums;line-height:1.45;overflow-wrap:anywhere}
th,td{text-align:left;vertical-align:top;padding:.6rem;border-bottom:1px solid var(--line)}
thead th{background:var(--wash);color:var(--muted)}
@media(max-width:640px){
  table,tbody,tr,th{display:block}
  thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  tr{margin-bottom:1rem}
  tbody th{background:var(--wash)}
  tbody th,td{display:grid;grid-template-columns:minmax(8em,42%) 1fr;gap:.7rem}
  tbody th::before,td::before{content:attr(data-label);color:var(--muted)}
}
</style>"""


def sources(root):
    for source in sorted((root / 'notes').glob('*.md')):
        if source.is_symlink() or not re.fullmatch('[a-z0-9-]+', source.stem):
            raise ValueError(f'Invalid note: {source.name}')
        yield f'notes/{source.stem}/', source


def table(lines, inline):
    """Render a pipe table with column labels on narrow screens."""
    rows = [[cell.strip() for cell in line[1:-1].split('|')] for line in lines]
    labels = rows[0]
    if (len(rows) < 3 or len(labels) < 2 or not all(labels)
            or any(not line.endswith('|') for line in lines)
            or any(len(row) != len(labels) for row in rows)
            or not all(re.fullmatch(r':?-+:?', cell) for cell in rows[1])):
        raise ValueError('Malformed Markdown table')
    head = ''.join(f'<th scope="col">{inline(label)}</th>' for label in labels)
    first = html.escape(plain_inline(labels[0]))
    body = []
    for row in rows[2:]:
        cells = ''.join(
            f'<td data-label="{html.escape(plain_inline(label))}"><span>{inline(cell)}</span></td>'
            for label, cell in zip(labels[1:], row[1:]))
        body.append(f'<tr><th scope="row" data-label="{first}">{inline(row[0])}</th>{cells}</tr>')
    return f'<table><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def pages(root, markdown):
    for path, source in sources(root):
        text = source.read_text(encoding='utf-8')
        if not text.startswith('# ') or text.count('\n# ') or '![' in text:
            raise ValueError(f'Expected one title and text only: {source.name}')
        title = text.splitlines()[0][2:].strip()
        content, _ = markdown(text, tables=True)
        if not title or not content:
            raise ValueError(f'Empty note: {source.name}')
        body = (f'<main id="main"><h1>{html.escape(title)}</h1>'
                f'<article class="prose">{content}</article></main>')
        yield path, title, body
