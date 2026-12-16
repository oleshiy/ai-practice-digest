(() => {
  const element = name => document.getElementById('kb-' + name);
  const fields = ['q', 'kind', 'tag', 'model', 'bench'];
  const tabs = [...document.querySelectorAll('.kb-tabs a')];
  const search = element('q');
  const more = element('more');
  const pageSize = 12;
  const normalize = s => s.toLowerCase().replaceAll('ё', 'е').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const rows = [...element('list').children].map(item => ({
    item,
    kind: item.dataset.kind,
    tags: new Set(item.dataset.tags.split(' ')),
    title: normalize(item.querySelector('a').textContent),
    text: normalize([item.dataset.aliases, ...Array.from(item.children, el => el.innerText)].join(' ')),
  }));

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

  function render(limit = pageSize) {
    const {q = '', kind, tag, model, bench} = Object.fromEntries(state());
    const words = normalize(q).split(' ');
    const filters = [tag, model, bench].filter(Boolean);
    const matches = rows.filter(row =>
      (!kind || row.kind === kind) &&
      filters.every(key => row.tags.has(key)) &&
      words.every(word => row.text.includes(word)));
    // Surface names first, then mentions in descriptions. Preserve editorial order within each group.
    if (q) {
      const named = row => words.every(word => row.title.includes(word));
      matches.sort((a, b) => Number(named(b)) - Number(named(a)));
    }
    const list = element('list');
    list.replaceChildren(...matches.slice(0, limit).map(row => row.item));
    element('status').textContent = matches.length
      ? 'Показано ' + list.childElementCount + ' из ' + matches.length
      : 'Ничего не найдено. Измените запрос или фильтры.';
    more.hidden = limit >= matches.length;
    element('reset').hidden = !state().size;
    element('results').hidden = kind !== 'result';

    const active = tabs.find(tab => tab.dataset.tab === kind) || tabs[0];
    for (const tab of tabs) {
      if (tab === active) tab.setAttribute('aria-current', 'page');
      else tab.removeAttribute('aria-current');
      const params = state();
      for (const key of ['kind', 'model', 'bench']) params.delete(key);
      if (tab.dataset.tab) params.set('kind', tab.dataset.tab);
      tab.href = url(params);
    }
  }

  function update(replace = false) {
    if (element('kind').value !== 'result') {
      element('model').value = element('bench').value = '';
    }
    const target = url(state());
    if (location.search !== (target === './' ? '' : target)) {
      if (replace) history.replaceState(null, '', target);
      else history.pushState(null, '', target);
    }
    render();
  }

  function restore() {
    const params = new URLSearchParams(location.search);
    for (const name of fields) {
      const field = element(name);
      field.value = params.get(name) || '';
      if (field.selectedIndex === -1) field.value = '';
    }
    if (element('model').value || element('bench').value) element('kind').value = 'result';
    render(history.state?.limit);
  }

  search.addEventListener('input', () => update(true));
  search.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) element('list').querySelector('a')?.focus();
  });
  for (const name of fields.slice(1)) element(name).addEventListener('change', () => update());
  for (const tab of tabs) {
    tab.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      element('kind').value = tab.dataset.tab;
      element('model').value = element('bench').value = '';
      update();
    });
  }
  element('reset').addEventListener('click', () => {
    for (const name of fields) element(name).value = '';
    update();
    search.focus();
  });
  more.addEventListener('click', () => {
    const list = element('list');
    const before = list.childElementCount;
    history.replaceState({limit: before + pageSize}, '');
    render(before + pageSize);
    list.children[before].querySelector('a').focus();
  });
  window.addEventListener('popstate', restore);
  restore();
  element('controls').hidden = false;
})();
