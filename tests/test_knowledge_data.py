"""Offline checks for the public knowledge graph and published HarnessTax routes."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from generator.knowledge import harness_hashes, load_nodes


class KnowledgeData(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.template = self.root / 'generator/harnesstax.html'
        self.template.parent.mkdir()
        self.html = (ROOT / 'generator/harnesstax.html').read_text()
        self.template.write_text(self.html)
        self.folder = self.root / 'knowledge'
        self.folder.mkdir()
        required = ('chapter-harnesstax', 'benchmarks', 'agent-runtime', 'harness', 'costs',
                    'anthropic', 'openai')
        self.write('topics', [self.node(key) for key in required])

    def node(self, key, **extras):
        return dict(id=key, kind='topic', title='Название', summary='Описание.', **extras)

    def write(self, name, data):
        (self.folder / f'{name}.json').write_text(json.dumps(data))

    def test_merge_cycles_and_defaults(self):
        self.write('a', [self.node('first', links=[[' Описывает ', 'second']])])
        self.write('b', [self.node('second', links=[['Входит в', 'first']],
                                   aliases=[' Пример ', 'Пример'])])
        nodes = load_nodes(self.root)
        self.assertEqual(nodes['first']['aliases'], [])
        self.assertEqual(nodes['first']['links'], [['Описывает', 'second']])
        self.assertEqual(nodes['second']['aliases'], ['Пример'])
        self.assertEqual(nodes['costs']['links'], [])
        self.assertEqual(nodes, load_nodes(self.root))

    def test_invalid_catalogs(self):
        node = self.node('example')
        for bad in [None, {}, {'id': 'other'}, 123, self.node('graph'), self.node('Bad/id'),
                    self.node('harnesstax'), self.node('costs'), {**node, 'kind': 'made-up'},
                    {**node, 'summary': ''}, {**node, 'title': ' '}, {**node, 'private': True},
                    {**node, 'aliases': 'text'}, {**node, 'aliases': ['  ']},
                    {**node, 'links': [['', 'swe']]}, {**node, 'links': [['Проверяет']]},
                    {**node, 'links': [['Ссылается', 'unknown']]},
                    {**node, 'links': [['Ссылается', 'example']]},
                    {**node, 'links': [['Ссылается', 'swe']] * 2}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.write('data', [bad])
                load_nodes(self.root)
        with self.assertRaises(ValueError):
            self.write('data', node)
            load_nodes(self.root)
        with self.assertRaises(ValueError):
            (self.folder / 'data.json').write_text('[{"id":"a","id":"b"}]')
            load_nodes(self.root)

    def test_url_boundaries(self):
        for url in ['https://arxiv.org/html/2612.05657v1#A1.T5',
                    'handbook/harnesstax/#swe/fable/pi', '2026-12-03-daily.html#section-1']:
            self.write('url', [self.node('example', url=url)])
            self.assertEqual(load_nodes(self.root)['example']['url'], url)
        for url in ['', None, 'javascript:alert(1)', '//other.example', 'https://',
                    'https://user@other.example', 'https://url with spaces', '/handbook/',
                    'http://example.org/', '../content/', 'a/../b/', 'file:///tmp/test',
                    'a/%2e%2e/', 'a\\b/', 'a/\n']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.write('url', [self.node('example', url=url)])
                load_nodes(self.root)

    def test_reject_symlinks(self):
        path = self.root / 'other.json'
        path.write_text('[]')
        (self.folder / 'linked.json').symlink_to(path)
        with self.assertRaises(ValueError):
            load_nodes(self.root)

    def test_harness_topic_connects_the_study_and_shells(self):
        nodes = load_nodes(self.root)
        related = {key for key, node in nodes.items()
                   if ['Относится к теме', 'harness'] in node['links']}
        self.assertEqual(related, {'harnesstax', 'claude-code', 'codex', 'pi'})

    def test_featured_story_has_one_primary_topic(self):
        featured = 'Ключевой материал по теме'
        story = dict(id='story', kind='finding', title='Сюжет', summary='Описание.',
                     url='2026-12-03-daily.html#section-1')
        self.write('story', [dict(story, links=[[featured, 'harness'], ['См. также', 'costs']])])
        self.assertIn('story', load_nodes(self.root))
        for targets in [('harness', 'costs'), ('harnesstax',)]:
            self.write('story', [dict(story, links=[[featured, key] for key in targets])])
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                load_nodes(self.root)

    def test_every_published_measurement(self):
        nodes = load_nodes(self.root)
        results = {k: v for k, v in nodes.items() if v['kind'] == 'result'}
        self.assertEqual(len(results), 90)
        db = json.loads(re.search('^const db=(.+);$', self.html, re.M)[1])
        hashes = set()
        for pair, row in db.items():
            b, m = pair.split('/')
            hashes.add(f'{pair}/all')
            for i, shell in enumerate(('claude-code', 'codex', 'pi')):
                hashes.add(f'{pair}/{shell}')
                result = results[f'ht-{b}-{m}-{shell}']
                self.assertEqual(result['url'], f'handbook/harnesstax/#{pair}/{shell}')
                self.assertEqual((result['bench'], result['model'], result['shell']), (b, m, shell))
                self.assertEqual({key for _, key in result['links']},
                                 {b, m, shell, 'run-cost', 'run-success', 'source-harnesstax', 'harnesstax'})
                for code, field, table in [('c', 'cost', 7), ('s', 'success', 6)]:
                    self.assertEqual([result[field], *result[field + '_ci']], list(map(float, row[code][i])))
                    self.assertEqual(result[field + '_url'],
                                     f"https://arxiv.org/html/2612.05657v1#A2.T{table}.2.{row['row']}")
        self.assertEqual(harness_hashes(self.root), hashes)
        self.assertEqual(len(hashes), 120)
        for shell in ('claude-code', 'codex', 'pi'):
            self.assertEqual(results[f'ht-tb4-haiku-{shell}']['success'], 0)
            for m in ('sonnet', 'haiku'):
                self.assertNotIn(f'ht-science-{m}-{shell}', results)
                self.assertNotIn(f'science/{m}/{shell}', hashes)

    def test_versions_and_warnings(self):
        nodes = load_nodes(self.root)
        for key, version in [('swe-fable-claude-code', '2.1.224'), ('tb4-opus55-claude-code', '2.1.280'),
                             ('science-luna-claude-code', '2.1.280'), ('tb2-opus55-pi', '0.85.1'),
                             ('tb2-fable-pi', '0.73.1'), ('tb2-fable-codex', '0.146.0')]:
            self.assertEqual(nodes[f'ht-{key}']['version'], version)
        self.assertEqual({key for key, node in nodes.items() if 'warning' in node},
                         {'ht-tb2-sol-codex', 'ht-tb2-luna-codex', 'ht-tb4-sol-pi',
                          'ht-science-sol-claude-code', 'ht-science-luna-claude-code'})
        self.assertIn('21,4 % вместо 30,0 %', nodes['ht-science-sol-claude-code']['warning'])

    def test_native_api_price_pairs_on_shared_tasks(self):
        nodes = load_nodes(self.root)
        self.assertIn('Claude Code и Pi составило 2,00×', nodes['fable']['summary'])
        self.assertIn('Pi и Claude Code составило 1,02×', nodes['sonnet']['summary'])
        self.assertIn('95%-й интервал 0,85–1,16', nodes['sonnet']['summary'])
        self.assertIn('не подтвердили эквивалентность', nodes['haiku']['summary'])
        self.assertIn('нет пары оболочек', nodes['kimi']['summary'])
        self.assertTrue(nodes['sol']['url'].endswith('#swe/sol/all'))

    def test_incomplete_or_corrupt_table(self):
        for before, after in [('swe/fable":', 'science/sonnet":'), ('"97.8"', '"999"'),
                              ('"93.3"', '"99"'), ('"1.33"', 'null'), ('"row":3,', '"row":4,')]:
            changed = self.html.replace(before, after, 1)
            self.assertNotEqual(changed, self.html)
            self.template.write_text(changed)
            with self.subTest(after=after), self.assertRaises(ValueError):
                load_nodes(self.root)


if __name__ == '__main__':
    unittest.main()
