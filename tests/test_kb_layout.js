const test = require('node:test');
const assert = require('node:assert/strict');
const KBLayout = require('../assets/kb-layout.js');

function checkPositions(points, ids) {
  assert.deepEqual([...points.keys()], ids);
  const cells = new Set();
  for (const {x, y} of points.values()) {
    assert.ok(Number.isFinite(x) && Number.isFinite(y));
    // The tightest layer (sources) needs at least 16 units between points.
    const key = [Math.floor(x / 11), Math.floor(y / 11)].join(',');
    assert.ok(!cells.has(key));
    cells.add(key);
  }
}

test('overview keeps positions across filters and uses only explicit topic links', () => {
  const nodes = {
    topic: {kind: 'topic'}, story: {kind: 'finding'}, other: {kind: 'finding'},
    issue: {kind: 'edition'}, source: {kind: 'source'}
  };
  const edges = [
    {from: 'story', to: 'topic'}, {from: 'story', to: 'issue'},
    {from: 'other', to: 'issue'}, {from: 'story', to: 'source'}
  ];
  const layout = KBLayout(nodes, edges);
  const ids = Object.keys(nodes);
  const {points, clusters} = layout({ids});
  checkPositions(points, ids);
  assert.equal(clusters.length, 1);
  assert.equal(clusters[0].x, points.get('topic').x);
  assert.equal(points.get('story').topic, 'topic');
  for (const id of ['other', 'source', 'issue']) assert.equal(points.get(id).topic, '');
  const filtered = layout({ids: ['story', 'other']});
  assert.deepEqual(filtered.clusters, []);
  for (const [id, p] of filtered.points) assert.deepEqual(p, points.get(id));
  assert.equal(layout({ids: []}).points.size, 0);
});

test('local radial layout follows visible links in both directions and tolerates cycles', () => {
  const ids = ['start', 'one', 'two', 'three'];
  const nodes = Object.fromEntries(ids.map(id => [id, {kind: 'finding'}]));
  const edges = [
    {from: 'one', to: 'start'}, {from: 'one', to: 'two'},
    {from: 'two', to: 'one'}, {from: 'three', to: 'two'}
  ];
  const layout = KBLayout(nodes, [...edges, {from: 'start', to: 'three'}]);
  const {points} = layout({ids, center: 'start', edges});
  checkPositions(points, ids);
  const distance = id => Math.hypot(points.get(id).x, points.get(id).y);
  assert.equal(distance('start'), 0);
  assert.ok(distance('three') > distance('two') && distance('two') > distance('one'));
});

test('large clusters, isolated stories and deep local views remain deterministic', () => {
  const nodes = {root: {kind: 'area'}};
  const edges = [];
  for (let i = 0; i < 16; i++) {
    nodes['t' + i] = {kind: 'topic'};
    edges.push({from: 'root', to: 't' + i});
  }
  for (let i = 0; i < 3600; i++) {
    nodes['f' + i] = {kind: 'finding'};
    nodes['s' + i] = {kind: 'source'};
    if (i % 5) edges.push({from: 'f' + i, to: 't' + (i % 16)});
    edges.push({from: 'f' + i, to: 's' + i});
  }
  const ids = Object.keys(nodes);
  const layout = KBLayout(nodes, edges);
  const global = layout({ids});
  checkPositions(global.points, ids);
  assert.equal(global.clusters.length, 16);
  assert.deepEqual(global, KBLayout(nodes, edges)({ids}));
  const local = layout({ids, center: 'root', edges});
  checkPositions(local.points, ids);
  assert.equal(local.points.get('root').x, 0);
  assert.equal(local.points.get('root').y, 0);
});
