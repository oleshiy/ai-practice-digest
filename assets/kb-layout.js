(() => {
  const turn = Math.PI * 2;
  const golden = Math.PI * (3 - Math.sqrt(5));
  const step = 35;

  // A deterministic seed keeps successive visits and search results in place.
  function random() {
    let seed = 41;
    return () => (seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296;
  }

  function adjacency(ids, edges) {
    const near = new Map(ids.map(id => [id, []]));
    for (const {from, to} of edges) {
      if (from === to || !near.has(from) || !near.has(to)) continue;
      near.get(from).push(to);
      near.get(to).push(from);
    }
    return near;
  }

  // Only check nearby cells. Resolve collisions as points are inserted, so the
  // position of a hub never changes to accommodate a later leaf or source.
  function space() {
    const cells = new Map(), points = new Map();
    function free(x, y, gap) {
      const col = Math.floor(x / 40), row = Math.floor(y / 40);
      for (let i = col - 1; i <= col + 1; i++) {
        for (let j = row - 1; j <= row + 1; j++) {
          const bucket = cells.get(i + j * 65536);
          if (!bucket) continue;
          for (const p of bucket) {
            if ((p.x - x) ** 2 + (p.y - y) ** 2 < (p.gap + gap) ** 2) return false;
          }
        }
      }
      return true;
    }
    function put(id, x, y, gap = 12) {
      const angle = points.size * golden;
      const x0 = x, y0 = y;
      for (let i = 1; !free(x, y, gap); i++) {
        // Grow the search faster in a saturated region.
        const d = 13 * Math.sqrt(i) + Math.max(0, i - 48) * 2;
        x = x0 + d * Math.cos(angle + i * golden);
        y = y0 + d * Math.sin(angle + i * golden);
      }
      const key = Math.floor(x / 40) + Math.floor(y / 40) * 65536;
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key).push({x, y, gap});
      points.set(id, {x, y});
    }
    return {points, put};
  }

  // Allocate angular sectors by subtree size. Only the positions use this
  // spanning tree. The renderer still gets every edge, including cycles.
  function radial(center, near) {
    const {points, put} = space();
    const seen = new Set([center]), root = {id: center, mid: 0, span: turn};
    const queue = [root];
    for (const p of queue) {
      p.children = [];
      for (const id of near.get(p.id)) {
        if (seen.has(id)) continue;
        seen.add(id);
        const child = {id, level: (p.level || 0) + 1};
        queue.push(child);
        p.children.push(child);
      }
    }
    for (let i = queue.length - 1; i >= 0; i--) {
      const p = queue[i];
      p.weight = Math.max(1, p.children.reduce((sum, c) => sum + c.weight, 0));
    }
    if (root.children.length === 2) root.mid = Math.PI / 2;
    const distance = Math.max(128, Math.min(290, root.weight * 8));
    put(center, 0, 0);
    for (const p of queue) {
      let start = p.mid - p.span / 2;
      for (const child of p.children) {
        child.span = p.span * child.weight / p.weight;
        child.mid = start + child.span / 2;
        start += child.span;
        const radius = distance * child.level;
        put(child.id, 1.28 * radius * Math.cos(child.mid), radius * Math.sin(child.mid));
      }
    }
    for (const id of near.keys()) {
      if (!points.has(id)) put(id, distance * 1.8, 0);
    }
    return points;
  }

  // Relax a bounded number of hubs. Inter-group links pull related groups
  // together. The minimum separation is proportional to their populations.
  function pack(groups, links, center) {
    const pairs = [];
    groups.forEach((g, i) => {
      g.r = step * (1 + Math.sqrt(g.ids.length / Math.PI));
      g.x = 80 * Math.sqrt(i) * Math.cos(golden * i);
      g.y = 80 * Math.sqrt(i) * Math.sin(golden * i);
      for (let j = 0; j < i; j++) {
        const h = groups[j];
        const affinity = Math.sqrt((links.get(g).get(h) || 0) + (links.get(h).get(g) || 0));
        pairs.push({g, h, affinity, distance: 1.35 * (g.r + h.r)});
      }
    });
    for (let t = 0; t < 115; t++) {
      const strength = Math.max(0, 1 - t / 100);
      for (const g of groups) {
        g.x *= 1 - .018 * strength;
        g.y *= 1 - .044 * strength;
      }
      for (const {g, h, affinity, distance} of pairs) {
        const dx = g.x - h.x, dy = g.y - h.y;
        const d = Math.sqrt(dx * dx + dy * dy) || 1;
        const push = (distance - d) / d * (d < distance ? .35 : .005 * affinity * strength);
        if (g.id !== center) {
          g.x += dx * push;
          g.y += dy * push;
        }
        if (h.id !== center) {
          h.x -= dx * push;
          h.y -= dy * push;
        }
      }
    }
  }

  function clustered(near, nodes, center) {
    const {points, put} = space(), rand = random();
    const degree = id => near.get(id).length;
    const topic = id => nodes[id].kind === 'topic';
    const hubs = [...near.keys()].filter(id => id !== center &&
      (topic(id) || (center ? degree(id) >= 14 : degree(id) >= 35 && nodes[id].kind !== 'metric')))
      .sort((a, b) => topic(b) - topic(a) || degree(b) - degree(a)).slice(0, 36);
    if (center) hubs.unshift(center);
    const hubIds = new Set(hubs);
    const groups = hubs.map(id => ({id, ids: []}));
    const owner = new Map(groups.map(g => [g.id, g]));
    const other = [];
    for (const [id, neighbors] of near) {
      if (owner.has(id)) continue;
      let best, score = 0;
      for (const n of neighbors) {
        if (!hubIds.has(n)) continue;
        const g = owner.get(n);
        // Prefer the study that owns a result and an explicit topic for a
        // story. Spread ties across groups instead of piling onto one hub.
        const priority = nodes[id].kind === 'result' && nodes[n].kind === 'study';
        const weight = (priority ? 100 : topic(n) ? 8 : 1) / Math.sqrt(g.ids.length + 1);
        if (weight > score) {
          best = g;
          score = weight;
        }
      }
      if (best) {
        owner.set(id, best);
        best.ids.push(id);
      } else {
        other.push(id);
      }
    }
    // Attach deeper levels to their own branch before placing isolated nodes.
    const queue = [...owner.keys()];
    for (const id of queue) {
      for (const n of near.get(id)) {
        if (owner.has(n)) continue;
        owner.set(n, owner.get(id));
        owner.get(id).ids.push(n);
        queue.push(n);
      }
    }
    const links = new Map(groups.map(g => [g, new Map()]));
    for (const [id, g] of owner) {
      const counts = links.get(g);
      for (const n of near.get(id)) {
        const h = owner.get(n);
        if (h && g !== h) counts.set(h, (counts.get(h) || 0) + 1);
      }
    }
    pack(groups, links, center);
    for (const g of groups) {
      // Give topic captions more room across the overview without stretching local views.
      g.x *= center ? 1.38 : 2.2;
      put(g.id, g.x, g.y, 20);
    }
    const rx = Math.max(120, ...groups.map(g => Math.abs(g.x) + g.r));
    const ry = Math.max(100, ...groups.map(g => Math.abs(g.y) + g.r));
    // A small first hop must stay legible even when the third adds thousands.
    if (center && degree(center) <= 12) {
      const first = [...new Set(near.get(center))].filter(id => !points.has(id));
      first.forEach((id, i) => {
        const a = turn * i / first.length;
        put(id, .42 * rx * Math.cos(a), .42 * ry * Math.sin(a), 20);
      });
    }
    for (const g of groups) {
      const start = rand() * turn;
      g.ids.forEach((id, i) => {
        if (points.has(id)) return;
        let dx = 0, dy = 0, count = 0;
        for (const n of near.get(id)) {
          const h = owner.get(n);
          if (!h || h === g) continue;
          dx += h.x - g.x;
          dy += h.y - g.y;
          count++;
        }
        const angle = start + golden * i + .3 * rand();
        const fraction = (i + 1) / g.ids.length;
        const radius = g.id === center ? Math.sqrt(.06 + .94 * fraction) : Math.sqrt(fraction);
        const d = g.r * radius * (.8 + .29 * rand());
        const pull = count ? Math.min(.27 / count, .52 * g.r / (Math.hypot(dx, dy) || 1)) : 0;
        put(id, g.x + d * Math.cos(angle) + pull * dx, g.y + d * Math.sin(angle) + pull * dy);
      });
    }
    const rest = other.filter(id => !owner.has(id));
    const spread = Math.sqrt(rest.length) * (groups.length ? 9 : 23);
    // Unclassified components keep their real links and have no inferred topic.
    for (const id of rest) {
      const neighbor = near.get(id).find(n => points.has(n));
      const a = rand() * turn;
      if (neighbor) {
        const p = points.get(neighbor);
        put(id, p.x + step * Math.cos(a), p.y + step * Math.sin(a));
      } else {
        const r = Math.sqrt(groups.length ? .38 + .62 * rand() : rand());
        put(id, Math.cos(a) * r * (rx + spread), Math.sin(a) * r * (ry + spread));
      }
    }
    return {points, put, groups};
  }

  function KBLayout(nodes, edges) {
    const ids = Object.keys(nodes);
    const all = adjacency(ids, edges);
    const topics = new Map();
    for (const [id, neighbors] of all) {
      topics.set(id, nodes[id].kind === 'topic' ? id : neighbors.find(n => nodes[n].kind === 'topic') || '');
    }
    let overview;
    function build() {
      const core = ids.filter(id => !['source', 'edition'].includes(nodes[id].kind));
      const result = clustered(adjacency(core, edges), nodes);
      const {points, put} = result, rand = random();
      // Keep the map stable as the source and issue layers are toggled.
      for (const kind of ['edition', 'source']) {
        for (const id of ids) {
          if (nodes[id].kind !== kind) continue;
          let x = 0, y = 0, count = 0;
          for (const n of all.get(id)) {
            const p = points.get(n);
            if (!p) continue;
            x += p.x;
            y += p.y;
            count++;
          }
          const a = rand() * turn;
          const d = count === 1 ? 32 : 20 * Math.sqrt(ids.length) * rand() * (count ? .16 : 1);
          put(id, x / (count || 1) + d * Math.cos(a), y / (count || 1) + d * Math.sin(a), 8);
        }
      }
      return {points, groups: result.groups};
    }
    return ({ids, center, edges: visible = edges}) => {
      let scene;
      if (center && ids.includes(center)) {
        const near = adjacency(ids, visible);
        scene = ids.length <= 45 ? {points: radial(center, near), groups: []} : clustered(near, nodes, center);
      } else {
        scene = overview ||= build();
      }
      const points = new Map();
      for (const id of ids) {
        const p = scene.points.get(id);
        if (p) points.set(id, {x: p.x, y: p.y, topic: topics.get(id)});
      }
      const clusters = scene.groups.filter(g => points.has(g.id) && nodes[g.id].kind === 'topic')
        .map(({id, x, y, r}) => ({id, x, y, r}));
      return {points, clusters};
    };
  }

  if (typeof window !== 'undefined') window.KBLayout = KBLayout;
  if (typeof module !== 'undefined') module.exports = KBLayout;
})();
