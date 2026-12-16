"""Static reader pages and a progressively enhanced Knowledge Base index."""
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from html import escape
import json
from urllib.parse import urlencode

from .calendar import GENITIVE
from .handbook import topic_anchor
from .knowledge import KINDS, feature_topic


INDEX = 'knowledge-base/'
PAGE_SIZE = 60
SECTIONS = {
    'edition': 'Выпуски',
    'area': 'Предметные области', 'topic': 'Темы', 'task': 'Задачи',
    'chapter': 'Главы Handbook', 'study': 'Исследования', 'benchmark': 'Бенчмарки',
    'model': 'Модели', 'company': 'Компании', 'tool': 'Инструменты и технологии',
    'metric': 'Метрики', 'case': 'Кейсы', 'practice': 'Практики',
    'finding': 'Сюжеты', 'hypothesis': 'Гипотезы', 'source': 'Источники',
    'result': 'Результаты',
}
TABS = {'': 'Каталог', 'edition': 'Выпуски', 'finding': 'Сюжеты',
         'benchmark': 'Бенчмарки', 'study': 'Исследования', 'result': 'Результаты'}
INTRO = 'Исследования, опыт компаний и результаты проверок.'


def link(href, title):
    return f'<a href="{escape(href)}">{escape(title)}</a>'


def query(**params):
    return '?' + urlencode(params)


def publication(node, prefix='../../'):
    url = node.get('url')
    if not url:
        return ''
    if url.startswith(('https://', 'http://')):
        return link(url, 'Источник ↗')
    label = 'Читать в Handbook'
    if node['kind'] == 'model' and url.startswith('handbook/harnesstax/#'):
        label = 'Сравнить в HarnessTax'
    if 'cost' in node:
        label = 'Открыть замер в HarnessTax'
    if not url.startswith('handbook/'):
        label = 'Читать выпуск' if node['kind'] == 'edition' else 'Читать в выпуске'
    return link(prefix + url, label)


def format_value(value, field):
    return (str(value) if field == 'cost' else f'{value:.1f}').replace('.', ',')


def measurement(node, nodes, prefix):
    """Short form shared by the results index and lists on connected pages."""
    model, bench, shell = (nodes[node[key]]['title'] for key in ('model', 'bench', 'shell'))
    cost, success = (format_value(node[field], field) for field in ('cost', 'success'))
    warning = ''
    if node.get('warning'):
        warning = ('<small>Если считать доступ к материалам бенчмарка провалом, '
                   f'доля успеха изменится. {escape(node["warning"])}.</small>')
    return (
        '<div class="kb-measure">'
        f'<div><strong>{link(prefix + node["id"] + "/", model + " · " + shell)}</strong>'
        f'<span>{escape(bench)}</span></div>'
        f'<div>Цена запуска<strong>{cost} $</strong></div>'
        f'<div>Успех<strong>{success} %</strong></div>{warning}</div>')


def metrics(node):
    rows = []
    for field, name, unit in [('cost', 'Цена запуска', '$'),
                              ('success', 'Доля успешных запусков', '%')]:
        low, high = (format_value(value, field) for value in node[field + '_ci'])
        value = format_value(node[field], field)
        rows.append(f'<div><dt>{name}</dt><dd><strong>{value} {unit}</strong>'
                    f'95%-й интервал по задачам {low}–{high} {unit}<br>'
                    f'{link(node[field + "_url"], "Данные исследования ↗")}</dd></div>')
    return ('<section><h2>Измерения HarnessTax</h2>'
            f'<p>Версия оболочки {escape(node["version"])}</p>'
            f'<dl class="kb-metrics">{"".join(rows)}</dl></section>')


