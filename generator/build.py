"""Build a small static reading site from the approved Markdown editions."""
from pathlib import Path
import html,json,re,shutil
from hashlib import sha256
from datetime import date
from . import comparison, notes
from .calendar import calendar_pages
from .handbook import (handbook_pages, HARNESS_PATH, COMPARE_PATH, COMPARE_SOURCE,
                       INDEX as HANDBOOK, PATHS as HANDBOOK_PATHS)
from .knowledge import load_nodes
from .kb_ui import INDEX as KNOWLEDGE, catalog_json, knowledge_pages
from .kb_graph import graph_page
from urllib.parse import urlsplit
from .compact import TOKEN, plain_inline, compact_outline, parse_finding_ids, supporting_links, render_sources
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'_site'
BASE='https://oleshiy.github.io/ai-practice-digest/'
GRAPH = KNOWLEDGE + 'graph/'
GRAPH_ASSETS = ('kb-graph.css', 'kb-model.js', 'kb-layout.js', 'kb-view.js', 'kb-graph.js')
LIBRARY_ASSETS = ('handbook.css', 'handbook-nav.css', 'kb.css', 'kb.js', *GRAPH_ASSETS)
REQUIRED={'date','type','title'}
TYPES={'daily','weekly','last10','last30','top30','working'}
LABELS={'daily':'Суточный выпуск','weekly':'Недельный выпуск','last10':'10 суток','last30':'30 суток','top30':'Топ-подборка','working':'Рабочая подборка'}
TYPE_ORDER={'weekly':5,'daily':4,'top30':3,'last10':2,'last30':1,'working':0}
SLUG=re.compile(r'(?:[a-z][a-z0-9]*-)?\d{4}-\d{2}-\d{2}-[a-z0-9-]+')
def releases():
    result=[];slugs=set()
    content = ROOT / 'content'
    for source in sorted(content.rglob('*.md')):
        raw=source.read_text()
        if not raw.startswith('---\n'):raise ValueError(f'{source.name}: missing metadata')
        try:header,body=raw[4:].split('\n---\n',1)
        except ValueError:raise ValueError(f'{source.name}: invalid metadata boundary')
        body=body.lstrip('\n')
        meta={}
        for line in header.splitlines():
            key,separator,value=line.partition(': ')
            if not separator or not key or not value or key in meta:raise ValueError(f'{source.name}: invalid metadata')
            meta[key]=value
        if REQUIRED-meta.keys():raise ValueError(f'{source.name}: missing {sorted(REQUIRED-meta.keys())}')
        if meta['type'] not in TYPES:raise ValueError(f'{source.name}: invalid type')
        if 'format' in meta and (meta['format']!='compact' or meta['type']!='daily'):raise ValueError(f'{source.name}: invalid format (compact requires daily)')
        try:edition_date = date.fromisoformat(meta['date'])
        except ValueError:raise ValueError(f'{source.name}: invalid date')
        month_dir = content / f'{edition_date.year:04d}' / f'{edition_date.month:02d}'
        if source.parent not in (content, month_dir):
            raise ValueError(f'{source.relative_to(content)}: expected directory {month_dir.relative_to(content)}')
        if 'count' in meta and (not meta['count'].isdigit() or int(meta['count'])<1):raise ValueError(f'{source.name}: invalid count')
        if 'navigation' in meta and meta['navigation']!='top':raise ValueError(f'{source.name}: invalid navigation')
        if 'toc' in meta and meta['toc'] not in ('plain','sections'):raise ValueError(f'{source.name}: invalid toc')
        if 'finding_ids' in meta:
            if meta.get('format') != 'compact':
                raise ValueError(f'{source.name}: invalid compact finding IDs')
            meta['finding_ids'] = parse_finding_ids(meta['finding_ids'])
        if 'legacy_heading_map' in meta:
            if meta.get('format')!='compact':raise ValueError('legacy heading map requires compact format')
            pairs=meta['legacy_heading_map'].split(',')
            if any(not re.fullmatch(r'section-[1-9][0-9]*=(?:finding-[1-9][0-9]*|compact-section-[1-9][0-9]*|main)',pair) for pair in pairs):raise ValueError('invalid legacy heading map')
            mapping=dict(pair.split('=') for pair in pairs)
            if len(mapping)!=len(pairs):raise ValueError('duplicate legacy heading IDs')
            meta['legacy_heading_map']=mapping
        if 'reserved_heading_ids' in meta:
            if not re.fullmatch(r'[1-9]\d*(?:,[1-9]\d*)*',meta['reserved_heading_ids']):raise ValueError('invalid reserved heading IDs')
            meta['reserved_heading_ids']=tuple(map(int,meta['reserved_heading_ids'].split(',')))
            if tuple(sorted(set(meta['reserved_heading_ids'])))!=meta['reserved_heading_ids']:raise ValueError('reserved heading IDs must be unique and sorted')
        if 'heading_ids' in meta:
            if meta.get('format') == 'compact':
                raise ValueError('explicit heading IDs require a standard edition')
            if not re.fullmatch(r'[1-9]\d*(?:,[1-9]\d*)*', meta['heading_ids']):
                raise ValueError('invalid heading IDs')
            ids = tuple(map(int, meta['heading_ids'].split(',')))
            headings = re.findall(r'^#{2,3} ', body, re.M)
            if len(ids) != len(headings) or len(set(ids)) != len(ids):
                raise ValueError('expected one unique ID per heading')
            if set(ids).intersection(meta.get('reserved_heading_ids', ())):
                raise ValueError('heading IDs must differ from reserved heading IDs')
            meta['heading_ids'] = ids
        slug=source.stem
        if not SLUG.fullmatch(slug) or slug in slugs:raise ValueError(f'{source.name}: invalid or duplicate slug')
        slugs.add(slug)
        if not body.startswith('# ') or body.splitlines()[0][2:]!=meta['title']:raise ValueError(f'{source.name}: title differs from body')
        meta.update({'slug':slug,'file':source.name,'body':body,'count':int(meta['count']) if 'count' in meta else None})
        topics = compact_outline(body, meta.get('finding_ids'))['topics'] if meta.get('format') == 'compact' else []
        meta['sources_by_anchor'] = supporting_links(meta, topics)
        if meta.get('format') == 'compact' and meta['count'] is None:
            meta['count'] = len(topics)
        meta.setdefault('label',LABELS[meta['type']])
        meta.setdefault('subtitle','Редакционный выпуск со ссылками на источники и существенными ограничениями.')
        meta.setdefault('window',meta['date'])
        for key in ('details','shorts','sections'):
            if key in meta:
                if not meta[key].isdigit():raise ValueError(f'{source.name}: invalid {key}')
                meta[key]=int(meta[key])
        result.append(meta)
    aliases=set()
    for item in result:
        alias=item.get('redirect_from')
        if alias is not None:
            if not SLUG.fullmatch(alias) or alias in slugs or alias in aliases:raise ValueError('invalid or colliding redirect alias')
            aliases.add(alias)
    if not result:raise ValueError('No releases')
    def release_order(item):
        primary_weekly = item['type'] == 'weekly' and item['slug'] == f"{item['date']}-weekly"
        return item['date'], TYPE_ORDER[item['type']], primary_weekly, item['slug']

    return sorted(result, key=release_order, reverse=True)
