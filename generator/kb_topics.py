"""Conservative topic and mention links from published story text only."""
import re


def _terms(pattern):
    return re.compile(r'(?<!\w)(?:' + pattern + r')(?!\w)', re.I)


# Each rule names a specific practice. Broad words like "агент", "данные",
# "решение", "тест" or "память" alone say too little about the subject.
_TOPICS = {
    'open-models': _terms(
        r'открыт\w+ (?:[\da-z.]+-)?(?:решающ\w+ |речев\w+ |и закрыт\w+ )?(?:весами|модел\w*)|'
        r'откры\w* (?:код и |базовые )?веса|open[- ]weights?|'
        r'(?:вылож\w*|опубликов\w*|доступн\w*) веса|веса (?:доступны|под лицензией)'),
    'model-selection': _terms(
        r'дообуч\w+|fine[- ]?tun\w*|lora|дистилляци\w+|'
        r'(?:выбор\w*|выбир\w+|выбра(?:л\w*|ть)|подбор\w*|маршрутиз\w+) (?:между )?модел\w+|'
        r'(?:распредел\w+|маршрутиз\w+) \w+ между моделями'),
    'decision-models': _terms(
        r'модел\w+ (?:для |принятия )?решений|решающ\w+ модел\w+|decision models?|decision-модел\w+|jev|'
        r'(?:gemini|nemotron 3\.5|lingdt|microsoft|intern|startlux)[ -]decision|'
        r'decision (?:bench|index|3\.0)|aixdecision[ -]4b|pplx-decider|strands decider|'
        r'clef 2|palmyra signal|d1-ultra|decisions api'),
    'data': _terms(
        r'датасет\w*|datasets?|разметк\w+ (?:данн\w+|пример\w*|диалог\w*|отзыв\w*)|'
        r'(?:обучающ\w+|синтетическ\w+|размеченн\w+) (?:данн\w+|пример\w*|таблиц\w*)|'
        r'данн\w+ для (?:до)?обучения|набор\w* данных|обучающ\w+ выборк\w+|'
        r'расч[её]т\w* признаков|(?:описани\w+|данн\w+) на отдельной выборке|подготовк\w+ данных'),
    'agent-runtime': _terms(
        r'агентн\w+ сред\w+|сред\w+ (?:исполнения|выполнения) агент\w*|agent runtime|'
        r'субагент\w*|подагент\w*|мультиагент\w+|оркестр\w+ агент\w*|'
        r'(?:координаци\w+|совместн\w+ работ\w+|команд\w+|групп\w+) агентов|'
        r'постоянно работающ\w+ агент\w*|фонов\w+ (?:агент\w*|поручени\w+)|agent team|'
        r'движ\w+ agentforce|долгоживущ\w+ агент\w*|persistent mode|'
        r'(?:работ\w+|действи\w+) агент\w* после сбоя|исполн\w+ код агент\w+'),
    # A test driver, a command shell and a server shell are not agent harnesses.
    'harness': _terms(
        r'harnesstax|frontierharness|harnesspro|srharness|metaharness|harness engineering|'
        r'(?:strands|agent|оркестрированн\w+|встроить \w+ в) harness|'
        r'агентн\w+ (?:оболоч\w+|обвязк\w+|харнесс?\w*|harness)|'
        r'(?:оболоч\w+|обвяз(?:к\w+|ок)|harness) (?:кодов\w+ |программирующ\w+ |ии-)?агент(?:а|ов|у)|'
        r'(?:обвязк\w+|оболоч\w+) (?:memento|deep agents|lingcode|aifx|для автономной разработки)|'
        r'обвязк\w+ — (?:программа|инструменты и правила) вокруг модели|'
        r'(?:программн\w+ (?:сред\w+|окружени\w+) |управляющ\w+ код\w* )(?:ии-)?агента|'
        r'(?:измерен|сравнили) harness|состав оболочки [^.]{0,40}моделью|'
        r'(?:изменени\w+|правок) обвязки|обвязк\w+ для [^.]{0,40}: агент\w*|'
        r'(?<!жизненного )цикл\w* (?:работы )?агента|разных harness|настраивать harness'),
    # Match reusable instructions, not skills of employees, models or robots.
    'skills': _terms(
        r'agent skills?|skill\.md|superpowers|skillevaluator|roboskill|скилл?\w*|'
        r'изменени\w+ в (?:своих )?skills|(?:переделал\w*|загружа\w+|выда[её]т) (?:публичный )?(?:skill|навык)|'
        r'навык\w* (?:проходит проверку|приходят автоматически|обрастают .{0,15}исправлениями)|'
        r'агентн\w+ skills?|\.github/skills|skills?, пакеты|skill для|'
        r'навык\w* (?:лежат в реестре|загружа\w*|открыт в репозитории)|'
        r'(?:skills?|навык\w*) (?:для )?(?:кодовых |ии-)?(?:агент(?:а|ов)|claude|codex|copilot)|'
        r'агентн\w+ навык\w*|(?:библиотек\w+|каталог\w*|реестр\w*|верси\w+|загрузк\w+|'
        r'маршрутизаци\w+|файл\w*|индекс\w*|репозитори\w+) (?:навык\w*|skills)|'
        r'навык\w* (?:— |как )?(?:инструкци\w+|/\w+|prepare-pr|shop\.md)|'
        r'навык\w* (?:объединяют инструкции|обновляются автоматически|загружают|через протокол)|'
        r'(?:skill|skills|навык\w*)[ ,]+— (?:папк\w+|(?:повторно используемые |сохранённые )?инструкци\w+)|'
        r'(?:переиспользуем\w+|подгружаем\w+|повторно используем\w+|проектн\w+) навык\w*|'
        r'(?:процесс|инструкци\w+) [^.]{0,50}(?:как|в) (?:один )?навык\w*'),
    'mcp': _terms(
        r'(?:доступ|приложени\w+|анализ данных|инструмент\w+) (?:через|по) mcp|'
        r'model context protocol|mcp[- ](?:server\w*|gateway|сервер\w*|шлюз\w*|прокси|подключени\w+|'
        r'коннектор\w*|сесси\w+|задач\w+)|mcp-(?:инструмент\w*|сервис\w*|агент\w*)|'
        r'(?:сервер\w*|шлюз\w*|протокол\w*|реестр\w*|поддержк\w+|интеграци\w+|инструмент\w*) mcp|'
        r'(?:playwright|puppeteer|observability|atlassian) mcp|mcp (?:и|против|vs) (?:cli|a2a|rest)'),
    'tools-and-skills': _terms(
        r'tool calling|'
        r'(?:вызов\w*|выбор\w*|поиск\w*|описани\w+|каталог\w*|подбор\w*) инструмент\w*|'
        r'(?:вызыва\w+|вызвал\w*|вызвать|выбира\w+) инструмент\w*'),
    'context-and-memory': _terms(
        r'rag|семантическ\w+ поиск\w*|поиск\w* по смыслу|окн\w+ контекст\w+|'
        r'(?:сжати\w+|управлени\w+|переполнени\w+|сокращени\w+) контекст\w+|'
        r'(?:длинн\w+|общ\w+|отдельн\w+) контекст\w*|контекстн\w+ окн\w+|'
        r'контекст\w* (?:до |на |в )?(?:\d+|миллион) [^.]{0,20}токен\w*|'
        r'(?:долгосрочн\w+|долговременн\w+|постоянн\w+) памят\w+|'
        r'памят\w+ (?:для )?(?:кодовых |ии-)?агент\w*|agent memory|'
        r'синхронизаци\w+ памяти|памят\w+ (?:claude code|codex)|переносим\w+ контекст\w*'),
    'infrastructure': _terms(
        r'инференс\w*|model serving|gpu-уз\w+|mlperf|tensorrt[- ]llm|kv[- ](?:cache|к[эе]ш\w*)|'
        r'пропускн\w+ способност\w+|(?:запрос\w*|токен\w*) в секунду|'
        r'вычислени\w+ (?:идут )?на устройстве|загрузк\w+ gpu|кластер\w* gpu|'
        r'git-хостинг для агент\w+|автоскейл\w+|телеметри\w+ gpu|видеопамят\w+'),
    'observability': _terms(
        r'трассиров\w+|трасс[аыуе]|трасс(?:ам|ами|ах)|opentelemetry|'
        r'наблюдаемост\w*|observability|tracing|журнал\w* (?:запросов|вызовов|действий)|'
        r'диагностик\w+ сбоев|поиск\w* по журналам|лог\w* на s3|телеметри\w+ gpu|'
        r'(?:разбор\w*|расслед\w+) инцидент\w*|запис\w+ запрос\w* к модел\w+'),
    'security': _terms(
        r'уязвимост\w*|кибер\w+|безопасност\w*|утечк\w+|конфиденциальност\w*|'
        r'фишинг\w*|вредоносн\w+|атак[аиуеой]+|эксплойт\w*|шифровани\w+|'
        r'права доступа|контрол\w+ (?:над )?доступ\w*|(?:личн\w+|персональн\w+) данн\w+|'
        r'постквантов\w+|бэкдор\w*|краж\w+ токенов|взлом\w*|приложени\w+ для слежки|'
        r'prompt injection|инъекци\w+ (?:в )?промпт\w*|ai guard'),
    'agent-security-identity': _terms(
        r'(?:прав[ао]|доступ(?:а|ом)?|полномочи\w+|изоляци\w+|идентичност\w+|идентификаци\w+|'
        r'аутентификаци\w+|авторизаци\w+) (?:для )?(?:кодового |ии-|ai-)?агент(?:а|ов)|'
        r'агент\w* (?:в песочниц\w+|с правами|от имени)|'
        r'(?:действи\w+|запрос\w+) агент\w* .{0,55}(?:поручени\w+|намерени\w+|цел\w+)|'
        r'сверя\w+ права заказчика|провер\w+ издател\w+ агент\w*|'
        r'агент\w+ и провер\w+ их издател\w+|проверк\w+ действий (?:ии-)?агент\w+ по правилам'),
    'costs': _terms(
        r'(?:цен[аыуеой]+|стоимост\w+|расход\w*|затрат\w*) (?:на |одн\w+ |за )?'
        r'(?:запуск\w*|агент\w*|запрос\w*|токен\w*|решени\w+|задач\w+|диалог\w*|модел\w+|инференс\w*)|'
        r'за миллион (?:\w+ )?токен\w*|на (?:\d+|\d+,\d+) ?% меньше токенов|'
        r'задач\w+ .{0,40}стоил\w* \$\d+|задержк\w+ (?:ответа|модели|запроса)|'
        r'врем\w+ (?:до )?первого токена|экономит \$\d+|расч[её]т\w* стоимости'),
    'evaluation': _terms(
        r'evals?|autorater|модел\w+-суд\w+|оценщик\w*|llm[- ](?:судь\w+|as[- ]a[- ]judge)|'
        r'(?:критери\w+|метрик\w+|оценк\w+|проверк\w+|проверять) (?:успеха|качества|качество)|'
        r'(?:оценк\w+|оценив\w+|тест\w*) (?:голосовых |ии-)?агент\w*|'
        r'эталонн\w+ ответ\w*|ложн\w+ срабатывани\w+|слеп\w+ тест\w*'),
    'benchmarks': _terms(
        r'бенчмарк\w*|benchmarks?|[a-z0-9-]*bench|mlperf|'
        r'swe[- ]bench|terminal[- ]bench|linuxarena|frontiercode'),
    'software-development': _terms(
        r'кодов\w+ агент\w*|агент\w* (?:для )?(?:программирования|разработки)|перепис\w+ фреймворк|'
        r'агент\w*-программист\w*|sdlc|code review|pull requests?|'
        r'(?:ревью|изменени\w+|проверк\w+|генераци\w+|анализ\w+|исправлени\w+|написани\w+) кода|'
        r'(?:пишет|написал\w*|генериру\w+|проверя\w+|исправля\w+) код|'
        r'разраб\w+ (?:(?-i:ПО)|приложени\w+)|регрессионн\w+ тест\w*|'
        r'запрос\w* на слияние|swe[- ]bench|agents\.md|'
        r'код\w* в репозитори\w+|пул-реквест\w*|ошиб\w+ в (?:исходном )?коде|ci/cd'),
    'adoption': _terms(
        r'внедр\w+ (?:генеративн\w+ |корпоративн\w+ )?(?:ии|ai|агент\w*|модел\w*)|'
        r'(?:использовани\w+|применени\w+) (?:chatgpt enterprise|ии в компани\w+)|'
        r'сотрудник\w* .{0,70}(?:с (?:помощью )?(?:claude|codex|ии)|использу\w+ (?:ии|агент\w*))|'
        r'сотрудник\w* .{0,50}внутренн\w+ приложени\w*|ai adoption|'
        r'дол\w+ сотрудник\w+ .{0,55}(?:ии|ai|claude|codex)|'
        r'корпоративн\w+ использовани\w+|внутренн\w+ (?:ии-)?платформ\w+ для сотрудник\w+'),
}