def controls(ordered, counts):
    kinds = ''.join(f'<option value="{kind}">{name} ({counts[kind]})</option>'
                    for kind, name in SECTIONS.items() if counts[kind])
    tabs = ''.join(f'<a href="{query(kind=kind) if kind else "./"}" data-tab="{kind}">{title}</a>'
                   for kind, title in TABS.items() if not kind or counts[kind])

    def options(kind):
        return ''.join(f'<option value="{n["id"]}">{escape(n["title"])}</option>'
                       for n in ordered if n['kind'] == kind)

    # Long-tail tags are selected from search hits, not a menu with thousands of options.
    tags = ''.join(f'<optgroup label="{title}">{options(kind)}</optgroup>'
                   for kind, title in SECTIONS.items()
                   if counts[kind] and kind not in ('finding', 'source', 'edition'))
    editions = ''
    if counts['edition']:
        editions = ('<label>Сюжеты выпуска<select id="kb-edition"><option value="">Все даты</option>'
                    f'{options("edition")}</select></label>')
    return (
        '<div id="kb-controls" hidden>'
        '<div class="kb-filters" role="search" aria-label="Поиск по базе знаний">'
        '<label>Поиск<input type="search" id="kb-q" placeholder="Название, дата или URL"></label>'
        f'{editions}'
        f'<label>Раздел<select id="kb-kind"><option value="">Все разделы</option>{kinds}</select></label>'
        f'<label>Связано с<select id="kb-tag"><option value="">Любая связь</option>{tags}</select></label>'
        '</div><div class="kb-filters" id="kb-results" hidden>'
        f'<label>Модель<select id="kb-model"><option value="">Все модели</option>{options("model")}</select></label>'
        f'<label>Бенчмарк<select id="kb-bench"><option value="">Все бенчмарки</option>{options("benchmark")}</select></label>'
        '</div>'
        f'<nav class="kb-tabs" aria-label="Подборки">{tabs}</nav>'
        '<div class="kb-status"><span role="status" id="kb-status"></span>'
        '<button type="button" id="kb-reset">Сбросить фильтры</button></div></div>')


def date_label(node):
    if not node.get('date'):
        return ''
    day = date.fromisoformat(node['date'])
    return f'{day.day} {GENITIVE[day.month - 1]} {day.year}'


def catalog_order(nodes):
    order = {kind: i for i, kind in enumerate(SECTIONS)}

    def rank(node):
        # Keep each edition in reading order and each three-way shell comparison adjacent.
        return (order[node['kind']], -int(node.get('date', '0').replace('-', '')),
                node.get('edition', ''), node.get('position', 0), node['id'] == 'handbook',
                node.get('model', ''), node.get('bench', ''), node['title'].casefold())

    seen = set()
    picks, rest = [], []
    for node in sorted(nodes.values(), key=rank):
        kind = node['kind']
        if kind in ('edition', 'finding', 'area', 'topic', 'task', 'study', 'benchmark', 'case') and kind not in seen:
            picks.append(node)
            seen.add(kind)
        else:
            rest.append(node)
    return picks + rest


def catalog_json(nodes):
    """Send only reader-visible search fields. The browser derives reverse edges once."""
    rows = []
    for node in catalog_order(nodes):
        row = {field: node[field] for field in ('id', 'kind', 'title', 'summary', 'aliases', 'date', 'section', 'url')
               if node.get(field)}
        row['tags'] = [key for _, key in node.get('links', [])]
        if node['kind'] == 'finding' and node.get('edition'):
            row['edition'] = 'edition-' + node['edition']
        if 'cost' in node:
            row['measurement'] = measurement(node, nodes, '')
        rows.append(row)
    return json.dumps({'kinds': KINDS, 'rows': rows}, ensure_ascii=False, separators=(',', ':'))


def catalog_paths(nodes):
    return [INDEX] + [f'{INDEX}pages/{pos // PAGE_SIZE + 1}/'
                      for pos in range(PAGE_SIZE, len(nodes), PAGE_SIZE)]


def static_row(node, nodes, prefix, *, featured=False):
    kind = node['kind']
    stamp = date_label(node)
    label = KINDS[kind]
    if stamp:
        label += ' · ' + stamp
    if 'cost' in node:
        body = measurement(node, nodes, prefix)
    else:
        heading = 'h3' if featured else 'h2'
        body = (f'<div><{heading}>{link(prefix + node["id"] + "/", node["title"])}</{heading}>'
                f'<p>{escape(node["summary"])}</p></div>')
    direct = publication(node, prefix + '../') if featured or kind in ('edition', 'finding', 'source') else ''
    return f'<li><span>{escape(label)}{direct}</span>{body}</li>'


def architecture_nav(nodes):
    area = nodes.get('agent-architecture')
    if not area:
        return ''
    topics = ''.join(link(key + '/', nodes[key]['title']) for _, key in area['links']
                     if nodes[key]['kind'] == 'topic')
    return ('<nav class="kb-topics" aria-label="Темы архитектуры агентов">'
            + link(area['id'] + '/', area['title']) + topics + '</nav>')


