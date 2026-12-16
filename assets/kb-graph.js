(() => {
  'use strict';
  const get = name => document.getElementById('kg-' + name);
  const main = document.querySelector('.kg'), canvas = get('canvas');
  if (!window.KBModel || !window.KBLayout || !window.KBView || !canvas.getContext('2d')) return;
  const {nodes, kinds} = JSON.parse(get('data').textContent);
  const ids = Object.keys(nodes);
  if (!ids.length) return;
  const model = KBModel(nodes, kinds), layout = KBLayout(nodes, model.edges);
  const {neighbors, totals, latest, defaultKinds} = model;
  const detail = get('detail'), filters = get('filter-panel'), depth = get('depth');
  const scope = get('scope'), kind = get('kind'), near = get('near');
  const dateLabel = date => date ? date.split('-').reverse().join('.') : '';
  const count = n => n.toLocaleString('ru');
  const external = url => /^https?:\/\//.test(url);
  const domain = node => node.kind === 'source' && external(node.url)
    ? new URL(node.url).hostname.replace(/^www\./, '') : '';
  const site = document.title;
  let current = null, local = false, recent = [], path = [], scene;

  function el(tag, text, cls) {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (cls) element.className = cls;
    return element;
  }
  function link(href, title) {
    const a = el('a', title);
    a.href = href;
    return a;
  }
  function badge(key, text = kinds[key]) {
    const mark = el('span', text, 'kg-type');
    mark.style.setProperty('--accent', KBView.colors[key]);
    return mark;
  }
  function type(id, label) {
    const node = nodes[id];
    return badge(node.kind, [kinds[node.kind], dateLabel(node.date), domain(node), label].filter(Boolean).join(' · '));
  }
  function expanded(name, open) {
    const button = get(name);
    button.setAttribute('aria-expanded', open);
    document.getElementById(button.getAttribute('aria-controls')).hidden = !open;
  }
  function status(text = '') {
    get('status').textContent = text;
    get('status').hidden = !text;
  }

  // Search and the textual list remain complete even when layers are hidden.
  function batch(container, entries, row) {
    container.replaceChildren();
    container.scrollTop = 0;
    let shown = 0;
    const more = el('button', '', 'kg-more');
    function append() {
      more.remove();
      for (const entry of entries.slice(shown, shown + 30)) {
        container.append(row(entry));
        shown++;
      }
      if (shown < entries.length) {
        more.textContent = 'Ещё · ' + shown + ' из ' + entries.length;
        container.append(more);
      }
    }
    more.onclick = () => {
      const last = more.previousElementSibling;
      append();
      const next = last.nextElementSibling;
      (next.querySelector('a') || next).focus();
    };
    append();
    if (!shown) container.append(el('p', 'Ничего не найдено'));
  }

  function bindSearch(box, target) {
    const query = box.querySelector('input'), options = box.querySelector('.kg-options');
    function search() {
      const suggest = !query.value.trim() && (target || !scope.value);
      const examples = new Set([...recent, latest, 'handbook', 'netflix', 'harnesstax']);
      const results = suggest ? [...examples].filter(id => neighbors.has(id) && id !== current)
        : model.search(query.value, target ? '' : scope.value, target ? current : '');
      options.hidden = false;
      batch(options, results, id => {
        const a = link('#' + (target ? current + '~' : '') + id, nodes[id].title);
        a.append(type(id, suggest && recent.includes(id) ? 'Недавние' : ''));
        return a;
      });
    }
    if (target) {
      query.addEventListener('focus', () => {
        detail.scrollTop += query.getBoundingClientRect().top - detail.getBoundingClientRect().top - 43;
      });
    }
    if (!target) scope.onchange = search;
    query.oninput = query.onfocus = search;
    box.onkeydown = event => {
      if (event.target === scope || options.hidden) return;
      if (event.key === 'Escape') {
        event.preventDefault();
        query.focus();
        options.hidden = true;
      } else if (event.key === 'Enter' && event.target === query) {
        options.querySelector('a')?.click();
      } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        if (event.key === 'ArrowDown') {
          (event.target === query ? options.querySelector('a') : event.target.nextElementSibling)?.focus();
        } else if (event.target !== query) (event.target.previousElementSibling || query).focus();
      }
    };
    function closeSearch(event) {
      if (!box.contains(event.target)) options.hidden = true;
    }
    document.addEventListener('focusin', closeSearch);
    document.addEventListener('pointerdown', closeSearch);
    options.onclick = event => {
      if (!event.target.closest('a')) return;
      query.value = '';
      if (!target) scope.value = '';
      options.hidden = true;
    };
  }
  const narrowSearch = matchMedia('(max-width: 450px)');
  const allTypes = () => narrowSearch.matches ? 'Все типы' : 'Все типы · ' + count(ids.length);
  scope.add(new Option(allTypes(), ''));
  narrowSearch.onchange = () => { scope.options[0].text = allTypes(); };
  const checkboxes = [];
  for (const key of new Set(['edition', 'source', 'finding', 'topic', ...totals.keys()])) {
    if (!totals.has(key)) continue;
    scope.add(new Option(kinds[key] + ' · ' + count(totals.get(key)), key));
    const label = el('label'), box = el('input');
    box.type = 'checkbox';
    box.value = key;
    box.checked = defaultKinds.includes(key);
    checkboxes.push(box);
    label.append(box, badge(key), el('small', count(totals.get(key))));
    get('kinds').append(label);
  }
  bindSearch(get('search'), false);
  bindSearch(get('target'), true);

  const topic = get('topic'), relation = get('label'), findLabel = get('find-label');
  const period = get('period'), from = get('from'), to = get('to');
  for (const id of model.topics) topic.add(new Option(nodes[id].title, id));
  const frequencies = new Map();
  for (const {label} of model.edges) frequencies.set(label, 1 + (frequencies.get(label) || 0));
  function labels() {
    const previous = relation.value;
    const q = findLabel.value.toLocaleLowerCase('ru').trim();
    const matches = model.labels.filter(label => label.toLocaleLowerCase('ru').includes(q));
    relation.length = 1;
    relation.options[0].text = q ? 'Найдено видов · ' + matches.length : 'Все связи';
    if (previous && !matches.includes(previous)) matches.unshift(previous);
    for (const label of matches) relation.add(new Option(label + ' · ' + count(frequencies.get(label)), label));
    relation.value = previous;
  }
  findLabel.oninput = labels;
  labels();
  function filterValues() {
    const chosen = checkboxes.filter(box => box.checked).map(box => box.value);
    const changed = checkboxes.some(box => box.checked !== defaultKinds.includes(box.value));
    get('all').textContent = chosen.length === checkboxes.length ? 'Снять все' : 'Выбрать все';
    get('filters').classList.toggle('kg-active', Boolean(get('isolated').checked || changed || topic.value || relation.value || period.value));
    get('dates').hidden = period.value !== 'custom';
    let start = '', end = '';
    if (period.value === 'custom') {
      start = from.value;
      end = to.value;
    } else if (period.value && model.maxDate) {
      end = model.maxDate;
      const date = new Date(end);
      date.setUTCDate(date.getUTCDate() - Number(period.value) + 1);
      start = date.toISOString().slice(0, 10);
    }
    get('window').textContent = start && end && start > end ? 'Дата начала позже даты окончания.'
      : (period.value && period.value !== 'custom' ? dateLabel(start) + ' — ' + dateLabel(end) + '. ' : '') +
        'По датам выпусков и сюжетов, с их прямыми соседями без даты.';
    return {hideIsolated: get('isolated').checked, kinds: chosen, topic: topic.value, labels: relation.value ? [relation.value] : [], from: start, to: end};
  }
  filters.onchange = event => {
    if (event.target !== findLabel) draw(true);
  };
  get('reset').onclick = get('clear').onclick = () => {
    get('isolated').checked = false;
    topic.value = relation.value = findLabel.value = period.value = from.value = to.value = '';
    labels();
    for (const box of checkboxes) box.checked = defaultKinds.includes(box.value);
    draw(true);
  };
  get('all').onclick = () => {
    const check = checkboxes.some(box => !box.checked);
    for (const box of checkboxes) box.checked = check;
    draw(true);
  };
  function showFilters(open) {
    expanded('filters', open);
    if (open) filters.scrollTop = 0;
  }
  get('filters').onclick = () => showFilters(filters.hidden);
  get('legend-all').onclick = () => {
    showFilters(true);
    get('all').focus({preventScroll: true});
    filters.scrollTop = get('all').offsetTop - 20;
  };
  get('done').onclick = () => {
    showFilters(false);
    get('filters').focus();
  };

  function neighborKind(other) {
    if (nodes[current].kind === 'edition' && nodes[other].kind === 'finding' && !model.localStory(current, other)) {
      return 'citation';
    }
    return nodes[other].kind;
  }
  function showNeighbors() {
    const matches = near.value.trim() ? new Set(model.search(near.value)) : null;
    const rows = neighbors.get(current).filter(({other}) =>
      (!kind.value || neighborKind(other) === kind.value) && (!matches || matches.has(other)));
    batch(get('edges'), rows, ({other, label, incoming}) => {
      const li = el('li');
      li.append(type(other, (incoming ? '← ' : '→ ') + label), link('#' + other, nodes[other].title));
      if (domain(nodes[other])) li.append(link(nodes[other].url, domain(nodes[other]) + ' ↗'));
      return li;
    });
  }
  near.oninput = kind.onchange = showNeighbors;
  function showPath(end) {
    const panel = get('path');
    panel.replaceChildren();
    get('end').value = '';
    expanded('toggle', Boolean(end));
    if (!end) return [];
    if (!neighbors.has(end) || end === current) {
      panel.append(el('p', 'Выберите другой узел.'));
      return [];
    }
    const steps = model.pathSteps(current, end);
    if (!steps.length) {
      panel.append(el('p', 'В базе пока нет цепочки до узла «' + nodes[end].title + '».'));
      return [];
    }
    const list = el('ol'), first = el('li');
    first.append(link('#' + current, nodes[current].title));
    list.append(first);
    for (const {from, other, label, incoming} of steps) {
      const row = el('li'), direction = el('span', (incoming ? '↑ ' : '↓ ') + label);
      direction.setAttribute('aria-label', nodes[incoming ? other : from].title + ' — ' +
        label + ' — ' + nodes[incoming ? from : other].title);
      row.append(direction, link('#' + other, nodes[other].title));
      list.append(row);
    }
    panel.append(el('h3', steps.length === 1 ? 'Прямая связь' : 'Кратчайшая цепочка'), list);
    if (steps.length > 1) panel.append(el('p', 'Цепочка через материалы базы не доказывает прямую связь или партнёрство.'));
    panel.append(link('#' + current + '~' + end, 'Ссылка на цепочку'));
    return [current, ...steps.map(step => step.other)];
  }
  // Numeric slugs are not valid KB ids. Reserve them for a neighborhood radius.
  function fragment(id, focus, end) {
    if (!id) return '';
    const suffix = end || (focus && depth.value !== '1' ? depth.value : '');
    return '#' + id + (suffix ? '~' + suffix : '');
  }
  function details() {
    const node = nodes[current], info = get('info'), list = neighbors.get(current);
    get('type').replaceChildren(type(current));
    get('title').textContent = node.title;
    get('focus').textContent = local ? 'Вся база' : 'Окрестность';
    info.replaceChildren();
    if (node.kind === 'edition') {
      info.append(el('strong', 'Сюжеты выпуска · ' + list.filter(e => model.localStory(current, e.other)).length));
    }
    info.append(el('p', node.summary), link('../' + current + '/', 'Открыть карточку →'));
    if (node.url) {
      let label = 'Читать в выпуске →';
      if (external(node.url)) label = 'Источник ↗';
      else if (node.kind === 'edition') label = 'Читать выпуск →';
      else if (/^handbook\/harnesstax\/#[-a-z0-9]+\//.test(node.url)) label = 'Сравнить в HarnessTax →';
      else if (node.url.startsWith('handbook/')) label = 'Читать в Handbook →';
      info.append(link(external(node.url) ? node.url : '../../' + node.url, label));
    }
    info.append(link(fragment(current, local), 'Ссылка на узел'));
    get('heading').textContent = 'Все связи · ' + list.length;
    const counts = new Map();
    for (const {other} of list) {
      const key = neighborKind(other);
      counts.set(key, 1 + (counts.get(key) || 0));
    }
    kind.replaceChildren(new Option('Все типы', ''));
    for (const [key, total] of counts) {
      kind.add(new Option((key === 'citation' ? 'Из других выпусков' : kinds[key]) + ' · ' + total, key));
    }
    get('narrow').hidden = list.length <= 4;
    near.value = '';
    showNeighbors();
    detail.scrollTop = 0;
  }

  const tip = get('tip');
  function hover(id, x, y) {
    tip.hidden = !id;
    if (!id) return;
    tip.replaceChildren(type(id), el('div', nodes[id].title));
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(4, x + w + 20 < canvas.clientWidth ? x + 14 : x - w - 14) + 'px';
    tip.style.top = Math.max(4, Math.min(canvas.clientHeight - h - 4, y - h / 2)) + 'px';
  }
  get('app').hidden = get('search').hidden = false;
  const view = KBView.create(canvas, {
    onHover: hover,
    onSelect: id => navigate(id, local && Boolean(id), '', true),
    onFocus: id => navigate(id, true),
    onZoom: factor => { get('fit').textContent = Math.round(factor * 100) + '%'; }
  });
  const compact = matchMedia('(max-width: 670px)');
  function legend() {
    const visible = new Set(scene.ids.map(id => nodes[id].kind));
    const order = new Set(['topic', 'finding', 'company', 'model', 'source', 'edition', 'tool', 'result', ...visible]);
    const keys = [...order].filter(key => visible.has(key)).slice(0, compact.matches ? 4 : 7);
    get('legend').replaceChildren(...keys.map(key => badge(key)));
  }
  compact.onchange = legend;
  function draw(reset) {
    const options = filterValues();
    const center = local ? current : null;
    const include = path.length ? path : current ? [current] : [];
    const graph = model.filter({...options, center, depth: +depth.value, include});
    const same = !reset && scene && scene.ids.length === graph.ids.length &&
      scene.edges.length === graph.edges.length && scene.ids.every((id, i) => id === graph.ids[i]);
    if (!same) {
      const geometry = layout({...graph, center, depth: +depth.value});
      scene = {...graph, ...geometry, nodes};
    }
    view.render({...scene, selected: current, local, path, reset});
    get('count').textContent = 'Узлы ' + count(graph.ids.length) + ' · Связи ' + count(graph.edges.length);
    get('empty').hidden = !!graph.ids.length;
    legend();
    if (path.length) {
      const filtered = model.filter(options);
      const extra = path.some(id => !filtered.ids.includes(id));
      status(extra ? 'Для цепочки временно показаны скрытые узлы.' : '');
    } else status();
  }
  function open(id, focus, end, pointer) {
    const reset = !pointer || local || focus || path.length > 0;
    current = neighbors.has(id) ? id : null;
    local = Boolean(current && focus && !end);
    detail.hidden = !current;
    depth.hidden = !local;
    get('global').setAttribute('aria-pressed', !local);
    get('local').setAttribute('aria-pressed', local);
    document.title = current ? nodes[current].title + ' · ' + site : site;
    if (current) {
      recent = [current, ...recent.filter(key => key !== current)].slice(0, 5);
      showFilters(false);
      details();
    }
    path = current ? showPath(end) : [];
    draw(reset);
    if (id && !current) status('Узел не найден. Открыта вся карта.');
    if (path.length && compact.matches) {
      detail.scrollTop += get('path').getBoundingClientRect().top - detail.getBoundingClientRect().top - 43;
    }
    if (current && !pointer && !local && !end) view.focus(current);
  }
  // Old fragments stay shareable. Browser history also remembers mode and depth.
  function navigate(id, focus = false, end = '', pointer = false) {
    const hash = fragment(id, focus, end);
    if (hash !== location.hash || focus !== local) {
      if (current) {
        history.replaceState({...history.state, hash: location.hash, focus: local,
          kind: kind.value, near: near.value, scroll: detail.scrollTop}, '');
      }
      history.pushState({hash, focus, depth: depth.value}, '', hash || location.pathname + location.search);
    }
    open(id, focus, end, pointer);
    if (!pointer) {
      const target = end ? get('path') : current ? get('title') : canvas;
      target.focus({preventScroll: true});
    }
  }
  function restore() {
    if (location.hash === '#main') {
      if (!scene) open(null);
      return;
    }
    const [id, suffix] = location.hash.slice(1).split('~');
    const saved = history.state?.hash === location.hash ? history.state : null;
    const steps = ['1', '2', '3'].includes(suffix);
    const end = steps ? '' : suffix;
    depth.value = steps ? suffix : saved?.depth || '1';
    open(id, saved ? saved.focus : Boolean(id && !end), end);
    if (current && saved?.kind != null) {
      kind.value = saved.kind;
      near.value = saved.near;
      showNeighbors();
      detail.scrollTop = saved.scroll;
    }
  }
  main.addEventListener('click', event => {
    const a = event.target.closest('a[href^="#"]');
    if (!a || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    if (a.hash === location.hash) return;
    const [id, end] = a.hash.slice(1).split('~');
    navigate(id, local && !end, end);
  });
  get('minus').onclick = () => view.zoom(1 / 1.4);
  get('plus').onclick = () => view.zoom(1.4);
  get('fit').onclick = () => view.fit();
  get('global').onclick = get('close').onclick = () => navigate(null);
  get('local').onclick = () => navigate(current || (scene.ids.includes('handbook') ? 'handbook' : scene.clusters[0]?.id || scene.ids[0] || ids[0]), true);
  depth.onchange = () => navigate(current, true);
  get('focus').onclick = () => local ? navigate(null) : navigate(current, true);
  get('toggle').onclick = () => {
    if (path.length) return navigate(current, local);
    expanded('toggle', get('connection').hidden);
    if (!get('connection').hidden) get('end').focus();
  };
  get('expand').onclick = () => {
    const active = main.classList.toggle('kg-expanded');
    const button = get('expand');
    button.setAttribute('aria-pressed', active);
    button.title = active ? 'Свернуть карту' : 'Развернуть карту';
    button.setAttribute('aria-label', button.title);
    main.scrollTop = 0;
  };
  document.addEventListener('keydown', event => {
    if (event.defaultPrevented || event.key !== 'Escape') return;
    if (!filters.hidden) get('done').click();
    else if (!get('connection').hidden && current) get('toggle').click();
    else if (current) navigate(null);
    else if (main.classList.contains('kg-expanded')) get('expand').click();
  });
  window.addEventListener('hashchange', restore);
  window.addEventListener('popstate', restore);
  restore();
})();
