const test = require('node:test');
const assert = require('node:assert/strict');
const KBModel = require('../assets/kb-model.js');

const nodes = {
  story: {
    title: 'Отчёт за неделю', kind: 'finding', date: '2026-03-01', position: 2, url: 'march/#two',
    links: [['Тема', 'topic'], ['Упоминает', 'company'], ['Входит', 'march'], ['Источник', 'paper']],
  },
  first: {
    title: 'Новый сервис', kind: 'finding', date: '2026-03-01', position: 1, url: 'march/#one',
    links: [['Входит', 'march']],
  },
  old: {
    title: 'Обзор', kind: 'finding', date: '2026-02-28', url: 'feb/#one', position: 1,
    links: [['Тема', 'topic'], ['Ссылается', 'march'], ['Источник', 'other']],
  },
  topic: {title: 'Разработка', kind: 'topic', aliases: ['AI SDLC']},
  march: {title: 'Март', kind: 'edition', date: '2026-03-01', url: 'march/'},
  company: {title: 'Компания', kind: 'company', links: [['Издала', 'paper']]},
  paper: {title: 'Отчёт', kind: 'source', url: 'https://example.org/report'},
  other: {title: 'Ссылка', kind: 'source'},
  island: {title: 'Отдельный', kind: 'task'},
};
const model = KBModel(nodes, {finding: 'Сюжет'});
const all = Array.from(model.totals.keys());
const ids = options => model.filter(options).ids.sort();

test('The overview hides editions and sources only. A permalink can reveal either.', () => {
  assert.deepEqual(ids(), ['company', 'first', 'island', 'old', 'story', 'topic']);
  assert.deepEqual(ids({kinds: all}), Object.keys(nodes).sort());
  assert.deepEqual(ids({kinds: [], include: ['paper', 'unknown']}), ['paper']);
  assert.equal(model.latest, 'march');
  assert.equal(model.totals.get('finding'), 3);
  assert.deepEqual(model.topics, ['topic']);
  assert.equal(model.edges.length, 9);
  assert.deepEqual(model.neighbors.get('march').map(n => n.other), ['first', 'story', 'old']);
  assert.equal(model.localStory('march', 'old'), false);
});

test('Isolation depends on visible links. A selected node survives even with no visible links.', () => {
  const options = {hideIsolated: true};
  assert.deepEqual(ids({hideIsolated: false}), ids());
  assert.deepEqual(ids(options), ['company', 'old', 'story', 'topic']);
  assert.deepEqual(model.filter(options).edges, model.filter().edges);
  assert.ok(ids({...options, kinds: all}).includes('first'));
  assert.ok(ids({...options, include: ['first']}).includes('first'));
  assert.deepEqual(ids({...options, center: 'first'}), ['first']);
  assert.deepEqual(ids({...options, center: 'island'}), ['island']);
});

test('Search includes hidden nodes, aliases, normalized Russian text, dates, types and hosts', () => {
  assert.deepEqual(model.search('отчет'), ['paper', 'story']);
  assert.deepEqual(model.search('ОТЧЕТ', 'finding'), ['story']);
  assert.deepEqual(model.search('отчет', '', 'story'), ['paper']);
  assert.deepEqual(model.search('сюжет 01.03.2026'), ['story', 'first']);
  assert.deepEqual(model.search('sdlc ai'), ['topic']);
  assert.deepEqual(model.search('example.org'), ['paper']);
  assert.deepEqual(model.search('march')[0], 'march');
});

test('Exact topic aliases outrank partial title matches, even for newer stories', () => {
  const graph = KBModel({
    story: {title: 'Навыки агентов', kind: 'finding', date: '2026-03-01'},
    skills: {title: 'Skills', kind: 'topic', aliases: ['Скиллы', 'Навыки']},
    overview: {title: 'Навыки', kind: 'chapter'},
  });
  assert.deepEqual(graph.search(' НАВЫКИ '), ['overview', 'skills', 'story']);
  assert.deepEqual(graph.search('навык'), ['story', 'overview', 'skills']);
});

test('Date boundaries are inclusive. Undated neighbors must match the topic and period together.', () => {
  assert.equal(model.minDate, '2026-02-28');
  assert.equal(model.maxDate, '2026-03-01');
  assert.deepEqual(ids({from: model.maxDate, to: model.maxDate}), ['company', 'first', 'story', 'topic']);
  assert.deepEqual(ids({topic: 'topic', kinds: all, from: model.maxDate}),
    ['company', 'march', 'paper', 'story', 'topic']);
  assert.deepEqual(ids({topic: 'topic', kinds: all, to: model.minDate}), ['old', 'other', 'topic']);
  assert.deepEqual(ids({from: model.maxDate, to: model.minDate}), []);
  assert.deepEqual(ids({kinds: ['source'], from: model.maxDate}), ['paper']);
});

test('Local traversal respects filters and retains the real edges within the radius', () => {
  assert.deepEqual(ids({center: 'paper', depth: 1}), ['company', 'paper', 'story']);
  assert.deepEqual(ids({center: 'paper', depth: 2}), ['company', 'paper', 'story', 'topic']);
  assert.deepEqual(ids({center: 'paper', depth: 3}), ['company', 'old', 'paper', 'story', 'topic']);
  assert.deepEqual(ids({center: 'paper', kinds: ['topic'], depth: 3}), ['paper']);
  assert.deepEqual(ids({labels: ['Упоминает']}), ['company', 'story']);
  const view = model.filter({center: 'paper', depth: 3, labels: ['Издала', 'Упоминает']});
  assert.deepEqual(view.ids.sort(), ['company', 'paper', 'story']);
  assert.deepEqual(view.edges, [
    {from: 'story', to: 'company', label: 'Упоминает'},
    {from: 'company', to: 'paper', label: 'Издала'},
  ]);
});

test('Paths cross hidden nodes, preserve direction and remain visible despite filters', () => {
  const path = model.path('first', 'other');
  assert.deepEqual(path, ['first', 'march', 'old', 'other']);
  const steps = model.pathSteps('first', 'other');
  assert.deepEqual(steps.map(s => [s.from, s.other, s.label, s.incoming]), [
    ['first', 'march', 'Входит', false],
    ['march', 'old', 'Ссылается', true],
    ['old', 'other', 'Источник', false],
  ]);
  const view = model.filter({center: 'first', depth: 1, labels: ['Издала'], include: path});
  assert.deepEqual(new Set(view.ids), new Set(path));
  assert.deepEqual(new Set(view.edges), new Set(steps.map(s => s.edge)));
  assert.deepEqual(model.path('story', 'island'), []);
  assert.deepEqual(model.path('story', 'missing'), []);
  assert.deepEqual(model.path('story', 'story'), ['story']);
});