EDITIONS=releases()

def inline(text):
    out=[];pos=0
    for m in TOKEN.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        if m.group(1) is not None:out.append('<code>'+html.escape(m.group(1))+'</code>')
        elif m.group(2) is not None:
            url=m.group(3)
            if urlsplit(url).scheme not in ('http','https'):raise ValueError('Only public HTTP links allowed in edition content')
            out.append('<a href="'+html.escape(url,quote=True)+'">'+inline(m.group(2))+'</a>')
        else:out.append('<strong>'+inline(m.group(4))+'</strong>')
        pos=m.end()
    return ''.join(out)+html.escape(text[pos:])
FIGURE=re.compile(r'!\[([^\]\n]+)\]\((assets/[a-z0-9][a-z0-9_-]*\.png)\)')
def figure_asset(url):
    source=ROOT/url
    if not source.is_file() or source.is_symlink() or source.resolve().parent!=(ROOT/'assets').resolve():
        raise ValueError('Figure must reference an existing local asset')
    with source.open("rb") as stream:header=stream.read(24)
    if header[:8]!=b"\x89PNG\r\n\x1a\n" or header[12:16]!=b"IHDR" or not all(int.from_bytes(header[n:n+4],"big")>0 for n in (16,20)):
        raise ValueError("Figure asset must be a PNG image")
    return source