def catalog(nodes, ordered, paths, number):
    """Static, crawlable pagination remains usable while the search index loads."""
    prefix = '../../' if number else ''
    start = number * PAGE_SIZE
    rows = ''.join(static_row(n, nodes, prefix) for n in ordered[start:start + PAGE_SIZE])
    pager = []
    for index in range(len(paths)):
        if index in (0, len(paths) - 1) or abs(number - index) <= 2:
            if index == number:
                pager.append(f'<strong aria-current="page">{index+1}</strong>')
            else:
                pager.append(link(prefix + paths[index][len(INDEX):] or './', str(index + 1)))
        elif abs(number - index) == 3:
            pager.append('…')
    navigation = (f'<nav class="kb-pager" aria-label="Страницы каталога">{" ".join(pager)}</nav>'
                  if len(paths) > 1 else '')
    if number:
        return ('<main id="main" class="home kb"><a href="../../">← Поиск по Knowledge Base</a>'
                f'<h1>Каталог · {number+1} из {len(paths)}</h1>{navigation}'
                f'<ul class="kb-list">{rows}</ul>{navigation}</main>')

    counts = Counter(n['kind'] for n in ordered)
    stats = ''
    if counts['edition']:
        latest = next(n for n in ordered if n['kind'] == 'edition')
        stories = sum(n['kind'] == 'finding' and bool(n.get('edition')) for n in ordered)
        stats = ('<div class="kb-stats">'
                 f'<span>Выпуски <b>{counts["edition"]}</b></span>'
                 f'<span>Сюжеты <b>{stories}</b></span>'
                 f'<span>Источники <b>{counts["source"]}</b></span>'
                 + link(latest['id'] + '/', date_label(latest) + ' →') + '</div>')
    version = sha256(catalog_json(nodes).encode()).hexdigest()[:16]
    return (
        '<main id="main" class="home kb"><header class="kb-hero">'
        '<h1>Knowledge Base</h1>'
        '<nav class="kb-actions" aria-label="Смотреть также">'
        '<a href="../handbook/">Handbook</a><a class="kb-graph" href="graph/">Граф связей →</a>'
        f'</nav></header>{stats or f"<p class=deck>{INTRO}</p>"}{architecture_nav(nodes)}{controls(ordered, counts)}'
        '<div id="kb-static"><noscript>Для поиска и фильтров включите JavaScript.</noscript>'
        f'<p id="kb-loading" role="status" hidden></p>{navigation}</div>'
        f'<ul class="kb-list" id="kb-list" data-index="catalog.json?v={version}">{rows}</ul>'
        f'<div id="kb-fallback">{navigation}</div>'
        '<nav id="kb-pager" class="kb-pager" aria-label="Страницы результатов" hidden>'
        '<button type="button" id="kb-prev">← Назад</button>'
        '<label>Страница <select id="kb-page"></select></label>'
        '<button type="button" id="kb-more">Далее →</button></nav></main>')


def listing(items, limit=6):
    def group(part):
        return '<ul>' + ''.join(f'<li>{item}</li>' for item in part) + '</ul>'
    first = group(items[:limit])
    if len(items) <= limit:
        return first
    return (first + f'<details><summary>Ещё {len(items) - limit}</summary>'
            f'{group(items[limit:])}</details>')


def references(title, relations, nodes, *, reverse=False, topic=False):
    """Keep verb phrases in their original direction for both ends of a link."""
    groups = defaultdict(list)
    for verb, key in relations:
        other = nodes[key]
        kind = other['kind']
        subject = link('../' + key + '/', other['title'])
        if topic and kind == 'finding' and (date := date_label(other)):
            row = f'{subject} <span>· {date}</span>'
        elif reverse:
            row = f'{subject} <span>· «{escape(verb)}»</span>'
        else:
            row = f'<span>{escape(verb)}</span> {subject}'
        if kind == 'result':
            row += f'<p>{escape(other["summary"])}</p>'
        if kind in ('source', 'chapter', 'edition', 'finding') and other.get('url'):
            row += ' · ' + publication(other)
        groups[kind].append(row)
    if not groups:
        return ''
    blocks = ''.join(f'<div class="kb-group"><h3>{name}</h3>{listing(groups[kind])}</div>'
                     for kind, name in SECTIONS.items() if kind in groups)
    return f'<section><h2>{title}</h2>{blocks}</section>'


