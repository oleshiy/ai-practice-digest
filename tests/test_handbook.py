"""Offline regression checks for chapters outside the edition calendar."""
from html import escape
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.build import BASE, ROOT, markdown, plain_inline
from generator.check import Page
from generator.handbook import chapters, handbook_pages


class Handbook(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'site'
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns('.git', '_site', '__pycache__'))
        self.source = self.root / 'handbook/recall-eval.md'
        self.out = self.root / '_site'

    def command(self, name):
        return subprocess.run([sys.executable, name], cwd=self.root, capture_output=True, text=True)

    def test_chapter_pages(self):
        for command in ('build.py', 'check.py'):
            result = self.command(command)
            self.assertEqual(result.returncode, 0, result.stderr)
        index = (self.out / 'handbook/index.html').read_text()
        self.assertIn('handbook/', Page((self.out / 'index.html').read_text()).links)
        self.assertEqual(Page(index).links.count('recall-eval/'), 1)
        self.assertIn(f'rel="canonical" href="{BASE}handbook/"', index)
        for archive in self.out.glob('archive*.html'):
            self.assertNotIn('handbook/', archive.read_text())
        slugs = {'recall-eval', 'harnesstax', 'robin'}
        self.assertEqual({entry.slug for entry in chapters(self.root)}, slugs)
        for entry in chapters(self.root):
            path = f'handbook/{entry.slug}/'
            text = (self.out / path / 'index.html').read_text()
            title, description = escape(entry.title), escape(entry.description)
            self.assertIn(f'<h2>{escape(entry.topic)}</h2>', index)
            self.assertIn(f'<a href="{entry.slug}/">{title}</a>', index)
            self.assertIn(f'<p>{description}</p>', index)
            self.assertIn(f'<h1>{title}</h1><p class="deck">{description}</p>', text)
            self.assertIn(f'rel="canonical" href="{BASE}{path}"', text)
            self.assertIn('href="../../assets/style.css?v=', text)
            self.assertIn('href="../../assets/handbook.css?v=', text)
            links = Page(text).links
            for other in slugs - {entry.slug}:
                self.assertIn(f'../{other}/', links)
            self.assertIn('../', links)
        output = self.out / 'handbook/robin/index.html'
        output.write_text(output.read_text().replace('href="#section-1"', 'href="#absent"'))
        self.assertNotEqual(self.command('check.py').returncode, 0)

    def test_escaped_text_and_invalid_inputs(self):
        raw = self.source.read_text()
        self.source.write_text(raw + '\n<script>test</script> и p < 0,001\n')
        body = next(body for path, _, _, body in handbook_pages(self.root, markdown, plain_inline)
                    if path == 'handbook/recall-eval/')
        self.assertIn('&lt;script&gt;test&lt;/script&gt; и p &lt; 0,001', body)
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
