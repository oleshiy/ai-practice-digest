"""Static latest editions and month archives, grouped by reading format."""
from collections import defaultdict
from datetime import date
from html import escape
from itertools import groupby

MONTHS = ('Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
          'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь')
GENITIVE = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
            'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря')


def month_name(key):
    year, month = key.split('-')
    return f'{MONTHS[int(month)-1]} {year}'


def month_link(key, counts, current=None):
    active = ' aria-current="page"' if key == current else ''
    return (f'<a href="archive-{key}.html"{active}>{month_name(key)}'
            f' <span class="month-count">({counts[key]})</span></a>')


def quick_months(counts, current=None):
    keys = list(counts)
    visible = keys[:3]
    if current and current not in visible:
        visible[-1] = current
    links = [month_link(key, counts, current) for key in visible]
    if len(keys) > len(visible):
        links.append('<a href="archive.html">Все месяцы</a>')
    return '<nav class="month-links" aria-label="Выпуски по месяцам">' + ''.join(links) + '</nav>'


GROUP_TITLES = {
    'weekly': 'Недельные выпуски',
    'daily': 'Ежедневные выпуски',
    'selections': 'Подборки и обзоры',
}


def reading_group(entry):
    if entry['type'] == 'daily':
        return 'daily'
    if entry['type'] == 'weekly':
        if entry['slug'].endswith('-fortnight') or entry['label'] == 'Две недели':
            return 'selections'
        return 'weekly'
    if entry['type'] == 'working' and (entry['slug'].endswith('-weekly-short')
                                       or entry['label'] == 'Короткий недельный выпуск'):
        return 'weekly'
    return 'selections'


def daily_variants(entries):
    labels = {}
    for day, same_day in groupby(entries, key=lambda entry: entry['date']):
        copies = list(same_day)
        if len(copies) < 2:
            continue
        prefixes = []
        for entry in copies:
            names = (entry['slug'], entry.get('redirect_from', ''))
            prefix = next((name.split('-', 1)[0].capitalize() for name in names
                           if f'-{day}-' in name), '')
            prefixes.append(prefix)
        for number, (entry, prefix) in enumerate(zip(copies, prefixes), 1):
            labels[entry['slug']] = prefix if prefix and prefixes.count(prefix) == 1 else str(number)
    return labels


def release_section(group, entries, *, latest=False):
    title = 'Недельный выпуск' if latest and group == 'weekly' else GROUP_TITLES[group]
    rows = []
    daily = group == 'daily'
    variants = daily_variants(entries) if daily else {}
    show_year = latest and (not daily or len({entry['date'][:4] for entry in entries}) > 1)
    for entry in entries:
        day = date.fromisoformat(entry['date'])
        when = f'{day.day} {GENITIVE[day.month-1]}' + (f' {day.year}' if show_year else '')
        if daily:
            variant = variants.get(entry['slug'])
            suffix = f' ({escape(variant)})' if variant else ''
            rows.append(f'<li><a href="{escape(entry["slug"], quote=True)}.html">'
                        f'<time datetime="{day.isoformat()}">{when}</time>{suffix}</a></li>')
            continue
        label = (f'<span class="release-type">{escape(entry["label"])}</span>'
                 if group == 'selections' or (group == 'weekly' and entry['type'] == 'working') else '')
        rows.append(f'<li><time datetime="{day.isoformat()}">{when}</time>'
                    f'<div><a href="{escape(entry["slug"], quote=True)}.html">{escape(entry["title"])}</a>'
                    f'{label}</div></li>')
    return (f'<section id="{group}" class="release-group" aria-labelledby="{group}-title">'
            f'<h2 id="{group}-title">{title}</h2><ul>{"".join(rows)}</ul></section>')


def calendar_pages(editions):
    """The loader puts newer dates first, then full weeks before shorts and primary weeks before variants."""
    months = defaultdict(list)
    groups = defaultdict(list)
    for entry in editions:
        months[entry['date'][:7]].append(entry)
        groups[reading_group(entry)].append(entry)
    counts = {key: len(entries) for key, entries in months.items()}
    latest = ''.join(release_section(group, groups[group][:limit], latest=True)
                     for group, limit in [('weekly', 1), ('daily', 7)] if group in groups)
    if not latest:
        latest = '<p>Ежедневных и недельных выпусков пока нет. <a href="archive.html">Открыть архив</a></p>'
    home = ('<main id="main" class="home calendar latest"><h1>Последние выпуски</h1>'
            + quick_months(counts) + latest + '</main>')
    yield 'index.html', 'Практики ИИ', home

    years = []
    for year, keys in groupby(months, key=lambda key: key[:4]):
        links = ''.join(month_link(key, counts) for key in keys)
        years.append(f'<section class="archive-year"><h2>{year}</h2><div class="month-links">{links}</div></section>')
    yield 'archive.html', 'Архив выпусков', (
        '<main id="main" class="home calendar"><h1>Архив выпусков</h1>' + ''.join(years) + '</main>')

    keys = list(months)
    for i, key in enumerate(keys):
        neighbors = []
        if i + 1 < len(keys):
            older = keys[i+1]
            neighbors.append(f'<a rel="prev" href="archive-{older}.html">← {month_name(older)}</a>')
        if i:
            newer = keys[i-1]
            neighbors.append(f'<a rel="next" href="archive-{newer}.html">{month_name(newer)} →</a>')
        navigation = ('<nav class="month-neighbors" aria-label="Соседние месяцы">'
                      + ''.join(neighbors) + '</nav>') if neighbors else ''
        title = month_name(key)
        month_groups = defaultdict(list)
        for entry in months[key]:
            month_groups[reading_group(entry)].append(entry)
        sections = ''.join(release_section(group, month_groups[group])
                           for group in GROUP_TITLES if group in month_groups)
        shortcuts = ''
        if len(month_groups) > 1:
            links = [f'<a href="#{group}">{heading}</a>'
                     for group, heading in GROUP_TITLES.items() if group in month_groups]
            shortcuts = '<nav class="format-links" aria-label="Форматы в этом месяце">' + ''.join(links) + '</nav>'
        yield f'archive-{key}.html', title, (
            f'<main id="main" class="home calendar"><h1>{title}</h1>{quick_months(counts, key)}'
            f'{shortcuts}{sections}{navigation}</main>')