# These clues are more reliable in a headline than in a comparison in passing.
_HEADLINES = {
    'costs': _terms(r'стоимост\w+|расход\w*|дороже|дешевле|энергозатрат\w*|цен[аыуеой]+|экономи[яюи]'),
    'infrastructure': _terms(r'gpu|vllm|sglang|виртуальн\w+ машин\w+|ai gateway'),
    'tools-and-skills': _terms(r'инструмент\w* (?:для )?агент\w*|асинхронн\w+ инструмент\w*'),
    'mcp': _terms(r'mcp'),
    'skills': _terms(
        r'skills? с инструментами|ai-навык\w*|'
        r'(?:выпустил\w*|представил\w*|записыва\w+|импорт|извлека\w+) навык\w*|'
        r'агент\w+ с (?:внутренними )?навыками|(?:промпты и|память,|рабочие) навыки|'
        r'навык\w* (?:для внешних|в разных агентных|усиливают .{0,15}агента)'),
    'harness': _terms(
        r'deepseek harness|настройк\w+ harness|harness (?:для|почти|\d+\.\d+)|harness-zero|oo-harness|'
        r'harness²|обвязк\w+ (?:под задачу|мешают|deepseek)|сложн\w+ обвязк\w+|'
        r'(?:обучение|адаптер\w+|зависит от) обвязки|оболочек для m\d+'),
    'software-development': _terms(r'программировани\w+|ревью кода|кодинг\w*|правк\w+ кода|'
                                   r'исправлени\w+ в (?:коде|репозитори\w+)|pull[- ]request\w*'),
    'evaluation': _terms(r'в тестах (?:metr|модел\w+)|провер\w+ (?:ответ\w* модел\w+|ошибок codex)|'
                         r'сравнительн\w+ тест\w*|независим\w+ проверк\w+ (?:передовых )?модел\w+'),
}