def markdown(text,*,toc_sections=False,reserved_heading_ids=(),heading_ids=(),compact=False,legacy_heading_map=None,finding_ids=None,sources_by_anchor=None,block_anchors=(),tables=False):
    """Render paragraphs and numbered entries with indented continuation paragraphs."""
    # Older issues use unnumbered paragraphs and lists for individual articles.
    def block_id(kind, line):
        anchor = f'{kind}-{line + 1}'
        return f' id="{anchor}"' if anchor in block_anchors else ''

    compact_paragraphs=compact_outline(text, finding_ids)['paragraphs'] if compact else {}
    sources_by_anchor = sources_by_anchor or {}
    canonical = {alias: paragraph['anchor'] for paragraph in compact_paragraphs.values()
                 for alias in paragraph.get('aliases', ())}
    legacy_heading_map = {key: canonical.get(target, target)
                          for key, target in (legacy_heading_map or {}).items()}
    targets={'main'}|{paragraph['anchor'] for paragraph in compact_paragraphs.values()}
    if legacy_heading_map and (not compact or any(not re.fullmatch(r'section-[1-9][0-9]*',key) or target not in targets for key,target in legacy_heading_map.items())):
        raise ValueError('invalid or missing legacy heading target')
    aliases={}
    for key,target in legacy_heading_map.items():aliases.setdefault(target,[]).append('<span id="'+key+'"></span>')
    blocks=['<span id="section-'+str(n)+'"></span>' for n in reserved_heading_ids if 'section-'+str(n) not in legacy_heading_map]
    blocks.extend(aliases.get('main',()))
    reserved_heading_ids=set(reserved_heading_ids)|{int(key.split('-')[1]) for key in legacy_heading_map}
    assigned_headings = iter(heading_ids)
    toc=[];lines=text.splitlines();i=0;heading=0;emitted_targets={'main'}
    while i<len(lines):
        line=lines[i]
        if not line.strip():i+=1;continue
        if tables and line.startswith('|'):
            start = i
            while i < len(lines) and lines[i].startswith('|'):
                i += 1
            blocks.append(notes.table(lines[start:i], inline))
            continue
        if line.startswith('!['):
            image=FIGURE.fullmatch(line)
            if not image or i+1>=len(lines) or not lines[i+1].startswith('Подпись: '):
                raise ValueError('Figure requires a safe local asset, alt text and caption')
            alt,url=image.groups();figure_asset(url)
            caption=inline(lines[i+1][len('Подпись: '):])
            if not caption.strip():raise ValueError('Figure caption must not be empty')
            safe_url=html.escape(url,quote=True)
            blocks.append('<figure class="editorial-figure"><a href="'+safe_url+'"><img src="'+safe_url+'" alt="'+html.escape(alt,quote=True)+'" loading="lazy" decoding="async" style="max-width:100%;height:auto"></a><figcaption>'+caption+' <a class="full-image" href="'+safe_url+'">Открыть в полном размере</a></figcaption></figure>')
            i+=2;continue
        h=re.match(r'^(#{1,4}) (.+)',line)
        if h:
            i+=1
            if len(h[1])==1:continue
            if len(h[1])==4:
                blocks.append('<h4>'+inline(h[2])+'</h4>');continue
            heading+=1
            while heading in reserved_heading_ids:heading+=1
            number = next(assigned_headings) if heading_ids else heading
            anchor='section-'+str(number);title=h[2]
            if not toc_sections or len(h[1])==2:toc.append((anchor,title))
            blocks.append(f'<h{len(h[1])} id="{anchor}">'+inline(title)+f'</h{len(h[1])}>');continue
        li=re.match(r'^(\d+\.|-) (.+)',line)
        if li:
            tag='ul' if li[1]=='-' else 'ol'
            start = int(li[1][:-1]) if tag == 'ol' else 1
            blocks.append(f'<ol start="{start}">' if start != 1 else '<'+tag+'>')
            while i<len(lines):
                match=re.match(r'^(\d+\.|-) (.+)',lines[i])
                if not match:break
                attributes = block_id('item', i)
                item=[match[2]];i+=1
                while i<len(lines):
                    if lines[i].startswith('    '):item.append(lines[i][4:]);i+=1
                    elif not lines[i].strip():
                        item.append('');i+=1
                    else:break
                paragraphs=re.split(r'\n\s*\n','\n'.join(item).strip())
                blocks.append('<li'+attributes+'>'+''.join('<p>'+inline(' '.join(x.splitlines()))+'</p>' for x in paragraphs if x.strip())+'</li>')
                if i>=len(lines) or not re.match(r'^(\d+\.|-) (.+)',lines[i]):break
            blocks.append('</'+tag+'>');continue
        attributes = block_id('para', i)
        para=[];paragraph_info=compact_paragraphs.get(i)
        while i<len(lines) and lines[i].strip() and not re.match(r'^(#{1,4} |\d+\. |- |!\[)',lines[i]):
            para.append(lines[i].strip());i+=1
        if paragraph_info:
            emitted_targets.add(paragraph_info['anchor'])
            blocks.extend(aliases.get(paragraph_info['anchor'],()))
            attributes=' id="'+paragraph_info['anchor']+'"'
        if paragraph_info and 'section' in paragraph_info:toc.append((paragraph_info['anchor'],paragraph_info['section']))
        old_ids = paragraph_info.get('aliases', ()) if paragraph_info else ()
        anchors = ''.join(f'<span id="{alias}"></span>' for alias in old_ids)
        blocks.append('<p'+attributes+'>'+anchors+inline(' '.join(para))+'</p>')
        if paragraph_info and paragraph_info['anchor'] in sources_by_anchor:
            blocks.append(render_sources(sources_by_anchor[paragraph_info['anchor']], inline))
    if set(legacy_heading_map.values())-emitted_targets:raise ValueError('legacy heading target was not rendered')
    return '\n'.join(blocks),toc

