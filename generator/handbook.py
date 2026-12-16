"""Reader-facing Handbook chapters, separate from the edition calendar."""
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from html import escape
import re

from .knowledge import KINDS, feature_topic


SLUGS = ('agent-security-identity', 'decision-models', 'harnesstax')
INDEX = 'handbook/'
PATHS = {INDEX, *(f'{INDEX}{slug}/' for slug in SLUGS)} if SLUGS else set()
INTRO = 'Инженерные практики для команд ИИ-платформ. Главы, подборки из дайджеста и сравнения на бенчмарках.'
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


def linked(nodes, node, kind):
    return [nodes[key] for _, key in node['links'] if nodes[key]['kind'] == kind]


def entity(node, prefix):
    return f'<a href="{prefix}knowledge-base/{node["id"]}/">{escape(node["title"])}</a>'


def tags(nodes, node, prefix, *, preview=False):
    """Short previews in the contents, typed groups in each chapter."""
    groups = []
    for kind, title in [('topic', 'Темы'), ('company', 'Компании'), ('model', 'Модели'),
                        ('tool', 'Инструменты')]:
        if preview and kind == 'topic':
            continue
        targets = linked(nodes, node, kind)
        if targets:
            visible = targets[:2] if preview else targets
            links = ''.join(entity(target, prefix) for target in visible)
            label = title if len(visible) > 1 else KINDS[kind]
            groups.append(f'<div><span>{label}</span>{links}</div>')
    if not groups:
        return ''
    rows = ''.join(groups[:2] if preview else groups)
    return f'<div class="book-tags">{rows}</div>'


def feature(nodes, node, entry=None, *, topic=None):
    if entry:
        kind, href, title, description = 'Глава', entry.slug + '/', entry.title, entry.description
    else:
        kind, href = 'Из дайджеста', '../' + node['url']
        title, description = node['title'], node['summary']
    label = entity(topic, '../') if topic else ''
    return (f'<div class="book-feature"><header>{label}<span class="book-label">{kind}</span></header>'
            f'<h3><a href="{escape(href)}">{escape(title)}</a></h3>'
            f'<p>{escape(description)}</p>{tags(nodes, node, "../", preview=True)}</div>')


def quick_links(book, nodes):
    links = []
    for entry in book[:3]:
        primary = linked(nodes, nodes['chapter-' + entry.slug], 'topic')[0]['title']
        label = primary if entry.title.startswith((primary + ' ', primary + '.')) else entry.title
        links.append(f'<a href="{entry.slug}/">{escape(label)}</a>')
    if len(book) > 3:
        links.append('<a href="../knowledge-base/?kind=chapter">Все главы →</a>')
    return ('<nav class="book-chapters" aria-label="Главы Handbook">'
            f'<span class="book-label">Главы</span><div>{" ".join(links)}</div></nav>')


def topic_anchor(key):
    # Keep the existing benchmark directory at its original address.
    return 'topic-' + key if key in {'main', 'topics', 'tasks', 'benchmarks'} else key


def contents(book, nodes):
    by_topic = defaultdict(list)
    for entry in book:
        chapter = nodes['chapter-' + entry.slug]
        by_topic[feature_topic(nodes, chapter)].append((chapter, entry))
    findings = [node for node in nodes.values() if node['kind'] == 'finding'
                and node.get('url') and not node['url'].startswith('https://')]
    for node in findings:
        if topic := feature_topic(nodes, node):
            by_topic[topic].append((node, None))
    for number, area in enumerate(linked(nodes, nodes['handbook'], 'area'), 1):
        topics = linked(nodes, area, 'topic')
        links = ''.join(f'<li>{entity(topic, "../")}</li>' for topic in topics)
        highlights = ''
        for topic in topics:
            key = topic['id']
            if not by_topic[key]:
                continue
            items = ''.join(feature(nodes, node, entry, topic=topic) for node, entry in by_topic[key])
            highlights += f'<div class="book-topic" id="{topic_anchor(key)}">{items}</div>'
        if not highlights:
            ids = {topic['id'] for topic in topics}
            example = next((n for n in findings if any(target in ids for _, target in n['links'])), None)
            if not example:
                raise ValueError(f'{area["id"]}: no Handbook chapters or digest examples')
            highlights = feature(nodes, example)
        yield (
            f'<section class="book-part" id="{area["id"]}"><div>'
            f'<h2><span>{number:02}</span>{entity(area, "../")}</h2>'
            f'<div class="book-label">Тематические подборки</div><ul>{links}</ul></div>'
            f'<div>{highlights}</div></section>')


