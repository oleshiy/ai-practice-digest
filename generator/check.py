"""Check publication boundaries, complete lists and local navigation."""
from pathlib import Path
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,unquote
from . import notes
from .handbook import INDEX, PATHS, HARNESS_PATH, COMPARE_PATH, COMPARE_SOURCE, chapters
from .knowledge import load_nodes, harness_hashes
from .kb_ui import catalog_json, catalog_paths
import json
import re,struct
from .provided_source import provided_source,provided_topic,NOTE
from .compact import LINK, compact_outline, plain_inline
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'_site'
class Page(HTMLParser):
    def __init__(self,text):
        self.graph_nodes = None
        self.in_graph = False
        self.resources = []
        self.primary = []
        self.in_primary = False
        super().__init__(convert_charrefs=True);self.links=[];self.ids=set();self.prose=False;self.in_sources=False;self.items=0;self.sections=0;self.viewport=False;self.icons=[];self.images=[];self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag == 'script' and a.get('id') == 'kg-data' and a.get('type') == 'application/json':
            self.in_graph = True
        if tag=='nav' and a.get('aria-label')=='Главная навигация':self.in_primary=True
        if tag=='a' and self.in_primary:self.primary.append(a['href'])
        if tag=='link' and a.get('rel')=='stylesheet':self.resources.append(a['href'])
        if tag=='script' and 'src' in a:self.resources.append(a['src'])
        if 'id' in a:
            assert a['id'] not in self.ids,'Duplicate anchor';self.ids.add(a['id'])
        if tag=='a' and 'href' in a:self.links.append(a['href'])
        if tag=='form' and 'action' in a:self.links.append(a['action'])
        if tag=='link' and a.get('rel')=='icon':self.icons.append(a)
        if tag=='img':self.images.append(a)
        if tag=='article' and a.get('class')=='prose':self.prose=True
        if self.prose and tag=='details':self.in_sources=True
        if self.prose and tag=='li' and not self.in_sources:self.items+=1
        if self.prose and tag=='h2':self.sections+=1
        if tag=='meta' and a.get('name')=='viewport':self.viewport=True
    def handle_data(self, data):
        if self.in_graph:
            self.graph_nodes = json.loads(data)['nodes']

    def handle_endtag(self,tag):
        if tag == 'script':
            self.in_graph = False
        if tag=='nav':self.in_primary=False
        if tag=='details':self.in_sources=False
        if tag=='article':self.prose=False

def check_thematic(edition,page):
    """Thematic weeks use H3 scenarios, a practical section and one complete source list."""
    raw=edition['body'];practice='## Что из этого применить в платформе';complete='## Все находки выпуска'
    assert raw.count(practice)==1 and raw.count(complete)==1, 'thematic practice and source list required'
    topics,tail=raw.split(practice,1)
    practice_body,listed=tail.split(complete,1)
    assert practice_body.strip(), 'thematic practice is empty'
    expected=[];provided_count=0
    allowed=provided_source(edition)
    for fragment in re.split(r'(?m)(?=^### )',topics):
        if not fragment.startswith('### '):continue
        fragment=fragment.split('\n## ',1)[0]
        heading=fragment.splitlines()[0][4:]
        title=re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',heading)
        fragment='\n'.join(line for line in fragment.splitlines() if not line.startswith(('![','Подпись: ')))
        urls=list(dict.fromkeys(re.findall(r'\]\((https?://[^\s)]+)\)',fragment)))
        if allowed and title==allowed['title']:
            assert heading==title and provided_topic(edition,title,fragment.splitlines()), ('provided topic differs from allowlist',title)
            provided_count+=1
        else:assert urls, ('thematic topic has no source',title)
        expected.append((title,urls))
    assert provided_count==int(bool(allowed)), 'provided source must identify exactly one topic'
    actual=[];provided_index_count=0
    for line in listed.splitlines():
        if not re.match(r'^\d+\. ',line):continue
        links=re.findall(r'\[([^]]+)\]\((https?://[^\s)]+)\)',line)
        if allowed and re.match(r'\d+\. '+re.escape(allowed['title']+'. '+NOTE),line):
            suffix=r'(?: · \[[^\]\n]+\]\(https?://[^\s)]+\))'+('{'+str(len(allowed['urls']))+'}')
            assert re.fullmatch(r'\d+\. '+re.escape(allowed['title']+'. '+NOTE)+suffix,line), 'provided index must keep plain title and exact source note'
            assert [url for _,url in links]==allowed['urls'], 'provided index supplementary sources differ'
            actual.append((allowed['title'],allowed['urls']));provided_index_count+=1
        else:
            assert links, 'thematic list entry has no source'
            actual.append((links[0][0],[url for _,url in links]))
    assert provided_index_count==int(bool(allowed)), 'provided index must identify exactly one topic'
    assert expected==actual, ('thematic source list differs from topics',edition['slug'])
    assert len({title for title,_ in expected})==len(expected), 'thematic duplicate topic'
    assert len(expected)==edition['count'], 'thematic topic count differs'
    assert page.sections==edition['sections'], 'thematic section count differs'
    if 'details' in edition and 'shorts' in edition:
        assert edition['details']+edition['shorts']==edition['count'], 'thematic depth counts differ'

