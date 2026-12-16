"""Reader-facing catalog, navigation and result details without browser dependencies."""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urljoin

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.kb_ui import INDEX, PAGE_SIZE, SECTIONS, catalog_json, catalog_paths, knowledge_pages
from generator.knowledge import KINDS, load_nodes


def render(nodes):
    return {path: body for path, _, _, body in knowledge_pages(nodes)}


class KnowledgeUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes = load_nodes(Path(__file__).resolve().parents[1])
        cls.pages = render(cls.nodes)
        cls.catalogs = {path: cls.pages[path] for path in catalog_paths(cls.nodes)}
        cls.rows = {row['id']: row for row in json.loads(catalog_json(cls.nodes))['rows']}

    def test_static_index_and_all_detail_pages(self):
        index = self.pages[INDEX]
        self.assertEqual(set(KINDS), set(SECTIONS))
        self.assertIn('href="graph/"', index)
        self.assertIn('href="../handbook/"', index)
        for kind in ('benchmark', 'study', 'result'):
            self.assertIn(f'href="?kind={kind}"', index)
        self.assertGreater(len(self.catalogs), 1)
        listed = []
        for path, html in self.catalogs.items():
            items = re.findall(r'<li><span>.*?</span><div[^>]*><(?:div><strong|h2)><a href="([^"]+)"', html)
            self.assertLessEqual(len(items), PAGE_SIZE)
            listed.extend(urljoin(path, href) for href in items)
        self.assertCountEqual(listed, [INDEX + key + '/' for key in self.nodes])
        self.assertEqual(self.nodes.keys(), self.rows.keys())
        for key, node in self.nodes.items():
            with self.subTest(key=key):
                self.assertEqual(self.rows[key]['tags'], [target for _, target in node['links']])
                if node['kind'] not in ('finding', 'source'):
                    self.assertIn(f'value="{key}"', index)
                body = self.pages[INDEX + key + '/']
                self.assertIn(f'<h1>{escape(node["title"])}</h1>', body)
                self.assertIn(escape(node['summary']), body)
                self.assertIn(f'href="../graph/#{key}"', body)
                self.assertIn(f'href="../?kind={node["kind"]}"', body)
                for verb, target in node['links']:
                    self.assertIn(f'href="../{target}/"', body)
                    self.assertIn(escape(verb), body)
                    self.assertIn(f'href="../{key}/"', self.pages[INDEX + target + '/'])

    def test_agent_topics_link_to_their_handbook_section_and_reading(self):
        index = self.pages[INDEX]
        for key, example in [('skills', 'digest-superpowers-codex'),
                             ('mcp', 'digest-2026-10-01-daily-section-2'),
                             ('harness', 'chapter-harnesstax')]:
            title = self.nodes[key]['title']
            self.assertIn(f'href="{key}/">{title}</a>', index)
            body = self.pages[INDEX + key + '/']
            self.assertIn(f'href="../../handbook/#{key}"', body)
            self.assertIn(f'href="../?tag={key}"', body)
            self.assertIn(f'href="../graph/#{key}"', body)
            self.assertEqual(body.count(f'href="../{example}/"'), 1)
            featured = body.split('<section', 1)[1].split('</section>', 1)[0]
            self.assertIn(escape(self.nodes[example]['summary']), featured)
            self.assertIn(f'href="../{example}/"', featured)
            self.assertIn(f'href="../../{self.nodes[example]["url"]}"', featured)

    def test_measurements_and_filters(self):
        self.assertIn('../?kind=result&amp;model=fable', self.pages[INDEX + 'fable/'])
        self.assertIn('../?kind=result&amp;bench=swe', self.pages[INDEX + 'swe/'])
        self.assertIn('../?kind=result&amp;tag=harnesstax', self.pages[INDEX + 'harnesstax/'])
        row = self.pages[INDEX + 'ht-swe-fable-claude-code/']
        self.assertIn('../../handbook/harnesstax/#swe/fable/claude-code', row)
        self.assertIn('<strong>1,33 $</strong>', row)
        self.assertIn('<strong>97,8 %</strong>', row)
        self.assertIn('93,3–100,0 %', row)
        for field in ('cost_url', 'success_url'):
            self.assertIn(self.nodes['ht-swe-fable-claude-code'][field], row)
        self.assertIn('0,666 $', self.pages[INDEX + 'swe/'])
        for node in self.nodes.values():
            if node.get('warning'):
                self.assertIn(escape(node['warning']), self.rows[node['id']]['measurement'])
                self.assertTrue(any(escape(node['warning']) in body for body in self.catalogs.values()))

    def test_tasks_keep_author_order(self):
        for key, node in self.nodes.items():
            if node['kind'] == 'task' and node['links']:
                body = self.pages[INDEX + key + '/']
                steps = re.search('<ol>(.*?)</ol>', body)[1]
                self.assertEqual(re.findall(r'href="\.\./([^/]+)/"', steps), [k for _, k in node['links']])

    def test_escaped_alias_and_two_way_filter(self):
        nodes = {
            'a': dict(id='a', kind='area', title='A & B', summary='X < Y',
                      links=[['Включает', 'b']], aliases=['"><script>']),
            'b': dict(id='b', kind='topic', title='Б', summary='Текст'),
        }
        pages = render(nodes)
        raw = catalog_json(nodes)
        self.assertIn('catalog.json?v=' + sha256(raw.encode()).hexdigest()[:16], pages[INDEX])
        a, b = json.loads(raw)['rows']
        self.assertEqual(a['tags'], ['b'])
        self.assertEqual(b['tags'], [])
        self.assertEqual(a['aliases'], ['"><script>'])
        self.assertNotIn('<script>', pages[INDEX])
        self.assertIn('X &lt; Y', pages[INDEX])
        self.assertIn('A &amp; B', pages[INDEX + 'b/'])
        self.assertIn('Включает', pages[INDEX + 'b/'])

    def test_edition_contents_exclude_other_editions_citing_it(self):
        edition = dict(id='edition-daily', edition='daily', date='2026-12-15', kind='edition',
                       title='Выпуск', summary='Описание', url='daily.html')
        story = dict(kind='finding', date='2026-12-15', section='Тест <А>', summary='Описание',
                     edition='daily', links=[['Входит в выпуск', 'edition-daily']])
        url = 'http://example.org/a?x=1&y=2'
        records = [
            edition,
            dict(story, id='second', position=2, title='Б', url='daily.html#b'),
            dict(story, id='first', position=1, title='А', url='daily.html#a'),
            dict(story, id='other', position=1, title='В', edition='other',
                 links=[['Ссылается на', 'edition-daily']]),
            dict(id='ref', kind='source', url=url, title='Источник', summary='Издание')
        ]
        nodes = {item['id']: item for item in records}
        pages = render(nodes)
        self.assertIn('15 декабря 2026', pages[INDEX])
        self.assertIn('<option value="edition-daily">Выпуск</option>', pages[INDEX])
        page = pages[INDEX + 'edition-daily/']
        self.assertIn('Сюжеты выпуска · 2', page)
        self.assertIn('Тест &lt;А&gt;', page)
        self.assertIn('href="../?edition=edition-daily"', page)
        self.assertLess(page.index('../first/'), page.index('../second/'))
        self.assertLess(page.index('Где упоминается'), page.index('../other/'))
        self.assertIn('href="../../daily.html#b"', page)
        self.assertIn('href="../edition-daily/"', pages[INDEX + 'first/'])
        self.assertIn('href="' + escape(url) + '"', pages[INDEX + 'ref/'])
        rows = json.loads(catalog_json(nodes))['rows']
        self.assertEqual([r['id'] for r in rows if r.get('edition') == 'edition-daily'],
                         ['first', 'second'])
        self.assertEqual(next(r['url'] for r in rows if r['id'] == 'ref'), url)


if __name__ == '__main__':
    unittest.main()
