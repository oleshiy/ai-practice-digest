"""Compact daily paragraphs remain readable topics with stable paragraph anchors."""
from pathlib import Path
import shutil, subprocess, sys, tempfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from generator.compact import compact_outline

def test_reordered_finding_links():
    body = """## Что можно попробовать за две недели

🔹 [Вторая новость](https://example.com/two). Краткая проверка.

## Новости

🔹 [Первая новость](https://example.com/one)."""
    outline = compact_outline(body, [2, 1])
    assert [topic['anchor'] for topic in outline['topics']] == ['finding-2', 'finding-1']
    assert outline['paragraphs'][2]['anchor'] == 'finding-2'
    for invalid_ids in ([2, 2], [1], [1, 3]):
        try:
            compact_outline(body, invalid_ids)
        except ValueError:
            continue
        raise AssertionError(f'invalid IDs accepted: {invalid_ids}')

test_reordered_finding_links()

ROOT=Path(__file__).resolve().parents[1]
HEADER='''---
date: 2026-11-11
type: daily
title: Компактный выпуск
format: compact
count: 3
sections: 4
toc: sections
---
'''
BODY='''# Компактный выпуск

## Что можно внедрить за две недели

### Проверить восстановление

Повторить [опыт](https://example.com/snapshot) и [проверку](https://example.com/practice-only).

🔹 Практика [проверить восстановление](https://example.com/snapshot).

Собрали главное к 11 ноября.

🔥 **Hot:**

🔹 Компания [открыла модель](https://example.com/model). Цена указана в анонсе.

➡️ **Новости:**

🔹 Команда [выпустила протокол 1.0](https://example.com/protocol) — формы и кнопки.
Продолжение того же абзаца с [документацией](https://example.com/docs).

➡️ **Обсуждения и кейсы:**

🔹 Компания [сохранила память GPU](https://example.com/snapshot). Восстановление проверили в тесте.
'''

def run(site,script):
    return subprocess.run([sys.executable,script],cwd=site,capture_output=True,text=True)

with tempfile.TemporaryDirectory() as temporary:
    site=Path(temporary)/'site'
    shutil.copytree(ROOT,site,ignore=shutil.ignore_patterns('.git','_site','__pycache__'))
    assert run(site,'build.py').returncode==0
    previous={p.name:p.read_bytes() for p in (site/'_site').glob('*.html') if p.name not in ('index.html','archive.html') and not p.name.startswith('archive-')}
    source=site/'content/2026/11/2026-11-11-compact-fixture.md'
    source.write_text(HEADER+BODY)
    result=run(site,'build.py');assert result.returncode==0,result.stderr
    page=(site/'_site/2026-11-11-compact-fixture.html').read_text()
    assert '<p id="finding-1">🔹 Компания <a href="https://example.com/model">открыла модель</a>. Цена указана в анонсе.</p>' in page, 'compact paragraph lost its anchor or exact wording'
    assert '<p id="finding-3">🔹 Компания' in page
    assert '<h3 id="finding-' not in page, 'compact stories became headings'
    assert 'href="#compact-section-1"' in page
    result=run(site,'check.py');assert result.returncode==0,result.stderr
    for name,content in previous.items():assert (site/'_site'/name).read_bytes()==content,name
    merged = HEADER.replace('format: compact', '''format: compact
finding_ids: 2+4,1,3+5+6
legacy_heading_map: section-9=finding-4
supporting_2: [Первая публикация](https://example.com/first) [Отчёт команды](https://example.com/report)''')
    source.write_text(merged+BODY)
    result=run(site,'build.py');assert result.returncode==0,result.stderr
    result=run(site,'check.py');assert result.returncode==0,result.stderr
    page=(site/'_site/2026-11-11-compact-fixture.html').read_text()
    assert '<span id="section-9"></span>\n<p id="finding-2"><span id="finding-4"></span>🔹 Компания' in page
    assert '<p id="finding-3"><span id="finding-5"></span><span id="finding-6"></span>🔹 Компания' in page
    sources='<details><summary>Источники</summary><ul><li><a href="https://example.com/first">Первая публикация</a></li><li><a href="https://example.com/report">Отчёт команды</a></li></ul></details>'
    assert 'Цена указана в анонсе.</p>\n'+sources in page
    for wrong in (
        merged.replace('2+4','2+3')+BODY,
        merged.replace('2+4','2+7')+BODY,
        merged.replace('2+4','2++4')+BODY,
        merged.replace('supporting_2:', 'supporting_4:')+BODY,
        merged.replace('supporting_2:', 'supporting_02:')+BODY,
        merged.replace('/first)', '/first) текст')+BODY,
        merged.replace('https://example.com/first', 'https://example.com/report')+BODY,
        merged.replace('https://example.com/first', 'https://example.com/model')+BODY,
        merged.replace('https://example.com/first', 'https://user@example.com/first')+BODY,
        HEADER.replace('format: compact','supporting_1: [Отчёт](https://example.com/report)')+BODY,
        HEADER.replace('count: 3','count: 4')+BODY,
        HEADER.replace('sections: 4','sections: 3')+BODY,
        HEADER.replace('format: compact','format: typo')+BODY,
        HEADER.replace('type: daily','type: weekly')+BODY,
        HEADER+BODY.replace('[открыла модель](https://example.com/model)','открыла модель'),
        HEADER+BODY.replace('https://example.com/model','https://example.com/protocol'),
    ):
        source.write_text(wrong)
        built=run(site,'build.py')
        assert built.returncode!=0 or run(site,'check.py').returncode!=0,'invalid compact metadata or source accepted'
    source.write_text(HEADER.replace('count: 3\n','')+BODY)
    result=run(site,'build.py');assert result.returncode==0,result.stderr
    computed=subprocess.check_output([sys.executable, '-c',
        'from generator.build import EDITIONS; print(next(e["count"] for e in EDITIONS if e["slug"]=="2026-11-11-compact-fixture"))'],
        cwd=site, text=True)
    assert computed.strip()=='3', 'omitted count must be derived from compact topics'
    result=run(site,'check.py');assert result.returncode==0,result.stderr
    # Heading-form section labels are also supported; practice remains excluded.
    source.write_text((HEADER+BODY).replace('🔥 **Hot:**','## 🔥 Hot').replace('➡️ **Новости:**','## ➡️ Новости').replace('➡️ **Обсуждения и кейсы:**','## ➡️ Обсуждения и кейсы'))
    result=run(site,'build.py');assert result.returncode==0,result.stderr
    result=run(site,'check.py');assert result.returncode==0,result.stderr
print('PASS: compact paragraphs, counts, section navigation, source links, stable paragraph anchors, practice exclusion and unchanged prior pages')
