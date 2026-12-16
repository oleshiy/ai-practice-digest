"""One local, navigable view of the public Knowledge Base."""
from html import escape
import json

from .knowledge import KINDS


def graph_page(nodes):
    title = 'Граф связей'
    description = 'От глав Handbook к исследованиям, кейсам, измерениям и первоисточникам.'
    # The static index doubles as fragment targets and navigation without JavaScript.
    index = ''.join(
        f'<li id="{escape(key)}"><a href="../{escape(key)}/">{escape(node["title"])}</a>'
        f' · {escape(KINDS[node["kind"]])}</li>' for key, node in nodes.items()
    )
    fields = ('kind', 'title', 'summary', 'url', 'aliases', 'links')
    items = {key: {k: node[k] for k in fields if k in node} for key, node in nodes.items()}
    data = json.dumps({'kinds': KINDS, 'nodes': items}, ensure_ascii=False,
                      separators=(',', ':')).replace('<', r'\u003c')
    body = f'''<main id="main" class="kg">
<a class="back" href="../">← Knowledge Base</a>
<div class="kg-top">
  <h1>{title}</h1>
  <div id="kg-search" class="kg-search" hidden>
    <input id="kg-query" type="search" aria-label="Найти узел" autocomplete="off"
           placeholder="Найти узел по названию или типу" aria-controls="kg-options">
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
<div id="kg-index"><p>{description}</p><ul>{index}</ul></div>
<script id="kg-data" type="application/json">{data}</script>
</main>'''
    return 'knowledge-base/graph/', title, description, body