def archive_coverage(nodes):
    """Group sources by publication, including links outside article sections."""
    sources = {node['url']: set() for node in nodes.values() if node['kind'] == 'edition'}
    for key, node in nodes.items():
        if node['kind'] not in {'edition', 'finding'}:
            continue
        page = node.get('url', '').partition('#')[0]
        if not node.get('edition'):
            continue
        assert page in sources, (key, 'unknown edition')
        targets = {target for _, target in node['links']}
        if node['kind'] == 'finding':
            assert 'edition-' + page.removesuffix('.html') in targets, (key, 'missing edition')
        sources[page].update(nodes[target]['url'] for target in targets
                             if nodes[target]['kind'] == 'source')
    return sources


def check_comparison(page, rendered):
    assert '../../2026-12-16-daily.html' in page.links
    groups = re.findall(r'<article id="([^"]+)".*?>(.*?)</article>', rendered, re.S)
    assert len(groups) == 39, 'incomplete comparison'
    assert re.findall(r'<button value="([a-z]+)"', rendered) == ['all', *'abcde'], 'comparison modes'
    for anchor, group in groups:
        assert '#' + anchor in page.links
        assert re.findall(r'data-version="(.)"', group) == list('abcde'), anchor
    notes = (ROOT / 'compare/2026-12-16/notes.md').read_text().strip().split('\n\n')
    expected_notes = dict(zip([key.removeprefix('## ') for key in notes[::2]], notes[1::2], strict=True))
    rendered_notes = {}
    for anchor, group in groups:
        for version, card in re.findall(r'<section data-version="(.)">(.*?)</section>', group, re.S):
            for note in re.findall(r'<aside class="clarification"><strong>Уточнение</strong>(.*?)</aside>', card, re.S):
                assert version == 'a' and anchor not in rendered_notes, anchor
                rendered_notes[anchor] = unescape(note)
    assert rendered_notes == expected_notes, 'misplaced or missing clarifications'
    for letter in 'abcde':
        source = (ROOT / 'compare/2026-12-16' / f'{letter.upper()}.md').read_text()
        versions = re.findall(fr'<section data-version="{letter}">(.*?)</section>', rendered, re.S)
        assert Page(''.join(versions)).links == [url for _, url in LINK.findall(source)], letter
        blocks = re.findall(r'<(?:h3|p)>(.*?)</(?:h3|p)>', ''.join(versions), re.S)
        actual = [unescape(re.sub('<[^>]+>', '', block)) for block in blocks]
        expected = [plain_inline(block.removeprefix('### ')) for block in source.strip().split('\n\n')
                    if not block.startswith('## ')]
        assert actual == expected, ('comparison text', letter)


