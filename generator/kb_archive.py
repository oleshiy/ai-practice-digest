"""Derive KB entries from the same public editions and anchors as the reader."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import re
from urllib.parse import urlsplit

from .compact import LINK, PRACTICE, SECTION, compact_outline, plain_inline
from .kb_topics import classify


@dataclass
class Story:
    anchor: str
    section: str
    title: str
    text: str
    references: list


def _plain(value):
    return ' '.join(plain_inline(value).split())


def _story(anchor, section, heading, body, supporting=()):
    refs = LINK.findall('\n'.join((heading, body, *supporting)))
    text = _plain(re.sub(r'^#### |^!\[.*\] *\(assets/[^)]+\)$', '', body, flags=re.M))
    title = _plain(heading)
    if not title:
        # Keep punctuation (e.g. dashes and abbreviations) within a linked title.
        first = LINK.match(body)
        if first and re.match(r'(?:[.?!]| — |$)', body[first.end():]):
            title = _plain(first[1]).removesuffix('.')
            text = _plain(body[first.end():]).lstrip('.!? —')
        else:
            title, *rest = re.split(r'(?<=[.!?])\s+', text, maxsplit=1)
            title, text = title.removesuffix('.'), ' '.join(rest)
    return Story(anchor, _plain(section), title, text, refs)


def _compact(edition):
    body = edition['body']
    outline = compact_outline(body, edition.get('finding_ids'))
    lines = body.splitlines()
    section = ''
    for i, line in enumerate(lines):
        label = SECTION.fullmatch(line)
        if line.startswith('## ') or label:
            section = (line[3:] if not label else label[1]).strip().rstrip(':')
        topic = outline['paragraphs'].get(i)
        if not topic or 'url' not in topic:
            continue
        end = i + 1
        while end < len(lines) and lines[end].strip() and not re.match(r'^(#{1,4} |\d+\. |- |!\[)', lines[end]):
            end += 1
        anchor = topic['anchor']
        paragraph = ' '.join(line.strip() for line in lines[i:end]).removeprefix('🔹 ')
        yield _story(anchor, section, '', paragraph,
                     edition['sources_by_anchor'].get(anchor, ()))


def _headings(edition, lines):
    """Match the reader's H2/H3 numbering, including gaps and reordered IDs."""
    assigned = iter(edition.get('heading_ids', ()))
    number = 0
    for i, line in enumerate(lines):
        if line.startswith(('## ', '### ')):
            number += 1
            while number in edition.get('reserved_heading_ids', ()):
                number += 1
            yield i, f'section-{next(assigned, number)}'


def _briefs(lines, start, end, section, pattern, kind):
    starts = [i for i in range(start, end) if re.match(pattern, lines[i])]
    for i, stop in zip(starts, starts[1:] + [end]):
        first = lines[i]
        if kind == 'item':
            heading = re.sub(r'^\d+\. ', '', first)
            body = '\n'.join(lines[i + 1:stop])
        elif first.startswith('**'):
            heading, _, tail = first[2:].partition('**')
            heading = heading.removesuffix('.')
            body = '\n'.join([tail, *lines[i + 1:stop]])
        else:
            heading = ''
            body = '\n'.join(lines[i:stop])
        yield _story(f'{kind}-{i + 1}', section, heading, body)


def _standard(edition):
    lines = edition['body'].splitlines()
    headings = list(_headings(edition, lines))
    section = ''
    for index, (i, anchor) in enumerate(headings):
        end = headings[index + 1][0] if index + 1 < len(headings) else len(lines)
        if lines[i].startswith('### '):
            if section not in PRACTICE:
                yield _story(anchor, section, lines[i][4:], '\n'.join(lines[i + 1:end]))
            continue
        section = lines[i][3:]
        if end < len(lines) and lines[end].startswith('### '):
            continue
        # Early editions used H2 for long features and lists or paragraphs for briefs.
        if section in ('Короткие находки', 'Все находки, вошедшие в обзор'):
            yield from _briefs(lines, i + 1, end, section, r'^\d+\. ', 'item')
        elif section == 'Остальное':
            yield from _briefs(lines, i + 1, end, section, r'^\S.*\]\(https?://', 'para')
        elif edition['slug'] == '2026-09-10-daily' or section in ('Что берём к себе', 'Находки'):
            yield from _briefs(lines, i + 1, end, section, r'^\*\*', 'para')
        elif (re.match(r'^\d+\. ', section) or section in ('Opus 5.5', 'Граф задачи вместо чата')
              or (edition['slug'] == '2026-10-03-weekly' and index < 6)):
            yield _story(anchor, '', re.sub(r'^\d+\. ', '', section), '\n'.join(lines[i + 1:end]))


