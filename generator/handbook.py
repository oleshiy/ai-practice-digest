"""Reader-facing Handbook chapters, separate from the edition calendar."""
from collections import defaultdict
from dataclasses import dataclass, replace
from html import escape
import re


SLUGS = ('agent-security-identity', 'decision-models', 'harnesstax')
INDEX = 'handbook/'
PATHS = {INDEX, *(f'{INDEX}{slug}/' for slug in SLUGS)} if SLUGS else set()
INTRO = 'Как проверять качество работы агентов и оценивать затраты на их запуск.'
HARNESS_PATH = INDEX + 'harnesstax/'
COMPARE_PATH = HARNESS_PATH + 'compare/'
COMPARE_SOURCE = 'handbook/harnesstax-compare.html'
if HARNESS_PATH in PATHS:
    PATHS.add(COMPARE_PATH)


@dataclass(frozen=True)
class Chapter:
    slug: str
    topic: str
    description: str
    title: str
    body: str


def chapters(root):
    folder = root / 'handbook'
    for slug in SLUGS:
        source = folder / f'{slug}.md'
        if folder.is_symlink() or source.is_symlink() or not source.is_file():
            raise ValueError(f'{slug}: expected a local Handbook chapter')
        match = re.fullmatch(
            r'---\ntopic: ([^\n]+)\ndescription: ([^\n]+)\n---\n+# ([^\n]+)\n+(.+)',
            source.read_text(), re.S)
        if not match or not all(field.strip() for field in match.groups()):
            raise ValueError(f'{slug}: expected topic, description, H1 and body')
        chapter = Chapter(slug, *match.groups())
        if re.search(r'^(?:# |!\[)', chapter.body, re.M):
            raise ValueError(f'{slug}: unexpected second title or image')
        yield chapter


def overview(book):
    groups = defaultdict(list)
    for entry in book:
        groups[entry.topic].append(
            f'<li><h3><a href="{entry.slug}/">{escape(entry.title)}</a></h3>'
            f'<p>{escape(entry.description)}</p></li>')
    sections = ''.join(f'<section><h2>{escape(topic)}</h2><ul>{"".join(rows)}</ul></section>'
                       for topic, rows in groups.items())
    return (f'<main id="main" class="home calendar handbook"><h1>Handbook</h1>'
            f'<p class="deck">{INTRO}</p>{sections}</main>')


def article(entry, book, markdown, plain_inline):
    content, toc = markdown(entry.body, toc_sections=True)
    links = ''.join(f'<li><a href="#{anchor}">{escape(plain_inline(title))}</a></li>'
                    for anchor, title in toc)
    others = ''.join(f'<li><a href="../{item.slug}/">{escape(item.title)}</a></li>'
                     for item in book if item != entry)
    related = ('<nav class="related" aria-label="Другие главы"><h2>Другие главы</h2>'
               f'<ul>{others}</ul></nav>') if others else ''
    return (
        '<main id="main"><header class="article-head">'
        f'<p class="eyebrow">{escape(entry.topic)}</p><h1>{escape(entry.title)}</h1>'
        f'<p class="deck">{escape(entry.description)}</p></header>'
        '<div class="read-layout navigation-top"><aside class="toc" aria-label="Оглавление">'
        f'<details open><summary>В этой главе</summary><ol>{links}</ol></details></aside>'
        f'<article class="prose">{content}</article></div>'
        f'{related}'
        '<div class="after-reading"><a href="../">Все главы Handbook</a>'
        '<a href="#main">К началу ↑</a></div></main>')


def handbook_pages(root, markdown, plain_inline):
    book = list(chapters(root))
    if not book:
        return
    listings = [
        replace(entry, topic='Бенчмарки', title='HarnessTax',
                description='Сравните цену и долю успешных запусков одной модели в Claude Code, Codex и Pi на четырёх бенчмарках.')
        if entry.slug == 'harnesstax' else entry for entry in book
    ]
    yield INDEX, 'Handbook', INTRO, overview(listings)
    for entry, listing in zip(book, listings):
        path = f'{INDEX}{entry.slug}/'
        if path == HARNESS_PATH:
            template = root / 'generator/harnesstax.html'
            if template.is_symlink() or not template.is_file():
                raise ValueError('Expected a local HarnessTax template')
            content, _ = markdown(entry.body, toc_sections=True)
            body = (template.read_text().replace('{{title}}', escape(entry.title))
                    .replace('{{description}}', escape(entry.description))
                    .replace('{{article}}', content))
        else:
            body = article(entry, listings, markdown, plain_inline)
        yield path, listing.title, listing.description, body
