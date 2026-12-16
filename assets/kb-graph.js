(() => {
  const get = name => document.getElementById('kg-' + name);
  const {nodes, kinds} = JSON.parse(get('data').textContent);
  const ids = Object.keys(nodes);
  if (!ids.length) return;
  const start = nodes.handbook ? 'handbook' : ids[0];
  const edges = new Map(ids.map(id => [id, []]));
  for (const id of ids) {
    for (const [label, target] of nodes[id].links || []) {
      edges.get(id).push({other: target, label, incoming: false});
      edges.get(target).push({other: id, label, incoming: true});
    }
  }
  // Keep a high-volume measurement series from hiding more specific connections.
  for (const list of edges.values()) {
    list.sort((a, b) => (nodes[a.other].kind === 'result') - (nodes[b.other].kind === 'result'));
  }

  function el(tag, text, cls) {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (cls) element.className = cls;
    return element;
  }

  function link(href, title, cls) {
    const a = el('a', title, cls);
    a.href = href;
    return a;
  }

  function sourceURL(id) {
    const url = nodes[id].url;
    return url.startsWith('https://') ? url : '../../' + url;
  }

  function type(id) {
    const kind = nodes[id].kind;
    return el('span', kinds[kind], 'kg-type kg-' + kind);
  }

  const view = get('view'), canvas = get('canvas'), map = get('map');
  const filter = get('kind'), trail = get('trail');
  let current, page = 0, zoom = 1, recent = [], compact;
  const pageSize = () => compact ? 4 : 6;

  function details() {
    const node = nodes[current], panel = get('detail');
    panel.replaceChildren(type(current), el('h2', node.title), el('p', node.summary),
      link('../' + current + '/', 'Открыть карточку →', 'kg-open'));
    if (node.url) {
      let label = 'Читать в выпуске →';
      if (node.url.startsWith('https://')) label = 'Источник ↗';
      else if (/^handbook\/harnesstax\/#[-a-z0-9]+\//.test(node.url)) label = 'Сравнить в HarnessTax →';
      else if (node.url.startsWith('handbook/')) label = 'Читать в Handbook →';
      panel.append(link(sourceURL(current), label));
    }
    const sources = new Set(edges.get(current)
      .map(e => e.other).filter(id => nodes[id].kind === 'source' && nodes[id].url));
    if (sources.size) {
      panel.append(el('h3', 'Источники'));
      for (const id of sources) panel.append(link(sourceURL(id), nodes[id].title + ' ↗'));
    }
    panel.append(link('#' + current, 'Ссылка на этот узел', 'kg-permalink'));
  }

  function card(id, edge) {
    const node = nodes[id];
    const card = edge ? link('#' + id, '', 'kg-node') : el('div', '', 'kg-node kg-current');
    card.title = node.title;
    if (edge) {
      card.append(el('span', edge.label, 'kg-label'));
      card.setAttribute('aria-label', edge.incoming ?
        node.title + ' — ' + edge.label + ' — ' + nodes[current].title :
        nodes[current].title + ' — ' + edge.label + ' — ' + node.title);
    }
    card.append(type(id), el('strong', node.title));
    return card;
  }

  // Route the arrow to the actual edge of the card. CSS owns the grid and text wrapping.
  function connect(center, neighbor, incoming) {
    const point = node => [node.offsetLeft + node.offsetWidth / 2, node.offsetTop + node.offsetHeight / 2];
    let [x, y] = point(center), [endX, endY] = point(neighbor);
    let path;
    if (compact) {
      const sign = Math.sign(endY - y);
      x += Math.sign(endX - x) * center.offsetWidth / 4;
      y += sign * center.offsetHeight / 2;
      endY -= sign * neighbor.offsetHeight / 2;
      const mid = (y + endY) / 2;
      path = `M${x} ${y} C${x} ${mid} ${endX} ${mid} ${endX} ${endY}`;
    } else {
      const sign = Math.sign(endX - x);
      y += Math.abs(endY - y) > 40 ? Math.sign(endY - y) * center.offsetHeight / 3 : 0;
      x += sign * center.offsetWidth / 2;
      endX -= sign * neighbor.offsetWidth / 2;
      const mid = (x + endX) / 2;
      path = `M${x} ${y} C${mid} ${y} ${mid} ${endY} ${endX} ${endY}`;
    }
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    line.setAttribute('d', path);
    line.setAttribute(incoming ? 'marker-start' : 'marker-end', 'url(#kg-arrow)');
    get('lines').querySelector('g').append(line);
  }

  function lineItem({other, label, incoming}) {
    const row = el('li');
    const neighbor = link('#' + other, nodes[other].title);
    const center = el('strong', nodes[current].title);
    row.append(incoming ? neighbor : center, el('span', ' → ' + label + ' → '), incoming ? center : neighbor);
    return row;
  }

  function draw() {
    const all = edges.get(current).filter(e => !filter.value || nodes[e.other].kind === filter.value);
    const size = pageSize(), first = page * size;
    const visible = all.slice(first, first + size);
    const center = card(current);
    map.classList.toggle('kg-compact', compact);
    map.replaceChildren(center);
    const cards = visible.map((edge, i) => {
      const item = card(edge.other, edge);
      // Alternate sides. A lone card is centered, a pair takes the outer tracks.
      const n = Math.ceil((visible.length - i % 2) / 2);
      const pos = n === 1 ? '1 / -1' : n === 2 ? (i < 2 ? '1' : '-2') : String(1 + Math.floor(i / 2));
      const side = i % 2 ? '-2' : '1';
      item.style.gridRow = compact ? side : pos;
      item.style.gridColumn = compact ? pos : side;
      map.append(item);
      return item;
    });
    get('lines').querySelector('g').replaceChildren();
    cards.forEach((card, i) => connect(center, card, visible[i].incoming));
    get('edges').replaceChildren(...visible.map(lineItem));
    get('count').textContent = all.length ?
      (first + 1) + '–' + (first + visible.length) + ' из ' + all.length : 'Нет связей';
    get('prev').disabled = page === 0;
    get('next').disabled = first + size >= all.length;
    get('prev').hidden = get('next').hidden = all.length <= size;
    setZoom(1);
  }

  // Breadth-first traversal follows both directions but preserves the original verbs.
  function shortestPath(end) {
    const queue = [current];
    const previous = new Map([[current, null]]);
    for (const id of queue) {
      if (id === end) {
        const path = [];
        for (let at = end; at !== current; at = previous.get(at).from) {
          path.unshift(previous.get(at));
        }
        return path;
      }
      for (const edge of edges.get(id)) {
        if (previous.has(edge.other)) continue;
        previous.set(edge.other, {from: id, ...edge});
        queue.push(edge.other);
      }
    }
    return [];
  }

  function showConnection(open) {
    get('connection').hidden = !open;
    get('toggle').setAttribute('aria-expanded', String(open));
    get('toggle').textContent = open ? 'Закрыть' : 'Найти связь';
  }
  get('toggle').onclick = () => {
    if (get('connection').hidden) {
      showConnection(true);
      get('end').focus();
    } else if (location.hash.includes('~')) {
      location.hash = current;
    } else {
      showConnection(false);
    }
  };

  function connection(end) {
    const panel = get('path');
    panel.replaceChildren();
    get('end').value = '';
    get('origin').textContent = nodes[current].title;
    showConnection(Boolean(end));
    if (!end) return;
    if (!edges.has(end) || end === current) {
      panel.append(el('p', 'Выберите другой узел.'));
      return;
    }
    const route = shortestPath(end);
    if (!route.length) {
      panel.append(el('p', 'В базе пока нет цепочки до узла «' + nodes[end].title + '».'));
      return;
    }
    const list = el('ol');
    const first = el('li');
    first.append(link('#' + current, nodes[current].title));
    list.append(first);
    for (const {from, other, label, incoming} of route) {
      const row = el('li');
      const direction = el('span', (incoming ? '↑ ' : '↓ ') + label);
      direction.setAttribute('aria-label', nodes[incoming ? other : from].title + ' — ' +
        label + ' — ' + nodes[incoming ? from : other].title);
      row.append(direction, link('#' + other, nodes[other].title));
      list.append(row);
    }
    panel.append(el('h2', route.length === 1 ? 'Прямая связь' : 'Кратчайшая цепочка'), list);
    if (route.length > 1) panel.append(el('p',
      'Цепочка проходит через материалы базы. Она не доказывает прямую связь или партнёрство.'));
    panel.append(link(location.hash, 'Ссылка на цепочку'));
  }

  function openNode() {
    const [id, end] = location.hash.slice(1).split('~');
    current = edges.has(id) ? id : start;
    recent = [current, ...recent.filter(key => key !== current)].slice(0, 5);
    const visited = recent.slice(1).filter(key => key !== start);
    const examples = ['nvidia', 'netflix', 'harnesstax'].filter(key => edges.has(key) && key !== current);
    trail.replaceChildren();
    if (current !== start) trail.append(link('#' + start, 'Обзор'));
    if (visited.length || examples.length) trail.append(el('span', visited.length ? 'Недавние' : 'Примеры'));
    for (const key of visited.length ? visited : examples) {
      trail.append(link('#' + key, nodes[key].title));
    }
    if (id && !edges.has(id)) trail.append(el('span', 'Узел не найден. Открыт обзор.'));
    const counts = new Map();
    for (const {other} of edges.get(current)) {
      const kind = nodes[other].kind;
      counts.set(kind, (counts.get(kind) || 0) + 1);
    }
    filter.replaceChildren(new Option('Все связи · ' + edges.get(current).length, ''));
    for (const [kind, n] of counts) filter.add(new Option(kinds[kind] + ' · ' + n, kind));
    const saved = history.state;
    page = 0;
    if (saved?.id === current) {
      filter.value = saved.filter;
      page = Math.floor(saved.offset / pageSize());
    }
    connection(end);
    details();
    draw();
    document.title = nodes[current].title + ' · Граф связей · Практики ИИ';
  }

  function setZoom(value) {
    zoom = Math.min(2, Math.max(.75, value));
    canvas.style.transform = 'scale(' + zoom + ')';
    canvas.style.transformOrigin = zoom < 1 ? 'center' : 'top left';
    view.scrollTo((view.scrollWidth - view.clientWidth) / 2, (view.scrollHeight - view.clientHeight) / 2);
    get('fit').textContent = Math.round(zoom * 100) + '%';
    get('minus').disabled = zoom === .75;
    get('plus').disabled = zoom === 2;
  }
  get('plus').onclick = () => setZoom(zoom + .25);
  get('minus').onclick = () => setZoom(zoom - .25);
  get('fit').onclick = () => setZoom(1);
  function setPage(value) {
    page = value;
    history.replaceState({id: current, filter: filter.value, offset: page * pageSize()}, '');
    draw();
  }
  filter.onchange = () => setPage(0);
  get('prev').onclick = () => setPage(page - 1);
  get('next').onclick = () => setPage(page + 1);

  // Touch and keyboard use native scrolling. Allow dragging the background with a mouse.
  view.onpointerdown = event => {
    if (event.pointerType !== 'mouse' || event.button || event.target.closest('a') || zoom <= 1) return;
    view.setPointerCapture(event.pointerId);
    view.onpointermove = move => view.scrollBy(-move.movementX, -move.movementY);
    view.onlostpointercapture = () => { view.onpointermove = null; };
  };

  const normalize = value => value.toLocaleLowerCase('ru').replaceAll('ё', 'е');
  const index = ids.map(id => {
    const {title, aliases = [], kind} = nodes[id];
    return {id, title: normalize(title), terms: normalize([title, ...aliases, kinds[kind], id].join(' '))};
  });
  function bindSearch(box, href) {
    const query = box.querySelector('input'), options = box.querySelector('.kg-options');
    function search() {
      const text = normalize(query.value.trim());
      options.hidden = !text;
      if (!text) return;
      const words = text.split(/\s+/);
      const results = index.filter(row => (box !== get('target') || row.id !== current) &&
        words.every(word => row.terms.includes(word)));
      const rank = item => item.title === text ? 0 : item.title.startsWith(text) ? 1 : 2;
      results.sort((a, b) => rank(a) - rank(b));
      options.replaceChildren();
      for (const {id} of results) {
        const item = link(href(id), nodes[id].title);
        item.append(type(id));
        options.append(item);
      }
      if (!results.length) options.append(el('p', 'Ничего не найдено'));
    }
    query.oninput = query.onfocus = search;
    box.onkeydown = event => {
      if (event.key === 'Escape') {
        query.focus();
        options.hidden = true;
      } else if (event.key === 'Enter' && event.target === query && !options.hidden) {
        options.querySelector('a')?.click();
      } else if (event.key.startsWith('Arrow') && !options.hidden) {
        if (event.key === 'ArrowDown') {
          event.preventDefault();
          (event.target === query ? options.querySelector('a') : event.target.nextElementSibling)?.focus();
        } else if (event.key === 'ArrowUp') {
          event.preventDefault();
          (event.target.previousElementSibling || query).focus();
        }
      }
    };
    function closeSearch(event) {
      if (!box.contains(event.target)) options.hidden = true;
    }
    document.addEventListener('focusin', closeSearch);
    document.addEventListener('pointerdown', closeSearch);
    options.onclick = () => { query.value = ''; options.hidden = true; };
  }
  bindSearch(get('search'), id => '#' + id);
  bindSearch(get('target'), id => '#' + current + '~' + id);

  get('app').hidden = get('search').hidden = false;
  get('index').hidden = true;
  compact = view.clientWidth < 630;
  openNode();
  window.addEventListener('hashchange', () => {
    if (location.hash === '#main') return;
    openNode();
    const focus = get('connection').hidden ? view : get('path');
    focus.focus({preventScroll: true});
    focus.scrollIntoView({block: 'nearest'});
  });
  let width = view.clientWidth;
  new ResizeObserver(() => {
    if (width === view.clientWidth) return;
    width = view.clientWidth;
    const offset = page * pageSize();
    compact = view.clientWidth < 630;
    page = Math.floor(offset / pageSize());
    draw();
  }).observe(view);
})();
