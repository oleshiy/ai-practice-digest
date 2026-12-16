"""Cross-check Handbook navigation against the public graph."""
from dataclasses import replace
from html import escape
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.build import ROOT, markdown, plain_inline
from generator.check import Page
from generator.handbook import INDEX, chapters, handbook_pages, quick_links
from generator.knowledge import load_nodes


class BookNavigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nodes = load_nodes(ROOT)
        cls.pages = {path: body for path, _, _, body in
                     handbook_pages(ROOT, markdown, plain_inline, cls.nodes)}

    def test_book_follows_topics_and_tasks(self):
        html = self.pages[INDEX]
        page = Page(html)
        self.assertIn('action="../knowledge-base/"', html)
        self.assertIn('name="q"', html)
        self.assertIn('../knowledge-base/graph/#handbook', page.links)
        self.assertTrue({'topics', 'tasks', 'benchmarks'} <= page.ids)
        areas = [key for _, key in self.nodes['handbook']['links'] if self.nodes[key]['kind'] == 'area']
        self.assertEqual(len(areas), 5)
        for key in areas:
            self.assertIn(key, page.ids)
            section = html.split(f'id="{key}"', 1)[1].split('</section>', 1)[0]
            self.assertRegex(section, '>Глава<|>Из дайджеста<')
            for _, topic in self.nodes[key]['links']:
                if self.nodes[topic]['kind'] == 'topic':
                    self.assertIn(f'../knowledge-base/{topic}/', Page(section).links)
        for node in self.nodes.values():
            if node['kind'] == 'task':
                self.assertIn(f'../knowledge-base/{node["id"]}/', page.links)
        for kind in ('benchmark', 'study', 'result'):
            self.assertIn('../knowledge-base/?kind=' + kind, page.links)
        self.assertIn('harnesstax/#swe/fable/all', page.links)

    def test_agent_topics_have_distinct_examples_and_stable_links(self):
        body = self.pages[INDEX].split('id="agent-architecture"', 1)[1].split('</section>', 1)[0]
        self.assertIn('href="../knowledge-base/tools-and-skills/">Инструменты агентов</a>', body)
        self.assertIn('href="../knowledge-base/agent-runtime/"', body)
        for title, href in [('Skills', '../2026-12-14-daily.html#section-9'),
                            ('MCP', '../2026-10-01-daily.html#section-2'),
                            ('Harness', 'harnesstax/')]:
            key = title.lower()
            self.assertEqual(body.split('</ul>', 1)[0].count(f'href="../knowledge-base/{key}/">{title}</a>'), 1)
            self.assertIn(key, Page(body).ids)
            section = body.split(f'id="{key}"', 1)[1].split('</div>', 1)[0]
            self.assertIn(f'../knowledge-base/{key}/', Page(section).links)
            self.assertIn(href, Page(section).links)
            self.assertEqual(body.count(f'href="{href}"'), 1)
        self.assertIn('href="harnesstax/">HarnessTax</a>', self.pages[INDEX].split('id="topics"', 1)[0])
        self.assertIn(escape(self.nodes['chapter-harnesstax']['summary']), body)

    def test_tags_graph_and_related_materials_in_every_chapter(self):
        for entry in chapters(ROOT):
            key = 'chapter-' + entry.slug
            html = self.pages[INDEX + entry.slug + '/']
            page = Page(html)
            self.assertIn(markdown(entry.body, toc_sections=True)[0], html)
            self.assertIn('../../knowledge-base/graph/#' + key, page.links)
            self.assertIn('../../knowledge-base/?tag=' + key, page.links)
            self.assertIn('related', page.ids)
            self.assertIn('#related', page.links)
            tags = html.split('class="book-context"', 1)[1].split('</nav>', 1)[0]
            for _, target in self.nodes[key]['links']:
                node = self.nodes[target]
                if node['kind'] in {'company', 'model', 'topic', 'tool'}:
                    self.assertIn(f'../../knowledge-base/{target}/', Page(tags).links)
                    self.assertIn(escape(node['title']), tags)

    def test_shortcuts_stay_compact_and_escape_new_titles(self):
        book = list(chapters(ROOT))
        first = replace(book[0], title='<first>')
        links = quick_links([first, *book[1:], first], self.nodes)
        self.assertIn('&lt;first&gt;', links)
        self.assertEqual(len(Page(links).links), 4)
        self.assertIn('../knowledge-base/?kind=chapter', Page(links).links)


if __name__ == '__main__':
    unittest.main()