def frame(title,description,body,path):
    prefix = '../' * path.count('/')
    def asset(name):
        version = sha256((ROOT / 'assets' / name).read_bytes()).hexdigest()[:12]
        url = f'{prefix}assets/{name}?v={version}'
        if name.endswith('.js'):
            return f'<script defer src="{url}"></script>'
        return f'<link rel="stylesheet" href="{url}">'

    head = (
        '<!doctype html>\n<html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{html.escape(title)} · Практики ИИ</title>'
        f'<meta name="description" content="{html.escape(description)}">'
        '<meta name="color-scheme" content="light"><meta property="og:type" content="article">'
        '<meta property="og:locale" content="ru_RU">'
        f'<meta property="og:title" content="{html.escape(title)}">'
        f'<meta property="og:description" content="{html.escape(description)}">'
        f'<meta property="og:url" content="{BASE}{path}"><link rel="canonical" href="{BASE}{path}">'
        f'<link rel="icon" type="image/png" sizes="16x16" href="{BASE}assets/favicon-16.png">'
        f'<link rel="icon" type="image/png" sizes="32x32" href="{BASE}assets/favicon-32.png">'
    )
    if path == HARNESS_PATH:
        return head + asset('handbook-nav.css') + body
    resources = asset('style.css')
    if path == comparison.PATH:
        resources += ''.join(asset(name) for name in comparison.ASSETS)
    elif path.startswith('notes/'):
        resources += notes.HEAD
    elif path.startswith(HANDBOOK):
        resources += asset('handbook.css') + asset('handbook-nav.css')
    elif path == GRAPH:
        resources += ''.join(asset(name) for name in GRAPH_ASSETS)
    elif path.startswith(KNOWLEDGE):
        resources += asset('kb.css')
        if path == KNOWLEDGE:
            resources += asset('kb.js')
    navigation = ''
    if HANDBOOK_PATHS:
        for target, label in ((HANDBOOK, 'Handbook'), (KNOWLEDGE, 'Knowledge Base')):
            active = ' aria-current="page"' if path == target else ''
            navigation += f'<a href="{prefix}{target}"{active}>{label}</a>'
    return (
        f'{head}{resources}</head><body><a class="skip" href="#main">Перейти к содержанию</a>'
        f'<header class="masthead"><a class="brand" href="{prefix}index.html">Практики <span>ИИ</span></a>'
        f'<nav aria-label="Главная навигация"><a href="{prefix}archive.html">Выпуски</a>{navigation}'
        '<a href="https://github.com/oleshiy/ai-practice-digest">GitHub</a></nav></header>'
        f'{body}<footer><a href="{prefix}index.html">Практики ИИ</a>'
        '<p>Опыт компаний, исследования и ограничения. Пересказы со ссылками на источники.</p>'
        f'<a href="{prefix}archive.html">Все выпуски →</a></footer></body></html>\n')


