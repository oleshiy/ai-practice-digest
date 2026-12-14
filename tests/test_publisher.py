"""Offline schema checks for the one-file release publisher."""
from pathlib import Path
import tempfile
import shutil
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator import build

def fixture(folder,name,text):
    source = folder / 'content' / name
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(text)
    return source

original=build.ROOT
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);build.ROOT=root
    text = '---\ndate: 2026-09-11\ntype: daily\ntitle: Выпуск\n---\n# Выпуск\n\n## Раздел\n\nТекст.\n'
    name = '2026-09-11-example.md'
    source = fixture(root, '2026/09/' + name, text)
    item = build.releases()[0]
    assert item['label']=='Суточный выпуск' and item['count'] is None and item['window']=='2026-09-11'
    flat = fixture(root, name, text)
    try:build.releases()
    except ValueError as error:assert 'duplicate slug' in str(error)
    else:raise AssertionError('duplicate slug accepted across directories')
    source.unlink()
    assert build.releases() == [item], 'flat releases must retain their metadata and URL'
    flat.unlink()
    for misplaced in ('2026/10/', '09/', '2026/09/extra/'):
        source = fixture(root, misplaced + name, text)
        try:build.releases()
        except ValueError as error:assert 'expected directory' in str(error)
        else:raise AssertionError(f'misplaced edition accepted: {misplaced}')
        source.unlink()
    weekly = text.replace('type: daily', 'type: weekly')
    fixture(root, '2026-09-11-weekly.md', weekly)
    fixture(root, 'alt-2026-09-11-weekly.md', weekly)
    releases = build.releases()
    pages = {name: body for name, _, body in build.calendar_pages(releases)}
    assert 'href="2026-09-11-weekly.html"' in pages['index.html']
    assert 'href="alt-2026-09-11-weekly.html"' not in pages['index.html']
    archive = pages['archive-2026-09.html']
    assert archive.index('href="2026-09-11-weekly.html"') < archive.index('href="alt-2026-09-11-weekly.html"')
    fixture(root, 'alt-2026-09-18-weekly.md', weekly.replace('2026-09-11', '2026-09-18'))
    assert build.releases()[0]['slug'] == 'alt-2026-09-18-weekly'
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp);build.ROOT=root
    fixture(root,'bad.md','---\ndate: yesterday\ntype: daily\ntitle: Выпуск\n---\n# Выпуск\n')
    try:build.releases()
    except ValueError as error:assert 'invalid date' in str(error)
    else:raise AssertionError('invalid metadata accepted')
build.ROOT=original
with tempfile.TemporaryDirectory() as temp:
    checkout=Path(temp)/'site'
    shutil.copytree(original,checkout,ignore=shutil.ignore_patterns('.git','_site','__pycache__'))
    fixture(checkout,'2026/09/2026-09-11-one-file.md','---\ndate: 2026-09-11\ntype: daily\ntitle: Один файл\n---\n# Один файл\n\n## Раздел\n\nПроверка. [Источник](https://example.com/source)\n')
    output=checkout/'_site'
    output.mkdir()
    obsolete=output/'obsolete.html'
    obsolete.write_text('Previous build')
    subprocess.run([sys.executable,'build.py'],cwd=checkout,check=True,capture_output=True,text=True)
    assert not obsolete.exists(), 'removed pages must disappear on rebuild'
    subprocess.run([sys.executable,'check.py'],cwd=checkout,check=True,capture_output=True,text=True)
    assert (checkout/'_site/2026-09-11-one-file.html').is_file()
    assert 'archive-2026-09.html' in (output/'archive.html').read_text()
    assert '2026-09-11-one-file.html' in (output/'archive-2026-09.html').read_text()
print('PASS: minimal one-file metadata and invalid metadata rejection')
