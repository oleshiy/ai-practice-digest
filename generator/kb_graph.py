"""One local, navigable view of the public Knowledge Base."""
from html import escape
import json

from .knowledge import KINDS


def graph_page(nodes):
    title = 'Граф связей'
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
<nav class="kg-nav" aria-label="Каталог и архив">
  <a class="back" href="../">← Knowledge Base</a>
  <a href="../../archive.html">Архив выпусков</a>
</nav>
<div class="kg-top">
  <h1>{title}</h1>
  <div id="kg-search" class="kg-search" hidden>
    <select id="kg-scope" aria-label="Тип узла для поиска" aria-controls="kg-options"></select>
    <input id="kg-query" type="search" aria-label="Найти узел" autocomplete="off"
           placeholder="Название, дата или домен" aria-controls="kg-options">
    <div id="kg-options" class="kg-options" hidden></div>
  </div>
</div>
<div id="kg-app" hidden>
  <div class="kg-tools">
    <nav id="kg-trail" aria-label="Примеры и недавние узлы"></nav>
    <button type="button" id="kg-toggle" aria-expanded="false" aria-controls="kg-connection">Найти связь</button>
  </div>
  <section id="kg-connection" hidden aria-label="Поиск кратчайшей цепочки">
    <div class="kg-top">
      <label for="kg-end">Связь с узлом «<strong id="kg-origin"></strong>»</label>
      <div id="kg-target" class="kg-search">
        <input id="kg-end" type="search" autocomplete="off" placeholder="Выберите второй узел"
               aria-label="Второй узел" aria-controls="kg-matches">
        <div id="kg-matches" class="kg-options" hidden></div>
      </div>
    </div>
    <div id="kg-path" tabindex="-1" aria-live="polite"></div>
  </section>
  <div class="kg-layout">
    <section class="kg-board" aria-label="Прямые связи узла">
      <div class="kg-bar">
        <select id="kg-kind" aria-label="Тип соседних узлов"></select>
        <input id="kg-near" type="search" aria-label="Найти среди соседних узлов"
               placeholder="Поиск по связям" autocomplete="off" aria-controls="kg-map kg-edges" hidden>
        <div class="kg-zoom">
          <button type="button" id="kg-minus" aria-label="Уменьшить масштаб">−</button>
          <button type="button" id="kg-fit" aria-label="Вернуть исходный масштаб">100%</button>
          <button type="button" id="kg-plus" aria-label="Увеличить масштаб">+</button>
        </div>
      </div>
      <div id="kg-view" tabindex="0" role="group" aria-label="Граф связей. Стрелки клавиатуры перемещают увеличенную схему">
        <div id="kg-canvas">
          <svg id="kg-lines" aria-hidden="true">
            <defs><marker id="kg-arrow" viewBox="0 0 10 10" refX="10" refY="5"
                          markerWidth="7" markerHeight="7" orient="auto-start-reverse">
              <path d="M0 0L10 5L0 10Z" fill="currentColor"/>
            </marker></defs>
            <g></g>
          </svg>
          <div id="kg-map"></div>
        </div>
      </div>
      <div class="kg-bar">
        <span class="kg-key">→ Направление связи</span>
        <div class="kg-pages">
          <button type="button" id="kg-prev" aria-label="Предыдущие связи">‹</button>
          <span id="kg-count" aria-live="polite"></span>
          <button type="button" id="kg-next" aria-label="Следующие связи">›</button>
        </div>
      </div>
    </section>
    <aside id="kg-detail" aria-live="polite" aria-label="Выбранный узел"></aside>
  </div>
  <section class="kg-list" aria-labelledby="kg-heading">
    <h2 id="kg-heading">Связи на схеме</h2>
    <ul id="kg-edges"></ul>
  </section>
</div>
<noscript><div id="kg-index"><p>{description}</p>{index}</div></noscript>
<script id="kg-data" type="application/json">{data}</script>
</main>'''
    return 'knowledge-base/graph/', title, description, body
