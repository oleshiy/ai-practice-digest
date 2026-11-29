"""The homepage samples each series independently. Month archives stay complete."""
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.calendar import calendar_pages


class Sections(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.section = None
        self.entries = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'section' and 'id' in a:
            self.section = a['id']
            self.entries[self.section] = []
        if tag == 'a' and self.section:
            self.entries[self.section].append(a['href'])

    def handle_endtag(self, tag):
        if tag == 'section':
            self.section = None


def edition(day, kind, suffix=None, label=None):
    return {'date': day, 'slug': f'{day}-{suffix or kind}', 'type': kind,
            'label': label or kind, 'title': f'{kind} <ИИ>'}


def render(entries):
    return {name: body for name, _, body in calendar_pages(entries)}


full = edition('2027-01-02', 'weekly')
short = edition('2027-01-02', 'working', 'weekly-short', 'Короткий выпуск')
old_weekly = edition('2026-12-12', 'weekly')
fortnight = edition('2027-04-19', 'weekly', 'fortnight', 'Две недели')
picks = edition('2027-04-17', 'working', 'tools', 'Инструменты недели')
dates = ('2027-04-16', '2027-04-10', '2027-04-04', '2027-04-01',
         '2027-02-15', '2027-01-02', '2026-12-31', '2026-12-10')
daily = [edition(day, 'daily') for day in dates]
# As in the publisher: most recent first; then full weekly, daily and working.
entries = [fortnight, picks, *daily[:5], full, daily[5], short, daily[6], old_weekly, daily[7]]
pages = render(entries)
home = Sections(pages['index.html']).entries
assert home['daily'] == [row['slug']+'.html' for row in daily[:7]]
assert home['weekly'] == [full['slug']+'.html']
assert set(home) == {'daily', 'weekly'}
assert '<script' not in pages['index.html']

january = Sections(pages['archive-2027-01.html']).entries
assert january['weekly'] == [full['slug']+'.html', short['slug']+'.html']
assert january['daily'] == [daily[5]['slug']+'.html']
april = Sections(pages['archive-2027-04.html']).entries
assert april['selections'] == [fortnight['slug']+'.html', picks['slug']+'.html']
assert 'weekly &lt;ИИ&gt;' in pages['archive-2027-01.html']
assert 'rel="prev" href="archive-2027-02.html"' in pages['archive-2027-04.html']
assert 'rel="next" href="archive-2027-04.html"' in pages['archive-2027-02.html']
assert all(name in pages['archive.html'] for name in pages if name.startswith('archive-'))

# A newer short weekly qualifies; an old full issue cannot replace it.
home = Sections(render([short, old_weekly])['index.html']).entries
assert home == {'weekly': [short['slug']+'.html']}
labeled_short = edition('2027-01-03', 'working', 'brief', 'Короткий недельный выпуск')
assert Sections(render([labeled_short, full])['index.html']).entries == {'weekly': [labeled_short['slug']+'.html']}
assert Sections(render(daily[:2])['index.html']).entries == {'daily': [row['slug']+'.html' for row in daily[:2]]}
assert 'archive.html' in render([picks])['index.html']


def daily_dates(body):
    dates = {}
    for row in ElementTree.fromstring(body).findall(".//section[@id='daily']/ul/li"):
        link = row.find('.//a')
        dates[link.attrib['href']] = ''.join(link.itertext())
        assert ''.join(row.itertext()) == dates[link.attrib['href']]
    return dates


a = edition('2026-11-09', 'daily')
a['redirect_from'] = 'astra-2026-11-09-daily'
k = dict(a, slug='kimi-2026-11-09-daily')
k.pop('redirect_from')
newer = edition('2026-11-26', 'daily')
copies = render([newer, k, a])
for page in ('index.html', 'archive-2026-11.html'):
    assert daily_dates(copies[page]) == {
        newer['slug'] + '.html': '26 ноября',
        k['slug'] + '.html': '9 ноября (Kimi)',
        a['slug'] + '.html': '9 ноября (Astra)',
    }
assert '31 декабря 2026' in daily_dates(pages['index.html']).values()

unlabeled = [edition('2026-05-01', 'daily', suffix) for suffix in ('first', 'second')]
assert list(daily_dates(render(unlabeled)['index.html']).values()) == ['1 мая (1)', '1 мая (2)']
print('PASS: independent latest seven daily and one weekly, complete month archives, unique linked dates')
