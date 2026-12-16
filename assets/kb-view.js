(() => {
  'use strict';
  const colors = {
    topic: '#174ed4', area: '#323d84', finding: '#5985c9', source: '#7f99a9',
    edition: '#d48724', chapter: '#8864be', company: '#009481', model: '#c44581',
    tool: '#ed6946', study: '#7239ae', benchmark: '#cb591e', task: '#198bb5',
    metric: '#bb3d44', result: '#9e83cc', case: '#9d623c', practice: '#358148',
    hypothesis: '#ac8023'
  };
  const names = {
    'open-models': 'Открытые модели', 'model-selection': 'Выбор моделей',
    data: 'Данные', 'agent-runtime': 'Среда агентов', 'tools-and-skills': 'Инструменты агентов',
    infrastructure: 'Инфраструктура', observability: 'Наблюдаемость', security: 'Безопасность',
    'agent-security-identity': 'Agent Identity', costs: 'Стоимость', evaluation: 'Оценка',
    'software-development': 'AI в разработке', adoption: 'Внедрение'
  };
  const clamp = (n, min, max) => Math.min(Math.max(min, n), max);
  const overlap = (a, b) => a.l < b.r && b.l < a.r && a.t < b.b && b.t < a.b;
  const square = (x, y, d) => ({l: x - d, r: x + d, t: y - d, b: y + d});

  function create(canvas, {onSelect, onHover, onFocus, onZoom} = {}) {
    const ctx = canvas.getContext('2d');
    const events = new AbortController();
    const listen = (type, f) => canvas.addEventListener(type, f, {signal: events.signal, passive: false});
    canvas.style.touchAction = 'none';
    canvas.tabIndex = 0;
    let portrait = false, hoverLabel = null;
    let scene, points = new Map(), ranked = [], edges = [], labels = [];
    let width = 0, height = 0, ratio = 1, frame;
    let cx = 0, cy = 0, scale = 1, base = 1, fitted = true, hovered = null;
    const screenX = x => (x - cx) * scale + width / 2;
    const screenY = y => (y - cy) * scale + height / 2;
    const visible = (p, gap = 0) => p && screenX(p.x) >= gap && screenX(p.x) <= width - gap
      && screenY(p.y) >= gap && screenY(p.y) <= height - gap;
    const request = () => { frame ??= requestAnimationFrame(draw); };

    function render(next) {
      // Keep geometry and adjacency when only the active node has changed.
      if (next.points !== scene?.points || next.edges !== scene?.edges || next.ids !== scene?.ids) {
        points = new Map();
        portrait = false;
        const hubs = new Set(next.clusters?.map(c => c.id));
        for (const id of next.ids) {
          const pos = next.points.get(id);
          if (!pos) continue;
          const {kind, title, date} = next.nodes[id];
          const short = kind === 'edition' && date ? date.split('-').reverse().join('.') : names[id];
          points.set(id, {...pos, id, kind, color: colors[kind], title, short: short || title,
            hub: hubs.has(id) || kind === 'topic', near: new Set(), degree: 0});
        }
        edges = [];
        for (const {from, to} of next.edges) {
          const a = points.get(from), b = points.get(to);
          if (!a || !b) continue;
          a.near.add(to);
          b.near.add(from);
          a.degree++;
          b.degree++;
          edges.push({a, b, long: a.topic !== b.topic || Math.hypot(a.x - b.x, a.y - b.y) > 840});
        }
        for (const p of points.values()) {
          p.weight = Math.log2(1 + p.degree);
          p.rank = p.weight + (p.hub ? 12 : p.kind === 'study' ? 4 : p.kind === 'area' ? 2 : 0);
        }
        ranked = [...points.values()].sort((a, b) => b.rank - a.rank);
      }
      scene = next;
      if (next.reset || !points.has(hovered)) hover(null);
      if (next.reset || fitted) fit();
      else request();
    }

    function fit() {
      if (!scene || !width || !height) return;
      if (portrait !== (height > width)) {
        portrait = !portrait;
        for (const p of ranked) [p.x, p.y] = [p.y, p.x];
      }
      const path = (scene.path || []).map(id => points.get(id)).filter(Boolean);
      const subset = path.length > 1 ? path : ranked;
      if (!subset.length) return request();
      let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
      for (const {x, y} of subset) {
        left = Math.min(left, x);
        right = Math.max(right, x);
        top = Math.min(top, y);
        bottom = Math.max(bottom, y);
      }
      cx = (left + right) / 2;
      const inset = height < 360 ? 50 : 0;
      const pad = Math.min(subset.length < 60 ? 64 : 24, 0.095 * Math.min(height - inset, width));
      base = scale = Math.min(3, Math.max(50, width - 2 * pad) / Math.max(1, right - left),
        Math.max(20, height - inset - 2 * pad) / Math.max(1, bottom - top));
      cy = (top + bottom) / 2 + inset / (2 * scale);
      fitted = true;
      onZoom?.(1);
      request();
    }

    function resize() {
      const current = points.get(scene?.selected);
      const preserve = visible(current);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      ratio = Math.min(3, window.devicePixelRatio || 1);
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      if (fitted) fit();
      else {
        if (preserve && !visible(current, 22)) {
          cx = current.x;
          cy = current.y;
        }
        request();
      }
    }

    function zoom(factor, x = width / 2, y = height / 2) {
      const old = scale;
      scale = clamp(scale * factor, base / 3, 8);
      cx += (x - width / 2) * (1 / old - 1 / scale);
      cy += (y - height / 2) * (1 / old - 1 / scale);
      fitted = false;
      hover(null);
      onZoom?.(scale / base);
      request();
    }

    function focus(id) {
      const p = points.get(id);
      if (!p) return;
      cx = p.x;
      cy = p.y;
      zoom(Math.max(1, 0.8 / scale));
    }

    function dot(p, r) {
      ctx.moveTo(p.u + r, p.v);
      ctx.arc(p.u, p.v, r, 0, Math.PI * 2);
    }

    function draw() {
      frame = null;
      if (!scene || !width || !height) return;
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.clearRect(0, 0, width, height);
      const active = points.get(hovered) || points.get(scene.selected);
      const route = new Set(scene.path || []);
      const emphasis = new Set([...route, scene.selected, hovered]);
      const focused = !!active || route.size > 1;
      const neighborhood = scene.local && !hovered;
      const size = clamp(Math.sqrt(scale), 0.28, 1.5);
      const groups = new Map();
      for (const p of ranked) {
        p.u = screenX(p.x);
        p.v = screenY(p.y);
        p.hot = emphasis.has(p.id);
        p.lit = p.hot || (!route.size && active?.near.has(p.id));
        p.r = Math.max(p.hot ? 6 : 1, size * (2.65 + p.weight ** 1.55 * 0.72));
        if (!visible(p, -p.r - 5)) continue;
        p.alpha = 1;
        if (focused && !p.lit) p.alpha = neighborhood ? 0.64 : 0.22;
        else if (!p.degree && !p.hot && edges.length) p.alpha = 0.42;
        const key = p.color + p.alpha + (p.r > 4 ? '+' : '');
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(p);
      }

      // Batch links by emphasis. Keep long, unrelated links faint on dense maps.
      const dense = edges.length > 500;
      const lines = [new Path2D(), new Path2D(), new Path2D()];
      for (const {a, b, long} of edges) {
        if (Math.max(a.u, b.u) < 0 || Math.min(a.u, b.u) > width
          || Math.max(a.v, b.v) < 0 || Math.min(a.v, b.v) > height) continue;
        const pen = lines[!route.size && (a === active || b === active) ? 2 : long && dense ? 0 : 1];
        pen.moveTo(a.u, a.v);
        pen.lineTo(b.u, b.v);
      }
      function stroke(path, color, weight, alpha) {
        ctx.globalAlpha = alpha;
        ctx.strokeStyle = color;
        ctx.lineWidth = weight;
        ctx.stroke(path);
        ctx.globalAlpha = 1;
      }
      stroke(lines[0], '#6383a9', 0.7, focused && !neighborhood ? 0.035 : 0.085);
      stroke(lines[1], '#7192ba', dense ? 0.8 : 1.2, focused && !neighborhood ? 0.12 : dense ? 0.35 : 0.6);
      stroke(lines[2], '#174ed4', active?.degree > 60 ? 0.9 : 1.4, active?.degree > 60 ? 0.35 : 0.64);
      if (route.size > 1) {
        const path = new Path2D();
        for (const id of route) {
          const p = points.get(id);
          if (p) path.lineTo(p.u, p.v);
        }
        stroke(path, '#fff', 6, 1);
        stroke(path, '#174ed4', 3, 1);
      }
      for (const group of groups.values()) {
        ctx.beginPath();
        for (const p of group) dot(p, p.r);
        ctx.fillStyle = group[0].color;
        ctx.globalAlpha = group[0].alpha;
        if (group[0].r > 4) {
          ctx.strokeStyle = '#fff';
          ctx.lineWidth = 2;
          ctx.stroke();
        }
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      for (const id of emphasis) {
        const p = points.get(id);
        if (!p || !visible(p, -p.r)) continue;
        ctx.beginPath();
        dot(p, p.r + 3);
        ctx.fillStyle = '#fff';
        ctx.fill();
        ctx.strokeStyle = '#174ed4';
        ctx.lineWidth = 2;
        ctx.stroke();
        ctx.beginPath();
        dot(p, p.r);
        ctx.fillStyle = p.color;
        ctx.fill();
      }
      drawLabels(active, route);
    }

    function ellipsis(text, max) {
      if (ctx.measureText(text).width <= max) return text;
      let a = 0, b = text.length;
      while (b - a > 1) {
        const mid = (a + b) >> 1;
        if (ctx.measureText(text.slice(0, mid) + '…').width <= max) a = mid;
        else b = mid;
      }
      return text.slice(0, a).trimEnd() + '…';
    }

    function drawLabels(active, route) {
      labels = [];
      const compact = width < 550;
      const tiny = compact && height < 240;
      const sparse = ranked.length < 50 || scale >= 1.6;
      const max = Math.max(6, Math.floor(width * height / (sparse ? 6800 : active ? 44000 : 28000)));
      const occupied = [{l: width - (compact ? 150 : 166), r: width, t: height - (compact ? 50 : 60), b: height}];
      const candidates = [];
      const sectors = new Map();
      for (const p of ranked) {
        if (!visible(p)) continue;
        if (p.hot || (!tiny && !route.size && (p.hub || p.weight > 7 || ranked.length <= 45))) {
          occupied.push(square(p.u, p.v, p.r + 2));
        }
        if (p.hot) continue;
        if (active || route.size) {
          if (!p.lit && !(scene.local && !hovered && (p.hub || p.weight > 5 || sparse))) continue;
        } else if (!sparse && !p.hub && p.rank < (scale < 0.22 ? 7 : 4)) continue;
        // Interleave angular sectors so a dense branch cannot take every caption.
        if (active && !sparse) {
          const sector = Math.floor(Math.atan2(p.v - active.v, p.u - active.u) * 4 / Math.PI);
          p.layer = sectors.get(sector) || 0;
          sectors.set(sector, p.layer + 1);
        }
        candidates.push(p);
      }
      if (active && !sparse) candidates.sort((a, b) => a.layer - b.layer);
      ctx.textBaseline = 'middle';
      ctx.textAlign = 'center';
      ctx.lineJoin = 'round';
      const first = new Set([hovered, scene.selected, scene.path?.at(-1), ...route]);
      for (const p of [...Array.from(first, id => points.get(id)), ...candidates]) {
        if (!visible(p)) continue;
        if (labels.length >= max && !p.hot) break;
        const bold = p.hot || p.hub;
        const size = (compact ? 11 : 12) + (bold ? 1 : 0);
        ctx.font = (bold ? '700 ' : '550 ') + size + 'px system-ui, sans-serif';
        const title = !tiny && (p.hot || scale > 1) ? p.title : p.short;
        const limit = tiny ? (route.size > 3 ? 82 : 114) : p.hot ? 280 : compact ? 144 : 190;
        const text = ellipsis(title, Math.min(width - 22, limit));
        const half = Math.ceil(ctx.measureText(text).width / 2) + 4;
        const h = size / 2 + (tiny ? 3 : 5);
        const gap = p.r + (p.hot ? 6 : 3);
        const mid = clamp(p.u, half + 2, width - half - 2);
        const row = clamp(p.v, h + 2, height - h - 2);
        // Displace a label only as far as the edge of its own node.
        for (const [x, y] of [[mid, p.v + gap + h], [mid, p.v - gap - h],
          [p.u + gap + half, row], [p.u - gap - half, row]]) {
          const box = {id: p.id, l: x - half, r: x + half, t: y - h, b: y + h};
          if (box.l < 1 || box.r > width - 1 || box.t < 1 || box.b > height - 1
            || occupied.some(other => overlap(box, other))) continue;
          occupied.push(tiny ? box : {...box, l: box.l - 6, r: box.r + 6, t: box.t - 5, b: box.b + 5});
          labels.push(box);
          ctx.lineWidth = 5;
          ctx.strokeStyle = '#f8fafd';
          ctx.strokeText(text, x, y);
          ctx.fillStyle = p.hot ? '#133faa' : '#182d49';
          ctx.fillText(text, x, y);
          break;
        }
      }
    }

    function hit(x, y, touch) {
      const inside = b => b.l <= x && x <= b.r && b.t <= y && y <= b.b;
      if (hoverLabel && inside(hoverLabel)) return hoverLabel.id;
      const label = labels.find(inside);
      if (label) return label.id;
      let best = touch ? 12 : 2, id = null;
      for (const p of ranked) {
        const dx = x - screenX(p.x), dy = y - screenY(p.y);
        if (Math.abs(dx) > p.r + best || Math.abs(dy) > p.r + best) continue;
        const score = Math.sqrt(dx * dx + dy * dy) - p.r;
        if (score < best) {
          best = score;
          id = p.id;
        }
      }
      return id;
    }

    function hover(id, x = 0, y = 0) {
      if (hovered === id) return;
      hoverLabel = labels.find(b => b.id === id);
      hovered = id;
      canvas.style.cursor = id ? 'pointer' : 'grab';
      onHover?.(id, x, y);
      request();
    }

    const pointers = new Map();
    const local = e => {
      const rect = canvas.getBoundingClientRect();
      return {x: e.clientX - rect.left, y: e.clientY - rect.top};
    };
    function gesture() {
      const [a, b] = pointers.values();
      if (!b) return a;
      return {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, distance: Math.hypot(a.x - b.x, a.y - b.y)};
    }
    let drag = false, origin, lastTap;
    // The first click can resize the canvas when it opens a card. Remember
    // the original target so the second click still opens its neighborhood.
    function tap(e) {
      const {x, y} = local(e);
      const touch = e.pointerType === 'touch';
      const time = e.timeStamp;
      const twice = lastTap && time - lastTap.time < 340
        && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) <= (touch ? 18 : 5);
      const id = twice ? lastTap.id : hit(x, y, touch);
      lastTap = !twice && id ? {x: e.clientX, y: e.clientY, time, id} : null;
      hover(null);
      if (twice) onFocus?.(id);
      else onSelect?.(id);
    }
    listen('pointerdown', e => {
      if (e.button !== 0) return;
      canvas.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId, local(e));
      origin = gesture();
      drag = pointers.size > 1;
    });
    listen('pointermove', e => {
      const pos = local(e);
      if (!pointers.has(e.pointerId)) {
        if (!pointers.size && e.pointerType !== 'touch') hover(hit(pos.x, pos.y), pos.x, pos.y);
        return;
      }
      pointers.set(e.pointerId, pos);
      const next = gesture();
      const dx = next.x - origin.x, dy = next.y - origin.y;
      if (!drag && Math.hypot(dx, dy) < 4) return;
      drag = true;
      fitted = false;
      hover(null);
      cx -= dx / scale;
      cy -= dy / scale;
      if (next.distance && origin.distance) zoom(next.distance / origin.distance, next.x, next.y);
      canvas.style.cursor = 'grabbing';
      origin = next;
      request();
    });
    function release(e) {
      if (!pointers.delete(e.pointerId)) return;
      if (!pointers.size) {
        canvas.style.cursor = 'grab';
        if (!drag && e.type === 'pointerup') tap(e);
        else lastTap = null;
      } else origin = gesture();
    }
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) listen(type, release);
    listen('pointerleave', () => hover(null));
    listen('blur', () => hover(null));
    listen('wheel', e => {
      e.preventDefault();
      const {x, y} = local(e);
      const delta = e.deltaY * (e.deltaMode ? 16 : 1);
      zoom(Math.exp(-clamp(delta, -220, 220) * (e.ctrlKey ? 0.01 : 0.002)), x, y);
    });

    listen('keydown', e => {
      if (e.ctrlKey || e.altKey || e.metaKey) return;
      const id = hovered || scene?.selected;
      const vector = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[e.key];
      if (vector) {
        const p = points.get(id);
        let best = Infinity, chosen;
        for (const q of ranked) {
          if (q === p || !visible(q)) continue;
          const dx = q.x - (p?.x ?? cx), dy = q.y - (p?.y ?? cy);
          const along = dx * vector[0] + dy * vector[1];
          if (along <= 0) continue;
          const score = (dx * dx + dy * dy) / along;
          if (score < best) { best = score; chosen = q; }
        }
        if (chosen) hover(chosen.id, screenX(chosen.x), screenY(chosen.y));
      } else if (e.key === 'Enter' && id) {
        hover(null);
        if (e.shiftKey) onFocus?.(id);
        else onSelect?.(id);
      } else if (e.key === 'Escape' && id) {
        hover(null);
        onSelect?.(null);
      } else if (e.key === '+' || e.key === '=') zoom(1.3);
      else if (e.key === '-') zoom(1 / 1.3);
      else if (e.key === '0') fit();
      else return;
      e.preventDefault();
    });
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);
    resize();
    function destroy() {
      observer.disconnect();
      events.abort();
      cancelAnimationFrame(frame);
    }
    return {render, fit, zoom, focus, destroy};
  }

  window.KBView = {create, colors};
})();
