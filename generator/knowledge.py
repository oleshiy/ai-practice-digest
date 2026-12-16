"""Public Handbook graph, including measurements from the published HarnessTax table."""
import json
import math
import re
from urllib.parse import urlsplit


KINDS = {
    'area': 'Предметная область', 'topic': 'Тема', 'task': 'Задача', 'chapter': 'Глава',
    'company': 'Компания', 'model': 'Модель', 'tool': 'Инструмент',
    'benchmark': 'Бенчмарк', 'study': 'Исследование', 'result': 'Результат',
    'metric': 'Метрика', 'case': 'Кейс', 'practice': 'Практика', 'source': 'Источник',
    'edition': 'Выпуск', 'finding': 'Сюжет', 'hypothesis': 'Гипотеза',
}
_SLUG = re.compile(r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*')
_PAPER = 'https://arxiv.org/html/2612.05657v1'
_HARNESS = 'handbook/harnesstax/'
_SCOPES = {
    'swe': 'Исправления кода в репозиториях.',
    'tb2': 'Выполнение задач в терминале.',
    'tb4': 'Работа в терминале на задачах, которые можно выполнить на CPU.',
    'science': 'Решение научных задач в терминале.',
}
_MODELS = ('fable', 'opus55', 'opus48', 'sonnet', 'haiku', 'sol', 'luna', 'kimi')
_SHELLS = ('claude-code', 'codex', 'pi')
_FEATURED_TOPIC = 'Ключевой материал по теме'


def feature_topic(nodes, node):
    """Choose the same reading for the Handbook and the topic card."""
    if node['kind'] == 'chapter':
        return next(key for _, key in node['links'] if nodes[key]['kind'] == 'topic')
    if node['kind'] == 'finding':
        return next((key for verb, key in node['links'] if verb == _FEATURED_TOPIC), None)


def _unique(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f'Duplicate key {key}')
        record[key] = value
    return record


def _read(path):
    if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError(f'Expected a local file: {path.name}')
    return path.read_text(encoding='utf-8')


def _text(value):
    return isinstance(value, str) and value.strip() and not re.search(r'[\x00-\x1f]', value)


def _url(value, *, archive=False):
    if not _text(value) or re.search(r'[\s\\<>"\x7f]', value):
        return False
    parsed = urlsplit(value)
    if parsed.scheme:
        schemes = ('https://', 'http://') if archive else ('https://',)
        return (value.startswith(schemes) and parsed.hostname and parsed.username is None
                and parsed.port != 0 and not parsed.netloc.endswith(':'))
    # Local paths start at the site root, including on GitHub project pages.
    # The site checker resolves each file and anchor after rendering.
    return re.fullmatch(r'(?:[a-z0-9_-]+/)*(?:[a-z0-9_-]+/|[a-z0-9_-]+\.html)'
                        r'(?:#[a-zA-Z0-9_./-]+)?', value)


def _normalize(node, *, archive=False):
    if not isinstance(node, dict):
        raise ValueError('Expected a node object')
    key = node.get('id')
    if not isinstance(key, str) or not _SLUG.fullmatch(key) or key == 'graph':
        raise ValueError(f'Invalid id: {key!r}')
    kind = node.get('kind')
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError(f'{key}: unknown kind')
    for field in ('title', 'summary'):
        if not _text(node.get(field)):
            raise ValueError(f'{key}: expected {field}')
        node[field] = node[field].strip()
    if 'url' in node and not _url(node['url'], archive=archive):
        raise ValueError(f'{key}: invalid URL')
    aliases = node.setdefault('aliases', [])
    if not isinstance(aliases, list) or not all(_text(item) for item in aliases):
        raise ValueError(f'{key}: expected aliases')
    node['aliases'] = list(dict.fromkeys(item.strip() for item in aliases))
    links = node.setdefault('links', [])
    if not isinstance(links, list):
        raise ValueError(f'{key}: expected links')
    for link in links:
        if (not isinstance(link, list) or len(link) != 2 or not _text(link[0])
                or not isinstance(link[1], str) or not _SLUG.fullmatch(link[1])):
            raise ValueError(f'{key}: invalid link')
        link[0] = link[0].strip()
    if len(set(map(tuple, links))) != len(links):
        raise ValueError(f'{key}: duplicate link')
    return node


def _catalog(root):
    folder = root / 'knowledge'
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Expected a local knowledge directory')
    for path in sorted(folder.glob('*.json')):
        records = json.loads(_read(path), object_pairs_hook=_unique)
        if not isinstance(records, list):
            raise ValueError(f'{path.name}: expected a JSON array')
        for node in records:
            if isinstance(node, dict) and node.keys() - {
                'id', 'kind', 'title', 'summary', 'url', 'aliases', 'links'
            }:
                raise ValueError(f'{path.name}: unexpected fields in {node.get("id")}')
            yield node


def load_nodes(root, editions=()):
    """Merge files before checking edges so links can cross files and form cycles."""
    nodes = {}

    def add(group, *, archive=False):
        for record in group:
            node = _normalize(record, archive=archive)
            key = node['id']
            if key in nodes:
                raise ValueError(f'Duplicate node: {key}')
            nodes[key] = node

    add(_catalog(root))
    add(_harness_nodes(root))
    if editions:
        from .kb_archive import archive_nodes
        add(archive_nodes(root, editions, nodes), archive=True)
    for key, node in nodes.items():
        featured = False
        for verb, target in node['links']:
            if target not in nodes or target == key:
                raise ValueError(f'{key}: invalid target {target}')
            if verb == _FEATURED_TOPIC:
                if featured or node['kind'] != 'finding' or nodes[target]['kind'] != 'topic':
                    raise ValueError(f'{key}: expected one featured topic for a digest story')
                featured = True
    return nodes


def _table(root):
    """Read the published data and labels without executing JavaScript."""
    html = _read(root / 'generator/harnesstax.html')
    match = re.search(r'^const db=(.+);$', html, re.M)
    if not match:
        raise ValueError('Missing HarnessTax dataset')
    db = json.loads(match[1], object_pairs_hook=_unique)

    def labels(name):
        block = re.search(rf'^const {name}=\{{([^{{}}]+)\}};$', html, re.M)
        if not block:
            raise ValueError(f'Missing HarnessTax {name}')
        return _unique(re.findall(r"'?([a-z0-9/-]+)'?:'([^']+)'", block[1]))

    benches, models, shells = labels('bench'), labels('model'), labels('shell')
    samples, warnings = labels('sample'), labels('warnings')
    if (benches.keys() != _SCOPES.keys() or samples.keys() != benches.keys()
            or set(models) != set(_MODELS) or tuple(shells) != ('all', *_SHELLS)):
        raise ValueError('Unexpected HarnessTax dimensions or shell order')
    expected = {f'{b}/{m}' for b in benches for m in models} - {'science/sonnet', 'science/haiku'}
    if (not isinstance(db, dict) or set(db) != expected or not warnings.keys() <= expected
            or len(warnings) != 5):
        raise ValueError('Unexpected HarnessTax coverage')
    for key, data in db.items():
        if (not isinstance(data, dict) or type(data.get('row')) is not int or data['row'] < 1
                or any(not isinstance(data.get(k), list) or len(data[k]) != 3 for k in ('s', 'c'))):
            raise ValueError(f'{key}: missing HarnessTax row or cells')
    if len({data['row'] for data in db.values()}) != len(db):
        raise ValueError('Duplicate HarnessTax row')
    return db, benches, models, shells, samples, warnings


def harness_hashes(root):
    """Dynamic routes without the leading #, including three-way comparisons."""
    db, _, _, shells, _, _ = _table(root)
    return {f'{key}/{shell}' for key in db for shell in shells}


def _version(bench, model, shell):
    # Same conditions as the version labels in harnesstax.html (table 40).
    if shell == 'claude-code':
        return '2.1.280' if bench == 'science' or model == 'opus55' else '2.1.224'
    if shell == 'pi':
        return '0.73.1' if bench == 'tb2' and model != 'opus55' else '0.85.1'
    return '0.146.0'


def _estimate(cell, maximum=math.inf):
    if (not isinstance(cell, list) or len(cell) != 3
            or not all(isinstance(s, str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', s) for s in cell)):
        raise ValueError('Invalid HarnessTax measurement')
    point, low, high = map(float, cell)
    if not low <= point <= high <= maximum or not math.isfinite(high):
        raise ValueError('Invalid HarnessTax interval')
    return point, [low, high]


def _model_summary(model, data):
    """Use table 17 directly. Ratios on shared tasks cannot be computed from table 7."""
    if model == 'kimi':
        return ('В HarnessTax модель запускали во всех трёх оболочках. Для Kimi K3 нет '
                'пары оболочек, которые обе работают с API модели без преобразования запросов.')
    pair, equivalent, ratio, low, high = data.get('pair', [])
    if not isinstance(pair, str) or not isinstance(equivalent, bool):
        raise ValueError(f'{model}: invalid HarnessTax comparison')
    _estimate([ratio, low, high])
    first, second = pair.split(' / ')
    ratio, low, high = (s.replace('.', ',') for s in (ratio, low, high))
    verdict = 'подтвердили' if equivalent else 'не подтвердили'
    summary = (f'На общих задачах SWE-bench Lite отношение средних цен запуска в {first} и {second} '
               f'составило {ratio}× (95%-й интервал {low}–{high}). Обе оболочки работают с API '
               f'модели без преобразования запросов. Авторы HarnessTax {verdict} эквивалентность '
               'долей успеха с допуском ±10 п. п.')
    if model in ('sonnet', 'haiku'):
        summary += ' На Terminal-Bench Science 0.1 эту модель не проверяли.'
    return summary


def _harness_nodes(root):
    db, benches, models, shells, samples, warnings = _table(root)
    yield dict(id='harnesstax', kind='study', title='HarnessTax', url=_HARNESS,
               summary='Мелисса Пан и коллеги сравнили цену и долю успешных запусков одной модели '
                       'в разных оболочках. В исследовании 7 092 запуска и 90 сочетаний модели, '
                       'оболочки и бенчмарка. Авторы сравнивают цены на общих задачах для пар '
                       'оболочек, которые работают с API модели без преобразования запросов.',
               links=[['Описано в', 'source-harnesstax'], ['Разобрано в главе', 'chapter-harnesstax'],
                      ['Относится к теме', 'costs'], ['Относится к теме', 'harness'],
                      *(['Использует', b] for b in benches)])
    yield dict(id='source-harnesstax', kind='source', title='HarnessTax · arXiv v1', url=_PAPER,
               summary='Статья от 3 декабря 2026 года. Таблицы 6 и 7 содержат доли успешных '
                       'запусков и средние цены, таблица 8 показывает влияние доступа к материалам '
                       'бенчмарка. В таблице 17 авторы проверяют эквивалентность долей успеха '
                       'с допуском ±10 п. п.')
    yield dict(id='run-cost', kind='metric', title='Средняя цена запуска', url=_PAPER + '#A2.T7',
               summary='Средние расходы на токены в долларах по запускам с данными о расходе. '
                       'В HarnessTax учитывают кеш и исключают расходы на виртуальную машину '
                       'и песочницу. Для оценки приводят 95%-й интервал по задачам.',
               links=[['Относится к теме', 'costs'], ['Используется в', 'harnesstax']])
    yield dict(id='run-success', kind='metric', title='Доля успешных запусков', url=_PAPER + '#A2.T6',
               summary='Процент запусков, в которых решение прошло проверку. На одной задаче '
                       'может быть несколько запусков. В HarnessTax приводят 95%-й интервал по задачам.',
               links=[['Используется в', 'harnesstax']])
    for b, title in benches.items():
        sample = samples[b]
        yield dict(id=b, kind='benchmark', title=title, url=_PAPER + '#A1.T5',
                   summary=f'{_SCOPES[b]} В HarnessTax — {sample[0].lower()}{sample[1:]}',
                   links=[['Входит в раздел', 'benchmarks']])
    for m, title in models.items():
        links = [['Участвует в', 'harnesstax']]
        if m != 'kimi':
            company = 'openai' if m in ('sol', 'luna') else 'anthropic'
            links.append(['Разработана компанией', company])
        yield dict(id=m, kind='model', title=title, links=links, url=f'{_HARNESS}#swe/{m}/all',
                   summary=_model_summary(m, db[f'swe/{m}']))
    for shell in _SHELLS:
        versions = sorted({_version(*key.split('/'), shell) for key in db})
        links = [['Участвует в', 'harnesstax'], ['Относится к теме', 'harness']]
        if shell != 'pi':
            links.append(['Разработана компанией', 'anthropic' if shell == 'claude-code' else 'openai'])
        yield dict(id=shell, kind='tool', title=shells[shell], links=links, url=_PAPER + '#A7.T40',
                   summary='Оболочка агента управляет инструкциями, инструментами и контекстом модели. '
                           f'В HarnessTax использовали {shells[shell]} {" и ".join(versions)}.')
    for key, data in db.items():
        b, m = key.split('/')
        for i, shell in enumerate(_SHELLS):
            cost, cost_ci = _estimate(data['c'][i])
            success, success_ci = _estimate(data['s'][i], 100)
            price = data['c'][i][0].replace('.', ',')
            rate = data['s'][i][0].replace('.', ',')
            summary = (f'В среднем на токены уходило {price} $ за запуск. Доля успешных запусков '
                       f'составила {rate} %. {samples[b]}')
            extra = {}
            if warnings.get(key, '').startswith(shells[shell] + ' '):
                extra['warning'] = warnings[key]
                summary += (' Если считать провалом запуски, в которых агент получил материалы '
                            f'бенчмарка, результат изменится. {warnings[key]}.')
            yield dict(id=f'ht-{b}-{m}-{shell}', kind='result',
                       title=f'{models[m]} · {shells[shell]} · {benches[b]}', summary=summary,
                       url=f'{_HARNESS}#{key}/{shell}', bench=b, model=m, shell=shell,
                       version=_version(b, m, shell), cost=cost, cost_ci=cost_ci,
                       success=success, success_ci=success_ci,
                       cost_url=f"{_PAPER}#A2.T7.2.{data['row']}",
                       success_url=f"{_PAPER}#A2.T6.2.{data['row']}",
                       links=[['Входит в исследование', 'harnesstax'], ['Получен для модели', m],
                              ['Получен в оболочке', shell], ['Получен на', b],
                              ['Показывает метрику', 'run-cost'], ['Показывает метрику', 'run-success'],
                              ['Опубликован в статье', 'source-harnesstax']], **extra)