def check():
    from .build import markdown,BASE,EDITIONS,FIGURE,figure_asset,KNOWLEDGE,GRAPH,LIBRARY_ASSETS
    sample='# Выпуск\n\n## Материал\n\n1. [Первый](https://example.com/one)\n\n    Первый абзац.\n\n    Второй абзац.\n\n2. [Второй](https://example.com/two)\n\n    Текст.\n\nКонечная статистика.\n'
    rendered,_=markdown(sample)
    assert rendered.count('<ol>')==1 and rendered.count('<li>')==2
    assert '<p>Первый абзац.</p><p>Второй абзац.</p></li>' in rendered
    assert rendered.endswith('<p>Конечная статистика.</p>')
    resumed,_=markdown('1. Первый\n\n#### Продолжение\n\n2. Второй\n3. Третий')
    assert '<ol start="2">' in resumed and resumed.count('<li>') == 3
    reordered, nav = markdown('## Первая\n### Вторая', heading_ids=(5, 2), reserved_heading_ids=(1,))
    assert [anchor for anchor, _ in nav] == ['section-5', 'section-2']
    assert 'id="section-1"' in reordered
    pages={p.relative_to(OUT).as_posix():Page(p.read_text()) for p in OUT.rglob('*.html')}
    by_month = {}
    for edition in EDITIONS:
        month = edition['date'][:7]
        by_month.setdefault(f'archive-{month}.html', []).append(edition['slug']+'.html')
    edition_paths = {e['slug']+'.html' for e in EDITIONS}
    redirects = {e['redirect_from']+'.html': e['slug']+'.html' for e in EDITIONS if e.get('redirect_from')}
    aliases = set(redirects)
    handbook_paths = {path + 'index.html' for path in PATHS}
    knowledge_paths = set()
    if handbook_paths:
        nodes = load_nodes(ROOT, EDITIONS)
        sources_by_page = archive_coverage(nodes)
        assert sources_by_page.keys() == edition_paths, 'edition graph coverage'
        catalogs = {path + 'index.html' for path in catalog_paths(nodes)}
        knowledge_paths = catalogs | {GRAPH + 'index.html'}
        entity_paths = {f'{KNOWLEDGE}{key}/' for key in nodes}
        knowledge_paths.update(path + 'index.html' for path in entity_paths)
        listed = {urljoin(BASE + path, link).removeprefix(BASE)
                  for path in catalogs for link in pages[path].links}
        assert entity_paths <= listed, ('missing catalog entries', entity_paths - listed)
        assert (OUT / KNOWLEDGE / 'catalog.json').read_text() == catalog_json(nodes), 'stale catalog'
        graph = pages[GRAPH + 'index.html']
        assert nodes and nodes.keys() <= graph.ids, 'graph targets missing'
        assert graph.graph_nodes and graph.graph_nodes.keys() == nodes.keys(), 'graph nodes differ'
        for key, node in nodes.items():
            for field in ('kind', 'title', 'summary', 'url', 'links'):
                assert graph.graph_nodes[key].get(field) == node.get(field), ('graph data differ', key, field)
        for name in LIBRARY_ASSETS:
            assert (OUT/'assets'/name).read_bytes() == (ROOT/'assets'/name).read_bytes(), name
    note_paths = {path + 'index.html' for path, _ in notes.sources(ROOT)}
    for name in note_paths:
        head = (OUT / name).read_text().partition('</head>')[0]
        assert '<meta name="robots" content="noindex,nofollow">' in head, name
    expected = note_paths | edition_paths | aliases | set(by_month) | handbook_paths | knowledge_paths | {'index.html', 'archive.html', '404.html'}
    if '2026-12-16-daily.html' in edition_paths:
        comparison = 'compare/2026-12-16/index.html'
        expected.add(comparison)
        assert comparison in pages, 'missing comparison page'
        check_comparison(pages[comparison], (OUT / comparison).read_text())
    assert set(pages) == expected, set(pages) ^ expected
    dynamic_hashes = harness_hashes(ROOT) if HARNESS_PATH in PATHS else set()
    assert (INDEX in pages['index.html'].links) == bool(handbook_paths)
    for chapter in chapters(ROOT):
        assert chapter.slug + '/' in pages[INDEX + 'index.html'].links
        name = INDEX + chapter.slug + '/index.html'
        links = pages[name].links
        assert '../' in links and pages[name].sections, name
        sources = re.findall(r'\]\((https?://[^\s)]+)\)', chapter.body)
        assert any(not url.startswith(BASE) for url in sources) and all(url in links for url in sources), name
    for month, editions in by_month.items():
        assert month in pages['archive.html'].links, month
        listed = [url for url in pages[month].links if url in edition_paths or url in aliases]
        assert sorted(listed) == sorted(editions), month
    home_editions = [url for url in pages['index.html'].links if url in edition_paths or url in aliases]
    from .calendar import reading_group
    expected_home = [e['slug']+'.html' for e in EDITIONS if reading_group(e) == 'weekly'][:1]
    expected_home += [e['slug']+'.html' for e in EDITIONS if e['type'] == 'daily'][:7]
    assert home_editions == expected_home, 'incorrect latest editions on homepage'
    for name,page in pages.items():
        assert page.viewport,name
        if handbook_paths and name not in {COMPARE_PATH+'index.html', HARNESS_PATH+'index.html'}:
            prefix = '../' * name.count('/')
            assert page.primary[1:3] == [prefix + INDEX, prefix + KNOWLEDGE], name
        for link in page.resources:
            resource = urlsplit(urljoin(BASE + name, link))._replace(query='').geturl()
            assert resource.startswith(BASE+'assets/'), (name,link)
            assert (OUT/resource.removeprefix(BASE)).is_file(), (name,link)
        if name == COMPARE_PATH + 'index.html':
            assert 'reading' in page.ids and not page.icons, name
            assert (OUT / name).read_bytes() == (ROOT / COMPARE_SOURCE).read_bytes(), name
        else:
            assert 'main' in page.ids,name
            assert page.icons==[{'rel':'icon','type':'image/png','sizes':f'{size}x{size}','href':BASE+f'assets/favicon-{size}.png'} for size in (16,32)],name
        for image in page.images:
            src=image.get('src','')
            assert FIGURE.fullmatch('![image]('+src+')') and image.get('alt'),(name,image)
            original=figure_asset(src);assert (OUT/src).read_bytes()==original.read_bytes(),(name,src)
        for link in page.links:
            u=urlsplit(link)
            if u.scheme and not link.startswith(BASE):
                assert u.scheme in ('https','http') and u.hostname and u.username is None,link
            else:
                if FIGURE.fullmatch('![image]('+link+')'):
                    assert (OUT/link).is_file(),(name,link)
                    continue
                resolved = urljoin(BASE + name, link)
                assert resolved.startswith(BASE), (name, link)
                target = urlsplit(resolved.removeprefix(BASE)).path
                if not target or target.endswith('/'):
                    target += 'index.html'
                assert target in pages,(name,link)
                assert target == name or target not in note_paths, ('link to unlisted note', name, link)
                if u.fragment:
                    fragment = unquote(u.fragment)
                    if target == HARNESS_PATH + 'index.html' and fragment in dynamic_hashes:
                        continue
                    # The redirect script preserves the fragment for renamed editions.
                    if target in redirects:
                        canonical = redirects[target]
                        assert canonical in pages[target].links, (target, canonical)
                        target = canonical
                    assert fragment in pages[target].ids,(name,link)
    for e in EDITIONS:
        provided_source(e)
        page=pages[e['slug']+'.html']
        if e.get('format')=='compact':
            outline=compact_outline(e['body'], e.get('finding_ids'));topics=outline['topics']
            assert topics and len(topics)==e['count'],(e['slug'],'compact topic count differs')
            assert len({topic['url'] for topic in topics})==len(topics),(e['slug'],'duplicate compact source')
            assert all(topic['anchor'] in page.ids for topic in topics),(e['slug'],'compact anchor missing')
            for topic in topics:
                assert all(alias in page.ids for alias in topic.get('aliases', ())), (e['slug'], 'missing finding alias')
            if 'sections' in e:assert len(outline['sections'])==e['sections'],(e['slug'],'compact section count differs')
            assert page.items==0,(e['slug'],page.items)
        elif e['type']=='daily':
            if 'sections' in e:assert page.sections==e['sections'],(e['slug'],page.sections,e['sections'])
            assert page.items==0,(e['slug'],page.items)
        elif 'sections' in e:
            check_thematic(e,page)
        else:
            if 'details' in e:
                expected=e['details']+2*(e['type']!='top30')
                assert page.sections==expected,(e['slug'],page.sections,expected)
            if e['type']!='top30' and e['count'] is not None:
                assert page.items==e['count']+e.get('shorts',0),(e['slug'],page.items,e['count'])
        raw=e['body']
        nonempty=[line for line in raw.splitlines() if line.strip()]
        assert nonempty[0].startswith('# ') and (e.get('format')=='compact' or nonempty[1].startswith('## ') or e['type']!='daily' and 'sections' in e and nonempty[1].startswith('### ')),e['slug']
        source_links=re.findall(r'\]\((https?://[^\s)]+)\)',raw)
        for links in e.get('sources_by_anchor', {}).values():
            source_links.extend(LINK.fullmatch(link)[2] for link in links)
        assert all(u in page.links for u in source_links),e['slug']
        assert source_links and len(source_links)<=len(page.links)
        if handbook_paths:
            missing = {url for url in source_links if not url.startswith(BASE)} - sources_by_page[e['slug']+'.html']
            assert not missing, (e['slug'], 'missing graph sources', sorted(missing))
    forbidden=r'n8n-ai-digest|/Users/|runtime/monthly|material_id|unit_id|record_hash|github_pat_|ghp_[A-Za-z0-9]{20}|BEGIN .*PRIVATE KEY'
    for folder in [ROOT/'content',ROOT/'handbook',ROOT/'knowledge',ROOT/'notes',ROOT/'compare',OUT]:
        for f in folder.rglob('*'):
            if f.is_file() and f.suffix!='.png':assert not re.search(forbidden,f.read_text()),f
    assert set(OUT.rglob('*.json')) == ({OUT / KNOWLEDGE / 'catalog.json'} if handbook_paths else set())
    assert set(p.suffix for p in OUT.rglob('*') if p.is_file())<= {'.json','.html','.css','.js','.png',''}
    for size in (16,32):
        icon=(OUT/f'assets/favicon-{size}.png').read_bytes()
        assert icon==(ROOT/f'assets/favicon-{size}.png').read_bytes()
        assert icon[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',icon[16:24])==(size,size)
    original=(ROOT/'tests/fixtures/agent-faceted-original-32.png').read_bytes()
    assert original[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',original[16:24])==(32,32)
    assert original != (ROOT/'assets/favicon-32.png').read_bytes(), 'favicon-32 must use the blocky v2 source'
    css=(OUT/'assets/style.css').read_text();assert '@media(max-width:600px)' in css and 'overflow-wrap:anywhere' in css
    print(f'PASS: {len(edition_paths)} editions, {len(handbook_paths)} Handbook and '
          f'{len(knowledge_paths)} Knowledge Base pages; links, anchors, assets and privacy')
