// The input is the published KB snapshot. Filtering never changes its links.
function KBModel(nodes, kinds = {}) {
  const ids = Object.keys(nodes);
  const edges = [], topics = [];
  const neighbors = new Map(ids.map(id => [id, []]));
  const totals = new Map(), frequencies = new Map(), index = new Map();
  const normalize = value => value.toLocaleLowerCase('ru').replaceAll('ё', 'е');
  for (const id of ids) {
    const {kind, title, aliases = [], section, url, date, links = []} = nodes[id];
    totals.set(kind, (totals.get(kind) || 0) + 1);
    if (kind === 'topic') topics.push(id);
    const terms = [title, ...aliases, kinds[kind], id, url, section, date, date?.split('-').reverse().join('.')];
    if (kind === 'finding') terms.push('новость новости');
    index.set(id, {title: normalize(title), terms: normalize(terms.join(' '))});
    for (const [label, to] of links) {
      const edge = {from: id, to, label};
      edges.push(edge);
      frequencies.set(label, (frequencies.get(label) || 0) + 1);
      neighbors.get(id).push({other: to, label, incoming: false, edge});
      neighbors.get(to).push({other: id, label, incoming: true, edge});
    }
  }
  const labels = [...frequencies.keys()].sort((a, b) => frequencies.get(b) - frequencies.get(a));
  const defaultKinds = [...totals.keys()].filter(kind => kind !== 'edition' && kind !== 'source');
  const sorted = ids.slice().sort((a, b) => (nodes[b].date || '').localeCompare(nodes[a].date || ''));
  const dated = sorted.filter(id => nodes[id].date);
  const latest = dated.find(id => nodes[id].kind === 'edition');
  const maxDate = nodes[dated[0]]?.date || '';
  const minDate = nodes[dated.at(-1)]?.date || '';

  function search(query, kind = '', exclude = '') {
    const text = normalize(query.trim());
    const words = text.split(/\s+/);
    const matches = [[], [], [], [], []];
    for (const id of sorted) {
      if (id === exclude || (kind && kind !== nodes[id].kind)) continue;
      const {title, terms} = index.get(id);
      if (!words.every(word => terms.includes(word))) continue;
      const topicAlias = nodes[id].kind === 'topic' && nodes[id].aliases?.some(alias => normalize(alias) === text);
      const rank = id === text || title === text ? 0 : topicAlias ? 1 :
        title.startsWith(text) ? 2 : title.includes(text) ? 3 : 4;
      matches[rank].push(id);
    }
    return matches.flat();
  }

  // An edition can also be cited by a story published elsewhere.
  function localStory(edition, id) {
    return nodes[id].kind === 'finding' && nodes[id].url?.startsWith(nodes[edition].url + '#');
  }
  for (const [id, list] of neighbors) {
    function priority({other}) {
      const kind = nodes[other].kind;
      if (nodes[id].kind === 'edition') return localStory(id, other) ? nodes[other].position : Infinity;
      if (kind === 'edition' && localStory(other, id)) return -2;
      if (kind === 'source' && nodes[id].kind === 'finding') return -1;
      return kind === 'result' ? 1 : 0;
    }
    list.sort((a, b) => priority(a) - priority(b));
  }

  // Traverse in either direction. A step keeps the original directed edge for rendering.
  function pathSteps(start, end) {
    if (!neighbors.has(start) || !neighbors.has(end) || start === end) return [];
    const queue = [start], previous = new Map([[start, null]]);
    for (const from of queue) {
      for (const step of neighbors.get(from)) {
        if (previous.has(step.other)) continue;
        previous.set(step.other, {from, ...step});
        if (step.other === end) {
          const route = [];
          for (let at = end; at !== start; at = previous.get(at).from) route.push(previous.get(at));
          return route.reverse();
        }
        queue.push(step.other);
      }
    }
    return [];
  }
  function path(start, end) {
    if (start === end && neighbors.has(start)) return [start];
    const steps = pathSteps(start, end);
    return steps.length ? [start, ...steps.map(step => step.other)] : [];
  }

  // Topic membership comes from explicit links. Include the sources, entities
  // and editions of those stories without promoting citations to topic tags.
  function topicMembers(topic) {
    const members = new Set([topic]);
    for (const {other} of neighbors.get(topic) || []) {
      members.add(other);
      if (nodes[other].kind !== 'finding') continue;
      for (const {other: id} of neighbors.get(other)) {
        if (nodes[id].kind !== 'finding' && nodes[id].kind !== 'topic') members.add(id);
      }
    }
    return members;
  }

  function filter({kinds = defaultKinds, labels = [], topic, from, to, center, depth = 1,
                   include = [], hideIsolated = false} = {}) {
    const types = new Set(kinds), relations = new Set(labels);
    const members = topic ? topicMembers(topic) : null;
    // ISO dates are inclusive. Project the period onto immediate undated
    // neighbors before applying visibility, so e.g. a source-only view works.
    const period = new Set();
    if (from || to) {
      for (const id of dated) {
        const {date} = nodes[id];
        if ((from && date < from) || (to && date > to) || (members && !members.has(id))) continue;
        period.add(id);
        for (const {other} of neighbors.get(id)) {
          if (!nodes[other].date) period.add(other);
        }
      }
    }
    const eligible = id => types.has(nodes[id].kind) && (!members || members.has(id)) &&
      (!(from || to) || period.has(id));
    const allowed = label => !relations.size || relations.has(label);
    const local = neighbors.has(center);
    const visible = new Set();
    if (local) {
      visible.add(center);
      let frontier = [center];
      for (let hop = 0; hop < Math.max(1, Math.min(3, depth)); hop++) {
        const next = [];
        for (const id of frontier) {
          for (const {other, label} of neighbors.get(id)) {
            if (visible.has(other) || !allowed(label) || !eligible(other)) continue;
            visible.add(other);
            next.push(other);
          }
        }
        frontier = next;
      }
    } else {
      for (const id of ids) if (eligible(id)) visible.add(id);
    }

    // A selected node or shared route can temporarily reveal hidden data.
    // Only the actual steps in the route override a relation filter.
    const pinned = new Set();
    include.forEach((id, i) => {
      if (neighbors.has(id)) visible.add(id);
      if (i && relations.size) {
        const step = neighbors.get(include[i - 1])?.find(item => item.other === id);
        if (step) pinned.add(step.edge);
      }
    });
    const links = edges.filter(edge => visible.has(edge.from) && visible.has(edge.to) &&
      (allowed(edge.label) || pinned.has(edge)));
    if ((relations.size || hideIsolated) && !local) {
      visible.clear();
      for (const {from, to} of links) {
        visible.add(from);
        visible.add(to);
      }
      for (const id of include) if (neighbors.has(id)) visible.add(id);
    }
    return {ids: [...visible], edges: links};
  }

  return {edges, neighbors, topics, labels, totals, latest, minDate, maxDate, defaultKinds,
    search, localStory, pathSteps, path, filter};
}

if (typeof module !== 'undefined') module.exports = KBModel;