def stories(edition):
    if edition.get('format') == 'compact':
        return list(_compact(edition))
    result = list(_standard(edition))
    if edition['slug'] == '2026-09-27-weekly':
        # This issue has only a shared bibliography. Match the two features and
        # twelve briefs to their cited works. Unassigned works remain on the edition.
        references = LINK.findall(edition['body'])
        groups = [range(1, 6), range(6, 22), [22], [23], [24, 25], [26, 27], [28],
                  [29], [33], [34, 35], [36], [32], [37], [38]]
        for story, numbers in zip(result, groups, strict=True):
            story.references = [references[n - 1] for n in numbers]
    return result


def _excerpt(text, limit=500):
    if len(text) <= limit:
        return text
    ends = [m.end() for m in re.finditer(r'[.!?](?=\s)', text[:limit + 1])]
    if ends and ends[-1] >= 100:
        return text[:ends[-1]]
    return text[:limit].rsplit(' ', 1)[0].rstrip(',;:') + '…'


def _link(node, label, target):
    if target != node['id'] and not any(existing == target for _, existing in node['links']):
        node['links'].append([label, target])


def _source(url, label, parent):
    domain = urlsplit(url).hostname
    label = _plain(label)
    if len(label) >= 25 and label[0].isupper():
        title = label
    elif parent['kind'] == 'finding':
        title = parent['title']
    else:
        title = label or parent['title']
    summary = f'Материал на {domain}.'
    if title != parent['title']:
        summary += f' Упоминается в «{parent["title"]}».'
    return dict(id='ref-' + sha256(url.encode()).hexdigest()[:20], kind='source',
                url=url, title=title, summary=summary, aliases=[domain], links=[])


def _distinguish_sources(created):
    # A weekly story can cite several articles from the same publisher.
    # Prefer their own labels, then distinguish remaining ties within a site.
    titles = Counter(source['title'] for source, _, _ in created)
    for source, label, parent in created:
        title = source['title']
        if titles[title] > 1:
            site = source['aliases'][0]
            if title != parent['title']:
                source['title'] = parent['title'] + ' · ' + title
            elif label and label != title and len(label) < 70:
                source['title'] = title + ' · ' + label
            else:
                source['title'] = title + ' · ' + site
    repeated = Counter(s['title'] for s, _, _ in created)
    seen = Counter()
    for source, _, _ in created:
        title = source['title']
        if repeated[title] > 1:
            seen[title] += 1
            source['title'] += f' · {seen[title]} из {repeated[title]}'


def archive_nodes(root, editions, nodes):
    """Reuse curated entries by reader anchor, and each exact source URL site-wide."""
    from .handbook import chapters

    sources = {n['url']: n for n in nodes.values() if n['kind'] == 'source' and n.get('url')}
    pages = {n['url']: n for n in nodes.values() if n['kind'] in ('chapter', 'finding') and n.get('url')}
    pending = []
    generated = []
    new_sources = []
    for edition in editions:
        slug = edition['slug']
        meta = dict(date=edition['date'], edition=slug, edition_type=edition['type'])
        items = stories(edition)
        title = edition['title']
        if slug[0].isalpha():
            title += ' · ' + slug.partition('-')[0]
        summary = edition['subtitle']
        if items:
            count = len(items)
            noun = ('сюжетов' if 11 <= count % 100 <= 14 else
                    'сюжет' if count % 10 == 1 else 'сюжета' if count % 10 in (2, 3, 4) else 'сюжетов')
            summary = f'В выпуске {count} {noun}. {summary}'
        page = dict(id='edition-' + slug, kind='edition', title=title,
                    url=slug + '.html', summary=summary, links=[], **meta)
        pages[page['url']] = page
        generated.append(page)
        cited = set()
        for position, item in enumerate(items, 1):
            url = page['url'] + '#' + item.anchor
            if url not in pages:
                article_urls = list(dict.fromkeys(href for _, href in item.references))
                pages[url] = dict(id=f'digest-{slug}-{item.anchor}', kind='finding',
                                  title=item.title, url=url,
                                  summary=_excerpt(item.text) or f'Из выпуска «{page["title"]}».',
                                  links=classify(item.title, item.text, item.section, article_urls))
                generated.append(pages[url])
            finding = pages[url]
            finding.update(section=item.section, position=position, **meta)
            _link(finding, 'Входит в выпуск', page['id'])
            pending.append((finding, item.references))
            cited.update(url for _, url in item.references)
        # Preserve bibliography-only links, without creating duplicate stories.
        pending.append((page, [(label, url) for label, url in LINK.findall(edition['body'])
                               if url not in cited]))
    for chapter in chapters(root):
        pending.append((nodes['chapter-' + chapter.slug], LINK.findall(chapter.body)))

    # Internal citations can point forward. Keep them as direct graph edges.
    base = 'https://oleshiy.github.io/ai-practice-digest/'
    for node, references in pending:
        for label, url in references:
            if url.startswith(base) and url[len(base):] in pages:
                _link(node, 'Ссылается на', pages[url[len(base):]]['id'])
                continue
            if url not in sources:
                sources[url] = _source(url, label, node)
                generated.append(sources[url])
                new_sources.append((sources[url], _plain(label), node))
            _link(node, 'Источник', sources[url]['id'])
    _distinguish_sources(new_sources)
    return generated
