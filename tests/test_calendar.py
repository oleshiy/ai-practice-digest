"""Month archives and a dated, script-independent week from the same editions."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.calendar import calendar_pages


def edition(day, kind):
    return {'date': day, 'slug': f'{day}-{kind}', 'label': kind, 'title': f'{kind} <ИИ>'}


entries = [
    edition('2028-03-01', 'weekly'), edition('2028-03-01', 'daily'),
    edition('2028-02-29', 'daily'), edition('2028-02-25', 'daily'),
    edition('2028-02-24', 'daily'), edition('2027-12-31', 'daily'),
]
pages = {name: body for name, _, body in calendar_pages(entries, date(2028, 3, 2))}
assert set(pages) == {'index.html', 'archive.html', 'archive-2028-03.html',
                      'archive-2028-02.html', 'archive-2027-12.html'}
home = pages['index.html']
assert '25 февраля' in home and '2 марта 2028' in home
assert home.count('datetime="2028-03-01"') == 1
assert all(e['slug']+'.html' in home for e in entries[:4])
assert all(e['slug']+'.html' not in home for e in entries[4:])
assert 'За последние 7 дней' not in home  # timeless heading until the client sets today's window
feb = pages['archive-2028-02.html']
assert 'weekly &lt;ИИ&gt;' in pages['archive-2028-03.html']
assert all((e['slug']+'.html' in feb) == e['date'].startswith('2028-02') for e in entries)
assert 'rel="prev" href="archive-2027-12.html"' in feb
assert 'rel="next" href="archive-2028-03.html"' in feb
assert all(name in pages['archive.html'] for name in pages if name.startswith('archive-'))
print('PASS: month archives, skipped months, leap day, dated fallback and all editions per day')