# Only sections with a single unambiguous theme. Do not copy multi-topic
# headings, news priorities or adjacent practice sections to every story.
_SECTIONS = {
    'Безопасность': 'security',
    'Права и безопасность': 'security',
    'Безопасность: атаки, контроль и проверка настроек': 'security',
    'Безопасность: исправления и границы доступа': 'security',
    'Безопасность и права агентов': 'security',
    'Кодовые агенты в разработке': 'software-development',
    'Качество агентов и экспертная оценка': 'evaluation',
    'Вычисления и обслуживание моделей': 'infrastructure',
    'Вычисления и общая инфраструктура': 'infrastructure',
    'Внедрение в компаниях': 'adoption',
    'Как команды внедряют агентов': 'adoption',
}

# An exact, versioned label is required even if a shorter alias would match
# several nodes. Do not equate GPT-6.1 Sol with GPT-6 Sol or Fable 5.2 with 5.
_ENTITIES = {
    **{name: _terms(name) for name in (
        'anthropic', 'openai', 'microsoft', 'langchain', 'google', 'cloudflare',
        'nvidia', 'arize', 'netflix', 'datadog', 'salesforce', 'braintrust', 'uber',
    )},
    'meta': _terms(r'(?-i:Meta|META)(?!-)'),
    'writer': _terms(r'(?-i:WRITER)'),
    'langsmith-engine': _terms(r'langsmith engine'),
    'ai-guard': _terms(r'ai guard'),
    'claude-code': _terms(r'claude[ -]code'),
    'codex': _terms(r'codex'),
    'swe': _terms(r'swe[- ]bench lite'),
    **{key: _terms(pattern + r'(?![.,]\d|-[a-z0-9])') for key, pattern in {
        'tb2': r'terminal[- ]bench v?2\.0',
        'tb4': r'terminal[- ]bench v?4\.0',
        'science': r'terminal[- ]bench[- ]science v?0\.1',
        'qwen-3-5-9b': r'qwen[ -]?3\.5[ -]9b',
        'microsoft-decision-1': r'microsoft[ -]decision[ -]1',
        'gemini-decision-2': r'gemini[ -]decision[ -]2',
        'clef-2': r'clef[ -]2',
        'nemotron-3-5-decision': r'nemotron[ -]3\.5[ -]decision',
        'palmyra-signal': r'palmyra[ -]signal',
        'decider-1-1-27b': r'(?:perplexity |pplx-)?decider[ -]v?1\.1[ -]27b',
        'd1-ultra': r'd1-ultra',
        'fable': r'fable[ -]5',
        'opus55': r'opus[ -]5\.5',
        'opus48': r'opus[ -]4\.8',
        'sonnet': r'sonnet[ -]4\.6',
        'haiku': r'haiku[ -]4\.5',
        'sol': r'gpt[ -]5\.6[ -]sol',
        'luna': r'gpt[ -]5\.6[ -]luna',
        'gpt-6-sol': r'gpt[ -]6[ -]sol',
        'gpt-6-luna': r'gpt[ -]6[ -]luna',
        'kimi': r'kimi[ -]k3',
    }.items()},
}


