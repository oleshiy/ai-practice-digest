(() => {
  const element = name => document.getElementById('kb-' + name);
  const fields = ['q', 'kind', 'tag', 'model', 'bench', 'edition'].filter(element);
  const tabs = [...document.querySelectorAll('.kb-tabs a')];
  const search = element('q');
  const list = element('list');
  const pageSize = 12;
  const normalize = s => s.toLowerCase().replaceAll('ё', 'е').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const dates = new Intl.DateTimeFormat('ru', {day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'});
  const byId = new Map();
  let rows;

  function index(data) {
    for (const row of data.rows) {
      row.label = data.kinds[row.kind];
      row.dateLabel = row.date ? dates.format(new Date(row.date)).replace(/ г\.$/, '') : '';
      row.titleKey = normalize(row.title);
      if (row.kind === 'topic') row.topicKeys = [row.titleKey, ...(row.aliases || []).map(normalize)];
      row.text = normalize([row.title, row.summary, row.label, row.date, row.dateLabel, row.section,
                            row.url, ...(row.aliases || [])].join(' '));
      row.neighbors = new Set(row.tags);
      byId.set(row.id, row);
    }
    for (const row of data.rows) {
      for (const tag of row.tags) byId.get(tag).neighbors.add(row.id);
    }
    return data.rows;
  }

  function part(tag, text, href) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (href) node.href = href;
    return node;
  }

  function item(row) {
    const li = document.createElement('li');
    const label = part('span', [row.label, row.dateLabel].filter(Boolean).join(' · '));
    if (row.url && ['finding', 'source', 'edition'].includes(row.kind)) {
      if (/^https?:\/\//.test(row.url)) label.append(part('a', 'Источник ↗', row.url));
      else label.append(part('a', row.kind === 'edition' ? 'Читать выпуск' : 'Читать в выпуске', '../' + row.url));
    }
    if (row.neighbors.size) {
      label.append(part('a', 'Связи · ' + row.neighbors.size, '?tag=' + row.id));
    }
    li.append(label);
    if (row.measurement) {
      // The generator escapes all data in this shared HarnessTax fragment.
      li.insertAdjacentHTML('beforeend', row.measurement);
    } else {
      const body = document.createElement('div');
      const heading = document.createElement('h2');
      heading.append(part('a', row.title, row.id + '/'));
      body.append(heading, part('p', row.summary));
      li.append(body);
    }
    return li;
  }

  function state() {
    const params = new URLSearchParams();
    for (const name of fields) {
      const value = element(name).value;
      if (value) params.set(name, value);
    }
    return params;
  }

  function url(params) {
    return params.size ? '?' + params : './';
  }

  function render(page = 1) {
    const {q = '', kind, tag, model, bench, edition} = Object.fromEntries(state());
    // A standalone calendar query must not match unrelated numbers in the text.
    const short = q.trim().match(/^(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?$/);
    const day = short
      ? [short[3] || '', short[2].padStart(2, '0'), short[1].padStart(2, '0')].join('-')
      : q.trim().match(/^\d{4}-\d{2}-\d{2}$/)?.[0];
    const exactUrl = /^https?:\/\//i.test(q.trim()) && rows.some(row => row.url === q.trim());
    const words = normalize(q).split(' ');
    const filters = [tag, model, bench].filter(Boolean);
    const matches = rows.filter(row =>
      (!kind || row.kind === kind) && (!edition || row.edition === edition) &&
      filters.every(key => row.neighbors.has(key)) &&
      (exactUrl ? row.url === q.trim() : day ? row.date?.endsWith(day) : words.every(word => row.text.includes(word))));
    if (q && !day && !exactUrl) {
      const term = words.join(' ');
      const rank = row => row.topicKeys?.includes(term) ? 2 : Number(words.every(word => row.titleKey.includes(word)));
      matches.sort((a, b) => rank(b) - rank(a));
    }
    const pages = Math.ceil(matches.length / pageSize);
    page = Number.isSafeInteger(page) ? Math.max(1, Math.min(page, pages)) : 1;
    const start = (page - 1) * pageSize;
    list.replaceChildren(...matches.slice(start, start + pageSize).map(item));
    element('status').textContent = matches.length
      ? 'Показано ' + (start + 1) + '–' + (start + list.childElementCount) + ' из ' + matches.length
      : 'Ничего не найдено. Измените запрос или фильтры.';
    element('pager').hidden = pages <= 1;
    element('prev').disabled = page === 1;
    element('more').disabled = page >= pages;
    const picker = element('page');
    if (picker.length !== pages) {
      picker.replaceChildren(...Array.from({length: pages}, (_, i) => new Option(i + 1, i + 1)));
    }
    picker.value = page;
    element('reset').hidden = !state().size && page === 1;
    element('results').hidden = kind !== 'result';

    const active = tabs.find(tab => tab.dataset.tab === kind) || tabs[0];
    for (const tab of tabs) {
      if (tab === active) tab.setAttribute('aria-current', 'page');
      else tab.removeAttribute('aria-current');
      const params = state();
      for (const key of ['kind', 'model', 'bench']) params.delete(key);
      if (tab.dataset.tab) params.set('kind', tab.dataset.tab);
      if (tab.dataset.tab && tab.dataset.tab !== 'finding') params.delete('edition');
      tab.href = url(params);
    }
  }

  function update(replace = false, page = 1) {
    if (element('kind').value !== 'result') {
      element('model').value = element('bench').value = '';
    }
    const params = state();
    if (page > 1) params.set('page', page);
    const target = url(params);
    if (location.search !== (target === './' ? '' : target)) {
      if (replace) history.replaceState(null, '', target);
      else history.pushState(null, '', target);
    }
    render(page);
  }

  function restore() {
    const params = new URLSearchParams(location.search);
    for (const name of fields) {
      const field = element(name);
      const value = params.get(name) || '';
      field.value = value;
      if (field.selectedIndex === -1) {
        if (name === 'tag' && byId.has(value)) field.add(new Option(byId.get(value).title, value, false, true));
        else field.value = '';
      }
    }
    if (element('model').value || element('bench').value) element('kind').value = 'result';
    render(Number(params.get('page')));
  }

  function focusFirst() {
    list.querySelector('h2 a, strong a')?.focus();
  }

  function move(page) {
    update(false, page);
    focusFirst();
    element('status').scrollIntoView();
  }

  search.addEventListener('input', () => update(true));
  search.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) focusFirst();
  });
  for (const name of fields.slice(1)) {
    element(name).addEventListener('change', () => {
      if (name === 'edition' && element('edition').value) element('kind').value = '';
      if (name === 'kind' && !['', 'finding'].includes(element('kind').value) && element('edition')) {
        element('edition').value = '';
      }
      update();
    });
  }
  for (const tab of tabs) {
    tab.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      history.pushState(null, '', tab.href);
      restore();
    });
  }
  element('reset').addEventListener('click', () => {
    for (const name of fields) element(name).value = '';
    update();
    search.focus();
  });
  element('prev').addEventListener('click', () => move(Number(element('page').value) - 1));
  element('more').addEventListener('click', () => move(Number(element('page').value) + 1));
  element('page').addEventListener('change', event => move(Number(event.target.value)));

  async function load() {
    const notice = element('loading');
    notice.hidden = false;
    notice.textContent = 'Загружаем поиск по базе…';
    try {
      const response = await fetch(list.dataset.index);
      if (!response.ok) throw new Error('Search index unavailable');
      rows = index(await response.json());
      restore();
      window.addEventListener('popstate', restore);
      element('static').hidden = element('fallback').hidden = true;
      element('controls').hidden = false;
    } catch {
      notice.textContent = 'Поиск недоступен. Листайте каталог или обновите страницу.';
    }
  }
  load();
})();
