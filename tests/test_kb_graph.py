"""The graph and its fragment index must describe the same public objects."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.build import EDITIONS, ROOT
from generator.kb_graph import graph_page
from generator.knowledge import KINDS, load_nodes


class GraphHTML(HTMLParser):
    def __init__(self, nodes):
        super().__init__()
        self.ids = []
        self.hrefs = []
        self.data = None
        self.scripts = 0
        self.controls = set()
        self.canvas = None
        self.in_data = False
        path, _, _, body = graph_page(nodes)
        self.path = path
        self.feed(body)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            self.ids.append(values['id'])
        if 'aria-controls' in values:
            self.controls.update(values['aria-controls'].split())
        if tag == 'canvas':
            self.canvas = values
        if tag == 'a':
            self.hrefs.append(values['href'])
        if tag == 'script':
            self.scripts += 1
            self.in_data = values.get('id') == 'kg-data' and values.get('type') == 'application/json'

    def handle_data(self, data):
        if self.in_data:
            self.data = json.loads(data)

    def handle_endtag(self, tag):
        if tag == 'script':
            self.in_data = False


class GraphPage(unittest.TestCase):
    def test_fragment_targets_and_directed_links(self):
        nodes = load_nodes(ROOT, EDITIONS)
        page = GraphHTML(nodes)
        self.assertEqual(page.path, 'knowledge-base/graph/')
        ids, hrefs = set(page.ids), set(page.hrefs)
        self.assertEqual(len(page.ids), len(ids))
        self.assertTrue({'kg-near', 'kg-scope', 'kg-query', 'kg-kind'} <= ids)
        self.assertIn('../../archive.html', hrefs)
        self.assertEqual(page.data['kinds'], KINDS)
        self.assertEqual(page.data['nodes'].keys(), nodes.keys())
        editions = {key for key, node in page.data['nodes'].items() if node['kind'] == 'edition'}
        self.assertEqual(editions, {'edition-' + item['slug'] for item in EDITIONS})
        for key, node in nodes.items():
            self.assertIn(key, ids)
            self.assertIn(f'../{key}/', hrefs)
            obj = page.data['nodes'][key]
            self.assertEqual(obj['links'], node['links'])
            self.assertEqual(obj.get('url'), node.get('url'))
            for field in ('date', 'section', 'position', 'aliases'):
                self.assertEqual(obj.get(field), node.get(field), key)
            if obj['kind'] == 'finding':
                parents = [target for _, target in obj['links'] if target in editions
                           and obj['url'].startswith(page.data['nodes'][target]['url'] + '#')]
                self.assertEqual(parents, ['edition-' + node['edition']], key)
                self.assertGreater(obj['position'], 0)
            self.assertFalse(obj.keys() & {'edition_type', 'edition', 'body', 'raw'})

    def test_interactive_map_and_fragment_fallback(self):
        page = GraphHTML({'example': {'title': 'Пример', 'kind': 'case', 'links': []}})
        self.assertEqual(page.canvas['id'], 'kg-canvas')
        self.assertEqual(page.canvas['tabindex'], '0')
        self.assertIn(page.canvas['aria-describedby'], page.ids)
        self.assertFalse(page.controls.difference(page.ids))
        self.assertTrue({'kg-global', 'kg-local', 'kg-depth', 'kg-fit', 'kg-expand',
                         'kg-filter-panel', 'kg-topic', 'kg-period', 'kg-from', 'kg-to',
                         'kg-isolated', 'kg-kinds', 'kg-label', 'kg-detail', 'kg-path'} <= set(page.ids))
        self.assertIn('example', page.ids)
        self.assertIn('../example/', page.hrefs)

    def test_escaped_labels_and_cyclic_graph(self):
        title = 'Проверка </script><script>alert(1)</script> & "текст"'
        nodes = {
            'case': {'title': title, 'kind': 'case', 'summary': title,
                     'links': [['Источник', 'paper']], 'extra': 'not part of graph'},
            'paper': {'title': title, 'kind': 'source', 'summary': title,
                      'links': [[title, 'case']], 'url': 'https://example.com/a?b=1&c=2'},
        }
        page = GraphHTML(nodes)
        self.assertEqual(page.scripts, 1)
        self.assertEqual(page.data['nodes']['paper'], nodes['paper'])
        self.assertEqual(page.data['nodes']['case']['title'], title)
        self.assertNotIn('extra', page.data['nodes']['case'])
