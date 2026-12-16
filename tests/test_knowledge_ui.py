"""Reader-facing catalog, navigation and result details without browser dependencies."""
from html import escape
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.kb_ui import INDEX, SECTIONS, knowledge_pages
from generator.knowledge import KINDS, load_nodes


def render(nodes):
    return {path: body for path, _, _, body in knowledge_pages(nodes)}


class KnowledgeUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes = load_nodes(Path(__file__).resolve().parents[1])
        cls.pages = render(cls.nodes)

    def test_static_index_and_all_detail_pages(self):
        index = self.pages[INDEX]
        self.assertEqual(set(KINDS), set(SECTIONS))
        self.assertIn('href="graph/"', index)
        self.assertIn('href="../handbook/"', index)
        for kind in ('benchmark', 'study', 'result'):
            self.assertIn(f'href="?kind={kind}"', index)
        for key, node in self.nodes.items():
            with self.subTest(key=key):
                self.assertIn(f'href="{key}/"', index)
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
                self.assertIn(escape(node['warning']), self.pages[INDEX])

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
        self.assertIn('data-tags="b"', pages[INDEX])
        self.assertIn('data-tags="a"', pages[INDEX])
        self.assertIn('data-aliases="&quot;&gt;&lt;script&gt;"', pages[INDEX])
        self.assertIn('X &lt; Y', pages[INDEX])
        self.assertIn('A &amp; B', pages[INDEX + 'b/'])
        self.assertIn('Включает', pages[INDEX + 'b/'])


if __name__ == '__main__':
    unittest.main()
