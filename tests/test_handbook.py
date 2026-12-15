"""Offline regression checks for chapters outside the edition calendar."""
from pathlib import Path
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
        self.assertFalse((self.out / 'assets/handbook.css').exists())
        for page in self.out.rglob('*.html'):
            self.assertNotIn('handbook/', page.read_text(), page)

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