def benchmarks(nodes):
    counts = Counter(n['kind'] for n in nodes.values())
    links = ''.join(
        f'<li><a href="../knowledge-base/?kind={kind}">{label}<span>{counts[kind]}</span></a></li>'
        for kind, label in [('benchmark', 'Бенчмарки'), ('study', 'Исследования'),
                            ('result', 'Результаты')])
    return (
        '<section id="benchmarks" class="book-part"><div>'
        '<h2>Бенчмарки</h2>'
        f'<ul class="book-catalog">{links}</ul></div>'
        '<div class="book-feature"><span class="book-label">Пример сравнения</span>'
        '<h3><a href="harnesstax/#swe/fable/all">Claude Fable 5 на SWE-bench Lite</a></h3>'
        '<p>Сколько стоит запуск в Claude Code, Codex и Pi? Сравните расходы на токены '
        'и долю успешных запусков на одних и тех же задачах.</p>'
        '<a href="../knowledge-base/harnesstax/">Как устроено исследование HarnessTax →</a>'
        '</div></section>')


def overview(book, nodes):
    tasks = ''.join(f'<li>{entity(node, "../")}</li>' for node in nodes.values()
                    if node['kind'] == 'task')
    return (
        '<main id="main" class="home book"><div class="book-head"><h1>Handbook</h1>'
        '<form action="../knowledge-base/" role="search">'
        '<input type="search" name="q" placeholder="Поиск в Knowledge Base" aria-label="Поиск в Knowledge Base">'
        '<button type="submit">Найти</button></form></div>'
        '<nav class="book-nav" aria-label="Разделы Handbook">'
        '<a href="#topics">По темам</a><a href="#tasks">По задачам</a>'
        '<a href="#benchmarks">Бенчмарки</a>'
        '<a href="../knowledge-base/graph/#handbook">Граф связей →</a></nav>'
        f'{quick_links(book, nodes)}'
        f'<div id="topics">{"".join(contents(book, nodes))}</div>'
        f'<section id="tasks"><h2>По задачам</h2><ul>{tasks}</ul></section>'
        f'{benchmarks(nodes)}'
        '<div class="book-bottom"><a href="../knowledge-base/">Knowledge Base →</a>'
        '<a href="#main">К началу ↑</a></div></main>')


def chapter_navigation(nodes, entry):
    if nodes is None:
        return '', ''
    node = nodes['chapter-' + entry.slug]
    base = '../../knowledge-base/'
    context = (
        '<nav class="book-context" aria-label="Теги и связи главы">'
        f'<div class="book-links"><a href="{base}{node["id"]}/">Теги в Knowledge Base</a>'
        f'<a href="{base}graph/#{node["id"]}">Граф связей →</a>'
        '<a href="#related">Связанные материалы ↓</a></div>'
        f'{tags(nodes, node, "../../")}</nav>')
    related = dict.fromkeys(target for _, target in node['links'])
    for key, other in nodes.items():
        if any(target == node['id'] for _, target in other['links']):
            related[key] = None
    items = ''.join(
        f'<li><span>{KINDS[kind]}</span>{entity(nodes[key], "../../")}</li>'
        for kind in ('task', 'case', 'study', 'practice', 'finding', 'hypothesis')
        for key in related if nodes[key]['kind'] == kind)
    reading = (
        '<nav class="book-reading" id="related" aria-label="Связанные материалы">'
        f'<h2>Связанные материалы</h2><ul>{items}</ul>'
        f'<a href="{base}?tag={node["id"]}">Все связи главы в Knowledge Base →</a></nav>')
    return context, reading


def article(entry, book, markdown, plain_inline, context, reading):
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
        f'{context}<p class="deck">{escape(entry.description)}</p></header>'
        '<div class="read-layout navigation-top"><aside class="toc" aria-label="Оглавление">'
        f'<details open><summary>В этой главе</summary><ol>{links}</ol></details></aside>'
        f'<article class="prose">{content}</article></div>'
        f'{reading}{related}'
        '<div class="after-reading"><a href="../">Все главы Handbook</a>'
        '<a href="#main">К началу ↑</a></div></main>')


def handbook_pages(root, markdown, plain_inline, nodes=None):
    book = list(chapters(root))
    if not book:
        return
    listings = [
        replace(entry, topic='Бенчмарки', title='HarnessTax',
                description=nodes['chapter-harnesstax']['summary'] if nodes is not None else entry.description)
        if entry.slug == 'harnesstax' else entry for entry in book
    ]
    if nodes is not None:
        yield INDEX, 'Handbook', INTRO, overview(listings, nodes)
    for entry, listing in zip(book, listings):
        path = f'{INDEX}{entry.slug}/'
        context, reading = chapter_navigation(nodes, entry)
        if path == HARNESS_PATH:
            template = root / 'generator/harnesstax.html'
            if template.is_symlink() or not template.is_file():
                raise ValueError('Expected a local HarnessTax template')
            content, _ = markdown(entry.body, toc_sections=True)
            body = (template.read_text().replace('{{title}}', escape(entry.title))
                    .replace('{{description}}', escape(entry.description))
                    .replace('{{context}}', context)
                    .replace('{{reading}}', reading)
                    .replace('{{article}}', content))
        else:
            body = article(entry, listings, markdown, plain_inline, context, reading)
        yield path, listing.title, listing.description, body
