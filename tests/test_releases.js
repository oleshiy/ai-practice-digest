'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '../assets/releases.js'), 'utf8');
const dates = ['2027-01-02', '2026-12-31', '2026-12-27', '2026-12-26'];
const days = dates.map(date => ({dataset: {day: date}, hidden: false}));
const title = {}, range = {}, empty = {};
const elements = {'[data-week-heading]': title, '[data-week-range]': range, '[data-week-empty]': empty};
const week = {querySelector: query => elements[query], querySelectorAll: () => days};
let now = '2027-01-01T20:59:59Z', refresh;
class Clock extends Date {
  constructor(...args) { super(...(args.length ? args : [now])); }
}
const document = {
  querySelector: () => week,
  addEventListener() {},
};
vm.runInNewContext(source, {document, Date: Clock, Intl, setTimeout: fn => { refresh = fn; }, clearTimeout() {}});
const visible = () => days.filter(day => !day.hidden).map(day => day.dataset.day);
assert.deepEqual(visible(), ['2026-12-31', '2026-12-27', '2026-12-26']);
assert.match(title.textContent, /За последние 7 дней/);
assert.match(range.textContent, /26 декабря 2026/);
assert.match(range.textContent, /1 января 2027/);
now = '2027-01-01T21:00:00Z'; // Moscow is now on January 2
refresh();
assert.deepEqual(visible(), ['2027-01-02', '2026-12-31', '2026-12-27']);
assert.equal(empty.hidden, true);
now = '2027-02-10T21:00:00Z';
refresh();
assert.deepEqual(visible(), []);
assert.equal(empty.hidden, false);
assert.match(range.textContent, /11 февраля 2027/);
console.log('PASS: Moscow midnight, cross-year week and an empty week without a rebuild');
