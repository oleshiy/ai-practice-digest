"""Offline regression checks for chapters outside the edition calendar."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.build import ROOT, markdown, plain_inline
from generator.handbook import chapters, handbook_pages


class Handbook(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'site'
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns('.git', '_site', '__pycache__'))
        self.out = self.root / '_site'

    def command(self, name):
        return subprocess.run([sys.executable, name], cwd=self.root, capture_output=True, text=True)

    def test_benchmark_and_original_chapter_share_one_address(self):
        for command in ('build.py', 'check.py'):
            result = self.command(command)
            self.assertEqual(result.returncode, 0, result.stderr)
        index = (self.out / 'handbook/index.html').read_text()
        self.assertIn('<h2>Бенчмарки</h2>', index)
        self.assertIn('<a href="harnesstax/">HarnessTax</a>', index)
        shortcut = re.search(r'<nav class="book-chapters".*?</nav>', index, re.S)[0]
        topics = index.split('id="topics"', 1)[1].split('id="tasks"', 1)[0]
        for i, item in enumerate(chapters(self.root)):
            self.assertEqual(shortcut.count(f'href="{item.slug}/"'), int(i < 3))
            self.assertEqual(topics.count(f'href="{item.slug}/"'), 1)
        page = (self.out / 'handbook/harnesstax/index.html').read_text()
        self.assertIn('<a href="../">Handbook</a>', page)
        self.assertIn('<details id="analysis">', page)
        entry = next(item for item in chapters(self.root) if item.slug == 'harnesstax')
        self.assertIn(markdown(entry.body, toc_sections=True)[0], page)
        data = json.loads(re.search(r'^const db=(.+);$', page, re.M)[1])
        self.assertEqual(len(data), 30)
        self.assertTrue(all(len(item['c']) == len(item['s']) == 3 for item in data.values()))
        self.assertEqual(data['swe/fable']['c'][0][0], '1.33')
        self.assertEqual(data['tb4/fable']['s'][2][0], '33.3')
        comparison = (self.out / 'handbook/harnesstax/compare/index.html').read_text()
        self.assertNotIn('compare/', index + page)
        self.assertEqual(re.findall(r'<article aria-label="Вариант (\d)"', comparison), list('1234'))
        self.assertIn("default-src 'none'", comparison)
        self.assertIn("form-action 'none'", comparison)
        self.assertNotRegex(comparison, r'<form\b|<script[^>]+src=|fetch\(|XMLHttpRequest|sendBeacon')

    def test_knowledge_navigation_and_local_assets(self):
        result = self.command('build.py')
        self.assertEqual(result.returncode, 0, result.stderr)
        for path, scripts in (
                ('index.html', []), ('archive.html', []), ('handbook/index.html', []),
                ('handbook/decision-models/index.html', []), ('knowledge-base/index.html', ['kb.js']),
                ('knowledge-base/graph/index.html',
                 ['kb-model.js', 'kb-layout.js', 'kb-view.js', 'kb-graph.js'])):
            page = (self.out / path).read_text()
            prefix = '../' * path.count('/')
            nav = page.split('<nav aria-label="Главная навигация">', 1)[1].split('</nav>', 1)[0]
            self.assertIn(f'href="{prefix}handbook/"', nav)
            self.assertIn(f'href="{prefix}knowledge-base/"', nav)
            self.assertLess(nav.index('>Handbook</a>'), nav.index('>Knowledge Base</a>'))
            self.assertEqual(re.findall(r'<script defer src="[^"]*assets/([^?]+)\?', page), scripts)
        page = self.out / 'knowledge-base/index.html'
        original = page.read_text()
        for bad in ('../handbook/harnesstax/#science/sonnet/pi', 'graph/#missing-node'):
            page.write_text(original.replace('</main>', f'<a href="{bad}">Test</a></main>'))
            result = self.command('check.py')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(bad, result.stderr)

    def test_empty_handbook_removes_pages_and_navigation(self):
        config = self.root / 'generator/handbook.py'
        config.write_text(re.sub(r'^SLUGS = .*$', 'SLUGS = ()', config.read_text(), flags=re.M))
        stale = self.out / 'handbook/index.html'
        stale.parent.mkdir(parents=True)
        stale.write_text('old index')
        for command in ('build.py', 'check.py'):
            result = self.command(command)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.out / 'handbook').exists())
        self.assertFalse((self.out / 'knowledge-base').exists())
        self.assertFalse(any((self.out / 'assets').glob('kb*')))
        self.assertFalse((self.out / 'assets/handbook.css').exists())
        for page in self.out.rglob('*.html'):
            self.assertNotIn('handbook/', page.read_text(), page)
            self.assertNotIn('knowledge-base/', page.read_text(), page)

    @patch('generator.handbook.SLUGS', ('sample',))
    def test_escaped_text_and_invalid_inputs(self):
        self.source = self.root / 'handbook/sample.md'
        self.source.parent.mkdir(exist_ok=True)
        raw = '---\ntopic: Тема\ndescription: Описание\n---\n# Пример\n\n## Раздел\n\nТекст.\n'
        self.source.write_text(raw + '\n<script>test</script> и p < 0,001\n')
        body = next(body for path, _, _, body in handbook_pages(self.root, markdown, plain_inline)
                    if path == 'handbook/sample/')
        self.assertIn('&lt;script&gt;test&lt;/script&gt; и p &lt; 0,001', body)
        self.assertNotIn('Другие главы', body)
        for invalid in [raw.replace('topic:', 'unknown:'), raw + '\n# Второй заголовок',
                        raw + '\n![Картинка](assets/photo.png)', raw + '\n[x](javascript:bad)']:
            self.source.write_text(invalid)
            with self.assertRaises(ValueError):
                list(handbook_pages(self.root, markdown, plain_inline))
        self.source.unlink()
        with self.assertRaises(ValueError):
            list(chapters(self.root))


if __name__ == '__main__':
    unittest.main()