_PI = _terms(r'(?<!raspberry )pi(?! api|-)')
_PI_CONTEXT = _terms(r'агент\w*|harness|оболоч\w+|codex|opencode|claude code|openclaw|адаптер\w*')


def _normalize(value):
    plain = re.sub(r'https?://\S+', ' ', value, flags=re.I)
    return ' '.join(plain.split()).replace('‑', '-').replace('‐', '-')


def classify(title: str, text: str, section: str, urls: list[str]) -> list[list[str]]:
    """Return typed links, without inferring authorship or usage from a URL."""
    title = _normalize(title)
    story = title + '\n' + _normalize(text)
    topics = {key for key, rule in _TOPICS.items() if rule.search(story)}
    topics.update(key for key, rule in _HEADLINES.items() if rule.search(title))
    if section in _SECTIONS:
        topics.add(_SECTIONS[section])
    entities = {key for key, rule in _ENTITIES.items() if rule.search(story)}
    if _PI.search(story) and _PI_CONTEXT.search(story):
        entities.add('pi')
    if 'datadog' not in entities:
        entities.discard('ai-guard')
    if 'ai-guard' in entities:
        topics.add('agent-security-identity')
    return ([['Относится к теме', key] for key in sorted(topics)]
            + [['Упоминает', key] for key in sorted(entities)])