def outgoing(node, nodes):
    edges = node.get('links', [])
    if node['kind'] != 'task' or not edges:
        return references('Связи', edges, nodes)
    steps = ''.join(f'<li>{escape(verb)}<br>{link("../" + target + "/", nodes[target]["title"])}</li>'
                    for verb, target in edges)
    return f'<section><h2>Порядок действий</h2><ol>{steps}</ol></section>'


def edition_stories(stories):
    if not stories:
        return ''
    rows = [f'<section class="kb-stories"><h2>Сюжеты выпуска · {len(stories)}</h2>']
    section = None
    for node in stories:
        current = node.get('section', '')
        if section != current:
            if section is not None:
                rows.append('</ol>')
            if current:
                rows.append(f'<h3>{escape(current)}</h3>')
            rows.append(f'<ol start="{node["position"]}">')
            section = current
        subject = link('../' + node['id'] + '/', node['title'])
        rows.append(f'<li>{subject} · {publication(node)}</li>')
    return ''.join(rows) + '</ol></section>'


def entity(node, nodes, incoming):
    key, kind = node['id'], node['kind']
    related, results, stories, featured = [], {}, [], []
    for verb, source in incoming:
        other = nodes[source]
        if kind == 'edition' and other.get('position') and other['edition'] == node['edition']:
            stories.append(other)
        elif 'cost' in other:
            results[source] = measurement(other, nodes, '../')
        elif kind == 'topic' and feature_topic(nodes, other) == key:
            featured.append(other)
        else:
            related.append((verb, source))
    handbook = {'benchmark': ('benchmarks', 'Бенчмарки'), 'task': ('tasks', 'Задачи'),
                'topic': (topic_anchor(key), 'Тема') if featured else ('topics', 'Темы')}
    related_chapter = ''
    if kind in handbook:
        section, name = handbook[kind]
        related_chapter = link('../../handbook/#' + section, name + ' в Handbook')
    comparisons = compare = ''
    if results or (kind in ('model', 'benchmark', 'study', 'tool') and any(
            nodes[target]['kind'] == 'result' for _, target in related + node.get('links', []))):
        param = {'model': 'model', 'benchmark': 'bench'}.get(kind, 'tag')
        href = '../' + query(kind='result', **{param: key})
        compare = link(href, 'Сравнить результаты →' if results else 'Все результаты →')
    if stories:
        compare = link('../' + query(edition=key), 'Поиск по выпуску →')
    if kind == 'topic':
        compare = link('../' + query(tag=key), 'Все материалы по теме →')
    reading = ''
    if featured:
        items = ''.join(static_row(item, nodes, '../', featured=True) for item in featured)
        reading = f'<section><h2>С чего начать</h2><ul class="kb-list">{items}</ul></section>'
    if results:
        comparisons = (
            f'<section><h2>Замеры HarnessTax · {len(results)}</h2>'
            f'<div class="kb-comparisons">{listing(list(results.values()))}</div></section>')
    context = ''
    if kind == 'finding' and node.get('date'):
        text = ' · '.join(filter(None, [date_label(node), node.get('section')]))
        context = f'<p class="eyebrow">{escape(text)}</p>'
    return (
        '<main id="main" class="home kb kb-page"><nav class="kb-trail" aria-label="Путь">'
        f'<a href="../">← Knowledge Base</a> / {link("../" + query(kind=kind), SECTIONS[kind])}</nav>'
        f'{context}<h1>{escape(node["title"])}</h1><p class="deck">{escape(node["summary"])}</p>'
        f'<nav class="kb-actions" aria-label="Подробнее">{compare}{publication(node)}{related_chapter}'
        f'<a class="kb-graph" href="../graph/#{key}">На графе →</a></nav>'
        + (metrics(node) if 'cost' in node else '')
        + edition_stories(stories)
        + reading
        + outgoing(node, nodes)
        + references('По теме' if kind == 'topic' else 'Где упоминается', related, nodes,
                     reverse=True, topic=kind == 'topic')
        + comparisons + '</main>')


def knowledge_pages(nodes):
    ordered = catalog_order(nodes)
    incoming = defaultdict(list)
    for node in ordered:
        for verb, target in node.get('links', []):
            incoming[target].append((verb, node['id']))
    paths = catalog_paths(nodes)
    for number, path in enumerate(paths):
        title = 'Knowledge Base' + (f' · Страница {number + 1}' if number else '')
        yield path, title, INTRO, catalog(nodes, ordered, paths, number)
    for key, node in nodes.items():
        yield INDEX + key + '/', node['title'], node['summary'], entity(node, nodes, incoming[key])
