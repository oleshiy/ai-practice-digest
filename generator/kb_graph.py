"""One local, navigable view of the public Knowledge Base."""
from html import escape
import json

from .knowledge import KINDS


def graph_page(nodes):
    title = 'Граф знаний'
    description = 'Связи выпусков и новостей с источниками, компаниями, исследованиями и главами Handbook.'
    # The static index doubles as fragment targets and navigation without JavaScript.
    groups = {}
    for key, node in nodes.items():
        groups.setdefault(node['kind'], []).append(
            f'<li id="{escape(key)}"><a href="../{escape(key)}/">{escape(node["title"])}</a></li>')
    index = ''.join(f'<h2>{escape(KINDS[kind])} · {len(rows)}</h2><ul>{"".join(rows)}</ul>'
                    for kind, rows in groups.items())
    fields = ('kind', 'title', 'summary', 'url', 'aliases', 'links', 'date', 'section', 'position')
    items = {key: {k: node[k] for k in fields if k in node} for key, node in nodes.items()}
    data = json.dumps({'kinds': KINDS, 'nodes': items}, ensure_ascii=False,
                      separators=(',', ':')).replace('<', r'\u003c')
    body = f'''<main id="main" class="kg">
<div class="kg-top">
  <h1>{title}</h1>
  <span id="kg-count" aria-live="polite"></span>
  <div id="kg-search" class="kg-search" hidden>
    <select id="kg-scope" aria-label="Тип узла для поиска" aria-controls="kg-options"></select>
    <input id="kg-query" type="search" aria-label="Найти узел" autocomplete="off"
           placeholder="Найти узел" title="Поиск по названию, дате или домену" aria-controls="kg-options">
    <div id="kg-options" class="kg-options" hidden></div>
  </div>
</div>
<div id="kg-app" hidden>
  <div class="kg-tools">
    <div class="kg-switch" role="group" aria-label="Режим карты">
      <button id="kg-global" aria-pressed="true">Вся база</button>
      <button id="kg-local" aria-pressed="false" aria-label="Окрестность">
        <span>Окрестность</span><span>Рядом</span>
      </button>
    </div>
    <select id="kg-depth" aria-label="Глубина окрестности" hidden>
      <option value="1">1 шаг</option><option value="2">2 шага</option><option value="3">3 шага</option>
    </select>
    <button id="kg-filters" aria-expanded="false" aria-controls="kg-filter-panel" aria-label="Фильтры" title="Фильтры">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h3m6 0h9M3 17h9m6 0h3"/><circle cx="9" cy="7" r="3"/><circle cx="15" cy="17" r="3"/></svg>
      <span>Фильтры</span>
    </button>
    <button id="kg-expand" aria-label="Развернуть карту" title="Развернуть карту" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5"/></svg>
    </button>
  </div>
  <div class="kg-frame">
    <aside id="kg-filter-panel" hidden aria-label="Фильтры карты">
      <div class="kg-line"><h2>Фильтры</h2><button id="kg-reset">Сбросить</button>
        <button id="kg-done" aria-label="Закрыть фильтры">×</button></div>
      <label class="kg-isolates"><input type="checkbox" id="kg-isolated"> Скрыть узлы без связей</label>
      <label for="kg-topic">Тема</label>
      <select id="kg-topic"><option value="">Все темы</option></select>
      <label for="kg-label">Вид связи</label>
      <input id="kg-find-label" type="search" aria-label="Найти вид связи" placeholder="Поиск по видам связи" autocomplete="off">
      <select id="kg-label"><option value="">Все связи</option></select>
      <label for="kg-period">Период публикации</label>
      <select id="kg-period">
        <option value="">За всё время</option><option value="7">Последние 7 дней</option>
        <option value="30">Последние 30 дней</option><option value="custom">Выбрать даты</option>
      </select>
      <p id="kg-window"></p>
      <div id="kg-dates" hidden>
        <label>С <input type="date" id="kg-from"></label>
        <label>По <input type="date" id="kg-to"></label>
      </div>
      <div class="kg-line"><h3>Типы узлов</h3><button id="kg-all">Выбрать все</button></div>
      <p>Если скрыть часть типов, у некоторых узлов исчезнут все видимые связи.</p>
      <div id="kg-kinds"></div>
    </aside>
    <section id="kg-view" aria-label="Интерактивная карта">
      <canvas id="kg-canvas" tabindex="0" aria-label="Карта знаний" aria-describedby="kg-help"></canvas>
      <div id="kg-tip" hidden></div>
      <div id="kg-empty" hidden><p>По этим фильтрам узлов нет.</p><button id="kg-clear">Сбросить фильтры</button></div>
      <div class="kg-zoom">
        <button id="kg-minus" aria-label="Уменьшить масштаб">−</button>
        <button id="kg-fit" aria-label="Вписать граф" title="Вписать граф">100%</button>
        <button id="kg-plus" aria-label="Увеличить масштаб">+</button>
      </div>
    </section>
    <aside id="kg-detail" hidden aria-label="Выбранный узел">
      <div class="kg-line"><span id="kg-type"></span>
        <button id="kg-close" aria-label="Закрыть карточку">×</button></div>
      <h2 tabindex="-1" id="kg-title"></h2>
      <div class="kg-actions">
        <button id="kg-focus">Окрестность</button>
        <button id="kg-toggle" aria-expanded="false" aria-controls="kg-connection">Найти связь</button>
      </div>
      <section id="kg-connection" hidden aria-label="Поиск кратчайшей цепочки">
        <div id="kg-target" class="kg-search">
          <input id="kg-end" type="search" autocomplete="off" placeholder="Выберите второй узел"
                 aria-label="Второй узел" aria-controls="kg-matches">
          <div id="kg-matches" class="kg-options" hidden></div>
        </div>
        <div id="kg-path" tabindex="-1" aria-live="polite"></div>
      </section>
      <div id="kg-info"></div>
      <h3 id="kg-heading">Все связи</h3>
      <div id="kg-narrow">
        <select id="kg-kind" aria-label="Тип соседних узлов"></select>
        <input id="kg-near" type="search" aria-label="Найти среди соседних узлов"
               placeholder="Поиск по связям" autocomplete="off" aria-controls="kg-edges">
      </div>
      <ul id="kg-edges"></ul>
    </aside>
  </div>
  <div class="kg-key">
    <div id="kg-legend"></div>
    <button id="kg-legend-all">Все типы</button>
    <span>Чем больше узел, тем больше связей</span>
  </div>
  <p id="kg-status" role="status" hidden></p>
  <details class="kg-guide"><summary>Управление картой</summary>
    <p id="kg-help">Перетаскивайте карту. Колесо мыши и жест двумя пальцами меняют масштаб.
    Нажмите на узел, чтобы открыть карточку, или дважды, чтобы изучить окрестность.
    Стрелки выбирают узел, Enter открывает его, Shift + Enter показывает окрестность.
    Клавиши + и − меняют масштаб, 0 вписывает граф в окно.</p>
    <p>Поиск и список связей охватывают всю базу. На карте выпуски и источники изначально скрыты.
    Выбранный узел и кратчайшая цепочка видны даже за пределами фильтров.</p>
  </details>
</div>
<nav class="kg-nav" aria-label="Каталог и архив">
  <a href="../">← Knowledge Base</a>
  <a href="../../archive.html">Архив выпусков</a>
</nav>
<noscript><div id="kg-index"><p>{description}</p>{index}</div></noscript>
<script id="kg-data" type="application/json">{data}</script>
</main>'''
    return 'knowledge-base/graph/', title, description, body