def library_pages(nodes):
    yield from handbook_pages(ROOT, markdown, plain_inline, nodes)
    yield from knowledge_pages(nodes)
    yield graph_page(nodes)


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT/'assets').mkdir(parents=True)
    shutil.copyfile(ROOT/'assets/style.css',OUT/'assets/style.css')
    shutil.copyfile(ROOT/'assets/favicon-32.png',OUT/'assets/favicon-32.png')
    shutil.copyfile(ROOT/'assets/favicon-16.png',OUT/'assets/favicon-16.png')
    block_anchors = {}
    if HANDBOOK_PATHS:
        for name in LIBRARY_ASSETS:
            source = ROOT / 'assets' / name
            if source.is_symlink() or not source.is_file():
                raise ValueError(f'Expected a local asset: {name}')
            shutil.copyfile(source, OUT / 'assets' / name)
        nodes = load_nodes(ROOT, EDITIONS)
        for node in nodes.values():
            page, _, anchor = node.get('url', '').partition('#')
            if anchor.startswith(('item-', 'para-')):
                block_anchors.setdefault(page, set()).add(anchor)
        (OUT / KNOWLEDGE).mkdir()
        (OUT / KNOWLEDGE / 'catalog.json').write_text(catalog_json(nodes), encoding='utf-8')
        for path, title, description, body in library_pages(nodes):
            if not re.fullmatch(r'(?:handbook|knowledge-base)/(?:[a-z0-9-]+/)*', path):
                raise ValueError(f'Invalid page path: {path}')
            folder = OUT / path
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / 'index.html').open('x') as output:
                output.write(frame(title, description, body, path))
    if COMPARE_PATH in HANDBOOK_PATHS:
        source = ROOT / COMPARE_SOURCE
        if source.is_symlink() or not source.is_file():
            raise ValueError('Expected a local HarnessTax comparison')
        (OUT / COMPARE_PATH).mkdir()
        shutil.copyfile(source, OUT / COMPARE_PATH / 'index.html')
    for edition in EDITIONS:
        for line in edition['body'].splitlines():
            image=FIGURE.fullmatch(line)
            if image:
                source=figure_asset(image[2]);shutil.copyfile(source,OUT/image[2])
    for path, title, body in notes.pages(ROOT, markdown):
        folder = OUT / path
        folder.mkdir(parents=True)
        (folder / 'index.html').write_text(frame(title, title, body, path), encoding='utf-8')
    for filename, title, body in calendar_pages(EDITIONS):
        canonical = '' if filename == 'index.html' else filename
        description = ('Русские дайджесты о применении искусственного интеллекта.'
                       if filename == 'index.html' else 'Архив выпусков «Практики ИИ».')
        (OUT / filename).write_text(frame(title, description, body, canonical))
    for e in EDITIONS:
        content,toc=markdown(e['body'],toc_sections=e.get('toc')=='sections',reserved_heading_ids=e.get('reserved_heading_ids',()),heading_ids=e.get('heading_ids',()),compact=e.get('format')=='compact',legacy_heading_map=e.get('legacy_heading_map'),finding_ids=e.get('finding_ids'),sources_by_anchor=e.get('sources_by_anchor'),
                             block_anchors=block_anchors.get(e['slug']+'.html', ()))
        contents='<details open><summary>В этом выпуске</summary><ol>'+''.join('<li><a href="#'+a+'">'+html.escape(plain_inline(t) if e.get('toc') in ('plain','sections') else t)+'</a></li>' for a,t in toc)+'</ol></details>'
        heading=e['title']
        article='<article class="prose">'+content+'</article>'
        navigation='<aside class="toc" aria-label="Оглавление">'+contents+'</aside>'
        navigation_top=e.get('navigation')=='top'
        layout_class='read-layout navigation-top' if navigation_top else 'read-layout'
        reading=navigation+article if navigation_top else article+navigation
        working_label='<p class="eyebrow">Рабочая подборка</p>' if e['type']=='working' else ''
        body='<main id="main"><header class="article-head">'+working_label+'<h1>'+html.escape(heading)+'</h1></header><div class="'+layout_class+'">'+reading+'</div><div class="after-reading"><a href="archive.html">Другие выпуски →</a><a href="#main">К началу ↑</a></div></main>'
        (OUT/(e['slug']+'.html')).write_text(frame(e['title'],e['subtitle'],body,e['slug']+'.html'))
        if e.get('redirect_from'):
            target=e['slug']+'.html'
            alias_body='<main id="main"><h1>Выпуск переехал</h1><p><a href="'+target+'">Открыть выпуск</a></p></main>'
            redirect=frame(e['title'],e['subtitle'],alias_body,target)
            redirect=redirect.replace('</head>','<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url='+target+'"><script>location.replace('+json.dumps(target)+'+location.search+location.hash)</script></head>')
            (OUT/(e['redirect_from']+'.html')).write_text(redirect)
    if any(e['slug'] == comparison.ORIGINAL for e in EDITIONS):
        folder = OUT / comparison.PATH
        folder.mkdir(parents=True)
        for name in comparison.ASSETS:
            shutil.copyfile(ROOT / 'assets' / name, OUT / 'assets' / name)
        (folder / 'index.html').write_text(frame(*comparison.page(ROOT, inline), comparison.PATH))
    (OUT/'.nojekyll').write_text('')
    (OUT/'404.html').write_text(frame('Страница не найдена','Вернитесь к выпускам.', '<main id="main" class="home"><h1>Такой страницы нет</h1><p><a href="archive.html">Открыть архив выпусков</a></p></main>','404.html'))
    print('Built',len(EDITIONS),'editions and home/archive into _site')
