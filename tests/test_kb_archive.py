"""Check actual public Markdown, reader anchors and citations in the full KB."""
from collections import defaultdict
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.build import BASE, EDITIONS, ROOT, markdown
from generator.check import Page
from generator.compact import LINK
from generator.handbook import chapters
from generator.kb_archive import stories
from generator.knowledge import load_nodes


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes = load_nodes(ROOT, EDITIONS)
        cls.by_edition = defaultdict(list)
        for node in cls.nodes.values():
            if node['kind'] == 'finding' and 'edition' in node:
                cls.by_edition[node['edition']].append(node)
        for items in cls.by_edition.values():
            items.sort(key=lambda n: n['position'])

    def targets(self, node, kind):
        return {self.nodes[key]['url'] for _, key in node['links'] if self.nodes[key]['kind'] == kind}

    def test_all_editions_and_rendered_anchors(self):
        editions = [n for n in self.nodes.values() if n['kind'] == 'edition']
        self.assertEqual({e['slug'] for e in EDITIONS}, {n['edition'] for n in editions})
        for edition in EDITIONS:
            slug = edition['slug']
            items = self.by_edition[slug]
            anchors = {item['url'].split('#')[1] for item in items}
            self.assertEqual(len(items), len(anchors), slug)
            options = {k: edition[k] for k in ('reserved_heading_ids', 'heading_ids', 'finding_ids',
                       'legacy_heading_map', 'sources_by_anchor') if k in edition}
            html, _ = markdown(edition['body'], compact=edition.get('format') == 'compact',
                               block_anchors=anchors, **options)
            rendered = set(re.findall(r'<(?:p|li|h[23]) id="([^"]+)"', html))
            self.assertTrue(anchors <= rendered, (slug, anchors - rendered))
            for position, item in enumerate(items, 1):
                self.assertEqual((position, edition['date']), (item['position'], item['date']))
                self.assertIn(slug + '.html', self.targets(item, 'edition'))
            if edition['count']:
                # Early daily counts omit short links in «Остальное».
                counted = [n for n in items if not (n['section'] == 'Остальное' and '#para-' in n['url'])]
                self.assertEqual(edition['count'], len(counted), slug)

    def test_every_citation_and_shared_sources(self):
        urls = [n['url'] for n in self.nodes.values() if n['kind'] == 'source']
        self.assertEqual(len(urls), len(set(urls)))
        for edition in EDITIONS:
            slug = edition['slug']
            page = self.nodes['edition-' + slug]
            citations = set()
            for node in [page, *self.by_edition[slug]]:
                citations.update(self.targets(node, 'source'))
                for kind in ('edition', 'finding'):
                    citations.update(BASE + u for u in self.targets(node, kind))
            expected = {url for _, url in LINK.findall(edition['body'])}
            self.assertTrue(expected <= citations, (slug, expected - citations))
            for anchor, links in edition['sources_by_anchor'].items():
                finding = next(n for n in self.by_edition[slug] if n['url'].endswith('#' + anchor))
                self.assertTrue({url for _, url in LINK.findall(' '.join(links))}
                                <= self.targets(finding, 'source'))
        for chapter in chapters(ROOT):
            expected = {url for _, url in LINK.findall(chapter.body) if not url.startswith(BASE)}
            self.assertTrue(expected <= self.targets(self.nodes['chapter-' + chapter.slug], 'source'))

    def test_december_15_all_headlines_and_primary_links(self):
        slug = '2026-12-15-daily'
        edition = next(item for item in EDITIONS if item['slug'] == slug)
        rendered, _ = markdown(edition['body'], heading_ids=edition.get('heading_ids', ()),
                               reserved_heading_ids=edition.get('reserved_heading_ids', ()))
        headlines = re.findall(r'<h3 id="([^"]+)">(.+?)</h3>', rendered)
        self.assertEqual(len(headlines), 41)
        by_url = {node['url']: node for node in self.by_edition[slug]}
        for anchor, heading in headlines:
            with self.subTest(anchor=anchor):
                finding = by_url[slug + '.html#' + anchor]
                self.assertIn(Page(heading).links[0], self.targets(finding, 'source'))

    def test_curated_ids_and_links_survive(self):
        for key, node in load_nodes(ROOT).items():
            current = self.nodes[key]
            self.assertEqual(node['title'], current['title'])
            self.assertEqual(node.get('url'), current.get('url'))
            self.assertEqual(node['links'], current['links'][:len(node['links'])])
            if node['kind'] == 'finding':
                self.assertIn('position', current)

    def test_distinct_agent_topics_in_curated_and_generated_stories(self):
        examples = {
            'skills': ['digest-superpowers-codex', 'digest-aixdecision',
                       'digest-2026-11-19-daily-finding-16', 'digest-2026-09-25-daily-section-8',
                       'digest-2026-11-23-daily-finding-1', 'digest-2026-12-01-daily-finding-6'],
            'mcp': ['digest-2026-09-11-daily-section-5', 'digest-2026-11-05-daily-section-49',
                    'digest-2026-10-01-daily-section-2', 'digest-2026-10-27-daily-section-7',
                    'digest-2026-11-12-daily-finding-55'],
            'harness': ['chapter-harnesstax', 'digest-frontierharness',
                        'digest-2026-09-30-daily-section-8', 'digest-2026-10-08-daily-section-23',
                        'digest-2026-10-22-daily-section-37', 'digest-2026-12-15-daily-section-6'],
        }
        for topic, ids in examples.items():
            for key in ids:
                with self.subTest(key=key):
                    links = {target for _, target in self.nodes[key]['links']}
                    self.assertEqual(links.intersection(examples), {topic})
        for key in ('digest-superpowers-codex', 'digest-async-tools'):
            links = {target for _, target in self.nodes[key]['links']}
            self.assertEqual('tools-and-skills' in links, key == 'digest-async-tools')
        self.assertEqual(self.nodes['chapter-harnesstax']['links'][0][1], 'harness')
        self.assertEqual(self.nodes['digest-2026-10-01-daily-section-2']['url'],
                         '2026-10-01-daily.html#section-2')
        self.assertEqual(self.nodes['ref-c0ca20344316889ebcb5']['url'],
                         'https://www.uber.com/gb/en/blog/designing-mcp-gateway/')

    def test_mixed_formats_and_bibliography(self):
        counts = {'2026-12-15-daily': 41, '2026-10-03-weekly': 16,
                  '2026-09-10-daily': 11, '2026-09-13-platform-practices': 17,
                  '2026-09-27-weekly': 14, '2026-09-24-daily': 28}
        for slug, count in counts.items():
            self.assertEqual(count, len(self.by_edition[slug]), slug)
        old = self.by_edition['2026-09-27-weekly']
        self.assertEqual(len(self.targets(old[0], 'source')), 5)
        self.assertEqual(self.targets(old[10], 'source'), {'https://shopify.engineering/helix'})
        letter = self.by_edition['2026-11-01-weekly'][70]
        self.assertIn('OpenAI', letter['title'])
        self.assertFalse(self.targets(letter, 'source'))

    def test_new_compact_edition(self):
        body = ('# Выпуск\n\n## Новости\n\n🔹 Компания [выпустила версию 1.5](https://example.org/).\n'
                'Первые результаты.\n\n## Что из этого применить в платформе\n\n'
                '🔹 [Сравнить](https://example.org/check).')
        item, = stories(dict(format='compact', body=body, finding_ids=((2, 1),),
                             sources_by_anchor={'finding-2': ['[Данные](https://example.org/data)']}))
        self.assertEqual(item.anchor, 'finding-2')
        self.assertEqual(item.title, 'Компания выпустила версию 1.5')
        self.assertEqual(item.text, 'Первые результаты.')
        self.assertEqual([url for _, url in item.references], ['https://example.org/', 'https://example.org/data'])


if __name__ == '__main__':
    unittest.main()
