"""One standalone reader, separate from the archive and knowledge base."""
from html import escape
from itertools import groupby

from .compact import LINK, plain_inline

PATH = 'compare/2026-12-16/'
ORIGINAL = '2026-12-16-daily'
ASSETS = ('comparison.css', 'comparison.js')
VERSIONS = {
    'a': ('А', 'Опубликованный текст'),
    'b': ('Б', 'Автор и содержательный редактор'),
    'c': ('В', 'Литературная редактура Б'),
    'd': ('Г', 'Финальная стилистическая правка В'),
    'e': ('Д', 'Новая редакция. Заголовки проверили отдельно от текста'),
}
# Permanent story links in the order of the original edition.
ANCHORS = """
raven gemini-titanium decisions-api gemini-live outlook mcp-events
uber-swe jetbrains-review kiro-memory anthropic-agents claude-sessions kiro-hints
backofficebench harbor inkling qwenpaw wise datadog-gateway workers-oidc
oci-skills microvm copilot-evals adk-java webmcp tokenizers linux-cache
block productivity artifacts telekom crawlers
scientists jalapeno duet arm hardware protein-design lyria astra
""".split()


def stories(text):
    section = None
    entries = []
    for block in text.strip().split('\n\n'):
        if block.startswith('## ') and '\n' not in block:
            section = block[3:]
        elif block.startswith('### ') and section and LINK.fullmatch(block[4:]):
            entries.append((section, block[4:], []))
        elif entries and not block.startswith('#') and section == entries[-1][0] and block.strip():
            entries[-1][2].append(block)
        else:
            raise ValueError('Expected sections, linked headlines and paragraphs')
    if len(entries) != len(ANCHORS) or any(not paragraphs for _, _, paragraphs in entries):
        raise ValueError('Incomplete comparison')
    return entries


def clarifications(text):
    blocks = text.strip().split('\n\n')
    notes = {}
    for header, paragraph in zip(blocks[::2], blocks[1::2], strict=True):
        anchor = header.removeprefix('## ')
        if not header.startswith('## ') or anchor not in ANCHORS or anchor in notes:
            raise ValueError(f'Invalid clarification heading: {header}')
        if '\n' in paragraph or not paragraph.strip() or '://' in paragraph:
            raise ValueError(f'Expected a plain clarification: {anchor}')
        notes[anchor] = paragraph
    return notes


def page(root, inline):
    notes = clarifications((root / PATH / 'notes.md').read_text())
    editions = [stories((root / PATH / f'{key.upper()}.md').read_text()) for key in VERSIONS]
    title = '39 новостей в пяти версиях'
    description = 'Сравните пять версий каждой из 39 новостей за 16 декабря 2026 года или прочитайте выпуск в одной редакции.'
    legend = ''.join(f'<li><b>{label}</b>{note}</li>' for label, note in VERSIONS.values())
    modes = ''.join(f'<button value="{key}" aria-label="{label}. {note}">{label}</button>'
                    for key, (label, note) in VERSIONS.items())
    picker, content = [], []
    paired = zip(ANCHORS, *editions, strict=True)
    for section, rows in groupby(paired, key=lambda row: row[1][0]):
        picker.append(f'<optgroup label="{escape(section)}">')
        content.append(f'<h2>{escape(section)}</h2>')
        for anchor, *versions in rows:
            headline = versions[0][1]
            source = LINK.fullmatch(headline)[2]
            picker.append(f'<option value="{anchor}">{escape(plain_inline(headline))}</option>')
            content.append(f'<article id="{anchor}"><a class="permalink" href="#{anchor}">Ссылка на новость</a>'
                           '<div class="versions">')
            for (key, (label, note)), (rubric, heading, paragraphs) in zip(VERSIONS.items(), versions):
                if rubric != section or LINK.fullmatch(heading)[2] != source:
                    raise ValueError(f'Inconsistent comparison at {anchor}')
                body = ''.join(f'<p>{inline(p)}</p>' for p in paragraphs)
                if key == 'a' and anchor in notes:
                    body += f'<aside class="clarification"><strong>Уточнение</strong>{escape(notes[anchor])}</aside>'
                content.append(f'<section data-version="{key}"><b title="{note}">{label}</b>'
                               f'<h3>{inline(heading)}</h3>{body}</section>')
            content.append('</div></article>')
        picker.append('</optgroup>')
    return title, description, f"""
<main id="main" class="comparison">
  <header>
    <a href="../../{ORIGINAL}.html">← Выпуск за 16 декабря 2026 года</a>
    <h1>{title}</h1>
    <p>Читайте одну версию выпуска или выберите «Все», чтобы сравнить тексты каждой новости.</p>
    <ul>{legend}</ul>
  </header>
  <div class="controls" hidden>
    <div role="group" aria-label="Версия текста"><button value="all">Все</button>{modes}</div>
    <select aria-label="К новости"><option value="">Рубрики и новости</option>{''.join(picker)}</select>
  </div>
  {''.join(content)}
  <a href="#main">К началу ↑</a>
</main>"""
