"""Static month archives and the dated fallback for the rolling week."""
from collections import defaultdict
from datetime import date, timedelta
from html import escape
from itertools import groupby

MONTHS = ('Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
          'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь')
GENITIVE = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
            'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря')


def month_name(key):
    year, month = key.split('-')
    return f'{MONTHS[int(month)-1]} {year}'


def range_label(first, last):
    start = str(first.day)
    if (first.year, first.month) != (last.year, last.month):
        start += ' ' + GENITIVE[first.month-1]
    if first.year != last.year:
        start += ' ' + str(first.year)
    return f'{start} – {last.day} {GENITIVE[last.month-1]} {last.year} · МСК'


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


def day_groups(editions, visible_until=None):
    sections = []
    for iso, entries in groupby(editions, key=lambda item: item['date']):
        day = date.fromisoformat(iso)
        hidden = ' hidden' if visible_until and day > visible_until else ''
        rows = []
        for entry in entries:
            rows.append(f'<li><a href="{escape(entry["slug"], quote=True)}.html">{escape(entry["title"])}</a>'
                        f'<span class="release-type">{escape(entry["label"])}</span></li>')
        sections.append(f'<section class="release-day" data-day="{iso}"{hidden}>'
                        f'<h2><time datetime="{iso}">{day.day} {GENITIVE[day.month-1]}</time></h2>'
                        f'<ul>{"".join(rows)}</ul></section>')
    return ''.join(sections)


def calendar_pages(editions, today):
    """Use the release order already established by the source loader."""
    months = defaultdict(list)
    for entry in editions:
        months[entry['date'][:7]].append(entry)
    counts = {key: len(entries) for key, entries in months.items()}
    first = today - timedelta(days=6)
    # Already dated future editions can enter the window while this build is live.
    candidates = [entry for entry in editions if entry['date'] >= first.isoformat()]
    has_current = any(entry['date'] <= today.isoformat() for entry in candidates)
    empty_attr = ' hidden' if has_current else ''
    home = (f'<main id="main" class="home calendar" data-week>'
            f'<h1 data-week-heading>Выпуски за семь дней</h1>'
            f'<p class="date-range" data-week-range>{range_label(first, today)}</p>'
            f'{quick_months(counts)}{day_groups(candidates, today)}'
            f'<p class="empty-week" data-week-empty{empty_attr}>За эти семь дней выпусков нет. '
            f'<a href="archive.html">Выбрать месяц</a></p></main>')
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
        yield f'archive-{key}.html', title, (
            f'<main id="main" class="home calendar"><h1>{title}</h1>{quick_months(counts, key)}'
            f'{day_groups(months[key])}{navigation}</main>')
